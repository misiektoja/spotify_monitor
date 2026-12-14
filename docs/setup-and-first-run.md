---
description: "Run the spotify_monitor setup wizard, save your Spotify login and notification credentials and start monitoring a friend for the first time."
---

# Setup & First Run

<a id="run-the-setup-wizard"></a>
## Run the setup wizard

Already installed? Run the setup command below for your installation and follow the prompts. Otherwise, start with [Installation](installation.md).

For Friend Activity, setup asks who to monitor, how to connect to Spotify and which alerts and output files you want. You can review your answers before saving. Regular settings go in `spotify_monitor.conf` and private values go in `.env`. Keep `.env` private.

Press Enter to accept a default or Ctrl+C to cancel. Cancelling before saving leaves your files untouched. Cancelling after saving keeps the saved settings. For changes to an existing setup, see [Configuration File](configuration.md#configuration-file).

After saving, follow the offered Doctor checks and monitoring steps.

=== "PyPI"

    ```sh
    spotify_monitor --setup
    ```

=== "Manual Python script on macOS or Linux"

    ```sh
    python3 spotify_monitor.py --setup
    ```

=== "Manual Python script on Windows"

    ```powershell
    python spotify_monitor.py --setup
    ```

=== "Docker image on macOS or Windows"

    ```sh
    docker run --rm --pull=always -it --init -v "${PWD}:/data:z" misiektoja/spotify-monitor:latest --setup
    ```

=== "Docker image on Linux"

    ```sh
    docker run --rm --pull=always -it --init --user "$(id -u):$(id -g)" -v "$PWD:/data:z" misiektoja/spotify-monitor:latest --setup
    ```

=== "Docker Compose"

    Run setup from the directory used during installation. You do not need to download `docker-compose.yml` again.

    On a native Linux container engine, run these shell commands in the same terminal immediately before setup unless the variables are already set there or you saved the numeric values in the Compose `.env` file during installation. For permanent project values, use the numeric `.env` form under [Install with Docker Compose](installation.md#install-with-docker-compose). Docker-compatible runtimes on macOS and Windows should skip this export block.

    ```sh
    export SPOTIFY_MONITOR_UID="$(id -u)"
    export SPOTIFY_MONITOR_GID="$(id -g)"
    ```

    Then run setup by itself:

    ```sh
    docker compose run --rm --pull=always spotify_monitor --setup
    ```

In friend activity mode, a **target** is the Spotify user whose activity you want to monitor. The **monitoring account** is the Spotify account represented by your saved login cookie or client credentials. The target must share listening activity with the monitoring account, either with all followers, which requires the monitoring account to follow the target, or with selected people that include it. They are normally different accounts.

The wizard recommends importing the monitoring account's saved Firefox login. On macOS and Linux it can also import from Chrome, Brave or Chromium. Those three browsers require the optional `pycookiecheat` package. If it is missing, the wizard can install it in a local Python installation. The login menu reports how many profiles of each browser hold a current Spotify login, so the choice is not blind. If an import does not complete, the wizard offers to retry it, to import from a different browser or to enter the cookie privately.

Container setup destinations must stay inside `/data`, which is the host directory mounted for setup. Files saved there remain on your computer after the container stops.

After saving authentication, the wizard checks whether the target shares listening activity with the monitoring account. It reads the follow state only when the target is not visible and offers to follow it only when the monitoring account does not. The follow request is sent only after you confirm. If only the other [Friend Activity backend](configuration.md#friend-activity-backend) lists the target, the wizard offers to switch to that backend and saves it in the configuration file.

With a saved target, running Spotify Monitor without a target starts monitoring that user. If no target is saved, an interactive no-argument run offers setup.

### Set up Last.fm scrobble health instead

Spotify's six-month re-authorization requirement can disconnect Spotify Scrobbling. Last.fm currently shows only a website banner and sends no explicit email warning, so the problem can remain unnoticed when someone rarely opens the website.

Use the focused setup wizard to configure independent console, email or webhook alerts:

```sh
spotify_monitor --setup-scrobble-health
```

The setup wizard asks for the Last.fm username and API key, links to [Last.fm API account management](https://www.last.fm/api/accounts) and guides you through a user-owned app in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard). From 1 December 2026 the Last.fm account that owns the API key needs [Last.fm Pro](configuration.md#lastfm-api-key).

New Spotify apps start on the Personal tier, which requires the app owner to have Spotify Premium. Create or open an app, add the recommended `http://127.0.0.1:8888/callback` redirect URI, select Web API in the API/SDKs section and save the app before copying its Client ID. The wizard uses this redirect automatically instead of asking you to choose one. A Client Secret is not needed. Spotify Monitor requests only `user-read-recently-played` through PKCE. Authorize the Spotify account whose completed plays should be checked.

The wizard saves settings in `spotify_monitor_scrobble_health.conf` and private values in `.env.scrobble_health`, keeping them separate from Friend Activity. Use `--config-file` or `--env-file` to choose other files.

To enter or replace only `LASTFM_API_KEY` through a hidden prompt, run `spotify_monitor --set-lastfm-credentials`. It saves only the API key in `.env.scrobble_health` by default because scrobble health does not need the Last.fm shared secret.

To grant access again after the Spotify authorization expires or is revoked, run:

```sh
spotify_monitor --authorize-scrobble-health
```

Saved configuration or dotenv files are optional. For a one-off or externally managed run, select `--monitor-mode scrobble_health` then provide `--lastfm-username`, `--lastfm-api-key`, `--scrobble-client-id` and `--scrobble-refresh-token`. The redirect URI defaults to `http://127.0.0.1:8888/callback` and can be overridden with `--scrobble-redirect-uri`.

For Docker Compose use `docker compose run --rm spotify_monitor --setup-scrobble-health`. For a direct Docker image replace `--setup` in the matching command above with `--setup-scrobble-health`.

The macOS shell and Windows PowerShell examples use `${PWD}`. In Windows Command Prompt replace `${PWD}` with `%cd%`. Windows hosts must use Linux containers. The `:z` suffix is for hosts that use SELinux. If your Docker-compatible runtime reports that it is invalid, remove only `:z`.

<a id="before-you-start"></a>
## Before you start

Spotify only shows a person's listening activity when that person shares it with the account used by Spotify Monitor, in one of two ways:

1. With **all followers**: the account used by Spotify Monitor must follow the person you want to monitor.
2. With **selected people**: the person selects the account used by Spotify Monitor. Following is not required.

The setup wizard checks whether the target shares listening activity with that account and offers to follow the target only when it is neither visible nor followed. It can send the follow request after you confirm. To follow manually, open the target's profile in the Spotify desktop or mobile app. You can use **Share** > **Copy link to profile** and paste the complete link into the wizard. You do not need to extract the user ID. See [Following the Monitored User](configuration.md#following-the-monitored-user).

<a id="not-sure-which-command-you-need"></a>
## Not sure which command you need?

| I want to... | Run this |
| --- | --- |
| Set up Spotify Monitor for the first time | Use the setup command for your installation above |
| Start monitoring with existing authentication | `spotify_monitor <spotify_target>`, where the target is a complete profile URL, `spotify:user:` URI or user ID |
| Start the target saved in `TARGET_USER_URI_ID` | `spotify_monitor --config-file spotify_monitor.conf` or `docker compose up --no-log-prefix` |
| Check authentication, connectivity and one target | `spotify_monitor --doctor <spotify_target>` |
| List Spotify friends visible to the configured account | `spotify_monitor --list-friends` |
| Import a Spotify login from Firefox | Open [Spotify Web Player](https://open.spotify.com/) in Firefox, sign in then run `spotify_monitor --import-browser-cookie --browser firefox` |
| Most securely enter or replace a manually extracted `SP_DC_COOKIE` | Run `spotify_monitor --set-sp-dc` and enter `sp_dc` at the hidden prompt |
| Set up webhook alerts | Run the setup wizard and choose webhook alerts |
| Save a new webhook URL | Run `spotify_monitor --set-webhook-url` |
| Send a test webhook | Run `spotify_monitor --send-test-webhook` |

<a id="run-individual-commands"></a>
## Run Individual Commands

The examples below use PyPI. For a manual script, replace `spotify_monitor` with `python3 spotify_monitor.py` on macOS or Linux. Use `python spotify_monitor.py` on Windows and run it from the directory holding the script or give its full path. Docker users should copy the matching prefix under [Command Format by Installation Method](usage.md#command-format-by-installation-method).

<a id="save-a-spotify-login"></a>
### Save a Spotify login

To configure authentication without the wizard, first open [Spotify Web Player](https://open.spotify.com/) in Firefox and sign in to the monitoring account. Then import that browser login:

```sh
spotify_monitor --import-browser-cookie --browser firefox
```

If browser import is not available, use the [manual cookie extraction](configuration.md#manual-cookie-extraction) fallback.

For a manually extracted cookie, `--set-sp-dc` is the recommended and most secure entry method. The command reads `sp_dc` through a hidden prompt, so the value does not appear on screen or in the command line. It validates the cookie with Spotify before updating only `SP_DC_COOKIE`. If validation fails, it does not change the `.env` file. Replacing an existing cookie requires confirmation. Directly adding `SP_DC_COOKIE` to `.env` remains supported.

```sh
# PyPI install
spotify_monitor --set-sp-dc

# Manual Python script
python3 spotify_monitor.py --set-sp-dc

# Docker Compose
docker compose run --rm spotify_monitor --set-sp-dc --env-file /data/.env

# Docker image on macOS or Windows
docker run --rm -it --init -v "${PWD}:/data:z" misiektoja/spotify-monitor:latest --set-sp-dc --env-file /data/.env

# Docker image on Linux
docker run --rm -it --init --user "$(id -u):$(id -g)" -v "$PWD:/data:z" misiektoja/spotify-monitor:latest --set-sp-dc --env-file /data/.env
```

`--set-sp-dc` does not accept the cookie as a command-line value. Use `--env-file PATH` to select another `.env` file. Add `--config-file PATH` when its success output should preserve a nondefault configuration path. `--env-file none` is invalid because this command must save the validated cookie. The older `-u` and `--spotify-dc-cookie` options still work, but their values may appear in shell history or process listings.

<a id="save-notification-credentials"></a>
### Save notification credentials

The SMTP password is entered through a hidden prompt, checked against the mail server and saved as `SMTP_PASSWORD` in `.env`:

```sh
spotify_monitor --set-smtp-password
```

A webhook URL is the private address used to deliver notifications. Treat it like a password because anyone who has it may be able to post through it. Follow the [webhook setup steps](configuration.md#webhook-settings) then save the link with the command that matches your installation:

```sh
# PyPI install
spotify_monitor --set-webhook-url

# Manual Python script
python3 spotify_monitor.py --set-webhook-url

# Docker Compose
docker compose run --rm spotify_monitor --set-webhook-url --env-file /data/.env

# Docker image on macOS or Windows
docker run --rm -it --init -v "${PWD}:/data:z" misiektoja/spotify-monitor:latest --set-webhook-url --env-file /data/.env

# Docker image on Linux
docker run --rm -it --init --user "$(id -u):$(id -g)" -v "$PWD:/data:z" misiektoja/spotify-monitor:latest --set-webhook-url --env-file /data/.env
```

The link is entered through a hidden prompt and saved as `WEBHOOK_URL` in `.env`. This command only saves the link. It does not turn on webhook alerts or send a message. See [Webhook Settings](configuration.md#webhook-settings) to choose your alerts then run `spotify_monitor --send-test-webhook` to test them.

<a id="start-monitoring"></a>
### Start monitoring

Before monitoring, make sure the target shares listening activity with the account represented by your configured credentials. See [Following the Monitored User](configuration.md#following-the-monitored-user).

Start monitoring with a complete Spotify profile URL, a `spotify:user:` URI or a user ID. The first two PyPI examples use a positional target. The third uses a saved `TARGET_USER_URI_ID`:

```sh
spotify_monitor <spotify_target>
spotify_monitor "https://open.spotify.com/user/USER_ID"
spotify_monitor --config-file spotify_monitor.conf
```

For a [manual script](installation.md#install-the-manual-script):

```sh
python3 spotify_monitor.py <spotify_target>
```

For Docker Compose, use `/data` paths inside the container. If the target was saved by setup use the first command. Otherwise use the second form with any supported target:

```sh
docker compose up --no-log-prefix
docker compose run --rm spotify_monitor "https://open.spotify.com/user/USER_ID" --config-file /data/spotify_monitor.conf --env-file /data/.env
```

`docker compose up --no-log-prefix` uses the default `/data/spotify_monitor.conf` and `/data/.env` paths declared in `docker-compose.yml`. If setup saved either file under another `/data` path, use the explicit `docker compose run` command printed by setup.

For a direct `docker run` command on macOS or Windows PowerShell:

```sh
docker run --rm -it --init -v "${PWD}:/data:z" misiektoja/spotify-monitor:latest --config-file /data/spotify_monitor.conf --env-file /data/.env
docker run --rm -it --init -v "${PWD}:/data:z" misiektoja/spotify-monitor:latest "https://open.spotify.com/user/USER_ID" --config-file /data/spotify_monitor.conf --env-file /data/.env
```

These commands work in macOS shells and Windows PowerShell with a Docker-compatible runtime that provides the `docker` CLI. In Windows Command Prompt replace `${PWD}` with `%cd%`. On a native Linux container engine replace `${PWD}` with `$PWD` and add `--user "$(id -u):$(id -g)"` immediately after `--init`.

To see all supported command-line arguments and flags:

```sh
spotify_monitor --help
```

<a id="next-step"></a>
## Next Step

With authentication saved and a first run working, continue to [Configuration](configuration.md) for targets, Spotify login, SMTP and secrets. See [Usage](usage.md) for command formats, monitoring, container operation, notifications, playback and output.
