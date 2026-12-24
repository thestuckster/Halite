# Deploying Halite on a VPS

How to run this fork of Halite on a single server for a small group of friends.
Everything here applies to the `vps-lite` branch of
[thestuckster/Halite](https://github.com/thestuckster/Halite/tree/vps-lite).

- [What you get](#what-you-get)
- [Before you start](#before-you-start)
- [First deploy](#first-deploy)
- [Inviting players](#inviting-players)
- [Day-to-day operations](#day-to-day-operations)
- [Configuration reference](#configuration-reference)
- [How it fits together](#how-it-fits-together)
- [Security notes](#security-notes)
- [Troubleshooting](#troubleshooting)
- [Problems hit in production, and their fixes](#problems-hit-in-production-and-their-fixes)
- [What changed from upstream](#what-changed-from-upstream)

---

## What you get

- The original 2016 Halite website: leaderboard, replays, profiles and bot uploads.
- Bots in **TypeScript, JavaScript, Go, or Python**, with starter packages for each on
  the Downloads page.
- Username/password accounts. Signing up needs an invite code that you hand out.
- One worker that compiles uploaded bots and runs matches continuously. Every bot
  runs in its own locked-down container.
- HTTPS through Caddy, with certificates handled automatically.

## Before you start

**Server**
- An x86-64 Linux VPS (Ubuntu 22.04/24.04 or Debian 12 are fine).
- 4 vCPU and 8 GB RAM is plenty for a few dozen players; 2 vCPU / 4 GB works for a
  handful. Games are CPU-bound, so CPU is what sets how fast matches come in.
- 20 GB of disk or more. The images take a few GB, and replays add up over time.
- Use a server dedicated to this. See [Security notes](#security-notes).

**Software**
- Docker Engine with the Compose plugin. On a fresh Ubuntu/Debian box:
  ```sh
  curl -fsSL https://get.docker.com | sh
  ```
- `git` and `openssl` (usually already installed).

**Network**
- Ports **80** and **443** open to the internet. Caddy needs both to get and renew
  certificates.
- Optional: a domain (or subdomain) with an A record pointing at the server. Without
  one you can run on plain HTTP by IP address.

## First deploy

```sh
git clone -b vps-lite https://github.com/thestuckster/Halite.git
cd Halite

# Writes .env and halite.ini with random passwords, and prints the invite code.
SITE_URL=https://halite.example.com ./deploy/setup.sh

docker compose up -d --build
```

The first build takes a while (roughly 5–15 minutes, depending on the server). It
builds the website image, the worker image and the bot sandbox image.

**Without a domain**, use the server's IP over plain HTTP:

```sh
SITE_URL=http://203.0.113.10 ./deploy/setup.sh
```

**To choose the invite code yourself** instead of getting a random one:

```sh
SITE_URL=https://halite.example.com INVITE_CODE=pizzafriday ./deploy/setup.sh
```

Invite codes are letters and digits only.

**Where things go on the host**

| What | Where |
| --- | --- |
| Secrets and settings | `.env` and `halite.ini` in the repo folder (both git-ignored) |
| Worker scratch space | `/srv/halite/worker` (change with `HALITE_ROOT=... ./deploy/setup.sh`) |
| Database | Docker volume `halite_db_data` |
| Uploaded bots, replays, error logs | Docker volume `halite_bot_storage` |
| HTTPS certificates | Docker volume `halite_caddy_data` |

`setup.sh` refuses to run if `.env` or `halite.ini` already exist, so it can't
overwrite your secrets by accident.

**Check it came up**

```sh
docker compose ps                # caddy, web, db and worker should be "running";
                                 # sandbox exits once its image is built, which is expected
docker compose logs -f worker    # should print "No task available ... Sleeping..." every few seconds
```

Then open the site, create an account with the invite code, and upload a starter
package as a test (see below).

## Inviting players

Send your friends:
1. The site URL.
2. The invite code.
3. These steps:
   - Click **Sign in**, then fill in **Create an account**.
   - Download a starter package from **Downloads**.
   - Zip up the bot and click **Submit** in the navbar. The main file must be named
     `MyBot.ts`, `MyBot.js`, `MyBot.go` or `MyBot.py`.
   - Compile errors show up as a notification on the site.

Matches start once **at least two bots** have compiled. Ratings use TrueSkill, as on
the original site.

**Bot rules players should know**

| | |
| --- | --- |
| Languages | Node.js 22 + TypeScript 5 (ES2020, CommonJS), Go 1.23, Python 3.11 with numpy and scipy |
| TypeScript | Compiled with `tsc` to `MyBot.js`. If a zip has both `MyBot.ts` and `MyBot.js`, the `.ts` is used. A `tsconfig.json` in the zip is ignored. |
| Go | Built with `go build`. Uses the bot's `go.mod` if present, otherwise the starter kit's GOPATH layout. |
| Dependencies | No internet during compilation by default, so dependencies go in the zip (`node_modules/`, Go `vendor/`, or `pip install --target .`). |
| Per bot, per game | 350 MB RAM, 1 CPU, 64 processes, no network |
| Time limits | 30 s to initialize, 1.5 s per turn |
| Zip size | 20 MB max |
| stdout | Reserved for talking to the game. Debug output goes to a log file or stderr. |

**Accounts**
- Players change their own password on the **Account** page (navbar, when signed in).
- Forgotten password: run this on the server and send them the result:
  ```sh
  ./deploy/reset-password.sh THEIR_USERNAME
  ```
- To stop new sign-ups, change or blank out `inviteCode` in `halite.ini`. Existing
  accounts keep working, and no restart is needed.

## Day-to-day operations

**Health check**

```sh
docker compose ps                                   # web, db, caddy, worker running
docker compose logs --tail 20 worker                # recent tasks; games should be flowing
ps -eo stat | grep -c '^Z'                          # zombie processes: should stay near 0
docker compose exec worker sh -c 'ls /proc | grep -c "^[0-9]"'   # worker's processes: tens, not thousands
```

**Logs**
```sh
docker compose logs -f worker     # compiles and games
docker compose logs -f web        # PHP / Apache errors
docker compose logs -f caddy      # HTTPS, certificates
```

**Pausing**

Set these in `halite.ini` (no restart needed):

```ini
[compState]
closeSubmissions = 1   ; reject new uploads
noGameTasks = 1        ; stop scheduling new games
```

**Updating to the latest code**
```sh
git pull
docker compose up -d --build
```

**Restarting / stopping**
```sh
docker compose restart worker
docker compose down          # stops everything, keeps data
docker compose down -v       # stops everything and DELETES all data (accounts, bots, replays)
```

**Adding a worker**

One worker runs one game or compile at a time. Each game runs up to 6 bots at one CPU
apiece, so a second worker only makes sense with more than 4 vCPUs; otherwise bots start
timing out. To add one, copy the `worker` block in `docker-compose.yml` as `worker2`, without
its `build:` line, and give it its own `ipv4_address` (`172.30.0.51`), `HALITE_WORK_DIR`
(`${HALITE_ROOT}/worker2`), `HALITE_WORKER_ID` (`worker-2`) and work-folder volume. Then
register its IP and start it:

```sh
docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" Halite' <<'SQL'
INSERT INTO Worker (apiKey, ipAddress) SELECT apiKey, '172.30.0.51' FROM Worker WHERE ipAddress = '172.30.0.50';
SQL
docker compose up -d
```

Workers claim compiles atomically and each requeues only its own, so they never step on
each other.

**Backups**
```sh
# Database (accounts, ratings, game history)
docker compose exec -T db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" Halite' > halite-$(date +%F).sql

# Uploaded bots, replays and error logs
docker run --rm -v halite_bot_storage:/data -v "$PWD":/out alpine \
    tar czf /out/halite-storage-$(date +%F).tgz -C /data .
```

Also keep a copy of `.env` and `halite.ini`, since they hold the passwords for both.

Restoring the database:

```sh
docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" Halite' < halite-YYYY-MM-DD.sql
```

**Browsing stored files**

Files are kept as `<bucket>/<key>` inside the `halite_bot_storage` volume. For example,
`halitebotbucket/1000` is user 1000's compiled bot, and `halitereplaybucket/` holds
the gzipped replays.

```sh
docker compose exec web ls /var/www/storage/halitereplaybucket | head
```

**Database shell**
```sh
docker compose exec db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" Halite'
```

**Disk usage**

Replays accumulate over time. The site keeps at most 600,000 game rows in the
database, but replay files aren't deleted. Check with `docker system df -v`. To
delete replays older than 90 days:

```sh
docker compose exec web find /var/www/storage/halitereplaybucket -name '*.hlt' -mtime +90 -delete
```

## Configuration reference

### `.env` (read by Docker Compose)

| Variable | Meaning |
| --- | --- |
| `SITE_ADDRESS` | What Caddy serves: your domain (automatic HTTPS) or `:80` (plain HTTP) |
| `HALITE_ROOT` | Host folder for the worker's scratch space (`/srv/halite` by default) |
| `DB_PASSWORD`, `DB_ROOT_PASSWORD` | MariaDB passwords |
| `WORKER_API_KEY` | Worker credential, an integer up to 16777215 (must match `[hce] apiKey`) |
| `HALITE_COMPILE_NETWORK` | `none` (default) or `bridge` to allow internet during compilation |

Changes to `.env` take effect after `docker compose up -d`.

**Optional worker limits.** Add these under `worker: environment:` in
`docker-compose.yml`:

| Variable | Default |
| --- | --- |
| `HALITE_GAME_MEMORY` / `HALITE_GAME_CPUS` / `HALITE_GAME_PIDS` | `350m` / `1` / `64` |
| `HALITE_COMPILE_MEMORY` / `HALITE_COMPILE_CPUS` / `HALITE_COMPILE_PIDS` | `1g` / `1` / `256` |

### `halite.ini` (read by the website and the worker)

| Section | Key | Meaning |
| --- | --- | --- |
| `[site]` | `url` | Public URL; used for redirects |
| `[auth]` | `inviteCode` | Needed to create an account |
| `[database]` | `hostname`, `username`, `password`, `name` | Don't change unless you move the DB. `name` must stay `Halite`. |
| `[storage]` | `path` | Where bot zips, replays and error logs are kept inside the web container. Leave as `/var/www/storage`, the mounted volume. |
| `[email]` | `smtpHost`, `smtpPort`, `smtpEncryption`, `username`, `password`, `email` | Optional email notifications. Leave `smtpHost` empty to keep them on-site only. |
| `[hce]` | `apiKey`, `managerURL`, `secretFolder` | Worker settings. Keep these values unquoted (Python reads them too). |
| `[compState]` | `closeSubmissions`, `noGameTasks` | Pause switches (see above) |

The website re-reads `halite.ini` on every request. The worker reads it at startup,
so after editing `[hce]` run `docker compose restart worker`.

## How it fits together

```
 browser ──HTTPS──▶ caddy ──▶ web (PHP 5.6 + Apache) ──▶ db (MariaDB 10.11)
                               │        ▲
                    bot_storage│        │ /api/manager (internal only)
                        volume ▼        │
                                      worker ──docker.sock──▶ sandbox containers
                                                              (one per bot, per compile/game)
```

- **caddy**: TLS termination and reverse proxy. It blocks `/api/manager/*` from the
  internet, since that API is only for the worker.
- **web**: the original PHP site, unmodified where possible, on the official
  `php:5.6-apache` image. Also runs the TrueSkill rating scripts, using a standalone
  Python 3.12 copied in at build time. The image is Debian 9, so the PHP packages, the
  download zips and Python are all built in separate stages on current images
  (`deploy/web/Dockerfile`).
- **db**: MariaDB, run in non-strict SQL mode because the 2016 code depends on it.
  Initialized from `website/sql/schema.sql`, `deploy/mysql/02-worker.sh` (registers the
  worker) and `deploy/mysql/03-auth.sql` (accounts table).
- **bot_storage** (volume): the original site kept bots and replays in four S3
  buckets. Here the web container stores them as files instead, through a small class
  (`website/api/LocalObjectStore.php`) with the same methods the old code calls. The
  worker never touches it directly: it downloads and uploads through the manager API.
- **worker**: polls the site for compile and game tasks. It doesn't run player code
  itself. For each bot it starts a container from the `halite-sandbox` image on the
  host's Docker daemon. It runs under a real init (`init: true`) so the processes the
  game engine kills get cleaned up, and `pids_limit` caps it in case anything leaks.
- **sandbox**: a build-only service that makes sure the `halite-sandbox:latest` image
  exists, then exits.

The site only accepts a worker if its API key and its IP (fixed at `172.30.0.50` on the
Compose network) match a row in the `Worker` table.

## Security notes

This setup is reasonable for a group of friends. It is not hardened for strangers.

- **The worker container is effectively root on the host.** It mounts
  `/var/run/docker.sock` so it can start sandboxes. Player code never runs in it, but
  don't put anything else you care about on this server. Its process count is capped
  (`pids_limit: 4096`), so a leak there can't starve the rest of the host.
- **The worker never trusts a bot folder.** Untrusted code can write to it (the upload,
  then `install.sh` and the compiler in the sandbox), so after every sandbox run the
  worker deletes anything that isn't a plain file or directory, and its own reads and
  writes there refuse to follow symlinks. Uploads are unpacked by the worker itself:
  only regular files with safe relative paths, no symlinks, no setuid bits.
- **The worker's code can't be changed at runtime.** It runs from the image on a
  read-only root filesystem; only its scratch folder (wiped at every start) and `/tmp`
  are writable.
- **Bot sandboxes** run as the unprivileged `nobody` user with:
  - a read-only root filesystem (only the bot's folder and a 512 MB `/tmp` are writable);
  - all Linux capabilities dropped and `no-new-privileges`;
  - no network (unless you set `HALITE_COMPILE_NETWORK=bridge`, which affects
    compilation only);
  - memory, CPU and process-count limits.

  There's no disk quota on the bot's own folder, so a malicious bot could fill the disk.
- **Accounts:** passwords are hashed with bcrypt (`password_hash`). Hashes are kept in a
  separate `UserAuth` table, so they never appear in the user data the site sends to
  browsers. A failed login or a wrong invite code costs one second, which slows
  guessing. Session cookies are HttpOnly.
- **The 2016 PHP code** builds SQL by string concatenation in many places and runs on an
  end-of-life PHP version. Only share the invite code with people you trust.
- **Keep the host patched**, and consider a firewall that only allows 22, 80 and 443:
  ```sh
  ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw enable
  ```

## Troubleshooting

**The worker log shows `Task call null`.**
Normal, not an error: the site randomly picks how many players each game has, and when it
can't fill that many seats from active bots it hands out no task that round. The worker
logs "No task available" and asks again two seconds later.

**The worker log repeats `Error on get task`, or `Task call Not valid worker`.**
The site isn't accepting the worker. Check that `WORKER_API_KEY` in `.env` equals
`apiKey` under `[hce]` in `halite.ini`, and that the `Worker` table has that key with IP
`172.30.0.50`:

```sh
docker compose exec db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" Halite -e "SELECT * FROM Worker"'
```

**`db` keeps restarting with `COLLATION 'utf8mb4_general_ci' is not valid for CHARACTER SET 'latin1'`.**
An earlier version of this branch passed `--character-set-server=latin1` to MariaDB, which
conflicts with the official image's default collation. Pull the latest `vps-lite` and run
`docker compose up -d`. The database never got as far as initializing, so no data is lost
and no reset is needed.

**The site says "There seems to be a problem with our database".**
Check `docker compose logs db`, and that `[database] name` in `halite.ini` is `Halite`
(capital H).

**Database changes don't seem to apply, or the init scripts didn't run.**
MariaDB only runs the scripts in `/docker-entrypoint-initdb.d` on an empty data volume.
To apply the accounts table to an existing database:

```sh
docker compose exec -T db sh -c 'mariadb -uroot -p"$MARIADB_ROOT_PASSWORD" Halite' < deploy/mysql/03-auth.sql
```

If the database was created by the first version of this branch (before the
`halite` → `Halite` name fix), the simplest fix is to start fresh:
`docker compose down -v && docker compose up -d --build`. This deletes all data.

**A bot is stuck on "compiling" and never gets a success or failure notification.**
The worker claimed the compile and never reported back. Upstream Halite had several ways to
do that (a crash while uploading the compiled bot, a worker restart mid-compile); they're
fixed on `vps-lite`, and the worker now puts interrupted compiles back in the queue every
time it starts. To unstick one:

```sh
docker compose restart worker
docker compose logs -f worker      # look for "Requeued 1 interrupted compile(s)"
```

**Every game fails with `runGame.sh: No such file or directory`.**
Fixed on `vps-lite`: a compile that failed while zipping the compiled bot used to leave the
worker in the wrong folder. Pull, rebuild the worker, and it recovers.

**Uploads fail or bots never compile.**
`docker compose logs worker` shows the compile output. Common causes:
- The main file isn't named `MyBot.*`.
- The bot needs a package that isn't in the zip (compilation is offline by default).
- The sandbox image is missing: run `docker compose build sandbox`.

**Games stop, and error logs show `pthread_create failed: Resource temporarily unavailable`.**
The host ran out of processes/threads. Older versions of this branch leaked two zombie
processes per bot per game in the worker container (the engine kills bots without
reaping them, and the container had no init process to do it). Fixed by `init: true` on the
worker in `docker-compose.yml`. To recover, free the zombies first, then update:

```sh
docker compose restart worker          # recreating the container clears its zombies
git pull && docker compose up -d --build worker
```

To check for a leak: `ps -eo stat | grep -c '^Z'` on the host should stay near 0.

**Bots time out in every game.**
Each bot gets 30 s to start and 1.5 s per turn, and container startup counts against
that. On a very small or overloaded VPS, check `docker stats` while a game runs.

**The certificate isn't issued.**
DNS must point at the server and ports 80 and 443 must be reachable. See
`docker compose logs caddy`.

**The web image fails with `exit code: 100` on an `apt-get` step.**
That came from an earlier version of this branch, which ran apt on the Debian 9 base of
`php:5.6-apache`; Debian 9's package archive no longer works reliably. Pull the latest
`vps-lite`: the web image no longer runs apt on that base at all.

**The web image fails to build at `composer install`.**
The only Composer package left is SwiftMailer 5, which supports PHP 5.6. If a release
ever breaks that, pin it in `website/composer.json` (for example
`"swiftmailer/swiftmailer": "5.4.12"`) and rebuild.

## Problems hit in production, and their fixes

This branch has run on a real server since 2026-12-18. These are the problems that came
up there, all fixed on `vps-lite`. If you deployed an older commit, `git pull` and
`docker compose up -d --build` picks up every fix.

| Symptom | Cause | Fix |
| --- | --- | --- |
| `pull access denied for minio/minio` | MinIO, Inc. withdrew its public Docker images (Sep 2026) | Bots and replays stored on a local volume; no MinIO |
| Web image fails with `exit code: 100` | `apt` against Debian 9's dead archive in `php:5.6-apache` | Web image built without apt on its Debian 9 base |
| `db` restarts every minute; sign-in "doesn't work" | `--character-set-server=latin1` clashes with the MariaDB image's collation | Flag removed |
| `session_start(): Cannot send session cache limiter` | PHP output buffering off in the stock image | `output_buffering` on; PHP errors logged, not shown |
| A bot stuck on "compiling" forever, no notification | Upload/report errors after a compile were swallowed; a 1970-timestamped zip made zipping the built bot fail | Result always reported; old timestamps clamped; interrupted compiles requeued at worker start |
| Every game fails with `runGame.sh: No such file` | The failed zip left the worker in a deleted folder | Zip helper restores its folder; worker resets it before each task |
| A player's bot rewrote game results (reported responsibly by the player, 2026-12-24) | `install.sh` planted symlinks in the compile folder; the root worker then wrote `run.sh` and the compiled zip through them, overwriting `runGame.sh` and planting a zipapp it ran as root | Bot folders scrubbed after every sandbox run; no-follow file access; safe unpacking; compiled zip written outside the bot folder; read-only worker code |
| Games stop; error logs show `pthread_create failed` | Engine kills bots without reaping them; with no init in the container, 2 zombie processes per bot per game piled up until the host ran out | `init: true` and `pids_limit` on the worker; broken games are no longer scored |

## What changed from upstream

- **Languages** trimmed to TypeScript (new starter kit), JavaScript, Go and Python
  (`worker/compiler.py`, `worker/sandbox.Dockerfile`, `airesources/`).
- **Sandboxing** hardened (`worker/sandbox.py`, `worker/runGame.sh`):
  - cleanup only removes this worker's own containers (upstream removed every
    container on the host);
  - compile errors now reach players (upstream silently swallowed many of them).
- **Storage**: S3 replaced by files on a local Docker volume (`LocalObjectStore.php`),
  so the AWS SDK and an extra storage service aren't needed. (MinIO was the first
  plan, but MinIO, Inc. withdrew its public Docker images in September 2026.) Replays
  are served through `api/web/replay` instead of a public bucket.
- **Accounts**: GitHub OAuth replaced by invite-code sign-up and username/password
  accounts (`login.php`, `account.php`, `UserAuth`). Avatars are generated initials.
- **Configuration**: the site URL, invite code and SMTP come from `halite.ini` instead
  of being hard-coded.
- **Worker reliability** (`worker/worker.py`, `worker/backend.py`, `ManagerAPI.php`):
  - a compile always reports a result, so no bot can be stuck on "compiling";
  - compiles are claimed atomically, and a restarting worker requeues only its own
    interrupted ones, so it's safe to run more than one worker;
  - every request to the site has a timeout;
  - games the server broke (a sandbox couldn't start, or every bot failed) are
    discarded instead of scored;
  - the worker runs under a real init with a process limit, so it can't leak
    processes until the host starves;
  - the worker treats bot folders as hostile (no symlink following, scrubbed after
    every sandbox run, safe unpacking) and runs its own code read-only;
  - `install.sh` runs as `sh install.sh`, so it works even if the zip didn't mark it
    executable.
- **Removed**: the AWS SDK, EC2 autoscaling, the Discourse forum hooks, and the original site's
  Google Analytics tag.
- **Deployment**: Docker Compose stack, `deploy/setup.sh` and
  `deploy/reset-password.sh`.
