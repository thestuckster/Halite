# Halite

[![Travis Badge](https://travis-ci.org/HaliteChallenge/Halite.svg?branch=master)](https://travis-ci.org/HaliteChallenge/Halite)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](https://raw.githubusercontent.com/HaliteChallenge/Halite/master/LICENSE)

Halite is a programming competition. Contestants write bots to play an original multi-player turn-based strategy game played on a rectangular grid. For more information about the game, visit [our website](http://halite.io).

## Self-hosting on one VPS (this fork)

This fork runs a small Halite competition on a single server with Docker Compose.
Bots can be written in **TypeScript, JavaScript, Go, or Python**.

**Full instructions: [DEPLOY.md](DEPLOY.md)** (setup, operations, backups, configuration, troubleshooting).

What runs: Caddy (HTTPS) → the original PHP site (on `php:5.6-apache`) → MariaDB,
MinIO in place of S3, and one worker that compiles bots and plays games, each bot in
its own locked-down container (no network, read-only filesystem, unprivileged user,
memory/CPU/process limits).

**Server:** any x86-64 Linux VPS with Docker Engine and the Compose plugin. 4 vCPU and
8 GB RAM is plenty for a few dozen players.

1. Point your domain's DNS at the server, then:
   ```sh
   git clone -b vps-lite https://github.com/thestuckster/Halite.git && cd Halite
   SITE_URL=https://YOUR_DOMAIN ./deploy/setup.sh     # prints the invite code
   docker compose up -d --build
   ```
   No domain yet? Use `SITE_URL=http://SERVER_IP` (plain HTTP).
2. Send friends the site and the invite code. They click **Sign in → Create an account**,
   download a starter package, and upload a zip of their bot.
   The worker starts matches once at least two bots have compiled.

Accounts are plain username/password (bcrypt via PHP's `password_hash`), gated by the
invite code in `halite.ini` under `[auth]`. Players change their password on the
**Account** page; if someone forgets theirs, run `./deploy/reset-password.sh USERNAME`
on the server and send them the printed password.

`setup.sh` writes `.env` and `halite.ini` (both git-ignored) with generated passwords.
Useful knobs:

| Setting | Where | Default |
| --- | --- | --- |
| Let `install.sh` / Go modules download dependencies during compilation | `HALITE_COMPILE_NETWORK=bridge` in `.env` | `none` (offline) |
| Bot memory / CPU per game | `HALITE_GAME_MEMORY`, `HALITE_GAME_CPUS` on the worker | `350m`, `1` |
| Email notifications | `[email] smtpHost` etc. in `halite.ini` | off (on-site notifications only) |
| Pause submissions or games | `[compState] closeSubmissions` / `noGameTasks` | `0` |

Logs: `docker compose logs -f worker web`. MinIO console: `ssh -L 9001:localhost:9001 YOUR_SERVER`,
then <http://localhost:9001> with `S3_ACCESS_KEY` / `S3_SECRET_KEY` from `.env`.

**Security note:** the worker container mounts the host's Docker socket so it can start
sandboxes, which makes it root-equivalent on the host. Player code never runs in it,
only in the sandbox containers. Don't run anything else you care about on the same server.

### What changed from upstream

- Languages trimmed to TypeScript (new starter kit), JavaScript, Go and Python
  (`worker/compiler.py`, `worker/sandbox.Dockerfile`, `airesources/`).
- Compilation and games run with hardened `docker run` flags (`worker/sandbox.py`);
  cleanup only removes this worker's own containers instead of every container on the host.
- S3 → MinIO via a configurable endpoint; replays are served through `api/web/replay`
  instead of a public bucket.
- GitHub OAuth replaced by invite-code sign-up and username/password accounts
  (`login.php`, `account.php`, `UserAuth` table); avatars are generated initials.
- Site URL and SMTP are read from `halite.ini` instead of being hardcoded; EC2
  autoscaling, Google Analytics and the Discourse forum hooks are gone.

## Contributing

See [the Contributing Guide](CONTRIBUTING.md).

## Questions

See [the Forums](http://2016.forums.halite.io) and [our Discord chat](https://discordapp.com/invite/rbVDB4n).

## Authors

Halite was primarily created by [Ben Spector](https://github.com/Sydriax) and [Michael Truell](https://github.com/truell20) for Two Sigma during their summer 2016 internship. 

Many others contributed to Halite's developement, including [Matt Adereth](https://github.com/adereth), [Trammell Hudson](https://github.com/osresearch), and Jaques Clapauch from Two Sigma and [Arnaud Sahuguet](https://github.com/sahuguet) and [Scot Spinner](https://github.com/awesomescot) from Cornell Tech. Halite's participants, including [Nick Malaguti](https://github.com/nmalaguti), [Travis Erdman](https://github.com/erdman), and [Janzert](https://github.com/janzert), have also been instrumental to the project.
