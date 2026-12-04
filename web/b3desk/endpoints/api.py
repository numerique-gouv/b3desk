import httpx2
import requests
from authlib.integrations.flask_oauth2 import ResourceProtector
from authlib.oauth2.rfc6750 import InvalidTokenError
from authlib.oauth2.rfc7662 import IntrospectTokenValidator
from flask import Blueprint
from flask import abort
from flask import current_app
from flask import request
from joserfc.errors import JoseError

from b3desk.models.meetings import get_or_create_shadow_meeting
from b3desk.models.users import get_or_create_user
from b3desk.utils import http_client

from .. import oauth

bp = Blueprint("api", __name__)

require_oauth = ResourceProtector()


def introspection_request(token_string):
    """Build the introspection request with the configured client authentication method."""
    client_id = current_app.config["OIDC_CLIENT_ID"]
    client_secret = current_app.config["OIDC_CLIENT_SECRET"]
    if current_app.config["OIDC_INTROSPECTION_AUTH_METHOD"] == "client_secret_post":
        return {
            "data": {
                "token": token_string,
                "client_id": client_id,
                "client_secret": client_secret,
            }
        }
    return {"data": {"token": token_string}, "auth": (client_id, client_secret)}


class OIDCIntrospectTokenValidator(IntrospectTokenValidator):
    def introspect_token(self, token_string):
        try:
            introspection_endpoint = oauth.default.load_server_metadata()[
                "introspection_endpoint"
            ]
            response = http_client().post(
                introspection_endpoint, **introspection_request(token_string)
            )
            response.raise_for_status()
        except (requests.RequestException, httpx2.HTTPError) as exc:
            current_app.logger.error("Could not introspect the API token: %s", exc)
            abort(503)
        return response.json()

    def validate_token(self, token, scopes, request):
        super().validate_token(token, scopes, request)
        audience = token.get("aud") or []
        if isinstance(audience, str):
            audience = [audience]
        if current_app.config["OIDC_CLIENT_ID"] not in audience:
            raise InvalidTokenError(realm=self.realm)


require_oauth.register_token_validator(OIDCIntrospectTokenValidator())


def _get_authenticated_user():
    """Fetch userinfo for the bearer token validated by require_oauth, and get or create the matching user."""
    access_token = request.headers["Authorization"].split(maxsplit=1)[1]
    try:
        userinfo = oauth.default.userinfo(
            token={"access_token": access_token, "token_type": "Bearer"},
            check_audience=False,
        )
    except (requests.RequestException, JoseError) as exc:
        current_app.logger.error("Could not fetch the API token userinfo: %s", exc)
        abort(503)
    user = get_or_create_user(userinfo)
    user.automatic_group_affiliation()
    return user


@bp.route("/api/meetings")
@require_oauth(["openid"])
def api_meetings():
    """Return all non-shadow meetings owned by or delegated to the authenticated user via API."""
    user = _get_authenticated_user()

    owned = [(meeting, False) for meeting in user.meetings if not meeting.is_shadow]
    delegated = [(meeting, True) for meeting in user.get_all_delegated_meetings]

    return {
        "meetings": [
            {
                "name": meeting.name,
                "moderator_url": meeting.moderator_url,
                "attendee_url": meeting.attendee_url,
                "visio_code": meeting.visio_code,
                "delegate": is_delegate,
                **(
                    {
                        "phone_number": current_app.config["BIGBLUEBUTTON_DIALNUMBER"],
                        "PIN": meeting.voiceBridge,
                    }
                    if current_app.config["ENABLE_PIN_MANAGEMENT"]
                    else {}
                ),
                **(
                    {
                        "SIPMediaGW_url": meeting.visio_code
                        + "@"
                        + current_app.config["FQDN_SIP_SERVER"],
                    }
                    if meeting.owner.can_use_sip
                    else {}
                ),
            }
            for meeting, is_delegate in owned + delegated
        ]
    }


@bp.route("/api/shadow-meeting")
@require_oauth(["openid"])
def shadow_meeting():
    """Get or create the shadow meeting for the authenticated user via API."""
    user = _get_authenticated_user()

    meeting = get_or_create_shadow_meeting(user)

    return {
        "shadow-meeting": [
            {
                "name": meeting.name,
                "moderator_url": meeting.moderator_url,
                "attendee_url": meeting.attendee_url,
                "visio_code": meeting.visio_code,
                **(
                    {
                        "phone_number": current_app.config["BIGBLUEBUTTON_DIALNUMBER"],
                        "PIN": meeting.voiceBridge,
                    }
                    if current_app.config["ENABLE_PIN_MANAGEMENT"]
                    else {}
                ),
                **(
                    {
                        "SIPMediaGW_url": meeting.visio_code
                        + "@"
                        + current_app.config["FQDN_SIP_SERVER"],
                    }
                    if meeting.owner.can_use_sip
                    else {}
                ),
            }
        ]
    }
