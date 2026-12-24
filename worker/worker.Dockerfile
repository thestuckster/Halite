# Image for the worker process: polls the website for compile/game tasks and
# starts sandbox containers through the host's Docker daemon.
# Build context: repository root.
FROM docker:27-cli AS dockercli

FROM debian:bookworm-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        ca-certificates g++ make python3 python3-requests \
 && rm -rf /var/lib/apt/lists/*

COPY --from=dockercli /usr/local/bin/docker /usr/local/bin/docker

COPY environment /opt/halite/environment
RUN make -C /opt/halite/environment && mv /opt/halite/environment/halite /opt/halite/halite

COPY worker /opt/halite/worker
# The root filesystem is read-only at runtime (docker-compose.yml): no .pyc files,
# and the Docker CLI keeps its config in /tmp.
ENV PYTHONDONTWRITEBYTECODE=1 \
    DOCKER_CONFIG=/tmp/.docker
COPY deploy/worker-entrypoint.sh /usr/local/bin/worker-entrypoint.sh
RUN chmod +x /usr/local/bin/worker-entrypoint.sh

ENTRYPOINT ["worker-entrypoint.sh"]
