# Sandbox image that compiles and runs player bots.
# Supported languages: JavaScript / TypeScript (Node 22), Go 1.23, Python 3.11.
FROM golang:1.23-bookworm AS go
FROM node:22-bookworm-slim AS node

FROM debian:bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        ca-certificates git \
        python3 python3-pip python3-numpy python3-scipy \
 && rm -rf /var/lib/apt/lists/*

COPY --from=go /usr/local/go /usr/local/go
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && npm install -g typescript@5 @types/node@22 \
 && npm cache clean --force

# Bots run as an unprivileged user on a read-only root filesystem; only /tmp
# (tmpfs) and the bot's own folder are writable, so caches live in /tmp.
ENV PATH=/usr/local/go/bin:$PATH \
    HOME=/tmp \
    GOCACHE=/tmp/.gocache \
    GOPATH=/tmp/go \
    GOTOOLCHAIN=local \
    GOFLAGS=-buildvcs=false \
    npm_config_cache=/tmp/.npm \
    PIP_BREAK_SYSTEM_PACKAGES=1 \
    PYTHONDONTWRITEBYTECODE=1

USER 65534:65534
