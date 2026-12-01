FROM node:24.22.3 AS node
WORKDIR /home/node/app
RUN npm install -g corepack@0.36.0
COPY --from=root package.json pnpm-lock.yaml ./
RUN corepack pnpm install --frozen-lockfile
RUN corepack pnpm run init

FROM python:3.14-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.5 /uv /uvx /bin/
RUN \
  apt update && \
  apt --yes upgrade && \
  apt install --yes --no-install-recommends gcc curl libc6-dev libpq-dev && \
  rm -rf /var/lib/apt/lists/*

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV PATH="/opt/.venv/bin:$PATH"

COPY --from=root pyproject.toml uv.lock README.md /opt/
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project --directory /opt --python /usr/local/bin/python

# The sources are laid out under the module-root declared in pyproject.toml,
# installed into the virtualenv, then dropped: --no-editable copies the code
# into site-packages, so the image carries the application and importlib can
# read its version.
COPY b3desk /opt/web/b3desk
COPY --from=node /home/node/app/web/b3desk/static/vendor /opt/web/b3desk/static/vendor
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-editable --reinstall-package b3desk --directory /opt --python /usr/local/bin/python && \
    rm -rf /opt/web

COPY misc/wsgi.py misc/gunicorn.conf.py misc/run_webserver.sh /opt/bbb-visio/
COPY misc/job.cron /etc/cron.d/job
COPY migrations /opt/bbb-visio/migrations
COPY translations /opt/bbb-visio/translations

RUN pybabel compile --directory /opt/bbb-visio/translations
RUN chmod 755 /opt/bbb-visio/run_webserver.sh

RUN groupadd --system --gid 10001 b3desk && \
    useradd --system --uid 10001 --gid b3desk --no-create-home --shell /usr/sbin/nologin b3desk && \
    install --directory --owner=b3desk --group=b3desk /run/b3desk

WORKDIR /opt/bbb-visio/
USER b3desk
ENTRYPOINT ["/opt/bbb-visio/run_webserver.sh"]
