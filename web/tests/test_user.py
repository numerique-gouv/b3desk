from datetime import date

import httpx2
import pytest
from b3desk.models import db
from b3desk.models.users import User
from b3desk.models.users import get_or_create_user
from b3desk.nextcloud import NoUserFound
from b3desk.nextcloud import TooManyUsers
from b3desk.nextcloud import get_secondary_identity_provider_id_from_email
from b3desk.nextcloud import get_user_nc_credentials
from b3desk.nextcloud import make_nextcloud_credentials_request
from time_machine import travel


def test_get_or_create_user(client_app):
    """Test that user is created from user info."""
    assert db.session.get(User, 1) is None

    user_info = {
        "given_name": "Alice",
        "family_name": "Cooper",
        "preferred_username": "alice",
        "email": "alice@mydomain.test",
    }
    get_or_create_user(user_info)

    user = db.session.get(User, 1)
    assert user.given_name == "Alice"
    assert user.family_name == "Cooper"
    assert user.email == "alice@mydomain.test"
    assert user.last_connection_utc_datetime.date() == date.today()
    assert user.created_at.date() == date.today()


@pytest.mark.parametrize(
    "email_claim",
    [{}, {"email": None}, {"email": ""}],
    ids=["missing", "null", "empty"],
)
def test_get_or_create_user_rejects_unusable_email(client_app, email_claim):
    """A claim set without a usable email cannot identify a user."""
    user_info = {
        "given_name": "Alice",
        "family_name": "Cooper",
        "preferred_username": "alice",
        **email_claim,
    }

    with pytest.raises(KeyError):
        get_or_create_user(user_info)

    assert db.session.get(User, 1) is None


def test_update_last_connection_if_more_than_24h(client_app):
    """Test that last connection date updates after 24 hours."""
    user_info = {
        "given_name": "Alice",
        "family_name": "Cooper",
        "preferred_username": "alice",
        "email": "alice@mydomain.test",
    }
    with travel("2021-08-10 12:00:00"):
        get_or_create_user(user_info)

    with travel("2021-08-11 12:00:00"):
        user = db.session.get(User, 1)
        assert user.last_connection_utc_datetime.date() == date(2021, 8, 10)

        get_or_create_user(user_info)

    assert user.last_connection_utc_datetime.date() == date(2021, 8, 11)
    assert user.created_at.date() == date(2021, 8, 10)


def test_make_nextcloud_credentials_request_with_scheme_response(
    client_app, app, cloud_service_response, httpx2_mock
):
    """Test that Nextcloud credentials request preserves HTTP scheme."""
    assert cloud_service_response.data["nclocator"].startswith("http://")
    httpx2_mock.route(method="POST").respond(200, json=cloud_service_response.data)
    app.config["FORCE_HTTPS_ON_EXTERNAL_URLS"] = False
    credentials = make_nextcloud_credentials_request(
        url=app.config["NC_LOGIN_API_URL"],
        payload={"username": "Alice"},
        headers={"X-API-KEY": app.config["NC_LOGIN_API_KEY"]},
    )
    assert credentials["nclocator"].startswith("http://")


@pytest.mark.secure
def test_make_nextcloud_credentials_request_with_secure_response(
    client_app, app, cloud_service_response, httpx2_mock
):
    """Test that Nextcloud credentials request preserves HTTPS scheme."""
    assert cloud_service_response.data["nclocator"].startswith("https://")
    httpx2_mock.route(method="POST").respond(200, json=cloud_service_response.data)
    app.config["FORCE_HTTPS_ON_EXTERNAL_URLS"] = False
    credentials = make_nextcloud_credentials_request(
        url=app.config["NC_LOGIN_API_URL"],
        payload={"username": "Alice"},
        headers={"X-API-KEY": app.config["NC_LOGIN_API_KEY"]},
    )
    assert credentials["nclocator"].startswith("https://")


def test_make_nextcloud_credentials_request_force_secure_for_unsecure(
    client_app, app, cloud_service_response, httpx2_mock
):
    """Test that HTTP URLs are forced to HTTPS when configured."""
    assert cloud_service_response.data["nclocator"].startswith("http://")
    httpx2_mock.route(method="POST").respond(200, json=cloud_service_response.data)
    app.config["FORCE_HTTPS_ON_EXTERNAL_URLS"] = True
    credentials = make_nextcloud_credentials_request(
        url=app.config["NC_LOGIN_API_URL"],
        payload={"username": "Alice"},
        headers={"X-API-KEY": app.config["NC_LOGIN_API_KEY"]},
    )
    assert credentials["nclocator"].startswith("https://")


@pytest.mark.no_scheme
def test_make_nextcloud_credentials_request_force_secure_for_missing_scheme(
    client_app, app, cloud_service_response, httpx2_mock
):
    """Test that missing scheme is forced to HTTPS when configured."""
    assert not cloud_service_response.data["nclocator"].startswith("http")
    httpx2_mock.route(method="POST").respond(200, json=cloud_service_response.data)
    app.config["FORCE_HTTPS_ON_EXTERNAL_URLS"] = True
    credentials = make_nextcloud_credentials_request(
        url=app.config["NC_LOGIN_API_URL"],
        payload={"username": "Alice"},
        headers={"X-API-KEY": app.config["NC_LOGIN_API_KEY"]},
    )
    assert credentials["nclocator"].startswith("https://")


