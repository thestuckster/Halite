"""Docker sandbox settings shared by bot compilation (compiler.py) and games (runGame.sh).

Every container this worker starts carries the label halite.sandbox=<worker id>,
so cleanup only ever touches this worker's own sandboxes, never the website,
database or anything else on the host.

All limits can be overridden with environment variables (see docker-compose.yml).
"""

import os
import socket
import subprocess

IMAGE = os.environ.get("HALITE_SANDBOX_IMAGE", "halite-sandbox:latest")
WORKER_ID = os.environ.get("HALITE_WORKER_ID", socket.gethostname())
LABEL = "halite.sandbox=" + WORKER_ID

# Unprivileged uid/gid inside the sandbox ("nobody").
SANDBOX_USER = os.environ.get("HALITE_SANDBOX_USER", "65534:65534")

LIMITS = {
    "compile": {
        "memory": os.environ.get("HALITE_COMPILE_MEMORY", "1g"),
        "cpus": os.environ.get("HALITE_COMPILE_CPUS", "1"),
        "pids": os.environ.get("HALITE_COMPILE_PIDS", "256"),
        # "none" keeps compilation offline. Set to "bridge" to let install.sh
        # or `go build` with a go.mod download dependencies.
        "network": os.environ.get("HALITE_COMPILE_NETWORK", "none"),
    },
    "game": {
        "memory": os.environ.get("HALITE_GAME_MEMORY", "350m"),
        "cpus": os.environ.get("HALITE_GAME_CPUS", "1"),
        "pids": os.environ.get("HALITE_GAME_PIDS", "64"),
        "network": "none",
    },
}


def docker_run_args(bot_dir, mode):
    """Base `docker run` argv for a sandbox that mounts bot_dir at the same path.

    bot_dir must be a path that exists identically on the Docker host, because
    the worker talks to the host's Docker daemon (see docker-compose.yml).
    """
    lim = LIMITS[mode]
    return [
        "docker", "run", "--rm", "-i",
        "--label", LABEL,
        "--network", lim["network"],
        "--memory", lim["memory"], "--memory-swap", lim["memory"],
        "--cpus", lim["cpus"],
        "--pids-limit", lim["pids"],
        "--user", SANDBOX_USER,
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--read-only",
        "--tmpfs", "/tmp:rw,exec,size=512m",
        "-v", "%s:%s" % (bot_dir, bot_dir),
        "-w", bot_dir,
        IMAGE,
    ]


def cleanup():
    """Force-remove any of this worker's sandbox containers that are still around."""
    ids = subprocess.run(
        ["docker", "ps", "-aq", "--filter", "label=" + LABEL],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    ).stdout.decode().split()
    if ids:
        subprocess.run(["docker", "rm", "-f"] + ids,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    # Used by runGame.sh: `python3 sandbox.py game-cmd <dir>` prints a quoted
    # command line, `python3 sandbox.py cleanup` removes leftovers.
    import shlex
    import sys

    if sys.argv[1] == "game-cmd":
        print(" ".join(shlex.quote(a) for a in docker_run_args(sys.argv[2], "game")))
    elif sys.argv[1] == "cleanup":
        cleanup()
