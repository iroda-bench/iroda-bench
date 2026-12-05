# Bundled agent harnesses. Each harness is its own build target and image, so
# upgrading one CLI never changes the image ID recorded for another.
# Bump a version here, rebuild that target and rerun `pytest -m harness`.
ARG PYTHON_IMAGE=python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ARG NODE_IMAGE=node:22.23.5-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb

# A pinned official Python image of the same Debian release as NODE_IMAGE. The
# Node image has no system CA store or Python, so harnesses that need either
# copy them from here.
FROM ${PYTHON_IMAGE} AS python

FROM ${NODE_IMAGE} AS base
ARG NODE_IMAGE
LABEL org.opencontainers.image.base.name="${NODE_IMAGE}"
ENV NPM_CONFIG_UPDATE_NOTIFIER=false \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_AUDIT=false
RUN printf '#!/bin/sh\nexec node /opt/iroda/run.mjs "$@"\n' > /usr/local/bin/iroda-agent \
    && chmod 755 /usr/local/bin/iroda-agent
USER node
WORKDIR /home/node

FROM base AS codex
ARG CODEX_VERSION=0.174.0
USER root
RUN npm install --global "@openai/codex@${CODEX_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=codex
LABEL org.opencontainers.image.title="iroda-harness-codex" \
      org.opencontainers.image.version="@openai/codex@${CODEX_VERSION}"

FROM base AS claude-code
ARG CLAUDE_CODE_VERSION=2.1.337
USER root
RUN npm install --global "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=claude-code
LABEL org.opencontainers.image.title="iroda-harness-claude-code" \
      org.opencontainers.image.version="@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}"

FROM base AS gemini-cli
ARG GEMINI_CLI_VERSION=0.72.0
USER root
RUN npm install --global "@google/gemini-cli@${GEMINI_CLI_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=gemini-cli
LABEL org.opencontainers.image.title="iroda-harness-gemini-cli" \
      org.opencontainers.image.version="@google/gemini-cli@${GEMINI_CLI_VERSION}"

FROM base AS opencode
ARG OPENCODE_VERSION=1.19.6
USER root
RUN npm install --global "opencode-ai@${OPENCODE_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=opencode
LABEL org.opencontainers.image.title="iroda-harness-opencode" \
      org.opencontainers.image.version="opencode-ai@${OPENCODE_VERSION}"

FROM base AS dsh
ARG DSH_VERSION=0.2.2-rc.5
USER root
RUN npm install --global "@deepseek-ai/dsh@${DSH_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=dsh
LABEL org.opencontainers.image.title="iroda-harness-dsh" \
      org.opencontainers.image.version="@deepseek-ai/dsh@${DSH_VERSION}"

FROM base AS pi
ARG PI_VERSION=1.8.0
USER root
RUN npm install --global "@earendil-works/pi-coding-agent@${PI_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=pi
LABEL org.opencontainers.image.title="iroda-harness-pi" \
      org.opencontainers.image.version="@earendil-works/pi-coding-agent@${PI_VERSION}"

FROM base AS qwen-code
ARG QWEN_CODE_VERSION=0.29.4
USER root
RUN npm install --global "@qwen-code/qwen-code@${QWEN_CODE_VERSION}" && npm cache clean --force
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=qwen-code
LABEL org.opencontainers.image.title="iroda-harness-qwen-code" \
      org.opencontainers.image.version="@qwen-code/qwen-code@${QWEN_CODE_VERSION}"

FROM base AS grok-build
ARG PYTHON_IMAGE
ARG GROK_BUILD_VERSION=1.0.104
USER root
RUN npm install --global "@xai-official/grok@${GROK_BUILD_VERSION}" && npm cache clean --force
# Grok Build builds its MCP client from the system CA store and starts without
# its MCP servers when there is none, even for the loopback bridge.
COPY --from=python /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=grok-build
LABEL io.iroda.python-image="${PYTHON_IMAGE}" \
      org.opencontainers.image.title="iroda-harness-grok-build" \
      org.opencontainers.image.version="@xai-official/grok@${GROK_BUILD_VERSION}"

FROM base AS goose
ARG PYTHON_IMAGE
ARG GOOSE_VERSION=1.61.1
USER root
RUN npm install --global "@aaif/goose-acp@${GOOSE_VERSION}" && npm cache clean --force
# Goose builds its HTTP client from the system CA store and fails without one,
# even for the loopback proxies.
COPY --from=python /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=goose
LABEL io.iroda.python-image="${PYTHON_IMAGE}" \
      org.opencontainers.image.title="iroda-harness-goose" \
      org.opencontainers.image.version="@aaif/goose-acp@${GOOSE_VERSION}"

# Freehand is a Python CLI. It runs on the Python runtime of PYTHON_IMAGE, with
# the OpenSSL and SQLite libraries that runtime links to. Its packages are
# pinned in requirements.txt.
FROM base AS freehand
ARG PYTHON_IMAGE
ARG FREEHAND_VERSION=0.1.2
USER root
COPY --from=python /usr/local/bin/python3.12 /usr/local/bin/python3.12
COPY --from=python /usr/local/lib/libpython3.12.so.1.0 /usr/local/lib/
COPY --from=python /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=python /usr/lib/x86_64-linux-gnu/libssl.so.3 /usr/lib/x86_64-linux-gnu/libcrypto.so.3 \
     /usr/lib/x86_64-linux-gnu/libsqlite3.so.0 /usr/lib/x86_64-linux-gnu/
COPY harnesses/freehand/requirements.txt /opt/iroda/freehand-requirements.txt
RUN ldconfig \
    && python3.12 -m venv --without-pip /opt/freehand \
    && python3.12 -m pip --python /opt/freehand/bin/python install --no-cache-dir \
       --disable-pip-version-check --only-binary=:all: \
       --constraint /opt/iroda/freehand-requirements.txt "freehand-ai==${FREEHAND_VERSION}" \
    && ln -s /opt/freehand/bin/freehand /usr/local/bin/freehand
COPY harnesses/run.mjs /opt/iroda/run.mjs
USER node
ENV IRODA_HARNESS=freehand
LABEL io.iroda.python-image="${PYTHON_IMAGE}" \
      org.opencontainers.image.title="iroda-harness-freehand" \
      org.opencontainers.image.version="freehand-ai==${FREEHAND_VERSION}"