def test_make_nextcloud_credentials_request_does_not_log_api_key(
    client_app, app, httpx2_mock, caplog
):
    """The API key is not logged when Nextcloud cannot be reached."""
    httpx2_mock.route(method="POST").mock(
        side_effect=httpx2.ConnectError("connection refused")
    )
    credentials = make_nextcloud_credentials_request(
        url=app.config["NC_LOGIN_API_URL"],
        payload={"username": "Alice"},
        headers={"X-API-KEY": app.config["NC_LOGIN_API_KEY"]},
    )
    assert credentials is None
    assert "Unable to contact" in caplog.text
    assert app.config["NC_LOGIN_API_KEY"] not in caplog.text


def test_get_secondary_identity_provider_id_from_email_token_error(
    client_app, mocker, caplog
):
    """Test that token error is logged when getting secondary identity provider ID."""

    class TokenErrorAnswer:
        text = "Unable to get token"

        def raise_for_status():
            raise httpx2.HTTPStatusError(
                "error",
                request=httpx2.Request("GET", "http://test"),
                response=httpx2.Response(500),
            )

    mocker.patch(
        "b3desk.nextcloud.get_secondary_identity_provider_token",
        return_value=TokenErrorAnswer,
    )
    with pytest.raises(httpx2.HTTPStatusError):
        get_secondary_identity_provider_id_from_email("jean.espece@rock.test")
    assert "Get token request error:" in caplog.text


def test_get_secondary_identity_provider_id_from_email_request_error(
    client_app, mocker, caplog, valid_secondary_identity_token
):
    """Test that request error is logged when getting secondary identity provider ID."""

    class RequestErrorAnswer:
        text = "Unable to ask identity provider"

        def raise_for_status():
            raise httpx2.HTTPStatusError(
                "error",
                request=httpx2.Request("GET", "http://test"),
                response=httpx2.Response(500),
            )

    mocker.patch(
        "b3desk.nextcloud.get_secondary_identity_provider_users_from_email",
        return_value=RequestErrorAnswer,
    )
    with pytest.raises(httpx2.HTTPStatusError):
        get_secondary_identity_provider_id_from_email("michel.vendeur@rock.test")
    assert "Get user from email request error:" in caplog.text


def test_get_secondary_identity_provider_id_from_email_many_users(
    client_app, app, mocker, valid_secondary_identity_token
):
    """Test that TooManyUsers exception is raised when multiple users found."""

    class ManyUsersAnswer:
        def raise_for_status():
            pass

        def json():
            return [{"username": "freddy"}, {"username": "fred"}]

    mocker.patch(
        "b3desk.nextcloud.get_secondary_identity_provider_users_from_email",
        return_value=ManyUsersAnswer,
    )
    with pytest.raises(TooManyUsers):
        get_secondary_identity_provider_id_from_email("frederick.mercure@rock.test")


def test_get_secondary_identity_provider_id_from_email_no_user(
    client_app, app, mocker, valid_secondary_identity_token
):
    """Test that NoUserFound exception is raised when no user found."""

    class NoUsersAnswer:
        def raise_for_status():
            pass

        def json():
            return []

    mocker.patch(
        "b3desk.nextcloud.get_secondary_identity_provider_users_from_email",
        return_value=NoUsersAnswer,
    )
    with pytest.raises(NoUserFound):
        get_secondary_identity_provider_id_from_email("blaireau.riviere@rock.test")


def test_get_user_nc_credentials_with_nextcloud_credentials_request_failed(
    client_app, user, mocker, caplog
):
    ncresponse = {
        "error": "test_nc_error_connection",
    }
    mocker.patch(
        "b3desk.nextcloud.make_nextcloud_credentials_request", return_value=ncresponse
    )
    response = get_user_nc_credentials(user)
    assert response == {"nctoken": None, "nclocator": None, "nclogin": None}
    assert (
        f"Cannot contact NC {client_app.app.config['NC_LOGIN_API_URL']}, returning error {ncresponse['error']}"
    ) in caplog.text


def test_academic_code_without_meta_data(client_app, user):
    """Test that academic_code is None when user has no meta_data."""
    user.meta_data = None
    assert user.academic_code is None


def test_user_update_personnal_infos(
    client_app, authenticated_user, caplog, iam_user, user
):
    """Test correct logs when user update personnal infos."""
    user_info = {
        "given_name": "Alice2",
        "family_name": "Cooper2",
        "preferred_username": "alice2",
        "email": "alice@domain.tld",
        "FrEduAca": "mydomain.test",
        "codaca": "004",
    }
    get_or_create_user(user_info)

    assert f"{user.email} has changed" in caplog.text
    assert "'given_name': 'Alice2'" in caplog.text
    assert "'family_name': 'Cooper2'" in caplog.text
    assert "'preferred_username': 'alice2'" in caplog.text
    assert (
        '\'meta_data\': \'{"academic_domain": "mydomain.test", "academic_code": "004"}\''
        in caplog.text
    )


def test_user_without_meta_data_gets_meta_data_on_login(client_app, user):
    """Test that meta_data is filled when an existing user has none in database."""
    user.meta_data = None
    db.session.commit()

    user_info = {
        "given_name": user.given_name,
        "family_name": user.family_name,
        "preferred_username": user.preferred_username,
        "email": user.email,
        "FrEduAca": "mydomain.test",
        "codaca": "004",
    }
    get_or_create_user(user_info)

    db.session.refresh(user)
    assert user.academic_code == "004"
