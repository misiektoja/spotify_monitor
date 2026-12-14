#!/usr/bin/env python3
"""
Author: Michal Szymanski <misiektoja-github@rm-rf.ninja>
v3.6.4

Tool implementing real-time tracking of Spotify friends music activity:
https://github.com/misiektoja/spotify_monitor/

Python pip3 requirements:

requests
python-dateutil
urllib3
pyotp (needed for web-player token generation)
python-dotenv (optional)
wcwidth (optional, measures wide characters correctly when TRUNCATE_CHARS is set)
Pillow (optional, needed only when NTFY_IMAGES attaches artwork to ntfy alerts)
spotipy (optional, used when legacy OAuth app credentials are configured)
pycookiecheat (optional, used for Chrome, Brave and Chromium cookie import)
colorama (optional, for better colours on Windows terminals)
"""

VERSION = "3.6.4"

# ---------------------------
# CONFIGURATION SECTION START
# ---------------------------

CONFIG_BLOCK = """
# Select one of two independent monitoring modes:
#   friend_activity - monitors a followed Spotify user's shared tracks, presence and sessions
#                     Run --setup to configure the target, Spotify authentication and notifications
#   scrobble_health - compares this Spotify account's completed plays with one Last.fm profile
#                     Run --setup-scrobble-health to configure Spotify, Last.fm and alerts
# Use --monitor-mode to override this value for one run
MONITOR_MODE = "friend_activity"

# Select the method used to obtain the Spotify access token
# Available options:
#   cookie - uses the sp_dc cookie to retrieve a token via the Spotify web endpoint (recommended)
#   client - uses captured credentials from the Spotify desktop client and a Protobuf-based login flow (for advanced users)
TOKEN_SOURCE = "cookie"

# Friend Activity source: "listening_activity" for live activity or "buddylist" for legacy completed plays
# Applies to monitoring, --list-friends, Doctor and cookie validation
# Override for one run with --friend-activity-backend
# Live activity reports track plays, pauses, skips, crossfades and songs on loop from feed timestamps
FRIEND_ACTIVITY_BACKEND = "listening_activity"

# Spotify user to monitor by raw ID, Spotify user URI or Spotify profile URL
# A positional command-line target overrides this value
TARGET_USER_URI_ID = ""

# Token refresh settings used by cookie mode and the anonymous metadata backend
# (to configure the alternative 'client' method, see the section at the end of this config block)
#
# - Log in to Spotify web client (https://open.spotify.com/) and retrieve your sp_dc cookie
#   (use your web browser's dev console or "Cookie-Editor" by cgagnier to extract it easily: https://cookie-editor.com/)
# - Provide the SP_DC_COOKIE secret using one of the following methods:
#   - Recommended and most secure for manual entry: run Spotify Monitor with --set-sp-dc to use a hidden prompt, validate the cookie and save it to ".env"
#   - Add it directly to ".env" file (SP_DC_COOKIE=...) for persistent use
#   - Set it as an environment variable (e.g. export SP_DC_COOKIE=...)
#   - Pass it at runtime with -u or --spotify-dc-cookie
#   - Fallback: hard-code it in the code or config file
SP_DC_COOKIE = "your_sp_dc_cookie_value"

# ----------------------------
# Optional Spotify Web API Credentials
# ----------------------------

# These settings enable the legacy Web API path for track and playlist metadata
# Spotify requires the owner of every Personal tier app to keep an active Premium subscription
# Do not create a new Spotify app only for this tool because the web-player backend already provides the required metadata
# Configure these values only for an app whose owner has Premium and that you have verified still supports the legacy endpoints
# Restricted or incomplete apps fall back automatically to the anonymous Spotify web-player backend
#
# To use a working app:
#   - Log in to Spotify Developer dashboard: https://developer.spotify.com/dashboard
#   - Open an app owned by an account with active Spotify Premium and verified legacy endpoint access
#   - Copy the 'Client ID' and 'Client Secret'
#
# Provide the SP_APP_CLIENT_ID and SP_APP_CLIENT_SECRET secrets using one of the following methods:
#   - Pass it at runtime with -r or --oauth-app-creds using SP_APP_CLIENT_ID:SP_APP_CLIENT_SECRET format
#   - Set it as an environment variable (e.g. export SP_APP_CLIENT_ID=...; export SP_APP_CLIENT_SECRET=...)
#   - Add it to ".env" file (SP_APP_CLIENT_ID=... and SP_APP_CLIENT_SECRET=...) for persistent use
#   - Fallback: hard-code it in the code or config file
#
# The tool automatically refreshes and caches the OAuth app access token when these credentials are configured
SP_APP_CLIENT_ID = "your_spotify_app_client_id"
SP_APP_CLIENT_SECRET = "your_spotify_app_client_secret"

# Path to cache file used to store OAuth app access tokens across tool restarts
# Set to empty to use in-memory cache only
SP_APP_TOKENS_FILE = ".spotify-monitor-oauth-app.json"

# ----------------------------
# Email Notifications
# ----------------------------

# SMTP settings for sending email notifications
# If left as-is, no email notifications will be sent
#
# Provide the SMTP_PASSWORD secret using one of the following methods:
#   - Set it as an environment variable (e.g. export SMTP_PASSWORD=...)
#   - Add it to ".env" file (SMTP_PASSWORD=...) for persistent use
# Fallback:
#   - Hard-code it in the code or config file
SMTP_HOST = "your_smtp_server_ssl"
SMTP_PORT = 587
SMTP_USER = "your_smtp_user"
SMTP_PASSWORD = "your_smtp_password"
SMTP_SSL = True
SENDER_EMAIL = "your_sender_email"
RECEIVER_EMAIL = "your_receiver_email"

# Whether to send an email when the user becomes active
# Can also be enabled via the -a flag
ACTIVE_NOTIFICATION = False

# Whether to send an email when the user goes inactive
# Can also be enabled via the -i flag
INACTIVE_NOTIFICATION = False

# Whether to send an email when a monitored track, playlist or album plays
# Can also be enabled via the -t flag
TRACK_NOTIFICATION = False

# Whether to send an email on every song change
# Can also be enabled via the -j flag
SONG_NOTIFICATION = False

# Whether to send an email when user plays a song on loop
# Triggered if the same song is played more than SONG_ON_LOOP_VALUE times
# Can also be enabled via the -x flag
SONG_ON_LOOP_NOTIFICATION = False

# Whether to send an email on errors and the recovery alert that follows once the failure clears
# Can also be disabled via the -e flag
ERROR_NOTIFICATION = True

# Whether to send email alerts when Spotify scrobbles are missing or start appearing again
# Applies only in scrobble health mode
# Can also be enabled via --notify-scrobble-health or disabled via --no-scrobble-health-notify
SCROBBLE_HEALTH_NOTIFICATION = True

# ----------------------------
# Webhook Notifications
# ----------------------------

# Master switch for webhook notifications through Discord or ntfy
# Event settings below select which notifications are sent
# Can also be enabled via the --webhook flag
WEBHOOK_ENABLED = False

# Service used to deliver webhook notifications: "discord" or "ntfy"
# Known Discord and ntfy.sh URLs correct a mismatched configured value at runtime
# Can also be set via the --webhook-provider flag
WEBHOOK_PROVIDER = "discord"

# Private destination used to send webhook notifications
# Discord: Edit Channel -> Integrations -> Webhooks -> New Webhook -> Copy Webhook URL
# ntfy: complete topic URL such as https://ntfy.sh/your-private-topic
# Prefer --set-webhook-url, an environment variable or a dotenv file instead of storing this private URL here
# The --webhook-url flag is available for one-run overrides but may leave the private URL in shell history
WEBHOOK_URL = "your_webhook_url"

# Discord display name (leave empty to use the webhook default)
# Applies only when WEBHOOK_PROVIDER is "discord" (ignored by the ntfy provider)
WEBHOOK_USERNAME = "Spotify Monitor"

# Discord avatar URL (leave empty to use the webhook default)
# Applies only when WEBHOOK_PROVIDER is "discord" (ignored by the ntfy provider)
WEBHOOK_AVATAR_URL = ""

# Whether to send a webhook notification when the user becomes active
# Can also be enabled via the --webhook-active flag
WEBHOOK_ACTIVE_NOTIFICATION = False

# Whether to send a webhook notification when the user goes inactive
# Can also be enabled via the --webhook-inactive flag
WEBHOOK_INACTIVE_NOTIFICATION = False

# Whether to send a webhook notification when a monitored track, playlist or album plays
# Can also be enabled via the --webhook-track flag
WEBHOOK_TRACK_NOTIFICATION = False

# Whether to send a webhook notification on every song change
# Can also be enabled via the --webhook-song-changes flag
WEBHOOK_SONG_NOTIFICATION = False

# Whether to send a webhook notification when the user plays a song on loop
# Can also be enabled via the --webhook-loop flag
WEBHOOK_SONG_ON_LOOP_NOTIFICATION = False

# Whether to send a webhook notification on monitoring errors and the recovery alert that follows once the failure clears
# Can also be enabled via --webhook-errors or disabled via --no-webhook-error-notify
WEBHOOK_ERROR_NOTIFICATION = True

# Whether to send webhook alerts when Spotify scrobbles are missing or start appearing again
# Applies only in scrobble health mode
# Can also be enabled via --webhook-scrobble-health or disabled via --no-webhook-scrobble-health-notify
WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION = True

# Optional request headers for advanced webhook integrations
# Values support the same placeholders as WEBHOOK_TEMPLATE
WEBHOOK_HEADERS = {}

# Optional ntfy access token for Bearer authentication
# Prefer an environment variable or dotenv file instead of storing this token here
NTFY_ACCESS_TOKEN = ""

# Whether to attach playlist or album artwork to supported ntfy alerts
# Requires the optional Pillow package: pip install "spotify_monitor[notification-images]"
# The published Docker images already include it
# Image preparation or delivery failures fall back to text
NTFY_IMAGES = False

# Whether to use compact ntfy alert titles and bodies for smaller screens
# Discord webhook and email content remain unchanged
NTFY_SHORT = False

# ----------------------------
# Advanced Webhook Settings
# ----------------------------

# Discord-format webhook request payload template
# Applies only when WEBHOOK_PROVIDER is "discord". The "ntfy" provider needs no template and ignores this
# value: it sends the alert body as a native ntfy message with the subject as its title. Use WEBHOOK_HEADERS
# to add ntfy options such as priority or tags
# Supported placeholders include title, description, version, image_url, fields, fields_str, color, timestamp,
# username and avatar_url
WEBHOOK_TEMPLATE = {
    "username": "{username}",
    "avatar_url": "{avatar_url}",
    "allowed_mentions": {
        "parse": [],
    },
    "embeds": [{
        "title": "{title}",
        "description": "{description}",
        "color": "{color}",
        "footer": {
            "text": "Spotify Monitor v{version}",
        },
        "timestamp": "{timestamp}",
    }],
}

# Optional transformations applied to WEBHOOK_TEMPLATE and WEBHOOK_HEADERS values
# Tuple format: (field_to_target, method_name, *optional_arguments)
#
# Examples:
#   [
#       ("title", "upper"),
#       ("description", "replace", "**", ""),
#       ("description", "strip"),
#   ]
WEBHOOK_TRANSFORMS = []

# ----------------------------
# Monitoring Settings
# ----------------------------

# Each Friend Activity backend has its own group of timers below
# Only the group matching FRIEND_ACTIVITY_BACKEND is used, the other group is ignored
# The -c, -k, -o and -m flags set the timers of the selected backend

# ============================
# Live friend activity backend timers
# ============================
# Used when FRIEND_ACTIVITY_BACKEND = "listening_activity" (the default)

# How often to check for user activity while the user is not playing; in seconds
# Can also be set using the -c flag
SPOTIFY_LIVE_CHECK_INTERVAL = 30  # 30 seconds

# How often to check for user activity while a listening session is open; in seconds
# Can also be set using the -k flag
SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL = 10  # 10 seconds

# Time to wait before retrying after an error; in seconds
SPOTIFY_LIVE_ERROR_INTERVAL = 60  # 1 minute

# Time without observed playback after which the user is considered inactive; in seconds
# Can also be set using the -o flag
SPOTIFY_LIVE_INACTIVITY_CHECK = 180  # 3 minutes

# How many checks in a row without the user in the feed confirm that the user is no longer visible
# The feed drops a user who starts a private session, so a low value reports it within seconds
SPOTIFY_LIVE_DISAPPEARED_COUNTER = 2

# Time between checks while the user is not visible; in seconds
# A shorter interval times the user's return more closely
# Can also be set using the -m flag
SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL = 30  # 30 seconds

# ============================
# Legacy friend activity backend timers
# ============================
# Used when FRIEND_ACTIVITY_BACKEND = "buddylist"

# How often to check for user activity; in seconds
# Can also be set using the -c flag
SPOTIFY_CHECK_INTERVAL = 30  # 30 seconds

# Time to wait before retrying after an error; in seconds
SPOTIFY_ERROR_INTERVAL = 180  # 3 minutes

# Time after which a user is considered inactive based on last activity; in seconds
# Can also be set using the -o flag
# Songs longer than this value can cause the user to appear inactive
SPOTIFY_INACTIVITY_CHECK = 660  # 11 minutes

# The legacy endpoint occasionally drops a user from the list of friends for a few checks
# To avoid false alarms, the legacy backend reports a disappearance only after this many checks in a row
# The live backend uses SPOTIFY_LIVE_DISAPPEARED_COUNTER instead
REMOVED_DISAPPEARED_COUNTER = 4

# Time between checks while the user is not visible; in seconds
# A user leaves the list after turning off activity sharing, unfollowing or blocking the monitoring account,
# or during a Spotify glitch
# Can also be set using the -m flag
SPOTIFY_DISAPPEARED_CHECK_INTERVAL = 180  # 3 minutes

# ============================
# Settings for both backends
# ============================

# Longest wait after the user was last seen before reporting a disappearance shared by at least two other friends; in seconds
# Spotify sometimes drops several users at once for a minute or two. Set to 0 to report such disappearances at once
FRIEND_ACTIVITY_GLITCH_HOLD = 300  # 5 minutes

# How many recently listened songs to display in the inactive notification email
# Set to 0 to disable the recently listened songs list
INACTIVE_EMAIL_RECENT_SONGS_COUNT = 10

# Tolerance in seconds for "Played for" display when comparing actual playback time to track duration
# If the difference is within +-PLAYED_FOR_DURATION_TOLERANCE seconds, "Played for" is suppressed
# (treats as if song was played for its full duration to account for timestamp jitter)
PLAYED_FOR_DURATION_TOLERANCE = 1

# Whether to detect and annotate crossfaded songs (songs played with transition timing)
# When enabled, songs played within the crossfade detection thresholds will be marked as
# "(X% - crossfade enabled)" to indicate that the song likely ended early due to crossfade transitions
DETECT_CROSSFADED_SONGS = True

# Thresholds for crossfade detection (as percentage of track duration)
# Songs played between CROSSFADE_DETECTION_MIN and CROSSFADE_DETECTION_MAX will be annotated
# as crossfaded if DETECT_CROSSFADED_SONGS is enabled
CROSSFADE_DETECTION_MIN = 0.96  # 96% - minimum percentage to consider crossfade
CROSSFADE_DETECTION_MAX = 0.99  # 99% - maximum percentage to consider crossfade

# ----------------------------
# Last.fm Scrobble Health Mode
# ----------------------------

# Settings in this section apply only when MONITOR_MODE = "scrobble_health"
# Easiest setup: run --setup-scrobble-health
# For Friend Activity monitoring use the regular --setup wizard

# Last.fm username whose recent scrobbles should contain this Spotify account's completed plays
# Can also be set using --lastfm-username
LASTFM_USERNAME = ""

# Last.fm API key used for the read-only user.getRecentTracks request
# Recommended: run --set-lastfm-credentials and enter it through a hidden prompt
# You can also store it in .env as LASTFM_API_KEY rather than committing it to a config file
# The --lastfm-api-key flag is available for file-free runs but may leave the key in shell history
LASTFM_API_KEY = ""

# Client ID from an app created in the Spotify Developer Dashboard
# The app must allow the redirect URI below and authorize user-read-recently-played through PKCE
# The app owner needs Spotify Premium on the Personal tier
# Dashboard: https://developer.spotify.com/dashboard
# App creation guide: https://developer.spotify.com/personal/documentation/web-api/concepts/apps
# PKCE guide: https://developer.spotify.com/personal/documentation/web-api/concepts/authorization-code-pkce-flow
# Easiest setup and reauthorization: run --setup-scrobble-health or --authorize-scrobble-health
# Can also be set using --scrobble-client-id
SPOTIFY_SCROBBLE_CLIENT_ID = ""

# Exact redirect URI registered in the Spotify app settings
# Spotify permits HTTP only for explicit loopback IP addresses such as 127.0.0.1
# Can also be set using --scrobble-redirect-uri
SPOTIFY_SCROBBLE_REDIRECT_URI = "http://127.0.0.1:8888/callback"

# Private PKCE refresh token for read-only Spotify recent-play access
# The setup and authorization commands save this in .env.scrobble_health
# Spotify refresh tokens expire after six months, so rerun --authorize-scrobble-health when prompted
# The --scrobble-refresh-token flag is available for file-free runs but may leave it in shell history
SPOTIFY_SCROBBLE_REFRESH_TOKEN = ""

# How often to compare completed Spotify plays with Last.fm in seconds
# Can also be set using --scrobble-check-interval
SCROBBLE_HEALTH_CHECK_INTERVAL = 180

# Minimum age of the oldest unmatched play before a missing-scrobble alert in seconds
# Can also be set using --scrobble-dead-period
SCROBBLE_HEALTH_DEAD_PERIOD = 1200

# Minimum number of consecutive unmatched completed Spotify plays required for a missing-scrobble alert
# Can also be set using --scrobble-min-unmatched
SCROBBLE_HEALTH_MIN_UNMATCHED = 5

# Maximum timestamp difference allowed when matching the same artist and track in seconds
# Can also be set using --scrobble-match-window
SCROBBLE_HEALTH_MATCH_WINDOW = 300

# How far back to inspect recent Spotify plays and Last.fm scrobbles in seconds
# Can also be set using --scrobble-lookback
SCROBBLE_HEALTH_LOOKBACK = 21600

# Minimum interval between reminders while recent missing plays meet the alert threshold
# Set to 0 to disable reminders
# Can also be set using --scrobble-repeat-interval
SCROBBLE_HEALTH_REPEAT_INTERVAL = 86400

# File used to preserve scrobble health state across restarts
# Can also be set using --scrobble-state-file
SCROBBLE_HEALTH_STATE_FILE = ".spotify-monitor-scrobble-health.json"

# ----------------------------
# Spotify Playback Integration
# ----------------------------

# Whether to auto-play each listened song in your Spotify client
# Host Spotify auto-play is unavailable by default inside Docker and Docker Compose containers
# Can also be set using the -g flag
TRACK_SONGS = False

# Method used to play the tracked song in the local Spotify client on macOS
# Only applies when TRACK_SONGS or -g is enabled
# Methods:
#       "apple-script" (recommended)
#       "trigger-url"
SPOTIFY_MACOS_PLAYING_METHOD = "apple-script"

# Method used to play the tracked song in the local Spotify client on Linux
# Only applies when TRACK_SONGS or -g is enabled
# Methods:
#       "dbus-send" (most common one)
#       "qdbus"
#       "trigger-url"
SPOTIFY_LINUX_PLAYING_METHOD = "dbus-send"

# Method used to play the tracked song in the local Spotify client on Windows
# Only applies when TRACK_SONGS or -g is enabled
# Methods:
#       "start-uri" (recommended)
#       "spotify-cmd"
#       "trigger-url"
SPOTIFY_WINDOWS_PLAYING_METHOD = "start-uri"

# Number of consecutive plays of the same song considered to be on loop
SONG_ON_LOOP_VALUE = 3

# Fraction of a song that must play before it is no longer considered skipped
SKIPPED_SONG_THRESHOLD = 0.55  # song is treated as skipped if played for <= 55% of its total length

# Spotify track ID to play when the user goes offline
# Only applies when TRACK_SONGS or -g is enabled
# Leave empty to pause instead, unless playback was already paused when the user paused
# SP_USER_GOT_OFFLINE_TRACK_ID = "5wCjNjnugSUqGDBrmQhn0e"
SP_USER_GOT_OFFLINE_TRACK_ID = ""

# Delay before pausing the offline track in seconds
# Set to 0 to keep playing indefinitely until manually paused
SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE = 5  # 5 seconds

# ----------------------------
# Network Settings
# ----------------------------

# Optional user agent
#
# For cookie token mode use a web browser user agent such as:
# Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:139.0) Gecko/20100101 Firefox/139.0
# Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:139.0) Gecko/20100101 Firefox/139.0
#
# For client token mode use a Spotify desktop client user agent such as:
# Spotify/126200580 Win32_x86_64/0 (PC desktop)
# Spotify/126400408 OSX_ARM64/OS X 15.5.0 [arm 2]
#
# Leave empty to generate an appropriate value for the selected token source
USER_AGENT = ""

# How often to print a liveness message in seconds
# Set to 0 to disable
LIVENESS_CHECK_INTERVAL = 86400  # 24 hours

# URL used to verify internet connectivity at startup
CHECK_INTERNET_URL = 'https://api.spotify.com/v1'

# Timeout used when checking initial internet connectivity in seconds
CHECK_INTERNET_TIMEOUT = 5

# Whether to verify TLS certificates on every outbound connection, email delivery included
# Only set this to False on a network that intercepts TLS with its own certificate authority
# Switching it off removes the protection against an intercepted connection
VERIFY_SSL = True

# ----------------------------
# Files and Storage
# ----------------------------

# CSV file to write every listened track
# Can also be set using the -b flag
CSV_FILE = ""

# File containing Spotify tracks, playlists and albums to alert on
# Can also be set using the -s flag
MONITOR_LIST_FILE = ""

# Optional dotenv file used to store secrets
# Leave empty to search automatically for .env files
# To disable auto-search, set this to the literal string "none"
# Can also be set using the --env-file flag
DOTENV_FILE = ""

# Suffix to append to the output filenames instead of default user URI ID
# Can also be set using the -y flag
FILE_SUFFIX = ""

# Base name for the log file
# Can include a directory path such as ~/some_dir/spotify_monitor
SP_LOGFILE = "spotify_monitor"

# Whether to disable logging to spotify_monitor_<user_uri_id/file_suffix>.log
# Can also be disabled via the -d flag
DISABLE_LOGGING = False

# Controls conversion of separator-only log lines to ASCII:
#   "Auto" - enable on Windows only (default)
#   "On"   - enable on every operating system
#   "Off"  - preserve Unicode separators in logs
ASCII_LOG_SEPARATORS = "Auto"

# ----------------------------
# Terminal Output
# ----------------------------

# Max characters per line when printing to screen to avoid line wrapping
# Does not affect log file output
# Set to 999 to auto-detect terminal width
# Applies only when DISABLE_LOGGING is False
# Can also be set via the --truncate flag
TRUNCATE_CHARS = 0

# Width of horizontal line
HORIZONTAL_LINE = 113

# Whether to clear the terminal screen after starting the tool
CLEAR_SCREEN = True

# Whether to use coloured output in the terminal (auto-disabled if the terminal
# does not appear to support colours or when output is redirected to a file)
# Can also be disabled via the --no-color flag
COLORED_OUTPUT = True

# Colour theme used for different parts of the output
# Keys are logical names used by the tool, values are colour/style strings
# You can combine multiple attributes with spaces or '+', for example:
#   "bright_cyan bold", "yellow", "red underline", "bright_magenta bold underline", "red bold blink"
# Valid colour names: black, red, green, yellow, blue, magenta, cyan, white,
# and their bright_ variants (bright_red, bright_green, ...).
# The defaults below are what the tool uses while this block stays commented out. Uncomment it to override
# them and keep only the lines you want to change, so the rest keep following the tool's own defaults.
# COLOR_THEME = {
#     # Headings and commands the wizard tells you to run
#     "header": "bright_cyan",
#     "section": "bright_white",
#     # Identity
#     "username": "bright_cyan underline",
#     "id": "bright_magenta",
#     # Activity status values
#     "status_active": "green",
#     "status_inactive": "red",
#     "status_offline": "red",
#     "status_other": "white",
#     # Music info
#     "artist": "bright_yellow",
#     "track": "bright_yellow",
#     "album": "yellow",
#     "playlist": "yellow",
#     "duration": "green",
#     # Activity info
#     "status_change": "yellow",
#     # Misc
#     "timestamp_label": "",
#     "timestamp_value": "cyan",
#     "info": "cyan",
#     "warning": "yellow",
#     "error": "red",
#     "signal": "yellow",
#     "email": "bright_cyan",
#     "webhook": "bright_blue",
#     # Dates
#     "date": "magenta",
#     "date_range": "magenta",
#     # Boolean values
#     "boolean_true": "green",
#     "boolean_false": "red",
#     # Counters and differences
#     "count_up": "green",
#     "count_down": "red",
#     "link": "blue underline",
#     # Help screen
#     "help_heading": "bright_cyan bold",
#     "help_usage": "bright_white bold",
#     "help_option": "bright_green",
#     "help_metavar": "yellow",
#     "help_placeholder": "bright_magenta",
#     "help_command": "bright_white",
#     "help_comment": "bright_black",
#     "help_default": "bright_black",
#     # Compact view
#     "compact_view_timestamp": "bright_yellow",
# }

# Whether to show one line per song on screen instead of the full report, Friend Activity monitoring only
# The log file still gets the full output, including verbose and debug lines. With logging disabled it is not kept
# [NN] counts minutes since the "Friend is Active..." line, for example:
#   27 Sep, 17:10:18: [00] Chasing Cars - Snow Patrol (Eyes Open) [U2 Radio] (by Spotify)
#   27 Sep, 17:14:41: [04] What's Up? - 4 Non Blondes (Bigger, Better, Faster, More !) [U2 Radio] (by Spotify)
# Can also be enabled via the --compact-view flag, which turns it on regardless of this setting
COMPACT_VIEW = False

# Whether to enable verbose operational output
# Shows rare state changes and recoveries without per-poll or debug HTTP noise
# Independent of DEBUG_MODE, so enable both to see everything
# Can also be enabled via the --verbose flag, which turns it on regardless of this setting
VERBOSE_MODE = False

# Whether to enable debug output
# Shows request flow, selected parameters and internal state changes with sensitive values redacted
# Independent of VERBOSE_MODE, so enable both to see everything
# Can also be enabled via the --debug flag, which turns it on regardless of this setting
DEBUG_MODE = False

# Whether verbose output confirms each delivered email and webhook alert
# Applies only when VERBOSE_MODE is enabled
DELIVERY_CONFIRMATIONS = True

# Path to a file that is created when the user is active and deleted when inactive
# Useful for external tools to detect streaming status
# Can also be set via the --flag-file flag
FLAG_FILE = ""

# Amount added to or removed from SPOTIFY_INACTIVITY_CHECK by signal handlers in seconds
SPOTIFY_INACTIVITY_CHECK_SIGNAL_VALUE = 30  # 30 seconds

# ----------------------------
# Music and Lyrics Links
# ----------------------------

# Whether to show Apple Music URL in console and emails
ENABLE_APPLE_MUSIC_URL = True

# Whether to show YouTube Music URL in console and emails
ENABLE_YOUTUBE_MUSIC_URL = True

# Whether to show Amazon Music URL in console and emails
ENABLE_AMAZON_MUSIC_URL = False

# Whether to show Deezer URL in console and emails
ENABLE_DEEZER_URL = False

# Whether to show Tidal URL in console and emails
# Note: Tidal requires users to be logged in to their account in the web browser to use the search functionality
ENABLE_TIDAL_URL = False

# Whether to show Genius lyrics URL in console and emails
ENABLE_GENIUS_LYRICS_URL = True

# Whether to show AZLyrics URL in console and emails
ENABLE_AZLYRICS_URL = False

# Whether to show Tekstowo.pl lyrics URL in console and emails
ENABLE_TEKSTOWO_URL = False

# Whether to show Musixmatch lyrics URL in console and emails
# Note: Musixmatch requires users to be logged in to their account in the web browser to use the search functionality
ENABLE_MUSIXMATCH_URL = False

# Whether to show Lyrics.com lyrics URL in console and emails
ENABLE_LYRICS_COM_URL = False

# Text added after a playlist name to identify Spotify-curated personalized playlists
# Include any required leading space or punctuation in the value
#
# Example:
#   For: 90s Pop (by Spotify), SPOTIFY_SUFFIX = " (by Spotify)"
#
# Leave empty to disable
SPOTIFY_SUFFIX = ""

# ----------------------------
# Advanced Cookie Token Settings
# ----------------------------

# These settings apply when TOKEN_SOURCE is "cookie"

# Maximum attempts to obtain a valid access token
TOKEN_MAX_RETRIES = 3

# Delay between access token attempts in seconds
TOKEN_RETRY_TIMEOUT = 0.5  # 0.5 second

# TOTP parameters used to sign Spotify web-player access token requests
#
# The web player derives a time-based one-time password from a versioned secret embedded in its JavaScript
# bundle and sends it with every token request. Version 3.0 ships the v61 secret that the web player has
# selected since January 2026, so no external secret dictionary is downloaded at runtime.
#
# You only need to change these if Spotify rotates the secret and cookie-based auth starts failing (for
# example 'Bad credentials' or repeated token refresh errors) even though your sp_dc cookie is still valid.
# To refresh them:
#   - Run debug/spotify_monitor_secret_grabber.py to extract the current version and cipher bytes from the
#     live web-player bundle (see https://misiektoja.github.io/spotify_monitor/debugging/)
#   - Set TOTP_VERSION to the extracted version identifier (a positive integer)
#   - Set TOTP_SECRET_CIPHER_BYTES to the extracted cipher bytes (a non-empty sequence of integers)
TOTP_VERSION = 61
TOTP_SECRET_CIPHER_BYTES = (44, 55, 47, 42, 70, 40, 34, 114, 76, 74, 50, 111, 120, 97, 75, 76, 94, 102, 43, 69, 49, 120, 118, 80, 64, 78)

# ----------------------------
# Advanced Client Token Settings
# ----------------------------

# These settings apply when TOKEN_SOURCE is "client"
#
# - Run an intercepting proxy of your choice (like Proxyman)
# - Launch the Spotify desktop client and look for requests to: https://login{n}.spotify.com/v3/login
#   (the 'login' part is suffixed with one or more digits)
# - Export the login request body (a binary Protobuf payload) to a file
#   (for example in Proxyman: right-click the request -> Export -> Request Body -> Save File -> <login-request-body-file>)
#
# To automatically extract DEVICE_ID, SYSTEM_ID, USER_URI_ID and REFRESH_TOKEN from the exported binary login
# request Protobuf file:
#
# - Run the tool with the -w flag to indicate an exported file or specify its file name below
LOGIN_REQUEST_BODY_FILE = ""

# Alternatively you can set DEVICE_ID, SYSTEM_ID, USER_URI_ID and REFRESH_TOKEN manually
# The automated method above is recommended
#
# These values can be extracted using one of the following methods:
#
# - Run spotify_profile_monitor with the -w flag without specifying SPOTIFY_USER_URI_ID to decode the file and
#   print the values to stdout, example:
#       spotify_profile_monitor --token-source client -w <path-to-login-request-body-file>
#
# - Use the protoc tool from the protobuf package:
#       pip install protobuf
#       protoc --decode_raw < <path-to-login-request-body-file>
#
# - Use the built-in Protobuf decoder in your intercepting proxy if supported
#
# The Protobuf structure is as follows:
#
#    {
#      1: {
#           1: "DEVICE_ID",
#           2: "SYSTEM_ID"
#         },
#      100: {
#           1: "USER_URI_ID",
#           2: "REFRESH_TOKEN"
#         }
#    }
#
# Provide the extracted values below (DEVICE_ID, SYSTEM_ID, USER_URI_ID). The REFRESH_TOKEN secret can be
# supplied using one of the following methods:
#   - Set it as an environment variable (e.g. export REFRESH_TOKEN=...)
#   - Add it to ".env" file (REFRESH_TOKEN=...) for persistent use
#   - Fallback: hard-code it in the code or config file
DEVICE_ID = "your_spotify_app_device_id"
SYSTEM_ID = "your_spotify_app_system_id"
USER_URI_ID = "your_spotify_user_uri_id"
REFRESH_TOKEN = "your_spotify_app_refresh_token"

# Client request internals
# Change these values only when Spotify changes its desktop client protocol

# Spotify login URL
LOGIN_URL = "https://login5.spotify.com/v3/login"

# Spotify client token URL
CLIENTTOKEN_URL = "https://clienttoken.spotify.com/v1/clienttoken"

# Platform-specific values for token generation so the Spotify client token requests match your exact Spotify desktop
# client build (arch, OS build, app version etc.)
#
# - Run an intercepting proxy of your choice (like Proxyman)
# - Launch the Spotify desktop client and look for requests to: https://clienttoken.spotify.com/v1/clienttoken
#   (these requests are sent every time client token expires, usually every 2 weeks)
# - Export the client token request body (a binary Protobuf payload) to a file
#   (for example in Proxyman: right-click the request -> Export -> Request Body -> Save File -> <clienttoken-request-body-file>)
#
# To automatically extract APP_VERSION, CPU_ARCH, OS_BUILD, PLATFORM, OS_MAJOR, OS_MINOR and CLIENT_MODEL from the
# exported binary client token request Protobuf file:
#
# - Run the tool with the hidden -z flag to indicate an exported file or specify its file name below
CLIENTTOKEN_REQUEST_BODY_FILE = ""

# Alternatively you can set APP_VERSION, CPU_ARCH, OS_BUILD, PLATFORM, OS_MAJOR, OS_MINOR and CLIENT_MODEL manually
#
# These values can be extracted using one of the following methods:
#
# - Run spotify_profile_monitor with the hidden -z flag without specifying SPOTIFY_USER_URI_ID to decode the file
#   and print the values to stdout, example:
#       spotify_profile_monitor --token-source client -z <path-to-clienttoken-request-body-file>
#
# - Use the protoc tool from the protobuf package:
#       pip install protobuf
#       protoc --decode_raw < <path-to-clienttoken-request-body-file>
#
# - Use the built-in Protobuf decoder in your intercepting proxy if supported
#
# The Protobuf structure is as follows:
#
# 1: 1
# 2 {
#   1: "APP_VERSION"
#   2: "DEVICE_ID"
#   3 {
#     1 {
#       4 {
#         1: "CPU_ARCH"
#         3: "OS_BUILD"
#         4: "PLATFORM"
#         5: "OS_MAJOR"
#         6: "OS_MINOR"
#         8: "CLIENT_MODEL"
#       }
#     }
#     2: "SYSTEM_ID"
#   }
# }
#
# Provide the extracted values below except for DEVICE_ID and SYSTEM_ID which were already provided via -w
CPU_ARCH = 10
OS_BUILD = 19045
PLATFORM = 2
OS_MAJOR = 9
OS_MINOR = 9
CLIENT_MODEL = 34404

# App version (e.g. '1.2.62.580.g7e3d9a4f')
# Leave empty to auto-generate from USER_AGENT
APP_VERSION = ""

# ---------------------------------------------------------------------
"""

# -------------------------
# CONFIGURATION SECTION END
# -------------------------

# Default dummy values so linters shut up
# Do not change values below - modify them in the configuration section or config file instead
MONITOR_MODE = ""
TOKEN_SOURCE = ""
FRIEND_ACTIVITY_BACKEND = ""
TARGET_USER_URI_ID = ""
SP_DC_COOKIE = ""
SP_APP_CLIENT_ID = ""
SP_APP_CLIENT_SECRET = ""
SP_APP_TOKENS_FILE = ""
SMTP_HOST = ""
SMTP_PORT = 0
SMTP_USER = ""
SMTP_PASSWORD = ""
SMTP_SSL = False
SENDER_EMAIL = ""
RECEIVER_EMAIL = ""
ACTIVE_NOTIFICATION = False
INACTIVE_NOTIFICATION = False
TRACK_NOTIFICATION = False
SONG_NOTIFICATION = False
SONG_ON_LOOP_NOTIFICATION = False
ERROR_NOTIFICATION = False
SCROBBLE_HEALTH_NOTIFICATION = False
WEBHOOK_ENABLED = False
WEBHOOK_PROVIDER = ""
WEBHOOK_URL = ""
WEBHOOK_USERNAME = ""
WEBHOOK_AVATAR_URL = ""
WEBHOOK_ACTIVE_NOTIFICATION = False
WEBHOOK_INACTIVE_NOTIFICATION = False
WEBHOOK_TRACK_NOTIFICATION = False
WEBHOOK_SONG_NOTIFICATION = False
WEBHOOK_SONG_ON_LOOP_NOTIFICATION = False
WEBHOOK_ERROR_NOTIFICATION = False
WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION = False
WEBHOOK_HEADERS = {}
NTFY_ACCESS_TOKEN = ""
NTFY_IMAGES = False
NTFY_SHORT = False
WEBHOOK_TEMPLATE = {}
WEBHOOK_TRANSFORMS = []
SPOTIFY_LIVE_CHECK_INTERVAL = 0
SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL = 0
SPOTIFY_LIVE_ERROR_INTERVAL = 0
SPOTIFY_LIVE_INACTIVITY_CHECK = 0
SPOTIFY_LIVE_DISAPPEARED_COUNTER = 0
SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL = 0
SPOTIFY_CHECK_INTERVAL = 0
SPOTIFY_ERROR_INTERVAL = 0
SPOTIFY_INACTIVITY_CHECK = 0
REMOVED_DISAPPEARED_COUNTER = 0
SPOTIFY_DISAPPEARED_CHECK_INTERVAL = 0
FRIEND_ACTIVITY_GLITCH_HOLD = 0
INACTIVE_EMAIL_RECENT_SONGS_COUNT = 0
PLAYED_FOR_DURATION_TOLERANCE = 0
DETECT_CROSSFADED_SONGS = False
CROSSFADE_DETECTION_MIN = 0.0
CROSSFADE_DETECTION_MAX = 0.0
LASTFM_USERNAME = ""
LASTFM_API_KEY = ""
SPOTIFY_SCROBBLE_CLIENT_ID = ""
SPOTIFY_SCROBBLE_REDIRECT_URI = ""
SPOTIFY_SCROBBLE_REFRESH_TOKEN = ""
SCROBBLE_HEALTH_CHECK_INTERVAL = 0
SCROBBLE_HEALTH_DEAD_PERIOD = 0
SCROBBLE_HEALTH_MIN_UNMATCHED = 0
SCROBBLE_HEALTH_MATCH_WINDOW = 0
SCROBBLE_HEALTH_LOOKBACK = 0
SCROBBLE_HEALTH_REPEAT_INTERVAL = 0
SCROBBLE_HEALTH_STATE_FILE = ""
TRACK_SONGS = False
SPOTIFY_MACOS_PLAYING_METHOD = ""
SPOTIFY_LINUX_PLAYING_METHOD = ""
SPOTIFY_WINDOWS_PLAYING_METHOD = ""
SONG_ON_LOOP_VALUE = 0
SKIPPED_SONG_THRESHOLD = 0
SP_USER_GOT_OFFLINE_TRACK_ID = ""
SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE = 0
USER_AGENT = ""
LIVENESS_CHECK_INTERVAL = 0
CHECK_INTERNET_URL = ""
CHECK_INTERNET_TIMEOUT = 0
VERIFY_SSL = True
CSV_FILE = ""
MONITOR_LIST_FILE = ""
DOTENV_FILE = ""
FILE_SUFFIX = ""
SP_LOGFILE = ""
DISABLE_LOGGING = False
ASCII_LOG_SEPARATORS = "Auto"
TRUNCATE_CHARS = 0
HORIZONTAL_LINE = 0
# Counts the reports printed so far, so a check can tell whether it said anything before the banner claims it was quiet
REPORTS_PRINTED = 0
CLEAR_SCREEN = False
COLORED_OUTPUT = False
COLOR_THEME: dict = {}
COMPACT_VIEW = False
VERBOSE_MODE = False
DEBUG_MODE = False
DELIVERY_CONFIRMATIONS = True
FLAG_FILE = ""
SPOTIFY_INACTIVITY_CHECK_SIGNAL_VALUE = 0
ENABLE_APPLE_MUSIC_URL = False
ENABLE_YOUTUBE_MUSIC_URL = False
ENABLE_AMAZON_MUSIC_URL = False
ENABLE_DEEZER_URL = False
ENABLE_TIDAL_URL = False
ENABLE_GENIUS_LYRICS_URL = False
ENABLE_AZLYRICS_URL = False
ENABLE_TEKSTOWO_URL = False

# True once monitoring has printed its header, so a verbose notice after that closes its own block
MONITORING_ACTIVE = False
ENABLE_MUSIXMATCH_URL = False
ENABLE_LYRICS_COM_URL = False
SPOTIFY_SUFFIX = ""
TOKEN_MAX_RETRIES = 0
TOKEN_RETRY_TIMEOUT = 0.0
TOTP_VERSION = 0
TOTP_SECRET_CIPHER_BYTES: tuple[int, ...] = ()
LOGIN_REQUEST_BODY_FILE = ""
DEVICE_ID = ""
SYSTEM_ID = ""
USER_URI_ID = ""
REFRESH_TOKEN = ""
LOGIN_URL = ""
CLIENTTOKEN_URL = ""
CLIENTTOKEN_REQUEST_BODY_FILE = ""
CPU_ARCH = 0
OS_BUILD = 0
PLATFORM = 0
OS_MAJOR = 0
OS_MINOR = 0
CLIENT_MODEL = 0
APP_VERSION = ""

exec(CONFIG_BLOCK, globals())

# Default filenames for Friend Activity setup and discovery
DEFAULT_CONFIG_FILENAME = "spotify_monitor.conf"
DEFAULT_DOTENV_FILENAME = ".env"

# Default filenames for isolated scrobble health setup and discovery
SCROBBLE_HEALTH_CONFIG_FILENAME = "spotify_monitor_scrobble_health.conf"
SCROBBLE_HEALTH_DOTENV_FILENAME = ".env.scrobble_health"

# List of secret keys to load from env/config
SECRET_KEYS = ("REFRESH_TOKEN", "SP_DC_COOKIE", "SMTP_PASSWORD", "SP_APP_CLIENT_ID", "SP_APP_CLIENT_SECRET", "WEBHOOK_URL", "NTFY_ACCESS_TOKEN", "LASTFM_API_KEY", "SPOTIFY_SCROBBLE_REFRESH_TOKEN")

# Effective source name for each configured secret without storing another copy of its value
SECRET_SOURCES = {}

# Every layer that can supply a secret, so a source outside the set is a typo rather than a new layer
SECRET_SOURCE_ORDER = ("configuration file or command line", "dotenv file", "environment", "command line")

# Secrets the provider issues at one length, where a wrong character count is the fault a diagnostic run has to show
FIXED_LENGTH_SECRET_KEYS = frozenset(("SP_APP_CLIENT_ID", "SP_APP_CLIENT_SECRET", "LASTFM_API_KEY"))

# Keys with a non-empty value in the process environment before dotenv loading, which the dotenv file never overrides
EXPORTED_ENVIRONMENT_KEYS = frozenset()

# Non-secret Spotify recent-play app settings also supported through environment variables
ENVIRONMENT_SETTING_KEYS = ("SPOTIFY_SCROBBLE_CLIENT_ID", "SPOTIFY_SCROBBLE_REDIRECT_URI")

# Config values that must retain safe template defaults during generated output
SENSITIVE_CONFIG_KEYS = frozenset((*SECRET_KEYS, "WEBHOOK_HEADERS"))

# Strings removed from track names for generating proper Genius search URLs
re_search_str = r'remaster|extended|original mix|remix|original soundtrack|radio( |-)edit|\(feat\.|( \(.*version\))|( - .*version)'
re_replace_str = r'( - (\d*)( )*remaster$)|( - (\d*)( )*remastered( version)*( \d*)*.*$)|( \((\d*)( )*remaster\)$)|( - (\d+) - remaster$)|( - extended$)|( - extended mix$)|( - (.*); extended mix$)|( - extended version$)|( - (.*) remix$)|( - remix$)|( - remixed by .*$)|( - original mix$)|( - .*original soundtrack$)|( - .*radio( |-)edit$)|( \(feat\. .*\)$)|( \(\d+.*Remaster.*\)$)|( \(.*Version\))|( - .*version)'

# Default value for network-related timeouts in functions; in seconds
FUNCTION_TIMEOUT = 15

# Enclosing main-loop watchdog timeout; in seconds
# This is a backstop for the rare case where a per-request timeout does not fire. It must stay larger than a
# single request's own alarm (FUNCTION_TIMEOUT + 2) so a nested request alarm never pre-empts legitimate work
ALARM_TIMEOUT = 2 * (FUNCTION_TIMEOUT + 2) + 5
ALARM_RETRY = 10

# Variables for caching functionality of the Spotify 'cookie' access token and 'client' refresh token to avoid unnecessary refreshing
SP_CACHED_ACCESS_TOKEN = None
SP_CACHED_REFRESH_TOKEN = None
SP_ACCESS_TOKEN_EXPIRES_AT = 0
SP_CACHED_CLIENT_ID = ""

# Fixed Spotify activity endpoints keep backend selection separate from credentials
SPOTIFY_LISTENING_ACTIVITY_URL = "https://spclient.wg.spotify.com/listening-activity/v1/feed"  # unofficial endpoint behind Spotify's Listening Activity feature, found by @JoaoGabriel-Lima (issue #60)
SPOTIFY_BUDDYLIST_URL = "https://guc-spclient.spotify.com/presence-view/v1/buddylist"
SPOTIFY_PLAYLIST_METADATA_URL = "https://spclient.wg.spotify.com/playlist/v2/playlist"
SPOTIFY_ENTITY_METADATA_URL = "https://spclient.wg.spotify.com/metadata/4"
SPOTIFY_ACTIVITY_RESULT_LIMIT = 100

# The feed sometimes reports one track start twice a few seconds apart, so a same-track timestamp this close to the previous one is not a position change
LIVE_POSITION_JITTER = 3

# A same-track timestamp at least the track length minus this many seconds after the last position change means the track played to its end
LIVE_REPEAT_TOLERANCE = 5

# A finish this close to one track length after a position change proves that the change restarted the track, since a move landing further into it ends sooner
LIVE_RESTART_TOLERANCE = 3

# The feed sometimes republishes the playing track with a fresh timestamp every few seconds, so this many consecutive checks with a moved timestamp count as such a storm rather than as seeks
LIVE_STORM_SAMPLES = 2

# Absence after which the live backend prints the follow and sharing advice, long enough to outlast a private session
LIVE_ABSENCE_ADVICE_AFTER = 6 * 3600

# Other friends that must leave the activity response along with the target for the absence to count as a feed glitch
FRIEND_ACTIVITY_GLITCH_MIN_MISSING = 2

# Short-lived profile and context metadata avoids extra requests on every track change
SP_ACTIVITY_METADATA_CACHE: dict = {}

# Separate cache for the optional OAuth app access token used by the legacy metadata path
SP_CACHED_OAUTH_APP_TOKEN = None

# Tracks whether Spotipy was loaded and whether its missing dependency warning was shown
SPOTIPY_AVAILABLE = None
SPOTIPY_IMPORT_WARNING_SHOWN = False

# Separate cache for the anonymous token used by the public web-player metadata backend
SP_CACHED_WEB_ACCESS_TOKEN = None
SP_WEB_ACCESS_TOKEN_EXPIRES_AT = 0
SP_CACHED_WEB_CLIENT_ID = ""

# Separate cache for the user-owned PKCE token used to read completed plays
SP_CACHED_SCROBBLE_ACCESS_TOKEN = None
SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT = 0
SP_CACHED_SCROBBLE_AUTH_FINGERPRINT = ""

# Caches dynamically discovered persisted-query hashes for public metadata
SP_CACHED_PLAYLIST_QUERY_HASH = ""
SP_CACHED_TRACK_QUERY_HASH = ""

# Caches dynamically discovered persisted-query hashes for private follow operations
SP_CACHED_FOLLOW_QUERY_HASHES: dict[str, str] = {}

# Maps private follow operations to the GraphQL operation types embedded in the web player
SPOTIFY_FOLLOW_OPERATION_TYPES = {"isFollowingUsers": "query", "followUsers": "mutation"}

# Switches each metadata type to the web backend after a restricted legacy response
SP_WEB_PLAYLIST_BACKEND_PREFERRED = False
SP_WEB_TRACK_BACKEND_PREFERRED = False

# Counts consecutive legacy Web API failures per metadata type before latching the web backend
SP_WEB_PLAYLIST_API_FAILURES = 0
SP_WEB_TRACK_API_FAILURES = 0

# Remembers playlist URIs that the legacy Web API hides but the web-player backend can resolve
SP_WEB_PLAYLIST_URIS = set()

# Number of consecutive non-restricted legacy Web API failures tolerated before preferring the web backend
METADATA_API_FAILURE_LATCH_THRESHOLD = 3

# URL of the Spotify Web Player endpoint to get access token
TOKEN_URL = "https://open.spotify.com/api/token"

# URLs and user agent used by the public web-player metadata backend
WEB_PLAYER_URL = "https://open.spotify.com/"
WEB_PLAYER_QUERY_URL = "https://api-partner.spotify.com/pathfinder/v2/query"
WEB_PLAYER_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
OAUTH_APP_VALIDATION_TRACK_URI = "spotify:track:7tFiyTwD0nx5a1eklYtX2J"

# URL of the endpoint to get server time needed to create TOTP object
SERVER_TIME_URL = "https://open.spotify.com/"

# Variables for caching functionality of the Spotify client token to avoid unnecessary refreshing
SP_CACHED_CLIENT_TOKEN = None
SP_CLIENT_TOKEN_EXPIRES_AT = 0

# Seconds rather than checks, because a failing run usually retries on a different interval than a healthy one
LIVENESS_REMINDER_SECONDS = LIVENESS_CHECK_INTERVAL if LIVENESS_CHECK_INTERVAL > 0 else 0
# How long a failure the tool can retry away must last before it is alerted, a failure it cannot is alerted at once
ERROR_ALERT_AFTER_SECONDS = 300  # 5 minutes
# How long a channel that could not deliver an error alert waits before the next attempt, doubled on every further failure up to the cap
ERROR_ALERT_RETRY_SECONDS = 300  # 5 minutes
ERROR_ALERT_RETRY_MAX_SECONDS = 3600  # 1 hour


stdout_bck = None
csvfieldnames = ['Date', 'Artist', 'Track', 'Playlist', 'Album', 'Last activity']

CLI_CONFIG_PATH = None

# Set when --config-file none switches discovery off, so no later lookup can find a file the run rejected
CONFIG_DISCOVERY_DISABLED = False

# The settings a configuration file actually assigned, so a built-in default is never mistaken for a choice
CONFIGURED_SETTING_NAMES = set()

# Tracks relevant keys supplied by the active dotenv file and their pre-dotenv values
DOTENV_MANAGED_KEYS: set[str] = set()
DOTENV_BASE_VALUES: dict[str, object] = {}
PENDING_ACTIVITY_NOTIFICATIONS = []

# to solve the issue: 'SyntaxError: f-string expression part cannot include a backslash'
nl_ch = "\n"

PROJECT_URL = "https://github.com/misiektoja/spotify_monitor"
DOCS_BASE_URL = "https://misiektoja.github.io/spotify_monitor"
QUICK_START_GUIDE_URL = DOCS_BASE_URL + "/setup-and-first-run/"
INSTALLATION_GUIDE_URL = DOCS_BASE_URL + "/installation/#requirements"
CONFIG_GUIDE_URL = DOCS_BASE_URL + "/configuration/#configuration-file"
COOKIE_GUIDE_URL = DOCS_BASE_URL + "/configuration/#spotify-sp_dc-cookie"
MANUAL_COOKIE_GUIDE_URL = DOCS_BASE_URL + "/configuration/#manual-cookie-extraction"
CONTAINER_FIREFOX_GUIDE_URL = DOCS_BASE_URL + "/usage/#import-firefox-into-container-authentication"
CLIENT_GUIDE_URL = DOCS_BASE_URL + "/configuration/#spotify-desktop-client"
TARGET_GUIDE_URL = DOCS_BASE_URL + "/configuration/#how-to-find-a-friends-spotify-profile-url"
FOLLOWING_GUIDE_URL = DOCS_BASE_URL + "/configuration/#following-the-monitored-user"
BACKEND_GUIDE_URL = DOCS_BASE_URL + "/configuration/#friend-activity-backend"
SMTP_GUIDE_URL = DOCS_BASE_URL + "/configuration/#smtp-settings"
WEBHOOK_GUIDE_URL = DOCS_BASE_URL + "/configuration/#webhook-settings"
SECRETS_GUIDE_URL = DOCS_BASE_URL + "/configuration/#storing-secrets"
TLS_GUIDE_URL = DOCS_BASE_URL + "/configuration/#tls-verification"
INTERVALS_GUIDE_URL = DOCS_BASE_URL + "/usage/#check-intervals"
TERMINAL_GUIDE_URL = DOCS_BASE_URL + "/usage/#terminal-output"
DOCTOR_GUIDE_URL = DOCS_BASE_URL + "/troubleshooting/#doctor-preflight"
CONNECTION_GUIDE_URL = DOCS_BASE_URL + "/troubleshooting/#connection-problems"
DESCRIPTOR_LIMIT_GUIDE_URL = DOCS_BASE_URL + "/troubleshooting/#too-many-open-files"

# Labels of the two Doctor checks that gate the optional delivery tests, matched by prefix so each can name its channel
SMTP_READY_CHECK_LABEL = "SMTP connection and login succeeded"
WEBHOOK_READY_CHECK_LABEL = "Webhook URL, headers and alert choices look valid"

# The label every sibling monitor uses when email alerts are on but the settings they would use cannot deliver
EMAIL_UNUSABLE_CHECK_LABEL = "Email alerts are enabled but unusable"
OAUTH_GUIDE_URL = DOCS_BASE_URL + "/configuration/#spotify-oauth-app"
SCROBBLE_AUTH_GUIDE_URL = DOCS_BASE_URL + "/configuration/#spotify-recent-play-authorization"
LASTFM_API_KEY_GUIDE_URL = DOCS_BASE_URL + "/configuration/#lastfm-api-key"
SCROBBLE_HEALTH_GUIDE_URL = DOCS_BASE_URL + "/configuration/#lastfm-scrobble-health"
SPOTIFY_WEB_LOGIN_URL = "https://open.spotify.com/"
SPOTIFY_DEVELOPER_DASHBOARD_URL = "https://developer.spotify.com/dashboard"
SPOTIFY_APPS_GUIDE_URL = "https://developer.spotify.com/personal/documentation/web-api/concepts/apps"
SPOTIFY_PKCE_GUIDE_URL = "https://developer.spotify.com/personal/documentation/web-api/concepts/authorization-code-pkce-flow"
SPOTIFY_QUOTA_GUIDE_URL = "https://developer.spotify.com/personal/documentation/web-api/concepts/rate-limits-personal"
SPOTIFY_SCROBBLE_AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
SPOTIFY_SCROBBLE_TOKEN_URL = "https://accounts.spotify.com/api/token"
SPOTIFY_SCROBBLE_RECENT_URL = "https://api.spotify.com/v1/me/player/recently-played"
SPOTIFY_SCROBBLE_ME_URL = "https://api.spotify.com/v1/me"
SPOTIFY_SCROBBLE_SCOPE = "user-read-recently-played"
LASTFM_API_ACCOUNTS_URL = "https://www.last.fm/api/accounts"
# Shown wherever the Last.fm API key is requested
LASTFM_PRO_NOTICE = "From 1 December 2026 Last.fm requires a Pro subscription on the account that owns the API key"
CONTAINER_PLAYBACK_WARNING = "Host Spotify auto-play is unavailable by default inside the container because the container cannot control the Spotify client running on the host. Run Spotify Monitor locally if you need TRACK_SONGS or --track-in-spotify."

STARTUP_BANNER = r"""
 .---------------.    ____              _   _  __
|  |||  |  ||||  |   / ___| _ __   ___ | |_(_)/ _|_   _
|  ||| ||| ||||| |   \___ \| '_ \ / _ \| __| | |_| | | |
|  || |||||| ||| |    ___) | |_) | (_) | |_| |  _| |_| |
|   |  ||||   |  |   |____/| .__/ \___/ \__|_|_|  \__, |
 '---------------'         |_|                    |___/
                      __  __             _ _
                     |  \/  | ___  _ __ (_) |_ ___  _ __
                     | |\/| |/ _ \| '_ \| | __/ _ \| '__|
                     | |  | | (_) | | | | | || (_) | |
                     |_|  |_|\___/|_| |_|_|\__\___/|_|"""

import sys
import contextvars
import functools

# Declared once so the startup gate, the packaging metadata and any later environment check cannot disagree
MINIMUM_PYTHON_VERSION = (3, 9)
MINIMUM_PYTHON_VERSION_TEXT = ".".join(str(part) for part in MINIMUM_PYTHON_VERSION)

if sys.version_info < MINIMUM_PYTHON_VERSION:
    print(f"* Error: Python version {MINIMUM_PYTHON_VERSION_TEXT} or higher required !")
    sys.exit(1)

import importlib.util
import ast
import time
import textwrap
import json
import os
import configparser
import sqlite3
from datetime import datetime, timedelta
from dateutil import relativedelta
import calendar
import math
import requests as req
import signal
import smtplib
import ssl
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import argparse
import csv
import getpass
from urllib.parse import parse_qs, quote_plus, quote, unquote, urlencode, urljoin, urlparse, urlsplit
import subprocess
import platform
import re
import ipaddress
import webbrowser
from html import escape, unescape
import base64
import hashlib
import random
import shutil
import shlex
import tempfile
import socket
from io import BytesIO
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
import secrets
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union, cast
from email.utils import parseaddr, parsedate_to_datetime

import urllib3

SESSION = req.Session()
WEBHOOK_SESSION = req.Session()

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Cap server-provided Retry-After to avoid long blocking sleeps on 429 responses
MAX_RETRY_AFTER_SECONDS = 60

# Limit scrobble health to one immediate HTTP retry before its monitoring loop backs off
SCROBBLE_HEALTH_HTTP_RETRIES = 1

# Pause briefly before the immediate Spotify refresh-token retry
SCROBBLE_HEALTH_IMMEDIATE_RETRY_DELAY = 1

# Keep webhook delivery independent from Spotify API retries and long server timers
WEBHOOK_MAX_ATTEMPTS = 2
WEBHOOK_MAX_RETRY_AFTER_SECONDS = 5.0
WEBHOOK_FALLBACK_RETRY_SECONDS = 1.0
WEBHOOK_TIMEOUT_SECONDS = 10
WEBHOOK_EMBED_TITLE_LIMIT = 256
WEBHOOK_EMBED_DESCRIPTION_LIMIT = 4096
NTFY_MESSAGE_LIMIT_BYTES = 4095
NTFY_TRUNCATION_SUFFIX = "\n\n[Notification truncated to fit ntfy's 4 KB message limit]"
NTFY_IMAGE_DOWNLOAD_LIMIT_BYTES = 5 * 1024 * 1024
NTFY_IMAGE_DOWNLOAD_CHUNK_BYTES = 64 * 1024
NTFY_IMAGE_PIXEL_LIMIT = 25_000_000
NTFY_IMAGE_FILENAME = "spotify-cover.jpg"
NTFY_IMAGE_ALLOWED_HOST_SUFFIXES = ("scdn.co", "spotifycdn.com")

PILImage: Any = None
try:
    from PIL import Image as PILImageModule
    PILImage = PILImageModule
except ImportError:
    pass
NOTIFICATION_IMAGES_AVAILABLE = PILImage is not None

try:
    from colorama import init as colorama_init  # type: ignore[import]
except ImportError:
    colorama_init = None


# Tracks the error alert per channel: what was delivered, how long a channel that failed waits before the next attempt
# and which failure the alert named, so the recovery alert that ends it can name the same failure
class ErrorAlertState:
    # Starts with nothing delivered, no channel on hold and no failure noted
    def __init__(self) -> None:
        self.email_sent = False
        self.webhook_sent = False
        self.email_failures = 0
        self.webhook_failures = 0
        self.email_retry_at = 0
        self.webhook_retry_at = 0
        self.advice: Optional["RecoveryAdvice"] = None
        self.since = 0

    # Forgets the delivered alert, any hold and the noted failure, so the next failure earns each channel a new one
    def reset(self) -> None:
        self.__init__()

    # Remembers the latest failure and when the outage began, so the recovery alert can say what ended
    def note(self, advice: "RecoveryAdvice", since: int) -> None:
        self.advice = advice
        self.since = since

    # Tells whether a channel still owes the alert and its wait after a failed attempt, if any, has passed
    def pending(self, channel: str, enabled, now: int) -> bool:
        return bool(enabled) and not getattr(self, f"{channel}_sent") and now >= getattr(self, f"{channel}_retry_at")

    # Tells whether a channel was owed the failure alert but never received it, so the recovery can tell it the whole story
    def missed(self, channel: str, enabled) -> bool:
        return bool(enabled) and not getattr(self, f"{channel}_sent") and getattr(self, f"{channel}_failures") > 0

    # Records one attempt, holding a channel that failed for a growing wait so a broken server is not dialled on every check
    def record(self, channel: str, attempted: bool, delivered: bool, now: int) -> None:
        if not attempted:
            return
        if delivered:
            setattr(self, f"{channel}_sent", True)
            setattr(self, f"{channel}_failures", 0)
            setattr(self, f"{channel}_retry_at", 0)
            return
        failures = getattr(self, f"{channel}_failures") + 1
        delay = min(ERROR_ALERT_RETRY_SECONDS * 2 ** (failures - 1), ERROR_ALERT_RETRY_MAX_SECONDS)
        setattr(self, f"{channel}_failures", failures)
        setattr(self, f"{channel}_retry_at", now + delay)
        print(f"* The {channel} alert is on hold for {display_time(delay)} after {failures} {'attempt' if failures == 1 else 'attempts'}, then tried again")


# Returns the Pillow requirement that supports the running Python version
def notification_images_requirement() -> str:
    return "Pillow>=11.3.0,<12" if sys.version_info < (3, 10) else "Pillow>=12.0.0"


# Returns the command that installs optional ntfy artwork support, or an empty string inside a container
def notification_images_install_command(method: Optional[str] = None) -> str:
    selected_method = _wizard_install_method() if method is None else method
    if selected_method in ("docker", "compose"):
        return ""
    executable = ("python" if platform.system() == "Windows" else "python3")
    requirement = "spotify_monitor[notification-images]" if selected_method == "pip" else notification_images_requirement()
    return _wizard_render_command([executable, "-m", "pip", "install", requirement])


# Reimports optional Pillow support after an installation and reports whether artwork is available
def refresh_notification_images_availability() -> bool:
    global PILImage, NOTIFICATION_IMAGES_AVAILABLE
    importlib.invalidate_caches()
    try:
        from PIL import Image as reloaded_image_module
        PILImage = reloaded_image_module
    except ImportError:
        PILImage = None
    NOTIFICATION_IMAGES_AVAILABLE = PILImage is not None
    return NOTIFICATION_IMAGES_AVAILABLE


# Browsers supported by the sp_dc cookie importer
IMPORT_BROWSERS = ("firefox", "chrome", "brave", "chromium")
CHROMIUM_IMPORT_BROWSERS = ("chrome", "brave", "chromium")
CONTAINER_FIREFOX_HOSTS = {
    "macos": ("macOS", '"${HOME}/Library/Application Support/Firefox:/home/spotify/.mozilla/firefox:ro"'),
    "linux": ("Linux with a standard Firefox package", '"$HOME/.mozilla/firefox:/home/spotify/.mozilla/firefox:ro"'),
    "linux-snap": ("Linux with Firefox from Snap", '"$HOME/snap/firefox/common/.mozilla/firefox:/home/spotify/.mozilla/firefox:ro"'),
    "linux-flatpak": ("Linux with Firefox from Flatpak", '"$HOME/.var/app/org.mozilla.firefox/.mozilla/firefox:/home/spotify/.mozilla/firefox:ro"'),
    "windows-powershell": ("Windows PowerShell", '"$env:APPDATA\\Mozilla\\Firefox:/home/spotify/.mozilla/firefox:ro"'),
    "windows-cmd": ("Windows Command Prompt", '"%APPDATA%\\Mozilla\\Firefox:/home/spotify/.mozilla/firefox:ro"'),
}

# Names the directory each documented mount reads, shown beside the host label when setup asks which host runs Docker
CONTAINER_FIREFOX_HOST_HINTS = {
    "macos": "Use the Firefox profile under Library/Application Support.",
    "linux": "Use the profile under ~/.mozilla/firefox.",
    "linux-snap": "Use the profile under ~/snap/firefox.",
    "linux-flatpak": "Use the profile under ~/.var/app/org.mozilla.firefox.",
    "windows-powershell": "Use the Firefox profile under $env:APPDATA.",
    "windows-cmd": "Use the Firefox profile under %APPDATA%.",
}


# Returns whether Spotify Monitor is running in a Docker or Docker Compose container
def is_container_environment() -> bool:
    return os.path.exists("/.dockerenv") or bool(os.environ.get("SPOTIFY_MONITOR_DOCKER"))


# Chromium user-data directories, ordered per browser with the distribution install first. Snap and Flatpak builds keep
# separate profile trees, so each is listed and the first root that exists on the machine is the one used
CHROMIUM_USER_DATA_DIRS = {
    "Darwin": {
        "chrome": ("Library/Application Support/Google/Chrome",),
        "brave": ("Library/Application Support/BraveSoftware/Brave-Browser",),
        "chromium": ("Library/Application Support/Chromium",),
    },
    "Linux": {
        "chrome": (".config/google-chrome",),
        "brave": (".config/BraveSoftware/Brave-Browser", "snap/brave/current/.config/BraveSoftware/Brave-Browser", ".var/app/com.brave.Browser/config/BraveSoftware/Brave-Browser"),
        "chromium": (".config/chromium", "snap/chromium/common/chromium", ".var/app/org.chromium.Chromium/config/chromium"),
    },
}

# Error text shared by all rejected Spotify target forms
TARGET_INPUT_ERROR = "Invalid Spotify target. Use a raw user ID, spotify:user:USER_ID or https://open.spotify.com/user/USER_ID."

# Spotify object types this tool builds links for, matched as whole URI parts
SPOTIFY_OBJECT_TYPES = frozenset({"user", "artist", "track", "album", "playlist"})

# Stable machine-readable recovery categories exposed to tests and future renderers
RECOVERY_CODES = frozenset({"config.missing", "config.invalid", "config.insecure", "dependency.missing", "secret.missing", "secret.entry", "auth.cookie_invalid", "auth.client_invalid", "auth.rejected", "auth.scrobble_expired", "auth.api_key_invalid", "network.unavailable", "network.timeout", "spotify.rate_limited", "spotify.quota_exceeded", "spotify.unavailable", "lastfm.pro_required", "lastfm.rate_limited", "lastfm.unavailable", "target.invalid", "target.not_found", "target.not_visible", "smtp.invalid", "smtp.authentication", "smtp.connection", "webhook.invalid", "webhook.rejected", "webhook.rate_limited", "webhook.connection", "file.unreadable", "file.unwritable", "resource.exhausted", "file.exists", "unknown"})


# Stores one stable recovery category with safe user-facing guidance
@dataclass(frozen=True)
class RecoveryAdvice:
    code: str
    summary: str
    fix: str
    retryable: bool
    detail: str = ""


# Carries structured recovery advice through exception boundaries
class RecoveryError(Exception):
    # Initializes a structured recovery exception without exposing technical detail
    def __init__(self, advice: RecoveryAdvice, cause: Optional[BaseException] = None):
        self.advice = advice
        self.cause = cause
        if cause is not None:
            self.__cause__ = cause
        super().__init__(advice.summary)


# The four shared status markers. A fifth neutral marker is the single biggest source of drift between these
# tools, because every state it would cover is a state the others already call PASS
DOCTOR_STATUSES = ("PASS", "WARN", "FAIL", "SKIP")

# A check interval below this invites the Spotify rate limiter, which stops the tool seeing anything
DOCTOR_MIN_SAFE_CHECK_INTERVAL = 30
# The live feed tolerates faster polling, so its warning floor is the Last.fm style active interval
DOCTOR_MIN_SAFE_LIVE_CHECK_INTERVAL = 5

# The fixed section order the report renders in, chosen so each section depends only on the ones above it
DOCTOR_SECTIONS = ("Environment", "Configuration", "Authentication", "Metadata", "Connectivity", "Target", "Scrobble health", "Notifications")

# Delivery results are printed as they happen rather than inside a section, but they still count in the summary
DOCTOR_DELIVERY_SECTION = "Optional delivery tests"

# The theme entry each doctor result marker is drawn in, so a failure reads as one at a glance
DOCTOR_MARK_STYLES = {"PASS": "boolean_true", "WARN": "warning", "FAIL": "error", "SKIP": "info"}


# Stores one doctor result before the report is rendered
@dataclass(frozen=True)
class DoctorCheck:
    section: str
    status: str
    label: str
    detail: str = ""
    advice: Optional[RecoveryAdvice] = None


# Collects doctor checks and shared authenticated data for dependent checks
@dataclass
class DoctorReport:
    checks: List[DoctorCheck] = field(default_factory=list)
    access_token: Optional[str] = field(default=None, repr=False)
    buddy_list: Optional[dict] = None
    authentication_advice: Optional[RecoveryAdvice] = None
    # The response of the backend that is not selected, fetched only when the selected one fails or omits the target
    other_buddy_list: Optional[dict] = None
    # The target and files the printed backend switch command names
    target_value: Optional[str] = None
    config_path: Optional[str] = None
    env_path: Optional[str] = None


# Stores one completed Spotify play used by scrobble health comparisons
@dataclass(frozen=True)
class SpotifyPlay:
    played_at: float
    artist: str
    track: str
    duration_ms: int = 0
    uri: str = ""


# Stores one completed Last.fm scrobble used by health comparisons
@dataclass(frozen=True)
class LastfmScrobble:
    played_at: float
    artist: str
    track: str


# Stores the evidence and status produced by one scrobble health comparison
@dataclass(frozen=True)
class ScrobbleHealthEvaluation:
    status: str
    unmatched: tuple[SpotifyPlay, ...] = ()
    latest_match_at: float = 0
    latest_spotify_at: float = 0
    latest_lastfm_at: float = 0
    matches: tuple[tuple[SpotifyPlay, LastfmScrobble], ...] = ()


# Stores one startup setting and its output routing
@dataclass(frozen=True)
class StartupSummaryRow:
    label: str
    value: str
    concise: bool = False
    full: bool = True


# Prints the selected ASCII startup banner with a separately aligned version
def print_startup_banner() -> None:
    # Each line carries its own colour so the whole banner sits inside a colour span. The line rules skip
    # text that is already coloured, which keeps the ASCII art from being read as quoted names or dates
    print("\n".join(colorize("header", line) if line else line for line in STARTUP_BANNER.splitlines()))
    print(colorize("info", f"{'':21}v{VERSION}") + "\n")


# Returns True when a configured value is empty or still uses its shipped placeholder
def is_missing_or_placeholder(value: Any, placeholders: Sequence[str] = ()) -> bool:
    return not isinstance(value, str) or not value.strip() or value in placeholders


# Returns all complete secret values currently known to the process
def known_secret_values(extra_values: Sequence[Any] = ()) -> List[str]:
    values: List[str] = []
    for key in SECRET_KEYS:
        value = globals().get(key)
        if isinstance(value, str) and value and not value.startswith("your_"):
            values.append(value)
    webhook_headers = globals().get("WEBHOOK_HEADERS")
    if isinstance(webhook_headers, dict):
        for key, value in webhook_headers.items():
            if isinstance(key, str) and key.casefold() == "authorization" and isinstance(value, str) and value:
                values.append(value)
    for key in ("SP_CACHED_ACCESS_TOKEN", "SP_CACHED_REFRESH_TOKEN", "SP_CACHED_CLIENT_TOKEN", "SP_CACHED_OAUTH_APP_TOKEN", "SP_CACHED_WEB_ACCESS_TOKEN", "SP_CACHED_SCROBBLE_ACCESS_TOKEN"):
        value = globals().get(key)
        if isinstance(value, str) and value:
            values.append(value)
    for value in extra_values:
        if isinstance(value, str) and value:
            values.append(value)
    return sorted(set(values) | set(_DELIVERY_SECRET_VALUES.get()), key=len, reverse=True)


# Redacts credentials and serialized secret fields from arbitrary error text
def sanitize_error_text(value: Any, extra_secrets: Sequence[Any] = ()) -> str:
    text = str(value or "")
    for secret in known_secret_values(extra_secrets):
        text = text.replace(secret, "<redacted>")
    patterns = (
        (r"(?m)(\b(?:SP_DC_COOKIE|REFRESH_TOKEN|SPOTIFY_SCROBBLE_REFRESH_TOKEN|SP_APP_CLIENT_ID|SP_APP_CLIENT_SECRET|SMTP_PASSWORD|WEBHOOK_URL|NTFY_ACCESS_TOKEN)\b\s*=\s*).*$", r"\1<redacted>"),
        (r"(?i)(authorization['\"]?\s*[:=]\s*['\"]?bearer\s+)[^\s,;'\"}]+", r"\1<redacted>"),
        (r"(?i)(cookie\s*[:=][^\r\n]*?sp_dc\s*=\s*)[^\s;,;'\"}]+", r"\1<redacted>"),
        (r"(?i)(\bsp_dc\s*=\s*)[^\s;,;'\"}]+", r"\1<redacted>"),
        (r"(?i)(['\"]?(?:access_token|refresh_token|client-token|client_token|smtp_password|webhook_url|ntfy_access_token)['\"]?\s*[:=]\s*['\"]?)[^\s,;'\"}]+", r"\1<redacted>"),
    )
    for pattern, replacement in patterns:
        text = re.sub(pattern, replacement, text)
    return text


# Extracts an HTTP status code from requests-style exceptions or response objects
def recovery_http_status(error: Any) -> Optional[int]:
    response = getattr(error, "response", None)
    status = getattr(response, "status_code", None)
    if status is None:
        status = getattr(error, "status_code", None)
    try:
        return int(status) if status is not None else None
    except (TypeError, ValueError):
        return None


# Creates recovery advice with redacted diagnostics and credential-free generated instructions
def make_recovery_advice(code: str, summary: str, fix: str, retryable: bool, detail: Any = "") -> RecoveryAdvice:
    if code not in RECOVERY_CODES:
        raise ValueError(f"Unsupported recovery code: {code}")
    # Callers build fix from instructions and non-secret arguments, since replacing matching credentials would corrupt commands
    return RecoveryAdvice(code, sanitize_error_text(summary), fix, retryable, sanitize_error_text(detail))


# Adds a directly relevant documentation link on its own line
def recovery_fix_with_guide(fix: str, guide_url: str) -> str:
    return f"{fix}\nGuide: {guide_url}"


# Escapes text for an HTML email body and keeps its line breaks, which HTML would otherwise collapse into spaces
def html_text(text: str) -> str:
    return escape(text).replace("\n", "<br>")


# Wraps one rendered fragment in the document every HTML alert body shares
def html_email_body(content: str) -> str:
    return f"<html><head></head><body>{content}</body></html>"


# Turns a bare URL inside already escaped HTML text into a link, so an alert that prints a guide link is clickable
def html_autolink_urls(content: str) -> str:
    return re.sub(r"(?<![\"'=])(https?://[^\s<>\"']+[^\s<>\"'.,;:!?)\]])", r'<a href="\1">\1</a>', str(content))


# Returns the advice an optional package that is missing carries, naming what the run loses and how to install it
def missing_dependency_advice(package: str, effect: str, install_command: str, alternative: str = "") -> RecoveryAdvice:
    return make_recovery_advice("dependency.missing", f"{effect} because the optional '{package}' package is missing", recovery_fix_with_guide((f"Install it with: {install_command}" if install_command else "Use a published Docker image or add it to your own image build") + (f". {alternative}" if alternative else ""), INSTALLATION_GUIDE_URL), False)


# Returns the advice a cancelled secret entry reports, worded the same way by every one-shot secret command
def secret_entry_cancelled_advice(subject, flag, guide_url):
    return make_recovery_advice("secret.entry", f"{subject[:1].upper()}{subject[1:]} setup was cancelled and the dotenv file was not changed", recovery_fix_with_guide(f"Run {flag} again when you have the value ready", guide_url), False)


# Returns the advice a declined secret replacement reports, worded the same way by every one-shot secret command
def secret_replacement_declined_advice(subject, flag, guide_url, plural=False):
    kept = "were left as they are" if plural else "was left as it is"
    return make_recovery_advice("secret.entry", f"The saved {subject} {kept} and the dotenv file was not changed", recovery_fix_with_guide(f"Run {flag} again and answer y to replace the saved value", guide_url), False)


# Returns the dotenv path this run was given when a file was named and discovery is on, otherwise None
def active_dotenv_path():
    return None if not DOTENV_FILE or str(DOTENV_FILE).casefold() == "none" else DOTENV_FILE


# Returns the config path this run was given, or the "none" sentinel when discovery was switched off
def active_config_path():
    return CLI_CONFIG_PATH or ("none" if CONFIG_DISCOVERY_DISABLED else None)


# Names the other browsers the import accepts
def cookie_auth_recovery_browser_hint(method: Optional[str] = None) -> str:
    # Nothing records which browser a cookie came from, so a message built around the Firefox command names the
    # alternatives rather than sending a Chrome or Brave user to a browser they may not even have
    others = [browser for browser in _wizard_import_browsers(method or _wizard_install_method()) if browser != "firefox"]
    if not others:
        return ""
    listed = f"{', '.join(others[:-1])} or {others[-1]}" if len(others) > 1 else others[0]
    return f" (use --browser {listed} to import from one of those instead)"


# Returns install-aware cookie recovery guidance with host-specific container instructions
def cookie_auth_recovery_fix() -> str:
    method = _wizard_install_method()
    if not is_container_environment():
        firefox_command = _wizard_firefox_import_cmd(method, active_dotenv_path(), config_path=active_config_path())
        return f"Open {SPOTIFY_WEB_LOGIN_URL} in Firefox. Sign in to the Spotify account used for monitoring then run: {firefox_command}{cookie_auth_recovery_browser_hint(method)}"
    private_command = _wizard_set_sp_dc_cmd(method, Path.cwd() / ".env")
    return f"Open {SPOTIFY_WEB_LOGIN_URL} in Firefox on the host and sign in. Then use the host-specific read-only profile import command in the guide below.\nManual fallback with hidden entry: {private_command}"


# Returns the cookie guide section that matches the active installation
def cookie_auth_recovery_guide_url() -> str:
    return CONTAINER_FIREFOX_GUIDE_URL if is_container_environment() else COOKIE_GUIDE_URL


# Builds a directly usable Spotify profile URL from a normalized user ID
def spotify_user_profile_url(user_id: str) -> str:
    return f"https://open.spotify.com/user/{quote(user_id, safe='')}"


# Yields the exception and each cause or context up to max_depth, to walk an exception chain
def iter_exc_chain(error, max_depth=8):
    current = error
    for _ in range(max_depth):
        if current is None:
            return
        yield current
        current = getattr(current, "__cause__", None) or getattr(current, "__context__", None)


# Names the transport failure behind an exception chain, since a timeout raised with no message leaves the text rules nothing to read
def network_failure_code(error):
    timed_out = False
    unreachable = False
    for current in iter_exc_chain(error):
        name = type(current).__name__
        # A TLS failure has its own advice, so a chain that names one is left to the rules that recognize it
        if "SSL" in name or "Certificate" in name:
            return ""
        if isinstance(current, TimeoutError) or "Timeout" in name:
            timed_out = True
        elif isinstance(current, ConnectionError) or name in ("gaierror", "herror") or any(term in name for term in ("Connect", "ProxyError", "NameResolution", "Unreachable")):
            unreachable = True
    if timed_out:
        return "network.timeout"
    return "network.unavailable" if unreachable else ""


# Reports whether this process hit the local file descriptor limit rather than a remote failure
def is_too_many_open_files(error):
    for current in iter_exc_chain(error):
        if isinstance(current, OSError) and getattr(current, "errno", None) == 24:
            return True
        # A server controls the wording of its own reply, so its text never proves a local limit here
        if getattr(current, "response", None) is not None:
            continue
        message = str(current).lower()
        if "too many open files" in message or re.search(r"\berrno 24\b", message):
            return True
    return False


# Returns the next step for a failure no rule recognized, since a run already printing the technical cause cannot be told to re-run for it
def unknown_failure_fix():
    return "Run --doctor and review the technical detail below, then open an issue with this output if the failure continues" if DEBUG_MODE else "Run --doctor. If the issue continues retry with --debug and review the sanitized technical detail"


# What to do about a network failure the monitor retries on its own, shared by the timeout and unreachable advices
TRANSIENT_NETWORK_FIX = "Usually nothing to do, the tool retries on its own. If it continues, check network access, DNS, firewall and proxy settings"


# Explains how to save longer polling intervals or repeat their command-line overrides
def polling_interval_fix(scrobble_health: bool = False) -> str:
    if scrobble_health:
        settings = "SCROBBLE_HEALTH_CHECK_INTERVAL"
        options = "--scrobble-check-interval SECONDS"
    elif live_activity_backend():
        settings = "SPOTIFY_LIVE_CHECK_INTERVAL and SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL"
        options = "--check-interval SECONDS and --active-check-interval SECONDS"
    else:
        settings = "SPOTIFY_CHECK_INTERVAL"
        options = "--check-interval SECONDS"
    return f"Increase {settings} in a configuration file you load and restart. Alternatively, restart with larger values for {options} and include those options on each run"


# Tells whether a status code appears in a message as a whole number, so 4290 or a path segment such as /429 does not read as 429
def mentions_status_code(code, message):
    return re.search(rf"(?<![\w/]){code}(?!\w)", message) is not None


# Classifies a failed Last.fm request by its Last.fm error number, HTTP status or transport failure
def classify_lastfm_error(error: "LastfmRequestError", safe_detail: str) -> RecoveryAdvice:
    code = error.lastfm_code
    status = error.status_code
    if code == 33:
        return make_recovery_advice("lastfm.pro_required", "Last.fm requires a Pro subscription on the account that owns the API key", recovery_fix_with_guide("Subscribe to Last.fm Pro on the Last.fm account that owns the API key. The key works again once the subscription is active", LASTFM_API_KEY_GUIDE_URL), False, safe_detail)
    if code in (10, 26):
        return make_recovery_advice("auth.api_key_invalid", "Last.fm rejected the configured API key", recovery_fix_with_guide(f"Copy the API key from {LASTFM_API_ACCOUNTS_URL} and save it with --set-lastfm-credentials", LASTFM_API_KEY_GUIDE_URL), False, safe_detail)
    if code == 29 or (code is None and status == 429):
        return make_recovery_advice("lastfm.rate_limited", "Last.fm is rate limiting requests", recovery_fix_with_guide(f"The monitor will retry automatically. If rate limiting continues: {polling_interval_fix(True)}", INTERVALS_GUIDE_URL), True, safe_detail)
    if code in (6, 7) or (code is None and status == 404):
        return make_recovery_advice("target.not_found", "Last.fm has no user with that name", recovery_fix_with_guide("Check LASTFM_USERNAME or the --lastfm-username value. A renamed or deleted profile cannot be checked", SCROBBLE_HEALTH_GUIDE_URL), False, safe_detail)
    if code == 17:
        return make_recovery_advice("target.not_visible", "The Last.fm profile hides its recent listening information", recovery_fix_with_guide("Turn off 'Hide recent listening information' in the privacy settings of that Last.fm profile", SCROBBLE_HEALTH_GUIDE_URL), False, safe_detail)
    if code in (8, 11, 16) or (code is None and status is not None and 500 <= status <= 599):
        return make_recovery_advice("lastfm.unavailable", "Last.fm is temporarily unavailable", recovery_fix_with_guide("Usually nothing to do, the tool retries on its own. If it continues, wait for Last.fm to recover", CONNECTION_GUIDE_URL), True, safe_detail)
    if code is not None:
        return make_recovery_advice("unknown", f"Last.fm rejected the request with error {code}" + (f": {error.reason}" if error.reason else ""), recovery_fix_with_guide(unknown_failure_fix(), DOCTOR_GUIDE_URL), True, safe_detail)
    if status is not None and status >= 400:
        return make_recovery_advice("unknown", f"Last.fm rejected the request with HTTP {status}", recovery_fix_with_guide(unknown_failure_fix(), DOCTOR_GUIDE_URL), True, safe_detail)
    if any(isinstance(current, req.exceptions.SSLError) for current in iter_exc_chain(error)):
        return make_recovery_advice("network.unavailable", "A secure connection to Last.fm could not be established", recovery_fix_with_guide("Check the system clock, CA certificates, firewall and TLS-inspecting proxy settings then retry", TLS_GUIDE_URL), True, safe_detail)
    transport_code = network_failure_code(error)
    if transport_code == "network.timeout":
        return make_recovery_advice("network.timeout", "Last.fm did not answer in time", recovery_fix_with_guide(TRANSIENT_NETWORK_FIX, CONNECTION_GUIDE_URL), True, safe_detail)
    if transport_code == "network.unavailable":
        return make_recovery_advice("network.unavailable", "Last.fm could not be reached", recovery_fix_with_guide(TRANSIENT_NETWORK_FIX, CONNECTION_GUIDE_URL), True, safe_detail)
    if status is not None:
        return make_recovery_advice("lastfm.unavailable", "Last.fm returned an unexpected response", recovery_fix_with_guide("Usually nothing to do, the tool retries on its own. If it continues, wait for Last.fm to recover", CONNECTION_GUIDE_URL), True, safe_detail)
    return make_recovery_advice("unknown", "The Last.fm request failed", recovery_fix_with_guide(unknown_failure_fix(), DOCTOR_GUIDE_URL), True, safe_detail)


# Classifies a user-facing failure using typed errors, HTTP status and explicit context
def classify_recovery_error(error: Any = None, context: str = "runtime", detail: Any = "", target_user_id: Optional[str] = None) -> RecoveryAdvice:
    if isinstance(error, RecoveryError):
        return error.advice
    raw_message = str(detail or error or "").lower()
    safe_detail = sanitize_error_text(detail or error)
    # Both are matched, since a caller that adds context would otherwise hide the error text the rules read
    message = " ".join(part for part in (str(detail or ""), str(error or "")) if part).lower()
    status = recovery_http_status(error)

    # Checked ahead of every context, since a local descriptor limit is not a failure of whatever call hit it
    if error is not None and is_too_many_open_files(error):
        return make_recovery_advice("resource.exhausted", "This process ran out of file descriptors, which is a local limit and not a Spotify problem", recovery_fix_with_guide("Raise the file descriptor limit, for example with 'ulimit -n 4096', or set LimitNOFILE= if you run under systemd, then restart the tool", DESCRIPTOR_LIMIT_GUIDE_URL), False, safe_detail)

    if isinstance(error, LastfmRequestError):
        return classify_lastfm_error(error, safe_detail)
    if isinstance(error, SpotifyQuotaExceededError):
        wait_text = f" Spotify requested a wait of {display_time(error.retry_after)}." if error.retry_after is not None else ""
        fix = f"Wait for the user-owned Spotify app quota to recover.{wait_text} If this repeats: {polling_interval_fix(True)}. Personal tier quota is shared across apps owned by the same developer account"
        return make_recovery_advice("spotify.quota_exceeded", "Spotify recent-play application quota is exhausted", recovery_fix_with_guide(fix, SPOTIFY_QUOTA_GUIDE_URL), True, safe_detail)
    if isinstance(error, SpotifyScrobbleAuthorizationError):
        if context == "authorize_scrobble_health":
            if "interactive terminal" in raw_message:
                fix = "Run the command in an interactive terminal so it can open authorization and accept the redirected URL"
            elif "client id" in raw_message:
                fix = f"Run --setup-scrobble-health to save the app settings or create an app at {SPOTIFY_DEVELOPER_DASHBOARD_URL} and include --scrobble-client-id CLIENT_ID each time you authorize or start monitoring"
            elif "redirect uri" in raw_message:
                fix = "Register the exact redirect URI in the Spotify app settings. Save the same value as SPOTIFY_SCROBBLE_REDIRECT_URI in a configuration file you load or include --scrobble-redirect-uri URI each time you authorize or start monitoring"
            else:
                fix = "Check the Spotify app settings then retry --authorize-scrobble-health"
            return make_recovery_advice("auth.scrobble_expired", safe_detail or "Spotify recent-play authorization did not complete", recovery_fix_with_guide(fix, SCROBBLE_AUTH_GUIDE_URL), False, safe_detail)
        fix = "Run --authorize-scrobble-health to grant read-only recent-play access again"
        return make_recovery_advice("auth.scrobble_expired", safe_detail or "Spotify recent-play authorization is missing or expired", recovery_fix_with_guide(fix, SCROBBLE_AUTH_GUIDE_URL), False, safe_detail)

    if context == "browser_import":
        if any(term in message for term in ("network", "connectivity", "timed out", "name resolution")):
            return make_recovery_advice("network.unavailable", safe_detail or "Browser cookie validation could not reach Spotify", recovery_fix_with_guide("Check connectivity then retry the selected authentication command", CONNECTION_GUIDE_URL), True, safe_detail)
        if any(term in message for term in ("invalid or expired", "authentication rejected", "no sp_dc", "nonempty sp_dc")):
            return make_recovery_advice("auth.cookie_invalid", safe_detail or "No valid sp_dc cookie was found", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False, safe_detail)
        if any(term in message for term in ("database", "cookie file", "cookies.sqlite", "could not read dotenv")):
            return make_recovery_advice("file.unreadable", safe_detail or "The browser cookie database could not be read", recovery_fix_with_guide("Close the browser, verify the selected profile or cookie database path then retry", COOKIE_GUIDE_URL), False, safe_detail)
        if any(term in message for term in ("update dotenv", "dotenv destination", "file permissions")):
            return make_recovery_advice("file.unwritable", safe_detail or "The dotenv destination could not be updated", recovery_fix_with_guide("Choose a writable --env-file path then retry", SECRETS_GUIDE_URL), False, safe_detail)
        return make_recovery_advice("unknown", safe_detail or "Browser cookie import failed", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False, safe_detail)

    if context == "set_sp_dc":
        if "interactive terminal" in message:
            return make_recovery_advice("unknown", "--set-sp-dc requires an interactive terminal", recovery_fix_with_guide("Run --set-sp-dc from an interactive shell so getpass can hide the cookie", MANUAL_COOKIE_GUIDE_URL), False, safe_detail)
        if any(term in message for term in ("network", "connectivity", "timed out", "name resolution")):
            return make_recovery_advice("network.unavailable", "Spotify cookie validation could not reach Spotify", recovery_fix_with_guide("Check connectivity then run the private entry command again", CONNECTION_GUIDE_URL), True, safe_detail)
        if any(term in message for term in ("invalid or expired", "authentication rejected", "no nonempty", "rejected")):
            return make_recovery_advice("auth.cookie_invalid", "Spotify rejected the entered sp_dc cookie", recovery_fix_with_guide("Sign in at https://open.spotify.com/ then run the private entry command again", MANUAL_COOKIE_GUIDE_URL), False, safe_detail)
        if any(term in message for term in ("dotenv", "file permissions", "writable path")):
            return make_recovery_advice("file.unwritable", "The dotenv destination could not be updated", recovery_fix_with_guide("Choose a writable --env-file path then retry", SECRETS_GUIDE_URL), False, safe_detail)
        return make_recovery_advice("unknown", "SP_DC_COOKIE was not changed", recovery_fix_with_guide("Run the private entry command again or use Firefox import", MANUAL_COOKIE_GUIDE_URL), False, safe_detail)

    if context == "set_webhook_url":
        if "interactive terminal" in message:
            return make_recovery_advice("webhook.invalid", "--set-webhook-url needs an interactive terminal", recovery_fix_with_guide("Run --set-webhook-url in a terminal window so the webhook URL stays hidden while you paste it", WEBHOOK_GUIDE_URL), False, safe_detail)
        if any(term in message for term in ("dotenv", "file permissions", "writable path")):
            return make_recovery_advice("file.unwritable", "Spotify Monitor could not save the webhook URL in the private settings file", recovery_fix_with_guide("Check file permissions or choose another file with --env-file PATH", SECRETS_GUIDE_URL), False, safe_detail)
        return make_recovery_advice("webhook.invalid", "The webhook URL was not changed", recovery_fix_with_guide("Copy a fresh Discord or ntfy webhook URL then run --set-webhook-url again", WEBHOOK_GUIDE_URL), False, safe_detail)

    if context == "set_lastfm_credentials":
        if "interactive terminal" in message:
            return make_recovery_advice("secret.missing", "--set-lastfm-credentials needs an interactive terminal", recovery_fix_with_guide("Run --set-lastfm-credentials in a terminal window so the API key stays hidden while you paste it", SECRETS_GUIDE_URL), False, safe_detail)
        if any(term in message for term in ("dotenv", "file permissions", "writable path", "readable utf-8")):
            return make_recovery_advice("file.unwritable", "Spotify Monitor could not save the Last.fm API key", recovery_fix_with_guide("Check file permissions or choose another file with --env-file PATH", SECRETS_GUIDE_URL), False, safe_detail)
        return make_recovery_advice("secret.missing", "The Last.fm API key was not changed", recovery_fix_with_guide("Run --set-lastfm-credentials again and enter the API key through the hidden prompt", SECRETS_GUIDE_URL), False, safe_detail)

    if context == "config_missing":
        summary = "The requested configuration file was not found"
        if safe_detail:
            summary += f": {safe_detail.removeprefix('Configuration file not found: ')}"
        return make_recovery_advice("config.missing", summary, recovery_fix_with_guide("Verify the --config-file path or generate a new config at that path", CONFIG_GUIDE_URL), False, safe_detail)
    if context == "config_invalid":
        return make_recovery_advice("config.invalid", "The configuration file could not be loaded", recovery_fix_with_guide("Correct the reported config line or generate a fresh config at another path then retry", CONFIG_GUIDE_URL), False, safe_detail)
    if context == "dependency":
        dependency = getattr(error, "name", None) or safe_detail or "required package"
        return make_recovery_advice("dependency.missing", f"A required dependency is missing: {dependency}", recovery_fix_with_guide("Install the project requirements then retry", INSTALLATION_GUIDE_URL), False, safe_detail)
    if context == "secret":
        if "LASTFM_API_KEY" in safe_detail:
            fix = "Run --set-lastfm-credentials from an interactive terminal"
        elif "SPOTIFY_SCROBBLE_REFRESH_TOKEN" in safe_detail:
            fix = "Run --authorize-scrobble-health from an interactive terminal"
        else:
            fix = "Provide the required secret through a dotenv file, environment variable or supported command-line option"
        return make_recovery_advice("secret.missing", safe_detail or "A required secret is missing", recovery_fix_with_guide(fix, SECRETS_GUIDE_URL), False)
    if context == "target_missing":
        return make_recovery_advice("target.invalid", "No Spotify target was provided", recovery_fix_with_guide("Provide a positional user ID, spotify:user URI or Spotify profile URL on each run or save TARGET_USER_URI_ID in a configuration file you load", QUICK_START_GUIDE_URL), False)
    if context == "target_invalid":
        return make_recovery_advice("target.invalid", "Invalid Spotify target", recovery_fix_with_guide("Pass a raw user ID, spotify:user:USER_ID or https://open.spotify.com/user/USER_ID", TARGET_GUIDE_URL), False, safe_detail)
    if context == "target_not_visible":
        sharing = "The target must share listening activity with all followers or with selected people that include that account"
        fix = f"Confirm the target appears in Spotify Friend Activity for the account represented by these credentials. {sharing}"
        if target_user_id:
            fix = f"Follow this profile from the Spotify account represented by these credentials, unless the target shares listening activity with that account directly:\nProfile: {spotify_user_profile_url(target_user_id)}\n{sharing}"
        if live_activity_backend():
            fix += "\nA private session hides the target until it ends"
        return make_recovery_advice("target.not_visible", "The target is not visible in Spotify Friend Activity", recovery_fix_with_guide(fix, FOLLOWING_GUIDE_URL), False, safe_detail)
    if context == "file_read":
        return make_recovery_advice("file.unreadable", "A required file could not be read", recovery_fix_with_guide("Verify the path, file format and read permissions then retry", CONFIG_GUIDE_URL), False, safe_detail)
    if context == "file_write":
        return make_recovery_advice("file.unwritable", "An output destination is not writable", recovery_fix_with_guide("Choose a writable path and verify its parent directory permissions then retry", CONFIG_GUIDE_URL), False, safe_detail)
    if context == "setup.destination":
        # The wizard reaches this either because a destination was switched off or because the path cannot be written
        if "nowhere to write the private settings" in message:
            return setup_destination_advice("--env-file")
        if "nowhere to write the configuration" in message:
            return setup_destination_advice("--config-file")
        return make_recovery_advice("file.unwritable", safe_detail or "A setup destination cannot be used", recovery_fix_with_guide("Choose a file path inside an existing directory you can write to with --config-file or --env-file", CONFIG_GUIDE_URL), False, safe_detail)
    if context == "file.exists":
        return make_recovery_advice("file.exists", safe_detail or "The destination file already exists", recovery_fix_with_guide("Re-run with --force to replace it after a timestamped backup, or write to a different path with '--generate-config <new-file>'", CONFIG_GUIDE_URL), False, safe_detail)
    if context == "smtp_config":
        return make_recovery_advice("smtp.invalid", safe_detail or "The SMTP configuration is incomplete or invalid", recovery_fix_with_guide("Correct SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, SENDER_EMAIL and RECEIVER_EMAIL then run --send-test-email", SMTP_GUIDE_URL), False, safe_detail)
    if context == "webhook_config":
        return make_recovery_advice("webhook.invalid", "The webhook configuration is invalid" + (f": {safe_detail}" if "WEBHOOK_TEMPLATE" in safe_detail else ""), recovery_fix_with_guide("Check the webhook provider, URL, customization, headers and ntfy access token then run --send-test-webhook", WEBHOOK_GUIDE_URL), False, safe_detail)

    if context == "connectivity":
        # Classified from the error, because the detail names the endpoint rather than the failure. No guide,
        # since no page covers this check and the doctor report already ends with the troubleshooting link
        cause = str(error or "").lower()
        if "timed out" in cause or "timeout" in cause:
            return make_recovery_advice("network.timeout", "The connectivity endpoint did not answer in time", "Check network, DNS, proxy and CHECK_INTERNET_URL settings", True, safe_detail)
        return make_recovery_advice("network.unavailable", "The connectivity endpoint could not be reached", "Check network, DNS, proxy and CHECK_INTERNET_URL settings", True, safe_detail)

    if context.startswith("webhook"):
        if status == 429 or mentions_status_code("429", message) or any(term in message for term in ("too many requests", "rate limit")):
            return make_recovery_advice("webhook.rate_limited", "The webhook service is temporarily limiting new messages", recovery_fix_with_guide("Wait briefly then run --send-test-webhook. Spotify monitoring continues normally", WEBHOOK_GUIDE_URL), True, safe_detail)
        if status is not None and 400 <= status <= 499:
            return make_recovery_advice("webhook.rejected", "The webhook service did not accept the alert", recovery_fix_with_guide("Check that WEBHOOK_PROVIDER matches the saved Discord or ntfy URL then run --send-test-webhook", WEBHOOK_GUIDE_URL), False, safe_detail)
        if status is not None and 500 <= status <= 599:
            return make_recovery_advice("webhook.connection", "The webhook service is temporarily unavailable", recovery_fix_with_guide("Wait briefly then run --send-test-webhook", WEBHOOK_GUIDE_URL), True, safe_detail)
        if isinstance(error, (req.Timeout, TimeoutException, socket.timeout)) or "timed out" in message or " timeout" in message:
            return make_recovery_advice("webhook.connection", "The webhook service took too long to respond", recovery_fix_with_guide("Check your internet connection then run --send-test-webhook", WEBHOOK_GUIDE_URL), True, safe_detail)
        if isinstance(error, (req.RequestException, ConnectionError, socket.gaierror)) or any(term in message for term in ("name resolution", "failed to resolve", "network is unreachable", "connection refused", "connection aborted", "max retries exceeded")):
            return make_recovery_advice("webhook.connection", "Spotify Monitor could not reach the webhook service", recovery_fix_with_guide("Check your internet connection and firewall then run --send-test-webhook", WEBHOOK_GUIDE_URL), True, safe_detail)
        return make_recovery_advice("webhook.connection", "The webhook alert could not be sent", recovery_fix_with_guide("Run --send-test-webhook. If it still fails, retry with --debug", WEBHOOK_GUIDE_URL), True, safe_detail)

    if isinstance(error, smtplib.SMTPAuthenticationError) or status == 535:
        return make_recovery_advice("smtp.authentication", "SMTP authentication was rejected", recovery_fix_with_guide("Verify SMTP_USER and SMTP_PASSWORD. Providers such as Gmail may require an app password then run --send-test-email", SMTP_GUIDE_URL), False, safe_detail)
    if isinstance(error, (smtplib.SMTPException, ConnectionError)) and context.startswith("smtp"):
        return make_recovery_advice("smtp.connection", "The SMTP server connection failed", recovery_fix_with_guide("Verify SMTP_HOST, SMTP_PORT and SMTP_SSL then run --send-test-email", SMTP_GUIDE_URL), True, safe_detail)
    # The chain is read alongside the text, since a transport error can arrive with an empty message
    transport_code = network_failure_code(error)
    if isinstance(error, (req.Timeout, TimeoutException, socket.timeout)) or transport_code == "network.timeout" or "timed out" in message or " timeout" in message:
        code = "smtp.connection" if context.startswith("smtp") else "network.timeout"
        summary = "The SMTP connection timed out" if context.startswith("smtp") else "Spotify did not answer in time"
        fix = recovery_fix_with_guide("Verify SMTP_HOST, SMTP_PORT and network access then run --send-test-email", SMTP_GUIDE_URL) if context.startswith("smtp") else recovery_fix_with_guide(TRANSIENT_NETWORK_FIX, CONNECTION_GUIDE_URL)
        return make_recovery_advice(code, summary, fix, True, safe_detail)
    if isinstance(error, req.exceptions.SSLError) or any(term in message for term in ("certificate verify failed", "tls", "ssl error")):
        if context.startswith("smtp"):
            return make_recovery_advice("smtp.connection", "A secure SMTP connection could not be established", recovery_fix_with_guide("Verify SMTP_HOST, SMTP_PORT and SMTP_SSL plus the system CA certificates then run --send-test-email", SMTP_GUIDE_URL), True, safe_detail)
        return make_recovery_advice("network.unavailable", "A secure connection to Spotify could not be established", recovery_fix_with_guide("Check the system clock, CA certificates, firewall and TLS-inspecting proxy settings then retry", TLS_GUIDE_URL), True, safe_detail)
    if isinstance(error, (req.ConnectionError, socket.gaierror)) or transport_code == "network.unavailable" or any(term in message for term in ("name resolution", "failed to resolve", "network is unreachable", "connection refused", "connection aborted", "max retries exceeded")):
        code = "smtp.connection" if context.startswith("smtp") else "network.unavailable"
        summary = "The SMTP server could not be reached" if context.startswith("smtp") else "Spotify could not be reached"
        fix = recovery_fix_with_guide("Verify SMTP_HOST, SMTP_PORT and network access then run --send-test-email", SMTP_GUIDE_URL) if context.startswith("smtp") else recovery_fix_with_guide(TRANSIENT_NETWORK_FIX, CONNECTION_GUIDE_URL)
        return make_recovery_advice(code, summary, fix, True, safe_detail)

    if status == 429 or mentions_status_code("429", message) or any(term in message for term in ("too many requests", "rate limit")):
        rate_limit_fix = f"Wait before retrying. If rate limiting continues: {polling_interval_fix()}"
        if context == "scrobble_health":
            rate_limit_fix = f"The monitor will retry automatically. If rate limiting continues: {polling_interval_fix(True)}"
        return make_recovery_advice("spotify.rate_limited", "Spotify is rate limiting requests", recovery_fix_with_guide(rate_limit_fix, INTERVALS_GUIDE_URL), True, safe_detail)
    if status is not None and 500 <= status <= 599 or any(term in message for term in ("500 server", "502 server", "503 server", "504 server")):
        return make_recovery_advice("spotify.unavailable", "Spotify is temporarily unavailable", recovery_fix_with_guide("Usually nothing to do, the tool retries on its own. If it continues, wait for Spotify to recover", CONNECTION_GUIDE_URL), True, safe_detail)
    if status == 404 and context.startswith("target"):
        return make_recovery_advice("target.not_found", "The Spotify target was not found", recovery_fix_with_guide("Check the target ID, URI or profile URL then retry", TARGET_GUIDE_URL), False, safe_detail)
    if status == 401 or "401 unauthorized" in message or "unauthorized" in message:
        if context.startswith("cookie"):
            return make_recovery_advice("auth.cookie_invalid", "Spotify rejected the sp_dc cookie", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False, safe_detail)
        if context.startswith("client"):
            return make_recovery_advice("auth.client_invalid", "Spotify rejected the client credentials", recovery_fix_with_guide("Re-export the Spotify Desktop Client login request", CLIENT_GUIDE_URL), False, safe_detail)
        return make_recovery_advice("auth.rejected", "Spotify rejected authentication", recovery_fix_with_guide("Refresh the configured credentials then run --doctor", DOCTOR_GUIDE_URL), False, safe_detail)
    if status == 403 and context == "metadata":
        return make_recovery_advice("spotify.unavailable", "The legacy Spotify metadata path is restricted", recovery_fix_with_guide("For a Personal tier app confirm its owner has active Spotify Premium. If Premium is inactive or legacy access remains restricted remove the optional OAuth credentials and use the automatic web-player fallback", OAUTH_GUIDE_URL), False, safe_detail)
    if status == 403:
        if context.startswith("cookie"):
            return make_recovery_advice("auth.rejected", "Spotify rejected the authenticated cookie request", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False, safe_detail)
        return make_recovery_advice("auth.rejected", "Spotify rejected the authenticated request", recovery_fix_with_guide("Refresh the configured credentials then run --doctor", DOCTOR_GUIDE_URL), False, safe_detail)
    if context.startswith("cookie") and any(term in message for term in ("sp_dc", "unsuccessful token request", "valid spotify access token", "access token after")):
        return make_recovery_advice("auth.cookie_invalid", "The sp_dc cookie is invalid, expired or was rejected", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False, safe_detail)
    if context.startswith("client") and any(term in message for term in ("refresh token", "client token", "invalid grant", "access token not found")):
        return make_recovery_advice("auth.client_invalid", "The Spotify desktop client credentials are invalid or expired", recovery_fix_with_guide("Re-export the relevant Spotify Desktop Client login or client-token request", CLIENT_GUIDE_URL), False, safe_detail)
    if isinstance(error, ModuleNotFoundError):
        return classify_recovery_error(error, "dependency", safe_detail)
    if isinstance(error, FileNotFoundError):
        return classify_recovery_error(error, "file_read", safe_detail)
    if isinstance(error, (PermissionError, OSError)) and context.startswith("file"):
        # Reported as a write failure rather than classified again under a file context none of the branches
        # above names, which would call this function with the same arguments until the stack runs out
        return classify_recovery_error(error, "file_write", safe_detail)
    return make_recovery_advice("unknown", "An unexpected error occurred", recovery_fix_with_guide(unknown_failure_fix(), DOCTOR_GUIDE_URL), True, safe_detail)


# Renders one built advice as the shared Error, To fix and optional Technical detail block
def render_recovery_advice(advice: RecoveryAdvice, debug: Optional[bool] = None, retry_note: str = "", with_fix: bool = True, label: str = "Error") -> str:
    lines = [f"* {label}: {advice.summary}" + (f" ({retry_note})" if retry_note else "")]
    if with_fix:
        lines.append(f"To fix: {advice.fix}")
        # A detail that only repeats the summary spends a line saying nothing
        if (DEBUG_MODE if debug is None else debug) and advice.detail and advice.detail != advice.summary:
            lines.append(f"Technical detail: {sanitize_error_text(advice.detail)}")
    return "\n".join(lines)


# Classifies one failure and renders it through the shared recovery block
def render_recovery_error(error: Any = None, context: str = "runtime", debug: Optional[bool] = None, detail: Any = "", retry_note: str = "", with_fix: bool = True, label: str = "Error") -> str:
    return render_recovery_advice(classify_recovery_error(error, context, detail), debug, retry_note, with_fix, label)


# Returns the advice for a setup destination switched off with the "none" sentinel, which names the flag to replace
def setup_destination_advice(flag: str, command: str = "--setup", config_filename: str = DEFAULT_CONFIG_FILENAME, dotenv_filename: str = DEFAULT_DOTENV_FILENAME) -> RecoveryAdvice:
    if flag == "--config-file":
        return make_recovery_advice("file.unwritable", f"{command} has nowhere to write the configuration", recovery_fix_with_guide(f"Replace '--config-file none' with a writable path, or drop the flag to write {config_filename} in the current directory", CONFIG_GUIDE_URL), False)
    return make_recovery_advice("file.unwritable", f"{command} has nowhere to write the private settings", recovery_fix_with_guide(f"Replace '--env-file none' with a writable path, or drop the flag to write {dotenv_filename} in the current directory", SECRETS_GUIDE_URL), False)


# Decides how a lasting failure is reported: in full when it is new, then on the liveness cadence while it lasts
# How long a reported failure may go on before the run reminds about it, whatever the liveness banner is set to
OUTAGE_REMINDER_SECONDS = 3600  # 1 hour


# Returns the family a failure code belongs to, so the DNS and timeout failures of one internet outage count as one
def outage_family(code: Optional[str]) -> str:
    return "network" if str(code or "").startswith("network.") else str(code or "")


class OutageReporter:
    # Starts with no failure recorded and reports a new retryable failure once confirm_checks checks in a row failed
    def __init__(self, confirm_checks: int = 1) -> None:
        self.confirm_checks = max(1, confirm_checks)
        self.code: Optional[str] = None
        self.since: int = 0
        self.reported_at: int = 0
        self.failures: int = 0
        self.reported: bool = False

    # Records one failed check and returns "full" when the failure is to be reported in full, "changed" when a
    # reported outage moved to another failure family, "reminder" once OUTAGE_REMINDER_SECONDS passed since the
    # last report or "" while nothing new is to be said
    def failed(self, advice: RecoveryAdvice) -> str:
        now = int(time.time())
        if not self.code:
            self.since = now
        self.failures += 1
        changed = self.code is not None and outage_family(advice.code) != outage_family(self.code)
        self.code = advice.code
        if not self.reported:
            # A failure the tool cannot retry away is reported at once, one it can waits for the next check to confirm it
            if advice.retryable and self.failures < self.confirm_checks:
                return ""
            self.reported = True
            self.reported_at = now
            return "full"
        if changed:
            self.reported_at = now
            return "changed" if advice.retryable else "full"
        # Timed rather than counted, because a failing run usually retries on a different interval than a healthy one
        if now - self.reported_at >= OUTAGE_REMINDER_SECONDS:
            self.reported_at = now
            return "reminder"
        return ""

    # Clears the failure after a successful check and returns how long it lasted, or None when nothing was reported
    def recovered(self) -> Optional[int]:
        lasted = int(time.time()) - self.since if self.code and self.reported else None
        self.code: Optional[str] = None
        self.since: int = 0
        self.reported_at: int = 0
        self.failures: int = 0
        self.reported: bool = False
        return lasted


# Reports that nothing changed, so a quiet run still says it is alive on the liveness cadence
def print_liveness_banner(message: str) -> None:
    print(f"* {sanitize_error_text(message)}")
    print_cur_ts("Liveness check, timestamp:\t")


# Reminds about a lasting failure once an hour, so a broken run still says it is alive without repeating itself
def print_outage_liveness(target: str, advice: RecoveryAdvice, since: int, failures: int = 0, close: bool = True) -> None:
    count = f", {failures} failed {'check' if failures == 1 else 'checks'}" if failures else ""
    print(f"* Monitoring degraded for {target}. {advice.summary} since {get_date_from_ts(since)}{count}")
    # A caller with an alert still to deliver closes the report itself, so the delivery lines stay inside it
    if close:
        print_cur_ts("Liveness check, timestamp:\t")


# Notes that a reported outage now fails differently, in one line rather than a second full report
def print_outage_change(target: str, advice: RecoveryAdvice) -> None:
    print(f"* Monitoring failure changed for {target}. {advice.summary}")


# Names the mode a recovery alert belongs to, since one inbox can receive both Friend Activity and scrobble health
MONITOR_MODE_LABEL = "Friend Activity"
SCROBBLE_HEALTH_MODE_LABEL = "Spotify-to-Last.fm scrobble health"


# Reports that a failure cleared, since a throttled failure no longer stops printing when it is over, and sends the
# recovery alert inside the same report so its delivery lines sit under the line they belong to
def print_outage_recovery(target: str, lasted: int, error_alert: Optional[ErrorAlertState] = None, mode: str = MONITOR_MODE_LABEL) -> None:
    print(f"* Monitoring recovered for {target} after {display_time(max(1, lasted))}")
    if error_alert is not None:
        send_outage_recovery_alert(target, lasted, error_alert, mode)
    print_cur_ts("Timestamp:\t\t\t")


# Carries the shapes a target is written in, since a subject that already brackets it cannot nest another pair
# and an HTML body marks the name rather than the words around it
class AlertTarget(str):
    inline: str
    html: str

    # Builds the running text form and keeps the flat and HTML forms beside it
    def __new__(cls, identifier: str, name: str = "") -> "AlertTarget":
        identifier = str(identifier)
        display = sanitize_terminal_text(str(name or "")).strip()
        display = display if display and display != identifier else ""
        target = super().__new__(cls, f"{display} ({identifier})" if display else identifier)
        target.inline = f"{display}, {identifier}" if display else identifier
        target.html = f"<b>{escape(display)} ({escape(identifier)})</b>" if display else f"<b>{escape(identifier)}</b>"
        return target


# Returns the form of a target that fits inside text already wrapped in brackets, where another pair would nest
def alert_target_inline(target) -> str:
    return getattr(target, "inline", None) or str(target)


# Returns the HTML form of a target, falling back to marking the whole of one that carries no shape of its own
def alert_target_html(target) -> str:
    return getattr(target, "html", None) or f"<b>{escape(str(target))}</b>"


# Names both sides of the scrobble comparison, since a failure on the Spotify side reported against a Last.fm
# profile alone reads as if that profile were at fault
class ScrobbleTarget(str):
    inline: str
    html: str

    # Builds the running text form and keeps the flat and HTML forms beside it, dropping the Spotify side when unknown
    def __new__(cls, lastfm_user: str, spotify_id: str = "", spotify_name: str = "") -> "ScrobbleTarget":
        lastfm_user = sanitize_terminal_text(str(lastfm_user or "")).strip()
        spotify = AlertTarget(spotify_id, spotify_name) if spotify_id else None
        prose = f"{spotify} on Spotify and {lastfm_user} on Last.fm" if spotify else f"{lastfm_user} on Last.fm"
        target = super().__new__(cls, prose)
        target.inline = f"spotify: {spotify.inline}, last.fm: {lastfm_user}" if spotify else f"last.fm: {lastfm_user}"
        # Only the accounts are marked, so the words joining them do not read as part of a name
        lastfm_html = f"<b>{escape(lastfm_user)}</b> on Last.fm"
        target.html = f"{spotify.html} on Spotify and {lastfm_html}" if spotify else lastfm_html
        return target


# Renders the monitored user for an HTML alert with the display name in bold, falling back to the URI id alone
def spotify_user_html(user_uri_id: str, username: str = "") -> str:
    name = str(username or "").strip()
    return f"<b>{escape(name)}</b> ({escape(str(user_uri_id))})" if name and name != str(user_uri_id) else f"<b>{escape(str(user_uri_id))}</b>"


# Qualifies the tool with the mode that failed, since a mode announced after the colon would need a second one
def monitor_subject_prefix(mode: str = "") -> str:
    return f"Spotify Monitor ({mode})" if mode else "Spotify Monitor"


# Builds the subject every failure alert shares, so an inbox fed by several monitors sorts them by tool
def recovery_alert_subject(advice: RecoveryAdvice, target: str, mode: str = "") -> str:
    label = "" if isinstance(target, ScrobbleTarget) else "user: "
    return f"{monitor_subject_prefix(mode)} error: {advice.summary} ({label}{alert_target_inline(target)})"


# Lists the paragraphs of a failure alert in reading order, so the plain text, HTML and webhook bodies agree
def recovery_alert_paragraphs(advice: RecoveryAdvice, retry_seconds: int, failed_checks: int = 0, failing_since: int = 0) -> list[str]:
    retry_lines = []
    # A first failure has no run to count, so the count and its start appear once a check has failed again
    if failed_checks > 1:
        retry_lines.append(f"Failed checks in a row: {failed_checks}")
        if failing_since:
            retry_lines.append(f"Failing since: {get_date_from_ts(int(failing_since))}")
    retry_lines.append(f"Next retry in: {display_time(retry_seconds)}")
    paragraphs = [advice.summary, f"To fix: {advice.fix}", "\n".join(retry_lines)]
    # A detail that only repeats the summary spends a line saying nothing
    if DEBUG_MODE and advice.detail and advice.detail != advice.summary:
        paragraphs.append(f"Technical detail: {sanitize_error_text(advice.detail)}")
    return paragraphs


# Builds the plain text body every failure alert shares, ending with the timestamp unless the webhook asks without
def recovery_alert_body(advice: RecoveryAdvice, retry_seconds: int, failed_checks: int = 0, failing_since: int = 0, timestamp: bool = True) -> str:
    body = "\n\n".join(recovery_alert_paragraphs(advice, retry_seconds, failed_checks, failing_since))
    return body + get_cur_ts("\n\nTimestamp: ") if timestamp else body


# Bolds the values a reader scans a failure alert for: how often it has failed and since when
def html_bold_outage_fields(content):
    for label in ("Failed checks in a row: ", "Failing since: "):
        content = re.sub(f"({re.escape(label)})([^<]+)", r"\1<b>\2</b>", content, count=1)
    return content


# Builds the HTML body of a failure alert with the summary in bold and the same paragraphs as the plain text
def recovery_alert_body_html(advice: RecoveryAdvice, retry_seconds: int, failed_checks: int = 0, failing_since: int = 0, timestamp: bool = True) -> str:
    summary, *rest = recovery_alert_paragraphs(advice, retry_seconds, failed_checks, failing_since)
    content = "<br><br>".join([f"<b>{html_text(summary)}</b>", *(html_autolink_urls(html_text(paragraph)) for paragraph in rest)])
    return html_bold_outage_fields(html_email_body(f"{content}{get_cur_ts('<br><br>Timestamp: ') if timestamp else ''}"))


# Sends the failure alert to each channel that still owes it and records the outcome, returning whether any was tried
def send_failure_alert(advice: RecoveryAdvice, target: str, retry_seconds: int, outage: "OutageReporter", error_alert: ErrorAlertState, mode: str = MONITOR_MODE_LABEL) -> bool:
    error_alert.note(advice, outage.since)
    # Attempted on every failing check rather than only on the report, so a channel that failed is tried again
    # A failure the tool can retry away is alerted once the outage has lasted ERROR_ALERT_AFTER_SECONDS, one it cannot at once
    now = int(time.time())
    alert_due = not advice.retryable or now - outage.since >= ERROR_ALERT_AFTER_SECONDS
    email_pending = alert_due and error_alert.pending("email", ERROR_NOTIFICATION and email_settings_problem() is None, now)
    webhook_pending = alert_due and error_alert.pending("webhook", webhook_event_enabled("error") and webhook_settings_problem() is None, now)
    if not (email_pending or webhook_pending):
        return False
    subject = recovery_alert_subject(advice, target, mode)
    body = recovery_alert_body(advice, retry_seconds, outage.failures, outage.since)
    body_html = recovery_alert_body_html(advice, retry_seconds, outage.failures, outage.since)
    webhook_body = recovery_alert_body(advice, retry_seconds, outage.failures, outage.since, timestamp=False)
    webhook_body_html = recovery_alert_body_html(advice, retry_seconds, outage.failures, outage.since, timestamp=False)
    email_succeeded, webhook_succeeded = send_notification_channels("error", subject, body, body_html, email_pending, webhook_pending, webhook_body=webhook_body, webhook_body_html=webhook_body_html)
    error_alert.record("email", email_pending, email_succeeded, now)
    error_alert.record("webhook", webhook_pending, webhook_succeeded, now)
    return True


# Builds the subject of the alert that ends a failure alert, so it sorts next to the failure it closes
def outage_recovery_subject(target: str, lasted: int, mode: str = "") -> str:
    return f"{monitor_subject_prefix(mode)} recovered: monitoring {target} resumed after {display_time(max(1, lasted))}"


# Builds the plain text body of the recovery alert, naming the failure it ends
def outage_recovery_body(advice: RecoveryAdvice, target: str, lasted: int, timestamp: bool = True, mode: str = "") -> str:
    body = f"{mode + ' m' if mode else 'M'}onitoring recovered for {target} after {display_time(max(1, lasted))}.\n\nThe failure was: {advice.summary}"
    return body + get_cur_ts("\n\nTimestamp: ") if timestamp else body


# Builds the HTML body of the recovery alert, matching the plain text
def outage_recovery_body_html(advice: RecoveryAdvice, target: str, lasted: int, timestamp: bool = True, mode: str = "") -> str:
    body = f"{mode + ' m' if mode else 'M'}onitoring recovered for {alert_target_html(target)} after <b>{escape(display_time(max(1, lasted)))}</b>.<br><br>The failure was: {html_text(advice.summary)}"
    return f"<html><head></head><body>{body}{get_cur_ts('<br><br>Timestamp: ') if timestamp else ''}</body></html>"


# Tells a channel that never received the failure alert about the whole outage, since a bare recovery would close
# a failure it was never told about
def outage_missed_body(advice: RecoveryAdvice, target: str, lasted: int, timestamp: bool = True, mode: str = "") -> str:
    lasted = max(1, lasted)
    body = f"{mode + ' m' if mode else 'M'}onitoring failed for {target} at {get_date_from_ts(int(time.time()) - lasted)} and recovered after {display_time(lasted)}.\n\nThe failure was: {advice.summary}\n\nThe failure alert could not be delivered here while the failure lasted."
    return body + get_cur_ts("\n\nTimestamp: ") if timestamp else body


# Builds the HTML body of the combined failure and recovery alert, matching the plain text
def outage_missed_body_html(advice: RecoveryAdvice, target: str, lasted: int, timestamp: bool = True, mode: str = "") -> str:
    lasted = max(1, lasted)
    body = f"{mode + ' m' if mode else 'M'}onitoring failed for {alert_target_html(target)} at <b>{escape(get_date_from_ts(int(time.time()) - lasted))}</b> and recovered after <b>{escape(display_time(lasted))}</b>.<br><br>The failure was: {html_text(advice.summary)}<br><br>The failure alert could not be delivered here while the failure lasted."
    return f"<html><head></head><body>{body}{get_cur_ts('<br><br>Timestamp: ') if timestamp else ''}</body></html>"


# Sends the recovery alert on each channel whose failure alert was delivered, returning whether any channel was tried
def send_outage_recovery_alert(target: str, lasted: int, error_alert: ErrorAlertState, mode: str = MONITOR_MODE_LABEL) -> bool:
    advice = error_alert.advice
    email_ready = bool(ERROR_NOTIFICATION and email_settings_problem() is None)
    webhook_ready = bool(webhook_event_enabled("error") and webhook_settings_problem() is None)
    email_enabled = error_alert.email_sent and email_ready
    webhook_enabled = error_alert.webhook_sent and webhook_ready
    # A channel whose failure alert never got through hears about the outage and its end together, rather than
    # nothing at all, which is what a channel blocked for the length of the outage would otherwise receive
    email_missed = error_alert.missed("email", email_ready)
    webhook_missed = error_alert.missed("webhook", webhook_ready)
    if advice is None or not (email_enabled or webhook_enabled or email_missed or webhook_missed):
        return False
    email_text, email_html = (outage_missed_body, outage_missed_body_html) if email_missed else (outage_recovery_body, outage_recovery_body_html)
    webhook_text, webhook_html = (outage_missed_body, outage_missed_body_html) if webhook_missed else (outage_recovery_body, outage_recovery_body_html)
    send_notification_channels("error", outage_recovery_subject(target, lasted, mode), email_text(advice, target, lasted, mode=mode), email_html(advice, target, lasted, mode=mode), email_enabled or email_missed, webhook_enabled or webhook_missed, webhook_body=webhook_text(advice, target, lasted, timestamp=False, mode=mode), webhook_body_html=webhook_html(advice, target, lasted, timestamp=False, mode=mode))
    return True


# Tracks the last uninterrupted recovery category to suppress duplicate hints
@dataclass
class RecoveryHintTracker:
    last_code: Optional[str] = None

    # Returns True for the first category or after the failure category changes
    def should_render(self, advice: RecoveryAdvice) -> bool:
        if advice.code == self.last_code:
            return False
        self.last_code = advice.code
        return True

    # Clears suppression after a successful request cycle
    def reset(self) -> None:
        self.last_code = None


# Prints one built advice through the shared recovery block and returns it
def print_recovery_advice(advice: RecoveryAdvice, debug: Optional[bool] = None, retry_note: str = "", with_fix: bool = True, label: str = "Error", tracker: Optional[RecoveryHintTracker] = None) -> RecoveryAdvice:
    if isinstance(sys.stdout, (Logger, TerminalStream)) and sys.stdout.screen_quiet:
        print_compact_view_failure(advice.summary, label)
    print(render_recovery_advice(advice, debug, retry_note, with_fix and (tracker is None or tracker.should_render(advice)), label))
    return advice


# Classifies one failure, prints it through the shared recovery block and returns its stable advice
def print_recovery_error(error: Any = None, context: str = "runtime", debug: Optional[bool] = None, detail: Any = "", retry_note: str = "", with_fix: bool = True, label: str = "Error", tracker: Optional[RecoveryHintTracker] = None) -> RecoveryAdvice:
    return print_recovery_advice(classify_recovery_error(error, context, detail), debug, retry_note, with_fix, label, tracker)


# Normalizes a raw Spotify user ID, user URI or profile URL into one user ID
def normalize_spotify_user_id(value):
    if not isinstance(value, str):
        raise ValueError(TARGET_INPUT_ERROR)

    target = value.strip()
    if not target or any(character.isspace() or ord(character) < 32 or 127 <= ord(character) <= 159 for character in target):
        raise ValueError(TARGET_INPUT_ERROR)

    encoded_user_id = target
    if target.lower().startswith("spotify:"):
        parts = target.split(":")
        if len(parts) != 3 or parts[0].lower() != "spotify" or parts[1].lower() != "user":
            raise ValueError(TARGET_INPUT_ERROR)
        encoded_user_id = parts[2]
    elif "://" in target or target.lower().startswith(("http:", "https:")):
        try:
            parsed = urlsplit(target)
            parsed_port = parsed.port
        except ValueError as exc:
            raise ValueError(TARGET_INPUT_ERROR) from exc
        if parsed.scheme.lower() not in ("http", "https") or parsed.hostname is None or parsed.hostname.lower() != "open.spotify.com":
            raise ValueError(TARGET_INPUT_ERROR)
        if parsed.username is not None or parsed.password is not None or parsed_port is not None or parsed.fragment:
            raise ValueError(TARGET_INPUT_ERROR)
        path_parts = parsed.path.split("/")
        if path_parts and path_parts[-1] == "":
            path_parts = path_parts[:-1]
        if len(path_parts) != 3 or path_parts[0] != "" or path_parts[1].lower() != "user":
            raise ValueError(TARGET_INPUT_ERROR)
        encoded_user_id = path_parts[2]
    elif any(character in target for character in (":", "?", "#")):
        raise ValueError(TARGET_INPUT_ERROR)

    if re.search(r"%(?![0-9A-Fa-f]{2})", encoded_user_id):
        raise ValueError(TARGET_INPUT_ERROR)
    try:
        user_id = unquote(encoded_user_id, encoding="utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(TARGET_INPUT_ERROR) from exc

    if not user_id or user_id in (".", "..") or any(character in user_id for character in ("/", "\\", "?", "#")):
        raise ValueError(TARGET_INPUT_ERROR)
    if any(character.isspace() or ord(character) < 32 or 127 <= ord(character) <= 159 for character in user_id):
        raise ValueError(TARGET_INPUT_ERROR)
    return user_id


# Resolves CLI and configured targets with CLI precedence then normalizes the selected value
def resolve_target_user_id(cli_value, configured_value):
    if cli_value is not None:
        return normalize_spotify_user_id(cli_value)
    if configured_value is None or configured_value == "":
        return None
    return normalize_spotify_user_id(configured_value)


# Splits an assignment value from an inline comment while ignoring hashes inside strings
def _split_inline_comment_preserving_strings(rhs: str) -> tuple[str, str]:
    in_single = False
    in_double = False
    escaped = False
    for index, character in enumerate(rhs):
        if escaped:
            escaped = False
            continue
        if character == "\\":
            escaped = True
            continue
        if character == "'" and not in_double:
            in_single = not in_single
            continue
        if character == '"' and not in_single:
            in_double = not in_double
            continue
        if character == "#" and not in_single and not in_double:
            return rhs[:index].rstrip(), rhs[index:].rstrip()
    return rhs.rstrip(), ""


# Formats a supported runtime value as a valid Python config literal
def _format_config_value(value, prefer_double_quotes: bool) -> str:
    if isinstance(value, str):
        if prefer_double_quotes:
            escaped = value.encode("unicode_escape").decode("ascii").replace('"', '\\"')
            return f'"{escaped}"'
        escaped = value.encode("unicode_escape").decode("ascii").replace("'", "\\'")
        return f"'{escaped}'"
    if value is None or isinstance(value, (bool, int, float, list, tuple, dict)):
        return repr(value)
    raise TypeError(f"Unsupported config value type: {type(value).__name__}")


# Settings that earlier versions wrote into generated configuration files and that later releases
# removed. Ignoring them with a warning keeps an untouched older configuration working on upgrade,
# while any other unknown name is still rejected so a typo cannot silently do nothing.
# SECRET_CIPHER_DICT, SECRET_CIPHER_DICT_URL and TOTP_VER shipped in 2.3.1 through 2.9.2 and were
# replaced in 3.0 by TOTP_VERSION and TOTP_SECRET_CIPHER_BYTES.
RETIRED_CONFIG_SETTINGS = frozenset(("ERROR_500_NUMBER_LIMIT", "ERROR_500_TIME_LIMIT", "ERROR_NETWORK_ISSUES_NUMBER_LIMIT", "ERROR_NETWORK_ISSUES_TIME_LIMIT", "SECRET_CIPHER_DICT", "SECRET_CIPHER_DICT_URL", "TOTP_VER"))

# Settings the template ships commented out so the built-in default applies, still accepted from a config file
COMMENTED_CONFIG_SETTINGS = frozenset({"COLOR_THEME"})


# Describes ignored retired settings in one sentence, optionally naming the file they can be deleted from
def describe_retired_settings(names: Sequence[str], path: Any = "") -> str:
    listed = ", ".join(sorted(names))
    single = len(names) == 1
    sentence = f"{listed} {'was' if single else 'were'} removed in a later version and {'is' if single else 'are'} ignored."
    if path:
        sentence += f" You can delete {'it' if single else 'them'} from {path}."
    return sentence


# Returns the setting names declared by the trusted built-in config template
def _config_allowed_names() -> frozenset[str]:
    template_tree = ast.parse(CONFIG_BLOCK, "<built-in-config>", "exec")
    return frozenset(statement.targets[0].id for statement in template_tree.body if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name)) | COMMENTED_CONFIG_SETTINGS


# Returns the literal values the built-in config template ships with, used to clear a section the user declined
def _config_template_defaults() -> dict:
    template_tree = ast.parse(CONFIG_BLOCK, "<built-in-config>", "exec")
    defaults = {}
    for statement in template_tree.body:
        if not isinstance(statement, ast.Assign) or len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
            continue
        try:
            defaults[statement.targets[0].id] = ast.literal_eval(statement.value)
        except ValueError:
            continue
    return defaults


# Returns the parsed value with a legacy numeric on/off setting read as the boolean it stands for
def _normalized_config_value(name: str, value: Any, defaults: dict[str, Any]) -> Any:
    # 0 and 1 were accepted for these settings before the values were checked, so they still mean off and on
    if isinstance(value, int) and not isinstance(value, bool) and value in (0, 1) and isinstance(defaults.get(name), bool):
        return bool(value)
    return value


# Parses allowlisted literal config assignments without executing file content
def parse_config_content(content: str, filename: str = "<config>", retired_out: Optional[List[str]] = None) -> dict[str, Any]:
    tree = ast.parse(content, filename, "exec")
    allowed_names = _config_allowed_names()
    template_defaults = _config_template_defaults()
    parsed_values: dict[str, Any] = {}
    for statement in tree.body:
        if not isinstance(statement, ast.Assign) or len(statement.targets) != 1 or not isinstance(statement.targets[0], ast.Name):
            raise ValueError(f"Line {getattr(statement, 'lineno', '?')}: only NAME = literal assignments are allowed")
        name = statement.targets[0].id
        if name in RETIRED_CONFIG_SETTINGS and name not in allowed_names:
            if retired_out is not None and name not in retired_out:
                retired_out.append(name)
            continue
        if name not in allowed_names:
            raise ValueError(f"Line {statement.lineno}: unsupported configuration setting {name!r}")
        try:
            parsed_values[name] = _normalized_config_value(name, ast.literal_eval(statement.value), template_defaults)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Line {statement.lineno}: {name} must use a literal value") from exc
    return parsed_values


# Validates config content through the same restricted parser used at startup
def validate_config_content(content: str, filename: str = "<generated-config>") -> None:
    parse_config_content(content, filename)


# Returns the inline comment to write beside a rendered value, restating a changed duration instead of keeping the template's
def _config_value_comment(comment, template_expression, value):
    if not comment:
        return ""
    try:
        unchanged = ast.literal_eval(template_expression) == value
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return comment
    # Every numeric template comment restates its default as a duration, so a changed one is restated the same way.
    # A comment on any other kind of setting is guidance about the setting itself and still applies
    if unchanged or isinstance(value, bool) or not isinstance(value, (int, float)):
        return comment
    restated = display_time(value)
    return f"# {restated}" if restated else ""


# Renders an explicit assignment for a setting the template ships commented out, so overrides the user wrote
# survive a rewrite instead of being replaced by the commented default
def _rendered_commented_setting(variable, values):
    value = values.get(variable)
    if not isinstance(value, dict) or not value:
        return []
    lines = ["", f"{variable} = {{"]
    lines.extend(f"    {_format_config_value(str(name), True)}: {_format_config_value(str(setting), True)}," for name, setting in value.items())
    lines.append("}")
    return lines


# Renders CONFIG_BLOCK with current non-secret runtime values and preserved template secrets
def generate_config_with_current_values(values=None) -> str:
    current_values = globals() if values is None else values
    assignment_pattern = re.compile(r"^([A-Z][A-Z0-9_]*)\s*=\s*(.*)$")
    commented_pattern = re.compile(r"^#\s*([A-Z][A-Z0-9_]*)\s*=\s*\{$")
    commented_block = ""
    output_lines = []

    for line in CONFIG_BLOCK.strip("\n").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            output_lines.append(line)
            commented_match = commented_pattern.match(stripped)
            if commented_match and commented_match.group(1) in COMMENTED_CONFIG_SETTINGS:
                commented_block = commented_match.group(1)
            elif commented_block and stripped == "# }":
                output_lines.extend(_rendered_commented_setting(commented_block, current_values))
                commented_block = ""
            continue

        match = assignment_pattern.match(line)
        if not match:
            output_lines.append(line)
            continue

        variable = match.group(1)
        expression, comment = _split_inline_comment_preserving_strings(match.group(2))
        expression_stripped = expression.strip()
        if expression_stripped.endswith(("{", "[", "(")) and not any(character in expression_stripped for character in ("}", "]", ")")):
            output_lines.append(line)
            continue
        try:
            compile(f"{variable} = {expression}\n", "<config-template-line>", "exec")
        except SyntaxError:
            output_lines.append(line)
            continue
        if variable in SENSITIVE_CONFIG_KEYS or variable not in current_values:
            output_lines.append(line)
            continue

        rendered_value = _format_config_value(current_values[variable], prefer_double_quotes=expression_stripped.startswith('"'))
        rendered_line = f"{variable} = {rendered_value}"
        rendered_comment = _config_value_comment(comment, expression_stripped, current_values[variable])
        if rendered_comment:
            rendered_line = f"{rendered_line}  {rendered_comment}"
        output_lines.append(rendered_line)

    rendered = "\n".join(output_lines) + "\n"
    validate_config_content(rendered)
    return rendered


# Accepts finite numeric values without overflowing on unusually large integers
def finite_number(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


# Preserves inline credentials privately before setup replaces their only saved source
def preserve_inline_config_secrets(config_path, env_path):
    from dotenv import dotenv_values
    source = Path(config_path).expanduser()
    if not source.is_file():
        return None
    original = {}
    if not load_config_file(source, namespace=original, report_errors=False):
        raise ValueError("Existing configuration could not be read before preserving its inline secrets")
    defaults = _config_template_defaults()
    destination = Path(env_path).expanduser()
    saved = dotenv_values(str(destination), interpolate=False) if destination.exists() else {}
    updates = {}
    for key in SECRET_KEYS:
        value = original.get(key)
        if isinstance(value, str) and value and value != defaults.get(key) and saved.get(key) is None:
            updates[key] = value
    if not updates:
        return None
    try:
        return update_dotenv_file(destination, updates)
    except Exception as exc:
        raise OSError(f"Could not preserve inline secrets in '{destination}'. The original configuration was not replaced") from exc


# Removes inline secret assignments from a setup backup while preserving other configuration text
def redact_config_backup(content):
    import ast
    try:
        text = content.decode("utf-8")
        tree = ast.parse(text)
    except (UnicodeError, SyntaxError) as exc:
        raise ValueError("Cannot create a secret-free configuration backup. Correct the existing file's UTF-8 encoding or assignment syntax before running setup") from exc
    lines = text.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line.encode("utf-8")))
    replacements = []
    secret_values = set()
    for statement in ast.walk(tree):
        if not isinstance(statement, (ast.Assign, ast.AnnAssign)):
            continue
        targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
        if any(isinstance(target, ast.Name) and target.id in SECRET_KEYS for target in targets):
            value = statement.value
            if value is not None and value.end_lineno is not None and value.end_col_offset is not None:
                start = offsets[value.lineno - 1] + value.col_offset
                end = offsets[value.end_lineno - 1] + value.end_col_offset
                replacements.append((start, end))
                if isinstance(value, ast.Constant) and isinstance(value.value, str) and value.value:
                    secret_values.add(value.value)
    for start, end in sorted(replacements, reverse=True):
        content = content[:start] + b'""' + content[end:]
    import io
    import tokenize
    text = content.decode("utf-8")
    lines = text.splitlines(keepends=True)
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            comment = token.string
            for secret in sorted(secret_values, key=len, reverse=True):
                comment = comment.replace(secret, "<redacted>")
            row, start = token.start
            end = token.end[1]
            lines[row - 1] = lines[row - 1][:start] + comment + lines[row - 1][end:]
    return "".join(lines).encode("utf-8")


# Copies an existing file to a timestamped owner-only .bak beside it, returning the backup path or None when there was nothing to copy
def create_timestamped_backup(destination, attempts=100, redact_secrets=False):
    destination_path = Path(destination).expanduser()
    if not destination_path.is_file():
        return None
    existing_bytes = destination_path.read_bytes()
    if redact_secrets:
        existing_bytes = redact_config_backup(existing_bytes)
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    for attempt in range(attempts):
        suffix = f".{stamp}.bak" if attempt == 0 else f".{stamp}-{attempt}.bak"
        backup_path = destination_path.with_name(destination_path.name + suffix)
        try:
            # O_EXCL so a backup can never overwrite an earlier one, even under a concurrent run
            descriptor = os.open(str(backup_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            continue
        try:
            with os.fdopen(descriptor, "wb") as backup_file:
                backup_file.write(existing_bytes)
                backup_file.flush()
                os.fsync(backup_file.fileno())
        except Exception:
            try:
                os.unlink(str(backup_path))
            except OSError:
                pass
            raise
        return str(backup_path)
    raise OSError(f"Could not create a unique backup for '{destination_path}' after {attempts} attempts")


# Writes validated config content atomically and backs up an existing destination unless told not to
def write_config_file(destination, content: str, redact_secrets=False, backup=True):
    destination_path = Path(destination).expanduser()
    validate_config_content(content, str(destination_path))
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    backup_path = None

    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", prefix=f".{destination_path.name}.", suffix=".tmp", dir=str(destination_path.parent), delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        if backup and destination_path.exists():
            backup_path = create_timestamped_backup(destination_path, redact_secrets=redact_secrets)

        os.replace(temporary_path, destination_path)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return {"path": str(destination_path), "backup_path": str(backup_path) if backup_path is not None else None}


# Raised when an existing config is not replaced because nobody could confirm it, as opposed to a path in the way of writing one
class ConfigExistsError(FileExistsError):
    pass


# Asks before replacing a config file that already exists, so a generated template cannot land silently
def confirm_generated_config_replacement(destination, force: bool = False, interactive=None, input_func=input) -> bool:
    destination_path = Path(destination).expanduser()
    if not destination_path.exists() or force:
        return True
    terminal_is_interactive = bool(sys.stdin.isatty()) if interactive is None else bool(interactive)
    if not terminal_is_interactive:
        raise ConfigExistsError(f"Config file '{destination_path}' already exists and there is no terminal to confirm replacing it")
    try:
        answer = str(read_interactively(input_func, f"Config file '{destination_path}' exists. Replace it and keep a timestamped backup? [y/N]: ")).strip().casefold()
    except (EOFError, KeyboardInterrupt):
        print()
        answer = ""
    return answer in ("y", "yes")


# Writes one generated config atomically, backing up whatever was there first
def write_generated_config(output_file, content: str, force: bool = False, interactive=None, input_func=input):
    destination = Path(output_file).expanduser()
    if not confirm_generated_config_replacement(destination, force, interactive, input_func):
        return None, False
    return write_config_file(destination, content)["backup_path"], True


# Quotes one secret value for lossless parsing by python-dotenv
def _format_dotenv_value(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Dotenv secret values must be strings")
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "\\r").replace("\n", "\\n")
    return f'"{escaped}"'


# Returns the dotenv parser's own bindings for one file's text, where a quoted value written across several lines is one binding
def _dotenv_bindings(text: str):
    from io import StringIO
    from dotenv.parser import parse_stream
    return list(parse_stream(StringIO(text)))


# Updates allowed secrets in a dotenv file through an atomic replacement
def update_dotenv_file(destination, updates):
    if not hasattr(updates, "items"):
        raise TypeError("Dotenv updates must be a mapping")
    update_items = list(updates.items())
    for key, value in update_items:
        if not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", key) or key not in SECRET_KEYS:
            raise ValueError(f"Unsupported dotenv key: {key!r}")
        if not isinstance(value, str):
            raise TypeError(f"Dotenv value for {key} must be a string")

    destination_path = Path(destination).expanduser()
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    existing_bindings = _dotenv_bindings(destination_path.read_text(encoding="utf-8") if destination_path.exists() else "")

    update_keys = {key for key, _ in update_items}
    values_by_key = dict(update_items)
    seen_keys = set()
    output_parts = []
    # Rebuilt from the parser's own bindings rather than physical lines, since a quoted value can span several
    # of them and replacing only the first leaves the rest of the old secret behind as broken syntax
    for binding in existing_bindings:
        original = binding.original.string
        blank_prefix = original[:len(original) - len(original.lstrip("\r\n"))]
        if binding.key is None or binding.key not in update_keys:
            output_parts.append(original)
            continue
        if binding.key in seen_keys:
            output_parts.append(blank_prefix)
            continue
        seen_keys.add(binding.key)
        # A secret cleared by its owner is removed rather than emptied, so a disabled value cannot linger here
        if not values_by_key[binding.key]:
            output_parts.append(blank_prefix)
            continue
        # An "export " the owner wrote is kept, since dropping it changes what a shell sourcing the file exports
        head = original[len(blank_prefix):]
        # Keep key quotes out of the indentation and export prefix
        written_prefix = head[:head.index(binding.key)].rstrip("'")
        output_parts.append(f"{blank_prefix}{written_prefix}{binding.key}={_format_dotenv_value(values_by_key[binding.key])}\n")

    content = "".join(output_parts)
    # A file that did not end in a newline would otherwise take the first new assignment onto its last line
    if content and not content.endswith("\n"):
        content += "\n"
    for key, value in update_items:
        if key not in seen_keys and value:
            content += f"{key}={_format_dotenv_value(value)}\n"
            seen_keys.add(key)
    # Checked before it replaces the file, so a rewrite can never publish a secret the next run cannot read back
    rewritten = {binding.key: binding.value for binding in _dotenv_bindings(content) if binding.key is not None}
    if any(rewritten.get(key, "") != value for key, value in update_items):
        raise ValueError(f"Updating '{destination_path}' would not store the requested values")

    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", prefix=f".{destination_path.name}.", suffix=".tmp", dir=str(destination_path.parent), delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        if os.name == "posix":
            os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, destination_path)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()

    return {"path": str(destination_path), "updated_keys": tuple(key for key, _ in update_items)}


# Reads one dotenv file into a validated non-interpolated string mapping
def read_dotenv_mapping(path: Union[str, Path]) -> dict[str, str]:
    from dotenv.parser import parse_stream
    with open(path, "r", encoding="utf-8") as dotenv_file:
        bindings = list(parse_stream(dotenv_file))
    malformed = [binding for binding in bindings if binding.error]
    if malformed:
        raise ValueError(f"Dotenv syntax error near line {malformed[0].original.line}")
    return {binding.key: binding.value for binding in bindings if binding.key is not None and binding.value is not None}


# Returns the secrets explicitly supplied on the command line
def command_line_secret_keys():
    return frozenset(globals().get("COMMAND_LINE_SECRET_KEYS", ())) | frozenset(key for key, source in globals().get("SECRET_SOURCES", {}).items() if source == "command line")


# Applies supported dotenv settings while retaining values needed when keys are removed
def apply_dotenv_mapping(values: dict[str, str], initialize_base: bool = False) -> tuple[str, ...]:
    global DOTENV_MANAGED_KEYS
    supported_keys = frozenset((*SECRET_KEYS, *ENVIRONMENT_SETTING_KEYS))
    if initialize_base:
        for key in supported_keys:
            DOTENV_BASE_VALUES[key] = os.environ[key] if os.environ.get(key) else globals().get(key)
    previous_values = {key: globals().get(key) for key in supported_keys}
    selected_keys = supported_keys.intersection(values)
    protected_keys = EXPORTED_ENVIRONMENT_KEYS | command_line_secret_keys()
    applied_keys = selected_keys.difference(protected_keys)
    for key in applied_keys:
        os.environ[key] = values[key]
        globals()[key] = values[key]
        if key in SECRET_KEYS:
            record_secret_source(key, "dotenv file", values[key])
    for key in DOTENV_MANAGED_KEYS.difference(applied_keys, protected_keys):
        base_value = DOTENV_BASE_VALUES.get(key)
        if base_value is None:
            os.environ.pop(key, None)
            globals()[key] = ""
            # A secret dropped from the dotenv file is a change the trace has to show, which the recorder stays silent about
            if SECRET_SOURCES.pop(key, None):
                debug_print("Secret resolution", name=key, source="nowhere", **secret_fields(""))
        else:
            os.environ[key] = str(base_value)
            globals()[key] = base_value
            if key in SECRET_KEYS:
                record_secret_source(key, "environment" if key in EXPORTED_ENVIRONMENT_KEYS else "configuration file or command line", base_value)
    DOTENV_MANAGED_KEYS = set(applied_keys)
    return tuple(sorted(key for key in supported_keys if globals().get(key) != previous_values[key]))


# Raised when a browser cookie cannot be extracted, validated or persisted safely
class BrowserCookieImportError(Exception):
    pass


# Raised when a private webhook URL cannot be checked or saved safely
class WebhookConfigurationError(Exception):
    pass


# Raised when a private Last.fm API key cannot be saved safely
class LastfmConfigurationError(Exception):
    pass


# Raised when a Last.fm request fails, so its advice names Last.fm rather than Spotify
class LastfmRequestError(Exception):
    # Keeps the Last.fm error number, HTTP status and Last.fm message of the failed request
    def __init__(self, message: str, lastfm_code: Optional[int] = None, status_code: Optional[int] = None, reason: str = ""):
        self.lastfm_code = lastfm_code
        self.status_code = status_code
        self.reason = reason
        super().__init__(message)


# Raised when scrobble-health PKCE authorization cannot be completed or persisted
class SpotifyScrobbleAuthorizationError(Exception):
    pass


# Carries a Spotify application quota delay without exposing OAuth credentials
class SpotifyQuotaExceededError(Exception):
    # Initializes one quota failure with the server-provided retry delay
    def __init__(self, retry_after: Optional[int] = None):
        self.retry_after = retry_after
        super().__init__("Spotify application quota is exhausted")


# Returns a user-facing label for one supported browser
def browser_label(browser):
    return "Firefox" if browser == "firefox" else browser.capitalize()


# Returns normal Firefox profile roots for the selected platform
def _firefox_profile_roots(system_name=None, home=None, environ=None):
    selected_system = platform.system() if system_name is None else system_name
    home_path = Path.home() if home is None else Path(home)
    environment = os.environ if environ is None else environ
    if selected_system == "Darwin":
        return [home_path / "Library/Application Support/Firefox"]
    if selected_system == "Windows":
        return _windows_firefox_profile_roots(home_path, environment)
    if selected_system == "Linux":
        return [home_path / ".mozilla/firefox", home_path / "snap/firefox/common/.mozilla/firefox", home_path / ".var/app/org.mozilla.firefox/.mozilla/firefox"]
    return []


# Returns the Windows Firefox profile roots, covering a redirected application-data directory and Store packages
def _windows_firefox_profile_roots(home_path, environment):
    roaming = environment.get("APPDATA")
    roots = [Path(roaming) / "Mozilla/Firefox"] if roaming else []
    roots.append(home_path / "AppData/Roaming/Mozilla/Firefox")
    local = environment.get("LOCALAPPDATA")
    package_parents = [Path(local) / "Packages"] if local else []
    package_parents.append(home_path / "AppData/Local/Packages")
    for package_parent in _unique_paths(package_parents):
        # A Store build redirects its application data into its own package directory, whose name carries a
        # publisher suffix, so the installed package is looked up rather than named
        try:
            roots.extend(sorted(package_parent.glob("Mozilla.Firefox_*/LocalCache/Roaming/Mozilla/Firefox")))
        except OSError:
            continue
    return _unique_paths(roots)


# Drops repeated paths, keeping the first, since a redirected root routinely names the home-relative one
def _unique_paths(paths):
    unique = {}
    for path in paths:
        unique.setdefault(os.path.normcase(os.path.normpath(str(path))), path)
    return list(unique.values())


# Names the packaging one profile tree belongs to, since Snap, Flatpak, Microsoft Store and distribution builds keep separate trees
def packaging_label(profile_path):
    # Backslashes are normalized rather than os.sep, since the path classified here can come from another
    # platform than the host running the check
    lowered = str(profile_path).replace("\\", "/").lower()
    if "/snap/" in lowered:
        return "Snap"
    if "/.var/app/" in lowered:
        return "Flatpak"
    if "/packages/mozilla.firefox_" in lowered:
        return "Microsoft Store"
    return ""


# Builds one normalized browser profile record
def _browser_profile_record(profile_dir, friendly_name, cookie_file):
    return {"dir": profile_dir.name, "name": friendly_name or profile_dir.name, "path": str(profile_dir), "cookie_file": str(cookie_file), "install": packaging_label(profile_dir)}


# Adds one usable profile record without duplicating its cookie database
def _add_browser_profile(profiles_by_cookie, profile_dir, friendly_name):
    cookie_file = profile_dir / "cookies.sqlite"
    if not cookie_file.is_file():
        return
    cookie_key = str(cookie_file.resolve())
    profiles_by_cookie.setdefault(cookie_key, _browser_profile_record(profile_dir, friendly_name, cookie_file))


# Discovers usable Firefox profiles from profiles.ini metadata plus directory scans
def discover_firefox_profiles(system_name=None, home=None, environ=None):
    profiles_by_cookie = {}
    for root in _firefox_profile_roots(system_name=system_name, home=home, environ=environ):
        profiles_ini = root / "profiles.ini"
        if profiles_ini.is_file():
            parser = configparser.RawConfigParser()
            try:
                with profiles_ini.open("r", encoding="utf-8") as profiles_file:
                    parser.read_file(profiles_file)
                for section in parser.sections():
                    if not section.lower().startswith("profile") or not parser.has_option(section, "Path"):
                        continue
                    configured_path = os.path.expandvars(os.path.expanduser(parser.get(section, "Path")))
                    profile_dir = Path(configured_path)
                    if parser.get(section, "IsRelative", fallback="1") != "0":
                        profile_dir = root / profile_dir
                    _add_browser_profile(profiles_by_cookie, profile_dir, parser.get(section, "Name", fallback=profile_dir.name))
            except (OSError, UnicodeError, configparser.Error):
                pass

        for profile_parent in (root, root / "Profiles"):
            if not profile_parent.is_dir():
                continue
            try:
                profile_dirs = sorted((entry for entry in profile_parent.iterdir() if entry.is_dir()), key=lambda entry: entry.name.lower())
            except OSError:
                continue
            for profile_dir in profile_dirs:
                friendly_name = profile_dir.name.split(".", 1)[1] if "." in profile_dir.name else profile_dir.name
                _add_browser_profile(profiles_by_cookie, profile_dir, friendly_name)

    return sorted(profiles_by_cookie.values(), key=lambda profile: (profile["name"].lower(), profile["dir"].lower(), profile["cookie_file"]))


# Formats one profile choice without exposing any cookie values
def _format_profile_choice(profile):
    described = f"{profile['dir']} ({profile['name']})" if profile["name"] != profile["dir"] else profile["dir"]
    return f"{described} [{profile['install']}]" if profile.get("install") else described


# Formats profile choices without exposing any cookie values
def _format_profile_choices(profiles):
    return ", ".join(_format_profile_choice(profile) for profile in profiles)


# Selects one browser profile explicitly, automatically or through a terminal prompt
def select_browser_profile(profiles, browser, requested_profile=None, interactive=None, input_func=None, empty_reason=None):
    label = browser_label(browser)
    if not profiles:
        raise BrowserCookieImportError(empty_reason or f"No usable {label} profiles found. Sign in to Spotify in {label} or pass --cookie-file PATH.")

    is_firefox = browser == "firefox"
    if requested_profile:
        requested = requested_profile.casefold()
        directory_matches = [profile for profile in profiles if profile["dir"].casefold() == requested]
        friendly_matches = [profile for profile in profiles if profile["name"].casefold() == requested]
        matches = directory_matches or friendly_matches
        if len(matches) == 1:
            return matches[0]
        choices = _format_profile_choices(profiles)
        if len(matches) > 1:
            # Two installs can hold the same profile directory name, and then no --browser-profile value can separate
            # them, so the only advice that works is to name the database itself
            if directory_matches:
                raise BrowserCookieImportError(f"{label} profile directory '{requested_profile}' exists in {len(matches)} separate {label} installs. Pass --cookie-file PATH to choose one. Choices: {choices}")
            raise BrowserCookieImportError(f"{label} profile name '{requested_profile}' is ambiguous. Pass one profile directory with --browser-profile. Choices: {choices}")
        raise BrowserCookieImportError(f"Unknown {label} profile '{requested_profile}'. Choices: {choices}")

    if len(profiles) == 1:
        # There is no other profile to offer instead, so the import goes ahead and only warns
        if profile_has_live_spotify_cookie(profiles[0]["cookie_file"], firefox=is_firefox) is False:
            print(f"* Warning: the only {label} profile, {_format_profile_choice(profiles[0])}, holds no current Spotify login, so the import will most likely fail. Sign in to Spotify in {label} then retry.")
        return profiles[0]

    terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
    choices = _format_profile_choices(profiles)
    if not terminal_is_interactive:
        raise BrowserCookieImportError(f"Multiple {label} profiles found: {choices}. Pass --browser-profile PROFILE to select one in a noninteractive environment.")

    live = [index for index, profile in enumerate(profiles) if profile_has_live_spotify_cookie(profile["cookie_file"], firefox=is_firefox)]
    default_index = live[0] if len(live) == 1 else None
    width = len(str(len(profiles)))
    print()
    print(f"Multiple {label} profiles found:")
    # Only the profiles worth choosing are marked. Labelling the rest as well buries the few that matter, and a
    # database that could not be read is left unmarked rather than called signed out
    if live:
        print("  * marks a profile holding a current Spotify login")
    for index, profile in enumerate(profiles, start=1):
        marker = "* " if index - 1 in live else ("  " if live else "")
        install = f" ({profile['install']})" if profile.get("install") else ""
        default_note = "  (default)" if index - 1 == default_index else ""
        print(f"  {str(index).rjust(width)}) {marker}{profile['name']}{install} [{profile['dir']}] - {profile['cookie_file']}{default_note}")

    prompt = input if input_func is None else input_func
    prompt_text = f"Select profile number (0 to cancel{', Enter for default' if default_index is not None else ''}): "
    while True:
        try:
            answer = prompt(prompt_text).strip()
        except (EOFError, KeyboardInterrupt):
            raise BrowserCookieImportError("Browser cookie import cancelled.") from None
        if not answer and default_index is not None:
            return profiles[default_index]
        if answer == "0":
            raise BrowserCookieImportError("Browser cookie import cancelled.")
        # isdigit also rejects a negative number, which int would accept and then index backwards from the end
        if answer.isdigit() and 1 <= int(answer) <= len(profiles):
            return profiles[int(answer) - 1]
        print(f"  Enter a number between 1 and {len(profiles)}, or 0 to cancel.")


# A running browser holds its cookie database locked, so a plain read-only open waits out the busy timeout before it
# fails, and that wait is paid once for every profile that has a write-ahead log
COOKIE_DATABASE_BUSY_TIMEOUT = 0.25


# Builds one read-only SQLite URI for a cookie database
def _sqlite_cookie_uri(cookie_path, parameters):
    # as_uri percent-encodes the path, so a '?' or '#' inside it cannot displace the parameters appended here
    return cookie_path.as_uri() + "?" + parameters


# Opens one browser cookie database read-only, preferring the access mode that can see uncommitted log entries
def open_cookie_database(cookie_file):
    # Firefox keeps recently saved cookies in a write-ahead log until it checks them in and an immutable open ignores
    # that log, so a session saved moments ago looks absent. The read-only open that does see the log is attempted
    # only when a log is present, since it is the slower of the two and fails outright on read-only media such as the
    # container's mounted Firefox profile
    cookie_path = Path(cookie_file).expanduser().resolve()
    uris = [_sqlite_cookie_uri(cookie_path, "immutable=1")]
    if cookie_path.with_name(cookie_path.name + "-wal").exists():
        uris.insert(0, _sqlite_cookie_uri(cookie_path, "mode=ro"))

    first_error = None
    for uri in uris:
        connection = None
        try:
            connection = sqlite3.connect(uri, uri=True, timeout=COOKIE_DATABASE_BUSY_TIMEOUT)
            connection.execute("PRAGMA schema_version").fetchone()
            return connection
        except sqlite3.DatabaseError as error:
            if connection is not None:
                connection.close()
            first_error = first_error or error
    raise first_error if first_error is not None else sqlite3.DatabaseError(f"could not open '{cookie_path}'")


# Quotes a SQLite identifier obtained from database schema metadata
def _sqlite_identifier(identifier):
    return '"' + identifier.replace('"', '""') + '"'


# Converts an optional SQLite cookie field into a comparable number
def _numeric_cookie_field(value):
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


# Current Firefox stores cookie expiry in milliseconds while older releases store it in seconds, and the schema does
# not track which, so the unit is taken from the magnitude. Any plausible epoch-seconds expiry stays far below this
COOKIE_EXPIRY_MILLISECOND_THRESHOLD = 1e11


# Converts one cookie expiry field into epoch seconds whichever unit the profile stores it in
def _cookie_expiry_seconds(value):
    expiry = _numeric_cookie_field(value)
    return expiry / 1000.0 if expiry >= COOKIE_EXPIRY_MILLISECOND_THRESHOLD else expiry


# Enough alternatives to show where else to look without burying the failure itself, which a machine carrying a
# dozen Firefox profiles otherwise does
PROFILE_ALTERNATIVES_LISTED = 6


# Chromium records cookie expiry as microseconds since 1601, the epoch its own storage layer uses
CHROMIUM_EPOCH_OFFSET_SECONDS = 11644473600

# Cookie hosts a Spotify session is stored under, matched so a lookalike domain cannot satisfy the check
SPOTIFY_COOKIE_HOST_PATTERNS = ("spotify.com", "%.spotify.com")


# Converts one Chromium cookie expiry field into epoch seconds, treating a session cookie as never expiring
def _chromium_expiry_seconds(value):
    expiry = _numeric_cookie_field(value)
    return 0.0 if expiry <= 0 else expiry / 1_000_000 - CHROMIUM_EPOCH_OFFSET_SECONDS


# Reports whether one cookie database holds an unexpired Spotify login, or None when it cannot be answered
def profile_has_live_spotify_cookie(cookie_file, firefox=False, now=None):
    # Only the cookie name, host and expiry are read, and those are stored in the clear on both schemas, so a Chromium
    # profile answers this without its encryption key and without any value leaving the database
    if not cookie_file or not Path(cookie_file).expanduser().is_file():
        return None
    try:
        connection = open_cookie_database(cookie_file)
    except (sqlite3.DatabaseError, OSError):
        return None

    table = "moz_cookies" if firefox else "cookies"
    host_keys = ("host", "basedomain") if firefox else ("host_key",)
    expiry_keys = ("expiry", "expires", "expirationdate") if firefox else ("expires_utc",)
    try:
        column_names = {str(row[1]).lower(): str(row[1]) for row in connection.execute(f"PRAGMA table_info({_sqlite_identifier(table)})").fetchall()}
        host_key = next((key for key in host_keys if key in column_names), None)
        expiry_key = next((key for key in expiry_keys if key in column_names), None)
        if "name" not in column_names or host_key is None:
            return None
        host_column = _sqlite_identifier(column_names[host_key])
        expiry_column = _sqlite_identifier(column_names[expiry_key]) if expiry_key else "0"
        query = f"SELECT {expiry_column} FROM {_sqlite_identifier(table)} WHERE {_sqlite_identifier(column_names['name'])} = ? AND (lower(ltrim({host_column}, '.')) = ? OR lower(ltrim({host_column}, '.')) LIKE ?)"
        rows = connection.execute(query, ("sp_dc", *SPOTIFY_COOKIE_HOST_PATTERNS)).fetchall()
    except sqlite3.DatabaseError:
        return None
    finally:
        connection.close()

    if not rows:
        return False
    now_value = time.time() if now is None else now
    to_seconds = _cookie_expiry_seconds if firefox else _chromium_expiry_seconds
    return any(to_seconds(row[0]) <= 0 or to_seconds(row[0]) > now_value for row in rows)


# Explains why no Firefox profile can be offered
def firefox_no_profiles_message(system_name=None, home=None, environ=None):
    # A profile that has never stored a cookie is dropped from the listing, so the three causes need separating the
    # same way the Chromium listing separates its own
    roots = _firefox_profile_roots(system_name=system_name, home=home, environ=environ)
    if not roots:
        return "No Firefox profiles found. This system has no known Firefox profile location. Pass --cookie-file PATH with a readable cookies.sqlite."
    existing = [root for root in roots if root.is_dir()]
    if not existing:
        return f"No Firefox profiles found. Looked in {', '.join(repr(str(root)) for root in roots)}. Install Firefox and sign in to Spotify in it, or pass --cookie-file PATH."
    return f"Firefox is installed but none of its profiles in {', '.join(repr(str(root)) for root in existing)} holds a cookie database yet. Open {SPOTIFY_WEB_LOGIN_URL} in Firefox, sign in then retry."


# Names the Firefox profile holding one cookie database and the other profiles a session could be in
def _firefox_profile_context(cookie_file):
    fallback = f"the Firefox cookie database '{cookie_file}'", ""
    try:
        selected_path = Path(cookie_file).expanduser().resolve()
        profiles = discover_firefox_profiles()
    except OSError:
        return fallback

    selected = None
    others = []
    for profile in profiles:
        try:
            is_selected = Path(profile["cookie_file"]).resolve() == selected_path
        except OSError:
            is_selected = False
        if is_selected and selected is None:
            selected = profile
        else:
            others.append(_format_profile_choice(profile))

    description = f"Firefox profile {_format_profile_choice(selected)}" if selected is not None else fallback[0]
    if not others:
        return description, ""
    listed = ", ".join(others[:PROFILE_ALTERNATIVES_LISTED])
    remaining = len(others) - PROFILE_ALTERNATIVES_LISTED
    return description, f" Other Firefox profiles found: {listed}{f' and {remaining} more' if remaining > 0 else ''}."


# Reads the best Spotify sp_dc cookie from a Firefox SQLite database
def read_firefox_sp_dc(cookie_file, now=None):
    cookie_path = Path(cookie_file).expanduser()
    if not cookie_path.is_file():
        raise BrowserCookieImportError(f"Firefox cookie database '{cookie_path}' was not found. Pass a valid cookies.sqlite path with --cookie-file.")

    try:
        # sqlite3's context manager wraps a transaction rather than the connection, so it is closed explicitly below
        connection = open_cookie_database(cookie_path)
        try:
            columns = connection.execute("PRAGMA table_info(moz_cookies)").fetchall()
            column_names = {str(row[1]).lower(): str(row[1]) for row in columns}
            if "name" not in column_names or "value" not in column_names:
                raise sqlite3.DatabaseError("missing required cookie columns")
            domain_key = "host" if "host" in column_names else "basedomain" if "basedomain" in column_names else None
            if domain_key is None:
                raise sqlite3.DatabaseError("missing cookie domain column")

            selected_keys = ["value", domain_key]
            last_access_key = "lastaccessed" if "lastaccessed" in column_names else "last_accessed" if "last_accessed" in column_names else None
            expiry_key = next((key for key in ("expiry", "expires", "expirationdate") if key in column_names), None)
            if last_access_key:
                selected_keys.append(last_access_key)
            if expiry_key:
                selected_keys.append(expiry_key)

            selected_columns = ", ".join(_sqlite_identifier(column_names[key]) for key in selected_keys)
            name_column = _sqlite_identifier(column_names["name"])
            value_column = _sqlite_identifier(column_names["value"])
            domain_column = _sqlite_identifier(column_names[domain_key])
            query = f"SELECT {selected_columns} FROM moz_cookies WHERE {name_column} = ? AND {value_column} IS NOT NULL AND {value_column} != '' AND (lower(ltrim({domain_column}, '.')) = ? OR lower(ltrim({domain_column}, '.')) LIKE ?)"
            rows = connection.execute(query, ("sp_dc", "spotify.com", "%.spotify.com")).fetchall()
        finally:
            connection.close()
    except (sqlite3.DatabaseError, OSError):
        description, alternatives = _firefox_profile_context(cookie_path)
        raise BrowserCookieImportError(f"Could not read {description}. Close Firefox then retry or pass --cookie-file with a readable cookies.sqlite copy.{alternatives}") from None

    if not rows:
        description, alternatives = _firefox_profile_context(cookie_path)
        raise BrowserCookieImportError(f"No sp_dc cookie for spotify.com was found in {description}. Sign in to Spotify in Firefox then retry.{alternatives}")

    now_value = time.time() if now is None else now
    last_access_index = selected_keys.index(last_access_key) if last_access_key else None
    expiry_index = selected_keys.index(expiry_key) if expiry_key else None

    # Ranks nonexpired cookies first then uses last access and stable fields for deterministic selection
    def cookie_rank(row):
        last_accessed = _numeric_cookie_field(row[last_access_index]) if last_access_index is not None else 0.0
        expiry = _cookie_expiry_seconds(row[expiry_index]) if expiry_index is not None else 0.0
        nonexpired = 1 if expiry <= 0 or expiry > now_value else 0
        return nonexpired, last_accessed, expiry, str(row[1]).lower(), str(row[0])

    # Firefox records when each cookie expires, so a profile whose every sp_dc has already lapsed is reported from the
    # database rather than through a Spotify request that can only answer the same thing less precisely
    if expiry_index is not None:
        expiries = [_cookie_expiry_seconds(row[expiry_index]) for row in rows]
        if all(0 < expiry <= now_value for expiry in expiries):
            description, alternatives = _firefox_profile_context(cookie_path)
            latest = get_date_from_ts(max(expiries))
            raise BrowserCookieImportError(f"The Spotify sp_dc cookie in {description} expired on {latest}. Sign in to Spotify in Firefox again then retry.{alternatives}")

    return str(max(rows, key=cookie_rank)[0])


# Returns the Chromium user-data directory in use for one browser and platform
def get_chromium_user_data_dir(browser, system_name=None, home=None):
    selected_system = platform.system() if system_name is None else system_name
    relative_paths = CHROMIUM_USER_DATA_DIRS.get(selected_system, {}).get(browser)
    if not relative_paths:
        return None
    home_path = Path.home() if home is None else Path(home)
    candidates = [home_path / relative_path for relative_path in relative_paths]
    # Naming the conventional root when none of them exists keeps a failure able to say where it looked
    return next((candidate for candidate in candidates if candidate.is_dir()), candidates[0])


# Resolves a Chromium profile cookie database with modern layout preference
def resolve_chromium_cookie_file(user_data_dir, profile_dir):
    profile_path = Path(user_data_dir) / profile_dir
    for relative_path in (Path("Network") / "Cookies", Path("Cookies")):
        candidate = profile_path / relative_path
        if candidate.is_file():
            return candidate
    return None


# Lists the profile directories inside a Chromium user-data root, including any that hold no cookie database yet
def _chromium_profile_dirs(base_path):
    try:
        entries = sorted(base_path.iterdir(), key=lambda entry: entry.name.lower())
    except OSError:
        return []
    return [entry.name for entry in entries if entry.is_dir() and (entry.name == "Default" or entry.name.startswith("Profile "))]


# Explains why no profile can be offered for one Chromium browser
def chromium_no_profiles_message(browser, system_name=None, home=None, user_data_dir=None):
    # A profile that has never stored a cookie is dropped from the listing, so an installed browser holding only new
    # profiles must not be reported as a browser that is not installed. Each cause needs a different fix
    label = browser_label(browser)
    base_path = Path(user_data_dir) if user_data_dir is not None else get_chromium_user_data_dir(browser, system_name=system_name, home=home)
    if base_path is None:
        return f"No {label} profiles found. This system has no known {label} profile location. Import from Firefox instead or pass --cookie-file PATH."
    if not base_path.is_dir():
        return f"No {label} profiles found. Looked in '{base_path}'. Install {label} and sign in to Spotify in it, import from Firefox instead or pass --cookie-file PATH."
    new_profiles = _chromium_profile_dirs(base_path)
    if new_profiles:
        return f"{label} is installed but none of its profiles ({', '.join(new_profiles)}) holds a cookie database yet. Open {SPOTIFY_WEB_LOGIN_URL} in {label}, sign in then retry."
    return f"No {label} profiles found in '{base_path}'. Open {label} once to create a profile, sign in to Spotify then retry."


# Discovers usable Chrome, Brave or Chromium profiles and Local State names
def discover_chromium_profiles(browser, system_name=None, home=None, user_data_dir=None):
    base_path = Path(user_data_dir) if user_data_dir is not None else get_chromium_user_data_dir(browser, system_name=system_name, home=home)
    if base_path is None or not base_path.is_dir():
        return []

    friendly_names = {}
    try:
        with (base_path / "Local State").open("r", encoding="utf-8") as local_state_file:
            info_cache = json.load(local_state_file).get("profile", {}).get("info_cache", {})
        friendly_names = {directory: details.get("name") or directory for directory, details in info_cache.items() if isinstance(details, dict)}
    except (OSError, UnicodeError, ValueError, AttributeError):
        pass

    profiles = []
    for profile_dir in _chromium_profile_dirs(base_path):
        cookie_file = resolve_chromium_cookie_file(base_path, profile_dir)
        if cookie_file is not None:
            profiles.append({"dir": profile_dir, "name": friendly_names.get(profile_dir, profile_dir), "path": str(base_path / profile_dir), "cookie_file": str(cookie_file), "install": packaging_label(base_path)})
    return profiles


# Calls pycookiecheat for Spotify through a narrow dynamically imported adapter
def _pycookiecheat_spotify_cookies(browser, cookie_file):
    try:
        from pycookiecheat import BrowserType, get_cookies
    except (ImportError, ModuleNotFoundError):
        raise BrowserCookieImportError("Chromium browser import requires the optional pycookiecheat dependency. Firefox needs no extra dependency. Install it with:\n\n    pip install \"spotify_monitor[browser]\"") from None

    browser_type = {"chrome": BrowserType.CHROME, "brave": BrowserType.BRAVE, "chromium": BrowserType.CHROMIUM}[browser]
    return get_cookies("https://open.spotify.com", browser=browser_type, cookie_file=str(cookie_file))


# Text the keyring libraries use when no backend is installed at all, which needs a different fix from a locked one
KEYRING_MISSING_TERMS = ("no recommended backend", "no such keyring backend", "no backend available")

# Text the keyring libraries use when a backend exists but will not release the key. Several of these name neither the
# keyring nor the service, so matching on the wording they do use is what keeps the advice correct
KEYRING_LOCKED_TERMS = ("keyring", "keychain", "safe storage", "secretservice", "secret service", "libsecret", "kwallet", "failed to unlock", "collection", "password")


# Converts a pycookiecheat failure into a secret-safe actionable message
def _safe_chromium_cookie_error(browser, error):
    label = browser_label(browser)
    error_text = str(error).lower()
    if any(term in error_text for term in KEYRING_MISSING_TERMS):
        return f"No OS keyring backend is available to decrypt {label} cookies. Install one such as gnome-keyring or kwallet then retry, or import from Firefox which needs none."
    if any(term in error_text for term in KEYRING_LOCKED_TERMS):
        return f"Could not access the OS keyring needed to decrypt {label} cookies. Unlock the keyring, allow the access prompt then retry or use Firefox."
    if any(term in error_text for term in ("decrypt", "invalidtag", "encryption")):
        return f"Could not decrypt {label} cookies. Close {label} then retry or import from Firefox."
    if any(term in error_text for term in ("permission", "denied", "locked", "readonly", "unable to open")):
        return f"Could not access the {label} cookie database. Close {label}, check file permissions then retry or use Firefox."
    return f"Could not read {label} cookies. Confirm Spotify is signed in, close {label} then retry or use Firefox."


# Reads only the Spotify sp_dc value from a Chromium cookie collection
def read_chromium_sp_dc(browser, cookie_file, cookie_adapter=None, system_name=None):
    selected_system = platform.system() if system_name is None else system_name
    label = browser_label(browser)
    if selected_system == "Windows":
        raise BrowserCookieImportError(f"Importing {label} cookies is unavailable on Windows because current Chromium app-bound cookie encryption prevents reliable external access. Use Firefox instead.")

    cookie_path = Path(cookie_file).expanduser()
    if not cookie_path.is_file():
        raise BrowserCookieImportError(f"{label} cookie database '{cookie_path}' was not found. Pass a valid path with --cookie-file.")
    adapter = _pycookiecheat_spotify_cookies if cookie_adapter is None else cookie_adapter
    try:
        cookies = adapter(browser, cookie_path)
    except BrowserCookieImportError:
        raise
    except Exception as exc:
        raise BrowserCookieImportError(_safe_chromium_cookie_error(browser, exc)) from None

    sp_dc = cookies.get("sp_dc") if isinstance(cookies, dict) else next((getattr(cookie, "value", None) for cookie in cookies if getattr(cookie, "name", None) == "sp_dc"), None)
    if not isinstance(sp_dc, str) or not sp_dc:
        raise BrowserCookieImportError(f"No sp_dc cookie for spotify.com was found in the selected {label} profile. Sign in to Spotify in {label} then retry.")
    return sp_dc


# Resolves the browser import dotenv destination without parent discovery
def resolve_import_env_path(env_file=None, cwd=None):
    if env_file is not None and str(env_file).casefold() == "none":
        raise BrowserCookieImportError("Browser cookie import requires a dotenv destination. Replace '--env-file none' with a writable path.")
    base_directory = Path.cwd() if cwd is None else Path(cwd)
    destination = base_directory / ".env" if env_file is None else Path(env_file).expanduser()
    return destination.resolve()


# Checks whether a dotenv file already contains one named assignment
def _dotenv_contains_key(destination, key):
    destination_path = Path(destination)
    if not destination_path.exists():
        return False
    try:
        content = destination_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise BrowserCookieImportError(f"Could not read dotenv destination '{destination_path}'. Check that it is a readable UTF-8 file.") from None
    return any(binding.key == key for binding in _dotenv_bindings(content))


# Identifies network-shaped authentication failures without returning raw exception text
def _looks_like_network_failure(error):
    if isinstance(error, req.RequestException):
        return True
    error_text = str(error).lower()
    return any(term in error_text for term in ("connection", "connectivity", "timeout", "timed out", "name resolution", "dns", "proxy", "ssl", "500", "502", "503", "504"))


# Validates one imported sp_dc through token acquisition and the selected activity endpoint
def validate_imported_sp_dc(sp_dc):
    global TOKEN_SOURCE, USER_AGENT, SP_CACHED_CLIENT_ID, DEBUG_MODE
    if not isinstance(sp_dc, str) or not sp_dc:
        raise BrowserCookieImportError("No nonempty sp_dc cookie was extracted.")

    previous_token_source = TOKEN_SOURCE
    previous_user_agent = USER_AGENT
    previous_client_id = SP_CACHED_CLIENT_ID
    previous_debug_mode = DEBUG_MODE
    TOKEN_SOURCE = "cookie"
    DEBUG_MODE = False
    if not USER_AGENT:
        USER_AGENT = get_random_user_agent()
    try:
        try:
            token_data = refresh_access_token_from_sp_dc(sp_dc)
        except Exception as exc:
            if _looks_like_network_failure(exc):
                raise BrowserCookieImportError("A network or connectivity failure prevented Spotify cookie validation. Check connectivity then retry.") from None
            raise BrowserCookieImportError("The imported sp_dc cookie is invalid or expired. Sign in to Spotify in the browser then retry.") from None

        access_token = token_data.get("access_token") if isinstance(token_data, dict) else None
        client_id = token_data.get("client_id", "") if isinstance(token_data, dict) else ""
        if not isinstance(access_token, str) or not access_token:
            raise BrowserCookieImportError("The imported sp_dc cookie is invalid or expired. Sign in to Spotify in the browser then retry.")
        SP_CACHED_CLIENT_ID = client_id
        try:
            spotify_get_friends_json(access_token)
        except Exception as exc:
            if _looks_like_network_failure(exc):
                raise BrowserCookieImportError("A network or connectivity failure prevented the authenticated Spotify request. Check connectivity then retry.") from None
            raise BrowserCookieImportError("Spotify authentication rejected the imported sp_dc cookie. Sign in to Spotify in the browser then retry.") from None
    finally:
        TOKEN_SOURCE = previous_token_source
        USER_AGENT = previous_user_agent
        SP_CACHED_CLIENT_ID = previous_client_id
        DEBUG_MODE = previous_debug_mode
    return True


# Returns the config a printed command should name, so a run started with discovery off cannot point the reader
# at a file it deliberately ignored
def resolved_command_config(config_path=None):
    # A path the caller was given is what the command names, so a stale discovery flag cannot override it
    if config_path is not None:
        return "none" if str(config_path).casefold() == "none" else config_path
    return "none" if CONFIG_DISCOVERY_DISABLED else find_config_file()


# Runs extraction, validation, overwrite handling and atomic dotenv persistence
def run_browser_cookie_import(browser="firefox", browser_profile=None, cookie_file=None, env_file=None, force=False, interactive=None, input_func=None, config_path=None, target=None, saved_target=None, print_next_steps=True):
    destination = resolve_import_env_path(env_file)
    print(colorize_links(f"* Browser prerequisite: open {SPOTIFY_WEB_LOGIN_URL} in {browser_label(browser)} and sign in to the Spotify account used for monitoring"))
    print(f"* Dotenv destination: {destination}")

    selected_system = platform.system()
    if browser in CHROMIUM_IMPORT_BROWSERS and selected_system == "Windows":
        raise BrowserCookieImportError(f"Importing {browser_label(browser)} cookies is unavailable on Windows because current Chromium app-bound cookie encryption prevents reliable external access. Use Firefox instead.")

    selected_profile = None
    if cookie_file is not None:
        selected_cookie_file = Path(cookie_file).expanduser()
        if browser_profile:
            print("* Note: --cookie-file takes precedence over --browser-profile")
    elif browser == "firefox":
        firefox_profiles = discover_firefox_profiles()
        selected_profile = select_browser_profile(firefox_profiles, browser, requested_profile=browser_profile, interactive=interactive, input_func=input_func, empty_reason=None if firefox_profiles else firefox_no_profiles_message())
        selected_cookie_file = Path(selected_profile["cookie_file"])
    else:
        chromium_profiles = discover_chromium_profiles(browser)
        empty_reason = None if chromium_profiles else chromium_no_profiles_message(browser)
        selected_profile = select_browser_profile(chromium_profiles, browser, requested_profile=browser_profile, interactive=interactive, input_func=input_func, empty_reason=empty_reason)
        selected_cookie_file = Path(selected_profile["cookie_file"])

    if selected_profile is not None:
        print(f"* Browser profile: {selected_profile['name']} [{selected_profile['dir']}]")
    print(f"* Cookie database: {selected_cookie_file}")

    sp_dc = read_firefox_sp_dc(selected_cookie_file) if browser == "firefox" else read_chromium_sp_dc(browser, selected_cookie_file)
    print("* Cookie extracted. Checking it with Spotify ...")
    validate_imported_sp_dc(sp_dc)
    print("* Spotify cookie validation succeeded")

    if _dotenv_contains_key(destination, "SP_DC_COOKIE") and not force:
        terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
        if not terminal_is_interactive:
            raise BrowserCookieImportError(f"Dotenv destination '{destination}' already contains SP_DC_COOKIE. Re-run with --force to replace it in a noninteractive environment.")
        prompt = input if input_func is None else input_func
        try:
            confirmed = read_interactively(prompt, f"Replace the saved Spotify cookie in '{destination}'? [y/N]: ").strip().casefold() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            confirmed = False
        if not confirmed:
            raise BrowserCookieImportError("Browser cookie import cancelled. The dotenv file was not changed.")

    print(f"* Writing SP_DC_COOKIE to: {destination}")
    try:
        update_dotenv_file(destination, {"SP_DC_COOKIE": sp_dc})
    except Exception:
        raise BrowserCookieImportError(f"Could not update dotenv destination '{destination}'. Check the path and file permissions.") from None
    print("* Browser cookie import completed successfully")
    # The wizard has just written a cookie config and prints its own next steps after the file summary, so the standalone epilogue is skipped there
    if not print_next_steps:
        return str(destination)
    if TOKEN_SOURCE == "client":
        print("* Note: TOKEN_SOURCE is set to client. Set it to cookie before the imported value will be used.")
    print()
    selected_config = resolved_command_config(config_path)
    method = _wizard_install_method()
    doctor_target, monitor_target = _wizard_command_targets(target, _config_file_target(selected_config) if saved_target is None else saved_target)
    doctor_command = _wizard_action_command(method, "--doctor", selected_config, destination, doctor_target)
    monitor_command = _wizard_action_command(method, "", selected_config, destination, monitor_target)
    _wizard_print_command("Check setup again:", doctor_command)
    _wizard_print_command("After Doctor passes, start monitoring:", monitor_command)
    return str(destination)


# Applies the selected configuration to a credential command that runs before the normal configuration load, so the
# request it makes to validate the entered secret follows the configured TLS choice instead of the built-in default
def _prepare_early_command_config(config_file=None) -> None:
    global CLI_CONFIG_PATH, CONFIG_DISCOVERY_DISABLED
    CONFIG_DISCOVERY_DISABLED = config_file is not None and str(config_file).casefold() == "none"
    if CONFIG_DISCOVERY_DISABLED:
        CLI_CONFIG_PATH = None
    elif config_file:
        CLI_CONFIG_PATH = os.path.expanduser(str(config_file))
    # A path that names no existing file is left alone here, since the command only needs it to print the follow-up commands
    cfg_path = None if CONFIG_DISCOVERY_DISABLED else find_config_file(CLI_CONFIG_PATH)
    if cfg_path and not load_config_file(cfg_path):
        sys.exit(1)
    apply_tls_verification_setting()


# Validates and atomically stores one privately entered sp_dc cookie
def run_set_sp_dc(env_file=None, interactive=None, input_func=None, getpass_func=None, config_path=None) -> str:
    destination = resolve_import_env_path(env_file)
    terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
    if not terminal_is_interactive:
        raise BrowserCookieImportError("--set-sp-dc requires an interactive terminal. Run it from an interactive shell so the cookie can be entered through a hidden prompt.")

    prompt = input if input_func is None else input_func
    if _dotenv_contains_key(destination, "SP_DC_COOKIE"):
        try:
            confirmed = read_interactively(prompt, f"Replace the saved Spotify cookie in '{destination}'? [y/N]: ").strip().casefold() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            print()
            raise RecoveryError(secret_entry_cancelled_advice("Spotify cookie", "--set-sp-dc", MANUAL_COOKIE_GUIDE_URL)) from None
        if not confirmed:
            raise RecoveryError(secret_replacement_declined_advice("Spotify cookie", "--set-sp-dc", MANUAL_COOKIE_GUIDE_URL))

    print(colorize_links(f"* Need help finding sp_dc? {MANUAL_COOKIE_GUIDE_URL}"))
    hidden_prompt = getpass.getpass if getpass_func is None else getpass_func
    try:
        sp_dc = read_secret_privately(hidden_prompt, "Enter sp_dc privately: ")
    except (EOFError, KeyboardInterrupt):
        print()
        raise RecoveryError(secret_entry_cancelled_advice("Spotify cookie", "--set-sp-dc", MANUAL_COOKIE_GUIDE_URL)) from None
    if not isinstance(sp_dc, str) or not sp_dc:
        raise BrowserCookieImportError("No nonempty sp_dc cookie was entered. The dotenv file was not changed.")

    print("* Checking the entered Spotify cookie before changing the dotenv file ...")
    try:
        validate_imported_sp_dc(sp_dc)
    except Exception as exc:
        if _looks_like_network_failure(exc):
            raise BrowserCookieImportError("A network or connectivity failure prevented Spotify cookie validation. The dotenv file was not changed.") from None
        raise BrowserCookieImportError("The entered sp_dc cookie is invalid or expired. The dotenv file was not changed.") from None
    try:
        update_dotenv_file(destination, {"SP_DC_COOKIE": sp_dc})
    except Exception:
        raise BrowserCookieImportError(f"Could not update dotenv destination '{destination}'. Choose a writable path and check file permissions.") from None

    selected_config = resolved_command_config(config_path)
    method = _wizard_install_method()
    doctor_target, monitor_target = _wizard_command_targets(None, _config_file_target(selected_config))
    doctor_command = _wizard_action_command(method, "--doctor", selected_config, destination, doctor_target)
    monitor_command = _wizard_action_command(method, "", selected_config, destination, monitor_target)
    print("* SP_DC_COOKIE validation succeeded")
    print(f"* Updated dotenv: {destination}")
    print()
    _wizard_print_command("Check setup again:", doctor_command)
    _wizard_print_command("After Doctor passes, start monitoring:", monitor_command)
    return str(destination)


# Atomically stores one privately entered Last.fm API key
def run_set_lastfm_credentials(env_file=None, interactive=None, input_func=None, getpass_func=None, config_path=None) -> str:
    if env_file is not None and str(env_file).casefold() == "none":
        raise LastfmConfigurationError("--set-lastfm-credentials requires a dotenv destination. Replace '--env-file none' with a writable path.")
    destination = (Path.cwd() / SCROBBLE_HEALTH_DOTENV_FILENAME if env_file is None else Path(env_file).expanduser()).resolve()
    terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
    if not terminal_is_interactive:
        raise LastfmConfigurationError("--set-lastfm-credentials requires an interactive terminal so the Last.fm API key stays hidden.")
    prompt = input if input_func is None else input_func
    try:
        existing_key = _dotenv_contains_key(destination, "LASTFM_API_KEY")
    except BrowserCookieImportError:
        raise LastfmConfigurationError(f"Could not read dotenv destination '{destination}'. Check that it is a readable UTF-8 file.") from None
    if existing_key:
        try:
            confirmed = read_interactively(prompt, f"Replace the saved Last.fm API key in '{destination}'? [y/N]: ").strip().casefold() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            print()
            raise RecoveryError(secret_entry_cancelled_advice("Last.fm API key", "--set-lastfm-credentials", SECRETS_GUIDE_URL)) from None
        if not confirmed:
            raise RecoveryError(secret_replacement_declined_advice("Last.fm API key", "--set-lastfm-credentials", SECRETS_GUIDE_URL))
    hidden_prompt = getpass.getpass if getpass_func is None else getpass_func
    print(colorize_links(f"* Create or view your Last.fm API account: {LASTFM_API_ACCOUNTS_URL}"))
    print(f"* {LASTFM_PRO_NOTICE}")
    try:
        api_key = read_secret_privately(hidden_prompt, "Enter the Last.fm API key privately: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise RecoveryError(secret_entry_cancelled_advice("Last.fm API key", "--set-lastfm-credentials", SECRETS_GUIDE_URL)) from None
    if not api_key or "\r" in api_key or "\n" in api_key:
        raise LastfmConfigurationError("No valid Last.fm API key was entered. The dotenv file was not changed.")
    try:
        update_dotenv_file(destination, {"LASTFM_API_KEY": api_key})
    except Exception:
        raise LastfmConfigurationError(f"Could not update dotenv destination '{destination}'. Choose a writable path and check file permissions.") from None
    selected_config = config_path or find_scrobble_health_config_file()
    method = _wizard_install_method()
    doctor_command = _wizard_action_command(method, "--monitor-mode scrobble_health --doctor", selected_config, destination)
    monitor_command = _wizard_action_command(method, "--monitor-mode scrobble_health", selected_config, destination)
    print(f"* Updated dotenv: {destination}")
    print("* Saved: LASTFM_API_KEY")
    print()
    _wizard_print_command("Check setup again:", doctor_command)
    _wizard_print_command("After Doctor passes, start scrobble health monitoring:", monitor_command)
    return str(destination)


# Prints the Spotify app creation requirements used by setup and reauthorization
def print_spotify_scrobble_app_guidance(redirect_uri: str) -> None:
    print("\nSpotify recent-play app\n")
    print("Scrobble health needs a Spotify app owned by you so its API quota is not shared with every Spotify Monitor user.")
    print("The Spotify account that owns a Personal tier app must have Premium.")
    print(colorize_links(f"\n1. Open the Spotify Developer Dashboard: {SPOTIFY_DEVELOPER_DASHBOARD_URL}"))
    print("2. Create an app or open an existing app.")
    print(f"3. Add this exact Redirect URI in the app settings: {redirect_uri}")
    print("4. Select Web API in API/SDKs section, click Save.")
    print("5. Copy the Client ID. A Client Secret is not needed and should not be entered here.")
    print("6. If authorizing a different Spotify account, add that account under the app's User Management.")
    print(colorize_links(f"\nSpotify app guide: {SPOTIFY_APPS_GUIDE_URL}"))
    print(colorize_links(f"PKCE guide: {SPOTIFY_PKCE_GUIDE_URL}\n"))


# Authorizes recent-play access and atomically saves the private refresh token
def run_authorize_scrobble_health(client_id: Optional[str] = None, redirect_uri: Optional[str] = None, env_file=None, config_path=None, interactive=None, input_func=None, browser_open_func=None, session: Optional[req.Session] = None) -> str:
    if env_file is not None and str(env_file).casefold() == "none":
        raise SpotifyScrobbleAuthorizationError("--authorize-scrobble-health requires a dotenv destination and cannot use --env-file none")
    destination = (Path.cwd() / SCROBBLE_HEALTH_DOTENV_FILENAME if env_file is None else Path(env_file).expanduser()).resolve()
    terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
    if not terminal_is_interactive:
        raise SpotifyScrobbleAuthorizationError("--authorize-scrobble-health requires an interactive terminal")
    selected_client_id = validate_spotify_scrobble_client_id(client_id or SPOTIFY_SCROBBLE_CLIENT_ID)
    selected_redirect_uri = validate_spotify_scrobble_redirect_uri(redirect_uri or SPOTIFY_SCROBBLE_REDIRECT_URI)
    prompt = input if input_func is None else input_func
    try:
        existing_authorization = _dotenv_contains_key(destination, "SPOTIFY_SCROBBLE_REFRESH_TOKEN")
    except BrowserCookieImportError:
        raise SpotifyScrobbleAuthorizationError(f"Could not read dotenv destination '{destination}'. Check that it is a readable UTF-8 file") from None
    if existing_authorization:
        try:
            confirmed = read_interactively(prompt, f"Replace the saved Spotify recent-play authorization in '{destination}'? [y/N]: ").strip().casefold() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            confirmed = False
        if not confirmed:
            raise SpotifyScrobbleAuthorizationError("Spotify recent-play reauthorization was cancelled. The dotenv file was not changed")
    print_spotify_scrobble_app_guidance(selected_redirect_uri)
    token_data = spotify_authorize_scrobble_health(selected_client_id, selected_redirect_uri, input_func=prompt, browser_open_func=browser_open_func, session=session)
    try:
        update_dotenv_file(destination, {"SPOTIFY_SCROBBLE_REFRESH_TOKEN": token_data["refresh_token"]})
    except Exception:
        raise SpotifyScrobbleAuthorizationError(f"Could not update dotenv destination '{destination}'. Choose a writable path and check file permissions") from None
    selected_config = config_path or find_scrobble_health_config_file()
    method = _wizard_install_method()
    action = f"--monitor-mode scrobble_health --scrobble-client-id {_wizard_quote_argument(selected_client_id)} --scrobble-redirect-uri {_wizard_quote_argument(selected_redirect_uri)}"
    doctor_command = _wizard_action_command(method, f"{action} --doctor", selected_config, destination)
    monitor_command = _wizard_action_command(method, action, selected_config, destination)
    print("\n* Spotify recent-play authorization succeeded")
    print(f"* Updated dotenv: {destination}")
    print("* Saved: SPOTIFY_SCROBBLE_REFRESH_TOKEN")
    print("* The commands below include the app settings for each run. To omit those options, save SPOTIFY_SCROBBLE_CLIENT_ID and SPOTIFY_SCROBBLE_REDIRECT_URI in the configuration file you use.")
    _wizard_print_command("Check scrobble health setup:", doctor_command)
    _wizard_print_command("Start scrobble health monitoring:", monitor_command)
    return str(destination)


# Checks and safely stores one privately entered webhook URL
def run_set_webhook_url(env_file=None, interactive=None, input_func=None, getpass_func=None, config_path=None) -> str:
    try:
        destination = resolve_import_env_path(env_file)
    except BrowserCookieImportError as exc:
        raise WebhookConfigurationError(str(exc).replace("Browser cookie import", "Webhook setup")) from None
    terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
    if not terminal_is_interactive:
        raise WebhookConfigurationError("--set-webhook-url requires an interactive terminal. Run it in a terminal window so the webhook URL stays hidden while you paste it.")
    prompt = input if input_func is None else input_func
    try:
        existing_assignment = _dotenv_contains_key(destination, "WEBHOOK_URL")
    except BrowserCookieImportError as exc:
        raise WebhookConfigurationError(str(exc)) from None
    if existing_assignment:
        try:
            confirmed = read_interactively(prompt, f"Replace the saved webhook URL in '{destination}'? [y/N]: ").strip().casefold() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            print()
            raise RecoveryError(secret_entry_cancelled_advice("webhook URL", "--set-webhook-url", WEBHOOK_GUIDE_URL)) from None
        if not confirmed:
            raise RecoveryError(secret_replacement_declined_advice("webhook URL", "--set-webhook-url", WEBHOOK_GUIDE_URL))
    hidden_prompt = getpass.getpass if getpass_func is None else getpass_func
    try:
        webhook_url = read_secret_privately(hidden_prompt, "Paste the Discord or ntfy webhook URL (input hidden): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise RecoveryError(secret_entry_cancelled_advice("webhook URL", "--set-webhook-url", WEBHOOK_GUIDE_URL)) from None
    if not validate_webhook_url(webhook_url):
        raise WebhookConfigurationError("That does not look like a complete HTTPS webhook URL. The private settings file was not changed.")
    try:
        update_dotenv_file(destination, {"WEBHOOK_URL": webhook_url})
    except Exception:
        raise WebhookConfigurationError(f"Could not save the webhook URL in '{destination}'. Check file permissions or choose another path with --env-file.") from None
    selected_config = resolved_command_config(config_path)
    method = _wizard_install_method()
    test_command = _wizard_action_command(method, "--send-test-webhook", selected_config, destination)
    doctor_command = _wizard_action_command(method, "--doctor", selected_config, destination)
    print("* Webhook URL looks valid")
    print(f"* Updated private settings file: {destination}")
    print()
    _wizard_print_command("Send a test webhook:", test_command)
    _wizard_print_command("Check setup again:", doctor_command)
    return str(destination)


# The settings a sign-in needs before a password can be checked, with the placeholder each one ships with
MAIL_SIGN_IN_SETTINGS = (("SMTP_HOST", "your_smtp_server_ssl"), ("SMTP_USER", "your_smtp_user"), ("SENDER_EMAIL", "your_sender_email"), ("RECEIVER_EMAIL", "your_receiver_email"))


# Returns the mail settings a sign-in needs that are still empty or still hold their shipped placeholder
def mail_sign_in_settings_missing() -> List[str]:
    return [name for name, placeholder in MAIL_SIGN_IN_SETTINGS if is_missing_or_placeholder(globals().get(name), (placeholder,))]


# Joins setting names into the phrase a message reads out, for example "SMTP_HOST and SMTP_USER"
def join_setting_names(names: Sequence[str], conjunction: str) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {conjunction} {names[-1]}"


# Signs in while removing the attempted password from SMTP rejection replies before they can be rendered
def smtp_login(connection, username, password):
    try:
        return connection.login(username, password)
    except smtplib.SMTPResponseException as error:
        reply = error.smtp_error
        if password:
            if isinstance(reply, bytes):
                reply = reply.replace(str(password).encode("utf-8"), b"<redacted>")
            else:
                reply = str(reply).replace(str(password), "<redacted>")
        error.smtp_error = reply
        error.args = (error.smtp_code, reply)
        raise


# Signs in to the configured mail server with one entered password, so nothing is saved that cannot deliver
def smtp_sign_in(password: str, timeout: int = 15) -> str:
    global SMTP_PASSWORD

    candidate = str(password or "")
    if not candidate or candidate == "your_smtp_password":
        raise RecoveryError(classify_recovery_error(context="smtp_config", detail="No SMTP password was entered, so the dotenv file was not changed"))
    previous_password = SMTP_PASSWORD
    SMTP_PASSWORD = candidate
    smtp_object = None
    try:
        settings_advice = validate_smtp_configuration()
        if settings_advice is not None:
            raise RecoveryError(settings_advice)
        smtp_object = smtp_connect_and_login(SMTP_SSL, smtp_timeout=timeout)
    finally:
        if smtp_object is not None:
            try:
                smtp_object.quit()
            except Exception:
                pass
        SMTP_PASSWORD = previous_password
    return str(SMTP_USER)


# Privately checks one SMTP password against the mail server and atomically stores it
def run_set_smtp_password(env_file=None, interactive=None, input_func=None, getpass_func=None, config_path=None, sign_in=None) -> str:
    if env_file is not None and str(env_file).casefold() == "none":
        raise RecoveryError(setup_destination_advice("--env-file", "--set-smtp-password"))
    destination = resolve_import_env_path(env_file)
    terminal_is_interactive = sys.stdin.isatty() if interactive is None else interactive
    if not terminal_is_interactive:
        raise RecoveryError(classify_recovery_error(context="secret", detail="--set-smtp-password needs an interactive terminal so the password stays hidden while you type it"))
    # Checked before the prompts, so nobody types a password only to be told the mail server was never configured
    missing = mail_sign_in_settings_missing()
    if missing:
        names = join_setting_names(missing, "and")
        raise RecoveryError(make_recovery_advice("smtp.invalid", f"The mail server settings are incomplete, {names} {'is' if len(missing) == 1 else 'are'} not set", recovery_fix_with_guide(f"Set {names} in the config file, or run --setup, then run --set-smtp-password again", SMTP_GUIDE_URL), False))
    prompt = input if input_func is None else input_func
    if _dotenv_contains_key(destination, "SMTP_PASSWORD"):
        try:
            confirmed = str(read_interactively(prompt, f"Replace the saved SMTP password in '{destination}'? [y/N]: ")).strip().casefold() in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            print()
            raise RecoveryError(secret_entry_cancelled_advice("SMTP password", "--set-smtp-password", SMTP_GUIDE_URL)) from None
        if not confirmed:
            raise RecoveryError(secret_replacement_declined_advice("SMTP password", "--set-smtp-password", SMTP_GUIDE_URL))
    print(f"* The password is checked by signing in to {SMTP_HOST} as {SMTP_USER}. Nothing is sent")
    hidden_prompt = getpass.getpass if getpass_func is None else getpass_func
    try:
        smtp_password = str(read_secret_privately(hidden_prompt, "Enter the SMTP password (input hidden): "))
    except (EOFError, KeyboardInterrupt):
        print()
        raise RecoveryError(secret_entry_cancelled_advice("SMTP password", "--set-smtp-password", SMTP_GUIDE_URL)) from None
    check = smtp_sign_in if sign_in is None else sign_in
    try:
        signed_in_user = check(smtp_password, timeout=5)
    except RecoveryError:
        raise
    except Exception as exc:
        # The sign-in restores the previous password before the failure reaches here, so the value that was tried
        # is passed to the redaction explicitly rather than left to the global it would otherwise read
        raise RecoveryError(classify_recovery_error(exc, context="smtp", detail=sanitize_error_text(exc, (smtp_password,))), exc) from None
    try:
        update_dotenv_file(destination, {"SMTP_PASSWORD": smtp_password})
    except Exception as exc:
        raise RecoveryError(classify_recovery_error(exc, context="file_write", detail=f"Cannot save SMTP_PASSWORD to '{destination}'"), exc) from None
    selected_config = resolved_command_config(config_path)
    method = _wizard_install_method()
    print(f"* The mail server accepted the password for {signed_in_user}")
    print(f"* Updated private settings file: {destination}")
    # Startup loads the dotenv file without overriding the environment, so a saved replacement that an export
    # shadows would never be read. The run would keep failing with the password that was just proven good
    if os.environ.get("SMTP_PASSWORD"):
        print("* SMTP_PASSWORD is exported in this environment and an export wins at startup, so the next run uses that value rather than the one just saved")
        print(colorize("info", "To fix: Unset the exported SMTP_PASSWORD to use the saved one"))
    print()
    _wizard_print_command("Send a test email:", _wizard_action_command(method, "--send-test-email", selected_config, destination))
    _wizard_print_command("Check setup again:", _wizard_action_command(method, "--doctor", selected_config, destination))
    return str(destination)


class CappedRetry(Retry):
    def get_retry_after(self, response):
        retry_after = super().get_retry_after(response)
        if retry_after is None:
            return None
        return min(retry_after, MAX_RETRY_AFTER_SECONDS)


retry = CappedRetry(
    total=5,
    connect=3,
    read=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET", "HEAD", "OPTIONS"],
    raise_on_status=False,
    respect_retry_after_header=True
)

adapter = HTTPAdapter(max_retries=retry, pool_connections=100, pool_maxsize=100)
SESSION.mount("https://", adapter)
SESSION.mount("http://", adapter)

# The web-player GraphQL endpoint uses idempotent POST operations so it gets a dedicated retry adapter
web_player_retry = CappedRetry(
    total=5,
    connect=3,
    read=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET", "HEAD", "OPTIONS", "POST"],
    raise_on_status=False,
    respect_retry_after_header=True
)

web_player_adapter = HTTPAdapter(max_retries=web_player_retry, pool_connections=100, pool_maxsize=100)
SESSION.mount("https://api-partner.spotify.com", web_player_adapter)

# Reading the activity feed is an idempotent POST with the same retry policy as metadata reads
SESSION.mount(SPOTIFY_LISTENING_ACTIVITY_URL, web_player_adapter)
SESSION.mount(SPOTIFY_PLAYLIST_METADATA_URL, web_player_adapter)

# Scrobble health GET requests retry transient failures once while returning quota responses to its monitoring loop
scrobble_health_retry = CappedRetry(
    total=SCROBBLE_HEALTH_HTTP_RETRIES,
    connect=SCROBBLE_HEALTH_HTTP_RETRIES,
    read=SCROBBLE_HEALTH_HTTP_RETRIES,
    backoff_factor=1,
    status_forcelist=[500, 502, 503, 504],
    allowed_methods=["GET", "HEAD", "OPTIONS"],
    raise_on_status=False,
    respect_retry_after_header=True
)

scrobble_health_adapter = HTTPAdapter(max_retries=scrobble_health_retry, pool_connections=10, pool_maxsize=10)
SCROBBLE_HEALTH_SESSION = req.Session()
SCROBBLE_HEALTH_SESSION.mount("https://", scrobble_health_adapter)
SCROBBLE_HEALTH_SESSION.mount("http://", scrobble_health_adapter)


# Truncates each line to a display width, expanding tabs and counting double-width characters correctly
def truncate_string_per_line(message, truncate_width, tabsize=8):
    try:
        from wcwidth import wcwidth
    except ImportError:
        # Without wcwidth every character costs one column, so truncation still applies and only wide characters are measured short
        wcwidth = len
    truncated_lines = []
    for line in message.split("\n"):
        expanded_line = line.expandtabs(tabsize)
        current_width = 0
        truncated = []
        position = 0
        style_open = False
        while position < len(expanded_line):
            # A colour sequence is copied through free of charge, so styling never eats into the visible width
            escape = SGR_SEQUENCE_RE.match(expanded_line, position)
            if escape:
                truncated.append(escape.group(0))
                style_open = escape.group(0) not in ("\x1b[0m", "\x1b[m")
                position = escape.end()
                continue
            char = expanded_line[position]
            char_width = wcwidth(char)
            if char_width is None or char_width < 0:
                char_width = 0
            if current_width + char_width > truncate_width:
                # The cut may have dropped the reset, which would leave the colour running into every later line
                if style_open:
                    truncated.append(ANSI_RESET)
                break
            truncated.append(char)
            current_width += char_width
            position += 1
        truncated_lines.append("".join(truncated))
    return "\n".join(truncated_lines)


# Resolves CLI and configured truncation settings while expanding the terminal-width sentinel
def resolve_truncate_chars(cli_value, configured_value, logging_disabled):
    truncate_chars = configured_value if cli_value is None else cli_value
    if logging_disabled:
        return 0
    if truncate_chars == 999:
        terminal_size = shutil.get_terminal_size()
        print(f"The detected terminal screen width is: {terminal_size.columns} characters\n")
        return terminal_size.columns
    return truncate_chars


# Reports whether separator-only log lines should use ASCII on this system
def ascii_log_separators_enabled():
    mode = str(ASCII_LOG_SEPARATORS).strip().lower()
    if mode not in {"auto", "on", "off"}:
        raise ValueError("ASCII_LOG_SEPARATORS must be 'Auto', 'On' or 'Off'")
    return mode == "on" or (mode == "auto" and platform.system() == "Windows")


# Converts Unicode-only horizontal separator lines to ASCII when configured
def normalize_log_separators(message):
    if not ascii_log_separators_enabled():
        return message
    return re.sub(r"(?m)^─+$", lambda match: match.group(0).replace("─", "-"), message)


# ANSI escape sequence helper used for colouring and stripping colour codes
ANSI_ESCAPE_RE = re.compile(r"\x1B[@-_][0-?]*[ -/]*[@-~]")

# The only escape sequence this tool emits is an SGR colour/style change, so it is the only one worth keeping
SGR_SEQUENCE_RE = re.compile(r"\x1b\[[0-9;]*m")

# Every other control character is dropped, keeping only tab and newline. A carriage return would let Spotify-supplied
# text overwrite an already printed line, and the inline doctor progress that uses one writes to the terminal directly
TERMINAL_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


# Removes terminal control sequences that Spotify-supplied text could use to drive the terminal, keeping this tool's own colours
def sanitize_terminal_text(message):
    if not isinstance(message, str) or not message:
        return message
    parts = []
    position = 0
    for match in SGR_SEQUENCE_RE.finditer(message):
        parts.append(TERMINAL_CONTROL_RE.sub("", message[position:match.start()]))
        parts.append(match.group(0))
        position = match.end()
    parts.append(TERMINAL_CONTROL_RE.sub("", message[position:]))
    return "".join(parts)


# Internal flag & style map for colour handling
COLOR_ENABLED = False
_COLOR_STYLES: dict = {}

# Default built-in colour theme. Values can be overridden via COLOR_THEME in config
DEFAULT_COLOR_THEME = {
    # Headings and commands the wizard tells you to run
    "header": "bright_cyan",
    "section": "bright_white",
    # Identity
    "username": "bright_cyan underline",
    "id": "bright_magenta",
    # Activity status values
    "status_active": "green",
    "status_inactive": "red",
    "status_offline": "red",
    "status_other": "white",
    # Music info
    "artist": "bright_yellow",
    "track": "bright_yellow",
    "album": "yellow",
    "playlist": "yellow",
    "duration": "green",
    # Activity info
    "status_change": "yellow",
    # Misc
    "timestamp_label": "",
    "timestamp_value": "cyan",
    "info": "cyan",
    "warning": "yellow",
    "error": "red",
    "signal": "yellow",
    "email": "bright_cyan",
    "webhook": "bright_blue",
    # Dates
    "date": "magenta",
    "date_range": "magenta",
    # Boolean values
    "boolean_true": "green",
    "boolean_false": "red",
    # Counters and differences
    "count_up": "green",
    "count_down": "red",
    "link": "blue underline",
    # Help screen
    "help_heading": "bright_cyan bold",
    "help_usage": "bright_white bold",
    "help_option": "bright_green",
    "help_metavar": "yellow",
    "help_placeholder": "bright_magenta",
    "help_command": "bright_white",
    "help_comment": "bright_black",
    "help_default": "bright_black",
    # Compact view
    "compact_view_timestamp": "bright_yellow",
}

# A block style paints a whole line and keeps the colours already inside it, so a value drawn in the
# block's own colour would disappear inside it and the two sets are kept disjoint. Warnings and signals are
# not on the block list: both were yellow, which is the playlist colour, so they mark their own opening
# words instead of painting the line and the values inside keep carrying the meaning
BLOCK_STYLE_PARTS = ("error", "email", "webhook", "info")
NAME_STYLE_PARTS = ("username", "id", "artist", "track", "album", "playlist", "link")

# COLOR_THEME key names used by older releases, still honoured so an existing config keeps working
_THEME_KEY_ALIASES = {"user_uri_id": "id"}

ANSI_RESET = "\033[0m"

# Mapping of style names to ANSI SGR codes
_STYLE_CODES = {
    "bold": "1",
    "dim": "2",
    "underline": "4",
    "blink": "5",
    "black": "30",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "blue": "34",
    "magenta": "35",
    "cyan": "36",
    "white": "37",
    "bright_black": "90",
    "bright_red": "91",
    "bright_green": "92",
    "bright_yellow": "93",
    "bright_blue": "94",
    "bright_magenta": "95",
    "bright_cyan": "96",
    "bright_white": "97",
}

# Output labels whose value is coloured with one theme style, longest label first so a prefix cannot win
_LABEL_STYLES = (
    (("Username:", "Spotify user:", "Display name:"), "username"),
    (("User URI ID:", "Spotify user ID:", "User URI:", "Target:"), "id"),
    (("Last played:", "Now playing:", "Last track:", "Track:"), "track"),
    (("Playlist:",), "playlist"),
    (("Context (Album):", "Album:"), "album"),
    (("Context (Artist):", "Artist:"), "artist"),
    (("Duration:",), "duration"),
)

# Pre-compiled regexes used for line-level colourisation
_FROM_TO_COUNT_RE = re.compile(r"(from\s+)(\d+)(\s+to\s+)(\d+)")
_DIFF_COUNT_UP_RE = re.compile(r"(\(\+\d+\))")
_DIFF_COUNT_DOWN_RE = re.compile(r"(\(-\d+\))")
# In prose the value is only tagged when it looks like an identifier, so ordinary sentences such as
# "the user becomes active" or "Spotify user to monitor" keep their next word plain
_USER_TAG_RE = re.compile(r"((?:Spotify user|for user|by user|of user|Monitoring(?:\s+Spotify)?\s+user))([\t ]+)((?!ID\b)(?=[\w.:-]*\d)[\w.:-]{4,})")

# A labelled "user" field names its value directly, so the report row "Last.fm user: john" and the
# key=value diagnostic field "user=john" tag any value
_USER_FIELD_RE = re.compile(r"(\buser)(:[\t ]+|=)((?!ID\b)[\w.:-]+)")

# A quoted value right after "user" is the monitored URI ID, the same value the "User URI ID:" row reports
_QUOTED_USER_ID_CONTEXT_RE = re.compile(r"\buser(?:\s+id)?\s+$", re.IGNORECASE)
_DURATION_RE = re.compile(r"~?\b[0-9]{1,20}[ \t]{1,20}(?:seconds?|minutes?|hours?|days?|weeks?|months?|years?)\b", re.IGNORECASE)
# The weekday in front of a date, taken from the abbreviations the running locale prints. A date is separated
# from its weekday by one space, so the wide gap of a padded listing column cannot pull the word before it,
# such as the last word of a line, into the date
_WEEKDAY_ABBR_PATTERN = "|".join(re.escape(day_abbr) for day_abbr in calendar.day_abbr)
_LONG_DATE_RE = re.compile(r"\b(?:(?:" + _WEEKDAY_ABBR_PATTERN + r")[\t ])?\d{1,2}\s+\w{3}(?:\s+\d{2,4})?[\s,]*\d{2}:\d{2}(:\d{2})?(\s*[AP]M)?\b", re.IGNORECASE)
_TIME_ONLY_RE = re.compile(r"(?<![\w:])(~?(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?(?:\s*[AP]M)?)(?![\w:])", re.IGNORECASE)
_SHORT_RANGE_DATE_RE = re.compile(r"\((?:" + _WEEKDAY_ABBR_PATTERN + r")[\t ]\d{1,2}\s+\w{3}\s+\d{2}:\d{2}(\s*[AP]M)?\s*-\s*\d{2}:\d{2}(\s*[AP]M)?\)", re.IGNORECASE)
_DATE_RANGE_RE = re.compile(r"\b(?:" + _WEEKDAY_ABBR_PATTERN + r")[\t ]\d{1,2}\s+\w{3}\s+\d{2}:\d{2}(\s*[AP]M)?\s*-\s*\d{2}:\d{2}(\s*[AP]M)?\b", re.IGNORECASE)
_HOUR_RANGE_RE = re.compile(r"\b\d{2}:\d{2}(\s*[AP]M)?\s*-\s*\d{2}:\d{2}(\s*[AP]M)?\b", re.IGNORECASE)
# Sentence punctuation, a closing bracket or a closing quote right after a link is not part of it
_URL_RE = re.compile(r"(https?://[^\s\]]+?)(?=[.,;:!?'\")>]*(?:[\s\]]|$))")
_PERCENTAGE_RE = re.compile(r"\(\d{1,3}%")
_BOOLEAN_TRUE_RE = re.compile(r"\bTrue\b|\bEnabled\b")
_BOOLEAN_FALSE_RE = re.compile(r"\bFalse\b|\bDisabled\b")
# The TLS row reports a word rather than a boolean, and its off state is the one setting that weakens
# a security property, so the state word is coloured like a boolean
_TLS_STATE_RE = re.compile(r"^(\* TLS verification:\s+)(On|Off)(.*)$")
_NOTIFICATION_SUMMARY_STATE_RE = re.compile(r"^(\* Notifications \((?:email|webhook)\):\s+)(On|Off)(.*)$")
# Startup summary rows whose label happens to contain a problem word. They report a configured setting, not a
# failure, so the whole-line error style must skip them and leave their value coloured like any other row
# Words that report a problem. The same word used as a key in a 'key=value' diagnostic detail names a setting
# such as 'timeout=15' or a counter such as 'failures=3', so it leaves its line unpainted
_ERROR_KEYWORD_RE = re.compile(r"\b(?:failures?|failed|forbidden|timeout|disappeared)\b(?!\s*=)")
# A backend fallback notice reports a recovery that worked, not the failure that made the tool switch over
_RECOVERY_NOTICE_RE = re.compile(r"\bswitched to\b")
# A debug trace line records what the tool tried, including attempts that fail and are then handled, so it keeps
# its own colours instead of being painted as the failure it reports
_DEBUG_LINE_RE = re.compile(r"^\[debug \d{2}:\d{2}:\d{2}\]")
# Doctor status markers, coloured with the same theme parts the reference tools use for them
_DOCTOR_MARK_RE = re.compile(r"^\[(PASS|WARN|FAIL|SKIP)\]")
_DOCTOR_MARK_STYLES = {"PASS": "boolean_true", "WARN": "warning", "FAIL": "error", "SKIP": "info"}
# Quoted names such as track, playlist and album titles. At least one word character is required so a run of
# ASCII art between two apostrophes is not read as a name. The closing quote has to be followed by whitespace,
# punctuation or the end of the line, so a name's own apostrophe does not end it early: "Don't Stop Me Now"
_QUOTED_CONTENT_RE = re.compile(r"(')([^\n]*?\w[^\n]*?)(')(?=[\s.,;:!?)\]]|$)")

# Quoted values shaped like a file name or a filesystem path stay plain, since a log or state destination is
# not content. Spotify names routinely contain slashes and dots, so only these two shapes are excluded
_QUOTED_FILE_LIKE_RE = re.compile(r"^[~.]?[\\/]|^[A-Za-z]:[\\/]|\.[A-Za-z0-9]{1,8}$")

# A quoted '<name>' inside a printed command is the placeholder the reader has to replace, not a track title
_QUOTED_PLACEHOLDER_RE = re.compile(r"^<[^<>]*>$")

# A quoted command-line option is an instruction to retype, not a name
_QUOTED_OPTION_RE = re.compile(r"^-")

# A quoted piece of a URL, such as the '?code=' or '&state=' a prompt points at. Only a leading '?' or '&' counts,
# so a name may end in a question mark and a title such as 'Peaches & Cream' is still a name
_QUOTED_URL_PART_RE = re.compile(r"^[?&]|://")

# Listing rows that name one playlist, for example "- 'Playlist name'"
_LIST_ITEM_NAME_RE = re.compile(r"^\s*-\s+'")
_PLAYBACK_STOPPED_RE = re.compile(r"\b(SKIPPED|PAUSED)\b")
_PLAYBACK_STARTED_RE = re.compile(r"\b(RESUMED|LOOP|PLAYING)\b")
_PLAYBACK_CHANGED_RE = re.compile(r"\b(CONT)\b")
_ACTIVE_WORD_RE = re.compile(r"\b(ACTIVE|PRIVATE MODE)\b")
_INACTIVE_WORD_RE = re.compile(r"\b(INACTIVE|OFFLINE)\b")

# The opening word of a warning and the name of a reported signal, marked instead of painting the line
_WARNING_LABEL_RE = re.compile(r"^\*+\s*(Warning:|Caution:)")
_SIGNAL_NAME_RE = re.compile(r"(?<=^\* Signal )(\w+)(?= received$)")


# Builds ANSI escape sequence from a style description string
def _build_ansi_sequence(style_str):
    if not isinstance(style_str, str) or not style_str:
        return ""
    parts = re.split(r"[+ ]+", style_str.strip().lower())
    codes = []
    for p in parts:
        code = _STYLE_CODES.get(p)
        if code:
            codes.append(code)
    if not codes:
        return ""
    return f"\033[{';'.join(codes)}m"


# Detects whether the given output stream likely supports ANSI colours
def _stream_supports_color(stream):
    if not hasattr(stream, "isatty") or not stream.isatty():
        return False
    if os.getenv("NO_COLOR"):
        return False
    # On Windows with colorama, skip TERM check since colorama handles ANSI translation
    # Windows Terminal and Command Prompt often don't set TERM, but colorama works fine
    if not (colorama_init and platform.system() == 'Windows'):
        term = os.getenv("TERM", "")
        if term.lower() in ("", "dumb", "unknown"):
            return False
    # If stdin is a pipe, we're likely being piped (e.g. via tee), so disable colors to avoid writing ANSI codes to files
    if hasattr(sys.stdin, "isatty") and not sys.stdin.isatty():
        return False
    return True


# Initializes colour handling based on config and terminal capabilities
def init_color_output(stream):
    global COLOR_ENABLED, _COLOR_STYLES

    # On Windows, initialize colorama before checking color support
    # This allows colorama to enable ANSI support, which may affect the isatty() check
    if colorama_init and platform.system() == 'Windows':
        try:
            colorama_init(autoreset=False)
        except Exception:
            pass

    COLOR_ENABLED = bool(globals().get("COLORED_OUTPUT", False)) and _stream_supports_color(stream)

    if not COLOR_ENABLED:
        _COLOR_STYLES = {}
        return

    user_theme = globals().get("COLOR_THEME") if isinstance(globals().get("COLOR_THEME"), dict) else {}
    theme = {**DEFAULT_COLOR_THEME, **(user_theme or {})}

    # A config written against an older key name still wins over the default, unless it also sets the current name
    for legacy_name, current_name in _THEME_KEY_ALIASES.items():
        if user_theme and legacy_name in user_theme and current_name not in user_theme:
            theme[current_name] = user_theme[legacy_name]

    styles = {}
    for name, style_str in theme.items():
        seq = _build_ansi_sequence(style_str)
        if seq:
            styles[name] = seq
    _COLOR_STYLES = styles


# Applies a configured colour style (by logical part name) to the given text
def colorize(part, text):
    if not COLOR_ENABLED:
        return text
    start = _COLOR_STYLES.get(part)
    if not start:
        return text
    return f"{start}{text}{ANSI_RESET}"


# Returns coloured representation of a textual Spotify activity status string
def colorize_status(status_text):
    status = (status_text or "").strip().lower()
    if status in ("active", "online", "available", "private mode", "yes"):
        key = "status_active"
    elif status in ("inactive", "no"):
        key = "status_inactive"
    elif status in ("offline", "invisible"):
        key = "status_offline"
    else:
        key = "status_other"
    return colorize(key, status_text)


# Splits a recognized output label from its value without applying a backtracking expression
def _split_output_label(value, labels):
    body = value.rstrip("\n")
    cursor = len(body) - len(body.lstrip())
    if body[cursor:cursor + 1] == "*":
        cursor += 1
        cursor += len(body[cursor:]) - len(body[cursor:].lstrip())
    for label in labels:
        if not body.startswith(label, cursor):
            continue
        value_start = cursor + len(label)
        value_start += len(body[value_start:]) - len(body[value_start:].lstrip())
        if value_start == cursor + len(label):
            return None
        return body[:value_start], body[value_start:]
    return None


# Helper to apply a block style while preserving internal highlights
def _apply_style_nested(line, style_name):
    start_style = _COLOR_STYLES.get(style_name)
    if not start_style:
        return line
    # Wrap the line in the style, but ensure internal resets (\033[0m), return to the style immediately instead of resetting to plain
    line = f"{start_style}{line}{ANSI_RESET}"
    line = line.replace(ANSI_RESET, f"{ANSI_RESET}{start_style}")
    # Fix double trailing reset
    if line.endswith(f"{ANSI_RESET}{start_style}"):
        line = line[:-len(start_style)]
    return line


# Applies one substitution only to the parts of a line that are not already inside a colour span, so a later
# rule cannot reclaim text an earlier rule has already coloured
def _sub_outside_color(pattern, replacement, line):
    if ANSI_RESET not in line:
        return pattern.sub(replacement, line)
    parts = []
    position = 0
    inside = False
    for match in SGR_SEQUENCE_RE.finditer(line):
        segment = line[position:match.start()]
        parts.append(segment if inside else pattern.sub(replacement, segment))
        parts.append(match.group(0))
        inside = match.group(0) != ANSI_RESET
        position = match.end()
    trailing = line[position:]
    parts.append(trailing if inside else pattern.sub(replacement, trailing))
    return "".join(parts)


# Colours one quoted name unless the quoted value is shaped like a file name or a path
def _colorize_quoted_name(match, style_name):
    name = match.group(2)
    if _QUOTED_FILE_LIKE_RE.search(name) or _QUOTED_PLACEHOLDER_RE.match(name) or _QUOTED_OPTION_RE.match(name) or _QUOTED_URL_PART_RE.search(name):
        return match.group(0)
    # What sits right before the quote decides the colour, so a target ID is not read as a track title
    if _QUOTED_USER_ID_CONTEXT_RE.search(match.string[:match.start()]):
        style_name = "id"
    return f"{match.group(1)}{colorize(style_name, name)}{match.group(3)}"


# Colors a count transition using decimal text comparison without unbounded integer conversion
def _colorize_count_change(match):
    before, after = ("".join(str(int(digit)) for digit in match.group(index)).lstrip("0") or "0" for index in (2, 4))
    style = "count_up" if (len(after), after) >= (len(before), before) else "count_down"
    return f"{match.group(1)}{colorize(style, match.group(2))}{match.group(3)}{colorize(style, match.group(4))}"


# Applies colour rules to a single output line
def _colorize_line(line):
    lowered = line.lower()
    # Read before any highlight is inserted, since the label column has to be measured on the plain text
    is_settings_row = is_startup_summary_row(line)

    # Notification summary rows carry their own On/Off state word
    notification_match = _NOTIFICATION_SUMMARY_STATE_RE.match(line)
    if notification_match:
        prefix, state, suffix = notification_match.groups()
        state_style = "boolean_true" if state == "On" else "boolean_false"
        return f"{prefix}{colorize(state_style, state)}{suffix}"

    # The TLS row reports its state as a word rather than as a boolean
    tls_match = _TLS_STATE_RE.match(line)
    if tls_match:
        prefix, state, suffix = tls_match.groups()
        state_style = "boolean_true" if state == "On" else "boolean_false"
        return f"{prefix}{colorize(state_style, state)}{suffix}"

    # Doctor status markers keep the rest of their line plain so long labels stay readable
    doctor_match = _DOCTOR_MARK_RE.match(line)
    if doctor_match:
        return colorize(_DOCTOR_MARK_STYLES[doctor_match.group(1)], doctor_match.group(0)) + line[doctor_match.end():]

    # Timestamp lines get a dimmed label and a coloured value
    labeled_value = _split_output_label(line, ("Timestamp:", "Liveness check, timestamp:"))
    if labeled_value:
        label, rest = labeled_value
        colored = f"{colorize('timestamp_label', label)}{colorize('timestamp_value', rest)}"
        return colored + ("\n" if line.endswith("\n") else "")

    # Any '<something> URL:' row is a link, checked before the label table so 'Album URL:' is not read as 'Album:'
    labeled_value = _split_output_label(line, ("URL:",))
    if labeled_value or " URL:" in line:
        line = _sub_outside_color(_URL_RE, lambda mo: colorize("link", mo.group(0)), line)
        return line

    # Status rows report the monitored friend's presence
    labeled_value = _split_output_label(line, ("STATUS:", "Status:"))
    if labeled_value:
        label, status = labeled_value
        colored = f"{label}{colorize_status(status)}"
        return colored + ("\n" if line.endswith("\n") else "")

    # Labelled Spotify metadata rows keep their label plain and colour only the value
    for labels, style_name in _LABEL_STYLES:
        labeled_value = _split_output_label(line, labels)
        if not labeled_value:
            continue
        label, rest = labeled_value
        colored = f"{label}{colorize(style_name, rest)}"
        return colored + ("\n" if line.endswith("\n") else "")

    # Highlight the Spotify user named inside a sentence
    line = _sub_outside_color(_USER_TAG_RE, lambda mo: f"{mo.group(1)}{mo.group(2)}{colorize('id', mo.group(3))}", line)
    line = _sub_outside_color(_USER_FIELD_RE, lambda mo: f"{mo.group(1)}{mo.group(2)}{colorize('id', mo.group(3))}", line)

    # Highlight counters and their differences
    line = _sub_outside_color(_FROM_TO_COUNT_RE, _colorize_count_change, line)
    line = _sub_outside_color(_DIFF_COUNT_UP_RE, lambda mo: colorize("count_up", mo.group(0)), line)
    line = _sub_outside_color(_DIFF_COUNT_DOWN_RE, lambda mo: colorize("count_down", mo.group(0)), line)

    # Highlight durations and listening percentages
    line = _sub_outside_color(_DURATION_RE, lambda mo: colorize("duration", mo.group(0)), line)
    line = _sub_outside_color(_PERCENTAGE_RE, lambda mo: f"({colorize('count_up', mo.group(0)[1:])}", line)

    # Highlight date ranges before single dates so a range is not split into two dates
    line = _sub_outside_color(_SHORT_RANGE_DATE_RE, lambda mo: colorize("date_range", mo.group(0)), line)
    line = _sub_outside_color(_DATE_RANGE_RE, lambda mo: colorize("date_range", mo.group(0)), line)
    line = _sub_outside_color(_HOUR_RANGE_RE, lambda mo: colorize("date_range", mo.group(0)), line)
    line = _sub_outside_color(_LONG_DATE_RE, lambda mo: colorize("date", mo.group(0)), line)
    line = _sub_outside_color(_TIME_ONLY_RE, lambda mo: colorize("date", mo.group(0)), line)

    # Highlight URLs / links
    line = _sub_outside_color(_URL_RE, lambda mo: colorize("link", mo.group(0)), line)

    # Highlight quoted names, taking the colour of what the line is about. A line that is only a quoted string
    # is a free-form description, so it stays plain instead of being read as a name
    if not line.lstrip().startswith("'"):
        if _LIST_ITEM_NAME_RE.match(line):
            quoted_style = "playlist"
        elif "username" in lowered:
            quoted_style = "username"
        elif "playlist" in lowered:
            quoted_style = "playlist"
        else:
            quoted_style = "track"
        line = _sub_outside_color(_QUOTED_CONTENT_RE, lambda mo: _colorize_quoted_name(mo, quoted_style), line)

    # Highlight boolean values
    line = _sub_outside_color(_BOOLEAN_TRUE_RE, lambda mo: colorize("boolean_true", mo.group(0)), line)
    line = _sub_outside_color(_BOOLEAN_FALSE_RE, lambda mo: colorize("boolean_false", mo.group(0)), line)

    # Mark the opening word of a warning and the name of a reported signal, rather than painting the whole line
    line = _sub_outside_color(_WARNING_LABEL_RE, lambda mo: mo.group(0)[:mo.start(1) - mo.start(0)] + colorize("warning", mo.group(1)), line)
    line = _sub_outside_color(_SIGNAL_NAME_RE, lambda mo: colorize("signal", mo.group(0)), line)

    # Highlight playback and presence keywords
    line = _sub_outside_color(_PLAYBACK_STOPPED_RE, lambda mo: colorize("status_inactive", mo.group(0)), line)
    line = _sub_outside_color(_PLAYBACK_STARTED_RE, lambda mo: colorize("status_active", mo.group(0)), line)
    line = _sub_outside_color(_PLAYBACK_CHANGED_RE, lambda mo: colorize("status_change", mo.group(0)), line)
    line = _sub_outside_color(_ACTIVE_WORD_RE, lambda mo: colorize("status_active", mo.group(0)), line)
    line = _sub_outside_color(_INACTIVE_WORD_RE, lambda mo: colorize("status_inactive", mo.group(0)), line)

    # A summary row reports a setting, so a value that happens to read like a log keyword must not paint the whole row
    if is_settings_row:
        return line

    # Block highlighting (activity headers, errors, warnings, signals)
    # Applied last so the internal colours above are preserved through the nesting logic
    is_recovery_notice = bool(_RECOVERY_NOTICE_RE.search(lowered))
    is_debug_line = bool(_DEBUG_LINE_RE.match(lowered))
    is_error = not is_recovery_notice and not is_debug_line and (
        bool(_ERROR_KEYWORD_RE.search(lowered)) or "critical:" in lowered or (
            "* error" in lowered and "[errors =" not in lowered
        )
    )
    is_info = "* info:" in lowered

    if lowered.startswith("to fix:"):
        line = _apply_style_nested(line, "info")
    elif is_error:
        line = _apply_style_nested(line, "error")
    elif "sending email" in lowered:
        line = _apply_style_nested(line, "email")
    elif "sending webhook" in lowered:
        line = _apply_style_nested(line, "webhook")
    elif is_info:
        line = _apply_style_nested(line, "info")

    return line


# Applies colourisation to multi-line text, preserving line breaks
def apply_color_to_text(text):
    if not COLOR_ENABLED or not isinstance(text, str):
        return text

    parts = []
    for chunk in text.splitlines(keepends=True):
        if chunk.endswith(("\n", "\r")):
            stripped = chunk.rstrip("\r\n")
            newline = chunk[len(stripped):]
            parts.append(_colorize_line(stripped) + newline)
        else:
            parts.append(_colorize_line(chunk))
    return "".join(parts)


# Colours every link in a line, for the screens printed before the output stream colouriser is installed
def colorize_links(text):
    return _sub_outside_color(_URL_RE, lambda mo: colorize("link", mo.group(0)), text)


# Colours one line of a fix block the way the output stream colours it, keeping its guide line a link
def colorize_fix_line(line):
    return colorize_links(line) if line.lstrip().startswith("Guide: ") else colorize("info", line)


# Returns the underlying terminal behind any number of sanitizing stream wrappers
def unwrap_terminal_stream(stream):
    while isinstance(stream, TerminalStream):
        stream = stream.terminal
    return stream


# Logger class to output messages to stdout and log file
class Logger(object):
    # Set by compact view so ordinary output reaches only the log file. A class attribute, so a Logger built without __init__ has it too
    screen_quiet = False

    def __init__(self, filename):
        # The early sanitizing stream is unwrapped so sanitizing and colouring happen exactly once.
        # Writing through it would colourise every line twice, and the second pass no longer sees the
        # label it already coloured, so it would recolour the value with the generic rules
        self.terminal = unwrap_terminal_stream(sys.stdout)
        self.logfile = open(filename, "a", buffering=1, encoding="utf-8")

    def write(self, message):
        message = sanitize_terminal_text(message)
        # Expand tabs for file output and strip colour codes so the log file stays plain text
        self.logfile.write(normalize_log_separators(ANSI_ESCAPE_RE.sub("", message).expandtabs(8)))
        if not self.screen_quiet:
            # Truncate before colouring so escape sequences never count toward the displayed width
            message = self._truncate_terminal(message)
            self.terminal.write(apply_color_to_text(message))
            self.terminal.flush()
        self.logfile.flush()

    def terminal_only(self, message):
        message = sanitize_terminal_text(message)
        message = self._truncate_terminal(message)
        self.terminal.write(apply_color_to_text(message))
        self.terminal.flush()

    def log_only(self, message):
        self.logfile.write(normalize_log_separators(ANSI_ESCAPE_RE.sub("", sanitize_terminal_text(message)).expandtabs(8)))
        self.logfile.flush()

    # Writes one line with its own colours to the log and to the terminal, even while the screen is quiet
    def write_styled_line(self, line):
        line = sanitize_terminal_text(line) + "\n"
        self.log_only(line)
        self.terminal.write(self._truncate_terminal(line))
        self.terminal.flush()

    def flush(self):
        self.terminal.flush()
        self.logfile.flush()

    # Limits the terminal line across separate writes while leaving the log complete
    def _truncate_terminal(self, message):
        # The limit is fixed once at startup, so with truncation off there is no column to keep track of
        if not TRUNCATE_CHARS:
            return message
        try:
            from wcwidth import wcwidth
        except ImportError:
            wcwidth = len
        column = getattr(self, "_terminal_column", 0)
        clipped = getattr(self, "_terminal_clipped", False)
        output = []
        position = 0
        while position < len(message):
            escape = ANSI_ESCAPE_RE.match(message, position)
            if escape:
                output.append(escape.group(0))
                position = escape.end()
                continue
            char = message[position]
            position += 1
            if char in ("\n", "\r"):
                output.append(char)
                column, clipped = 0, False
                continue
            width = 8 - column % 8 if char == "\t" else max(0, wcwidth(char))
            if char == "\t" and TRUNCATE_CHARS:
                width = min(width, max(0, TRUNCATE_CHARS - column))
            if TRUNCATE_CHARS and (clipped or column + width > TRUNCATE_CHARS):
                clipped = True
                continue
            output.append(" " * width if char == "\t" and TRUNCATE_CHARS else char)
            column += width
        self._terminal_column, self._terminal_clipped = column, clipped
        return "".join(output)


# Sanitizing stdout wrapper used before logging policy and one-shot mode resolution
class TerminalStream(object):
    # Set by compact view so ordinary output is dropped while file logging is disabled
    screen_quiet = False

    # Stores the wrapped terminal stream
    def __init__(self, stream):
        self.terminal = stream

    # Writes one sanitized and coloured message to the wrapped terminal
    def write(self, message):
        if self.screen_quiet:
            return
        self.terminal.write(apply_color_to_text(sanitize_terminal_text(message)))
        self.terminal.flush()

    # Writes one line that carries its own colours to the terminal, even while the screen is quiet
    def write_styled_line(self, line):
        self.terminal.write(sanitize_terminal_text(line) + "\n")
        self.terminal.flush()

    # Writes one message to the terminal while matching the Logger interface
    def terminal_only(self, message):
        self.write(message)

    # Discards log-only output while file logging is disabled
    def log_only(self, message):
        return

    # Flushes the wrapped terminal
    def flush(self):
        self.terminal.flush()

    # Forwards remaining stream attributes to the wrapped terminal
    def __getattr__(self, name):
        return getattr(self.terminal, name)


# Formats the time that opens every compact view line, e.g. "27 Sep, 21:04:33", with the month named so the order is unambiguous
def compact_view_timestamp(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%d %b, %H:%M:%S")


# Writes one line that carries its own colours to the screen and the log, even while compact view keeps ordinary output off the screen
def print_to_screen_and_log(line: str = "") -> None:
    if isinstance(sys.stdout, (Logger, TerminalStream)):
        sys.stdout.write_styled_line(line)
    else:
        print(line)


# Keeps ordinary output off the screen from now on, leaving it to the log file when logging is enabled
def enter_compact_view_screen_mode() -> None:
    if COMPACT_VIEW and isinstance(sys.stdout, (Logger, TerminalStream)):
        sys.stdout.screen_quiet = True


# Prints one compact view line after its timestamp
def print_compact_view_line(text: str, ts: Optional[float] = None) -> None:
    stamp = compact_view_timestamp(time.time() if ts is None else ts)
    text = re.sub(r"[\t\r\n\v\f\x85\u2028\u2029]+", " ", text)
    print_to_screen_and_log(f"{colorize('compact_view_timestamp', stamp + ':')} {text}")


# Returns one line of metadata text while accepting missing names
def _compact_view_text(value: Any) -> str:
    return " ".join(str(value or "").split())


# Builds the compact view song text, colouring the playlist here because the finished line cannot be parsed back reliably
def compact_view_song_text(minutes: int, track: Any, artist: Any, album: Any, playlist: str = "", playlist_suffix: str = "") -> str:
    text = f"[{minutes:02d}] {_compact_view_text(track)} - {_compact_view_text(artist)} ({_compact_view_text(album)})"
    if playlist:
        text += f" [{colorize('playlist', _compact_view_text(playlist))}]{playlist_suffix}"
    return text


# Opens a compact view session with a blank line and returns its start, which the [NN] minute counts use
def print_compact_view_active_banner() -> float:
    started_at = time.time()
    print_to_screen_and_log()
    print_compact_view_line(colorize("info", "*** Friend is Active..."), started_at)
    return started_at


# Closes a compact view session, the blank line reaching only the log
def print_compact_view_inactive_banner() -> None:
    print_compact_view_line(colorize("info", "*** Friend is Inactive..."))
    print()


# Reports an actionable diagnostic while its full report stays off the screen
def print_compact_view_failure(summary: str, label: str = "Error") -> None:
    detail = " (details in log)" if isinstance(sys.stdout, Logger) else ""
    print_compact_view_line(colorize("warning" if label == "Warning" else "error", f"*** {label}: {summary}{detail}"))


# Reports which part of monitoring recovered in one compact view line
def print_compact_view_recovery(lasted: int, component: str = "Monitoring") -> None:
    print_compact_view_line(colorize("info", f"*** {component} recovered after {display_time(max(1, lasted))}"))


# Help screen parts. argparse measures its column layout on the plain text, so the palette is applied to the
# finished help screen rather than to the pieces argparse assembles and the layout stays identical
_HELP_USAGE_LABEL = "usage:"
_HELP_HEADING_RE = re.compile(r"^\S.*:$")
# The character after the leading dashes excludes a dash itself, so the dash count and the name that follows
# cannot both claim the same character. Without that the repeated alternative backtracks exponentially
_HELP_OPTION_ROW_RE = re.compile(r"^( {2,})(-{1,2}[^\s,-][^\s,]*(?:, *-{1,2}[^\s,-][^\s,]*)*)(.*)$")
_HELP_POSITIONAL_ROW_RE = re.compile(r"^( {2,})([A-Z][A-Z0-9_]*)( {2,}.*)$")
_HELP_COLUMN_GAP_RE = re.compile(r" {2,}")
# A value placeholder is an upper-case metavar, a choice list or an angle-bracket name, including the
# colon-joined pair the OAuth credentials option takes
_HELP_METAVAR_RE = re.compile(r"\{[^}]*\}|<[^>]+>|\b[A-Z][A-Z0-9_]*(?::[A-Z][A-Z0-9_]*)*\b")
_HELP_OPTION_RE = re.compile(r"(?<![\w-])(--?[A-Za-z][\w-]*)")
_HELP_PLACEHOLDER_RE = re.compile(r"<[^>]+>")
_HELP_DEFAULT_RE = re.compile(r"\(default:[^)]*\)")


# Colours the links and the default notes inside one line of help prose
def _colorize_help_prose(line):
    line = _URL_RE.sub(lambda match: colorize("link", match.group(1)), line)
    return _HELP_DEFAULT_RE.sub(lambda match: colorize("help_default", match.group(0)), line)


# Colours the option names and the value placeholders of one usage line or option column
def _colorize_help_signature(text):
    text = _HELP_METAVAR_RE.sub(lambda match: colorize("help_metavar", match.group(0)), text)
    return _sub_outside_color(_HELP_OPTION_RE, lambda match: colorize("help_option", match.group(1)), text)


# Colours the usage block, the group headings and the option rows of the help screen
def _colorize_help_body(text):
    lines = []
    in_usage = False
    for line in text.split("\n"):
        if line.startswith(_HELP_USAGE_LABEL):
            in_usage = True
            lines.append(colorize("help_usage", _HELP_USAGE_LABEL) + _colorize_help_signature(line[len(_HELP_USAGE_LABEL):]))
            continue
        if in_usage:
            if line.strip():
                lines.append(_colorize_help_signature(line))
                continue
            in_usage = False
        if _HELP_HEADING_RE.match(line):
            lines.append(colorize("help_heading", line))
            continue
        option_row = _HELP_OPTION_ROW_RE.match(line)
        if option_row:
            indent, names, remainder = option_row.groups()
            gap = _HELP_COLUMN_GAP_RE.search(remainder)
            metavars, description = (remainder[:gap.start()], remainder[gap.start():]) if gap else (remainder, "")
            lines.append(indent + _colorize_help_signature(names + metavars) + _colorize_help_prose(description))
            continue
        positional_row = _HELP_POSITIONAL_ROW_RE.match(line)
        if positional_row:
            indent, name, description = positional_row.groups()
            lines.append(indent + colorize("help_metavar", name) + _colorize_help_prose(description))
            continue
        lines.append(_colorize_help_prose(line))
    return "\n".join(lines)


# Colours the examples of the help epilog: the task headings, the comments and the commands to run
def _colorize_help_epilog(text):
    lines = []
    for line in text.split("\n"):
        if _HELP_HEADING_RE.match(line):
            lines.append(colorize("help_heading", line))
            continue
        if not line.strip() or not line.startswith(" "):
            lines.append(_colorize_help_prose(line))
            continue
        if line.lstrip().startswith("#"):
            comment = _apply_style_nested(_colorize_help_prose(line), "help_comment")
            lines.append(comment)
            continue
        placeholders = _HELP_PLACEHOLDER_RE.sub(lambda match: colorize("help_placeholder", match.group(0)), line)
        command = _apply_style_nested(placeholders, "help_command")
        lines.append(command)
    return "\n".join(lines)


# Colours one finished help screen, leaving its column layout untouched
def colorize_help_text(text, epilog=None):
    if not COLOR_ENABLED or not isinstance(text, str) or not text:
        return text
    examples = (epilog or "").strip("\n")
    start = text.rfind(examples) if examples else -1
    if start == -1:
        return _colorize_help_body(text)
    return _colorize_help_body(text[:start]) + _colorize_help_epilog(text[start:])


# Parser that colours its own help screen and writes it past the output colouriser, which would otherwise
# repaint the finished help with the rules meant for monitoring output
class ColoredHelpParser(argparse.ArgumentParser):
    # Returns the help screen with the help palette already applied
    def format_help(self, formatter: Optional[argparse.HelpFormatter] = None) -> str:
        # From Python 3.15 print_help passes the formatter it built for the output stream
        if sys.version_info >= (3, 15):
            text = super().format_help(formatter)
        else:
            text = super().format_help()
        return colorize_help_text(text, self.epilog)

    # Writes one parser message straight to the terminal behind any colouring wrapper
    def _print_message(self, message, file=None) -> None:
        if not message:
            return
        stream = sys.stderr if file is None else file
        target = unwrap_terminal_stream(stream)
        target.write(sanitize_terminal_text(message))
        flush = getattr(target, "flush", None)
        if callable(flush):
            flush()


# Atomically creates the configured activity flag or disables the integration after a visible failure
def flag_file_create() -> bool:
    global FLAG_FILE
    if not FLAG_FILE:
        return True
    flag_path = Path(FLAG_FILE)
    temporary_path: Optional[Path] = None
    try:
        if flag_path.exists() and not flag_path.is_file():
            raise OSError(f"Destination is not a regular file: {flag_path}")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix=f".{flag_path.name}.", suffix=".tmp", dir=str(flag_path.parent), delete=False) as temporary_file:
            temporary_path = Path(temporary_file.name)
            temporary_file.write("This indicates active streaming by monitored user")
            temporary_file.flush()
            os.fsync(temporary_file.fileno())
        os.replace(temporary_path, flag_path)
        temporary_path = None
        return True
    except Exception as exc:
        failed_path = FLAG_FILE
        FLAG_FILE = ""
        print_recovery_error(exc, "file_write", detail=f"Activity flag integration was disabled after the file could not be created: {failed_path}")
        print(f"* Activity flag integration was disabled for: {failed_path}")
        return False
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


# Deletes the configured activity flag or disables the integration after a visible failure
def flag_file_delete() -> bool:
    global FLAG_FILE
    if not FLAG_FILE:
        return True
    try:
        flag_path = Path(FLAG_FILE)
        if flag_path.exists() and not flag_path.is_file():
            raise OSError(f"Destination is not a regular file: {flag_path}")
        if flag_path.exists():
            flag_path.unlink()
        return True
    except Exception as exc:
        failed_path = FLAG_FILE
        FLAG_FILE = ""
        print_recovery_error(exc, "file_write", detail=f"Activity flag integration was disabled after the stale file could not be deleted: {failed_path}")
        print(f"* Activity flag integration was disabled for: {failed_path}")
        return False


# Class used to generate timeout exceptions
class TimeoutException(Exception):
    pass


# Signal handler for SIGALRM when the operation times out
def timeout_handler(sig, frame):
    raise TimeoutException


# Starts a POSIX alarm without discarding an earlier enclosing deadline
def _start_timeout_alarm(timeout: float):
    if platform.system() == "Windows" or not hasattr(signal, "setitimer"):
        return None
    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_delay, previous_interval = signal.getitimer(signal.ITIMER_REAL)
    effective_timeout = min(float(timeout), previous_delay) if previous_delay > 0 else float(timeout)
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.setitimer(signal.ITIMER_REAL, effective_timeout)
    return previous_handler, previous_delay, previous_interval, time.monotonic()


# Restores the enclosing POSIX alarm with its elapsed time deducted
def _restore_timeout_alarm(alarm_state) -> None:
    if alarm_state is None:
        return
    previous_handler, previous_delay, previous_interval, started_at = alarm_state
    elapsed = max(0.0, time.monotonic() - started_at)
    signal.signal(signal.SIGALRM, previous_handler)
    if previous_delay > 0:
        signal.setitimer(signal.ITIMER_REAL, max(previous_delay - elapsed, 0.000001), previous_interval)
    else:
        signal.setitimer(signal.ITIMER_REAL, 0, previous_interval)


# Signal handler when user presses Ctrl+C
def signal_handler(sig, frame):
    sys.stdout = stdout_bck
    print('\n* You pressed Ctrl+C, tool is terminated.')
    if FLAG_FILE:
        flag_file_delete()
    sys.exit(0)


# Reads one answer with Python's default Ctrl+C behavior, so the prompt reports the outcome instead of the signal handler
def read_interactively(reader, *args, **kwargs):
    try:
        previous_handler = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, signal.default_int_handler)
    except (ValueError, OSError):
        # Handlers can only be replaced from the main thread, which is where every prompt runs
        return reader(*args, **kwargs)
    try:
        return reader(*args, **kwargs)
    finally:
        try:
            signal.signal(signal.SIGINT, previous_handler)
        except (ValueError, OSError):
            pass


# Reads one hidden value with debug output forced off, so the secret cannot reach the debug stream while it is handled
def read_secret_privately(hidden_prompt, prompt_text):
    global DEBUG_MODE
    previous_debug_mode = DEBUG_MODE
    DEBUG_MODE = False
    try:
        return read_interactively(hidden_prompt, prompt_text)
    finally:
        DEBUG_MODE = previous_debug_mode


# Silences the repeated certificate warning once verification is off, so the choice is reported by the summary and the doctor instead of on every request
def apply_tls_verification_setting():
    if not VERIFY_SSL:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# Returns the TLS context SMTP uses, unverified while VERIFY_SSL is off so email follows the same switch as every other connection
def smtp_ssl_context():
    context = ssl.create_default_context()
    if not VERIFY_SSL:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


# The last connectivity failure, so a quiet caller can classify it instead of the check printing it
LAST_CONNECTIVITY_ERROR = None


# Checks internet connectivity
def check_internet(url=None, timeout=None, verify=None, quiet=False):
    # Resolve at call time so config file and dotenv overrides take effect (these globals change after import)
    url = CHECK_INTERNET_URL if url is None else url
    timeout = CHECK_INTERNET_TIMEOUT if timeout is None else timeout
    verify = VERIFY_SSL if verify is None else verify
    try:
        debug_print("HTTP GET", url=url, context="connectivity check", timeout=timeout, verify_ssl=verify)
        _ = req.get(url, headers={'User-Agent': USER_AGENT}, timeout=timeout, verify=verify)
        debug_print("HTTP GET", url=url, outcome="OK")
        return True
    except req.RequestException as e:
        debug_print("HTTP GET", url=url, outcome="failed", error=f"{type(e).__name__}: {e}")
        global LAST_CONNECTIVITY_ERROR
        LAST_CONNECTIVITY_ERROR = e
        # Quiet callers render the failure themselves, which doctor needs so nothing lands on its progress line
        if not quiet:
            print_recovery_error(e, "connectivity")
        return False


# Clears the terminal screen
def clear_screen(enabled=True):
    if not enabled:
        return
    # Don't clear screen if stdout is redirected (not a TTY)
    if not hasattr(sys.stdout, "isatty") or not sys.stdout.isatty():
        return
    try:
        if platform.system() == 'Windows':
            os.system('cls')
        else:
            os.system('clear')
    except Exception:
        print("* Cannot clear the screen contents")


# Commands that print a one-shot result and exit, so the screen keeps whatever is already on it
KEEP_HISTORY_FLAGS = ("--import-browser-cookie", "--set-sp-dc", "--set-lastfm-credentials", "--set-smtp-password", "--set-webhook-url", "--authorize-scrobble-health", "--doctor", "--send-test-email", "--send-test-webhook", "--help", "-h")


# Returns True when the running command is a one-shot whose output has to stay scrollable
def keep_terminal_history() -> bool:
    return any(flag in sys.argv for flag in KEEP_HISTORY_FLAGS)


# Renders one diagnostic line as an operation followed by comma-separated key=value fields, dropping unset ones
def format_diagnostic_line(operation, fields):
    rendered = ", ".join(f"{key}={value}" for key, value in fields.items() if value is not None)
    return f"{operation}: {rendered}" if rendered else str(operation)


# Prints one timestamped sanitized operation only when debug mode is enabled
def debug_print(_operation, **fields):
    if DEBUG_MODE:
        message = format_diagnostic_line(_operation, fields)
        timestamp = datetime.now().strftime("%H:%M:%S")
        # Every message is redacted by sanitize_error_text, which CodeQL does not model as a sanitizer. The one
        # reported flow carries OAUTH_APP_VALIDATION_TRACK_URI, a public track URI that the password name
        # heuristic matches only because the constant is spelled with oauth

        # codeql[py/clear-text-logging-sensitive-data]
        print(f"[DEBUG {timestamp}] {sanitize_error_text(message)}")


# Redacts a secret value for diagnostic output
def mask_secret(value, prefix=4, suffix=2):
    if value is None:
        return None
    if not str(value):
        return ""
    return "<redacted>"


# Redacts secret-bearing request parameters before debug output
def sanitize_debug_params(params):
    if not isinstance(params, dict):
        return params
    redacted_keys = {"totp", "totpServer", "refresh_token", "access_token"}
    out = {}
    for k, v in params.items():
        if k in redacted_keys:
            out[k] = mask_secret(v)
        else:
            out[k] = v
    return out


# Redacts secret-bearing request headers before debug output
def sanitize_debug_headers(headers):
    if not isinstance(headers, dict):
        return headers
    sensitive = {"authorization", "cookie", "client-token"}
    out = {}
    for k, v in headers.items():
        if str(k).lower() in sensitive:
            out[k] = mask_secret(v)
        else:
            out[k] = v
    return out


# Converts absolute value of seconds to human readable format
def display_time(seconds, granularity=2):
    intervals = (
        ('years', 31556952),  # approximation
        ('months', 2629746),  # approximation
        ('weeks', 604800),    # 60 * 60 * 24 * 7
        ('days', 86400),      # 60 * 60 * 24
        ('hours', 3600),      # 60 * 60
        ('minutes', 60),
        ('seconds', 1),
    )
    result = []

    if seconds > 0:
        for name, count in intervals:
            value = seconds // count
            if value:
                seconds -= value * count
                if value == 1:
                    name = name.rstrip('s')
                result.append(f"{value} {name}")
        return ', '.join(result[:granularity])
    else:
        return '0 seconds'


# Calculates time span between two timestamps, accepts timestamp integers, floats and datetime objects
def calculate_timespan(timestamp1, timestamp2, show_weeks=True, show_hours=True, show_minutes=True, show_seconds=True, granularity=3, short=False):
    result = []
    intervals = ['years', 'months', 'weeks', 'days', 'hours', 'minutes', 'seconds']
    intervals_short = ['yrs', 'mths', 'wks', 'days', 'hrs', 'mins', 'secs']
    ts1 = timestamp1
    ts2 = timestamp2

    if short:
        intervals = intervals_short

    if type(timestamp1) is int:
        dt1 = datetime.fromtimestamp(int(ts1))
    elif type(timestamp1) is float:
        ts1 = int(round(ts1))
        dt1 = datetime.fromtimestamp(ts1)
    elif type(timestamp1) is datetime:
        dt1 = timestamp1
        ts1 = int(round(dt1.timestamp()))
    else:
        return ""

    if type(timestamp2) is int:
        dt2 = datetime.fromtimestamp(int(ts2))
    elif type(timestamp2) is float:
        ts2 = int(round(ts2))
        dt2 = datetime.fromtimestamp(ts2)
    elif type(timestamp2) is datetime:
        dt2 = timestamp2
        ts2 = int(round(dt2.timestamp()))
    else:
        return ""

    if ts1 >= ts2:
        ts_diff = ts1 - ts2
    else:
        ts_diff = ts2 - ts1
        dt1, dt2 = dt2, dt1

    if ts_diff > 0:
        date_diff = relativedelta.relativedelta(dt1, dt2)
        years = date_diff.years
        months = date_diff.months
        weeks = date_diff.weeks
        if not show_weeks:
            weeks = 0
        days = date_diff.days
        if weeks > 0:
            days = days - (weeks * 7)
        hours = date_diff.hours
        if (not show_hours and ts_diff > 86400):
            hours = 0
        minutes = date_diff.minutes
        if (not show_minutes and ts_diff > 3600):
            minutes = 0
        seconds = date_diff.seconds
        if (not show_seconds and ts_diff > 60):
            seconds = 0
        date_list = [years, months, weeks, days, hours, minutes, seconds]

        for index, interval in enumerate(date_list):
            if interval > 0:
                name = intervals[index]
                if interval == 1:
                    name = name.rstrip('s')
                result.append(f"{interval} {name}")
        return ', '.join(result[:granularity])
    else:
        return '0 seconds'


# Reports the first unusable email setting as a doctor detail and an action that names the same settings
def email_settings_problem() -> Optional[Tuple[str, str]]:
    fqdn_re = re.compile(r'(?=^.{4,253}$)(^((?!-)[a-zA-Z0-9-]{1,63}(?<!-)\.)+[a-zA-Z]{2,63}\.?$)')
    try:
        ipaddress.ip_address(str(SMTP_HOST))
    except ValueError:
        if not fqdn_re.search(str(SMTP_HOST)):
            return ("SMTP_HOST is not a valid IP address or hostname", "Correct SMTP_HOST or turn the email alerts off")

    try:
        port = int(SMTP_PORT)
        if not (1 <= port <= 65535):
            raise ValueError
    except (TypeError, ValueError):
        return ("SMTP_PORT is not a port number between 1 and 65535", "Correct SMTP_PORT or turn the email alerts off")

    sender = parseaddr(str(SENDER_EMAIL))[1]
    receiver = parseaddr(str(RECEIVER_EMAIL))[1]
    if sender != str(SENDER_EMAIL) or receiver != str(RECEIVER_EMAIL) or "@" not in sender or "@" not in receiver:
        return ("SENDER_EMAIL or RECEIVER_EMAIL is not an email address", "Correct SENDER_EMAIL and RECEIVER_EMAIL or turn the email alerts off")

    if not SMTP_USER or not isinstance(SMTP_USER, str) or SMTP_USER == "your_smtp_user" or not SMTP_PASSWORD or not isinstance(SMTP_PASSWORD, str) or SMTP_PASSWORD == "your_smtp_password":
        return ("SMTP_USER or SMTP_PASSWORD is empty or still set to its placeholder", "Set SMTP_USER and SMTP_PASSWORD or turn the email alerts off")
    return None


# Validates shared SMTP settings without opening a network connection
def validate_smtp_configuration() -> Optional[RecoveryAdvice]:
    problem = email_settings_problem()
    return classify_recovery_error(context="smtp_config", detail=problem[0]) if problem is not None else None


# Opens and authenticates one SMTP connection without sending an email
def smtp_connect_and_login(use_ssl, smtp_timeout=15):
    smtp_object = smtplib.SMTP(SMTP_HOST, int(SMTP_PORT), timeout=smtp_timeout)
    try:
        if use_ssl:
            smtp_object.starttls(context=smtp_ssl_context())
        smtp_login(smtp_object, SMTP_USER, SMTP_PASSWORD)
        return smtp_object
    except Exception:
        smtp_quit_quietly(smtp_object)
        raise


# Closes an SMTP session without changing the result of an accepted or failed message
def smtp_quit_quietly(smtp_object):
    if smtp_object is None:
        return
    try:
        smtp_object.quit()
    except Exception as quit_error:
        debug_print("SMTP quit", outcome="failed", error=f"{type(quit_error).__name__}: {quit_error}")
        try:
            smtp_object.close()
        except Exception as close_error:
            debug_print("SMTP close", outcome="failed", error=f"{type(close_error).__name__}: {close_error}")


# Sends email notification through the shared SMTP validation and login path
def send_email(subject, body, body_html, use_ssl, smtp_timeout=15, report_delivery=True):
    validation_error = validate_smtp_configuration()
    if validation_error is not None:
        print(render_recovery_error(RecoveryError(validation_error)))
        return 1

    if not subject or not isinstance(subject, str):
        print_recovery_error(context="smtp_config", detail="Email subject must be a nonempty string")
        return 1

    if not body and not body_html:
        print_recovery_error(context="smtp_config", detail="Email body and body_html cannot both be empty")
        return 1

    smtp_object = None
    try:
        smtp_object = smtp_connect_and_login(use_ssl, smtp_timeout)
        email_msg = MIMEMultipart('alternative')
        email_msg["From"] = SENDER_EMAIL
        email_msg["To"] = RECEIVER_EMAIL
        email_msg["Subject"] = str(Header(subject, 'utf-8'))

        if body:
            part1 = MIMEText(body, 'plain')
            part1 = MIMEText(body.encode('utf-8'), 'plain', _charset='utf-8')
            email_msg.attach(part1)

        if body_html:
            part2 = MIMEText(body_html, 'html')
            part2 = MIMEText(body_html.encode('utf-8'), 'html', _charset='utf-8')
            email_msg.attach(part2)

        smtp_object.sendmail(SENDER_EMAIL, RECEIVER_EMAIL, email_msg.as_string())
    except Exception as e:
        print_recovery_error(e, "smtp")
        return 1
    finally:
        smtp_quit_quietly(smtp_object)
    if report_delivery:
        verbose_delivery_print(f"Email sent to {RECEIVER_EMAIL}")
    return 0


# Returns whether a webhook URL is a complete private HTTPS link
def validate_webhook_url(url: Any = None) -> bool:
    selected_url = WEBHOOK_URL if url is None else url
    if not isinstance(selected_url, str) or not selected_url.strip():
        return False
    try:
        parsed = urlsplit(selected_url.strip())
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            return False
    except ValueError:
        return False
    return parsed.scheme.casefold() == "https" and bool(parsed.hostname) and not parsed.username and not parsed.password and bool(parsed.path.strip("/"))


# Converts a complete ntfy URL or valid ntfy.sh topic name into a complete HTTPS URL
def normalize_ntfy_topic_url(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    normalized = value.strip()
    if validate_webhook_url(normalized):
        return normalized
    if re.fullmatch(r"[-_A-Za-z0-9]{1,64}", normalized):
        return f"https://ntfy.sh/{normalized}"
    return ""


# Returns the normalized configured webhook provider or an empty string when unsupported
def normalized_webhook_provider(provider: Any = None) -> str:
    selected_provider = WEBHOOK_PROVIDER if provider is None else provider
    if not isinstance(selected_provider, str):
        return ""
    normalized = selected_provider.strip().casefold()
    return normalized if normalized in ("discord", "ntfy") else ""


# Returns the webhook provider name spelled the way its service brands it, for user-facing text
def webhook_provider_display_name(provider: Any = None) -> str:
    normalized = normalized_webhook_provider(provider)
    return {"discord": "Discord", "ntfy": "ntfy"}.get(normalized, normalized)


# Detects Discord and public ntfy webhook providers from distinctive URL shapes
def detect_webhook_provider(url: Any) -> str:
    if not validate_webhook_url(url):
        return ""
    try:
        parsed = urlsplit(str(url).strip())
    except ValueError:
        return ""
    hostname = parsed.hostname.casefold() if parsed.hostname else ""
    if hostname == "ntfy.sh":
        return "ntfy"
    discord_host = hostname in ("discord.com", "discordapp.com") or hostname.endswith(".discord.com") or hostname.endswith(".discordapp.com")
    discord_path = re.match(r"^/api(?:/v[0-9]+)?/webhooks/[0-9]+/[^/]+/?$", parsed.path) is not None
    return "discord" if discord_host and discord_path else ""


# Returns whether one configured webhook alert is enabled independently of email settings
def webhook_event_enabled(notification_type: str) -> bool:
    settings = {
        "active": WEBHOOK_ACTIVE_NOTIFICATION,
        "inactive": WEBHOOK_INACTIVE_NOTIFICATION,
        "track": WEBHOOK_TRACK_NOTIFICATION,
        "song": WEBHOOK_SONG_NOTIFICATION,
        "loop": WEBHOOK_SONG_ON_LOOP_NOTIFICATION,
        "error": WEBHOOK_ERROR_NOTIFICATION,
        "scrobble_health": WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION,
    }
    return bool(WEBHOOK_ENABLED and settings.get(notification_type, False))


# Parses a webhook rate-limit delay and caps untrusted server values to a short wait
def webhook_retry_after_seconds(response: Any) -> float:
    candidates: List[Any] = []
    headers = getattr(response, "headers", {}) or {}
    if hasattr(headers, "get"):
        candidates.append(headers.get("Retry-After"))
    try:
        payload = response.json()
    except Exception:
        payload = None
    if isinstance(payload, dict):
        candidates.append(payload.get("retry_after"))
    for candidate in candidates:
        if candidate is None or candidate == "":
            continue
        try:
            seconds = float(candidate)
        except (TypeError, ValueError):
            try:
                retry_at = parsedate_to_datetime(str(candidate))
                seconds = (retry_at - datetime.now(retry_at.tzinfo)).total_seconds()
            except Exception:
                continue
        return max(0.0, min(seconds, WEBHOOK_MAX_RETRY_AFTER_SECONDS))
    return WEBHOOK_FALLBACK_RETRY_SECONDS


# Applies configured placeholders recursively to a webhook template
def format_payload(template: Any, payload: dict) -> Any:
    if isinstance(template, dict):
        return {key: format_payload(value, payload) for key, value in template.items()}
    if isinstance(template, list):
        return [format_payload(value, payload) for value in template]
    if isinstance(template, tuple):
        return tuple(format_payload(value, payload) for value in template)
    if isinstance(template, str):
        if template == "{fields}":
            return payload.get("fields", [])
        if template == "{color}":
            return payload.get("color", 0x1DB954)
        try:
            return template.format(**payload)
        # A placeholder the payload cannot fill, such as {title[9]} or the positional {0}, is a setting
        # to correct rather than a delivery failure, so it names the template text that could not render
        except Exception as exc:
            raise ValueError(f"WEBHOOK_TEMPLATE cannot render '{template}': {type(exc).__name__}: {exc}. Use plain placeholders such as {{title}} and {{description}}") from exc
    return template


# Parses legacy and current Discord templates before validating their object shape
def render_discord_template(template, values):
    if isinstance(template, str):
        try:
            template = json.loads(template)
        except json.JSONDecodeError:
            try:
                # Legacy templates doubled JSON braces for str.format, while quoted values remain templates
                unescaped = re.sub(r'("(?:\\.|[^"\\])*")|(\{\{|\}\})', lambda match: match.group(1) if match.group(1) is not None else match.group(2)[0], template)
                template = json.loads(unescaped)
            except json.JSONDecodeError as exc:
                raise ValueError("WEBHOOK_TEMPLATE must be a dictionary or a JSON object string") from exc
    if not isinstance(template, dict):
        raise ValueError("WEBHOOK_TEMPLATE must be a dictionary or a JSON object string")
    return format_payload(template, values)


# Returns a configuration error for unsafe or unsupported webhook customization
def validate_webhook_customization(provider: Any = None) -> Optional[str]:
    selected_provider = normalized_webhook_provider(provider)
    if selected_provider == "discord":
        if not isinstance(WEBHOOK_USERNAME, str):
            return "WEBHOOK_USERNAME must be a string"
        if not isinstance(WEBHOOK_AVATAR_URL, str):
            return "WEBHOOK_AVATAR_URL must be a string"
        if WEBHOOK_AVATAR_URL.strip() and not validate_webhook_url(WEBHOOK_AVATAR_URL):
            return "WEBHOOK_AVATAR_URL must contain a complete HTTPS link without embedded credentials"
        if not isinstance(WEBHOOK_TEMPLATE, (dict, str)):
            return "WEBHOOK_TEMPLATE must be a dictionary or a JSON object string"
    if not isinstance(NTFY_SHORT, bool):
        return "NTFY_SHORT must be a boolean"
    if not isinstance(WEBHOOK_TRANSFORMS, (list, tuple)):
        return "WEBHOOK_TRANSFORMS must be a list or tuple"
    for index, transform in enumerate(WEBHOOK_TRANSFORMS):
        if not isinstance(transform, (list, tuple)) or len(transform) < 2 or not isinstance(transform[0], str) or not isinstance(transform[1], str):
            return f"WEBHOOK_TRANSFORMS entry {index + 1} must contain a field name and string method name"
        if transform[1].startswith("_") or not callable(getattr("", transform[1], None)):
            return f"WEBHOOK_TRANSFORMS entry {index + 1} uses an unsupported string method"
    if selected_provider == "discord":
        try:
            render_discord_template(WEBHOOK_TEMPLATE, {"title": "", "description": "", "username": "", "avatar_url": "", "image_url": "", "fields_str": "", "fields": [], "color": 0, "timestamp": "", "version": VERSION})
        # The rendering error names the placeholder to correct, which the shape message cannot
        except ValueError as exc:
            return str(exc)
        except TypeError:
            return "WEBHOOK_TEMPLATE must be a dictionary or a JSON object string"
    return None


# Applies configured string transformations to one webhook value mapping
def apply_webhook_transforms(payload: dict) -> dict:
    transformed = dict(payload)
    for index, transform in enumerate(WEBHOOK_TRANSFORMS):
        field = transform[0]
        method_name = transform[1]
        if field not in transformed or not isinstance(transformed[field], str):
            continue
        try:
            transformed[field] = getattr(transformed[field], method_name)(*transform[2:])
        except Exception as exc:
            raise ValueError(f"WEBHOOK_TRANSFORMS entry {index + 1} could not apply {field}.{method_name}") from exc
    return transformed


# Builds bounded placeholder values shared by webhook templates, headers and providers
def build_webhook_values(title: str, description: str, notification_type: str, image_url: str = "") -> dict:
    colors = {"active": 0x1DB954, "inactive": 0x747F8D, "track": 0x1DB954, "song": 0x3498DB, "loop": 0x9B59B6, "error": 0xE74C3C, "scrobble_health": 0xF39C12}
    safe_title = sanitize_error_text(title)[:WEBHOOK_EMBED_TITLE_LIMIT] or "Spotify Monitor"
    safe_description = sanitize_error_text(description)[:WEBHOOK_EMBED_DESCRIPTION_LIMIT]
    username = WEBHOOK_USERNAME.strip()[:80] if isinstance(WEBHOOK_USERNAME, str) else ""
    avatar_url = WEBHOOK_AVATAR_URL.strip() if isinstance(WEBHOOK_AVATAR_URL, str) else ""
    payload = {"title": safe_title, "description": safe_description, "version": VERSION, "image_url": str(image_url or ""), "fields": [], "fields_str": "", "color": colors.get(notification_type, 0x1DB954), "timestamp": datetime.now().astimezone().isoformat(), "username": username, "avatar_url": avatar_url}
    return apply_webhook_transforms(payload)


# Builds one customized Discord-format payload while keeping mentions disabled
def build_webhook_payload(title: str, description: str, notification_type: str, image_url: str = "", payload_values: Optional[dict] = None) -> Any:
    values = build_webhook_values(title, description, notification_type, image_url) if payload_values is None else payload_values
    try:
        payload = render_discord_template(WEBHOOK_TEMPLATE, values)
    # The named placeholder error is the one a user can act on, so it reaches the caller unchanged
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("WEBHOOK_TEMPLATE could not be formatted with the supported placeholders") from exc
    if not isinstance(payload, dict):
        raise ValueError("WEBHOOK_TEMPLATE must be a JSON object or a dictionary")
    if payload.get("username") == "":
        payload.pop("username")
    if payload.get("avatar_url") == "":
        payload.pop("avatar_url")
    payload["allowed_mentions"] = {"parse": []}
    return payload


# Truncates text to a UTF-8 byte limit without returning a partial character
def truncate_utf8_bytes(text: str, max_bytes: int, suffix: str = "") -> str:
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    encoded_suffix = suffix.encode("utf-8")
    if len(encoded_suffix) >= max_bytes:
        return encoded_suffix[:max_bytes].decode("utf-8", errors="ignore")
    return encoded[:max_bytes - len(encoded_suffix)].decode("utf-8", errors="ignore") + suffix


# Converts one HTML anchor to Discord markdown, leaving a self-labeled link bare so Discord turns it into a link itself
def anchor_to_discord_markdown(url: str, inner_html: str) -> str:
    target = unescape(str(url or "")).strip()
    # An image has no markdown equivalent in a Discord embed body, so its alt text stands in as the link label
    inner = re.sub(r"(?is)<img\s[^>]*?alt=[\"']([^\"']*)[\"'][^>]*>", r"\1", str(inner_html or ""))
    label = " ".join(unescape(re.sub(r"(?s)<[^>]+>", "", inner)).split())
    # Discord prints a masked link as plain text when its label repeats the destination, while a bare URL always links
    if not target or not label or label == target:
        return target or label
    return f"[{inner}]({target})"


# Converts one HTML email body to the Discord markdown subset, so a Discord alert reads like the email
def html_body_to_discord_markdown(body_html: str) -> str:
    text = re.sub(r"(?is)</?(?:html|head|body)\s*>", "", str(body_html or ""))
    text = re.sub(r"(?is)<a\s[^>]*?href=[\"']([^\"']*)[\"'][^>]*>(.*?)</a>", lambda m: anchor_to_discord_markdown(m.group(1), m.group(2)), text)
    text = re.sub(r"(?is)<b\s*>(.*?)</b\s*>", lambda m: f"**{m.group(1)}**" if m.group(1).strip() else m.group(1), text)
    text = re.sub(r"(?is)<i\s*>(.*?)</i\s*>", lambda m: f"*{m.group(1)}*" if m.group(1).strip() else m.group(1), text)
    text = re.sub(r"(?is)<br\s*/?>", "\n", text)
    # Anything still tag-shaped is layout the markdown body has no use for, such as a stray paragraph or list wrapper
    text = re.sub(r"(?s)<[^>]+>", "", text)
    return unescape(text).strip()


# Builds one bounded ntfy title and message pair
def build_ntfy_webhook_message(title: str, description: str) -> tuple[str, str]:
    safe_title = sanitize_error_text(title)[:WEBHOOK_EMBED_TITLE_LIMIT] or "Spotify Monitor"
    safe_message = truncate_utf8_bytes(sanitize_error_text(description), NTFY_MESSAGE_LIMIT_BYTES, NTFY_TRUNCATION_SUFFIX)
    return safe_title, safe_message


# Builds one compact ntfy playback body with an optional playlist name and suffix
def build_short_ntfy_body(track: str, artist: str, album: str, playlist: str = "", playlist_suffix: str = "") -> str:
    lines = [track, artist, album]
    if playlist:
        lines.append(f"[{playlist}{playlist_suffix}]")
    return "\n".join(lines)


# Builds one compact ntfy session title with a readable duration and song-count separator
def build_short_ntfy_session_subject(username: str, duration: str, listened_songs: int, inactive: bool = False) -> str:
    session_summary = f"{duration} & {listened_songs} songs"
    if inactive:
        return f"{username} is inactive (after {session_summary})"
    return f"{username} ({session_summary})"


# Formats the songs-played count with the session length, omitted while the session is still on its first track
def songs_played_text(listened_songs: int, track_started_at: float, session_started_at: float) -> str:
    if session_started_at > 0 and int(track_started_at) != int(session_started_at):
        return f"{listened_songs} ({calculate_timespan(int(track_started_at), int(session_started_at))})"
    return str(listened_songs)


# Formats a played-for text for HTML bodies with the time and any SKIPPED mark in bold
def format_played_for_html(played_for: str) -> str:
    time_text, separator, rest = played_for.partition(" (out of ")
    html = f"<b>{time_text}</b>{separator}{rest}" if separator else f"<b>{played_for}</b>"
    return html.replace(" - SKIPPED", " - <b>SKIPPED</b>")


# Returns a validation error for unsupported ntfy priority or tag values
def validate_ntfy_metadata(priority: Any, tags: Any) -> Optional[str]:
    if not isinstance(priority, int) or isinstance(priority, bool) or not 0 <= priority <= 5:
        return "ntfy priority must be 0 to omit it or an integer from 1 through 5"
    if not isinstance(tags, str):
        return "ntfy tags must be a comma-separated string"
    if "\r" in tags or "\n" in tags:
        return "ntfy tags must not contain line breaks"
    return None


# Returns a safe validation error for one custom webhook header mapping
def _validate_webhook_header_mapping(headers: Any) -> Optional[str]:
    if not isinstance(headers, dict):
        return "WEBHOOK_HEADERS must be a dictionary of string header names and values"
    normalized_names = set()
    for name, value in headers.items():
        if not isinstance(name, str) or not re.fullmatch(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+", name):
            return "WEBHOOK_HEADERS contains an invalid HTTP header name"
        normalized_name = name.casefold()
        if normalized_name in normalized_names:
            return "WEBHOOK_HEADERS contains duplicate case-insensitive header names"
        normalized_names.add(normalized_name)
        if not isinstance(value, str):
            return f"WEBHOOK_HEADERS value for {name} must be a string"
        if "\r" in value or "\n" in value:
            return f"WEBHOOK_HEADERS value for {name} must not contain line breaks"
    return None


# Returns a safe configuration error for custom webhook headers or ntfy access tokens
def validate_webhook_headers(provider: Any = None) -> Optional[str]:
    selected_provider = normalized_webhook_provider(provider)
    header_error = _validate_webhook_header_mapping(WEBHOOK_HEADERS)
    if header_error is not None:
        return header_error
    if selected_provider == "ntfy":
        if not isinstance(NTFY_ACCESS_TOKEN, str):
            return "NTFY_ACCESS_TOKEN must be a string"
        token = NTFY_ACCESS_TOKEN.strip()
        if "\r" in token or "\n" in token:
            return "NTFY_ACCESS_TOKEN must not contain line breaks"
        if token.casefold().startswith(("bearer ", "basic ")):
            return "NTFY_ACCESS_TOKEN must contain only the access token without an Authorization scheme"
    return None


# Returns one text value as a base64 RFC 2047 UTF-8 encoded word
def rfc2047_encoded_word(text: str) -> str:
    return "=?UTF-8?B?" + base64.b64encode(text.encode("utf-8")).decode("ascii") + "?="


# Encodes one HTTP header value as an RFC 2047 UTF-8 word when it contains non-ASCII text
def encode_non_ascii_header_value(value: str) -> str:
    text = str(value)
    # HTTP clients send header values as Latin-1 or ASCII, which cannot carry emoji or most non-Latin letters
    return text if text.isascii() else rfc2047_encoded_word(text)


# Builds provider-specific headers while formatting placeholders and applying private ntfy authentication
def build_webhook_headers(provider: str, payload: dict) -> dict:
    validation_error = validate_webhook_headers(provider)
    if validation_error is not None:
        raise ValueError(validation_error)
    try:
        formatted_headers = format_payload(WEBHOOK_HEADERS, payload)
    except Exception as exc:
        raise ValueError("WEBHOOK_HEADERS could not be formatted with the supported placeholders") from exc
    formatted_error = _validate_webhook_header_mapping(formatted_headers)
    if formatted_error is not None:
        raise ValueError(formatted_error)
    headers = dict(cast(dict[str, str], formatted_headers))
    if not any(name.casefold() == "user-agent" for name in headers):
        headers["User-Agent"] = f"SpotifyMonitor/{VERSION}"
    if provider == "ntfy":
        headers = {name: value for name, value in headers.items() if name.casefold() != "content-type"}
        headers["Content-Type"] = "text/plain; charset=utf-8"
        token = NTFY_ACCESS_TOKEN.strip()
        if token:
            headers = {name: value for name, value in headers.items() if name.casefold() != "authorization"}
            headers["Authorization"] = f"Bearer {token}"
    # Placeholders can expand to emoji or letters a raw header cannot carry. ASCII values stay as written,
    # so a value already encoded as RFC 2047, as ntfy documents for emoji tags, is not encoded a second time
    return {name: encode_non_ascii_header_value(value) for name, value in headers.items()}


# Returns whether one image URL is a complete HTTPS URL on a Spotify CDN host
def spotify_image_url_is_allowed(image_url: str) -> bool:
    try:
        parsed_url = urlsplit(image_url)
    except ValueError:
        return False
    hostname = parsed_url.hostname.casefold() if parsed_url.hostname else ""
    return parsed_url.scheme.casefold() == "https" and any(hostname == suffix or hostname.endswith(f".{suffix}") for suffix in NTFY_IMAGE_ALLOWED_HOST_SUFFIXES)


# Builds one bounded in-memory JPEG for an ntfy attachment
def build_ntfy_image(image_url: str = "") -> Optional[bytes]:
    if not NTFY_IMAGES or not image_url or not NOTIFICATION_IMAGES_AVAILABLE:
        return None
    try:
        if not spotify_image_url_is_allowed(image_url):
            raise ValueError("ntfy image URL must use a Spotify HTTPS CDN host")
        debug_print("NTFY image download", url=image_url)
        response = WEBHOOK_SESSION.get(image_url, headers={"User-Agent": f"SpotifyMonitor/{VERSION}"}, timeout=WEBHOOK_TIMEOUT_SECONDS, verify=VERIFY_SSL, stream=True, allow_redirects=False)
        with response:
            response.raise_for_status()
            content_type = str((response.headers or {}).get("Content-Type", "")).split(";", 1)[0].strip().casefold()
            if content_type and not content_type.startswith("image/"):
                raise ValueError(f"ntfy image response has unsupported content type {content_type}")
            content_length = (response.headers or {}).get("Content-Length")
            if content_length is not None and int(content_length) > NTFY_IMAGE_DOWNLOAD_LIMIT_BYTES:
                raise ValueError(f"ntfy image exceeds {NTFY_IMAGE_DOWNLOAD_LIMIT_BYTES} bytes")
            image_bytes = bytearray()
            for chunk in response.iter_content(chunk_size=NTFY_IMAGE_DOWNLOAD_CHUNK_BYTES):
                if not chunk:
                    continue
                image_bytes.extend(chunk)
                if len(image_bytes) > NTFY_IMAGE_DOWNLOAD_LIMIT_BYTES:
                    raise ValueError(f"ntfy image exceeds {NTFY_IMAGE_DOWNLOAD_LIMIT_BYTES} bytes")
        if not image_bytes:
            raise ValueError("ntfy image response was empty")
        with PILImage.open(BytesIO(bytes(image_bytes))) as original_img:
            if original_img.width * original_img.height > NTFY_IMAGE_PIXEL_LIMIT:
                raise ValueError(f"ntfy image exceeds {NTFY_IMAGE_PIXEL_LIMIT} pixels")
            original_img.load()
            debug_print("NTFY image", stage="original", dimensions=original_img.size)
            resized_img = original_img.convert("RGB")
        try:
            resized_img.thumbnail((160, 160), PILImage.Resampling.LANCZOS)
            debug_print("NTFY image", stage="resized", dimensions=resized_img.size)
            canvas = PILImage.new("RGB", (400, 160), (27, 32, 35))
            try:
                paste_x = (canvas.size[0] - resized_img.size[0]) // 2
                paste_y = (canvas.size[1] - resized_img.size[1]) // 2
                canvas.paste(resized_img, (paste_x, paste_y))
                output = BytesIO()
                canvas.save(output, format="JPEG", quality=85, optimize=True)
                return output.getvalue()
            finally:
                canvas.close()
        finally:
            resized_img.close()
    except Exception as error:
        debug_print("NTFY image generation failed, sending text only", outcome="failed", error=f"{type(error).__name__}: {error}")
        return None


# Sends one webhook request with the destination, deadline, TLS verification and redirect policy every delivery shares
def post_webhook_request(destination=None, **request_kwargs: Any) -> Any:
    destination = str(WEBHOOK_URL if destination is None else destination).strip()
    if not validate_webhook_url(destination):
        raise req.exceptions.InvalidURL("WEBHOOK_URL must contain a complete HTTPS link")
    return WEBHOOK_SESSION.post(destination, timeout=WEBHOOK_TIMEOUT_SECONDS, verify=VERIFY_SSL, allow_redirects=False, **request_kwargs)


_DELIVERY_SECRET_VALUES: contextvars.ContextVar[tuple] = contextvars.ContextVar("delivery_secret_values", default=())


# Keeps in-flight credentials available to error redaction across settings reloads
def _retain_webhook_secrets(deliver):
    @functools.wraps(deliver)
    # Restores the previous redaction scope after this delivery finishes
    def retained(*args, **kwargs):
        settings = globals().copy()
        values = [settings.get(name) for name in SECRET_KEYS]
        headers = settings.get("WEBHOOK_HEADERS")
        if isinstance(headers, dict):
            for name, value in headers.items():
                if isinstance(name, str) and name.casefold() == "authorization" and isinstance(value, str):
                    values.append(value)
                    parts = value.split(None, 1)
                    if len(parts) == 2 and parts[0].casefold() in ("bearer", "basic"):
                        values.append(parts[1])
        secrets = tuple(value for value in values if isinstance(value, str) and value and not value.startswith("your_"))
        token = _DELIVERY_SECRET_VALUES.set(_DELIVERY_SECRET_VALUES.get() + secrets)
        try:
            return deliver(*args, **kwargs)
        finally:
            _DELIVERY_SECRET_VALUES.reset(token)
    return retained


@_retain_webhook_secrets
# Sends one webhook through an isolated bounded retry path that never uses Spotify retries
def send_webhook(title: str, description: str, notification_type: str = "song", force: bool = False, sleeper: Optional[Callable[[float], None]] = None, image_url: str = "", ntfy_priority: int = 0, ntfy_tags: str = "", report_delivery: bool = True, discord_description: str = "") -> int:
    if not force and not webhook_event_enabled(notification_type):
        return 1
    destination = str(WEBHOOK_URL or "").strip()
    if not validate_webhook_url(destination):
        print_recovery_error(context="webhook_config", detail="WEBHOOK_URL must contain a complete HTTPS link")
        return 1
    provider = normalized_webhook_provider()
    if not provider:
        print_recovery_error(context="webhook_config", detail="WEBHOOK_PROVIDER must be discord or ntfy")
        return 1
    metadata_error = validate_ntfy_metadata(ntfy_priority, ntfy_tags) if provider == "ntfy" else None
    if metadata_error is not None:
        print_recovery_error(context="webhook_config", detail=metadata_error)
        return 1
    customization_error = validate_webhook_customization(provider)
    if customization_error is not None:
        print_recovery_error(context="webhook_config", detail=customization_error)
        return 1
    header_error = validate_webhook_headers(provider)
    if header_error is not None:
        print_recovery_error(context="webhook_config", detail=header_error)
        return 1
    # Discord renders markdown, so it gets the email's formatting while ntfy keeps the plain body it can display
    effective_description = discord_description if provider == "discord" and discord_description else description
    try:
        webhook_values = build_webhook_values(title, effective_description, notification_type, image_url)
        request_headers = build_webhook_headers(provider, webhook_values)
        discord_payload = build_webhook_payload(title, effective_description, notification_type, image_url, webhook_values) if provider == "discord" else None
    except ValueError as exc:
        print_recovery_error(context="webhook_config", detail=str(exc))
        return 1
    sleep_func = time.sleep if sleeper is None else sleeper
    ntfy_title, ntfy_message = build_ntfy_webhook_message(str(webhook_values["title"]), str(webhook_values["description"])) if provider == "ntfy" else ("", "")
    ntfy_image = build_ntfy_image(image_url) if provider == "ntfy" and NTFY_IMAGES and image_url else None
    use_ntfy_image = ntfy_image is not None
    ntfy_params: dict[str, Union[str, int]] = {"title": ntfy_title}
    if provider == "ntfy" and ntfy_priority:
        ntfy_params["priority"] = ntfy_priority
    if provider == "ntfy" and ntfy_tags.strip():
        ntfy_params["tags"] = ntfy_tags.strip()
    last_error: Any = None
    if destination != str(WEBHOOK_URL or "").strip():
        print_recovery_error(context="webhook_config", detail="Webhook settings changed while preparing the delivery. Retry the notification with the current settings")
        return 1
    for attempt in range(WEBHOOK_MAX_ATTEMPTS):
        try:
            if provider == "ntfy":
                if use_ntfy_image:
                    image_params = dict(ntfy_params)
                    image_params["message"] = ntfy_message
                    response = post_webhook_request(destination=destination, data=ntfy_image, params=image_params, headers={**request_headers, "Content-Type": "image/jpeg", "X-Filename": NTFY_IMAGE_FILENAME})
                else:
                    response = post_webhook_request(destination=destination, data=ntfy_message.encode("utf-8"), params=ntfy_params, headers=request_headers)
            else:
                response = post_webhook_request(destination=destination, json=discord_payload, headers=request_headers)
            if 200 <= response.status_code <= 299:
                if report_delivery:
                    verbose_delivery_print(f"Webhook sent through {webhook_provider_display_name(provider)}")
                return 0
            last_error = response
            retryable = response.status_code == 429 or 500 <= response.status_code <= 599
            if use_ntfy_image and attempt < WEBHOOK_MAX_ATTEMPTS - 1:
                use_ntfy_image = False
                delay = webhook_retry_after_seconds(response) if response.status_code == 429 else WEBHOOK_FALLBACK_RETRY_SECONDS if response.status_code >= 500 else 0.0
                debug_print("NTFY attachment", status=response.status_code, outcome="failed", fallback="text-only alert")
                if delay:
                    sleep_func(delay)
                continue
            if not retryable or attempt == WEBHOOK_MAX_ATTEMPTS - 1:
                detail = f"HTTP {response.status_code}: {sanitize_error_text(getattr(response, 'text', ''))[:200]}"
                print_recovery_error(response, "webhook", detail=detail)
                return 1
            delay = webhook_retry_after_seconds(response) if response.status_code == 429 else WEBHOOK_FALLBACK_RETRY_SECONDS
            debug_print("Webhook delivery", status=response.status_code, retry_in=f"{delay:g}s")
            sleep_func(delay)
        except req.RequestException as exc:
            last_error = exc
            if use_ntfy_image and attempt < WEBHOOK_MAX_ATTEMPTS - 1:
                use_ntfy_image = False
                debug_print("NTFY attachment", outcome="failed", fallback="text-only alert", error=sanitize_error_text(exc))
                sleep_func(WEBHOOK_FALLBACK_RETRY_SECONDS)
                continue
            if attempt == WEBHOOK_MAX_ATTEMPTS - 1:
                print_recovery_error(exc, "webhook")
                return 1
            debug_print("Webhook delivery", outcome="failed", retry_in=f"{WEBHOOK_FALLBACK_RETRY_SECONDS:g}s", error=sanitize_error_text(exc))
            sleep_func(WEBHOOK_FALLBACK_RETRY_SECONDS)
    print_recovery_error(last_error, "webhook")
    return 1


# Sends one alert through the enabled email and webhook channels
def send_notification_channels(notification_type: str, subject: str, body: str, body_html: str = "", email_enabled: bool = False, webhook_enabled: Optional[bool] = None, image_url: str = "", subject_short: str = "", body_short: str = "", ntfy_priority: int = 0, ntfy_tags: str = "", retain_failures: bool = True, webhook_body: str = "", webhook_body_html: str = "") -> tuple[bool, bool]:
    email_selected = bool(email_enabled and email_settings_problem() is None)
    webhook_requested = webhook_event_enabled(notification_type) if webhook_enabled is None else bool(webhook_enabled)
    webhook_selected = bool(webhook_requested and WEBHOOK_ENABLED and webhook_settings_problem() is None)
    email_succeeded = False
    webhook_succeeded = False
    if email_selected:
        print(f"Sending email notification to {RECEIVER_EMAIL}")
        email_succeeded = send_email(subject, body, body_html, SMTP_SSL) == 0
    if webhook_selected:
        print(f"Sending webhook notification via {webhook_provider_display_name()}")
        use_short_content = NTFY_SHORT is True and normalized_webhook_provider() == "ntfy"
        webhook_subject = (subject_short or subject) if use_short_content else subject
        # A webhook body of its own leaves out what only the email carries, such as the timestamp the service adds itself
        webhook_text = (body_short or webhook_body or body) if use_short_content else (webhook_body or body)
        webhook_succeeded = send_webhook(webhook_subject, webhook_text, notification_type, force=True, image_url=image_url, ntfy_priority=ntfy_priority, ntfy_tags=ntfy_tags, discord_description=html_body_to_discord_markdown(webhook_body_html or body_html)) == 0
    if retain_failures and notification_type in ("active", "inactive") and ((email_selected and not email_succeeded) or (webhook_selected and not webhook_succeeded)):
        pending = {"notification_type": notification_type, "subject": subject, "body": body, "body_html": body_html, "email_enabled": email_selected and not email_succeeded, "webhook_enabled": webhook_selected and not webhook_succeeded, "image_url": image_url, "subject_short": subject_short, "body_short": body_short, "ntfy_priority": ntfy_priority, "ntfy_tags": ntfy_tags}
        if not any(item["notification_type"] == notification_type and item["subject"] == subject for item in PENDING_ACTIVITY_NOTIFICATIONS):
            if len(PENDING_ACTIVITY_NOTIFICATIONS) >= 10:
                PENDING_ACTIVITY_NOTIFICATIONS.pop(0)
            PENDING_ACTIVITY_NOTIFICATIONS.append(pending)
    return email_succeeded, webhook_succeeded


# Retries retained activity transitions once per monitoring check until each channel succeeds
def retry_pending_activity_notifications() -> None:
    pending_notifications = list(PENDING_ACTIVITY_NOTIFICATIONS)
    PENDING_ACTIVITY_NOTIFICATIONS.clear()
    for pending in pending_notifications:
        email_ready = bool(pending["email_enabled"] and email_settings_problem() is None)
        webhook_ready = bool(pending["webhook_enabled"] and WEBHOOK_ENABLED and webhook_settings_problem() is None)
        if not (email_ready or webhook_ready):
            PENDING_ACTIVITY_NOTIFICATIONS.append(pending)
            continue
        print(f"Retrying pending {pending['notification_type']} notification")
        email_succeeded, webhook_succeeded = send_notification_channels(pending["notification_type"], pending["subject"], pending["body"], pending["body_html"], email_ready, webhook_ready, image_url=pending["image_url"], subject_short=pending["subject_short"], body_short=pending["body_short"], ntfy_priority=pending["ntfy_priority"], ntfy_tags=pending["ntfy_tags"], retain_failures=False)
        pending["email_enabled"] = pending["email_enabled"] and not email_succeeded
        pending["webhook_enabled"] = pending["webhook_enabled"] and not webhook_succeeded
        if pending["email_enabled"] or pending["webhook_enabled"]:
            PENDING_ACTIVITY_NOTIFICATIONS.append(pending)


# Initializes the CSV file
def init_csv_file(csv_file_name):
    try:
        if not os.path.isfile(csv_file_name) or os.path.getsize(csv_file_name) == 0:
            with open(csv_file_name, 'a', newline='', buffering=1, encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=csvfieldnames, quoting=csv.QUOTE_NONNUMERIC)
                writer.writeheader()
    except Exception as e:
        raise RuntimeError(f"Could not initialize CSV file '{csv_file_name}': {e}")


# Writes CSV entry
def write_csv_entry(csv_file_name, timestamp, artist, track, playlist, album, last_activity_ts):
    try:

        with open(csv_file_name, 'a', newline='', buffering=1, encoding="utf-8") as csv_file:
            csvwriter = csv.DictWriter(csv_file, fieldnames=csvfieldnames, quoting=csv.QUOTE_NONNUMERIC)
            csvwriter.writerow({'Date': timestamp, 'Artist': artist, 'Track': track, 'Playlist': playlist, 'Album': album, 'Last activity': last_activity_ts})

    except Exception as e:
        raise RuntimeError(f"Failed to write to CSV file '{csv_file_name}': {e}")


# Returns the current date/time in human readable format; eg. Sun 21 Apr 2024, 15:08:45
def get_cur_ts(ts_str=""):
    return (f'{ts_str}{calendar.day_abbr[(datetime.fromtimestamp(int(time.time()))).weekday()]} {datetime.fromtimestamp(int(time.time())).strftime("%d %b %Y, %H:%M:%S")}')


# Prints the current date/time in human readable format with separator; eg. Sun 21 Apr 2024, 15:08:45
def print_cur_ts(ts_str=""):
    global REPORTS_PRINTED
    REPORTS_PRINTED += 1
    print(get_cur_ts(str(ts_str)))
    print("─" * HORIZONTAL_LINE)


# Returns the timestamp/datetime object in human readable format (long version); eg. Sun 21 Apr 2024, 15:08:45
def get_date_from_ts(ts):
    if type(ts) is datetime:
        ts_new = int(round(ts.timestamp()))
    elif type(ts) is int:
        ts_new = ts
    elif type(ts) is float:
        ts_new = int(round(ts))
    else:
        return ""

    return (f'{calendar.day_abbr[(datetime.fromtimestamp(ts_new)).weekday()]} {datetime.fromtimestamp(ts_new).strftime("%d %b %Y, %H:%M:%S")}')


# Prints one sanitized operational event only when verbose mode is enabled
def verbose_print(message: Any) -> None:
    if VERBOSE_MODE:
        print(f"* {sanitize_error_text(message)}")


# Prints one delivery confirmation in verbose mode unless DELIVERY_CONFIRMATIONS turns them off
def verbose_delivery_print(message: Any) -> None:
    if DELIVERY_CONFIRMATIONS:
        verbose_print(message)


# Prints verbose-only notices as one block, so a standalone line is not left without the timestamp trailer
def verbose_notice(*messages):
    if not VERBOSE_MODE or not messages:
        return
    for message in messages:
        verbose_print(message)
    # Before monitoring starts the notice belongs to the startup screen, which the monitoring header closes
    if MONITORING_ACTIVE:
        print_cur_ts("Timestamp:\t\t\t")


# Marks the point where output stops being the startup screen, so later notices close their own block
def mark_monitoring_started():
    global MONITORING_ACTIVE
    MONITORING_ACTIVE = True


# Logs the start of one monitoring poll only when debug mode is enabled
def debug_monitor_check_start(check_number: int, user: str, started_at: Optional[datetime] = None) -> datetime:
    check_started_at = started_at or datetime.now()
    debug_print("Starting check", check=f"#{check_number}", user=user)
    return check_started_at


# Logs one completed poll plus its last and next timing details in debug mode
def debug_monitor_check_timing(check_number: int, user: str, started_at: datetime, sleep_time: int, completed_at: Optional[datetime] = None) -> None:
    if not DEBUG_MODE:
        return
    check_completed_at = completed_at or datetime.now()
    next_check = check_completed_at + timedelta(seconds=sleep_time)
    debug_print("Completed check", check=f"#{check_number}", user=user, outcome="OK", last=get_date_from_ts(started_at), next=get_date_from_ts(next_check), interval=display_time(sleep_time))


# Logs the exact time of a scheduled target visibility retry in debug mode
def debug_monitor_wait_timing(user: str, sleep_time: int, reason: str, current_time: Optional[datetime] = None) -> None:
    if not DEBUG_MODE:
        return
    now = current_time or datetime.now()
    next_check = now + timedelta(seconds=sleep_time)
    debug_print("Next visibility check", user=user, next=get_date_from_ts(next_check), interval=display_time(sleep_time), reason=reason)


# Returns the timestamp/datetime object in human readable format (short version); eg.
# Sun 21 Apr 15:08
# Sun 21 Apr 24, 15:08 (if show_year == True and current year is different)
# Sun 21 Apr (if show_hour == False)
def get_short_date_from_ts(ts, show_year=False, show_hour=True):
    if type(ts) is datetime:
        ts_new = int(round(ts.timestamp()))
    elif type(ts) is int:
        ts_new = ts
    elif type(ts) is float:
        ts_new = int(round(ts))
    else:
        return ""

    if show_hour:
        hour_strftime = " %H:%M"
    else:
        hour_strftime = ""

    if show_year and int(datetime.fromtimestamp(ts_new).strftime("%Y")) != int(datetime.now().strftime("%Y")):
        if show_hour:
            hour_prefix = ","
        else:
            hour_prefix = ""
        return (f'{calendar.day_abbr[(datetime.fromtimestamp(ts_new)).weekday()]} {datetime.fromtimestamp(ts_new).strftime(f"%d %b %y{hour_prefix}{hour_strftime}")}')
    else:
        return (f'{calendar.day_abbr[(datetime.fromtimestamp(ts_new)).weekday()]} {datetime.fromtimestamp(ts_new).strftime(f"%d %b{hour_strftime}")}')


# Returns the timestamp/datetime object in human readable format (only hour, minutes and optionally seconds): eg. 15:08:12
def get_hour_min_from_ts(ts, show_seconds=False):
    if type(ts) is datetime:
        ts_new = int(round(ts.timestamp()))
    elif type(ts) is int:
        ts_new = ts
    elif type(ts) is float:
        ts_new = int(round(ts))
    else:
        return ""

    if show_seconds:
        out_strf = "%H:%M:%S"
    else:
        out_strf = "%H:%M"
    return (str(datetime.fromtimestamp(ts_new).strftime(out_strf)))


# Returns the range between two timestamps/datetime objects; eg. Sun 21 Apr 14:09 - 14:15
def get_range_of_dates_from_tss(ts1, ts2, between_sep=" - ", short=False):
    if type(ts1) is datetime:
        ts1_new = int(round(ts1.timestamp()))
    elif type(ts1) is int:
        ts1_new = ts1
    elif type(ts1) is float:
        ts1_new = int(round(ts1))
    else:
        return ""

    if type(ts2) is datetime:
        ts2_new = int(round(ts2.timestamp()))
    elif type(ts2) is int:
        ts2_new = ts2
    elif type(ts2) is float:
        ts2_new = int(round(ts2))
    else:
        return ""

    ts1_strf = datetime.fromtimestamp(ts1_new).strftime("%Y%m%d")
    ts2_strf = datetime.fromtimestamp(ts2_new).strftime("%Y%m%d")

    if ts1_strf == ts2_strf:
        if short:
            out_str = f"{get_short_date_from_ts(ts1_new)}{between_sep}{get_hour_min_from_ts(ts2_new)}"
        else:
            out_str = f"{get_date_from_ts(ts1_new)}{between_sep}{get_hour_min_from_ts(ts2_new, show_seconds=True)}"
    else:
        if short:
            out_str = f"{get_short_date_from_ts(ts1_new)}{between_sep}{get_short_date_from_ts(ts2_new)}"
        else:
            out_str = f"{get_date_from_ts(ts1_new)}{between_sep}{get_date_from_ts(ts2_new)}"
    return (str(out_str))


# Signal handler for SIGUSR1 allowing to switch active/inactive email notifications
def toggle_active_inactive_notifications_signal_handler(sig, frame):
    global ACTIVE_NOTIFICATION
    global INACTIVE_NOTIFICATION
    ACTIVE_NOTIFICATION = not ACTIVE_NOTIFICATION
    INACTIVE_NOTIFICATION = not INACTIVE_NOTIFICATION
    sig_name = signal.Signals(sig).name
    print(f"* Signal {sig_name} received")
    print(f"* Email notifications: [active = {ACTIVE_NOTIFICATION}] [inactive = {INACTIVE_NOTIFICATION}]")
    print_cur_ts("Timestamp:\t\t\t")


# Signal handler for SIGUSR2 allowing to switch every song email notifications
def toggle_song_notifications_signal_handler(sig, frame):
    global SONG_NOTIFICATION
    SONG_NOTIFICATION = not SONG_NOTIFICATION
    sig_name = signal.Signals(sig).name
    print(f"* Signal {sig_name} received")
    print(f"* Email notifications: [every song = {SONG_NOTIFICATION}]")
    print_cur_ts("Timestamp:\t\t\t")


# Signal handler for SIGCONT allowing to switch tracked songs email notifications
def toggle_track_notifications_signal_handler(sig, frame):
    global TRACK_NOTIFICATION
    TRACK_NOTIFICATION = not TRACK_NOTIFICATION
    sig_name = signal.Signals(sig).name
    print(f"* Signal {sig_name} received")
    print(f"* Email notifications: [tracked = {TRACK_NOTIFICATION}]")
    print_cur_ts("Timestamp:\t\t\t")


# Signal handler for SIGPIPE allowing to switch songs on loop email notifications
def toggle_songs_on_loop_notifications_signal_handler(sig, frame):
    global SONG_ON_LOOP_NOTIFICATION
    SONG_ON_LOOP_NOTIFICATION = not SONG_ON_LOOP_NOTIFICATION
    sig_name = signal.Signals(sig).name
    print(f"* Signal {sig_name} received")
    print(f"* Email notifications: [songs on loop = {SONG_ON_LOOP_NOTIFICATION}]")
    print_cur_ts("Timestamp:\t\t\t")


# Reports whether the live Friend Activity backend is selected
def live_activity_backend() -> bool:
    return FRIEND_ACTIVITY_BACKEND == "listening_activity"


# Returns the polling interval of the selected backend, using the faster live interval while a session is open
def activity_check_interval(session_open: bool = False) -> int:
    if live_activity_backend():
        return SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL if session_open else SPOTIFY_LIVE_CHECK_INTERVAL
    return SPOTIFY_CHECK_INTERVAL


# Returns the error retry interval of the selected backend
def activity_error_interval() -> int:
    return SPOTIFY_LIVE_ERROR_INTERVAL if live_activity_backend() else SPOTIFY_ERROR_INTERVAL


# Returns the inactivity timer of the selected backend
def activity_inactivity_check() -> int:
    return SPOTIFY_LIVE_INACTIVITY_CHECK if live_activity_backend() else SPOTIFY_INACTIVITY_CHECK


# Returns how many checks in a row without the target confirm a disappearance with the selected backend
def activity_disappeared_counter() -> int:
    return SPOTIFY_LIVE_DISAPPEARED_COUNTER if live_activity_backend() else REMOVED_DISAPPEARED_COUNTER


# Returns the time between checks while the target is not visible with the selected backend
def activity_disappeared_interval() -> int:
    return SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL if live_activity_backend() else SPOTIFY_DISAPPEARED_CHECK_INTERVAL


# Changes the inactivity timer of the selected backend by the given number of seconds when the result stays positive
def adjust_inactivity_check(delta: int) -> None:
    global SPOTIFY_INACTIVITY_CHECK, SPOTIFY_LIVE_INACTIVITY_CHECK
    if activity_inactivity_check() + delta <= 0:
        return
    if live_activity_backend():
        SPOTIFY_LIVE_INACTIVITY_CHECK += delta
    else:
        SPOTIFY_INACTIVITY_CHECK += delta


# Signal handler for SIGTRAP allowing to increase inactivity check timer by SPOTIFY_INACTIVITY_CHECK_SIGNAL_VALUE seconds
def increase_inactivity_check_signal_handler(sig, frame):
    adjust_inactivity_check(SPOTIFY_INACTIVITY_CHECK_SIGNAL_VALUE)
    sig_name = signal.Signals(sig).name
    print(f"* Signal {sig_name} received")
    print(f"* Spotify timers: [inactivity: {display_time(activity_inactivity_check())}]")
    print_cur_ts("Timestamp:\t\t\t")


# Signal handler for SIGABRT allowing to decrease inactivity check timer by SPOTIFY_INACTIVITY_CHECK_SIGNAL_VALUE seconds
def decrease_inactivity_check_signal_handler(sig, frame):
    adjust_inactivity_check(-SPOTIFY_INACTIVITY_CHECK_SIGNAL_VALUE)
    sig_name = signal.Signals(sig).name
    print(f"* Signal {sig_name} received")
    print(f"* Spotify timers: [inactivity: {display_time(activity_inactivity_check())}]")
    print_cur_ts("Timestamp:\t\t\t")


# Signal handler for SIGHUP allowing to reload secrets from dotenv files and token source credentials
# from login & client token requests body files
def reload_secrets_signal_handler(sig, frame):
    global DEVICE_ID, SYSTEM_ID, USER_URI_ID, REFRESH_TOKEN, LOGIN_URL, USER_AGENT, APP_VERSION, CPU_ARCH, OS_BUILD, PLATFORM, OS_MAJOR, OS_MINOR, CLIENT_MODEL
    global SP_CACHED_ACCESS_TOKEN, SP_CACHED_REFRESH_TOKEN, SP_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_CLIENT_ID, SP_CACHED_OAUTH_APP_TOKEN, SP_CACHED_CLIENT_TOKEN, SP_CLIENT_TOKEN_EXPIRES_AT, SP_CACHED_SCROBBLE_ACCESS_TOKEN, SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_SCROBBLE_AUTH_FINGERPRINT, WEBHOOK_PROVIDER

    sig_name = signal.Signals(sig).name

    print(f"* Signal {sig_name} received\n")

    suffix = "\n" if TOKEN_SOURCE == 'client' else ""
    auth_values_before = (REFRESH_TOKEN, SP_DC_COOKIE, SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET, SPOTIFY_SCROBBLE_CLIENT_ID, SPOTIFY_SCROBBLE_REDIRECT_URI, SPOTIFY_SCROBBLE_REFRESH_TOKEN, DEVICE_ID, SYSTEM_ID, USER_URI_ID)
    webhook_url_changed = False
    dotenv_changed_keys: tuple[str, ...] = ()

    # disable autoscan if DOTENV_FILE set to none
    env_path = None
    if DOTENV_FILE and DOTENV_FILE.lower() == 'none':
        env_path = None
    else:
        # reload .env if python-dotenv is installed
        default_dotenv_filename = SCROBBLE_HEALTH_DOTENV_FILENAME if MONITOR_MODE == "scrobble_health" else DEFAULT_DOTENV_FILENAME
        try:
            from dotenv import find_dotenv
            if DOTENV_FILE:
                env_path = DOTENV_FILE
            else:
                env_path = find_dotenv(filename=default_dotenv_filename)
            if env_path:
                dotenv_changed_keys = apply_dotenv_mapping(read_dotenv_mapping(env_path))
            else:
                print(f"* No {default_dotenv_filename if not DOTENV_FILE else 'dotenv'} file found, skipping env-var reload{suffix}")
        except ImportError:
            env_path = None
            print_recovery_advice(missing_dependency_advice("python-dotenv", "The env-var reload was skipped", _wizard_render_command([("python" if platform.system() == "Windows" else "python3"), "-m", "pip", "install", "python-dotenv"])), label="Warning")
            print(suffix, end="")
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            print_recovery_error(exc, "config_invalid", detail=f"Dotenv file '{env_path}' could not be reloaded: {exc}")
            env_path = None

    if env_path:
        for environment_key in dotenv_changed_keys:
            if environment_key == "WEBHOOK_URL":
                webhook_url_changed = True
            print(f"* Reloaded {environment_key} from {env_path}{suffix}")

    if TOKEN_SOURCE == 'client':

        # Process the login request body file
        if LOGIN_REQUEST_BODY_FILE:
            if os.path.isfile(LOGIN_REQUEST_BODY_FILE):
                try:
                    DEVICE_ID, SYSTEM_ID, USER_URI_ID, REFRESH_TOKEN = parse_login_request_body_file(LOGIN_REQUEST_BODY_FILE)
                except Exception as e:
                    print_recovery_error(e, "file_read", detail=f"Login Protobuf file '{LOGIN_REQUEST_BODY_FILE}' cannot be processed: {e}")
                else:
                    print(f"* Login data correctly read from Protobuf file ({LOGIN_REQUEST_BODY_FILE}):")
                    print(" - Device ID:\t\t", DEVICE_ID)
                    print(" - System ID:\t\t", SYSTEM_ID)
                    print(" - User URI ID:\t\t", USER_URI_ID)
                    print(" - Refresh Token:\t<<hidden>>\n")
            else:
                print_recovery_error(context="file_read", detail=f"Login Protobuf file '{LOGIN_REQUEST_BODY_FILE}' does not exist")

        # Process the client token request body file
        if CLIENTTOKEN_REQUEST_BODY_FILE:
            if os.path.isfile(CLIENTTOKEN_REQUEST_BODY_FILE):
                try:
                    (APP_VERSION, _, _, CPU_ARCH, OS_BUILD, PLATFORM, OS_MAJOR, OS_MINOR, CLIENT_MODEL) = parse_clienttoken_request_body_file(CLIENTTOKEN_REQUEST_BODY_FILE)
                except Exception as e:
                    print_recovery_error(e, "file_read", detail=f"Client-token Protobuf file '{CLIENTTOKEN_REQUEST_BODY_FILE}' cannot be processed: {e}")
                else:
                    print(f"* Client token data correctly read from Protobuf file ({CLIENTTOKEN_REQUEST_BODY_FILE}):")
                    print(" - App version:\t\t", APP_VERSION)
                    print(" - CPU arch:\t\t", CPU_ARCH)
                    print(" - OS build:\t\t", OS_BUILD)
                    print(" - Platform:\t\t", PLATFORM)
                    print(" - OS major:\t\t", OS_MAJOR)
                    print(" - OS minor:\t\t", OS_MINOR)
                    print(" - Client model:\t", CLIENT_MODEL, "\n")
            else:
                print_recovery_error(context="file_read", detail=f"Client-token Protobuf file '{CLIENTTOKEN_REQUEST_BODY_FILE}' does not exist")

    auth_values_after = (REFRESH_TOKEN, SP_DC_COOKIE, SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET, SPOTIFY_SCROBBLE_CLIENT_ID, SPOTIFY_SCROBBLE_REDIRECT_URI, SPOTIFY_SCROBBLE_REFRESH_TOKEN, DEVICE_ID, SYSTEM_ID, USER_URI_ID)
    if auth_values_after != auth_values_before:
        SP_ACTIVITY_METADATA_CACHE.clear()
        SP_CACHED_ACCESS_TOKEN = None
        SP_CACHED_REFRESH_TOKEN = None
        SP_ACCESS_TOKEN_EXPIRES_AT = 0
        SP_CACHED_CLIENT_ID = ""
        SP_CACHED_OAUTH_APP_TOKEN = None
        SP_CACHED_CLIENT_TOKEN = None
        SP_CLIENT_TOKEN_EXPIRES_AT = 0
        SP_CACHED_SCROBBLE_ACCESS_TOKEN = None
        SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT = 0
        SP_CACHED_SCROBBLE_AUTH_FINGERPRINT = ""
        print(f"* Cleared cached Spotify authentication after secret reload{suffix}")
    if webhook_url_changed:
        detected_provider = detect_webhook_provider(WEBHOOK_URL)
        if detected_provider and detected_provider != normalized_webhook_provider():
            WEBHOOK_PROVIDER = detected_provider
            print(f"* Updated webhook provider to {webhook_provider_display_name(detected_provider)}{suffix}")

    print_cur_ts("Timestamp:\t\t\t")


# Escapes one value for safe interpolation into a quoted HTML attribute such as href or src
def escape_html_attr(value) -> str:
    return escape(str(value or ""), quote=True)


# Returns Apple & lyrics search URLs for specified track
def get_apple_genius_search_urls(artist, track):
    spotify_search_string = f"{artist} {track}"
    youtube_music_search_string = quote_plus(spotify_search_string)
    # Clean search string for lyrics services (remove remaster, extended, etc.)
    lyrics_search_string = spotify_search_string
    if re.search(re_search_str, lyrics_search_string, re.IGNORECASE):
        lyrics_search_string = re.sub(re_replace_str, '', lyrics_search_string, flags=re.IGNORECASE)
    apple_search_string = quote(spotify_search_string)
    apple_search_url = f"https://music.apple.com/pl/search?term={apple_search_string}"
    genius_search_url = f"https://genius.com/search?q={quote_plus(lyrics_search_string)}"
    azlyrics_search_url = f"https://www.azlyrics.com/search/?q={quote_plus(lyrics_search_string)}"
    tekstowo_search_url = f"https://www.tekstowo.pl/szukaj,{quote_plus(lyrics_search_string)}.html"
    musixmatch_search_url = f"https://www.musixmatch.com/search?query={quote_plus(lyrics_search_string)}"
    lyrics_com_search_url = f"https://www.lyrics.com/serp.php?st={quote_plus(lyrics_search_string)}&qtype=1"
    youtube_music_search_url = f"https://music.youtube.com/search?q={youtube_music_search_string}"
    amazon_music_search_url = f"https://music.amazon.com/search/{quote_plus(spotify_search_string)}"
    deezer_search_url = f"https://www.deezer.com/search/{quote_plus(spotify_search_string)}"
    tidal_search_url = f"https://tidal.com/search?q={quote_plus(spotify_search_string)}"
    return apple_search_url, genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url


# Formats lyrics URLs for console output based on configuration
def format_lyrics_urls_console(genius_url, azlyrics_url, tekstowo_url, musixmatch_url, lyrics_com_url):
    lines = []
    if ENABLE_GENIUS_LYRICS_URL:
        lines.append(f"Genius lyrics URL:\t\t{genius_url}")
    if ENABLE_AZLYRICS_URL:
        lines.append(f"AZLyrics URL:\t\t\t{azlyrics_url}")
    if ENABLE_TEKSTOWO_URL:
        lines.append(f"Tekstowo.pl URL:\t\t{tekstowo_url}")
    if ENABLE_MUSIXMATCH_URL:
        lines.append(f"Musixmatch URL:\t\t\t{musixmatch_url}")
    if ENABLE_LYRICS_COM_URL:
        lines.append(f"Lyrics.com URL:\t\t\t{lyrics_com_url}")
    return "\n".join(lines) if lines else ""


# Formats lyrics URLs for plain text email body based on configuration
def format_lyrics_urls_email_text(genius_url, azlyrics_url, tekstowo_url, musixmatch_url, lyrics_com_url):
    lines = []
    if ENABLE_GENIUS_LYRICS_URL:
        lines.append(f"Genius lyrics URL: {genius_url}")
    if ENABLE_AZLYRICS_URL:
        lines.append(f"AZLyrics URL: {azlyrics_url}")
    if ENABLE_TEKSTOWO_URL:
        lines.append(f"Tekstowo.pl URL: {tekstowo_url}")
    if ENABLE_MUSIXMATCH_URL:
        lines.append(f"Musixmatch URL: {musixmatch_url}")
    if ENABLE_LYRICS_COM_URL:
        lines.append(f"Lyrics.com URL: {lyrics_com_url}")
    return "\n".join(lines) if lines else ""


# Formats lyrics URLs for HTML email body based on configuration
def format_lyrics_urls_email_html(genius_url, azlyrics_url, tekstowo_url, musixmatch_url, lyrics_com_url, artist, track):
    lines = []
    escaped_artist = escape(artist)
    escaped_track = escape(track)
    if ENABLE_GENIUS_LYRICS_URL:
        lines.append(f'Genius lyrics URL: <a href="{escape_html_attr(genius_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_AZLYRICS_URL:
        lines.append(f'AZLyrics URL: <a href="{escape_html_attr(azlyrics_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_TEKSTOWO_URL:
        lines.append(f'Tekstowo.pl URL: <a href="{escape_html_attr(tekstowo_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_MUSIXMATCH_URL:
        lines.append(f'Musixmatch URL: <a href="{escape_html_attr(musixmatch_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_LYRICS_COM_URL:
        lines.append(f'Lyrics.com URL: <a href="{escape_html_attr(lyrics_com_url)}">{escaped_artist} - {escaped_track}</a>')
    return "<br>".join(lines) if lines else ""


# Formats music service URLs for console output based on configuration
def format_music_urls_console(apple_music_url, youtube_music_url, amazon_music_url, deezer_url, tidal_url):
    lines = []
    if ENABLE_APPLE_MUSIC_URL:
        lines.append(f"Apple Music URL:\t\t{apple_music_url}")
    if ENABLE_YOUTUBE_MUSIC_URL:
        lines.append(f"YouTube Music URL:\t\t{youtube_music_url}")
    if ENABLE_AMAZON_MUSIC_URL:
        lines.append(f"Amazon Music URL:\t\t{amazon_music_url}")
    if ENABLE_DEEZER_URL:
        lines.append(f"Deezer URL:\t\t\t{deezer_url}")
    if ENABLE_TIDAL_URL:
        lines.append(f"Tidal URL:\t\t\t{tidal_url}")
    return "\n".join(lines) if lines else ""


# Formats music service URLs for plain text email body based on configuration
def format_music_urls_email_text(apple_music_url, youtube_music_url, amazon_music_url, deezer_url, tidal_url):
    lines = []
    if ENABLE_APPLE_MUSIC_URL:
        lines.append(f"Apple Music URL: {apple_music_url}")
    if ENABLE_YOUTUBE_MUSIC_URL:
        lines.append(f"YouTube Music URL: {youtube_music_url}")
    if ENABLE_AMAZON_MUSIC_URL:
        lines.append(f"Amazon Music URL: {amazon_music_url}")
    if ENABLE_DEEZER_URL:
        lines.append(f"Deezer URL: {deezer_url}")
    if ENABLE_TIDAL_URL:
        lines.append(f"Tidal URL: {tidal_url}")
    return "\n".join(lines) if lines else ""


# Formats music service URLs for HTML email body based on configuration
def format_music_urls_email_html(apple_music_url, youtube_music_url, amazon_music_url, deezer_url, tidal_url, artist, track):
    lines = []
    escaped_artist = escape(artist)
    escaped_track = escape(track)
    if ENABLE_APPLE_MUSIC_URL:
        lines.append(f'Apple Music URL: <a href="{escape_html_attr(apple_music_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_YOUTUBE_MUSIC_URL:
        lines.append(f'YouTube Music URL: <a href="{escape_html_attr(youtube_music_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_AMAZON_MUSIC_URL:
        lines.append(f'Amazon Music URL: <a href="{escape_html_attr(amazon_music_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_DEEZER_URL:
        lines.append(f'Deezer URL: <a href="{escape_html_attr(deezer_url)}">{escaped_artist} - {escaped_track}</a>')
    if ENABLE_TIDAL_URL:
        lines.append(f'Tidal URL: <a href="{escape_html_attr(tidal_url)}">{escaped_artist} - {escaped_track}</a>')
    return "<br>".join(lines) if lines else ""


# Selects the configured Friend Activity endpoint and HTTP method
def spotify_activity_endpoint(backend: Optional[str] = None):
    backend = backend or FRIEND_ACTIVITY_BACKEND
    if backend == "listening_activity":
        return SPOTIFY_LISTENING_ACTIVITY_URL, "POST"
    if backend == "buddylist":
        return SPOTIFY_BUDDYLIST_URL, "GET"
    raise ValueError('FRIEND_ACTIVITY_BACKEND must be "listening_activity" or "buddylist"')


# Requests the configured activity source, or the given backend, without following redirects
def spotify_request_activity(access_token, transport, client_id=None, user_agent=None, backend: Optional[str] = None):
    backend = backend or FRIEND_ACTIVITY_BACKEND
    url, method = spotify_activity_endpoint(backend)
    headers = {"Authorization": f"Bearer {access_token}"}
    if user_agent:
        headers["User-Agent"] = user_agent
    if TOKEN_SOURCE == "cookie" and client_id:
        headers["Client-Id"] = client_id
    options = {"headers": headers, "timeout": FUNCTION_TIMEOUT, "verify": VERIFY_SSL, "allow_redirects": False}
    debug_print(f"HTTP {method}", url=url, context=backend, headers=sanitize_debug_headers(headers))
    if method == "POST":
        response = transport.post(url, json={"unused": True, "resultLimit": SPOTIFY_ACTIVITY_RESULT_LIMIT}, **options)
    else:
        response = transport.get(url, **options)
    debug_print(f"HTTP {method}", url=url, context=backend, status=response.status_code)
    return response


# Checks token access through the selected activity source or the legacy metadata API
def check_token_validity(access_token: str, client_id: Optional[str] = None, user_agent: Optional[str] = None, oauth_app: Optional[bool] = False) -> bool:
    # Use a known stable track for validation (Bohemian Rhapsody - Queen)
    url2 = "https://api.spotify.com/v1/tracks/" + OAUTH_APP_VALIDATION_TRACK_URI.rsplit(":", 1)[-1]

    url = url2 if oauth_app else spotify_activity_endpoint()[0]
    check_mode = "oauth_app" if oauth_app else f"{TOKEN_SOURCE}_token"

    headers = {"Authorization": f"Bearer {access_token}"}

    if user_agent is not None:
        headers.update({
            "User-Agent": user_agent
        })

    if not oauth_app and TOKEN_SOURCE == "cookie" and client_id is not None:
        headers.update({
            "Client-Id": client_id
        })

    alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)
    try:
        if oauth_app:
            debug_print("HTTP GET", url=url, context="token validity", mode=check_mode, headers=sanitize_debug_headers(headers))
            response = req.get(url, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        else:
            response = spotify_request_activity(access_token, req, client_id, user_agent)
        valid = response.status_code == 200 or bool(oauth_app and response.status_code == 403)
        debug_print("Token validity", url=url, status=response.status_code, mode=check_mode, valid=valid)
    except Exception:
        valid = False
        debug_print("Token validity", url=url, mode=check_mode, outcome="failed")
    finally:
        _restore_timeout_alarm(alarm_state)
    return valid


# -------------------------------------------------------
# Supporting functions when token source is set to cookie
# -------------------------------------------------------

# Returns random user agent string
def get_random_user_agent() -> str:
    browser = random.choice(['chrome', 'firefox', 'edge', 'safari'])

    if browser == 'chrome':
        os_choice = random.choice(['mac', 'windows'])
        if os_choice == 'mac':
            return (
                f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_{random.randrange(11, 15)}_{random.randrange(4, 9)}) "
                f"AppleWebKit/{random.randrange(530, 537)}.{random.randrange(30, 37)} (KHTML, like Gecko) "
                f"Chrome/{random.randrange(80, 105)}.0.{random.randrange(3000, 4500)}.{random.randrange(60, 125)} "
                f"Safari/{random.randrange(530, 537)}.{random.randrange(30, 36)}"
            )
        else:
            chrome_version = random.randint(80, 105)
            build = random.randint(3000, 4500)
            patch = random.randint(60, 125)
            return (
                f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                f"AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{chrome_version}.0.{build}.{patch} Safari/537.36"
            )

    elif browser == 'firefox':
        os_choice = random.choice(['windows', 'mac', 'linux'])
        version = random.randint(90, 110)
        if os_choice == 'windows':
            return (
                f"Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:{version}.0) "
                f"Gecko/20100101 Firefox/{version}.0"
            )
        elif os_choice == 'mac':
            return (
                f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_{random.randrange(11, 15)}_{random.randrange(0, 10)}; rv:{version}.0) "
                f"Gecko/20100101 Firefox/{version}.0"
            )
        else:
            return (
                f"Mozilla/5.0 (X11; Linux x86_64; rv:{version}.0) "
                f"Gecko/20100101 Firefox/{version}.0"
            )

    elif browser == 'edge':
        os_choice = random.choice(['windows', 'mac'])
        chrome_version = random.randint(80, 105)
        build = random.randint(3000, 4500)
        patch = random.randint(60, 125)
        version_str = f"{chrome_version}.0.{build}.{patch}"
        if os_choice == 'windows':
            return (
                f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                f"AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{version_str} Safari/537.36 Edg/{version_str}"
            )
        else:
            return (
                f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_{random.randrange(11, 15)}_{random.randrange(0, 10)}) "
                f"AppleWebKit/605.1.15 (KHTML, like Gecko) "
                f"Version/{random.randint(13, 16)}.0 Safari/605.1.15 Edg/{version_str}"
            )

    elif browser == 'safari':
        os_choice = 'mac'
        if os_choice == 'mac':
            mac_major = random.randrange(11, 16)
            mac_minor = random.randrange(0, 10)
            webkit_major = random.randint(600, 610)
            webkit_minor = random.randint(1, 20)
            webkit_patch = random.randint(1, 20)
            safari_version = random.randint(13, 16)
            return (
                f"Mozilla/5.0 (Macintosh; Intel Mac OS X 10_{mac_major}_{mac_minor}) "
                f"AppleWebKit/{webkit_major}.{webkit_minor}.{webkit_patch} (KHTML, like Gecko) "
                f"Version/{safari_version}.0 Safari/{webkit_major}.{webkit_minor}.{webkit_patch}"
            )
        else:
            return ""
    else:
        return ""


# Returns Spotify edge-server Unix time
def fetch_server_time(session: req.Session, ua: str) -> int:

    headers = {
        "User-Agent": ua,
        "Accept": "*/*",
    }

    alarm_state = None
    try:
        alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)
        debug_print("HTTP HEAD", url=SERVER_TIME_URL, context="server time", timeout=FUNCTION_TIMEOUT)
        response = session.head(SERVER_TIME_URL, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        response.raise_for_status()
        debug_print("HTTP HEAD", url=SERVER_TIME_URL, status=response.status_code)
    except TimeoutException as e:
        raise Exception(f"fetch_server_time() head network request timeout after {display_time(FUNCTION_TIMEOUT + 2)}: {e}")
    except Exception as e:
        raise Exception(f"fetch_server_time() head network request error: {e}")
    finally:
        _restore_timeout_alarm(alarm_state)

    date_hdr = response.headers.get("Date")
    if not date_hdr:
        raise Exception("fetch_server_time() missing 'Date' header")

    return int(parsedate_to_datetime(date_hdr).timestamp())


# Reports whether configured web-player cipher bytes are a non-empty sequence of plain integers, checked before
# iterating because a single number written in place of the sequence is truthy and would raise instead of reporting
def totp_cipher_bytes_are_valid(cipher_bytes: Any) -> bool:
    if not isinstance(cipher_bytes, (list, tuple)) or not cipher_bytes:
        return False
    return all(isinstance(value, int) and not isinstance(value, bool) for value in cipher_bytes)


# Builds a pyotp TOTP object from the configured web-player cipher bytes
def generate_totp():
    # Typed pyotp releases do not re-export TOTP from the package root for pyright
    from pyotp.totp import TOTP

    cipher_bytes = TOTP_SECRET_CIPHER_BYTES
    if not totp_cipher_bytes_are_valid(cipher_bytes):
        raise ValueError("TOTP_SECRET_CIPHER_BYTES must be a non-empty sequence of integers; refresh it with debug/spotify_monitor_secret_grabber.py if Spotify rotated the web-player secret")
    if not isinstance(TOTP_VERSION, int) or isinstance(TOTP_VERSION, bool) or TOTP_VERSION <= 0:
        raise ValueError("TOTP_VERSION must be a positive integer; refresh it with debug/spotify_monitor_secret_grabber.py if Spotify rotated the web-player secret")

    transformed = [value ^ ((index % 33) + 9) for index, value in enumerate(cipher_bytes)]
    joined = "".join(str(num) for num in transformed)
    hex_str = joined.encode().hex()
    secret = base64.b32encode(bytes.fromhex(hex_str)).decode().rstrip("=")

    return TOTP(secret, digits=6, interval=30)


# Refreshes the Spotify access token using the sp_dc cookie, tries first with mode "transport" and if needed with "init"
def refresh_access_token_from_sp_dc(sp_dc: str) -> dict:
    transport = True
    init = True
    session = req.Session()
    data: dict = {}
    token = ""

    server_time = fetch_server_time(session, USER_AGENT)
    totp_obj = generate_totp()
    otp_value = totp_obj.at(server_time)

    params = {
        "reason": "transport",
        "productType": "web-player",
        "totp": otp_value,
        "totpServer": otp_value,
        "totpVer": TOTP_VERSION,
    }

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Referer": "https://open.spotify.com/",
        "App-Platform": "WebPlayer",
        "Cookie": f"sp_dc={sp_dc}",
    }

    last_err = ""
    # Kept so the raised failure carries its cause, otherwise a timed-out token request reads as a rejected cookie
    last_exc: Optional[BaseException] = None

    alarm_state = None
    try:
        alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)

        debug_print("HTTP GET", url=TOKEN_URL, context="sp_dc transport", params=sanitize_debug_params(params), headers=sanitize_debug_headers(headers))
        response = session.get(TOKEN_URL, params=params, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        response.raise_for_status()
        data = response.json()
        token = data.get("accessToken", "")
        debug_print("HTTP GET", url=TOKEN_URL, context="sp_dc transport", status=response.status_code, token_len=len(token))

    except (req.RequestException, TimeoutException, req.HTTPError, ValueError) as e:
        if is_too_many_open_files(e):
            print_recovery_advice(classify_recovery_error(e))
            raise SystemExit(1)
        transport = False
        last_err = str(e)
        last_exc = e
        debug_print("HTTP GET", url=TOKEN_URL, context="sp_dc transport", outcome="failed", error=f"{type(e).__name__}: {e}")
    finally:
        _restore_timeout_alarm(alarm_state)

    if not transport or (sp_dc and (data.get("isAnonymous") is True or not check_token_validity(token, data.get("clientId", ""), USER_AGENT))):
        params["reason"] = "init"

        alarm_state = None
        try:
            alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)

            debug_print("HTTP GET", url=TOKEN_URL, context="sp_dc init", params=sanitize_debug_params(params), headers=sanitize_debug_headers(headers))
            response = session.get(TOKEN_URL, params=params, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
            response.raise_for_status()
            data = response.json()
            token = data.get("accessToken", "")
            debug_print("HTTP GET", url=TOKEN_URL, context="sp_dc init", status=response.status_code, token_len=len(token))

        except (req.RequestException, TimeoutException, req.HTTPError, ValueError) as e:
            if is_too_many_open_files(e):
                print_recovery_advice(classify_recovery_error(e))
                raise SystemExit(1)
            init = False
            last_err = str(e)
            last_exc = e
            debug_print("HTTP GET", url=TOKEN_URL, context="sp_dc init", outcome="failed", error=f"{type(e).__name__}: {e}")
        finally:
            _restore_timeout_alarm(alarm_state)

    if not init or not data or "accessToken" not in data:
        raise Exception(f"refresh_access_token_from_sp_dc(): Unsuccessful token request{': ' + last_err if last_err else ''}") from last_exc

    # The live activity endpoint also accepts anonymous tokens, so its HTTP status cannot validate a cookie
    if sp_dc and data.get("isAnonymous") is True:
        raise ValueError("Spotify returned an anonymous token for the supplied sp_dc cookie")

    expires_at_ms = data.get("accessTokenExpirationTimestampMs")
    if not isinstance(expires_at_ms, (int, float)) or isinstance(expires_at_ms, bool):
        raise Exception("refresh_access_token_from_sp_dc(): Unsuccessful token request: token response missing expiry")

    return {
        "access_token": token,
        "expires_at": int(expires_at_ms) // 1000,
        "client_id": data.get("clientId", ""),
        "length": len(token)
    }


# Fetches Spotify access token based on provided SP_DC value
def spotify_get_access_token_from_sp_dc(sp_dc: str):
    global SP_CACHED_ACCESS_TOKEN, SP_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_CLIENT_ID

    now = time.time()

    if SP_CACHED_ACCESS_TOKEN and now < SP_ACCESS_TOKEN_EXPIRES_AT:
        debug_print("Using cached Spotify access token (sp_dc source)")
        return SP_CACHED_ACCESS_TOKEN

    max_retries = TOKEN_MAX_RETRIES
    retry = 0

    last_error = ""
    # Kept so the raised failure carries its cause, otherwise a blocked network reads as a rejected cookie
    last_exc: Optional[BaseException] = None

    while retry < max_retries:
        try:
            debug_print("Spotify access token refresh", source="sp_dc", attempt=f"{retry + 1}/{max_retries}")
            token_data = refresh_access_token_from_sp_dc(sp_dc)
            token = token_data["access_token"]
            client_id = token_data.get("client_id", "")
            length = token_data["length"]

            SP_CACHED_ACCESS_TOKEN = token
            SP_ACCESS_TOKEN_EXPIRES_AT = token_data["expires_at"]
            SP_CACHED_CLIENT_ID = client_id

            if SP_CACHED_ACCESS_TOKEN is None:
                debug_print("Received token is invalid, retrying")
                retry += 1
                time.sleep(TOKEN_RETRY_TIMEOUT)
            else:
                debug_print("Spotify access token obtained successfully", length=length)
                break
        except Exception as e:
            last_error = str(e)
            last_exc = e
            debug_print("Token refresh attempt", outcome="failed", error=f"{type(e).__name__}: {e}")
            retry += 1
            if retry < max_retries:
                time.sleep(TOKEN_RETRY_TIMEOUT)

    if retry == max_retries:

        error_msg = f"Failed to obtain a valid Spotify access token after {max_retries} attempts"
        if last_error:
            error_msg += f": {last_error}"
        raise RuntimeError(error_msg) from last_exc

    return SP_CACHED_ACCESS_TOKEN


# Validates one Spotify application Client ID without treating it as a secret
def validate_spotify_scrobble_client_id(client_id: str) -> str:
    selected = str(client_id or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9]{16,128}", selected):
        raise SpotifyScrobbleAuthorizationError("Spotify recent-play Client ID must contain 16 to 128 letters or numbers")
    return selected


# Validates one Spotify OAuth redirect URI against current loopback and HTTPS requirements
def validate_spotify_scrobble_redirect_uri(redirect_uri: str) -> str:
    selected = str(redirect_uri or "").strip()
    parsed = urlparse(selected)
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise SpotifyScrobbleAuthorizationError("Spotify redirect URI cannot contain credentials, a query string or a fragment")
    loopback_http = parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "::1")
    secure_remote = parsed.scheme == "https" and bool(parsed.hostname)
    if not loopback_http and not secure_remote:
        raise SpotifyScrobbleAuthorizationError("Spotify redirect URI must use HTTPS or an explicit http://127.0.0.1 loopback address")
    if parsed.hostname == "localhost":
        raise SpotifyScrobbleAuthorizationError("Spotify does not allow localhost as a redirect URI. Use 127.0.0.1")
    return selected


# Returns the structured Spotify Web API error reason when one is available
def spotify_scrobble_error_reason(response: Any) -> str:
    try:
        payload = response.json()
    except (TypeError, ValueError):
        return ""
    error_data = payload.get("error") if isinstance(payload, dict) else None
    reason = error_data.get("reason") if isinstance(error_data, dict) else None
    return str(reason or "").strip().upper()


# Returns a nonnegative Retry-After delay from one Spotify response
def spotify_scrobble_retry_after(response: Any) -> Optional[int]:
    value = getattr(response, "headers", {}).get("Retry-After")
    try:
        return max(0, int(value)) if value is not None else None
    except (TypeError, ValueError):
        return None


# Returns a Spotify OAuth error code and safe description from one token response
def spotify_scrobble_oauth_error(response: Any) -> tuple[str, str]:
    try:
        payload = response.json()
    except (TypeError, ValueError):
        return "", ""
    if not isinstance(payload, dict):
        return "", ""
    error_code = payload.get("error")
    if not isinstance(error_code, str):
        return "", ""
    return error_code.strip(), sanitize_error_text(payload.get("error_description") or "")


# Raises a quota-aware error for one unsuccessful Spotify recent-play response
def spotify_raise_scrobble_http_error(response: Any) -> None:
    if getattr(response, "status_code", None) == 429 and spotify_scrobble_error_reason(response) == "QUOTA_EXCEEDED":
        raise SpotifyQuotaExceededError(spotify_scrobble_retry_after(response))
    response.raise_for_status()


# Builds one state-protected Spotify PKCE authorization URL
def spotify_build_scrobble_authorization_url(client_id: str, redirect_uri: str, verifier: str, state: str) -> str:
    selected_client_id = validate_spotify_scrobble_client_id(client_id)
    selected_redirect_uri = validate_spotify_scrobble_redirect_uri(redirect_uri)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
    params = {"response_type": "code", "client_id": selected_client_id, "scope": SPOTIFY_SCROBBLE_SCOPE, "redirect_uri": selected_redirect_uri, "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
    return f"{SPOTIFY_SCROBBLE_AUTHORIZE_URL}?{urlencode(params)}"


# Extracts and validates the authorization code from one pasted Spotify callback URL
def spotify_parse_scrobble_callback(callback_url: str, redirect_uri: str, expected_state: str) -> str:
    selected_redirect_uri = validate_spotify_scrobble_redirect_uri(redirect_uri)
    expected = urlparse(selected_redirect_uri)
    callback = urlparse(str(callback_url or "").strip())
    try:
        expected_location = (expected.scheme, expected.hostname, expected.port, expected.path or "/")
        callback_location = (callback.scheme, callback.hostname, callback.port, callback.path or "/")
    except ValueError:
        raise SpotifyScrobbleAuthorizationError(f"Paste the complete redirected URL beginning with {selected_redirect_uri}") from None
    if callback_location != expected_location:
        raise SpotifyScrobbleAuthorizationError(f"Paste the complete redirected URL beginning with {selected_redirect_uri}")
    parameters = parse_qs(callback.query)
    returned_state = parameters.get("state", [""])[0]
    if not secrets.compare_digest(str(returned_state), expected_state):
        raise SpotifyScrobbleAuthorizationError("Spotify authorization returned an invalid state value. Start authorization again")
    authorization_error = parameters.get("error", [""])[0]
    if authorization_error:
        raise SpotifyScrobbleAuthorizationError(f"Spotify authorization was not completed: {authorization_error}")
    code = parameters.get("code", [""])[0]
    if not code:
        raise SpotifyScrobbleAuthorizationError("Spotify redirected without an authorization code")
    return code


# Exchanges one Spotify PKCE authorization code for access and refresh tokens
def spotify_exchange_scrobble_authorization_code(client_id: str, redirect_uri: str, code: str, verifier: str, session: Optional[req.Session] = None) -> dict:
    request_session = SCROBBLE_HEALTH_SESSION if session is None else session
    token_data = {"client_id": validate_spotify_scrobble_client_id(client_id), "grant_type": "authorization_code", "code": code, "redirect_uri": validate_spotify_scrobble_redirect_uri(redirect_uri), "code_verifier": verifier}
    debug_print("HTTP POST", url=SPOTIFY_SCROBBLE_TOKEN_URL, context="scrobble health PKCE token exchange")
    response = request_session.post(SPOTIFY_SCROBBLE_TOKEN_URL, data=token_data, headers={"User-Agent": USER_AGENT}, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
    if response.status_code == 429 or response.status_code >= 500:
        spotify_raise_scrobble_http_error(response)
    oauth_error, oauth_description = spotify_scrobble_oauth_error(response)
    if oauth_error == "invalid_client":
        raise SpotifyScrobbleAuthorizationError("Spotify rejected the recent-play Client ID. Copy it again from the Developer Dashboard")
    if oauth_error:
        suffix = f": {oauth_description}" if oauth_description else ""
        raise SpotifyScrobbleAuthorizationError(f"Spotify authorization was rejected ({oauth_error}){suffix}")
    spotify_raise_scrobble_http_error(response)
    payload = response.json()
    access_token = payload.get("access_token") if isinstance(payload, dict) else None
    refresh_token = payload.get("refresh_token") if isinstance(payload, dict) else None
    granted_scopes = set(str(payload.get("scope", "")).split()) if isinstance(payload, dict) else set()
    if not isinstance(access_token, str) or not access_token or not isinstance(refresh_token, str) or not refresh_token:
        raise SpotifyScrobbleAuthorizationError("Spotify did not return complete recent-play credentials")
    if SPOTIFY_SCROBBLE_SCOPE not in granted_scopes:
        raise SpotifyScrobbleAuthorizationError(f"Spotify did not grant the required {SPOTIFY_SCROBBLE_SCOPE} scope")
    try:
        expires_in = max(60, int(payload.get("expires_in", 3600)))
    except (TypeError, ValueError):
        expires_in = 3600
    return {"access_token": access_token, "refresh_token": refresh_token, "expires_in": expires_in}


# Guides one interactive Spotify PKCE authorization without requiring a local callback server
def spotify_authorize_scrobble_health(client_id: str, redirect_uri: str, input_func=None, browser_open_func=None, session: Optional[req.Session] = None) -> dict:
    prompt = input if input_func is None else input_func
    open_browser = webbrowser.open if browser_open_func is None else browser_open_func
    verifier = secrets.token_urlsafe(72)[:96]
    state = secrets.token_urlsafe(24)
    authorization_url = spotify_build_scrobble_authorization_url(client_id, redirect_uri, verifier, state)
    print("\nSpotify recent-play authorization\n")
    print("Open this URL in a browser and approve read-only access to recently played tracks:")
    print(f"\n{authorization_url}\n")
    try:
        opened = bool(open_browser(authorization_url, new=2))
    except Exception:
        opened = False
    if opened:
        print("The authorization page was opened in your browser.")
    else:
        print("Open the URL manually in a browser on this computer or the Docker host.")
    print(f"Spotify will redirect to {redirect_uri}. The page may not load because no web server is required.")
    print("Copy the complete URL from the browser address bar after the redirect.")
    try:
        callback_url = read_interactively(prompt, "Paste the complete redirected URL: ").strip()
    except (EOFError, KeyboardInterrupt):
        raise SpotifyScrobbleAuthorizationError("Spotify recent-play authorization was cancelled") from None
    code = spotify_parse_scrobble_callback(callback_url, redirect_uri, state)
    return spotify_exchange_scrobble_authorization_code(client_id, redirect_uri, code, verifier, session)


# Persists a rotated Spotify recent-play refresh token when a selected dotenv file is available
def persist_spotify_scrobble_refresh_token(refresh_token: str) -> bool:
    if not DOTENV_FILE or str(DOTENV_FILE).casefold() == "none":
        return False
    try:
        update_dotenv_file(DOTENV_FILE, {"SPOTIFY_SCROBBLE_REFRESH_TOKEN": refresh_token})
        verbose_notice(f"Saved a rotated Spotify recent-play refresh token in {DOTENV_FILE}")
        return True
    except Exception as exc:
        print_recovery_advice(make_recovery_advice("file.unwritable", f"Spotify rotated the recent-play refresh token but '{DOTENV_FILE}' could not be updated", recovery_fix_with_guide("Check the dotenv file and its directory permissions, then re-authorize if the saved token stops working", SECRETS_GUIDE_URL), False, f"{type(exc).__name__}: {exc}"), label="Warning")
        return False


# Posts a Spotify refresh-token request with one bounded retry for transient failures
def spotify_post_scrobble_refresh_token(request_session: req.Session, token_data: dict) -> Any:
    max_attempts = SCROBBLE_HEALTH_HTTP_RETRIES + 1
    for attempt in range(max_attempts):
        debug_print("HTTP POST", url=SPOTIFY_SCROBBLE_TOKEN_URL, context="scrobble health token refresh", attempt=f"{attempt + 1}/{max_attempts}")
        try:
            response = request_session.post(SPOTIFY_SCROBBLE_TOKEN_URL, data=token_data, headers={"User-Agent": USER_AGENT}, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        except (req.ConnectionError, req.Timeout) as exc:
            if attempt + 1 >= max_attempts:
                raise
            debug_print("Spotify recent-play token refresh", outcome="failed", retry_in=display_time(SCROBBLE_HEALTH_IMMEDIATE_RETRY_DELAY), error=sanitize_error_text(exc))
            time.sleep(SCROBBLE_HEALTH_IMMEDIATE_RETRY_DELAY)
            continue
        if 500 <= response.status_code <= 599 and attempt + 1 < max_attempts:
            debug_print("Spotify recent-play token refresh", status=response.status_code, retry_in=display_time(SCROBBLE_HEALTH_IMMEDIATE_RETRY_DELAY))
            response.close()
            time.sleep(SCROBBLE_HEALTH_IMMEDIATE_RETRY_DELAY)
            continue
        return response
    raise RuntimeError("Spotify recent-play token refresh exhausted its bounded retry")


# Refreshes and caches a user-owned Spotify recent-play access token
def spotify_get_scrobble_access_token(client_id: Optional[str] = None, refresh_token: Optional[str] = None, session: Optional[req.Session] = None) -> str:
    global SPOTIFY_SCROBBLE_REFRESH_TOKEN, SP_CACHED_SCROBBLE_ACCESS_TOKEN, SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_SCROBBLE_AUTH_FINGERPRINT
    selected_client_id = validate_spotify_scrobble_client_id(client_id or SPOTIFY_SCROBBLE_CLIENT_ID)
    selected_refresh_token = str(refresh_token or SPOTIFY_SCROBBLE_REFRESH_TOKEN).strip()
    if not selected_refresh_token:
        raise SpotifyScrobbleAuthorizationError("Spotify recent-play refresh token is missing")
    auth_fingerprint = hashlib.sha256(f"{selected_client_id}\0{selected_refresh_token}".encode("utf-8")).hexdigest()
    now = time.time()
    if SP_CACHED_SCROBBLE_ACCESS_TOKEN and SP_CACHED_SCROBBLE_AUTH_FINGERPRINT == auth_fingerprint and now < SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT - 60:
        return SP_CACHED_SCROBBLE_ACCESS_TOKEN
    request_session = SCROBBLE_HEALTH_SESSION if session is None else session
    token_data = {"client_id": selected_client_id, "grant_type": "refresh_token", "refresh_token": selected_refresh_token}
    response = spotify_post_scrobble_refresh_token(request_session, token_data)
    if response.status_code == 429 or response.status_code >= 500:
        spotify_raise_scrobble_http_error(response)
    oauth_error, oauth_description = spotify_scrobble_oauth_error(response)
    if oauth_error == "invalid_grant":
        raise SpotifyScrobbleAuthorizationError("Spotify recent-play authorization expired or was revoked")
    if oauth_error == "invalid_client":
        raise SpotifyScrobbleAuthorizationError("Spotify rejected the recent-play Client ID. Copy it again from the Developer Dashboard")
    if oauth_error:
        suffix = f": {oauth_description}" if oauth_description else ""
        raise SpotifyScrobbleAuthorizationError(f"Spotify recent-play token refresh was rejected ({oauth_error}){suffix}")
    spotify_raise_scrobble_http_error(response)
    payload = response.json()
    access_token = payload.get("access_token") if isinstance(payload, dict) else None
    if not isinstance(access_token, str) or not access_token:
        raise SpotifyScrobbleAuthorizationError("Spotify recent-play token refresh did not return an access token")
    rotated_refresh_token = payload.get("refresh_token") if isinstance(payload, dict) else None
    if isinstance(rotated_refresh_token, str) and rotated_refresh_token and rotated_refresh_token != selected_refresh_token:
        SPOTIFY_SCROBBLE_REFRESH_TOKEN = rotated_refresh_token
        persist_spotify_scrobble_refresh_token(rotated_refresh_token)
        auth_fingerprint = hashlib.sha256(f"{selected_client_id}\0{rotated_refresh_token}".encode("utf-8")).hexdigest()
    try:
        expires_in = max(60, int(payload.get("expires_in", 3600)))
    except (TypeError, ValueError):
        expires_in = 3600
    SP_CACHED_SCROBBLE_ACCESS_TOKEN = access_token
    SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT = now + expires_in
    SP_CACHED_SCROBBLE_AUTH_FINGERPRINT = auth_fingerprint
    return access_token


# Fetches completed plays through the user's own Spotify recent-play authorization
def spotify_get_recent_plays(client_id: Optional[str] = None, refresh_token: Optional[str] = None, session: Optional[req.Session] = None) -> List[SpotifyPlay]:
    global SP_CACHED_SCROBBLE_ACCESS_TOKEN, SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_SCROBBLE_AUTH_FINGERPRINT
    request_session = SCROBBLE_HEALTH_SESSION if session is None else session
    for attempt in range(2):
        access_token = spotify_get_scrobble_access_token(client_id, refresh_token, request_session)
        headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT}
        debug_print("HTTP GET", url=SPOTIFY_SCROBBLE_RECENT_URL, context="scrobble health recent plays")
        response = request_session.get(SPOTIFY_SCROBBLE_RECENT_URL, params={"limit": 50}, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        if response.status_code == 401 and attempt == 0:
            SP_CACHED_SCROBBLE_ACCESS_TOKEN = None
            SP_SCROBBLE_ACCESS_TOKEN_EXPIRES_AT = 0
            SP_CACHED_SCROBBLE_AUTH_FINGERPRINT = ""
            continue
        if response.status_code == 403:
            raise SpotifyScrobbleAuthorizationError(f"Spotify recent-play authorization does not have the required {SPOTIFY_SCROBBLE_SCOPE} scope")
        spotify_raise_scrobble_http_error(response)
        payload = response.json()
        plays: List[SpotifyPlay] = []
        for item in payload.get("items", []):
            track = item.get("track") if isinstance(item, dict) else None
            artists = track.get("artists") if isinstance(track, dict) else None
            played_at_value = item.get("played_at") if isinstance(item, dict) else None
            if not isinstance(track, dict) or not isinstance(artists, list) or not artists or not isinstance(played_at_value, str):
                continue
            artist_name = artists[0].get("name") if isinstance(artists[0], dict) else None
            track_name = track.get("name")
            if not isinstance(artist_name, str) or not artist_name or not isinstance(track_name, str) or not track_name:
                continue
            try:
                played_at = datetime.fromisoformat(played_at_value.replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            duration_value = track.get("duration_ms", 0)
            duration_ms = int(duration_value) if isinstance(duration_value, (int, float)) and not isinstance(duration_value, bool) else 0
            uri_value = track.get("uri")
            uri = uri_value if isinstance(uri_value, str) else ""
            plays.append(SpotifyPlay(played_at, artist_name, track_name, duration_ms, uri))
        return sorted(plays, key=lambda play: play.played_at)
    raise SpotifyScrobbleAuthorizationError("Spotify recent-play request remained unauthorized after token refresh")


# Returns the Spotify account the scrobble health token belongs to as (id, display name), empty when it cannot be read
def spotify_get_scrobble_account(client_id: Optional[str] = None, refresh_token: Optional[str] = None, session: Optional[req.Session] = None) -> Tuple[str, str]:
    request_session = SCROBBLE_HEALTH_SESSION if session is None else session
    try:
        access_token = spotify_get_scrobble_access_token(client_id, refresh_token, request_session)
        headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT}
        debug_print("HTTP GET", url=SPOTIFY_SCROBBLE_ME_URL, context="scrobble health account lookup")
        response = request_session.get(SPOTIFY_SCROBBLE_ME_URL, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        # The comparison works without knowing who the token belongs to, so a failed lookup only costs the name
        debug_print("Scrobble health account lookup", outcome="failed", error=f"{type(exc).__name__}: {exc}")
        return "", ""
    if not isinstance(payload, dict):
        return "", ""
    account_id = payload.get("id")
    display_name = payload.get("display_name")
    return (account_id if isinstance(account_id, str) else ""), (display_name if isinstance(display_name, str) else "")


# Fetches completed recent scrobbles from one public Last.fm profile
def lastfm_get_recent_scrobbles(username: str, api_key: str, session: Optional[req.Session] = None) -> List[LastfmScrobble]:
    request_session = SCROBBLE_HEALTH_SESSION if session is None else session
    url = "https://ws.audioscrobbler.com/2.0/"
    params = {"method": "user.getRecentTracks", "user": username, "api_key": api_key, "limit": 50, "format": "json"}
    debug_print("HTTP GET", url=url, context="Last.fm recent scrobbles", user=f"{username!r}")
    try:
        response = request_session.get(url, params=params, headers={"User-Agent": USER_AGENT}, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
    except req.RequestException as exc:
        cause = str(exc).replace(api_key, "<redacted>") if api_key else str(exc)
        raise LastfmRequestError(f"Last.fm request failed: {cause or type(exc).__name__}") from exc
    status_code = response.status_code if isinstance(response.status_code, int) else None
    try:
        payload = response.json()
    except ValueError:
        payload = None
    # Read before the HTTP status, because Last.fm sends the reason for a 4xx or 5xx answer in the body
    if isinstance(payload, dict) and payload.get("error"):
        error_value = payload.get("error")
        error_code = int(error_value) if (isinstance(error_value, int) and not isinstance(error_value, bool)) or (isinstance(error_value, str) and error_value.isdigit()) else None
        message = payload.get("message")
        reason = sanitize_terminal_text(message).strip() if isinstance(message, str) else ""
        raise LastfmRequestError(f"Last.fm API error {error_value}: {reason or 'unknown error'}", error_code, status_code, reason)
    try:
        response.raise_for_status()
    except req.HTTPError:
        # The URL would carry the API key into the error text, so only the status is kept
        raise LastfmRequestError(f"Last.fm answered HTTP {status_code}", status_code=status_code) from None
    if payload is None:
        raise LastfmRequestError("Last.fm answered with a body that is not JSON", status_code=status_code)
    recent_tracks = payload.get("recenttracks") if isinstance(payload, dict) else None
    tracks = recent_tracks.get("track", []) if isinstance(recent_tracks, dict) else []
    if isinstance(tracks, dict):
        tracks = [tracks]
    scrobbles: List[LastfmScrobble] = []
    for item in tracks if isinstance(tracks, list) else []:
        if not isinstance(item, dict):
            continue
        attributes = item.get("@attr")
        if isinstance(attributes, dict) and attributes.get("nowplaying") == "true":
            continue
        artist_value = item.get("artist")
        artist = artist_value.get("#text") if isinstance(artist_value, dict) else artist_value
        track = item.get("name")
        date_value = item.get("date")
        timestamp_value = date_value.get("uts") if isinstance(date_value, dict) else None
        if not isinstance(artist, str) or not artist or not isinstance(track, str) or not track:
            continue
        if not isinstance(timestamp_value, (str, int, float)) or isinstance(timestamp_value, bool):
            continue
        try:
            played_at = float(timestamp_value)
        except ValueError:
            continue
        scrobbles.append(LastfmScrobble(played_at, artist, track))
    return sorted(scrobbles, key=lambda scrobble: scrobble.played_at)


# Normalizes music metadata for conservative artist and track matching
def normalize_scrobble_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = normalized.replace("\u2018", "'").replace("\u2019", "'")
    return " ".join(normalized.split())


# Returns the smallest timestamp gap using Spotify's played time and estimated track start
def scrobble_time_distance(play: SpotifyPlay, scrobble: LastfmScrobble) -> float:
    candidates = [abs(scrobble.played_at - play.played_at)]
    if play.duration_ms > 0:
        candidates.append(abs(scrobble.played_at - (play.played_at - play.duration_ms / 1000)))
    return min(candidates)


@dataclass
class _FlowEdge:
    to: int
    reverse: int
    capacity: int
    cost: float


# Adds one forward and reverse edge to a residual flow graph
def _add_flow_edge(graph: List[List[_FlowEdge]], source: int, destination: int, capacity: int, cost: float) -> None:
    graph[source].append(_FlowEdge(destination, len(graph[destination]), capacity, cost))
    graph[destination].append(_FlowEdge(source, len(graph[source]) - 1, 0, -cost))


# Finds a maximum-cardinality minimum-distance matching between plays and scrobbles
def match_scrobble_plays(plays: Sequence[SpotifyPlay], scrobbles: Sequence[LastfmScrobble], match_window: float) -> List[tuple[int, int]]:
    play_count = len(plays)
    scrobble_count = len(scrobbles)
    source = 0
    first_play = 1
    first_scrobble = first_play + play_count
    sink = first_scrobble + scrobble_count
    graph: List[List[_FlowEdge]] = [[] for _ in range(sink + 1)]
    for play_index in range(play_count):
        _add_flow_edge(graph, source, first_play + play_index, 1, 0.0)
    for scrobble_index in range(scrobble_count):
        _add_flow_edge(graph, first_scrobble + scrobble_index, sink, 1, 0.0)
    scrobble_keys = [(normalize_scrobble_text(scrobble.artist), normalize_scrobble_text(scrobble.track)) for scrobble in scrobbles]
    for play_index, play in enumerate(plays):
        play_key = (normalize_scrobble_text(play.artist), normalize_scrobble_text(play.track))
        for scrobble_index, scrobble in enumerate(scrobbles):
            distance = scrobble_time_distance(play, scrobble)
            if scrobble_keys[scrobble_index] == play_key and distance <= match_window:
                _add_flow_edge(graph, first_play + play_index, first_scrobble + scrobble_index, 1, distance)

    while True:
        distances = [float("inf")] * len(graph)
        previous_nodes = [-1] * len(graph)
        previous_edges = [-1] * len(graph)
        distances[source] = 0.0
        for _ in range(len(graph) - 1):
            changed = False
            for node, edges in enumerate(graph):
                if distances[node] == float("inf"):
                    continue
                for edge_index, edge in enumerate(edges):
                    candidate_distance = distances[node] + edge.cost
                    if edge.capacity > 0 and candidate_distance < distances[edge.to] - 1e-12:
                        distances[edge.to] = candidate_distance
                        previous_nodes[edge.to] = node
                        previous_edges[edge.to] = edge_index
                        changed = True
            if not changed:
                break
        if previous_nodes[sink] < 0:
            break
        node = sink
        while node != source:
            previous_node = previous_nodes[node]
            edge = graph[previous_node][previous_edges[node]]
            edge.capacity -= 1
            graph[node][edge.reverse].capacity += 1
            node = previous_node

    matches: List[tuple[int, int]] = []
    for play_index in range(play_count):
        for edge in graph[first_play + play_index]:
            if first_scrobble <= edge.to < sink and edge.capacity == 0:
                matches.append((play_index, edge.to - first_scrobble))
                break
    return matches


# Compares recent completed Spotify plays with Last.fm and returns trailing unmatched evidence
def evaluate_scrobble_health(spotify_plays: Sequence[SpotifyPlay], lastfm_scrobbles: Sequence[LastfmScrobble], now: Optional[float] = None, dead_period: Optional[int] = None, min_unmatched: Optional[int] = None, match_window: Optional[int] = None, lookback: Optional[int] = None) -> ScrobbleHealthEvaluation:
    current_time = time.time() if now is None else now
    selected_dead_period = SCROBBLE_HEALTH_DEAD_PERIOD if dead_period is None else dead_period
    selected_min_unmatched = SCROBBLE_HEALTH_MIN_UNMATCHED if min_unmatched is None else min_unmatched
    selected_match_window = SCROBBLE_HEALTH_MATCH_WINDOW if match_window is None else match_window
    selected_lookback = SCROBBLE_HEALTH_LOOKBACK if lookback is None else lookback
    cutoff = current_time - selected_lookback
    recent_plays = sorted((play for play in spotify_plays if play.played_at >= cutoff), key=lambda play: play.played_at)
    recent_scrobbles = sorted((scrobble for scrobble in lastfm_scrobbles if scrobble.played_at >= cutoff - selected_match_window), key=lambda scrobble: scrobble.played_at)
    if not recent_plays:
        latest_lastfm = max((scrobble.played_at for scrobble in recent_scrobbles), default=0)
        return ScrobbleHealthEvaluation("idle", latest_lastfm_at=latest_lastfm)
    matched_indexes = match_scrobble_plays(recent_plays, recent_scrobbles, selected_match_window)
    matched_play_indexes = {play_index for play_index, _ in matched_indexes}
    matched_pairs = [(recent_plays[play_index], recent_scrobbles[scrobble_index]) for play_index, scrobble_index in matched_indexes]
    latest_match_at = max((recent_plays[index].played_at for index in matched_play_indexes), default=0)
    unmatched = tuple(play for index, play in enumerate(recent_plays) if index not in matched_play_indexes and play.played_at > latest_match_at)
    latest_spotify = recent_plays[-1].played_at
    latest_lastfm = max((scrobble.played_at for scrobble in recent_scrobbles), default=0)
    if not unmatched:
        status = "healthy"
    elif len(unmatched) >= selected_min_unmatched and current_time - unmatched[0].played_at >= selected_dead_period:
        status = "broken"
    else:
        status = "suspect"
    return ScrobbleHealthEvaluation(status, unmatched, latest_match_at, latest_spotify, latest_lastfm, tuple(matched_pairs))


# Formats one play timestamp in the machine's local timezone for Doctor output
def format_scrobble_history_timestamp(timestamp: float) -> str:
    try:
        return datetime.fromtimestamp(timestamp).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    except (OSError, OverflowError, ValueError):
        return f"timestamp {timestamp:g}"


# Renders recent Spotify and Last.fm histories with the comparison result for verbose Doctor output
def render_scrobble_history_comparison(spotify_plays: Sequence[SpotifyPlay], lastfm_scrobbles: Sequence[LastfmScrobble], evaluation: ScrobbleHealthEvaluation, limit: int = 10, now: Optional[float] = None) -> str:
    current_time = time.time() if now is None else now
    cutoff = current_time - SCROBBLE_HEALTH_LOOKBACK
    recent_spotify = sorted((play for play in spotify_plays if play.played_at >= cutoff), key=lambda play: play.played_at, reverse=True)
    recent_lastfm = sorted((scrobble for scrobble in lastfm_scrobbles if scrobble.played_at >= cutoff - SCROBBLE_HEALTH_MATCH_WINDOW), key=lambda scrobble: scrobble.played_at, reverse=True)
    matched_scrobbles = {play: scrobble for play, scrobble in evaluation.matches}
    selected_limit = max(1, limit)
    lines = ["Recent history comparison", f"Comparison period: last {display_time(SCROBBLE_HEALTH_LOOKBACK)}", f"Timestamp matching tolerance: {display_time(SCROBBLE_HEALTH_MATCH_WINDOW)}", "Timestamp note: Spotify and Last.fm may record different points in the same track's playback.", "", f"Spotify recently played (showing {min(len(recent_spotify), selected_limit)} of {len(recent_spotify)} considered):"]
    if recent_spotify:
        for play in recent_spotify[:selected_limit]:
            matched = matched_scrobbles.get(play)
            status = "MATCHED" if matched is not None else "NOT MATCHED"
            lines.append(f"[{status}] {format_scrobble_history_timestamp(play.played_at)} | {play.artist} - {play.track}")
            if matched is not None:
                lines.append(f"          Last.fm timestamp: {format_scrobble_history_timestamp(matched.played_at)}")
    else:
        lines.append("No completed Spotify plays were returned for this comparison period.")
    lines.extend(("", f"Last.fm recent scrobbles (showing {min(len(recent_lastfm), selected_limit)} of {len(recent_lastfm)} considered):"))
    if recent_lastfm:
        for scrobble in recent_lastfm[:selected_limit]:
            lines.append(f"{format_scrobble_history_timestamp(scrobble.played_at)} | {scrobble.artist} - {scrobble.track}")
    else:
        lines.append("No completed Last.fm scrobbles were returned for this comparison period.")
    return sanitize_error_text("\n".join(lines))


# Returns the display label for a scrobble comparison result
def scrobble_health_status_label(status: str) -> str:
    return {"idle": "Idle", "healthy": "Scrobbles matched", "suspect": "Waiting", "broken": "Missing scrobbles"}.get(status, "Unknown")


# Loads persisted scrobble alert history while ignoring malformed or unsupported data
def load_scrobble_health_state(path: Union[str, Path]) -> dict:
    # Legacy identifiers preserve reminder history and pending deliveries across upgrades
    default_state = {"status": "unknown", "last_notification_at": 0.0, "last_notification_attempt_at": 0.0, "pending_notification": "", "broken_since": 0.0, "broken_latest_spotify_at": 0.0}
    state_path = Path(path)
    if not state_path.is_file():
        return default_state
    try:
        payload = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return default_state
    if not isinstance(payload, dict):
        return default_state
    state = dict(default_state)
    discarded: List[str] = []
    if payload.get("status") in ("unknown", "idle", "healthy", "suspect", "broken"):
        state["status"] = payload["status"]
    if payload.get("pending_notification") in ("", "outage", "outage_reminder", "recovery"):
        state["pending_notification"] = payload["pending_notification"]
    if state["pending_notification"]:
        pending_email = payload.get("pending_email")
        pending_webhook = payload.get("pending_webhook")
        if isinstance(pending_email, bool) and isinstance(pending_webhook, bool):
            state["pending_email"] = pending_email
            state["pending_webhook"] = pending_webhook
    # Non-finite evidence timestamps would prevent any newer match from clearing the previous alert
    for key in ("last_notification_at", "last_notification_attempt_at", "broken_since", "broken_latest_spotify_at"):
        value = payload.get(key)
        if isinstance(value, (int, float)) and finite_number(value) and value >= 0:
            state[key] = float(value)
        elif value is not None:
            discarded.append(key)
    if discarded:
        print(f"* Warning: the scrobble health state file '{state_path}' holds unusable values for {', '.join(discarded)}, so those start again from zero\n")
    return state


# Writes the scrobble health state atomically with owner-only permissions
def save_scrobble_health_state(path: Union[str, Path], state: dict) -> None:
    state_path = Path(path).expanduser()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temp_name = ""
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=state_path.parent, prefix=f".{state_path.name}.", delete=False) as temp_file:
            json.dump(state, temp_file, sort_keys=True)
            temp_file.write("\n")
            temp_name = temp_file.name
        os.chmod(temp_name, 0o600)
        os.replace(temp_name, state_path)
    finally:
        if temp_name and os.path.exists(temp_name):
            Path(temp_name).unlink()


# Advances alert history and identifies whether missing-scrobble or resumed-scrobbling notifications are due
def transition_scrobble_health_state(state: dict, evaluation: ScrobbleHealthEvaluation, now: Optional[float] = None, repeat_interval: Optional[int] = None) -> tuple[dict, str]:
    current_time = time.time() if now is None else now
    selected_repeat = SCROBBLE_HEALTH_REPEAT_INTERVAL if repeat_interval is None else repeat_interval
    next_state = dict(state)
    previous_status = state.get("status", "unknown")
    pending_notification = str(state.get("pending_notification", ""))
    previous_pending_notification = pending_notification
    if evaluation.status == "broken":
        if previous_status != "broken":
            next_state["broken_since"] = current_time
            pending_notification = "outage"
            next_state["last_notification_attempt_at"] = 0.0
        elif not pending_notification and selected_repeat > 0 and float(state.get("last_notification_at", 0)) > 0 and current_time - float(state.get("last_notification_at", 0)) >= selected_repeat:
            pending_notification = "outage_reminder"
            next_state["last_notification_attempt_at"] = 0.0
        next_state["status"] = "broken"
        next_state["broken_latest_spotify_at"] = max(float(state.get("broken_latest_spotify_at", 0)), evaluation.latest_spotify_at)
    elif previous_status == "broken":
        confirmed_recovery = evaluation.status == "healthy" and evaluation.latest_match_at > float(state.get("broken_latest_spotify_at", 0))
        if confirmed_recovery:
            next_state.update({"status": "healthy", "broken_since": 0.0, "broken_latest_spotify_at": 0.0})
            pending_notification = "recovery"
            next_state["last_notification_attempt_at"] = 0.0
    else:
        next_state["status"] = evaluation.status
    next_state["pending_notification"] = pending_notification
    if pending_notification != previous_pending_notification:
        next_state.pop("pending_email", None)
        next_state.pop("pending_webhook", None)
    action = pending_notification
    if action in ("outage", "outage_reminder") and evaluation.status != "broken":
        action = ""
    return next_state, action


# Resolves which configured scrobble-health channels still need the pending alert
def pending_scrobble_health_notification_channels(state: dict) -> tuple[bool, bool]:
    email_enabled = bool(SCROBBLE_HEALTH_NOTIFICATION)
    webhook_enabled = webhook_event_enabled("scrobble_health")
    if "pending_email" not in state and "pending_webhook" not in state:
        return email_enabled, webhook_enabled
    return bool(state.get("pending_email")) and email_enabled, bool(state.get("pending_webhook")) and webhook_enabled


# Records one notification attempt while keeping each failed delivery channel pending for the next check
def record_scrobble_health_notification(state: dict, action: str, selected_channels: tuple[bool, bool], successful_channels: tuple[bool, bool], now: Optional[float] = None) -> dict:
    next_state = dict(state)
    if not action:
        return next_state
    current_time = time.time() if now is None else now
    email_selected, webhook_selected = selected_channels
    email_succeeded, webhook_succeeded = successful_channels
    pending_email = email_selected and not email_succeeded
    pending_webhook = webhook_selected and not webhook_succeeded
    next_state["last_notification_attempt_at"] = current_time
    if pending_email or pending_webhook:
        next_state["pending_email"] = pending_email
        next_state["pending_webhook"] = pending_webhook
    else:
        next_state["last_notification_at"] = current_time
        if next_state.get("pending_notification") == action:
            next_state["pending_notification"] = ""
        next_state.pop("pending_email", None)
        next_state.pop("pending_webhook", None)
    return next_state


# Sends one missing-scrobble or resumed-scrobbling notification and reports each selected channel's result
def send_scrobble_health_notification(username: str, evaluation: ScrobbleHealthEvaluation, action: str, selected_channels: Optional[tuple[bool, bool]] = None, report_event: bool = True) -> tuple[bool, bool]:
    profile_url = f"https://www.last.fm/user/{quote(username, safe='')}"
    settings_url = "https://www.last.fm/settings/applications"
    notification_timestamp = get_cur_ts()
    if action == "recovery":
        subject = f"Spotify scrobbles are appearing on Last.fm again for {username}"
        message = f"Spotify scrobbles are appearing on Last.fm again for {username}.\n\nProfile: {profile_url}"
        message_html = f"Spotify scrobbles are appearing on Last.fm again for <b>{html_text(username)}</b>.<br><br>Profile: {profile_url}"
        ntfy_tags = "white_check_mark,musical_note"
    else:
        count = len(evaluation.unmatched)
        oldest = get_date_from_ts(evaluation.unmatched[0].played_at) if evaluation.unmatched else "unknown"
        recent_missing = evaluation.unmatched[-5:]
        examples = "\n".join(f"- {get_date_from_ts(play.played_at)} | {play.artist} - {play.track}" for play in recent_missing)
        examples_html = "<br>".join(f"- {html_text(get_date_from_ts(play.played_at))} | <b>{html_text(play.artist)} - {html_text(play.track)}</b>" for play in recent_missing)
        examples_heading = f"{len(recent_missing)} most recent missing plays:" if count > len(recent_missing) else "Missing plays:"
        reminder = "Reminder: " if action == "outage_reminder" else ""
        subject = f"Spotify plays missing from Last.fm for {username}"
        play_description = "completed Spotify play was" if count == 1 else "consecutive completed Spotify plays were"
        message = f"{reminder}{count} {play_description} not found on Last.fm for {username}. Earliest missing play in this comparison: {oldest}.\n\n{examples_heading}\n{examples}\n\nScrobbles may be delayed or Spotify Scrobbling may be disconnected. Check whether Spotify Scrobbling is connected in your Last.fm settings: {settings_url}\nLast.fm profile: {profile_url}"
        message_html = f"{html_text(reminder)}<b>{count}</b> {html_text(play_description)} not found on Last.fm for <b>{html_text(username)}</b>. Earliest missing play in this comparison: <b>{html_text(oldest)}</b>.<br><br><b>{html_text(examples_heading)}</b><br>{examples_html}<br><br>Scrobbles may be delayed or Spotify Scrobbling may be disconnected. Check whether Spotify Scrobbling is connected in your Last.fm settings: {settings_url}<br>Last.fm profile: {profile_url}"
        ntfy_tags = "warning,musical_note"
    body = f"{message}\n\nTimestamp: {notification_timestamp}"
    body_html = html_email_body(f"{html_autolink_urls(message_html)}<br><br>Timestamp: {html_text(notification_timestamp)}")
    email_selected, webhook_selected = selected_channels if selected_channels is not None else (bool(SCROBBLE_HEALTH_NOTIFICATION), webhook_event_enabled("scrobble_health"))
    if report_event:
        print(f"* {message}")
    elif email_selected or webhook_selected:
        channels = [name for selected, name in ((email_selected, "email"), (webhook_selected, webhook_provider_display_name())) if selected]
        print(f"* Retrying the pending scrobble alert via {' and '.join(channels)}.")
    successful_channels = send_notification_channels("scrobble_health", subject, body, body_html, email_enabled=email_selected, webhook_enabled=webhook_selected, ntfy_priority=4, ntfy_tags=ntfy_tags)
    if report_event or email_selected or webhook_selected:
        print(f"Next check in {display_time(SCROBBLE_HEALTH_CHECK_INTERVAL)}.")
        print_cur_ts("\nTimestamp:\t\t\t")
    return successful_channels


# Runs the continuous Spotify-to-Last.fm scrobble health comparison
def spotify_monitor_scrobble_health(username: str, state_path: Union[str, Path], spotify_account: Optional[Tuple[str, str]] = None) -> None:
    state = load_scrobble_health_state(state_path)
    operational_error_alert = ErrorAlertState()
    # Throttles a lasting failure to one report plus the liveness reminder, the cadence Friend Activity uses
    operational_outage = OutageReporter()
    # Both sides of the comparison are named in an alert, so a Spotify failure is not read against the Last.fm profile
    spotify_account_id, spotify_account_name = spotify_get_scrobble_account() if spotify_account is None else spotify_account
    alert_target = ScrobbleTarget(username, spotify_account_id, spotify_account_name)
    first_successful_check = True
    previous_status = None
    alive_counter = 0
    # The shared liveness interval counted in scrobble health checks, which run on their own interval
    liveness_after = max(1, -(-LIVENESS_CHECK_INTERVAL // SCROBBLE_HEALTH_CHECK_INTERVAL)) if LIVENESS_CHECK_INTERVAL and SCROBBLE_HEALTH_CHECK_INTERVAL else 0
    print(f"* Scrobble health monitoring started for Last.fm profile {username}.")
    print(f"* Checking now then every {display_time(SCROBBLE_HEALTH_CHECK_INTERVAL)}. Press Ctrl+C to stop.")
    print_cur_ts("\nTimestamp:\t\t\t")
    mark_monitoring_started()
    while True:
        try:
            if first_successful_check:
                print("* Running scrobble health check ...", flush=True)
            else:
                debug_print("Starting scrobble health check", user=username, interval=display_time(SCROBBLE_HEALTH_CHECK_INTERVAL))
            spotify_plays = spotify_get_recent_plays()
            lastfm_scrobbles = lastfm_get_recent_scrobbles(username, LASTFM_API_KEY)
            # Announced before the comparison result, since a closed outage is its own report and the alert
            # goes to the channels that carried the failure so a reader is not left waiting for an all clear
            outage_lasted = operational_outage.recovered()
            if outage_lasted is not None:
                debug_print("Scrobble health recovered", user=username, streak=operational_outage.failures, alerted=operational_error_alert.advice is not None)
                print_outage_recovery(alert_target, outage_lasted, operational_error_alert, SCROBBLE_HEALTH_MODE_LABEL)
                operational_error_alert.reset()
            evaluation = evaluate_scrobble_health(spotify_plays, lastfm_scrobbles)
            next_state, action = transition_scrobble_health_state(state, evaluation)
            event_reported = False
            if action:
                selected_channels = pending_scrobble_health_notification_channels(next_state)
                delivery_retry = action == state.get("pending_notification") and ("pending_email" in state or "pending_webhook" in state or bool(state.get("last_notification_attempt_at")))
                event_reported = not delivery_retry
                successful_channels = send_scrobble_health_notification(username, evaluation, action, selected_channels, report_event=event_reported)
                next_state = record_scrobble_health_notification(next_state, action, selected_channels, successful_channels)
            if next_state != state:
                save_scrobble_health_state(state_path, next_state)
                state = next_state
            unmatched_count = len(evaluation.unmatched)
            play_word = "play" if unmatched_count == 1 else "plays"
            missing_verb = "has" if unmatched_count == 1 else "have"
            match_verb = "was" if unmatched_count == 1 else "were"
            threshold_verb = "meets" if unmatched_count == 1 else "meet"
            result_label = scrobble_health_status_label(evaluation.status)
            if evaluation.status == "idle":
                result = f"No completed Spotify plays in the last {display_time(SCROBBLE_HEALTH_LOOKBACK)}. Nothing to compare with Last.fm."
            elif evaluation.status == "healthy":
                result = "Recent Spotify plays were found on Last.fm."
            elif evaluation.status == "suspect":
                result = f"{unmatched_count} recent Spotify {play_word} {missing_verb} not appeared on Last.fm yet, but the alert threshold has not been reached."
            else:
                result = f"{unmatched_count} consecutive Spotify {play_word} {match_verb} not found on Last.fm and {threshold_verb} the alert threshold."
            result_message = f"Scrobble health result: {result_label}. {result} Next check in {display_time(SCROBBLE_HEALTH_CHECK_INTERVAL)}."
            debug_print("Completed scrobble health check", user=username, status=result_label, unmatched=unmatched_count, next=display_time(SCROBBLE_HEALTH_CHECK_INTERVAL))
            if event_reported:
                alive_counter = 0
            elif first_successful_check:
                print(f"* {result_message}")
                print_cur_ts("\nTimestamp:\t\t\t")
            elif evaluation.status != previous_status and evaluation.status != "suspect":
                # Unchanged comparison results are left to debug and the liveness banner
                verbose_print(result_message)
                if VERBOSE_MODE:
                    print_cur_ts("\nTimestamp:\t\t\t")
            else:
                alive_counter += 1
                if liveness_after and alive_counter >= liveness_after:
                    print_liveness_banner(f"Scrobble health monitor running for {username}. Current result: {result_label}.")
                    alive_counter = 0
            # Waiting stays quiet so a delayed scrobble does not announce the same result twice
            if evaluation.status != "suspect":
                previous_status = evaluation.status
            first_successful_check = False
            time.sleep(SCROBBLE_HEALTH_CHECK_INTERVAL)
        except Exception as exc:
            recovery_advice = classify_recovery_error(exc, "scrobble_health", detail=f"Scrobble health check failed: {sanitize_error_text(exc)}")
            # A failure that has not changed is left to the liveness cadence rather than repeated every check
            outage_outcome = operational_outage.failed(recovery_advice)
            if outage_outcome == "full":
                print(render_recovery_error(RecoveryError(recovery_advice, exc), retry_note=f"retrying in {display_time(SPOTIFY_ERROR_INTERVAL)}"))
            elif outage_outcome == "changed":
                print_outage_change(alert_target, recovery_advice)
            elif outage_outcome == "reminder":
                print_outage_liveness(alert_target, recovery_advice, operational_outage.since, operational_outage.failures, close=False)
            # A retried alert can reach the screen on a check the outage reporter keeps quiet, and a delivery
            # line with nothing under it reads as a run that stopped there
            delivery_reported = send_failure_alert(recovery_advice, alert_target, SPOTIFY_ERROR_INTERVAL, operational_outage, operational_error_alert, SCROBBLE_HEALTH_MODE_LABEL)
            # The reminder closes last so the delivery lines it carries stay inside the report rather than
            # landing under the separator that ended it
            if outage_outcome == "reminder":
                print_cur_ts("Liveness check, timestamp:\t")
            elif outage_outcome in ("full", "changed") or delivery_reported:
                print_cur_ts("Timestamp:\t\t\t")
            time.sleep(SPOTIFY_ERROR_INTERVAL)


# -------------------------------------------------------
# Supporting functions when token source is set to client
# -------------------------------------------------------

# Returns random Spotify client user agent string
def get_random_spotify_user_agent() -> str:
    os_choice = random.choice(['windows', 'mac', 'linux'])

    if os_choice == 'windows':
        build = random.randint(120000000, 130000000)
        arch = random.choice(['Win32', 'Win32_x86_64'])
        device = random.choice(['desktop', 'laptop'])
        return f"Spotify/{build} {arch}/0 (PC {device})"

    elif os_choice == 'mac':
        build = random.randint(120000000, 130000000)
        arch = random.choice(['OSX_ARM64', 'OSX_X86_64'])
        major = random.randint(10, 15)
        minor = random.randint(0, 7)
        patch = random.randint(0, 5)
        os_version = f"OS X {major}.{minor}.{patch}"
        if arch == 'OSX_ARM64':
            bracket = f"[arm {random.randint(1, 3)}]"
        else:
            bracket = "[x86_64]"
        return f"Spotify/{build} {arch}/{os_version} {bracket}"

    else:  # linux
        build = random.randint(120000000, 130000000)
        arch = random.choice(['Linux; x86_64', 'Linux; x86'])
        return f"Spotify/{build} ({arch})"


# Encodes an integer using Protobuf varint format
def encode_varint(value):
    result = bytearray()
    while value > 0x7F:
        result.append((value & 0x7F) | 0x80)
        value //= 128
    result.append(value)
    return bytes(result)


# Encodes a string field with the given tag
def encode_string_field(tag, value):
    key = encode_varint((tag << 3) | 2)  # wire type 2 (length-delimited)
    value_bytes = value.encode('utf-8')
    length = encode_varint(len(value_bytes))
    return key + length + value_bytes


# Encodes a nested message field with the given tag
def encode_nested_field(tag, nested_bytes):
    key = encode_varint((tag << 3) | 2)
    length = encode_varint(len(nested_bytes))
    return key + length + nested_bytes


# Builds the Spotify Protobuf login request body
def build_spotify_auth_protobuf(device_id, system_id, user_uri_id, refresh_token):
    """
    {
      1: {
           1: "device_id",
           2: "system_id"
         },
      100: {
           1: "user_uri_id",
           2: "refresh_token"
         }
    }
    """
    device_info_msg = encode_string_field(1, device_id) + encode_string_field(2, system_id)
    field_device_info = encode_nested_field(1, device_info_msg)

    user_auth_msg = encode_string_field(1, user_uri_id) + encode_string_field(2, refresh_token)
    field_user_auth = encode_nested_field(100, user_auth_msg)

    return field_device_info + field_user_auth


# Reads a varint from data starting at index
def read_varint(data, index):
    shift = 0
    result = 0
    bytes_read = 0
    while True:
        b = data[index]
        result |= ((b & 0x7F) << shift)
        bytes_read += 1
        index += 1
        if not (b & 0x80):
            break
        shift += 7
    return result, bytes_read


# Parses Spotify Protobuf login response
def parse_protobuf_message(data):
    index = 0
    result = {}
    while index < len(data):
        try:
            key, key_len = read_varint(data, index)
        except IndexError:
            break
        index += key_len
        tag = key >> 3
        wire_type = key & 0x07
        if wire_type == 2:  # length-delimited
            length, len_len = read_varint(data, index)
            index += len_len
            raw_value = data[index:index + length]
            index += length
            # If the first byte is a control character (e.g. 0x0A) assume nested
            if raw_value and raw_value[0] < 0x20:
                value = parse_protobuf_message(raw_value)
            else:
                try:
                    value = raw_value.decode('utf-8')
                except UnicodeDecodeError:
                    value = raw_value
            result[tag] = value
        elif wire_type == 0:  # varint
            value, var_len = read_varint(data, index)
            index += var_len
            result[tag] = value
        else:
            break
    return result  # dictionary mapping tags to values


# Parses the Protobuf-encoded login request body file (as dumped for example by Proxyman) and returns a tuple:
# (device_id, system_id, user_uri_id, refresh_token)
def parse_login_request_body_file(file_path):
    """Read the login fields documented by build_spotify_auth_protobuf."""
    with open(file_path, "rb") as f:
        data = f.read()
    parsed = parse_protobuf_message(data)

    device_id = None
    system_id = None
    user_uri_id = None
    refresh_token = None

    if 1 in parsed:
        device_info = parsed[1]
        if isinstance(device_info, dict):
            device_id = device_info.get(1)
            system_id = device_info.get(2)
        else:
            pass

    if 100 in parsed:
        user_auth = parsed[100]
        if isinstance(user_auth, dict):
            user_uri_id = user_auth.get(1)
            refresh_token = user_auth.get(2)

    protobuf_fields = {
        "device_id": device_id,
        "system_id": system_id,
        "user_uri_id": user_uri_id,
        "refresh_token": refresh_token,
    }

    protobuf_missing_fields = [name for name, value in protobuf_fields.items() if value is None]

    if protobuf_missing_fields:
        missing_str = ", ".join(protobuf_missing_fields)
        raise Exception(f"Following fields could not be extracted: {missing_str}")

    return device_id, system_id, user_uri_id, refresh_token


# Recursively flattens nested dictionaries or lists into a single string
def deep_flatten(value):
    if isinstance(value, dict):
        return "".join(deep_flatten(v) for k, v in sorted(value.items()))
    elif isinstance(value, list):
        return "".join(deep_flatten(item) for item in value)
    else:
        return str(value)


# Returns the input if it's a dict, parses as Protobuf it if it's bytes or returns an empty dict otherwise
def ensure_dict(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, (bytes, bytearray)):
        try:
            return parse_protobuf_message(value)
        except Exception:
            return {}
    return {}


# Parses the Protobuf-encoded client token request body file (as dumped for example by Proxyman) and returns a tuple:
# (app_version, device_id, system_id, cpu_arch, os_build, platform, os_major, os_minor, client_model)
def parse_clienttoken_request_body_file(file_path):
    """
        1: 1 (const)
        2: {
          1: "app_version"
          2: "device_id"
          3: {
            1: {
              4: {
                1: "cpu_arch"
                3: "os_build"
                4: "platform"
                5: "os_major"
                6: "os_minor"
                8: "client_model"
              }
            }
            2: "system_id"
          }
        }
    """

    with open(file_path, "rb") as f:
        data = f.read()

    root = ensure_dict(parse_protobuf_message(data).get(2))

    app_version = root.get(1)
    device_id = root.get(2)

    nested_3 = ensure_dict(root.get(3))
    nested_1 = ensure_dict(nested_3.get(1))
    nested_4 = ensure_dict(nested_1.get(4))

    cpu_arch = nested_4.get(1)
    os_build = nested_4.get(3)
    platform = nested_4.get(4)
    os_major = nested_4.get(5)
    os_minor = nested_4.get(6)
    client_model = nested_4.get(8)

    system_id = nested_3.get(2)

    required = {
        "app_version": app_version,
        "device_id": device_id,
        "system_id": system_id,
    }
    missing = [k for k, v in required.items() if v is None]
    if missing:
        raise Exception(f"Could not extract fields: {', '.join(missing)}")

    return (app_version, device_id, system_id, cpu_arch, os_build, platform, os_major, os_minor, client_model)


# Converts Spotify user agent string to Protobuf app_version string
# For example: 'Spotify/126200580 Win32_x86_64/0 (PC desktop)' to '1.2.62.580.g<random-hex>'
def ua_to_app_version(user_agent: str) -> str:

    m = re.search(r"Spotify/(\d{5,})", user_agent)
    if not m:
        raise ValueError(f"User-Agent missing build number: {user_agent!r}")

    digits = m.group(1)
    if len(digits) < 5:
        raise ValueError(f"Build number too short: {digits}")

    major = digits[0]
    minor = digits[1]
    patch = str(int(digits[2:4]))
    build = str(int(digits[4:]))
    suffix = secrets.token_hex(4)

    return f"{major}.{minor}.{patch}.{build}.g{suffix}"


# Builds the Protobuf client token request body
def build_clienttoken_request_protobuf(app_version, device_id, system_id, cpu_arch=10, os_build=19045, platform=2, os_major=9, os_minor=9, client_model=34404):
    """Encode the field layout documented by parse_clienttoken_request_body_file."""

    leaf = (
        encode_varint((1 << 3) | 0) + encode_varint(cpu_arch) + encode_varint((3 << 3) | 0) + encode_varint(os_build) + encode_varint((4 << 3) | 0) + encode_varint(platform) + encode_varint((5 << 3) | 0) + encode_varint(os_major) + encode_varint((6 << 3) | 0) + encode_varint(os_minor) + encode_varint((8 << 3) | 0) + encode_varint(client_model))

    msg_4 = encode_nested_field(4, leaf)
    msg_1 = encode_nested_field(1, msg_4)
    msg_3 = msg_1 + encode_string_field(2, system_id)

    payload = (encode_string_field(1, app_version) + encode_string_field(2, device_id) + encode_nested_field(3, msg_3))

    root = (encode_varint((1 << 3) | 0) + encode_varint(1) + encode_nested_field(2, payload))

    return root


# Fetches Spotify access token based on provided device_id, system_id, user_uri_id, refresh_token and client_token value
def spotify_get_access_token_from_client(device_id, system_id, user_uri_id, refresh_token, client_token):
    global SP_CACHED_ACCESS_TOKEN, SP_CACHED_REFRESH_TOKEN, SP_ACCESS_TOKEN_EXPIRES_AT

    # Trusted on its cached expiry rather than probed every cycle. A token Spotify rejects early surfaces
    # as a 401 from the actual request, which clears this cache so the next cycle refreshes it
    if SP_CACHED_ACCESS_TOKEN and time.time() < SP_ACCESS_TOKEN_EXPIRES_AT:
        debug_print("Using cached Spotify access token (client source)")
        return SP_CACHED_ACCESS_TOKEN

    if not client_token:
        raise Exception("Client token is missing")

    if SP_CACHED_REFRESH_TOKEN:
        debug_print("Using cached refresh token for client auth flow")
        refresh_token = SP_CACHED_REFRESH_TOKEN

    protobuf_body = build_spotify_auth_protobuf(device_id, system_id, user_uri_id, refresh_token)

    parsed_url = urlparse(LOGIN_URL)
    host = parsed_url.netloc
    origin = f"{parsed_url.scheme}://{parsed_url.netloc}"

    headers = {
        "Host": host,
        "Connection": "keep-alive",
        "Content-Type": "application/x-protobuf",
        "User-Agent": USER_AGENT,
        "X-Retry-Count": "0",
        "Client-Token": client_token,
        "Origin": origin,
        "Accept-Language": "en-Latn-GB,en-GB;q=0.9,en;q=0.8",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Dest": "empty",
        "Accept-Encoding": "gzip, deflate, br, zstd"
    }

    alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)
    try:
        debug_print("HTTP POST", url=LOGIN_URL, context="client auth", headers=sanitize_debug_headers(headers), payload_len=len(protobuf_body))
        response = req.post(LOGIN_URL, headers=headers, data=protobuf_body, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        debug_print("HTTP POST", url=LOGIN_URL, context="client auth", status=response.status_code)
    except TimeoutException as e:
        debug_print("HTTP POST", url=LOGIN_URL, context="client auth", outcome="failed", reason="timeout", error=f"{type(e).__name__}: {e}")
        raise Exception(f"spotify_get_access_token_from_client() network request timeout after {display_time(FUNCTION_TIMEOUT + 2)}: {e}")
    except Exception as e:
        debug_print("HTTP POST", url=LOGIN_URL, context="client auth", outcome="failed", error=f"{type(e).__name__}: {e}")
        raise Exception(f"spotify_get_access_token_from_client() network request error: {e}")
    finally:
        _restore_timeout_alarm(alarm_state)

    if response.status_code != 200:
        if response.headers.get("client-token-error") == "INVALID_CLIENTTOKEN":
            raise Exception(f"Request failed with status {response.status_code}: invalid client token")
        elif response.headers.get("client-token-error") == "EXPIRED_CLIENTTOKEN":
            raise Exception(f"Request failed with status {response.status_code}: expired client token")

        try:
            error_json = response.json()
        except ValueError:
            error_json = {}

        if error_json.get("error") == "invalid_grant":
            desc = error_json.get("error_description", "")
            if "refresh token" in desc.lower() and "revoked" in desc.lower():
                raise Exception(f"Request failed with status {response.status_code}: refresh token has been revoked")
            elif "refresh token" in desc.lower() and "expired" in desc.lower():
                raise Exception(f"Request failed with status {response.status_code}: refresh token has expired")
            elif "invalid refresh token" in desc.lower():
                raise Exception(f"Request failed with status {response.status_code}: refresh token is invalid")
            else:
                raise Exception(f"Request failed with status {response.status_code}: invalid grant during refresh")

        raise req.HTTPError(f"Spotify client login failed with HTTP {response.status_code}", response=response)

    parsed = parse_protobuf_message(response.content)
    # {1: {1: user_uri_id, 2: access_token, 3: refresh_token, 4: expires_in}}
    access_token_raw = None
    expires_in = 3600  # default
    if 1 in parsed and isinstance(parsed[1], dict):
        nested = parsed[1]
        access_token_raw = nested.get(2)
        user_uri_id = parsed[1].get(1)

        if 4 in nested:
            raw_expires = nested.get(4)
            if isinstance(raw_expires, (int, str, bytes)):
                try:
                    expires_in = int(raw_expires)
                except ValueError:
                    expires_in = 3600

    access_token = deep_flatten(access_token_raw) if access_token_raw else None

    if not access_token:
        raise Exception("Access token not found in response")

    SP_CACHED_ACCESS_TOKEN = access_token
    SP_CACHED_REFRESH_TOKEN = parsed[1].get(3)
    SP_ACCESS_TOKEN_EXPIRES_AT = time.time() + expires_in
    debug_print("Spotify access token refreshed", source="advanced client")
    return access_token


# Fetches fresh client token
def spotify_get_client_token(app_version, device_id, system_id, **device_overrides):
    global SP_CACHED_CLIENT_TOKEN, SP_CLIENT_TOKEN_EXPIRES_AT

    if SP_CACHED_CLIENT_TOKEN and time.time() < SP_CLIENT_TOKEN_EXPIRES_AT:
        debug_print("Using cached client token")
        return SP_CACHED_CLIENT_TOKEN

    body = build_clienttoken_request_protobuf(app_version, device_id, system_id, **device_overrides)

    headers = {
        "Host": "clienttoken.spotify.com",
        "Connection": "keep-alive",
        "Pragma": "no-cache",
        "Cache-Control": "no-cache, no-store, max-age=0",
        "Accept": "application/x-protobuf",
        "Content-Type": "application/x-protobuf",
        "User-Agent": USER_AGENT,
        "Origin": "https://clienttoken.spotify.com",
        "Accept-Language": "en-Latn-GB,en-GB;q=0.9,en;q=0.8",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Dest": "empty",
        "Accept-Encoding": "gzip, deflate, br, zstd",
    }

    alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)
    try:
        debug_print("HTTP POST", url=CLIENTTOKEN_URL, context="client token", app_version=app_version, device_overrides=device_overrides, payload_len=len(body))
        response = req.post(CLIENTTOKEN_URL, headers=headers, data=body, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        debug_print("HTTP POST", url=CLIENTTOKEN_URL, context="client token", status=response.status_code)
    except TimeoutException as e:
        debug_print("HTTP POST", url=CLIENTTOKEN_URL, context="client token", outcome="failed", reason="timeout", error=f"{type(e).__name__}: {e}")
        raise Exception(f"spotify_get_client_token() network request timeout after {display_time(FUNCTION_TIMEOUT + 2)}: {e}")
    except Exception as e:
        debug_print("HTTP POST", url=CLIENTTOKEN_URL, context="client token", outcome="failed", error=f"{type(e).__name__}: {e}")
        raise Exception(f"spotify_get_client_token() network request error: {e}")
    finally:
        _restore_timeout_alarm(alarm_state)

    if response.status_code != 200:
        raise req.HTTPError(f"Spotify client-token request failed with HTTP {response.status_code}", response=response)

    parsed = parse_protobuf_message(response.content)
    inner = parsed.get(2, {})
    client_token = deep_flatten(inner.get(1)) if inner.get(1) else None
    ttl = int(inner.get(3, 0)) or 1209600

    if not client_token:
        raise Exception("clienttoken response did not contain a token")

    SP_CACHED_CLIENT_TOKEN = client_token
    SP_CLIENT_TOKEN_EXPIRES_AT = time.time() + ttl
    debug_print("Client token refreshed successfully", ttl=f"{ttl}s")

    return client_token


# Fetches Spotify access token with automatic client token refresh
def spotify_get_access_token_from_client_auto(device_id, system_id, user_uri_id, refresh_token):
    client_token = None

    if all([
        CLIENTTOKEN_URL,
        APP_VERSION,
        CPU_ARCH is not None and CPU_ARCH > 0,
        OS_BUILD is not None and OS_BUILD > 0,
        PLATFORM is not None and PLATFORM > 0,
        OS_MAJOR is not None and OS_MAJOR > 0,
        OS_MINOR is not None and OS_MINOR > 0,
        CLIENT_MODEL is not None and CLIENT_MODEL > 0
    ]):
        debug_print("Attempting to refresh/get client token before client auth")
        client_token = spotify_get_client_token(app_version=APP_VERSION, device_id=device_id, system_id=system_id, cpu_arch=CPU_ARCH, os_build=OS_BUILD, platform=PLATFORM, os_major=OS_MAJOR, os_minor=OS_MINOR, client_model=CLIENT_MODEL)

    try:
        return spotify_get_access_token_from_client(device_id, system_id, user_uri_id, refresh_token, client_token)
    except Exception as e:
        err = str(e).lower()
        debug_print("Client auth", outcome="failed", error=f"{type(e).__name__}: {e}")
        if all([
            CLIENTTOKEN_URL,
            APP_VERSION,
            CPU_ARCH is not None and CPU_ARCH > 0,
            OS_BUILD is not None and OS_BUILD > 0,
            PLATFORM is not None and PLATFORM > 0,
            OS_MAJOR is not None and OS_MAJOR > 0,
            OS_MINOR is not None and OS_MINOR > 0,
            CLIENT_MODEL is not None and CLIENT_MODEL > 0
        ]) and ("invalid client token" in err or "expired client token" in err):
            global SP_CLIENT_TOKEN_EXPIRES_AT
            SP_CLIENT_TOKEN_EXPIRES_AT = 0
            debug_print("Client token invalid/expired, forcing refresh and retry")

            client_token = spotify_get_client_token(app_version=APP_VERSION, device_id=DEVICE_ID, system_id=SYSTEM_ID, cpu_arch=CPU_ARCH, os_build=OS_BUILD, platform=PLATFORM, os_major=OS_MAJOR, os_minor=OS_MINOR, client_model=CLIENT_MODEL)

            return spotify_get_access_token_from_client(device_id, system_id, user_uri_id, refresh_token, client_token)
        raise


# --------------------------------------------------------


# Applies the configured TLS policy to requests made by Spotipy
class SpotifyAuthSession(req.Session):
    # Overrides Spotipy's per-request verification argument before Requests merges settings
    def request(self, method, url, *args, **kwargs):
        kwargs["verify"] = VERIFY_SSL
        return super().request(method, url, *args, **kwargs)


# Fetches Spotify access token based on provided sp_client_id & sp_client_secret values (Client Credentials OAuth Flow)
def spotify_get_access_token_from_oauth_app(sp_client_id, sp_client_secret, use_file_cache=True):
    global SP_CACHED_OAUTH_APP_TOKEN, SPOTIPY_AVAILABLE, SPOTIPY_IMPORT_WARNING_SHOWN

    if not sp_client_id or not sp_client_secret:
        return None

    if SPOTIPY_AVAILABLE is False:
        if not SPOTIPY_IMPORT_WARNING_SHOWN:
            print("* Warning: Spotipy is unavailable. Install legacy OAuth support with `pip install 'spotify_monitor[legacy-oauth]'`")
            SPOTIPY_IMPORT_WARNING_SHOWN = True
        return None

    try:
        from spotipy.oauth2 import SpotifyClientCredentials
        from spotipy.cache_handler import CacheFileHandler, MemoryCacheHandler
    except ImportError:
        SPOTIPY_AVAILABLE = False
        if not SPOTIPY_IMPORT_WARNING_SHOWN:
            print("* Warning: Spotipy is unavailable. Install legacy OAuth support with `pip install 'spotify_monitor[legacy-oauth]'`")
            SPOTIPY_IMPORT_WARNING_SHOWN = True
        return None
    SPOTIPY_AVAILABLE = True

    if use_file_cache and SP_CACHED_OAUTH_APP_TOKEN and check_token_validity(SP_CACHED_OAUTH_APP_TOKEN, oauth_app=True):
        debug_print("Using cached OAuth app access token")
        return SP_CACHED_OAUTH_APP_TOKEN

    if SP_APP_TOKENS_FILE and use_file_cache:
        cache_handler = CacheFileHandler(cache_path=SP_APP_TOKENS_FILE)
    else:
        cache_handler = MemoryCacheHandler()

    session = SpotifyAuthSession()
    session.headers.update({'User-Agent': USER_AGENT})
    session.verify = VERIFY_SSL

    auth_manager = SpotifyClientCredentials(client_id=sp_client_id, client_secret=sp_client_secret, cache_handler=cache_handler, requests_session=session)  # type: ignore[arg-type]

    access_token = auth_manager.get_access_token(as_dict=False)
    if use_file_cache:
        SP_CACHED_OAUTH_APP_TOKEN = access_token
    debug_print("OAuth app access token refreshed successfully")

    return access_token


# Maps list contexts that stand for an artist page to that artist, as the Spotify web player does
def spotify_normalize_activity_context_uri(context_uri: str) -> str:
    # The live feed reports play from an artist's Popular section as this list instead of the artist URI the legacy feed used
    match = re.fullmatch(r"spotify:list:popular-release-segments-main-roles:artist_([A-Za-z0-9]{22})", context_uri)
    return f"spotify:artist:{match.group(1)}" if match else context_uri


# Converts the live feed to the friend shape while preserving its playback state
def spotify_normalize_listening_activity(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("entities"), list):
        raise ValueError("Spotify listening activity response is missing entities")
    friends = {}
    for item in payload["entities"]:
        if not isinstance(item, dict):
            raise ValueError("Spotify listening activity entity is malformed")
        entity = item.get("userEntity", item.get("followEntity"))
        if entity is None:
            continue
        if not isinstance(entity, dict):
            raise ValueError("Spotify listening activity user is malformed")
        uri = entity.get("uri")
        if not isinstance(uri, str) or not uri.startswith("spotify:user:"):
            continue
        user_id = resolve_target_user_id(uri, None)
        if not user_id:
            raise ValueError("Spotify listening activity user URI is malformed")
        activity = entity.get("activity")
        if activity is None:
            continue
        if not isinstance(activity, dict):
            raise ValueError("Spotify listening activity is malformed")
        track_uri = activity.get("entityUri")
        if not isinstance(track_uri, str) or not track_uri.startswith("spotify:track:"):
            continue
        if not re.fullmatch(r"spotify:track:[A-Za-z0-9]{22}", track_uri):
            raise ValueError("Spotify listening activity track URI is malformed")
        timestamp = activity.get("timestamp")
        try:
            parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00")) if isinstance(timestamp, str) else None
            if parsed is None or parsed.tzinfo is None:
                raise ValueError
            timestamp_ms = int(parsed.timestamp() * 1000)
            if timestamp_ms <= 0:
                raise ValueError
        except (ValueError, OverflowError, OSError) as exc:
            raise ValueError("Spotify listening activity timestamp is malformed") from exc
        is_playing = activity.get("isPlaying", False)
        if not isinstance(is_playing, bool):
            raise ValueError("Spotify listening activity playback state is malformed")
        context_uri = activity.get("contextUri", "")
        if not isinstance(context_uri, str):
            raise ValueError("Spotify listening activity context URI is malformed")
        context_uri = spotify_normalize_activity_context_uri(context_uri)
        friend = {"timestamp": timestamp_ms, "isPlaying": is_playing, "user": {"uri": uri, "name": user_id}, "track": {"uri": track_uri, "name": "", "artist": {"uri": "", "name": ""}, "album": {"uri": "", "name": ""}, "context": {"uri": context_uri, "name": ""}}}
        if uri not in friends or timestamp_ms > friends[uri]["timestamp"]:
            friends[uri] = friend
    if len(payload["entities"]) >= SPOTIFY_ACTIVITY_RESULT_LIMIT:
        verbose_notice(f"Listening activity reached the {SPOTIFY_ACTIVITY_RESULT_LIMIT}-entry request limit. Older activity may be absent")
    return {"friends": list(friends.values())}


# Fetches friends through the configured activity source, or through the given backend
def spotify_get_friends_json(access_token, backend: Optional[str] = None):
    backend = backend or FRIEND_ACTIVITY_BACKEND
    response = spotify_request_activity(access_token, SESSION, SP_CACHED_CLIENT_ID, USER_AGENT, backend)
    if response.status_code == 401:
        raise Exception("401 Unauthorized for url: " + spotify_activity_endpoint(backend)[0])
    response.raise_for_status()
    if response.status_code != 200:
        raise ValueError(f"Spotify activity returned unexpected HTTP {response.status_code}")
    friends_json = response.json()
    if not isinstance(friends_json, dict):
        raise ValueError("Spotify activity response is malformed")
    error_str = friends_json.get("error")
    if error_str:
        raise ValueError(error_str)
    if backend == "listening_activity":
        return spotify_normalize_listening_activity(friends_json)
    return friends_json


# Returns the name of the Friend Activity backend that is not selected
def other_activity_backend() -> str:
    return "buddylist" if live_activity_backend() else "listening_activity"


# Fetches the friends listed by the other Friend Activity backend, or None when that request fails
def spotify_get_other_backend_friends(access_token) -> Optional[dict]:
    try:
        return spotify_get_friends_json(access_token, backend=other_activity_backend())
    except Exception as exc:
        debug_print("Other backend lookup", outcome="failed", error=f"{type(exc).__name__}: {sanitize_error_text(exc)}")
        return None


# Reports whether one activity response lists the user, or None when there is no readable response
def activity_lists_user(friend_activity: Optional[dict], user_uri_id) -> Optional[bool]:
    if friend_activity is None or not user_uri_id:
        return None
    try:
        found, _ = spotify_get_friend_info(friend_activity, user_uri_id)
    except Exception:
        return None
    return bool(found)


# Reports whether the target appears in the other Friend Activity backend, or None when it could not be checked
def target_visible_in_other_backend(access_token, user_uri_id) -> Optional[bool]:
    if not access_token or not user_uri_id:
        return None
    return activity_lists_user(spotify_get_other_backend_friends(access_token), user_uri_id)


# Returns the instruction that switches monitoring to the given backend
def backend_switch_hint(backend: str) -> str:
    return f"Use --friend-activity-backend {backend} on each run or save FRIEND_ACTIVITY_BACKEND = \"{backend}\" in a configuration file you load"


# Explains how to save the backend choice or repeat it in the monitoring command
def backend_switch_fix(backend: str, target=None, config_path=None, env_path=None) -> str:
    config = config_path or active_config_path()
    env = env_path if env_path is not None else DOTENV_FILE or None
    command = _wizard_action_command(_wizard_install_method(), f"--friend-activity-backend {backend}", config, env, _wizard_command_targets(target, TARGET_USER_URI_ID)[1])
    setting = f'FRIEND_ACTIVITY_BACKEND = "{backend}"'
    if config and str(config).casefold() != "none":
        destination = Path(config).expanduser().resolve()
        return f"Save {setting} in '{destination}' for future runs.\nOr use this command each time you start monitoring (does not change the configuration file):\n  {command}"
    notice = "Configuration loading is disabled by --config-file none.\n" if config else ""
    return f"Use this command each time you start monitoring:\n  {command}\n{notice}To save this choice, create or select a configuration file, set {setting} and load it with --config-file PATH"


# Returns the user IDs named in one activity response
def activity_user_ids(friend_activity) -> set:
    return {str(friend["user"]["uri"]).split("spotify:user:", 1)[-1] for friend in friend_activity.get("friends", []) if isinstance(friend, dict) and isinstance(friend.get("user"), dict) and friend["user"].get("uri")}


# Returns the display names that one activity response carries, keyed by user ID
def activity_user_names(friend_activity) -> dict:
    names = {}
    for friend in friend_activity.get("friends", []):
        user = friend.get("user") if isinstance(friend, dict) else None
        if isinstance(user, dict) and user.get("uri") and isinstance(user.get("name"), str):
            names[str(user["uri"]).split("spotify:user:", 1)[-1]] = user["name"].strip()
    return names


# Names a user as "Name (user ID)", looking up the profile name when the known one is missing or repeats the ID
def spotify_user_label(user_id, access_token, name="") -> AlertTarget:
    # The live feed carries no names, so a name equal to the ID usually means none was resolved yet
    if access_token and (not name or name == user_id):
        name = spotify_activity_metadata("user", "spotify:user:" + user_id, access_token)
    return AlertTarget(user_id, name)


# Formats users as a sorted list of "Name (user ID)" labels, or the user ID alone when the name is unknown or the same
def format_activity_users(user_ids, names, access_token) -> str:
    return ", ".join(sorted((str(spotify_user_label(user_id, access_token, names.get(user_id, ""))) for user_id in user_ids), key=str.casefold))


# Prints the users that only one of the two Friend Activity backends lists, since each can show users the other omits
def print_other_backend_friends(friend_activity, access_token) -> None:
    other_backend = other_activity_backend()
    try:
        other_friends = spotify_get_friends_json(access_token, backend=other_backend)
    except Exception as exc:
        # The comparison is optional, so the failure is a warning that still names the backend and the usual next step
        advice = classify_recovery_error(exc, "client_auth" if TOKEN_SOURCE == "client" else "cookie_auth")
        print_recovery_advice(RecoveryAdvice(advice.code, f"The {other_backend} backend could not be checked: {advice.summary}", advice.fix, advice.retryable, advice.detail), label="Warning")
        return
    selected_ids = activity_user_ids(friend_activity)
    only_other = sorted(activity_user_ids(other_friends) - selected_ids)
    only_selected = sorted(selected_ids - activity_user_ids(other_friends))
    if not only_other and not only_selected:
        print(f"* The {other_backend} backend lists the same users")
        return
    names = {**activity_user_names(other_friends), **activity_user_names(friend_activity)}
    if only_other:
        print(f"* {len(only_other)} {'user' if len(only_other) == 1 else 'users'} visible only through the {other_backend} backend: {format_activity_users(only_other, names, access_token)}")
        print(f"* {backend_switch_hint(other_backend)} to monitor them")
    if only_selected:
        print(f"* {len(only_selected)} {'user' if len(only_selected) == 1 else 'users'} visible only through the {FRIEND_ACTIVITY_BACKEND} backend: {format_activity_users(only_selected, names, access_token)}")


# Fetches and briefly caches optional names omitted from the live activity feed
def spotify_activity_metadata(kind, uri, access_token):
    key = (kind, uri)
    cached = SP_ACTIVITY_METADATA_CACHE.get(key)
    if cached and time.monotonic() < cached[0]:
        return cached[1]
    try:
        if kind == "user":
            user_id = resolve_target_user_id(uri, None)
            if not user_id:
                raise ValueError("Spotify activity metadata user URI is malformed")
            url = f"https://spclient.wg.spotify.com/user-profile-view/v3/profile/{quote(user_id, safe='')}"
            headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT}
            if TOKEN_SOURCE == "cookie" and SP_CACHED_CLIENT_ID:
                headers["Client-Id"] = SP_CACHED_CLIENT_ID
            response = SESSION.get(url, params={"playlist_limit": 0, "artist_limit": 0, "episode_limit": 0, "market": "from_token"}, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL, allow_redirects=False)
            response.raise_for_status()
            info = response.json()
            name = info.get("name") if isinstance(info, dict) else None
        elif kind in ("album", "artist"):
            name = spotify_get_entity_name_spclient(uri, access_token)
        else:
            # The playlist service resolves personalized playlists such as Liked Songs that the web-player query reports as not found
            name = spotify_get_playlist_name_spclient(uri, access_token) or spotify_get_playlist_info_web(uri).get("sp_playlist_name")
        if not isinstance(name, str) or not name:
            raise ValueError("Spotify activity metadata has no name")
    except Exception as exc:
        if is_too_many_open_files(exc):
            print_recovery_advice(classify_recovery_error(exc))
            raise SystemExit(1)
        if isinstance(exc, TimeoutException):
            raise
        debug_print("Activity metadata", kind=kind, outcome="unavailable", error_type=type(exc).__name__)
        return ""
    if len(SP_ACTIVITY_METADATA_CACHE) >= 256:
        SP_ACTIVITY_METADATA_CACHE.pop(next(iter(SP_ACTIVITY_METADATA_CACHE)))
    SP_ACTIVITY_METADATA_CACHE[key] = (time.monotonic() + 300, name)
    return name


# Returns a playlist name through Spotify's playlist service, or an empty string when the service does not answer with one
def spotify_get_playlist_name_spclient(playlist_uri, access_token):
    playlist_id = playlist_uri.split(":", 2)[2]
    url = f"{SPOTIFY_PLAYLIST_METADATA_URL}/{quote(playlist_id, safe='')}/metadata"
    headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT, "Accept": "application/json"}
    if TOKEN_SOURCE == "cookie" and SP_CACHED_CLIENT_ID:
        headers["Client-Id"] = SP_CACHED_CLIENT_ID
    debug_print("HTTP GET", url=url, context="playlist metadata", headers=sanitize_debug_headers(headers))
    try:
        response = SESSION.get(url, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL, allow_redirects=False)
        debug_print("HTTP GET", url=url, context="playlist metadata", status=response.status_code)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        if is_too_many_open_files(exc) or isinstance(exc, TimeoutException):
            raise
        debug_print("Playlist metadata", outcome="unavailable", error_type=type(exc).__name__)
        return ""
    attributes = payload.get("attributes") if isinstance(payload, dict) else None
    name = attributes.get("name") if isinstance(attributes, dict) else None
    return name if isinstance(name, str) else ""


# Converts a base62 Spotify ID to the hexadecimal ID the metadata service expects
def spotify_id_to_gid(item_id: str) -> str:
    alphabet = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    if not re.fullmatch(r"[A-Za-z0-9]{22}", item_id):
        raise ValueError("Spotify ID must contain 22 letters or digits")
    number = 0
    for character in item_id:
        number = number * 62 + alphabet.index(character)
    return f"{number:032x}"


# Returns an album or artist name from Spotify's metadata service
def spotify_get_entity_name_spclient(uri, access_token):
    parts = uri.split(":")
    if len(parts) != 3 or parts[0] != "spotify" or parts[1] not in ("album", "artist"):
        raise ValueError("Spotify activity metadata URI is malformed")
    url = f"{SPOTIFY_ENTITY_METADATA_URL}/{parts[1]}/{spotify_id_to_gid(parts[2])}"
    headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT, "Accept": "application/json"}
    if TOKEN_SOURCE == "cookie" and SP_CACHED_CLIENT_ID:
        headers["Client-Id"] = SP_CACHED_CLIENT_ID
    debug_print("HTTP GET", url=url, context=f"{parts[1]} metadata", headers=sanitize_debug_headers(headers))
    response = SESSION.get(url, params={"market": "from_token"}, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL, allow_redirects=False)
    debug_print("HTTP GET", url=url, context=f"{parts[1]} metadata", status=response.status_code)
    response.raise_for_status()
    payload = response.json()
    return payload.get("name") if isinstance(payload, dict) else None


# Completes live activity names from existing metadata backends only when a track is displayed
def spotify_complete_live_activity(info, access_token, track):
    if "sp_is_playing" not in info:
        return
    info["sp_username"] = spotify_activity_metadata("user", "spotify:user:" + info["sp_uri"], access_token) or info["sp_uri"]
    for target, source in (("sp_artist", "sp_artist_name"), ("sp_track", "sp_track_name"), ("sp_album", "sp_album_name"), ("sp_album_uri", "sp_album_uri")):
        info[target] = track.get(source) or ""
    context = info["sp_playlist_uri"]
    if context.startswith("spotify:playlist:"):
        info["sp_playlist"] = spotify_activity_metadata("playlist", context, access_token) or context
    elif context == info["sp_album_uri"]:
        info["sp_playlist"] = info["sp_album"]
    elif context == track.get("sp_artist_uri"):
        info["sp_playlist"] = info["sp_artist"]
    elif context in (track.get("sp_artists") or {}):
        # Artist pages also list tracks where that artist is not the first credited one
        info["sp_playlist"] = track["sp_artists"][context]
    elif context.startswith(("spotify:album:", "spotify:artist:")):
        # An album or artist the track does not name is looked up, since its context line would otherwise show a URI
        info["sp_playlist"] = spotify_activity_metadata(context.split(":")[1], context, access_token) or context
    else:
        info["sp_playlist"] = context


@dataclass
class LivePlaybackTiming:
    # Local time of the last sample, used to detect unobserved intervals
    sampled_at: Optional[float] = None
    # Activity timestamp reported by the feed in the last sample
    source_ts: Optional[float] = None
    playing: bool = False
    # Moment the open playing segment began, on the same clock as the feed timestamps
    segment_started_at: Optional[float] = None
    paused_at: Optional[float] = None
    track_started_at: float = 0
    session_started_at: float = 0
    track_seconds: float = 0
    segment_seconds: float = 0
    paused_seconds: float = 0
    pauses: int = 0
    start_observed: bool = False
    # False once any boundary of the current track had to fall back to a local sample time
    precise: bool = True
    # Whether the last reported change was timed with a trusted feed timestamp
    event_trusted: bool = False
    # Whether the last sample was the first one, so its feed timestamp is the only start evidence
    first_sample: bool = False
    # Feed timestamp of the last playback position change, ignoring duplicate start reports
    anchor_ts: Optional[float] = None
    # Length of the current track, used to predict when it finishes
    duration: float = 0
    # Predicted finish moments, each with the moment the playhead was at the track start and whether that start was observed, a seek or assumed
    finishes: List[Tuple[float, float, str]] = field(default_factory=list)
    # Finishing update seen by the last sample with the start it matched, settled by the next sample
    pending_finish: Optional[Tuple[float, float, str]] = None
    # Consecutive checks of the playing track whose timestamp moved without landing on a finish, kept across a track change seen during a storm because storms outlast tracks
    storm_moves: int = 0
    # Earliest and latest possible start of a track first seen at a change, kept until a steady timestamp confirms that the reported start was not a republish
    start_window: Optional[Tuple[float, float]] = None

    # Reports whether the sample follows the previous one closely enough to treat the interval as observed
    def continuous(self, now: float, max_gap: float) -> bool:
        return self.sampled_at is not None and self.sampled_at <= now <= self.sampled_at + max_gap

    # Chooses when a reported change happened, trusting the feed timestamp only when it is newer than the previous one and not later than the local sample
    def _event_time(self, now: float, source_ts: Optional[float], fallback: float) -> float:
        earliest = self.segment_started_at if self.playing else self.paused_at
        if source_ts is not None and self.source_ts is not None and self.source_ts < source_ts <= now and (earliest is None or source_ts >= earliest):
            self.event_trusted = True
            return source_ts
        self.event_trusted = False
        self.precise = False
        return fallback

    # Credits the open playing segment up to the given moment
    def _close_segment(self, at: float) -> None:
        if self.segment_started_at is not None:
            played = max(0, at - self.segment_started_at)
            self.track_seconds += played
            self.segment_seconds += played
            self.segment_started_at = None

    # Finds the predicted finish that a same-track timestamp update lands on, preferring the known start over a seek and an exact match over a late one
    def _matching_finish(self, source_ts: float) -> Optional[Tuple[float, float, str]]:
        if self.duration <= 0:
            return None
        exact = [entry for entry in self.finishes if entry[2] != "unobserved" and abs(source_ts - entry[0]) <= (LIVE_RESTART_TOLERANCE if entry[2] == "seek" else LIVE_REPEAT_TOLERANCE)]
        if exact:
            return min(exact, key=lambda entry: (entry[2] != "start", entry[1]))
        for finish, origin, kind in self.finishes:
            if kind != "seek" and source_ts >= finish - LIVE_REPEAT_TOLERANCE:
                return finish, origin, kind
        return None

    # Reports whether the feed keeps republishing the playing track, so its timestamps no longer mark playback changes
    def storming(self) -> bool:
        return self.storm_moves >= LIVE_STORM_SAMPLES

    # Estimates when a track change seen during a storm happened, using the finish predicted by an observed start when it falls between the two checks and their midpoint otherwise
    def _storm_change_time(self, now: float, source_ts: Optional[float]) -> Optional[float]:
        # A timestamp this close to the previous one bounds the change as tightly as any estimate
        if not self.storming() or source_ts is None or self.source_ts is None or not self.source_ts + LIVE_POSITION_JITTER < source_ts <= now:
            return None
        for finish, _, kind in self.finishes:
            if kind == "start" and self.source_ts - LIVE_REPEAT_TOLERANCE <= finish <= source_ts + LIVE_REPEAT_TOLERANCE:
                self.event_trusted = True
                return min(max(finish, self.source_ts), source_ts)
        # A skip or an early end during a storm is only known to lie between the checks, so neither track keeps a precise boundary
        self.event_trusted = False
        self.precise = False
        return (self.source_ts + source_ts) / 2

    # Moves a start that a storm showed to be a possible republish to the middle of its window and marks the track imprecise
    def _reopen_start(self) -> None:
        if self.start_window is None:
            return
        earliest, latest = self.start_window
        self.start_window = None
        start = (earliest + latest) / 2
        if self.segment_started_at == latest:
            self.segment_started_at = start
        self.track_started_at = start
        self.precise = False
        # The finish keeps the latest possible start, so a republish near it cannot pass for a repeat before the track can have ended
        self.finishes = [(finish, origin, "unobserved" if kind == "start" else kind) for finish, origin, kind in self.finishes]

    # Records a sample and reports pause or resume transitions with the playing or paused time they end
    def observe(self, now: float, playing: bool, max_gap: float, source_ts: Optional[float] = None, track_changed: bool = False) -> Tuple[str, float]:
        gap = not self.continuous(now, max_gap)
        was_playing = self.playing
        self.event_trusted = False
        self.first_sample = self.sampled_at is None
        pending = self.pending_finish
        self.pending_finish = None
        if gap:
            # Playback across an unobserved interval is credited only up to the last sample, and the last feed timestamp is the only start evidence left
            self.start_observed = False
            self.precise = False
            self.finishes = [(self.anchor_ts + self.duration, self.anchor_ts, "unobserved")] if self.anchor_ts is not None else []
            if was_playing:
                self._close_segment(self.sampled_at if self.sampled_at is not None else now)
        if gap or playing != was_playing:
            # A storm is recognized only within one uninterrupted stretch of playback
            self.storm_moves = 0
            self.start_window = None
        event, duration, storm_anchor = "", 0.0, None
        if was_playing and not playing:
            at = self._event_time(now, source_ts, self.sampled_at if self.sampled_at is not None else now)
            # A track that finished before the pause is credited up to its finish only
            self._close_segment(min(at, pending[0]) if pending is not None else at)
            if pending is not None:
                self.track_seconds = max(self.track_seconds, self.duration)
            self.paused_at = at
            self.pauses += 1
            event, duration = "paused", self.segment_seconds
        elif playing and not was_playing:
            at = self._event_time(now, source_ts, now)
            self.segment_started_at = at
            self.segment_seconds = 0
            if self.paused_at is not None:
                duration = max(0, at - self.paused_at)
                self.paused_seconds += duration
                self.paused_at = None
                event = "resumed"
                # The playhead keeps its position through a pause, so every predicted finish moves by the paused time
                self.finishes = [(finish + duration, origin, kind) for finish, origin, kind in self.finishes]
        elif playing and track_changed:
            storm_at = self._storm_change_time(now, source_ts)
            if storm_at is not None:
                # The first timestamp of a track seen during a storm may be a republish up to one check late
                at = storm_at
            elif pending is not None and source_ts is not None and 0 <= source_ts - pending[0] <= LIVE_POSITION_JITTER:
                # The sample settling a finish carries the finishing timestamp or one from the restart a moment later
                at = source_ts
                self.event_trusted = True
            else:
                at = self._event_time(now, source_ts, now)
            self._close_segment(min(at, pending[0]) if pending is not None else at)
            if pending is not None:
                self.track_seconds = max(self.track_seconds, self.duration)
            self.segment_started_at = at
            if storm_at is not None:
                # A start taken from the predicted finish also predicts the next one, while an estimated start keeps the latest timestamp so its finish cannot come early
                storm_anchor = at if self.event_trusted else None
            else:
                self.storm_moves = 0
                # A storm that begins with the track turns its first timestamp into a possible republish, so the start stays open until a steady timestamp confirms it
                earliest = max(self.source_ts, self.sampled_at - LIVE_POSITION_JITTER) if self.event_trusted and not gap and self.source_ts is not None and self.sampled_at is not None else None
                self.start_window = (earliest, at) if earliest is not None and earliest < at else None
        elif playing and gap:
            self.segment_started_at = now
        elif playing and source_ts is not None and self.source_ts is not None and self.anchor_ts is not None and source_ts > self.source_ts and source_ts - self.anchor_ts > LIVE_POSITION_JITTER:
            matched = self._matching_finish(source_ts)
            if matched is not None:
                # The track reached its end, but whether it started again or another track followed is known from the next sample
                self.pending_finish = (source_ts, matched[1], matched[2])
            else:
                self.storm_moves += 1
                if not self.storming():
                    # Any other moved timestamp on the same track is a seek or an update without a position change, and a finish one track length later proves it restarted the track
                    self.finishes.append((source_ts + self.duration, source_ts, "seek"))
                else:
                    # Republished timestamps do not move the playhead, so they cannot prove restarts, and a start taken from one is only known to lie in its window
                    self.finishes = [entry for entry in self.finishes if entry[2] != "seek"]
                    self._reopen_start()
        elif playing and source_ts is not None and source_ts == self.source_ts:
            # A steady timestamp ends a storm and confirms the reported start
            self.storm_moves = 0
            self.start_window = None
        if storm_anchor is not None:
            self.anchor_ts = storm_anchor
        elif source_ts is not None and (self.anchor_ts is None or event or track_changed or gap or source_ts < self.anchor_ts or source_ts - self.anchor_ts > LIVE_POSITION_JITTER):
            self.anchor_ts = source_ts
        self.sampled_at = now
        self.source_ts = source_ts
        self.playing = playing
        return event, duration

    # Reports whether the last sample saw the current track finish, so a same-track playing sample now means it started again
    def repeat_confirmed(self) -> bool:
        return self.pending_finish is not None

    # Timestamp of the position change that the pending finish proves to be a restart, since the track finished one length after it
    def proven_restart(self) -> Optional[float]:
        return self.pending_finish[1] if self.pending_finish is not None and self.pending_finish[2] == "seek" else None

    # Closes the play that ended at a position change proven to be a restart, so played_for reports the play up to that moment before the one that began there
    def split_at_restart(self, restart_ts: float) -> None:
        if self.segment_started_at is not None:
            played = max(0, restart_ts - self.segment_started_at)
            self.track_seconds += played
            self.segment_seconds += played
            self.segment_started_at = restart_ts

    # Starts timing the play that began at a proven restart, keeping the playing time credited since then and the finish that ends it
    def start_repeat(self, restart_ts: float) -> None:
        self.playing = True
        self.track_seconds = 0
        self.paused_at = None
        self.start_observed = True
        self.precise = True
        self.segment_started_at = restart_ts
        self.track_started_at = restart_ts
        self.anchor_ts = restart_ts
        self.start_window = None
        self.finishes = [(restart_ts + self.duration, restart_ts, "start")]
        if self.pending_finish is not None:
            self.pending_finish = (self.pending_finish[0], restart_ts, "start")

    # Starts timing the track reported by the last sample, anchoring an unobserved start at the feed timestamp when it fits the track
    def start_track(self, now: float, start_observed: bool, new_session: bool = False, source_ts: Optional[float] = None, duration: float = 0, max_gap: float = 0) -> None:
        self.playing = True
        self.track_seconds = 0
        self.duration = duration
        self.pending_finish = None
        self.paused_at = None
        self.start_observed = start_observed
        self.precise = start_observed and self.event_trusted
        if self.segment_started_at is None:
            self.segment_started_at = now
        if self.first_sample and not start_observed and source_ts is not None and source_ts <= now and now - source_ts <= duration + max_gap:
            self.segment_started_at = source_ts
        self.track_started_at = self.segment_started_at
        # The feed timestamp is the last position change, so it predicts the finish even when the start itself was not observed
        origin = self.anchor_ts if self.anchor_ts is not None else self.track_started_at
        self.finishes = [(origin + duration, origin, "start" if self.precise else "unobserved")]
        if new_session:
            self.session_started_at = self.track_started_at
            self.segment_seconds = 0
            self.paused_seconds = 0
            self.pauses = 0

    # Playing time of the current track including its open segment
    def played_seconds(self, now: float) -> float:
        open_segment = max(0, now - self.segment_started_at) if self.playing and self.segment_started_at is not None else 0
        return self.track_seconds + open_segment

    # Formats the played time of a track and reports whether it counts as skipped and whether the time deserves a report, marking skips and crossfades only when another track followed
    def played_for(self, duration: float, tolerance: float, followed: bool = False) -> Tuple[str, bool, bool]:
        played = int(self.track_seconds)
        if duration > 0 and played < duration - tolerance:
            percentage = played / max(1, duration - 1)
            shown = int(percentage * 100)
            text = f"{display_time(played)} (out of {display_time(int(duration))})"
            skipped = followed and self.start_observed and percentage <= SKIPPED_SONG_THRESHOLD
            if skipped:
                text += f" - SKIPPED ({shown}%)"
            else:
                # A track that ended a few seconds before its length was most likely faded into the next one, judged from the shown percentage as with the legacy backend
                crossfade = followed and DETECT_CROSSFADED_SONGS and CROSSFADE_DETECTION_MIN <= shown / 100.0 <= CROSSFADE_DETECTION_MAX
                text += f" ({shown}% - crossfade enabled)" if crossfade else f" ({shown}%)"
            return text, skipped, True
        if duration > 0 and played > duration + tolerance + LIVE_POSITION_JITTER:
            # Longer than the track means parts were replayed, or plays were missed between samples
            text = f"{display_time(played)} (out of {display_time(int(duration))}) ({int(played / max(1, duration - 1) * 100)}%)"
            return text, False, True
        return display_time(played), False, False


# Converts Spotify URI (e.g. spotify:user:username) to URL (e.g. https://open.spotify.com/user/username), returning an empty string when the reference cannot be parsed
def spotify_convert_uri_to_url(uri):
    # add si parameter so link opens in native Spotify app after clicking
    si = "?si=1"
    # si=""

    if not isinstance(uri, str):
        return ""

    # Whole colon-separated parts are matched so an object ID that merely contains "spotify:user:" or
    # any other object prefix cannot change how the reference is read
    parts = uri.strip().split(":")
    if len(parts) != 3 or parts[0].casefold() != "spotify":
        return ""

    object_type = parts[1].casefold()
    if object_type not in SPOTIFY_OBJECT_TYPES or not parts[2]:
        return ""

    return f"https://open.spotify.com/{object_type}/{parts[2]}{si}"


# Returns list of Spotify friends with normalized playlist owner metadata
def spotify_list_friends(friend_activity, access_token):

    print(f"Number of friends:\t\t{len(friend_activity['friends'])}\n")

    for friend in friend_activity["friends"]:
        sp_uri = friend["user"].get("uri").split("spotify:user:", 1)[1]
        if "isPlaying" in friend:
            _, info = spotify_get_friend_info({"friends": [friend]}, sp_uri)
            track_info = spotify_get_track_info(access_token, info["sp_track_uri"])
            spotify_complete_live_activity(info, access_token, track_info)
            friend["user"]["name"] = info["sp_username"]
            friend["track"]["name"] = info["sp_track"]
            friend["track"]["artist"]["name"] = info["sp_artist"]
            friend["track"]["album"].update({"name": info["sp_album"], "uri": info["sp_album_uri"]})
            friend["track"]["context"]["name"] = info["sp_playlist"]
        sp_username = friend["user"].get("name")
        sp_artist = friend["track"]["artist"].get("name")
        sp_album = friend["track"]["album"].get("name")
        sp_playlist = friend["track"]["context"].get("name")
        sp_track = friend["track"].get("name")
        sp_ts = friend.get("timestamp")
        sp_album_uri = friend["track"]["album"].get("uri")
        sp_playlist_uri = friend["track"]["context"].get("uri")
        sp_track_uri = friend["track"].get("uri")

        sp_playlist_owner = ""
        if 'spotify:playlist:' in sp_playlist_uri:
            sp_playlist_owner = spotify_get_playlist_owner(access_token, sp_playlist_uri)
        playlist_suffix = SPOTIFY_SUFFIX if sp_playlist_owner == "Spotify" else ""

        print("─" * HORIZONTAL_LINE)
        print(f"Username:\t\t\t{sp_username}")
        print(f"User URI ID:\t\t\t{sp_uri}")
        print(f"User URL:\t\t\t{spotify_convert_uri_to_url('spotify:user:' + sp_uri)}")
        activity_label = "Track" if friend.get("isPlaying") else "Last played"
        activity_tabs = "\t\t\t\t" if activity_label == "Track" else "\t\t\t"
        print(f"\n{activity_label}:{activity_tabs}{sp_artist} - {sp_track}\n")
        if 'spotify:playlist:' in sp_playlist_uri:
            print(f"Playlist:\t\t\t{sp_playlist}{playlist_suffix}")
        print(f"Album:\t\t\t\t{sp_album}")

        if 'spotify:album:' in sp_playlist_uri and sp_playlist != sp_album:
            print(f"\nContext (Album):\t\t{sp_playlist}")

        if 'spotify:artist:' in sp_playlist_uri:
            print(f"\nContext (Artist):\t\t{sp_playlist}")

        print(f"\nTrack URL:\t\t\t{spotify_convert_uri_to_url(sp_track_uri)}")
        if 'spotify:playlist:' in sp_playlist_uri:
            print(f"Playlist URL:\t\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")
        print(f"Album URL:\t\t\t{spotify_convert_uri_to_url(sp_album_uri)}")

        if 'spotify:album:' in sp_playlist_uri and sp_playlist != sp_album:
            print(f"Context (Album) URL:\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")

        if 'spotify:artist:' in sp_playlist_uri:
            print(f"Context (Artist) URL:\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")

        apple_search_url, genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url = get_apple_genius_search_urls(str(sp_artist), str(sp_track))

        music_urls_output = format_music_urls_console(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
        if music_urls_output:
            print(music_urls_output)
        lyrics_output = format_lyrics_urls_console(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
        if lyrics_output:
            print(lyrics_output)

        print(f"\nLast activity:\t\t\t{get_date_from_ts(float(str(sp_ts)[0:-3]))} ({calculate_timespan(int(time.time()), datetime.fromtimestamp(float(str(sp_ts)[0:-3])))} ago)")


# Returns information for specific Spotify friend's user URI id
def spotify_get_friend_info(friend_activity, uri):
    for friend in friend_activity["friends"]:
        sp_uri = friend["user"]["uri"].split("spotify:user:", 1)[1]
        if sp_uri == uri:
            sp_username = friend["user"].get("name")
            sp_artist = friend["track"]["artist"].get("name")
            sp_album = friend["track"]["album"].get("name")
            sp_album_uri = friend["track"]["album"].get("uri")
            sp_playlist = friend["track"]["context"].get("name")
            sp_playlist_uri = friend["track"]["context"].get("uri")
            sp_track = friend["track"].get("name")
            sp_track_uri = str(friend["track"].get("uri"))
            if "spotify:track:" in sp_track_uri:
                sp_track_uri_id = sp_track_uri.split(':', 2)[2]
            else:
                sp_track_uri_id = ""
            sp_ts = int(str(friend.get("timestamp"))[0:-3])
            info = {"sp_uri": sp_uri, "sp_username": sp_username, "sp_artist": sp_artist, "sp_track": sp_track, "sp_track_uri": sp_track_uri, "sp_track_uri_id": sp_track_uri_id, "sp_album": sp_album, "sp_album_uri": sp_album_uri, "sp_playlist": sp_playlist, "sp_playlist_uri": sp_playlist_uri, "sp_ts": sp_ts}
            if "isPlaying" in friend:
                info["sp_is_playing"] = friend["isPlaying"]
            return True, info
    return False, {}


# Returns the IDs of the users listed in one Friend Activity response
def activity_friend_ids(friend_activity) -> set[str]:
    ids: set[str] = set()
    for friend in friend_activity.get("friends", []):
        uri = (friend.get("user") or {}).get("uri")
        if isinstance(uri, str) and uri.startswith("spotify:user:"):
            ids.add(uri.split("spotify:user:", 1)[1])
    return ids


# Returns True when complete non-placeholder OAuth app credentials are configured
def spotify_has_oauth_app_credentials():
    return not any([not SP_APP_CLIENT_ID, SP_APP_CLIENT_ID == "your_spotify_app_client_id", not SP_APP_CLIENT_SECRET, SP_APP_CLIENT_SECRET == "your_spotify_app_client_secret"])


# Describes the configured metadata backend policy for startup output
def spotify_get_metadata_backend_description():
    if not spotify_has_oauth_app_credentials():
        return "web player"
    try:
        spotipy_available = SPOTIPY_AVAILABLE is not False and importlib.util.find_spec("spotipy") is not None
    except (ImportError, ValueError):
        spotipy_available = False
    if not spotipy_available:
        return "web player (legacy OAuth unavailable: Spotipy missing)"
    return "automatic (legacy Web API + web player)"


# Returns enabled email notification category names in display order
def _startup_notification_categories() -> List[str]:
    settings = (
        (ACTIVE_NOTIFICATION, "active"),
        (INACTIVE_NOTIFICATION, "inactive"),
        (TRACK_NOTIFICATION, "tracked"),
        (SONG_NOTIFICATION, "songs"),
        (SONG_ON_LOOP_NOTIFICATION, "loops"),
        (ERROR_NOTIFICATION, "errors"),
        (MONITOR_MODE == "scrobble_health" and SCROBBLE_HEALTH_NOTIFICATION, "scrobble health"),
    )
    return [label for enabled, label in settings if enabled]


# Returns enabled webhook alert names in display order
def _startup_webhook_notification_categories() -> List[str]:
    settings = (
        (WEBHOOK_ACTIVE_NOTIFICATION, "active"),
        (WEBHOOK_INACTIVE_NOTIFICATION, "inactive"),
        (WEBHOOK_TRACK_NOTIFICATION, "tracked"),
        (WEBHOOK_SONG_NOTIFICATION, "songs"),
        (WEBHOOK_SONG_ON_LOOP_NOTIFICATION, "loops"),
        (WEBHOOK_ERROR_NOTIFICATION, "errors"),
        (MONITOR_MODE == "scrobble_health" and WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION, "scrobble health"),
    )
    return [label for enabled, label in settings if WEBHOOK_ENABLED and enabled]


# Hides the middle of an address's local part, so a log can be shared while the reader can still spot a typo
def mask_email_address(address) -> str:
    text = str(address or "").strip()
    local, at_sign, domain = text.partition("@")
    if not at_sign or not local or not domain:
        return text
    masked = f"{local[0]}{'*' * (len(local) - 2)}{local[-1]}" if len(local) > 2 else f"{local[0]}{'*' * (len(local) - 1)}"
    return f"{masked}@{domain}"


# Returns whether a mail server is set rather than left empty or still holding the placeholder the sample configuration ships
def smtp_server_configured() -> bool:
    return doctor_secret_is_set(SMTP_HOST) and bool(SMTP_PORT)


# Returns whether an email alert has both a server to send through and an address to reach
def email_channel_configured() -> bool:
    return smtp_server_configured() and doctor_secret_is_set(RECEIVER_EMAIL)


# Returns whether a webhook alert has a destination to post to
def webhook_channel_configured() -> bool:
    return bool(normalized_webhook_provider()) and doctor_secret_is_set(WEBHOOK_URL)


# Names the first local webhook setting that prevents automatic alert delivery
def webhook_settings_problem():
    if not doctor_secret_is_set(WEBHOOK_URL):
        return "WEBHOOK_URL is empty or still set to its placeholder"
    if not validate_webhook_url():
        return "WEBHOOK_URL must contain a complete HTTPS link"
    provider = normalized_webhook_provider()
    if not provider:
        return "WEBHOOK_PROVIDER must be discord or ntfy"
    if validate_webhook_customization(provider) is not None:
        return "Webhook customization is invalid"
    return validate_webhook_headers(provider)


# Rolls selected alerts into the startup state and names an unusable local setting
def _startup_notification_state(categories: Sequence[str], problem: Optional[str]) -> str:
    if not categories:
        return "Off"
    return f"Unavailable ({problem})" if problem else "On (" + ", ".join(categories) + ")"


# Reports the mail server and the recipient an alert would reach, without the account that signs in to the server
def _startup_email_detail_rows() -> List[StartupSummaryRow]:
    transport = f"{SMTP_HOST}:{SMTP_PORT} ({'STARTTLS' if SMTP_SSL else 'TLS off'})" if smtp_server_configured() else "Not configured"
    return [
        StartupSummaryRow("Email transport", transport),
        StartupSummaryRow("Email recipient", mask_email_address(RECEIVER_EMAIL) if doctor_secret_is_set(RECEIVER_EMAIL) else "Not configured"),
    ]


# Reports the webhook service alerts would reach and whether the delivery lines are printed at all
def _startup_webhook_detail_rows() -> List[StartupSummaryRow]:
    if not webhook_channel_configured():
        provider = "Not configured"
    else:
        provider = f"{webhook_provider_display_name()} ({'enabled' if WEBHOOK_ENABLED else 'disabled'})"
    rows = [StartupSummaryRow("Webhook provider", provider)]
    # The ntfy attachment setting says nothing about a run that posts to Discord, which ignores it
    if normalized_webhook_provider() == "ntfy":
        rows.append(StartupSummaryRow("ntfy images", str(NTFY_IMAGES)))
    rows.append(StartupSummaryRow("Delivery confirmations", str(DELIVERY_CONFIRMATIONS)))
    return rows


# Reports the install method, which secrets came from where by name and never by value, and the shared output settings
def _startup_environment_rows(env_path) -> List[StartupSummaryRow]:
    from_file, from_environment, from_settings, from_command_line = doctor_secret_sources(env_path)
    return [
        StartupSummaryRow("Process id", str(os.getpid())),
        StartupSummaryRow("Python version", platform.python_version()),
        StartupSummaryRow("Operating system", f"{platform.platform(terse=True)} ({platform.machine()})"),
        StartupSummaryRow("Install method", install_method_display_name()),
        StartupSummaryRow("Secrets from dotenv", ", ".join(sorted(from_file)) if from_file else "None"),
        StartupSummaryRow("Secrets from environment", ", ".join(sorted(from_environment)) if from_environment else "None"),
        StartupSummaryRow("Secrets from config file", ", ".join(sorted(from_settings)) if from_settings else "None"),
        StartupSummaryRow("Secrets from command line", ", ".join(sorted(from_command_line)) if from_command_line else "None"),
        StartupSummaryRow("TLS verification", "On" if VERIFY_SSL else "Off, server certificates are not checked", concise=not VERIFY_SSL),
        StartupSummaryRow("ASCII log separators", f"{ascii_log_separators_enabled()} (mode: {ASCII_LOG_SEPARATORS})"),
        # The resolved state, not the setting: colour also switches itself off when the output is not a terminal
        StartupSummaryRow("Coloured output", f"{COLOR_ENABLED} (setting: {COLORED_OUTPUT})"),
    ]


# Names the Spotify account the scrobble health authorization belongs to, so the summary shows both compared sides
def scrobble_health_account_summary(account: Optional[Tuple[str, str]]) -> str:
    account_id, account_name = account if account else ("", "")
    return str(AlertTarget(account_id, account_name)) if account_id else "Unknown, the account lookup did not succeed"


# Builds the concise and complete non-secret startup summary rows
def build_startup_summary(target: str, config_path, env_path, output_path, scrobble_account: Optional[Tuple[str, str]] = None) -> List[StartupSummaryRow]:
    authentication = "Client mode, advanced" if TOKEN_SOURCE == "client" else "Cookie mode"
    enabled_notifications = _startup_notification_categories()
    enabled_webhooks = _startup_webhook_notification_categories()
    email_problem = email_settings_problem() if enabled_notifications else None
    notification_state_email = _startup_notification_state(enabled_notifications, email_problem[0] if email_problem else None)
    notification_state_webhook = _startup_notification_state(enabled_webhooks, webhook_settings_problem() if enabled_webhooks else None)
    output_state = str(output_path) if output_path else "Terminal only (logging disabled)"
    if MONITOR_MODE == "scrobble_health":
        return [
            StartupSummaryRow("Mode", "Spotify-to-Last.fm scrobble health", concise=True),
            StartupSummaryRow("Target", str(target), concise=True),
            StartupSummaryRow("Spotify account", scrobble_health_account_summary(scrobble_account), concise=True),
            StartupSummaryRow("Authentication", "User-owned Spotify app with PKCE", concise=True),
            StartupSummaryRow("Comparison interval", display_time(SCROBBLE_HEALTH_CHECK_INTERVAL), concise=True),
            StartupSummaryRow("Alert threshold", f"{SCROBBLE_HEALTH_MIN_UNMATCHED} unmatched plays after {display_time(SCROBBLE_HEALTH_DEAD_PERIOD)}", concise=True),
            StartupSummaryRow("Comparison period", display_time(SCROBBLE_HEALTH_LOOKBACK), concise=False),
            StartupSummaryRow("Timestamp tolerance", display_time(SCROBBLE_HEALTH_MATCH_WINDOW), concise=False),
            StartupSummaryRow("Scrobble alert reminders", display_time(SCROBBLE_HEALTH_REPEAT_INTERVAL) if SCROBBLE_HEALTH_REPEAT_INTERVAL else "Disabled", concise=not SCROBBLE_HEALTH_REPEAT_INTERVAL),
            StartupSummaryRow("Error retry timer", display_time(SPOTIFY_ERROR_INTERVAL), concise=False),
            StartupSummaryRow("Notifications (email)", notification_state_email, concise=True),
            *_startup_email_detail_rows(),
            StartupSummaryRow("Notifications (webhook)", notification_state_webhook, concise=True),
            *_startup_webhook_detail_rows(),
            StartupSummaryRow("Output", output_state, concise=True, full=False),
            StartupSummaryRow("Output logging", str(output_path) if output_path else "Disabled", concise=False),
            StartupSummaryRow("Config", str(config_path) if config_path else ("Discovery disabled" if CONFIG_DISCOVERY_DISABLED else "None"), concise=True),
            StartupSummaryRow("Dotenv", str(env_path) if env_path else "None", concise=True),
            StartupSummaryRow("State file", SCROBBLE_HEALTH_STATE_FILE, concise=True),
            StartupSummaryRow("Liveness output", display_time(LIVENESS_CHECK_INTERVAL) if LIVENESS_CHECK_INTERVAL else "Disabled", concise=bool(LIVENESS_CHECK_INTERVAL)),
            StartupSummaryRow("Terminal truncation", f"{TRUNCATE_CHARS} chars" if TRUNCATE_CHARS else "Disabled", concise=bool(TRUNCATE_CHARS)),
            *_startup_environment_rows(env_path),
            StartupSummaryRow("Verbose mode", str(VERBOSE_MODE), concise=bool(VERBOSE_MODE)),
            StartupSummaryRow("Debug mode", str(DEBUG_MODE), concise=bool(DEBUG_MODE)),
            # Points at the two modes for a reader who does not know they exist, so the full view drops it
            StartupSummaryRow("More details", "use --verbose or --debug", concise=True, full=False),
        ]
    rows = [
        StartupSummaryRow("Target", str(target), concise=True),
        StartupSummaryRow("Authentication", authentication, concise=True),
        StartupSummaryRow("Polling interval", f"[offline: {display_time(SPOTIFY_LIVE_CHECK_INTERVAL)}] [active: {display_time(SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL)}]" if live_activity_backend() else display_time(SPOTIFY_CHECK_INTERVAL), concise=True),
        StartupSummaryRow("Inactivity timer", display_time(activity_inactivity_check()), concise=False),
        StartupSummaryRow("Disappeared timer", display_time(activity_disappeared_interval()), concise=False),
        StartupSummaryRow("Error retry timer", display_time(activity_error_interval()), concise=False),
        StartupSummaryRow("Notifications (email)", notification_state_email, concise=True),
        *_startup_email_detail_rows(),
        StartupSummaryRow("Notifications (webhook)", notification_state_webhook, concise=True),
        *_startup_webhook_detail_rows(),
        StartupSummaryRow("Output", output_state, concise=True, full=False),
        StartupSummaryRow("Output logging", str(output_path) if output_path else "Disabled", concise=False),
        StartupSummaryRow("Config", str(config_path) if config_path else ("Discovery disabled" if CONFIG_DISCOVERY_DISABLED else "None"), concise=True),
        StartupSummaryRow("Dotenv", str(env_path) if env_path else "None", concise=True),
        StartupSummaryRow("Activity backend", FRIEND_ACTIVITY_BACKEND, concise=True),
        StartupSummaryRow("Metadata backend", spotify_get_metadata_backend_description(), concise=True),
        StartupSummaryRow("Spotify playback control", str(TRACK_SONGS), concise=bool(TRACK_SONGS)),
        StartupSummaryRow("Crossfade detection", f"{int(CROSSFADE_DETECTION_MIN * 100)}% to {int(CROSSFADE_DETECTION_MAX * 100)}% played" if DETECT_CROSSFADED_SONGS else "Disabled", concise=False),
        StartupSummaryRow("Liveness output", display_time(LIVENESS_CHECK_INTERVAL) if LIVENESS_CHECK_INTERVAL else "Disabled", concise=bool(LIVENESS_CHECK_INTERVAL)),
        StartupSummaryRow("CSV output", CSV_FILE or "Disabled", concise=bool(CSV_FILE)),
        StartupSummaryRow("Monitored-track alerts", MONITOR_LIST_FILE or "Disabled", concise=bool(MONITOR_LIST_FILE)),
        StartupSummaryRow("Flag file", FLAG_FILE or "None", concise=bool(FLAG_FILE)),
    ]
    if spotify_has_oauth_app_credentials():
        rows.append(StartupSummaryRow("Legacy OAuth cache", SP_APP_TOKENS_FILE or "None (memory only)", concise=True))
    else:
        rows.append(StartupSummaryRow("Legacy OAuth cache", "Not used", concise=False))
    compact_view_state = ("True" if output_path else "True (logging disabled, the full output is not kept)") if COMPACT_VIEW else "False"
    rows.extend([
        StartupSummaryRow("Terminal truncation", f"{TRUNCATE_CHARS} chars" if TRUNCATE_CHARS else "Disabled", concise=bool(TRUNCATE_CHARS)),
        StartupSummaryRow("Compact view", compact_view_state, concise=COMPACT_VIEW),
        *_startup_environment_rows(env_path),
        StartupSummaryRow("Verbose mode", str(VERBOSE_MODE), concise=bool(VERBOSE_MODE)),
        StartupSummaryRow("Debug mode", str(DEBUG_MODE), concise=bool(DEBUG_MODE)),
        # Points at the two modes for a reader who does not know they exist, so the full view drops it
        StartupSummaryRow("More details", "use --verbose or --debug", concise=True, full=False),
    ])
    return rows


# Rows that detail the channel named right above them, indented so the block reads as one setting with its details
_STARTUP_SUMMARY_NESTED_LABELS = ("Email transport", "Email recipient", "Email images", "Webhook provider", "ntfy images")

# The column every summary value starts in, which also lets the colouriser recognize a summary row
STARTUP_SUMMARY_VALUE_COLUMN = 32

# Matches a summary row by that padded label column, since no log line puts a value there
_STARTUP_SUMMARY_ROW_RE = re.compile(r"^\*(?: {1,3})[^:\s][^:]*: {2,}(?=\S)")


# Returns whether a line is a startup summary row rather than ordinary output
def is_startup_summary_row(line: str) -> bool:
    match = _STARTUP_SUMMARY_ROW_RE.match(line)
    return bool(match) and match.end() == STARTUP_SUMMARY_VALUE_COLUMN


# Formats one startup summary row with aligned plain ASCII columns
def _format_startup_summary_row(row: StartupSummaryRow) -> str:
    indent = "  " if row.label in _STARTUP_SUMMARY_NESTED_LABELS else ""
    prefix = f"* {indent}{(row.label + ':'):<{STARTUP_SUMMARY_VALUE_COLUMN - 2 - len(indent)}}"
    if row.label in ("Notifications (email)", "Notifications (webhook)"):
        return textwrap.fill(row.value, width=100, initial_indent=prefix, subsequent_indent=" " * len(prefix), break_long_words=False, break_on_hyphens=False) + "\n"
    return f"{prefix}{row.value}\n"


# Routes concise or complete startup rows independently to terminal and log destinations
def emit_startup_summary(rows: Sequence[StartupSummaryRow], show_full: bool, stream=None) -> None:
    destination: Any = stream or sys.stdout
    routed = hasattr(destination, "terminal_only") and hasattr(destination, "log_only")
    for row in rows:
        line = _format_startup_summary_row(row)
        if routed and row.full:
            destination.log_only(line)
        show_in_terminal = row.full if show_full else row.concise
        if show_in_terminal:
            if routed:
                destination.terminal_only(line)
            else:
                destination.write(line)
    if routed:
        destination.log_only("\n")
        destination.terminal_only("\n")
    else:
        destination.write("\n")
        destination.flush()


# Returns a cached or freshly generated anonymous Spotify web-player token
def spotify_get_web_access_token_data():
    global SP_CACHED_WEB_ACCESS_TOKEN, SP_WEB_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_WEB_CLIENT_ID

    now = time.time()
    if SP_CACHED_WEB_ACCESS_TOKEN and now < SP_WEB_ACCESS_TOKEN_EXPIRES_AT - 60:
        debug_print("Using cached anonymous Spotify web-player access token")
        return {"access_token": SP_CACHED_WEB_ACCESS_TOKEN, "expires_at": SP_WEB_ACCESS_TOKEN_EXPIRES_AT, "client_id": SP_CACHED_WEB_CLIENT_ID}

    token_data = refresh_access_token_from_sp_dc("")
    access_token = token_data.get("access_token", "")
    expires_at = token_data.get("expires_at", 0)
    client_id = token_data.get("client_id", "")
    if not access_token or not expires_at or not client_id:
        raise RuntimeError("Spotify returned incomplete anonymous web-player token data")

    SP_CACHED_WEB_ACCESS_TOKEN = access_token
    SP_WEB_ACCESS_TOKEN_EXPIRES_AT = expires_at
    SP_CACHED_WEB_CLIENT_ID = client_id
    debug_print("Anonymous Spotify web-player token obtained successfully", token_len=len(access_token))
    return {"access_token": access_token, "expires_at": expires_at, "client_id": client_id}


# Discovers and caches one persisted-query hash from the current web-player bundle
def spotify_discover_web_query_hash(operation_name, force=False):
    global SP_CACHED_PLAYLIST_QUERY_HASH, SP_CACHED_TRACK_QUERY_HASH

    if operation_name == "fetchPlaylistMetadata":
        cached_hash = SP_CACHED_PLAYLIST_QUERY_HASH
        operation_type = "query"
    elif operation_name == "getTrack":
        cached_hash = SP_CACHED_TRACK_QUERY_HASH
        operation_type = "query"
    elif operation_name in SPOTIFY_FOLLOW_OPERATION_TYPES:
        cached_hash = SP_CACHED_FOLLOW_QUERY_HASHES.get(operation_name, "")
        operation_type = SPOTIFY_FOLLOW_OPERATION_TYPES[operation_name]
    else:
        raise ValueError(f"Unsupported Spotify web-player operation: {operation_name}")

    if cached_hash and not force:
        return cached_hash

    headers = {"Accept": "text/html,application/xhtml+xml", "User-Agent": WEB_PLAYER_USER_AGENT}
    debug_print("HTTP GET", url=WEB_PLAYER_URL, context="query discovery", operation=operation_name, headers=sanitize_debug_headers(headers))
    response = SESSION.get(WEB_PLAYER_URL, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
    debug_print("HTTP GET", url=WEB_PLAYER_URL, context="query discovery", operation=operation_name, status=response.status_code)
    response.raise_for_status()

    script_urls = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', response.text, flags=re.IGNORECASE)
    bundle_url = ""
    for script_url in script_urls:
        if re.search(r'/(?:mobile-)?web-player/(?:mobile-)?web-player\.[^/?]+\.js(?:\?|$)', script_url):
            bundle_url = urljoin(WEB_PLAYER_URL, script_url)
            break
    if not bundle_url:
        raise RuntimeError("Cannot find the Spotify web-player JavaScript bundle")

    debug_print("HTTP GET", url=bundle_url, context="query bundle", operation=operation_name)
    bundle_response = SESSION.get(bundle_url, headers={"User-Agent": WEB_PLAYER_USER_AGENT}, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
    debug_print("HTTP GET", url=bundle_url, context="query bundle", operation=operation_name, status=bundle_response.status_code)
    bundle_response.raise_for_status()

    if operation_name in SPOTIFY_FOLLOW_OPERATION_TYPES:
        for follow_operation, follow_type in SPOTIFY_FOLLOW_OPERATION_TYPES.items():
            follow_match = re.search(rf'["\']{re.escape(follow_operation)}["\']\s*,\s*["\']{follow_type}["\']\s*,\s*["\']([0-9a-f]{{64}})["\']', bundle_response.text)
            if follow_match:
                SP_CACHED_FOLLOW_QUERY_HASHES[follow_operation] = follow_match.group(1)
        query_hash = SP_CACHED_FOLLOW_QUERY_HASHES.get(operation_name, "")
    else:
        hash_match = re.search(rf'["\']{re.escape(operation_name)}["\']\s*,\s*["\']{operation_type}["\']\s*,\s*["\']([0-9a-f]{{64}})["\']', bundle_response.text)
        query_hash = hash_match.group(1) if hash_match else ""
    if not query_hash:
        raise RuntimeError(f"Cannot find the {operation_name} persisted-query hash in the Spotify web-player bundle")

    if operation_name == "fetchPlaylistMetadata":
        SP_CACHED_PLAYLIST_QUERY_HASH = query_hash
    elif operation_name == "getTrack":
        SP_CACHED_TRACK_QUERY_HASH = query_hash
    debug_print("Persisted query hash discovered", operation_name=operation_name, url=bundle_url)
    return query_hash


# Discovers and caches the playlist metadata persisted-query hash
def spotify_discover_playlist_query_hash(force=False):
    return spotify_discover_web_query_hash("fetchPlaylistMetadata", force)


# Discovers and caches the track metadata persisted-query hash
def spotify_discover_track_query_hash(force=False):
    return spotify_discover_web_query_hash("getTrack", force)


# Discovers and caches one private follow-operation persisted-query hash
def spotify_discover_follow_query_hash(operation_name, force=False):
    if operation_name not in SPOTIFY_FOLLOW_OPERATION_TYPES:
        raise ValueError(f"Unsupported Spotify follow operation: {operation_name}")
    return spotify_discover_web_query_hash(operation_name, force)


# Executes one authenticated Spotify follow operation with automatic hash refresh
def spotify_web_follow_operation(access_token, operation_name, variables):
    if operation_name not in SPOTIFY_FOLLOW_OPERATION_TYPES:
        raise ValueError(f"Unsupported Spotify follow operation: {operation_name}")
    last_error = ""
    for attempt in range(2):
        query_hash = spotify_discover_follow_query_hash(operation_name, force=attempt > 0)
        headers = {"Accept": "application/json", "App-Platform": "WebPlayer", "Authorization": f"Bearer {access_token}", "Content-Type": "application/json", "User-Agent": WEB_PLAYER_USER_AGENT}
        if TOKEN_SOURCE == "cookie" and SP_CACHED_CLIENT_ID:
            headers["Client-Id"] = SP_CACHED_CLIENT_ID
        payload = {"extensions": {"persistedQuery": {"sha256Hash": query_hash, "version": 1}}, "operationName": operation_name, "variables": variables}
        debug_print("HTTP POST", url=WEB_PLAYER_QUERY_URL, context="follow", operation=operation_name, headers=sanitize_debug_headers(headers))
        response = SESSION.post(WEB_PLAYER_QUERY_URL, headers=headers, json=payload, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        debug_print("HTTP POST", url=WEB_PLAYER_QUERY_URL, context="follow", operation=operation_name, status=response.status_code)
        try:
            json_response = response.json()
        except ValueError:
            response.raise_for_status()
            raise RuntimeError(f"Spotify follow operation '{operation_name}' returned invalid JSON")
        errors = json_response.get("errors") if isinstance(json_response, dict) else None
        error_message = " | ".join(str(error.get("message", error)) if isinstance(error, dict) else str(error) for error in (errors or []))
        last_error = error_message or f"HTTP {response.status_code}"
        if errors and attempt == 0 and any(marker in error_message.lower() for marker in ("persistedquery", "persisted query", "sha256")):
            SP_CACHED_FOLLOW_QUERY_HASHES.pop(operation_name, None)
            debug_print("Persisted query rejected", operation_name=operation_name, action="rediscovering its hash once")
            continue
        if errors:
            raise RuntimeError(f"Spotify follow operation '{operation_name}' failed: {error_message}")
        response.raise_for_status()
        data = json_response.get("data") if isinstance(json_response, dict) else None
        if not isinstance(data, dict):
            raise RuntimeError(f"Spotify follow operation '{operation_name}' returned no data")
        return data
    raise RuntimeError(f"Spotify follow operation '{operation_name}' failed after hash refresh: {last_error}")


# Returns whether the authenticated Spotify account follows one target user
def spotify_user_is_followed(access_token, target_user_id):
    normalized_target = normalize_spotify_user_id(target_user_id)
    target_uri = f"spotify:user:{normalized_target}"
    data = spotify_web_follow_operation(access_token, "isFollowingUsers", {"uris": [target_uri]})
    users = data.get("users")
    if not isinstance(users, list):
        raise RuntimeError("Spotify follow check returned no user results")
    for user in users:
        if not isinstance(user, dict) or user.get("uri") != target_uri:
            continue
        if user.get("__typename") == "NotFound":
            return False
        if user.get("__typename") == "User" and isinstance(user.get("following"), bool):
            return user["following"]
    raise RuntimeError(f"Spotify follow check returned no result for '{normalized_target}'")


# Follows one Spotify target user and reports whether Spotify accepted the mutation
def spotify_follow_user(access_token, target_user_id):
    normalized_target = normalize_spotify_user_id(target_user_id)
    data = spotify_web_follow_operation(access_token, "followUsers", {"usernames": [normalized_target]})
    follow_data = data.get("followUsers")
    responses = follow_data.get("responses") if isinstance(follow_data, dict) else None
    if not isinstance(responses, list):
        raise RuntimeError("Spotify follow mutation returned no results")
    for response in responses:
        if isinstance(response, dict) and response.get("username") == normalized_target and response.get("__typename") == "FollowUserResult":
            return response.get("result") is True
    return False


# Executes a Spotify web-player metadata query with automatic token and hash refresh
def spotify_web_metadata_query(operation_name, variables, metadata_type):
    global SP_CACHED_WEB_ACCESS_TOKEN, SP_WEB_ACCESS_TOKEN_EXPIRES_AT, SP_CACHED_WEB_CLIENT_ID, SP_CACHED_PLAYLIST_QUERY_HASH, SP_CACHED_TRACK_QUERY_HASH

    last_error = ""
    for attempt in range(2):
        token_data = spotify_get_web_access_token_data()
        if metadata_type == "playlist":
            query_hash = spotify_discover_playlist_query_hash(force=attempt > 0 and not SP_CACHED_PLAYLIST_QUERY_HASH)
        elif metadata_type == "track":
            query_hash = spotify_discover_track_query_hash(force=attempt > 0 and not SP_CACHED_TRACK_QUERY_HASH)
        else:
            raise ValueError(f"Unsupported Spotify metadata type: {metadata_type}")

        headers = {"Accept": "application/json", "App-Platform": "WebPlayer", "Authorization": f"Bearer {token_data['access_token']}", "Client-Id": token_data["client_id"], "Content-Type": "application/json", "User-Agent": WEB_PLAYER_USER_AGENT}
        payload = {"extensions": {"persistedQuery": {"sha256Hash": query_hash, "version": 1}}, "operationName": operation_name, "variables": variables}

        debug_print("HTTP POST", url=WEB_PLAYER_QUERY_URL, context="web metadata", operation=operation_name, headers=sanitize_debug_headers(headers))
        response = SESSION.post(WEB_PLAYER_QUERY_URL, headers=headers, json=payload, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        debug_print("HTTP POST", url=WEB_PLAYER_QUERY_URL, context="web metadata", operation=operation_name, status=response.status_code)

        try:
            json_response = response.json()
        except ValueError:
            response.raise_for_status()
            raise RuntimeError(f"Spotify web-player operation '{operation_name}' returned invalid JSON")

        errors = json_response.get("errors") if isinstance(json_response, dict) else None
        error_message = " | ".join(str(error.get("message", error)) if isinstance(error, dict) else str(error) for error in (errors or []))
        last_error = error_message or f"HTTP {response.status_code}"

        if response.status_code == 401 and attempt == 0:
            SP_CACHED_WEB_ACCESS_TOKEN = None
            SP_WEB_ACCESS_TOKEN_EXPIRES_AT = 0
            SP_CACHED_WEB_CLIENT_ID = ""
            debug_print("Anonymous web-player token was rejected, refreshing it once")
            continue

        if errors and attempt == 0 and any(marker in error_message.lower() for marker in ("persistedquery", "persisted query", "sha256")):
            if metadata_type == "playlist":
                SP_CACHED_PLAYLIST_QUERY_HASH = ""
            else:
                SP_CACHED_TRACK_QUERY_HASH = ""
            debug_print("Persisted query rejected", operation_name=operation_name, action="rediscovering its hash once")
            continue

        if errors:
            raise RuntimeError(f"Spotify web-player operation '{operation_name}' failed: {error_message}")

        response.raise_for_status()
        data = json_response.get("data") if isinstance(json_response, dict) else None
        if not isinstance(data, dict):
            raise RuntimeError(f"Spotify web-player operation '{operation_name}' returned no data")
        return data

    raise RuntimeError(f"Spotify web-player operation '{operation_name}' failed after refresh: {last_error}")


# Executes the Spotify web-player playlist metadata query
def spotify_web_playlist_query(operation_name, variables):
    return spotify_web_metadata_query(operation_name, variables, "playlist")


# Executes the Spotify web-player track metadata query
def spotify_web_track_query(operation_name, variables):
    return spotify_web_metadata_query(operation_name, variables, "track")


# Builds a Spotify share URL from web-player data or an entity URI
def spotify_get_web_entity_url(entity, uri):
    sharing_info = entity.get("sharingInfo") or {} if isinstance(entity, dict) else {}
    share_url = sharing_info.get("shareUrl", "") if isinstance(sharing_info, dict) else ""
    return share_url or spotify_convert_uri_to_url(uri)


# Returns the largest valid image URL from one Spotify image source list
def spotify_select_largest_image_url(sources: Any) -> str:
    if not isinstance(sources, list):
        return ""
    candidates = [source for source in sources if isinstance(source, dict) and isinstance(source.get("url"), str) and source.get("url")]
    if not candidates:
        return ""
    selected = candidates[0]
    selected_width_value = selected.get("width")
    selected_width = float(selected_width_value) if isinstance(selected_width_value, (int, float)) else -1.0
    for candidate in candidates[1:]:
        candidate_width_value = candidate.get("width")
        candidate_width = float(candidate_width_value) if isinstance(candidate_width_value, (int, float)) else -1.0
        if candidate_width > selected_width:
            selected = candidate
            selected_width = candidate_width
    return str(selected["url"])


# Maps each track artist URI to its name, skipping entries without both values
def spotify_track_artist_names(pairs) -> dict:
    return {uri: name for uri, name in pairs if isinstance(uri, str) and uri.startswith("spotify:artist:") and isinstance(name, str) and name}


# Normalizes Spotify web-player track metadata to the existing monitoring shape
def spotify_normalize_web_track(track):
    if not isinstance(track, dict) or track.get("__typename") != "Track":
        raise ValueError("Spotify web-player track data is missing or malformed")

    duration_data = track.get("duration") or track.get("trackDuration") or {}
    duration_ms = duration_data.get("totalMilliseconds") if isinstance(duration_data, dict) else None
    if duration_ms is None:
        raise ValueError("Spotify web-player track duration is missing or malformed")

    artist_items = (track.get("firstArtist") or {}).get("items") or []
    artist = artist_items[0] if artist_items and isinstance(artist_items[0], dict) else {}
    artist_profile = artist.get("profile") or {}
    other_artists = track.get("otherArtists")
    other_artist_items = other_artists.get("items") if isinstance(other_artists, dict) else None
    all_artist_items = [*artist_items, *(other_artist_items if isinstance(other_artist_items, list) else [])]
    artists = spotify_track_artist_names((item.get("uri"), item["profile"].get("name") if isinstance(item.get("profile"), dict) else None) for item in all_artist_items if isinstance(item, dict))
    album = track.get("albumOfTrack") or {}
    if not isinstance(album, dict):
        album = {}

    track_uri = track.get("uri", "")
    artist_uri = artist.get("uri", "")
    album_uri = album.get("uri", "")
    coverart = album.get("coverArt") or {}
    sources = coverart.get("sources") if isinstance(coverart, dict) else []
    album_image_url = spotify_select_largest_image_url(sources)

    return {"sp_track_duration": int(int(duration_ms) / 1000), "sp_track_url": spotify_get_web_entity_url(track, track_uri), "sp_track_uri": track_uri, "sp_track_name": track.get("name"), "sp_artist_url": spotify_get_web_entity_url(artist, artist_uri), "sp_artist_uri": artist_uri, "sp_artist_name": artist_profile.get("name") if isinstance(artist_profile, dict) else None, "sp_artists": artists, "sp_album_url": spotify_get_web_entity_url(album, album_uri), "sp_album_uri": album_uri, "sp_album_name": album.get("name"), "sp_album_image_url": album_image_url}


# Fetches and normalizes public track metadata from the Spotify web-player service
def spotify_get_track_info_web(track_uri):
    data = spotify_web_track_query("getTrack", {"uri": track_uri})
    return spotify_normalize_web_track(data.get("trackUnion"))


# Fetches public playlist metadata from the Spotify web-player service
def spotify_get_web_playlist_metadata(playlist_uri):
    data = spotify_web_playlist_query("fetchPlaylistMetadata", {"enableWatchFeedEntrypoint": False, "uri": playlist_uri})
    playlist = data.get("playlistV2")
    if not isinstance(playlist, dict):
        raise RuntimeError(f"Playlist is unavailable from the Spotify web-player service: {playlist_uri}")
    return playlist


# Normalizes Spotify web-player playlist metadata to the existing owner shape
def spotify_normalize_web_playlist(playlist):
    if not isinstance(playlist, dict):
        raise ValueError("Spotify web-player playlist data is missing or malformed")
    owner_data = (playlist.get("ownerV2") or {}).get("data") or {}
    if not isinstance(owner_data, dict):
        raise ValueError("Spotify web-player playlist owner data is missing or malformed")
    owner_uri = owner_data.get("uri", "")
    playlist_uri = playlist.get("uri", "")

    images = playlist.get("images") or {}
    images_items = (images.get("items") or []) if isinstance(images, dict) else []
    sources = []
    if images_items and isinstance(images_items[0], dict):
        sources = images_items[0].get("sources") or []
    playlist_image_url = spotify_select_largest_image_url(sources)

    return {"sp_playlist_name": playlist.get("name", ""), "sp_playlist_owner": owner_data.get("name", "") or owner_data.get("username", ""), "sp_playlist_owner_uri": owner_uri, "sp_playlist_owner_url": spotify_get_web_entity_url(owner_data, owner_uri), "sp_playlist_url": spotify_get_web_entity_url(playlist, playlist_uri), "sp_playlist_image_url": playlist_image_url}


# Returns normalized public playlist metadata through Spotify's web-player service
def spotify_get_playlist_info_web(playlist_uri):
    return spotify_normalize_web_playlist(spotify_get_web_playlist_metadata(playlist_uri))


# Returns the HTTP status code attached to a requests exception when available
def spotify_get_error_status_code(error):
    return error.response.status_code if isinstance(error, req.HTTPError) and error.response is not None else None


# Decides whether to latch the web-player backend after a legacy Web API failure
def spotify_should_latch_web_backend(error, consecutive_failures):
    # A 403 signals an app-level restriction so latch immediately while caller-specific 404 handling can run first
    if spotify_get_error_status_code(error) == 403:
        return True
    return consecutive_failures >= METADATA_API_FAILURE_LATCH_THRESHOLD


# Returns playlist owner metadata through the legacy Spotify Web API path
def _spotify_get_playlist_owner_and_image_api(access_token, playlist_uri, oauth_app=False):
    if TOKEN_SOURCE in {"cookie", "client"} and not oauth_app:
        access_token = spotify_get_access_token_from_oauth_app(SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET)
        oauth_app = True
    if not access_token:
        raise Exception("_spotify_get_playlist_owner_and_image_api(): OAuth app token is empty")

    playlist_id = playlist_uri.split(':', 2)[2]
    url = f"https://api.spotify.com/v1/playlists/{playlist_id}?fields=name,owner,images"
    headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT}
    if TOKEN_SOURCE == "cookie" and not oauth_app:
        headers["Client-Id"] = SP_CACHED_CLIENT_ID

    debug_print("HTTP GET", url=url, context="legacy playlist owner", headers=sanitize_debug_headers(headers))
    response = SESSION.get(url, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
    debug_print("HTTP GET", url=url, context="legacy playlist owner", status=response.status_code)
    response.raise_for_status()
    json_response = response.json()
    owner_data = json_response.get("owner")
    playlist_image_url = spotify_select_largest_image_url(json_response.get("images"))
    if not isinstance(owner_data, dict):
        raise ValueError("Playlist owner data is missing or malformed")
    return owner_data.get("display_name", ""), playlist_image_url


# Selects the legacy or web-player playlist owner backend and falls back automatically
def spotify_get_playlist_owner_and_image(access_token, playlist_uri, oauth_app=False):
    global SP_WEB_PLAYLIST_BACKEND_PREFERRED, SP_WEB_PLAYLIST_API_FAILURES

    api_error = None
    api_status = None
    api_available = bool(oauth_app and access_token) or spotify_has_oauth_app_credentials()
    if api_available and not SP_WEB_PLAYLIST_BACKEND_PREFERRED and playlist_uri not in SP_WEB_PLAYLIST_URIS:
        try:
            owner, playlist_image_url = _spotify_get_playlist_owner_and_image_api(access_token, playlist_uri, oauth_app)
            SP_WEB_PLAYLIST_API_FAILURES = 0
            debug_print("Playlist image", url=playlist_image_url)
            return owner, playlist_image_url
        except Exception as error:
            if is_too_many_open_files(error):
                print_recovery_advice(classify_recovery_error(error))
                raise SystemExit(1)
            api_error = error
            api_status = spotify_get_error_status_code(error)
            if api_status != 404:
                SP_WEB_PLAYLIST_API_FAILURES += 1
                if spotify_should_latch_web_backend(error, SP_WEB_PLAYLIST_API_FAILURES):
                    SP_WEB_PLAYLIST_BACKEND_PREFERRED = True
                    debug_print("Playlist metadata backend", api="legacy Web API", outcome="degraded", failures=SP_WEB_PLAYLIST_API_FAILURES, status=api_status, fallback="web-player backend for remaining playlists")
                    verbose_notice("Playlist metadata switched to the web-player backend after legacy API failures")
                else:
                    debug_print("Playlist metadata backend", api="legacy Web API", uri=playlist_uri, failures=SP_WEB_PLAYLIST_API_FAILURES, outcome="failed", error=f"{type(error).__name__}: {error}")

    try:
        info_web = spotify_get_playlist_info_web(playlist_uri)
        playlist_owner = info_web["sp_playlist_owner"]
        playlist_image_url = info_web.get("sp_playlist_image_url", "")
        if api_status == 404:
            SP_WEB_PLAYLIST_URIS.add(playlist_uri)
            owner_name = str(playlist_owner or "")
            owner_uri = str(info_web.get("sp_playlist_owner_uri", "") or "")
            spotify_owned = owner_uri.casefold() == "spotify:user:spotify" or owner_name.casefold() == "spotify"
            if spotify_owned:
                SP_WEB_PLAYLIST_API_FAILURES = 0
                debug_print("spotify_get_playlist_owner_and_image(): legacy Web API hides Spotify-curated playlist", uri=f"{playlist_uri}, using the web-player backend for this playlist")
            elif owner_name or owner_uri:
                SP_WEB_PLAYLIST_API_FAILURES += 1
                SP_WEB_PLAYLIST_BACKEND_PREFERRED = True
                debug_print("spotify_get_playlist_owner_and_image(): legacy Web API returned 404 for non-Spotify playlist", uri=f"{playlist_uri}, preferring the web-player backend for remaining playlists")
                verbose_notice("Playlist metadata switched to the web-player backend after a legacy API restriction")
            else:
                debug_print("spotify_get_playlist_owner_and_image(): legacy Web API returned 404 for playlist", uri=f"{playlist_uri}, using the web-player backend for this playlist")
        debug_print("Playlist image", url=playlist_image_url)
        return playlist_owner, playlist_image_url
    except Exception as web_error:
        if is_too_many_open_files(web_error):
            print_recovery_advice(classify_recovery_error(web_error))
            raise SystemExit(1)
        debug_print("spotify_get_playlist_owner_and_image(): web-player backend", uri=playlist_uri, outcome="failed", error=f"{type(web_error).__name__}: {web_error}")
        if api_error is not None:
            raise RuntimeError(f"Both Spotify playlist metadata backends failed for {playlist_uri}: Web API: {api_error}. Web player: {web_error}")
        raise


# Returns only the playlist owner for callers using the previous helper contract
def spotify_get_playlist_owner(access_token, playlist_uri, oauth_app=False):
    owner, _ = spotify_get_playlist_owner_and_image(access_token, playlist_uri, oauth_app)
    return owner


# Returns track metadata through the legacy Spotify Web API path
def _spotify_get_track_info_api(access_token, track_uri, oauth_app=False):
    if TOKEN_SOURCE in {"cookie", "client"} and not oauth_app:
        access_token = spotify_get_access_token_from_oauth_app(SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET)
        oauth_app = True
    if not access_token:
        raise Exception("_spotify_get_track_info_api(): OAuth app token is empty")

    track_id = track_uri.split(':', 2)[2]
    url = f"https://api.spotify.com/v1/tracks/{track_id}"
    headers = {"Authorization": f"Bearer {access_token}", "User-Agent": USER_AGENT}
    if TOKEN_SOURCE == "cookie" and not oauth_app:
        headers["Client-Id"] = SP_CACHED_CLIENT_ID

    debug_print("HTTP GET", url=url, context="legacy track info", headers=sanitize_debug_headers(headers))
    response = SESSION.get(url, headers=headers, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
    debug_print("HTTP GET", url=url, context="legacy track info", status=response.status_code)
    response.raise_for_status()
    json_response = response.json()
    duration_ms = json_response.get("duration_ms")
    artists = json_response.get("artists") or []
    artist = artists[0] if artists and isinstance(artists[0], dict) else {}
    album = json_response.get("album") or {}
    if duration_ms is None or not isinstance(album, dict):
        raise ValueError("Spotify Web API track data is missing or malformed")

    track_uri_value = json_response.get("uri", track_uri)
    artist_uri = artist.get("uri", "")
    album_uri = album.get("uri", "")
    album_image_url = spotify_select_largest_image_url(album.get("images"))

    return {"sp_track_duration": int(int(duration_ms) / 1000), "sp_track_url": ((json_response.get("external_urls") or {}).get("spotify") or spotify_convert_uri_to_url(track_uri_value)), "sp_track_uri": track_uri_value, "sp_track_name": json_response.get("name"), "sp_artist_url": ((artist.get("external_urls") or {}).get("spotify") or spotify_convert_uri_to_url(artist_uri)), "sp_artist_uri": artist_uri, "sp_artist_name": artist.get("name"), "sp_artists": spotify_track_artist_names((item.get("uri"), item.get("name")) for item in artists if isinstance(item, dict)), "sp_album_url": ((album.get("external_urls") or {}).get("spotify") or spotify_convert_uri_to_url(album_uri)), "sp_album_uri": album_uri, "sp_album_name": album.get("name"), "sp_album_image_url": album_image_url}


# Selects the legacy or web-player track backend and falls back automatically
def spotify_get_track_info(access_token, track_uri, oauth_app=False):
    global SP_WEB_TRACK_BACKEND_PREFERRED, SP_WEB_TRACK_API_FAILURES

    api_error = None
    api_available = bool(oauth_app and access_token) or spotify_has_oauth_app_credentials()
    if api_available and not SP_WEB_TRACK_BACKEND_PREFERRED:
        try:
            info = _spotify_get_track_info_api(access_token, track_uri, oauth_app)
            SP_WEB_TRACK_API_FAILURES = 0
            return info
        except Exception as error:
            if is_too_many_open_files(error):
                print_recovery_advice(classify_recovery_error(error))
                raise SystemExit(1)
            api_error = error
            SP_WEB_TRACK_API_FAILURES += 1
            if spotify_should_latch_web_backend(error, SP_WEB_TRACK_API_FAILURES):
                SP_WEB_TRACK_BACKEND_PREFERRED = True
                debug_print("Track metadata backend", api="legacy Web API", outcome="degraded", failures=SP_WEB_TRACK_API_FAILURES, status=spotify_get_error_status_code(error), fallback="web-player backend for remaining tracks")
                verbose_notice("Track metadata switched to the web-player backend after legacy API failures")
            else:
                debug_print("Track metadata backend", api="legacy Web API", uri=track_uri, failures=SP_WEB_TRACK_API_FAILURES, outcome="failed", error=f"{type(error).__name__}: {error}")

    try:
        return spotify_get_track_info_web(track_uri)
    except Exception as web_error:
        if is_too_many_open_files(web_error):
            print_recovery_advice(classify_recovery_error(web_error))
            raise SystemExit(1)
        debug_print("spotify_get_track_info(): web-player backend", uri=track_uri, outcome="failed", error=f"{type(web_error).__name__}: {web_error}")
        if api_error is not None:
            raise RuntimeError(f"Both Spotify track metadata backends failed for {track_uri}: Web API: {api_error}. Web player: {web_error}")
        raise


# Checks if a Spotify user URI ID has been deleted
def is_user_removed(access_token, user_uri_id, oauth_app=False):
    # Use internal Spotify API (official /users/{id} endpoint was removed in Feb 2026)
    url = f"https://spclient.wg.spotify.com/user-profile-view/v3/profile/{user_uri_id}?playlist_limit=0&artist_limit=0&episode_limit=0&market=from_token"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "User-Agent": USER_AGENT
    }

    if TOKEN_SOURCE == "cookie" and not oauth_app:
        headers.update({
            "Client-Id": SP_CACHED_CLIENT_ID
        })

    alarm_state = _start_timeout_alarm(FUNCTION_TIMEOUT + 2)

    try:
        temp_session = req.Session()
        temp_session.headers.update(headers)

        debug_print("HTTP GET", url=url, context="user removed check", headers=sanitize_debug_headers(headers))
        response = temp_session.get(url, timeout=FUNCTION_TIMEOUT, verify=VERIFY_SSL)
        debug_print("HTTP GET", url=url, context="user removed check", status=response.status_code)

        if response.status_code == 429:
            return False

        if response.status_code == 404:
            return True
        return False
    except TimeoutException:
        return False
    except req.HTTPError as e:
        if e.response is not None and e.response.status_code == 429:
            return False
        elif e.response is not None and e.response.status_code == 404:
            return True
        return False
    except Exception:
        return False
    finally:
        _restore_timeout_alarm(alarm_state)


# Builds a safe Spotify track URI for local playback integrations
def spotify_playback_uri(sp_track_uri_id) -> str:
    if not isinstance(sp_track_uri_id, str) or re.fullmatch(r"[A-Za-z0-9]+", sp_track_uri_id) is None:
        raise ValueError("Spotify playback track ID must contain only ASCII letters and digits")
    return f"spotify:track:{sp_track_uri_id}"


# Opens one validated Spotify track through the selected macOS integration
def spotify_macos_play_song(sp_track_uri_id, method=SPOTIFY_MACOS_PLAYING_METHOD):
    track_uri = spotify_playback_uri(sp_track_uri_id)
    if method == "apple-script":   # apple-script
        script = f'tell app "Spotify" to play track "{track_uri}"'
        proc = subprocess.Popen(['osascript', '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        stdout, stderr = proc.communicate(script)
    else:                          # trigger-url - just trigger track URL in the client
        subprocess.call(('open', spotify_convert_uri_to_url(track_uri)))


# Applies a play or pause action through the selected macOS integration
def spotify_macos_play_pause(action, method=SPOTIFY_MACOS_PLAYING_METHOD):
    if method == "apple-script":   # apple-script
        if str(action).lower() == "pause":
            script = 'tell app "Spotify" to pause'
            proc = subprocess.Popen(['osascript', '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            stdout, stderr = proc.communicate(script)
        elif str(action).lower() == "play":
            script = 'tell app "Spotify" to play'
            proc = subprocess.Popen(['osascript', '-'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            stdout, stderr = proc.communicate(script)


# Opens one validated Spotify track through the selected Linux integration
def spotify_linux_play_song(sp_track_uri_id, method=SPOTIFY_LINUX_PLAYING_METHOD):
    track_uri = spotify_playback_uri(sp_track_uri_id)
    if method == "dbus-send":      # dbus-send
        subprocess.call(("dbus-send", "--type=method_call", "--dest=org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player.OpenUri", f"string:{track_uri}"))
    elif method == "qdbus":        # qdbus
        subprocess.call(("qdbus", "org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player.OpenUri", track_uri))
    else:                          # trigger-url - just trigger track URL in the client
        subprocess.call(('xdg-open', spotify_convert_uri_to_url(track_uri)), stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)


# Applies a play or pause action through the selected Linux integration
def spotify_linux_play_pause(action, method=SPOTIFY_LINUX_PLAYING_METHOD):
    if method == "dbus-send":      # dbus-send
        if str(action).lower() == "pause":
            subprocess.call(("dbus-send", "--type=method_call", "--dest=org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player.Pause"))
        elif str(action).lower() == "play":
            subprocess.call(("dbus-send", "--type=method_call", "--dest=org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player.Play"))
    elif method == "qdbus":        # qdbus
        if str(action).lower() == "pause":
            subprocess.call(("qdbus", "org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player.Pause"))
        elif str(action).lower() == "play":
            subprocess.call(("qdbus", "org.mpris.MediaPlayer2.spotify", "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player.Play"))


# Opens one validated Spotify track through the selected Windows integration
def spotify_win_play_song(sp_track_uri_id, method=SPOTIFY_WINDOWS_PLAYING_METHOD):
    WIN_SPOTIFY_APP_PATH = r'%APPDATA%\Spotify\Spotify.exe'
    track_uri = spotify_playback_uri(sp_track_uri_id)

    if method == "start-uri":      # start-uri
        # os.startfile exists only on Windows, so the lookup stays dynamic to keep the type checker quiet on other platforms
        getattr(os, "startfile")(track_uri)  # noqa: B009
    elif method == "spotify-cmd":  # spotify-cmd
        subprocess.call((os.path.expandvars(WIN_SPOTIFY_APP_PATH), f"--uri={track_uri}"))
    else:                          # trigger-url - just trigger track URL in the client
        getattr(os, "startfile")(spotify_convert_uri_to_url(track_uri))  # noqa: B009


# Finds one optional config file using the selected default filename
def _find_config_file(cli_path, default_filename):
    """Return the first config file, without fallback for a missing explicit path."""

    if cli_path:
        p = Path(os.path.expanduser(cli_path))
        return str(p) if p.is_file() else None

    candidates = [
        Path.cwd() / default_filename,
        Path.home() / f".{default_filename}",
        Path(__file__).parent / default_filename,
    ]

    for p in candidates:
        if p.is_file():
            return str(p)
    return None


# Keeps argparse from colouring its own help, so the help screen is coloured by this tool alone and --no-color is
# not left with a second palette to silence. From Python 3.14 argparse colours the help by default on a terminal
def argparse_color_kwargs() -> dict[str, Any]:
    return {"color": False} if sys.version_info >= (3, 14) else {}


# Finds the optional Friend Activity config file
def find_config_file(cli_path=None):
    return _find_config_file(cli_path, DEFAULT_CONFIG_FILENAME)


# Finds the optional scrobble health config file
def find_scrobble_health_config_file(cli_path=None):
    return _find_config_file(cli_path, SCROBBLE_HEALTH_CONFIG_FILENAME)


# Returns the --config-file value from raw arguments, before argparse has run
def early_config_file_argument(arguments=None):
    values = list(sys.argv[1:] if arguments is None else arguments)
    for index, argument in enumerate(values):
        if argument == "--config-file" and index + 1 < len(values):
            return values[index + 1]
        if argument.startswith("--config-file="):
            return argument.split("=", 1)[1]
    return None


# Applies the config settings that take effect before argument parsing, leaving errors to the later load
# The startup banner and the screen clear both run before argparse, so colour has to be resolved here or a
# configured COLORED_OUTPUT would only take effect after the first output was already written
def apply_early_output_config() -> None:
    global CLEAR_SCREEN, COLORED_OUTPUT, COLOR_THEME
    try:
        cli_path = early_config_file_argument()
        if cli_path is not None and cli_path.casefold() == "none":
            # Config discovery is disabled for this run, so there is nothing to peek at
            return
        scrobble_health_cli = "scrobble_health" in sys.argv[1:] or "--authorize-scrobble-health" in sys.argv[1:] or "--setup-scrobble-health" in sys.argv[1:]
        expanded_path = os.path.expanduser(cli_path) if cli_path else None
        config_path = find_scrobble_health_config_file(expanded_path) if scrobble_health_cli else find_config_file(expanded_path)
        if not config_path:
            return
        # Reading a config no longer runs it, so this early peek cannot have side effects
        values = parse_config_content(Path(config_path).read_text(encoding="utf-8"), str(config_path))
    except Exception:
        # A broken or unreadable config is reported with full detail once arguments are parsed
        return
    if isinstance(values.get("CLEAR_SCREEN"), bool):
        CLEAR_SCREEN = values["CLEAR_SCREEN"]
    if isinstance(values.get("COLORED_OUTPUT"), bool):
        COLORED_OUTPUT = values["COLORED_OUTPUT"]
    # --help is printed and exited from inside argparse, long before the config load, so the help_* overrides
    # have to be here or they could never colour the one screen they name. Unusable styles are dropped downstream
    if isinstance(values.get("COLOR_THEME"), dict):
        COLOR_THEME = values["COLOR_THEME"]


# Loads one UTF-8 literal config atomically and optionally collects structured failures and ignored settings
def load_config_file(config_path, namespace=None, error_out=None, report_errors=True, retired_out=None):
    target_namespace = globals() if namespace is None else namespace
    retired_settings: List[str] = []
    try:
        with open(config_path, "r", encoding="utf-8") as config_file:
            source = config_file.read()
        parsed_values = parse_config_content(source, str(config_path), retired_settings)
        target_namespace.update(parsed_values)
        # Only a load that reaches the module settings records a choice, not a copy read for the wizard or a report
        if target_namespace is globals():
            CONFIGURED_SETTING_NAMES.update(parsed_values)
        if report_errors:
            debug_print("Configuration applied", path=config_path, settings=len(parsed_values))
        if retired_out is not None:
            retired_out.extend(retired_settings)
        if retired_settings and report_errors:
            quoted_path = "'" + str(config_path) + "'"
            print(f"* Note: {describe_retired_settings(retired_settings, quoted_path)}")
        return True
    except SyntaxError as exc:
        details = [f"Config file '{config_path}' has invalid Python syntax"]
        if exc.lineno is not None:
            details.append(f"Line: {exc.lineno}")
        details.append(f"Parser: {exc.msg}")
        summary = f"{details[0]} ({', '.join(details[1:])})" if len(details) > 1 else details[0]
        advice = make_recovery_advice("config.invalid", summary, recovery_fix_with_guide("Correct the line and matching quotes. For Windows paths use forward slashes or doubled backslashes then retry", CONFIG_GUIDE_URL), False, " | ".join(details))
        if error_out is not None:
            error_out.append(advice)
        if report_errors:
            print(render_recovery_error(RecoveryError(advice)))
        return False
    except UnicodeDecodeError as exc:
        advice = make_recovery_advice("config.invalid", f"Config file '{config_path}' is not valid UTF-8", recovery_fix_with_guide("Save the file as UTF-8 then retry", CONFIG_GUIDE_URL), False, f"{type(exc).__name__}: {exc}")
        if error_out is not None:
            error_out.append(advice)
        if report_errors:
            print(render_recovery_error(RecoveryError(advice)))
        return False
    except ValueError as exc:
        detail = f"Config file '{config_path}' contains unsupported content: {exc}"
        advice = make_recovery_advice("config.invalid", detail, recovery_fix_with_guide("Use only documented NAME = literal assignments from the generated configuration then retry", CONFIG_GUIDE_URL), False, f"{type(exc).__name__}: {exc}")
        if error_out is not None:
            error_out.append(advice)
        if report_errors:
            print(render_recovery_error(RecoveryError(advice)))
        return False
    except Exception as exc:
        advice = classify_recovery_error(exc, "config_invalid", f"Config file '{config_path}' failed with {type(exc).__name__}: {exc}")
        if error_out is not None:
            error_out.append(advice)
        if report_errors:
            print(render_recovery_error(RecoveryError(advice)))
        return False


# Creates one doctor result while ensuring all displayed fields are secret-safe
def make_doctor_check(section: str, status: str, label: str, detail: Any = "", advice: Optional[RecoveryAdvice] = None) -> DoctorCheck:
    if status not in DOCTOR_STATUSES:
        raise ValueError(f"Unsupported doctor status: {status}")
    # A row the user has to act on is useless without an action, so the row is rejected rather than printed bare
    if status in ("WARN", "FAIL") and (advice is None or not advice.fix):
        raise ValueError(f"Doctor {status} rows require a fix")
    safe_label = sanitize_error_text(label)
    safe_detail = sanitize_error_text(detail)
    # Several advice objects carry the same text as their summary, and printing it twice reads as two problems
    return DoctorCheck(section, status, safe_label, "" if safe_detail == safe_label else safe_detail, advice)


# Explains what missing artwork support means for the current NTFY_IMAGES setting and how to install it
def doctor_notification_images_detail() -> str:
    if NTFY_IMAGES:
        return "NTFY_IMAGES is enabled, so ntfy alerts are sent as text only until Pillow is installed. Every other feature is unaffected"
    return "Required only when NTFY_IMAGES attaches artwork to ntfy alerts, which is currently disabled. Every other feature is unaffected"


# Returns the action that installs Pillow, which the published Docker images already carry
def doctor_notification_images_fix() -> str:
    install_command = notification_images_install_command()
    return f"Install it with: {install_command}" if install_command else "The published Docker images already include it, so rebuild from one of them"


# Checks the active Python version and required or optional runtime dependencies
def doctor_check_environment(version_info=None, spec_finder: Optional[Callable[[str], Any]] = None) -> List[DoctorCheck]:
    checks: List[DoctorCheck] = []
    selected_version = sys.version_info if version_info is None else version_info
    version_text = ".".join(str(part) for part in tuple(selected_version)[:3])
    minimum_detail = f"Minimum supported version: {MINIMUM_PYTHON_VERSION_TEXT}"
    if tuple(selected_version)[:2] >= MINIMUM_PYTHON_VERSION:
        checks.append(make_doctor_check("Environment", "PASS", f"Python {version_text} is supported", minimum_detail))
    else:
        advice = make_recovery_advice("dependency.missing", f"Python {version_text} is unsupported", recovery_fix_with_guide(f"Install Python {MINIMUM_PYTHON_VERSION_TEXT} or newer then retry", INSTALLATION_GUIDE_URL), False)
        checks.append(make_doctor_check("Environment", "FAIL", advice.summary, minimum_detail, advice))

    find_spec = importlib.util.find_spec if spec_finder is None else spec_finder
    required = (("requests", "requests"), ("dateutil", "python-dateutil"), ("urllib3", "urllib3"), ("dotenv", "python-dotenv"), ("wcwidth", "wcwidth"), ("pyotp", "pyotp"))
    for module_name, package_name in required:
        try:
            present = find_spec(module_name) is not None
        except (ImportError, ValueError):
            present = False
        if present:
            checks.append(make_doctor_check("Environment", "PASS", f"Required dependency {package_name} is installed"))
        else:
            advice = make_recovery_advice("dependency.missing", f"Required dependency {package_name} is missing", recovery_fix_with_guide(f'Install it with: pip3 install "{package_name}"', INSTALLATION_GUIDE_URL), False)
            checks.append(make_doctor_check("Environment", "FAIL", advice.summary, advice=advice))

    optional = (("spotipy", "Spotipy", "Used only for legacy OAuth metadata"), ("pycookiecheat", "pycookiecheat", "Used only for importing cookies from Chromium-based browsers. Firefox cookie import does not need it"), ("PIL", "Pillow", "Used only for artwork attachments in ntfy alerts"))
    # The classic Command Prompt is the only place this library changes anything, so a machine it cannot affect is not warned about a package it does not need
    if platform.system() == "Windows":
        optional += (("colorama", "colorama", "Used only for coloured output in the classic Windows Command Prompt"),)
    for module_name, package_name, purpose in optional:
        try:
            present = find_spec(module_name) is not None
        except (ImportError, ValueError):
            present = False
        if present:
            checks.append(make_doctor_check("Environment", "PASS", f"Optional dependency {package_name} is installed", purpose))
        else:
            missing_fix = f"Install it with: pip3 install {package_name}"
            if module_name == "pycookiecheat":
                missing_purpose = "Required only for importing cookies from Chromium-based browsers. Every other feature is unaffected. Firefox cookie import is also unaffected"
            elif module_name == "PIL":
                missing_purpose = doctor_notification_images_detail()
                missing_fix = doctor_notification_images_fix()
            elif module_name == "colorama":
                missing_purpose = "Coloured output may not render in the classic Windows Command Prompt. Every other feature is unaffected"
                missing_fix = "Install it with: pip3 install colorama. Or use Windows Terminal, which needs nothing extra"
            else:
                missing_purpose = f"Optional: {purpose}. Every other feature is unaffected when this feature is unused"
            advice = make_recovery_advice("dependency.missing", f"Optional dependency {package_name} is not installed", recovery_fix_with_guide(missing_fix, INSTALLATION_GUIDE_URL), False)
            checks.append(make_doctor_check("Environment", "WARN", advice.summary, missing_purpose, advice))
    return checks


# Returns the container playback warning only when host auto-play was requested
def container_playback_warning() -> Optional[str]:
    if is_container_environment() and TRACK_SONGS:
        return CONTAINER_PLAYBACK_WARNING
    return None


# Reports the default container host playback limitation without failing the doctor
def doctor_check_container_playback() -> List[DoctorCheck]:
    warning = container_playback_warning()
    if warning is None:
        return []
    advice = make_recovery_advice("config.invalid", "Container host Spotify auto-play is unavailable by default", recovery_fix_with_guide("Run Spotify Monitor on the host, or disable TRACK_SONGS inside the container", CONFIG_GUIDE_URL), False)
    return [make_doctor_check("Environment", "WARN", advice.summary, warning, advice)]


# Returns the nearest existing parent for a path without creating directories
def nearest_existing_parent(path: Path) -> Path:
    candidate = path.expanduser()
    if candidate.exists():
        return candidate if candidate.is_dir() else candidate.parent
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    return candidate


# Resolves the target or mode-specific suffix used by the runtime log file
def resolve_log_file_suffix(target_value=None, lastfm_username=None) -> str:
    if FILE_SUFFIX:
        return str(FILE_SUFFIX)
    if lastfm_username is not None:
        safe_lastfm_suffix = re.sub(r"[^A-Za-z0-9._-]+", "_", str(lastfm_username)).strip("._")
        return f"lastfm_{safe_lastfm_suffix or 'scrobble_health'}"
    if target_value:
        return resolve_target_user_id(target_value, None) or ""
    return ""


# Builds the exact log path used for one effective suffix
def build_log_path(base_path, suffix: str) -> Path:
    log_path = Path(os.path.expanduser(str(base_path)))
    if log_path.suffix == "" and suffix:
        log_path = log_path.parent / f"{log_path.name}_{suffix}.log"
    return log_path


# Names every on/off setting holding something other than True or False, since a string such as "false" would count as on
def runtime_boolean_errors() -> List[str]:
    errors = []
    for statement in ast.parse(CONFIG_BLOCK, "<built-in-config>", "exec").body:
        if isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name) and isinstance(statement.value, ast.Constant) and isinstance(statement.value.value, bool):
            value = globals().get(statement.targets[0].id)
            if not isinstance(value, bool):
                errors.append(f"{statement.targets[0].id} must be True or False, not {value!r}")
    return errors


# Returns all type and range errors in settings that control runtime timing or counts
def runtime_configuration_errors() -> List[str]:
    errors: List[str] = []
    positive_numbers = (("SPOTIFY_LIVE_CHECK_INTERVAL", SPOTIFY_LIVE_CHECK_INTERVAL), ("SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL", SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL), ("SPOTIFY_LIVE_ERROR_INTERVAL", SPOTIFY_LIVE_ERROR_INTERVAL), ("SPOTIFY_LIVE_INACTIVITY_CHECK", SPOTIFY_LIVE_INACTIVITY_CHECK), ("SPOTIFY_CHECK_INTERVAL", SPOTIFY_CHECK_INTERVAL), ("SPOTIFY_ERROR_INTERVAL", SPOTIFY_ERROR_INTERVAL), ("SPOTIFY_INACTIVITY_CHECK", SPOTIFY_INACTIVITY_CHECK), ("SPOTIFY_DISAPPEARED_CHECK_INTERVAL", SPOTIFY_DISAPPEARED_CHECK_INTERVAL), ("SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL", SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL), ("SCROBBLE_HEALTH_CHECK_INTERVAL", SCROBBLE_HEALTH_CHECK_INTERVAL), ("SCROBBLE_HEALTH_DEAD_PERIOD", SCROBBLE_HEALTH_DEAD_PERIOD), ("SCROBBLE_HEALTH_MATCH_WINDOW", SCROBBLE_HEALTH_MATCH_WINDOW), ("SCROBBLE_HEALTH_LOOKBACK", SCROBBLE_HEALTH_LOOKBACK), ("CHECK_INTERNET_TIMEOUT", CHECK_INTERNET_TIMEOUT), ("TOKEN_RETRY_TIMEOUT", TOKEN_RETRY_TIMEOUT))
    nonnegative_numbers = (("LIVENESS_CHECK_INTERVAL", LIVENESS_CHECK_INTERVAL), ("SCROBBLE_HEALTH_REPEAT_INTERVAL", SCROBBLE_HEALTH_REPEAT_INTERVAL), ("SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE", SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE), ("FRIEND_ACTIVITY_GLITCH_HOLD", FRIEND_ACTIVITY_GLITCH_HOLD))
    positive_integers = (("SCROBBLE_HEALTH_MIN_UNMATCHED", SCROBBLE_HEALTH_MIN_UNMATCHED), ("TOKEN_MAX_RETRIES", TOKEN_MAX_RETRIES), ("SPOTIFY_LIVE_DISAPPEARED_COUNTER", SPOTIFY_LIVE_DISAPPEARED_COUNTER))
    for name, value in positive_numbers:
        if not finite_number(value) or value <= 0:
            errors.append(f"{name} must be a number greater than zero, not {value!r}")
    for name, value in nonnegative_numbers:
        if not finite_number(value) or value < 0:
            errors.append(f"{name} must be a number zero or greater, not {value!r}")
    for name, value in positive_integers:
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            errors.append(f"{name} must be an integer greater than zero, not {value!r}")
    if not isinstance(SMTP_PORT, int) or isinstance(SMTP_PORT, bool) or not 1 <= SMTP_PORT <= 65535:
        errors.append(f"SMTP_PORT must be an integer from 1 through 65535, not {SMTP_PORT!r}")
    if SP_USER_GOT_OFFLINE_TRACK_ID and (not isinstance(SP_USER_GOT_OFFLINE_TRACK_ID, str) or re.fullmatch(r"[A-Za-z0-9]+", SP_USER_GOT_OFFLINE_TRACK_ID) is None):
        errors.append("SP_USER_GOT_OFFLINE_TRACK_ID must be a raw Spotify track ID containing only ASCII letters and digits")
    return errors


# Returns whether one secret holds a usable value, treating the shipped 'your_...' defaults as unset
def doctor_secret_is_set(value) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not value.strip().startswith("your_")


# Returns the diagnostic fields describing one secret, keeping the length out of the value so a line still splits on ", "
def secret_fields(value, key=None) -> Dict[str, Any]:
    return {"value": "set" if doctor_secret_is_set(value) else "not set", "chars": len(str(value).strip()) if key in FIXED_LENGTH_SECRET_KEYS and doctor_secret_is_set(value) else None}


# Records where one secret resolved from and traces it, so a later layer overwrites the earlier answer instead of adding to it
def record_secret_source(name: str, source: str, value: Any = None) -> None:
    if source not in SECRET_SOURCE_ORDER:
        raise ValueError(f"Unsupported secret source: {source}")
    resolved = globals().get(name) if value is None else value
    # A placeholder is not a value, so it earns neither a source nor a row
    if not doctor_secret_is_set(resolved):
        SECRET_SOURCES.pop(name, None)
        return
    SECRET_SOURCES[name] = source
    debug_print("Secret resolution", name=name, source=source, **secret_fields(resolved, name))


# Reports that no layer supplied a secret, called once the command line has had its say so the answer is final
def trace_unresolved_secrets() -> None:
    if not SECRET_SOURCES:
        debug_print("No private settings were resolved from config, dotenv, environment or the command line")


# Groups configured secret names by the source each value actually came from
def doctor_secret_sources(env_path=None) -> Tuple[List[str], List[str], List[str], List[str]]:
    from_file: List[str] = []
    from_environment: List[str] = []
    from_settings: List[str] = []
    from_command_line: List[str] = []
    for key in SECRET_KEYS:
        if not doctor_secret_is_set(globals().get(key)):
            continue
        source = SECRET_SOURCES.get(key, "configuration file or command line")
        if source.startswith("dotenv file"):
            from_file.append(key)
        elif source == "environment":
            from_environment.append(key)
        # A secret passed as an argument is known exactly, unlike one that only defaulted to the settings bucket
        elif source == "command line":
            from_command_line.append(key)
        else:
            from_settings.append(key)
    return from_file, from_environment, from_settings, from_command_line


# Reports which secrets are in effect and where each one was read from
def doctor_secret_checks(env_path=None) -> List[DoctorCheck]:
    from_file, from_environment, from_settings, from_command_line = doctor_secret_sources(env_path)
    checks: List[DoctorCheck] = []
    if from_file:
        checks.append(make_doctor_check("Configuration", "PASS", "Secrets loaded from the dotenv file", ", ".join(from_file)))
    if from_environment:
        checks.append(make_doctor_check("Configuration", "PASS", "Secrets loaded from the environment", ", ".join(from_environment)))
    if from_settings:
        checks.append(make_doctor_check("Configuration", "PASS", "Secrets loaded from the configuration file", ", ".join(from_settings)))
    if from_command_line:
        checks.append(make_doctor_check("Configuration", "PASS", "Secrets loaded from the command line", ", ".join(from_command_line)))
    if not checks:
        checks.append(make_doctor_check("Configuration", "PASS", "No secrets loaded", "Nothing was read from a dotenv file, the environment, the configuration file or the command line"))
    return checks


# The values this file defines for the settings checked below, so a configuration file that makes one
# unusable can be reported and then ignored instead of stopping the commands that exist to correct it
BUILT_IN_SHAPE_SETTINGS = {name: globals()[name] for name in ('SP_LOGFILE', 'CSV_FILE', 'MONITOR_LIST_FILE', 'DOTENV_FILE', 'COLOR_THEME', 'TRUNCATE_CHARS', 'SP_APP_TOKENS_FILE', 'LOGIN_REQUEST_BODY_FILE', 'CLIENTTOKEN_REQUEST_BODY_FILE', 'FLAG_FILE', 'SCROBBLE_HEALTH_STATE_FILE') if name in globals()}

# Shape errors whose settings were replaced with the built-in values, so doctor still names them
DISCARDED_SETTING_ERRORS = []


# True when the selected command exists to correct the configuration, so a malformed setting is reported
# there instead of stopping the one run that could repair it
def command_reports_configuration(args=None):
    # Read from the parsed namespace rather than the raw words, since argparse also accepts abbreviations
    return any(getattr(args, name, False) for name in ("doctor", "setup", "set_lastfm_credentials", "set_smtp_password", "set_sp_dc", "set_webhook_url"))


# Validates effective path settings before startup expands or opens them
def prepare_configured_paths(args):
    overrides = {'DOTENV_FILE': 'env_file', 'CSV_FILE': 'csv_file', 'MONITOR_LIST_FILE': 'monitor_list'}
    overrides.update({'LOGIN_REQUEST_BODY_FILE': 'login_request_body_file', 'CLIENTTOKEN_REQUEST_BODY_FILE': 'clienttoken_request_body_file', 'FLAG_FILE': 'flag_file'})
    settings = globals().copy()
    for name, argument in overrides.items():
        value = getattr(args, argument, None)
        if value:
            settings[name] = value
    if getattr(args, "truncate", None) is not None:
        settings["TRUNCATE_CHARS"] = args.truncate
        globals()["TRUNCATE_CHARS"] = args.truncate
    errors = configuration_shape_errors(settings)
    if not errors:
        # Cleared here so a run that starts with usable settings cannot inherit an earlier run's report
        DISCARDED_SETTING_ERRORS.clear()
        return
    advice = make_recovery_advice("config.invalid", "Invalid settings: " + ". ".join(errors), recovery_fix_with_guide("Correct the named settings in the configuration file or command line", CONFIG_GUIDE_URL), False)
    # A monitoring run cannot continue on a value this broken, but doctor, the setup wizard and the secret
    # commands are how it gets corrected, so they fall back to the built-in values and report the setting
    if not command_reports_configuration(args):
        print_recovery_advice(advice)
        raise SystemExit(1)
    DISCARDED_SETTING_ERRORS[:] = errors
    # Only the values that are broken after command-line overrides are replaced, so an override still wins
    for name, built_in in BUILT_IN_SHAPE_SETTINGS.items():
        if name in settings and configuration_shape_errors({name: settings[name]}):
            globals()[name] = built_in
    # Doctor lists the same settings as report rows, so a warning above it would only say them twice
    if not getattr(args, "doctor", False):
        print_recovery_advice(advice, label="Warning")
        print()


# Names malformed path and color settings before diagnostics consume their values
def configuration_shape_errors(settings=None):
    errors = list(DISCARDED_SETTING_ERRORS) if settings is None else []
    settings = globals() if settings is None else settings
    for name in ('SP_LOGFILE', 'CSV_FILE', 'MONITOR_LIST_FILE', 'DOTENV_FILE', 'SP_APP_TOKENS_FILE', 'LOGIN_REQUEST_BODY_FILE', 'CLIENTTOKEN_REQUEST_BODY_FILE', 'FLAG_FILE', 'SCROBBLE_HEALTH_STATE_FILE'):
        if name in settings and not isinstance(settings[name], (str, os.PathLike)):
            errors.append(f"{name} must be a path string")
    width = settings.get("TRUNCATE_CHARS", 0)
    if not isinstance(width, int) or isinstance(width, bool) or width < 0:
        errors.append("TRUNCATE_CHARS must be an integer zero or greater")
    theme = settings.get("COLOR_THEME", {})
    if not isinstance(theme, dict):
        errors.append("COLOR_THEME must be a dictionary of style strings")
    else:
        errors.extend(f"COLOR_THEME[{key!r}] must be a style string" for key, value in theme.items() if not isinstance(value, str))
    return errors


# Replaces every setting still holding a value this file cannot use with the built-in one, so a report reached
# from any entry point reads a usable value after it has named the setting
def discard_invalid_shape_settings():
    for name, built_in in BUILT_IN_SHAPE_SETTINGS.items():
        if configuration_shape_errors({name: globals().get(name)}):
            globals()[name] = built_in


# Validates effective config values and configured file destinations without writing them
def doctor_check_configuration(config_path=None, env_path=None, startup_checks: Sequence[DoctorCheck] = (), target_value=None, lastfm_username=None) -> List[DoctorCheck]:
    # Read before the unusable values are replaced, so each row names the value the user configured
    # Reported as ordinary rows so one malformed setting cannot hide the rest of the configuration report
    checks = [make_doctor_check("Configuration", "FAIL", detail, advice=make_recovery_advice("config.invalid", detail, recovery_fix_with_guide("Correct the named setting in the configuration file", CONFIG_GUIDE_URL), False)) for detail in configuration_shape_errors()]
    checks.extend(list(startup_checks))
    discard_invalid_shape_settings()
    if not any(check.section == "Configuration" and "configuration file" in check.label.lower() for check in checks):
        if config_path:
            checks.append(make_doctor_check("Configuration", "PASS", "Configuration file loaded", f"Path: {config_path}"))
        else:
            checks.append(make_doctor_check("Configuration", "PASS", "No configuration file selected", "Using built-in defaults and command-line overrides"))
    if not any(check.section == "Configuration" and "dotenv" in check.label.lower() for check in checks):
        if env_path:
            checks.append(make_doctor_check("Configuration", "PASS", "Dotenv file loaded", f"Path: {env_path}"))
        else:
            checks.append(make_doctor_check("Configuration", "PASS", "No dotenv file selected", "Using environment variables and other configured sources"))
    checks.extend(doctor_secret_checks(env_path))

    if live_activity_backend():
        interval_floor = DOCTOR_MIN_SAFE_LIVE_CHECK_INTERVAL
        interval_settings = (("SPOTIFY_LIVE_CHECK_INTERVAL", SPOTIFY_LIVE_CHECK_INTERVAL), ("SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL", SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL), ("SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL", SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL))
    else:
        interval_floor = DOCTOR_MIN_SAFE_CHECK_INTERVAL
        interval_settings = (("SPOTIFY_CHECK_INTERVAL", SPOTIFY_CHECK_INTERVAL), ("SPOTIFY_DISAPPEARED_CHECK_INTERVAL", SPOTIFY_DISAPPEARED_CHECK_INTERVAL))
    short_intervals = [(name, value) for name, value in interval_settings if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < interval_floor]
    if short_intervals:
        intervals = ", ".join(f"{display_time(value)} between checks ({name})" for name, value in short_intervals)
        advice = make_recovery_advice("spotify.rate_limited", "Check intervals are short enough to be rate limited", recovery_fix_with_guide(f"Raise {' and '.join(name for name, _ in short_intervals)} to at least {interval_floor} seconds", INTERVALS_GUIDE_URL), True)
        checks.append(make_doctor_check("Configuration", "WARN", "Check intervals are short", intervals, advice))

    if MONITOR_MODE != "scrobble_health" and TOKEN_SOURCE not in ("cookie", "client"):
        advice = classify_recovery_error(context="config_invalid", detail=f"TOKEN_SOURCE must be cookie or client, not {TOKEN_SOURCE!r}")
        checks.append(make_doctor_check("Configuration", "FAIL", "TOKEN_SOURCE is invalid", advice.detail, advice))
    elif MONITOR_MODE != "scrobble_health":
        checks.append(make_doctor_check("Configuration", "PASS", f"TOKEN_SOURCE is {TOKEN_SOURCE}"))

    if MONITOR_MODE != "scrobble_health":
        try:
            endpoint, method = spotify_activity_endpoint()
            checks.append(make_doctor_check("Configuration", "PASS", f"Friend Activity backend is {FRIEND_ACTIVITY_BACKEND}", f"{method} {endpoint}"))
        except ValueError as exc:
            advice = classify_recovery_error(exc, "config_invalid")
            checks.append(make_doctor_check("Configuration", "FAIL", "FRIEND_ACTIVITY_BACKEND is invalid", advice.detail, advice))

    if MONITOR_MODE != "scrobble_health" and TOKEN_SOURCE == "cookie":
        totp_bytes_valid = totp_cipher_bytes_are_valid(TOTP_SECRET_CIPHER_BYTES)
        totp_version_valid = isinstance(TOTP_VERSION, int) and not isinstance(TOTP_VERSION, bool) and TOTP_VERSION > 0
        if totp_bytes_valid and totp_version_valid:
            checks.append(make_doctor_check("Configuration", "PASS", f"Web-player TOTP parameters are valid (v{TOTP_VERSION})"))
        else:
            advice = classify_recovery_error(context="config_invalid", detail="TOTP_VERSION must be a positive integer plus TOTP_SECRET_CIPHER_BYTES a non-empty sequence of integers; refresh them with debug/spotify_monitor_secret_grabber.py if Spotify rotated the web-player secret")
            checks.append(make_doctor_check("Configuration", "FAIL", "Web-player TOTP parameters are invalid", advice.detail, advice))

    if VERIFY_SSL:
        checks.append(make_doctor_check("Configuration", "PASS", "TLS certificate verification is on", "Every outbound request checks the server certificate"))
    else:
        advice = make_recovery_advice("config.insecure", "TLS certificate verification is off", recovery_fix_with_guide("Set VERIFY_SSL back to True unless this network intercepts TLS with its own certificate authority", TLS_GUIDE_URL), False)
        checks.append(make_doctor_check("Configuration", "WARN", "TLS certificate verification is off", "VERIFY_SSL is False, so an intercepted connection cannot be told apart from the real service", advice))

    numeric_errors = runtime_configuration_errors()
    if numeric_errors:
        advice = classify_recovery_error(context="config_invalid", detail="Invalid numeric settings: " + "; ".join(numeric_errors))
        checks.append(make_doctor_check("Configuration", "FAIL", "One or more numeric settings are invalid", advice.detail, advice))
    boolean_errors = runtime_boolean_errors()
    if boolean_errors:
        advice = classify_recovery_error(context="config_invalid", detail="Invalid on/off settings: " + "; ".join(boolean_errors))
        checks.append(make_doctor_check("Configuration", "FAIL", "One or more on/off settings are invalid", advice.detail, advice))

    if MONITOR_LIST_FILE:
        monitor_path = Path(MONITOR_LIST_FILE).expanduser()
        if monitor_path.is_file() and os.access(monitor_path, os.R_OK):
            checks.append(make_doctor_check("Configuration", "PASS", "Monitored-track list is readable", f"Path: {monitor_path}"))
        else:
            advice = classify_recovery_error(context="file_read", detail=f"Monitored-track list is unreadable: {monitor_path}")
            checks.append(make_doctor_check("Configuration", "FAIL", advice.summary, advice.detail, advice))

    destinations = []
    if CSV_FILE:
        destinations.append(("CSV destination", Path(CSV_FILE)))
    else:
        checks.append(make_doctor_check("Configuration", "PASS", "CSV logging is disabled"))
    if DISABLE_LOGGING:
        checks.append(make_doctor_check("Configuration", "PASS", "Output logging is disabled"))
    elif SP_LOGFILE:
        try:
            log_suffix = resolve_log_file_suffix(target_value, lastfm_username)
        except ValueError:
            log_suffix = ""
        if log_suffix:
            destinations.append(("Log destination", build_log_path(SP_LOGFILE, log_suffix)))
        else:
            checks.append(make_doctor_check("Configuration", "PASS", "Log destination will be finalized after a target is selected", f"Base path: {Path(os.path.expanduser(SP_LOGFILE))}"))
    for label, destination in destinations:
        parent = nearest_existing_parent(destination)
        if parent.is_dir() and os.access(parent, os.W_OK):
            checks.append(make_doctor_check("Configuration", "PASS", f"{label} appears writable", f"Path: {destination.expanduser()}"))
        else:
            advice = classify_recovery_error(context="file_write", detail=f"{label} is not writable: {destination.expanduser()}")
            checks.append(make_doctor_check("Configuration", "FAIL", advice.summary, advice.detail, advice))
    return checks


# Validates configured Spotify credentials and returns reusable activity data
def doctor_check_authentication(report: DoctorReport) -> List[DoctorCheck]:
    checks: List[DoctorCheck] = []
    context = "cookie_auth" if TOKEN_SOURCE == "cookie" else "client_auth"
    try:
        spotify_activity_endpoint()
    except ValueError as exc:
        advice = classify_recovery_error(exc, "config_invalid")
        report.authentication_advice = advice
        return [make_doctor_check("Authentication", "SKIP", "Correct the Friend Activity backend before authentication", advice.detail, advice)]
    try:
        if TOKEN_SOURCE == "cookie":
            if is_missing_or_placeholder(SP_DC_COOKIE, ("your_sp_dc_cookie_value",)):
                advice = classify_recovery_error(context="secret", detail="SP_DC_COOKIE is missing or still a placeholder")
                advice = make_recovery_advice("secret.missing", "SP_DC_COOKIE is missing or still a placeholder", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False)
                report.authentication_advice = advice
                return [make_doctor_check("Authentication", "FAIL", advice.summary, advice=advice)]
            access_token = spotify_get_access_token_from_sp_dc(SP_DC_COOKIE)
        elif TOKEN_SOURCE == "client":
            values = {"DEVICE_ID": DEVICE_ID, "SYSTEM_ID": SYSTEM_ID, "USER_URI_ID": USER_URI_ID, "REFRESH_TOKEN": REFRESH_TOKEN}
            client_settings = {"APP_VERSION": APP_VERSION, "CPU_ARCH": CPU_ARCH, "OS_BUILD": OS_BUILD, "PLATFORM": PLATFORM, "OS_MAJOR": OS_MAJOR, "OS_MINOR": OS_MINOR, "CLIENT_MODEL": CLIENT_MODEL}
            placeholders = {"DEVICE_ID": "your_spotify_app_device_id", "SYSTEM_ID": "your_spotify_app_system_id", "USER_URI_ID": "your_spotify_user_uri_id", "REFRESH_TOKEN": "your_spotify_app_refresh_token"}
            if LOGIN_REQUEST_BODY_FILE:
                try:
                    parsed_values = parse_login_request_body_file(Path(LOGIN_REQUEST_BODY_FILE).expanduser())
                    values.update(dict(zip(("DEVICE_ID", "SYSTEM_ID", "USER_URI_ID", "REFRESH_TOKEN"), parsed_values)))
                    checks.append(make_doctor_check("Authentication", "PASS", "Login Protobuf file parsed read-only", str(Path(LOGIN_REQUEST_BODY_FILE).expanduser())))
                except Exception as exc:
                    advice = classify_recovery_error(exc, "file_read", f"Login Protobuf file could not be parsed: {exc}")
                    report.authentication_advice = advice
                    return checks + [make_doctor_check("Authentication", "FAIL", "Login Protobuf file is unreadable or malformed", advice.detail, advice)]
            missing = [name for name, value in values.items() if is_missing_or_placeholder(value, (placeholders[name],))]
            if missing:
                advice = make_recovery_advice("secret.missing", "Client mode is missing required values", recovery_fix_with_guide("Provide " + ", ".join(missing) + " or re-export the Spotify desktop login request as documented", CLIENT_GUIDE_URL), False)
                report.authentication_advice = advice
                return checks + [make_doctor_check("Authentication", "FAIL", advice.summary, "Missing: " + ", ".join(missing), advice)]
            if CLIENTTOKEN_REQUEST_BODY_FILE:
                try:
                    parsed_client_values = parse_clienttoken_request_body_file(Path(CLIENTTOKEN_REQUEST_BODY_FILE).expanduser())
                    client_settings.update(dict(zip(("APP_VERSION", "_DEVICE_ID", "_SYSTEM_ID", "CPU_ARCH", "OS_BUILD", "PLATFORM", "OS_MAJOR", "OS_MINOR", "CLIENT_MODEL"), parsed_client_values)))
                    checks.append(make_doctor_check("Authentication", "PASS", "Client-token Protobuf file parsed read-only", str(Path(CLIENTTOKEN_REQUEST_BODY_FILE).expanduser())))
                except Exception as exc:
                    advice = classify_recovery_error(exc, "file_read", f"Client-token Protobuf file could not be parsed: {exc}")
                    report.authentication_advice = advice
                    return checks + [make_doctor_check("Authentication", "FAIL", "Client-token Protobuf file is unreadable or malformed", advice.detail, advice)]
            if not client_settings["APP_VERSION"]:
                try:
                    client_settings["APP_VERSION"] = ua_to_app_version(USER_AGENT)
                except Exception:
                    client_settings["APP_VERSION"] = "1.2.62.580.g7e3d9a4f"
            temporary_values = {**values, **{key: value for key, value in client_settings.items() if not key.startswith("_")}}
            saved_values = {key: globals().get(key) for key in temporary_values}
            try:
                globals().update(temporary_values)
                access_token = spotify_get_access_token_from_client_auto(values["DEVICE_ID"], values["SYSTEM_ID"], values["USER_URI_ID"], values["REFRESH_TOKEN"])
            finally:
                globals().update(saved_values)
        else:
            advice = classify_recovery_error(context="config_invalid", detail=f"Unsupported TOKEN_SOURCE: {TOKEN_SOURCE}")
            report.authentication_advice = advice
            return [make_doctor_check("Authentication", "FAIL", advice.summary, advice.detail, advice)]
    except Exception as exc:
        advice = classify_recovery_error(exc, context)
        report.authentication_advice = advice
        return checks + [make_doctor_check("Authentication", "FAIL", advice.summary, advice.detail, advice)]
    try:
        buddy_list = spotify_get_friends_json(access_token)
    except Exception as exc:
        advice = classify_recovery_error(exc, context)
        report.authentication_advice = advice
        return checks + doctor_activity_request_failure(report, access_token, advice)
    report.access_token = access_token
    report.buddy_list = buddy_list
    checks.append(make_doctor_check("Authentication", "PASS", f"Spotify {TOKEN_SOURCE} authentication succeeded", f"Access token validated through the {FRIEND_ACTIVITY_BACKEND} endpoint"))
    return checks


# Reports a failed request to the selected backend and points at the other backend when that one answers with the same token
def doctor_activity_request_failure(report: DoctorReport, access_token, advice: RecoveryAdvice) -> List[DoctorCheck]:
    # A network or local failure would stop the other request as well, so it is not tried
    if not advice.code.startswith("network.") and advice.code != "resource.exhausted":
        report.other_buddy_list = spotify_get_other_backend_friends(access_token)
    if report.other_buddy_list is None:
        return [make_doctor_check("Authentication", "FAIL", advice.summary, advice.detail, advice)]
    other_backend = other_activity_backend()
    # The classified summary may blame the credentials, which the other backend just accepted, so the raw failure is shown instead
    summary = f"The {FRIEND_ACTIVITY_BACKEND} backend request failed"
    detail = f"{advice.detail or advice.summary}. The {other_backend} backend answered with the same access token"
    switch_fix = backend_switch_fix(other_backend, report.target_value, report.config_path, report.env_path)
    fix = f"Wait and run --doctor again. If the failure continues, switch backends. {switch_fix}" if advice.retryable else switch_fix
    switch_advice = make_recovery_advice(advice.code, summary, recovery_fix_with_guide(fix, BACKEND_GUIDE_URL), advice.retryable, detail)
    return [make_doctor_check("Authentication", "PASS", f"Spotify {TOKEN_SOURCE} authentication succeeded", f"Access token validated through the {other_backend} endpoint"), make_doctor_check("Authentication", "FAIL", summary, detail, switch_advice)]


# Returns the other backend's activity response for this report, fetching it when the report has none yet
def doctor_other_backend_list(report: DoctorReport) -> Optional[dict]:
    if report.other_buddy_list is None and report.access_token:
        report.other_buddy_list = spotify_get_other_backend_friends(report.access_token)
    return report.other_buddy_list


# Confirms the endpoint the tool checks at startup answers, using the configured URL, timeout and TLS setting
def doctor_connectivity_endpoint_check() -> DoctorCheck:
    global LAST_CONNECTIVITY_ERROR
    LAST_CONNECTIVITY_ERROR = None
    if check_internet(quiet=True):
        return make_doctor_check("Connectivity", "PASS", "The connectivity endpoint is reachable", f"Endpoint: {CHECK_INTERNET_URL}")
    advice = classify_recovery_error(LAST_CONNECTIVITY_ERROR, "connectivity", f"Could not reach {CHECK_INTERNET_URL}")
    return make_doctor_check("Connectivity", "FAIL", "The connectivity endpoint could not be reached", f"Endpoint: {CHECK_INTERNET_URL}", advice)


# Reports Spotify connectivity using the authenticated request already performed
def doctor_check_connectivity(report: DoctorReport, endpoint_check: Optional[DoctorCheck] = None) -> List[DoctorCheck]:
    checks = [doctor_connectivity_endpoint_check() if endpoint_check is None else endpoint_check]
    if report.buddy_list is not None:
        return checks + [make_doctor_check("Connectivity", "PASS", "Spotify is reachable", f"Confirmed through the authenticated {FRIEND_ACTIVITY_BACKEND} request")]
    if report.other_buddy_list is not None:
        return checks + [make_doctor_check("Connectivity", "PASS", "Spotify is reachable", f"Confirmed through the authenticated {other_activity_backend()} request")]
    advice = report.authentication_advice
    if advice is not None and advice.code in ("network.unavailable", "network.timeout", "spotify.rate_limited", "spotify.unavailable"):
        return checks + [make_doctor_check("Connectivity", "FAIL", advice.summary, advice.detail, advice)]
    return checks + [make_doctor_check("Connectivity", "SKIP", "Spotify connectivity was not checked", "Authentication did not succeed, so no request was attempted")]


# Validates an optional target against the selected activity source
def doctor_check_target(report: DoctorReport, target_value=None) -> List[DoctorCheck]:
    if target_value is None or target_value == "":
        advice = classify_recovery_error(context="target_missing")
        return [make_doctor_check("Target", "WARN", "No Spotify target was provided", "Nothing will be monitored until one is given", advice)]
    try:
        target_id = resolve_target_user_id(target_value, None)
    except ValueError as exc:
        advice = classify_recovery_error(exc, "target_invalid")
        return [make_doctor_check("Target", "FAIL", advice.summary, advice.detail, advice)]
    other_backend = other_activity_backend()
    if report.buddy_list is None:
        if report.other_buddy_list is not None:
            listed = "lists" if activity_lists_user(report.other_buddy_list, target_id) else "does not list"
            return [make_doctor_check("Target", "SKIP", "The monitored profile was not checked", f"The {FRIEND_ACTIVITY_BACKEND} request failed. The {other_backend} backend {listed} target '{target_id}'")]
        return [make_doctor_check("Target", "SKIP", "The monitored profile was not checked", "Authentication did not succeed, so no lookup was attempted")]
    try:
        found, info = spotify_get_friend_info(report.buddy_list, target_id)
    except Exception as exc:
        advice = classify_recovery_error(exc, "target")
        return [make_doctor_check("Target", "FAIL", "The activity response could not be inspected", advice.detail, advice)]
    target_label = spotify_user_label(target_id, report.access_token, info.get("sp_username") or "")
    if found:
        return [make_doctor_check("Target", "PASS", f"Target '{target_label}' can be monitored", "The target is visible in the authenticated activity response")]
    if activity_lists_user(doctor_other_backend_list(report), target_id):
        # The target shares listening activity with the account, so the follow state and sharing advice would point at the wrong fix
        detail = f"Target '{target_label}' was absent from the authenticated {FRIEND_ACTIVITY_BACKEND} response but the {other_backend} backend lists it. Each backend can list users the other omits"
        advice = make_recovery_advice("target.not_visible", f"The target is visible only through the {other_backend} backend", recovery_fix_with_guide(backend_switch_fix(other_backend, report.target_value, report.config_path, report.env_path), BACKEND_GUIDE_URL), False, detail)
        return [make_doctor_check("Target", "FAIL", advice.summary, advice.detail, advice)]
    detail = f"Target '{target_label}' was absent from the authenticated {FRIEND_ACTIVITY_BACKEND} response"
    followed = doctor_target_follow_state(report, target_id)
    if followed is True:
        detail += ". The monitoring account follows the target, so the target is not sharing listening activity with it" + (" or is in a private session" if live_activity_backend() else "")
    elif followed is False:
        detail += ". The monitoring account does not follow the target"
    advice = classify_recovery_error(context="target_not_visible", detail=detail, target_user_id=target_id)
    return [make_doctor_check("Target", "FAIL", advice.summary, advice.detail, advice)]


# Reports whether the monitoring account follows the target, or None when the follow state cannot be checked
def doctor_target_follow_state(report: DoctorReport, target_id: Optional[str]) -> Optional[bool]:
    if report.access_token is None or not target_id:
        return None
    try:
        return spotify_user_is_followed(report.access_token, target_id)
    except Exception:
        return None


# Checks optional OAuth metadata configuration and live access without creating an OAuth cache
def doctor_check_optional_oauth() -> List[DoctorCheck]:
    client_present = not is_missing_or_placeholder(SP_APP_CLIENT_ID, ("your_spotify_app_client_id",))
    secret_present = not is_missing_or_placeholder(SP_APP_CLIENT_SECRET, ("your_spotify_app_client_secret",))
    if not client_present and not secret_present:
        return [make_doctor_check("Metadata", "PASS", "Legacy OAuth metadata credentials are not configured", "The web-player metadata backend remains available")]
    if client_present != secret_present:
        advice = make_recovery_advice("secret.missing", "Legacy OAuth metadata credentials are incomplete", recovery_fix_with_guide("Set both SP_APP_CLIENT_ID and SP_APP_CLIENT_SECRET or remove both to use the web-player backend", OAUTH_GUIDE_URL), False)
        return [make_doctor_check("Metadata", "WARN", advice.summary, "The web-player metadata backend remains available", advice)]
    try:
        spotipy_present = importlib.util.find_spec("spotipy") is not None
    except (ImportError, ValueError):
        spotipy_present = False
    if not spotipy_present:
        advice = make_recovery_advice("dependency.missing", "Spotipy is missing for configured legacy OAuth metadata credentials", recovery_fix_with_guide("Install spotify_monitor[legacy-oauth] or remove the optional credentials. The web-player fallback remains available", INSTALLATION_GUIDE_URL), False)
        return [make_doctor_check("Metadata", "WARN", advice.summary, advice=advice)]
    try:
        oauth_token = spotify_get_access_token_from_oauth_app(SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET, use_file_cache=False)
        if not oauth_token:
            raise RuntimeError("Spotify did not provide a legacy OAuth metadata token")
        _spotify_get_track_info_api(oauth_token, OAUTH_APP_VALIDATION_TRACK_URI, oauth_app=True)
        return [make_doctor_check("Metadata", "PASS", "Legacy OAuth metadata access succeeded", "A memory-only token and live track metadata request succeeded. No OAuth cache was written")]
    except Exception as legacy_error:
        if is_too_many_open_files(legacy_error):
            print_recovery_advice(classify_recovery_error(legacy_error))
            raise SystemExit(1)
        try:
            spotify_get_track_info_web(OAUTH_APP_VALIDATION_TRACK_URI)
        except Exception as web_error:
            if is_too_many_open_files(web_error):
                print_recovery_advice(classify_recovery_error(web_error))
                raise SystemExit(1)
            detail = f"Legacy Web API: {legacy_error}. Web player: {web_error}"
            advice = make_recovery_advice("spotify.unavailable", "Both Spotify metadata backends are unavailable", recovery_fix_with_guide("Check connectivity and Spotify service availability then run --doctor again with --debug", DOCTOR_GUIDE_URL), True, detail)
            return [make_doctor_check("Metadata", "FAIL", advice.summary, advice.detail, advice)]
        detail = f"Automatic web-player fallback succeeded after the legacy check failed: {legacy_error}"
        advice = make_recovery_advice("spotify.unavailable", "Legacy OAuth metadata access is unavailable", recovery_fix_with_guide("For a Personal tier app confirm its owner has active Spotify Premium. If Premium is inactive or legacy access remains restricted remove SP_APP_CLIENT_ID and SP_APP_CLIENT_SECRET to use the web-player backend directly or keep them while automatic fallback remains available", OAUTH_GUIDE_URL), False, detail)
        return [make_doctor_check("Metadata", "WARN", advice.summary, advice.detail, advice)]


# Determines whether email notifications are effectively enabled
def email_notifications_enabled() -> bool:
    event_notifications = any((ACTIVE_NOTIFICATION, INACTIVE_NOTIFICATION, TRACK_NOTIFICATION, SONG_NOTIFICATION, SONG_ON_LOOP_NOTIFICATION))
    configured_host = bool(SMTP_HOST) and not str(SMTP_HOST).startswith("your_smtp_server_")
    system_notifications = ERROR_NOTIFICATION or (MONITOR_MODE == "scrobble_health" and SCROBBLE_HEALTH_NOTIFICATION)
    return bool(event_notifications or (system_notifications and configured_host))


# Returns whether at least one webhook alert is enabled
def webhook_notifications_enabled() -> bool:
    event_notifications = any((WEBHOOK_ACTIVE_NOTIFICATION, WEBHOOK_INACTIVE_NOTIFICATION, WEBHOOK_TRACK_NOTIFICATION, WEBHOOK_SONG_NOTIFICATION, WEBHOOK_SONG_ON_LOOP_NOTIFICATION, WEBHOOK_ERROR_NOTIFICATION, MONITOR_MODE == "scrobble_health" and WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION))
    return bool(WEBHOOK_ENABLED and event_notifications)


# Returns the doctor row for email alerts whose settings cannot deliver, worded the same way by every sibling monitor
def doctor_email_unusable_check(detail, fix):
    advice = make_recovery_advice("smtp.invalid", EMAIL_UNUSABLE_CHECK_LABEL, recovery_fix_with_guide(fix, SMTP_GUIDE_URL), False, detail)
    return make_doctor_check("Notifications", "WARN", EMAIL_UNUSABLE_CHECK_LABEL, detail, advice)


# Validates SMTP configuration and login without sending an email
def doctor_check_notifications() -> List[DoctorCheck]:
    problem = email_settings_problem()
    if not _startup_notification_categories() and problem is None:
        advice = make_recovery_advice("smtp.invalid", "Email is configured but no alert types are selected", recovery_fix_with_guide("Turn on at least one email alert in the configuration file", SMTP_GUIDE_URL), False)
        return [make_doctor_check("Notifications", "WARN", advice.summary, "Nothing would ever be emailed", advice)]
    if not email_notifications_enabled():
        return [make_doctor_check("Notifications", "PASS", "Email notifications are disabled", "No SMTP connection was attempted and no email was sent")]
    if problem is not None:
        return [doctor_email_unusable_check(*problem)]
    smtp_object = None
    try:
        smtp_object = smtp_connect_and_login(SMTP_SSL, smtp_timeout=5)
        try:
            smtp_object.quit()
        finally:
            smtp_object = None
        return [make_doctor_check("Notifications", "PASS", SMTP_READY_CHECK_LABEL, f"Alerts: {', '.join(_startup_notification_categories())}. No email was sent during this passive check")]
    except Exception as exc:
        advice = classify_recovery_error(exc, "smtp")
        return [make_doctor_check("Notifications", "FAIL", advice.summary, advice.detail, advice)]
    finally:
        if smtp_object is not None:
            try:
                smtp_object.quit()
            except Exception:
                pass


# Checks webhook alert settings without sending a message
def doctor_check_webhook_notifications() -> List[DoctorCheck]:
    # The error alert ships on by default, so it alone cannot mean the channel was meant to be on
    deliberate_webhook_types = any((WEBHOOK_ACTIVE_NOTIFICATION, WEBHOOK_INACTIVE_NOTIFICATION, WEBHOOK_TRACK_NOTIFICATION, WEBHOOK_SONG_NOTIFICATION, WEBHOOK_SONG_ON_LOOP_NOTIFICATION, MONITOR_MODE == "scrobble_health" and WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION))
    if not WEBHOOK_ENABLED and not deliberate_webhook_types:
        return [make_doctor_check("Notifications", "PASS", "Webhook alerts are disabled")]
    if not WEBHOOK_ENABLED:
        advice = make_recovery_advice("webhook.invalid", "Webhook alert types are selected but webhooks are switched off", recovery_fix_with_guide("Set WEBHOOK_ENABLED to True, or turn the alert types off", WEBHOOK_GUIDE_URL), False)
        return [make_doctor_check("Notifications", "WARN", advice.summary, "Nothing would ever be delivered", advice)]
    if not normalized_webhook_provider():
        advice = classify_recovery_error(context="webhook_config", detail="WEBHOOK_PROVIDER must be discord or ntfy")
        return [make_doctor_check("Notifications", "FAIL", advice.summary, advice.detail, advice)]
    if not validate_webhook_url():
        advice = classify_recovery_error(context="webhook_config", detail="WEBHOOK_URL must contain a complete HTTPS link")
        # Labelled with the setting rule itself, the wording every tool in the family uses for this row
        return [make_doctor_check("Notifications", "FAIL", advice.detail, "", advice)]
    customization_error = validate_webhook_customization(normalized_webhook_provider())
    if customization_error is not None:
        advice = classify_recovery_error(context="webhook_config", detail=customization_error)
        return [make_doctor_check("Notifications", "FAIL", advice.summary, advice.detail, advice)]
    header_error = validate_webhook_headers(normalized_webhook_provider())
    if header_error is not None:
        advice = classify_recovery_error(context="webhook_config", detail=header_error)
        return [make_doctor_check("Notifications", "FAIL", advice.summary, advice.detail, advice)]
    if not webhook_notifications_enabled():
        advice = make_recovery_advice("webhook.invalid", "Webhook alerts are on but no alert types are selected", recovery_fix_with_guide("Turn on at least one webhook alert in the configuration file, or set WEBHOOK_ENABLED to False", WEBHOOK_GUIDE_URL), False)
        return [make_doctor_check("Notifications", "WARN", advice.summary, "Nothing would ever be delivered", advice)]
    return [make_doctor_check("Notifications", "PASS", f"{WEBHOOK_READY_CHECK_LABEL} for {webhook_provider_display_name()}", f"Alerts: {', '.join(_startup_webhook_notification_categories())}. The private link was not displayed. No webhook was sent during this passive check")]


# Prompts for explicit doctor delivery consent and defaults safely to no
def _doctor_ask_yes_no(question: str) -> bool:
    while True:
        try:
            value = read_interactively(input, colorize("info", f"{question} [y/N]: ")).strip().casefold()
        except EOFError:
            print("\nDelivery test skipped.")
            return False
        except KeyboardInterrupt:
            # Ctrl+C ends the run here the way it does anywhere else, rather than only declining this one test
            signal_handler(signal.SIGINT, None)
            raise
        if not value or value in ("n", "no"):
            return False
        if value in ("y", "yes"):
            return True
        print("  Please answer 'y' or 'n'.")


# Returns whether the doctor check owning one label prefix passed
def _doctor_report_has_pass(report: DoctorReport, label: str) -> bool:
    return any(check.status == "PASS" and check.label.startswith(label) for check in report.checks)


# Offers separate real delivery tests only after interactive confirmation
def _doctor_offer_notification_tests(report: DoctorReport) -> List[DoctorCheck]:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return []
    email_ready = _doctor_report_has_pass(report, SMTP_READY_CHECK_LABEL)
    webhook_ready = _doctor_report_has_pass(report, WEBHOOK_READY_CHECK_LABEL)
    if not email_ready and not webhook_ready:
        return []
    print("\n" + colorize("section", "Optional delivery tests") + "\n")
    write_notice = "Doctor may safely update a rotated Spotify recent-play refresh token. Each approved test sends one real message." if MONITOR_MODE == "scrobble_health" else "Doctor will not write files. Each approved test sends one real message."
    print(f"{write_notice}\n")
    results: List[DoctorCheck] = []
    if email_ready:
        if _doctor_ask_yes_no("Send one test email now? This will deliver a real message"):
            result = send_email("Spotify Monitor doctor test email", "This test email was sent after approval in --doctor. Your SMTP delivery settings work.", "", SMTP_SSL, smtp_timeout=5, report_delivery=False)
            if result == 0:
                check = make_doctor_check(DOCTOR_DELIVERY_SECTION, "PASS", "Doctor test email delivered", "One real test email was sent after confirmation")
            else:
                advice = make_recovery_advice("smtp.connection", "Doctor test email delivery failed", recovery_fix_with_guide("Review the SMTP error above and correct the email settings", SMTP_GUIDE_URL), True)
                check = make_doctor_check(DOCTOR_DELIVERY_SECTION, "FAIL", advice.summary, "The approved test email could not be delivered", advice)
        else:
            check = make_doctor_check(DOCTOR_DELIVERY_SECTION, "SKIP", "Test email was not sent", "You declined the real delivery test. Run doctor again and approve the email test when ready")
        results.append(check)
        # Recorded on the report so the summary sentence and the exit code cannot disagree about the same run
        report.checks.append(check)
        _doctor_print_check(check)
    if webhook_ready:
        provider = webhook_provider_display_name()
        if _doctor_ask_yes_no(f"Send one test webhook through {provider} now? This will publish a real notification"):
            result = send_webhook("Spotify Monitor doctor test webhook", "This test notification was sent after approval in --doctor. Your webhook delivery settings work.", "song", force=True, report_delivery=False)
            if result == 0:
                check = make_doctor_check(DOCTOR_DELIVERY_SECTION, "PASS", f"Doctor test webhook through {provider} delivered", "One real test webhook was sent after confirmation")
            else:
                advice = make_recovery_advice("webhook.connection", f"Doctor test webhook through {provider} delivery failed", recovery_fix_with_guide("Review the webhook error above and correct the destination settings", WEBHOOK_GUIDE_URL), True)
                check = make_doctor_check(DOCTOR_DELIVERY_SECTION, "FAIL", advice.summary, "The approved test webhook could not be delivered", advice)
        else:
            check = make_doctor_check(DOCTOR_DELIVERY_SECTION, "SKIP", f"Test webhook through {provider} was not sent", "You declined the real delivery test. Run doctor again and approve the webhook test when ready")
        results.append(check)
        report.checks.append(check)
        _doctor_print_check(check)
    return results


# Renders one doctor result marker in the colour its status calls for
def render_doctor_marker(status: str) -> str:
    return colorize(DOCTOR_MARK_STYLES.get(status, "info"), f"[{status}]")


# Prints one result the way the report renders it, so a row printed after the report matches the rows above it
def _doctor_print_check(check) -> None:
    print(f"{render_doctor_marker(check.status)} {check.label}")
    if check.detail:
        print(f"  {colorize_links(check.detail)}")


# Builds all independent and dependent doctor checks before rendering
def build_doctor_report(target_value=None, config_path=None, env_path=None, startup_checks: Sequence[DoctorCheck] = (), version_info=None, spec_finder: Optional[Callable[[str], Any]] = None, progress: Optional[Callable[[str], None]] = None) -> DoctorReport:
    report = DoctorReport(target_value=target_value, config_path=config_path, env_path=env_path)
    if progress is not None:
        progress("environment")
    report.checks.extend(doctor_check_environment(version_info, spec_finder))
    report.checks.extend(doctor_check_container_playback())
    if progress is not None:
        progress("configuration")
    report.checks.extend(doctor_check_configuration(config_path, env_path, startup_checks, target_value))
    if progress is not None:
        progress("connectivity")
    endpoint_check = doctor_connectivity_endpoint_check()
    if progress is not None:
        progress("authentication")
    report.checks.extend(doctor_check_authentication(report))
    if progress is not None:
        progress("metadata")
    report.checks.extend(doctor_check_optional_oauth())
    # The Spotify reachability row reuses the authentication response, so it is added once that is known
    report.checks.extend(doctor_check_connectivity(report, endpoint_check))
    if progress is not None:
        progress("the monitored profile")
    report.checks.extend(doctor_check_target(report, target_value))
    if progress is not None:
        progress("notifications")
    report.checks.extend(doctor_check_notifications())
    report.checks.extend(doctor_check_webhook_notifications())
    return report


# Prints what Doctor will and will not do, before the checks start
def render_doctor_notice() -> None:
    write_notice = "A rotated Spotify recent-play refresh token may be updated in the selected dotenv file." if MONITOR_MODE == "scrobble_health" else "No files will be written."
    print(f"Running preflight checks. {write_notice} Interactive email and webhook tests run only after separate approval.\n")


# Renders the heading and every non-empty section, with an action line on the rows that are not a pass
def render_doctor_sections(report: DoctorReport) -> str:
    # The install method is context rather than a check: it cannot fail, so it is stated once here
    # instead of taking a result row that no marker describes
    lines = [colorize("header", "Doctor"), f"Detected install method: {colorize('username', _wizard_install_method())}"]
    for section in DOCTOR_SECTIONS:
        section_checks = [item for item in report.checks if item.section == section]
        if not section_checks:
            continue
        lines.extend(("", colorize("section", section)))
        for check in section_checks:
            lines.append(f"{render_doctor_marker(check.status)} {sanitize_error_text(check.label)}")
            if check.detail:
                lines.append(f"  {colorize_links(sanitize_error_text(check.detail))}")
            rendered_advice = check.advice
            if check.status == "FAIL" and rendered_advice is None:
                rendered_advice = classify_recovery_error()
            if rendered_advice is not None and check.status != "PASS":
                # The fix carries its own guide line, so each line is indented and styled on its own rather
                # than leaving one colour sequence open across the newline
                lines.extend(f"  {colorize_fix_line(advice_line)}" for advice_line in f"To fix: {rendered_advice.fix}".splitlines())
    return "\n".join(lines)


# Renders the one sentence that says whether the setup is usable and where to read more
def render_doctor_summary(checks: Sequence[DoctorCheck]) -> str:
    failures = sum(check.status == "FAIL" for check in checks)
    warnings = sum(check.status == "WARN" for check in checks)
    if failures:
        summary_line = colorize("error", f"  {failures} check(s) failed, {warnings} warning(s). Fix the failures above before relying on the tool.")
    elif warnings:
        summary_line = colorize("warning", f"  All critical checks passed with {warnings} warning(s). Review the warnings above.")
    else:
        summary_line = colorize("boolean_true", "  All checks passed. You are good to go!")
    return "\n".join(("", colorize("header", "Summary"), summary_line, "", colorize_links(f"Guide: {DOCTOR_GUIDE_URL}")))


# Returns the raw terminal stream for trusted Doctor cursor movement
def _doctor_terminal_stream():
    stream = sys.stdout
    while isinstance(stream, (Logger, TerminalStream)):
        stream = stream.terminal
    return stream


# Shows one transient doctor step only on an interactive terminal
# The line stays uncoloured on purpose: it is erased by writing exactly len(line) spaces, and escape
# sequences would make that width wrong and leave a styled remnant behind
def _doctor_progress(label: str) -> None:
    terminal = _doctor_terminal_stream()
    if terminal.isatty():
        previous_width = getattr(_doctor_progress, "width", 0)
        if previous_width:
            terminal.write("\r" + (" " * previous_width) + "\r")
        line = f"* Checking {ANSI_ESCAPE_RE.sub('', sanitize_terminal_text(label))} ..."
        _doctor_progress.width = len(line)  # type: ignore[attr-defined]
        terminal.write("\r" + line)
        terminal.flush()


# Clears the transient doctor progress line on an interactive terminal
def _doctor_progress_clear() -> None:
    terminal = _doctor_terminal_stream()
    width = getattr(_doctor_progress, "width", 0)
    if terminal.isatty() and width:
        terminal.write("\r" + (" " * width) + "\r")
        terminal.flush()
        _doctor_progress.width = 0  # type: ignore[attr-defined]


# Runs doctor preflight plus approved delivery tests and returns zero unless one check fails
def run_doctor(target_value=None, config_path=None, env_path=None, startup_checks: Sequence[DoctorCheck] = ()) -> int:
    progress = _doctor_progress if sys.stdout.isatty() else None
    render_doctor_notice()
    try:
        report = build_doctor_report(target_value, config_path, env_path, startup_checks, progress=progress)
    finally:
        _doctor_progress_clear()
    print(render_doctor_sections(report))
    _doctor_offer_notification_tests(report)
    print(render_doctor_summary(report.checks))
    return 1 if any(check.status == "FAIL" for check in report.checks) else 0


# Runs focused preflight checks for Spotify-to-Last.fm scrobble health mode
def run_scrobble_health_doctor(username: str, config_path=None, env_path=None, startup_checks: Sequence[DoctorCheck] = ()) -> int:
    report = DoctorReport()
    spotify_plays: List[SpotifyPlay] = []
    lastfm_scrobbles: List[LastfmScrobble] = []
    evaluation: Optional[ScrobbleHealthEvaluation] = None
    spotify_recent_access_ok = False
    progress = _doctor_progress if sys.stdout.isatty() else None
    render_doctor_notice()
    try:
        if progress is not None:
            progress("environment")
        report.checks.extend(doctor_check_environment())
        if progress is not None:
            progress("configuration")
        report.checks.extend(doctor_check_configuration(config_path, env_path, startup_checks, lastfm_username=username))
        if progress is not None:
            progress("Spotify recent plays")
        try:
            validate_spotify_scrobble_client_id(SPOTIFY_SCROBBLE_CLIENT_ID)
            validate_spotify_scrobble_redirect_uri(SPOTIFY_SCROBBLE_REDIRECT_URI)
        except SpotifyScrobbleAuthorizationError as exc:
            advice = classify_recovery_error(exc, "scrobble_health")
            report.checks.append(make_doctor_check("Scrobble health", "FAIL", "Spotify recent-play app settings are incomplete", advice.detail, advice))
        else:
            if is_missing_or_placeholder(SPOTIFY_SCROBBLE_REFRESH_TOKEN):
                advice = classify_recovery_error(context="secret", detail="SPOTIFY_SCROBBLE_REFRESH_TOKEN is missing")
                report.checks.append(make_doctor_check("Scrobble health", "FAIL", "Spotify recent-play authorization is missing", advice.detail, advice))
            else:
                try:
                    spotify_plays = spotify_get_recent_plays()
                    spotify_recent_access_ok = True
                    report.checks.append(make_doctor_check("Scrobble health", "PASS", "Spotify recent-play access succeeded", f"{len(spotify_plays)} completed play(s) returned through the user-owned app"))
                except Exception as exc:
                    advice = classify_recovery_error(exc, "scrobble_health")
                    report.checks.append(make_doctor_check("Scrobble health", "FAIL", "Spotify recent-play access failed", advice.detail, advice))
                    spotify_plays = []
        if progress is not None:
            progress("Last.fm scrobbles")
        if not username:
            advice = classify_recovery_error(context="config_invalid", detail="LASTFM_USERNAME is missing")
            report.checks.append(make_doctor_check("Scrobble health", "FAIL", "Last.fm username is missing", advice.detail, advice))
        elif is_missing_or_placeholder(LASTFM_API_KEY):
            advice = classify_recovery_error(context="secret", detail="LASTFM_API_KEY is missing")
            report.checks.append(make_doctor_check("Scrobble health", "FAIL", "Last.fm API key is missing", advice.detail, advice))
        else:
            try:
                lastfm_scrobbles = lastfm_get_recent_scrobbles(username, LASTFM_API_KEY)
                report.checks.append(make_doctor_check("Scrobble health", "PASS", "Last.fm recent-track access succeeded", f"{len(lastfm_scrobbles)} completed scrobble(s) returned for {username}"))
                if spotify_recent_access_ok:
                    evaluation = evaluate_scrobble_health(spotify_plays, lastfm_scrobbles)
                    report.checks.append(make_doctor_check("Scrobble health", "PASS", f"Current comparison result: {scrobble_health_status_label(evaluation.status)}", f"{len(evaluation.unmatched)} trailing unmatched completed play(s)"))
            except Exception as exc:
                advice = classify_recovery_error(exc, "network")
                report.checks.append(make_doctor_check("Scrobble health", "FAIL", "Last.fm recent-track access failed", advice.detail, advice))
        if progress is not None:
            progress("notifications")
        report.checks.extend(doctor_check_notifications())
        report.checks.extend(doctor_check_webhook_notifications())
    finally:
        _doctor_progress_clear()
    print(render_doctor_sections(report))
    if VERBOSE_MODE and evaluation is not None:
        print()
        print(render_scrobble_history_comparison(spotify_plays, lastfm_scrobbles, evaluation))
    _doctor_offer_notification_tests(report)
    print(render_doctor_summary(report.checks))
    return 1 if any(check.status == "FAIL" for check in report.checks) else 0


# Detects how Spotify Monitor was launched so setup can show matching commands
def _wizard_install_method() -> str:
    if is_container_environment():
        return "compose" if os.environ.get("SPOTIFY_MONITOR_COMPOSE") else "docker"
    return "manual" if os.path.basename(sys.argv[0] or "").endswith(".py") else "pip"


# Returns a readable name for the detected install method
def install_method_display_name(method: Optional[str] = None) -> str:
    selected = _wizard_install_method() if method is None else method
    return {"pip": "PyPI install", "manual": "downloaded script", "docker": "Docker container", "compose": "Docker Compose container"}.get(selected, selected)


# Returns local command arguments using friendly names or exact runtime paths
def _wizard_local_command_args(method: str, exact: bool = False) -> List[str]:
    if exact:
        executable = sys.executable or ("python" if platform.system() == "Windows" else "python3")
        if method == "pip":
            return [executable, "-m", "spotify_monitor"]
        return [executable, str(Path(__file__).resolve())]
    path_class = PureWindowsPath if platform.system() == "Windows" else Path
    executable_name = "python" if platform.system() == "Windows" else "python3"
    script_name = path_class(__file__).name
    return [executable_name, script_name] if method == "manual" else ["spotify_monitor"]


# Renders command arguments for the active host shell
def _wizard_render_command(arguments: Sequence[str]) -> str:
    return " ".join(_wizard_quote_argument(argument) for argument in arguments)


# The documentation placeholders a printed command carries unquoted, because the reader replaces them before running it
COMMAND_PLACEHOLDERS = frozenset(("<spotify_target>",))


# Quotes one command argument for the active host shell
def _wizard_quote_argument(value: Any) -> str:
    text = str(value)
    # Matched exactly rather than by shape, since any other angle-bracket value is user-derived and would otherwise reach the shell unquoted
    if text in COMMAND_PLACEHOLDERS:
        return text
    return subprocess.list2cmdline([text]) if platform.system() == "Windows" else shlex.quote(text)


# Returns the portable command prefix for one installation method and optional host environment
def _wizard_cmd_prefix(method: str, host_os: Optional[str] = None) -> str:
    if method == "compose":
        return "docker compose run --rm spotify_monitor"
    if method == "docker":
        linux_user_mapping = host_os in ("linux", "linux-snap", "linux-flatpak") or (host_os is None and hasattr(os, "getuid") and os.getuid() != 10001)
        user_flag = ' --user "$(id -u):$(id -g)"' if linux_user_mapping else ""
        current_directory = "%cd%" if host_os == "windows-cmd" else "${PWD}"
        return f'docker run --rm -it --init{user_flag} -v "{current_directory}:/data:z" misiektoja/spotify-monitor'
    return _wizard_render_command(_wizard_local_command_args(method, exact=False))


# Rejects container setup destinations that would disappear with the temporary container
def _wizard_validate_destination(method: str, path, label: str) -> Path:
    if method in ("docker", "compose"):
        expanded = Path(path).expanduser()
        portable = PurePosixPath(expanded.as_posix())
        try:
            relative = portable.relative_to(PurePosixPath("/data"))
        except ValueError:
            raise ValueError(f"{label} must be inside /data so it remains on the host after the setup container exits")
        if ".." in relative.parts:
            raise ValueError(f"{label} must be inside /data so it remains on the host after the setup container exits")
        return Path(PurePosixPath("/data", *relative.parts).as_posix())
    # Inside the setup container /data is the mount itself, so the filesystem checks apply only to a host destination
    destination = Path(path).expanduser().resolve()
    if destination.exists() and destination.is_dir():
        raise ValueError(f"{label} must be a file path, not a directory")
    parent = nearest_existing_parent(destination)
    if not parent.is_dir():
        raise ValueError(f"{label} does not have a usable parent directory")
    if not os.access(str(parent), os.W_OK):
        raise ValueError(f"{label} is not writable through parent '{parent}'")
    return destination


# The theme part each setup summary row draws its value in, for rows whose value has a known kind
WIZARD_SUMMARY_VALUE_STYLES = {"Target": "username", "Polling interval": "duration"}


# Colours one setup summary value from its row label
def _wizard_summary_value(label, value):
    text = str(value)
    part = WIZARD_SUMMARY_VALUE_STYLES.get(label)
    if part:
        return colorize(part, text)
    if text.startswith("enabled") or text == "complete":
        return colorize("boolean_true", text)
    if text in ("disabled", "incomplete"):
        return colorize("boolean_false", text)
    return text


# Prints one aligned label and value block, so every summary row lines up
def _wizard_print_summary_rows(rows) -> None:
    width = max(len(label) for label, _ in rows) + 1
    for label, value in rows:
        print(f"  {(label + ':'):<{width}} {_wizard_summary_value(label, value)}")


# Prints one labelled command with sibling-style indentation and spacing
def _wizard_print_command(label: str, command: str, suffix: str = "") -> None:
    print(label)
    # The next-step commands name flags and paths, never a secret value
    # codeql[py/clear-text-logging-sensitive-data]
    print(f"    {colorize('section', command)}{colorize('info', suffix) if suffix else ''}\n")


# Converts a wizard destination into the matching path inside the /data container mount
def _wizard_container_path(path) -> str:
    expanded = Path(path).expanduser()
    portable = PurePosixPath(expanded.as_posix())
    try:
        relative = portable.relative_to(PurePosixPath("/data"))
        if ".." not in relative.parts:
            return PurePosixPath("/data", *relative.parts).as_posix()
    except ValueError:
        pass
    resolved = expanded.resolve()
    try:
        relative = resolved.relative_to(Path.cwd().resolve())
    except ValueError:
        raise ValueError(f"Container path '{resolved}' is outside the /data bind mount") from None
    return str(PurePosixPath("/data", *relative.parts))


# Reads only the persisted target from a config file, so a printed command can omit a positional the config already supplies
def _config_file_target(config_path) -> str:
    if not config_path or str(config_path).casefold() == "none":
        return ""
    namespace: dict = {}
    if not load_config_file(config_path, namespace=namespace, report_errors=False):
        return ""
    return str(namespace.get("TARGET_USER_URI_ID") or "")


# Returns the targets for the printed doctor and monitoring commands, dropping one the effective config already supplies
def _wizard_command_targets(explicit_target=None, saved_target=None, placeholder="<spotify_target>"):
    saved = str(saved_target or "")
    known = str(explicit_target or "") or saved
    if not known:
        # Monitoring cannot run without a target, so it keeps the placeholder while the doctor reports the gap itself
        return None, placeholder
    printed = None if known == saved else known
    return printed, printed


# Builds a Spotify Monitor action command using install-aware paths and an optional target
def _wizard_action_command(method: str, action: str, config_path, env_path, target: Optional[str] = None, host_os: Optional[str] = None) -> str:
    parts = [_wizard_cmd_prefix(method, host_os=host_os)]
    if action:
        parts.append(action)
    if target:
        parts.append(_wizard_quote_argument(target))
    if config_path is not None:
        selected_config = "none" if str(config_path).casefold() == "none" else _wizard_container_path(config_path) if method in ("docker", "compose") else str(Path(config_path).expanduser().resolve())
        parts.extend(("--config-file", _wizard_quote_argument(selected_config)))
    if env_path is not None:
        selected_env = "none" if str(env_path).casefold() == "none" else _wizard_container_path(env_path) if method in ("docker", "compose") else str(Path(env_path).expanduser().resolve())
        parts.extend(("--env-file", _wizard_quote_argument(selected_env)))
    return " ".join(parts)


# Rebuilds explicit monitoring options while replacing private values with named placeholders
def doctor_monitoring_overrides(args: argparse.Namespace) -> Tuple[str, bool]:
    parts = []
    value_names = ("friend_activity_backend", "token_source", "login_request_body_file", "clienttoken_request_body_file", "webhook_provider", "check_interval", "active_check_interval", "offline_timer", "disappeared_timer", "scrobble_check_interval", "scrobble_dead_period", "scrobble_min_unmatched", "scrobble_match_window", "scrobble_lookback", "scrobble_repeat_interval", "csv_file", "monitor_list", "flag_file", "scrobble_state_file", "user_agent", "file_suffix", "truncate")
    for name in value_names:
        value = getattr(args, name, None)
        if value is not None:
            option = "--" + name.replace("_", "-")
            # An equals sign keeps a value beginning with a dash from being parsed as another option
            if str(value).startswith("-"):
                parts.append(f"{option}={_wizard_quote_argument(value)}")
            else:
                parts.extend((option, _wizard_quote_argument(value)))
    if getattr(args, "monitor_mode", None) == "friend_activity":
        parts.extend(("--monitor-mode", "friend_activity"))
    enabled_names = ("notify_active", "notify_inactive", "notify_track", "notify_song_changes", "notify_loop", "webhook_active", "webhook_inactive", "webhook_track", "webhook_song_changes", "webhook_loop", "track_in_spotify", "disable_logging", "no_color", "compact_view")
    for name in enabled_names:
        if getattr(args, name, None):
            parts.append("--" + name.replace("_", "-"))
    switches = (("notify_errors", "", "--no-error-notify"), ("notify_scrobble_health", "--notify-scrobble-health", "--no-scrobble-health-notify"), ("webhook_enabled", "--webhook", "--no-webhook"), ("webhook_errors", "--webhook-errors", "--no-webhook-error-notify"), ("webhook_scrobble_health", "--webhook-scrobble-health", "--no-webhook-scrobble-health-notify"), ("debug_mode", "--debug", ""), ("verbose_mode", "--verbose", ""))
    for name, enabled, disabled in switches:
        value = getattr(args, name, None)
        option = enabled if value else disabled
        if value is not None and option:
            parts.append(option)
    private_options = (("spotify_dc_cookie", "--spotify-dc-cookie", "SP_DC_COOKIE"), ("oauth_app_creds", "--oauth-app-creds", "SP_APP_CLIENT_ID:SP_APP_CLIENT_SECRET"), ("webhook_url", "--webhook-url", "WEBHOOK_URL"))
    has_private_values = False
    for name, option, placeholder in private_options:
        if getattr(args, name, None) is not None:
            parts.extend((option, placeholder))
            has_private_values = True
    return " ".join(parts), has_private_values


# Prints the monitoring command with the settings selected for Doctor
def _wizard_print_monitor_after_doctor(config_path, env_path, target: Optional[str] = None, saved_target: Optional[str] = None, doctor_exit: int = 0, cli_args: Optional[argparse.Namespace] = None) -> None:
    method = _wizard_install_method()
    action, private_values = doctor_monitoring_overrides(cli_args) if cli_args is not None else ("", False)
    command = _wizard_action_command(method, action, config_path, env_path, _wizard_command_targets(target, saved_target)[1])
    print(colorize('header', "\nNext steps\n"))
    _wizard_print_command("After Doctor passes, start monitoring:" if doctor_exit else "Start monitoring:", command)
    if private_values:
        print("Replace the uppercase credential placeholders before running. Doctor does not repeat private command-line values.\n")
    print(f"Guide: {colorize('link', QUICK_START_GUIDE_URL)}")


# Prints the install-aware scrobble health command after a successful Doctor run
def _wizard_print_scrobble_health_monitor_after_doctor(config_path, env_path, username: Optional[str] = None, client_id: Optional[str] = None, redirect_uri: Optional[str] = None, include_api_key_placeholder: bool = False, include_refresh_token_placeholder: bool = False, doctor_exit: int = 0, cli_args: Optional[argparse.Namespace] = None) -> None:
    method = _wizard_install_method()
    action = "--monitor-mode scrobble_health"
    if username:
        action += f" --lastfm-username {_wizard_quote_argument(username)}"
    if client_id:
        action += f" --scrobble-client-id {_wizard_quote_argument(client_id)}"
    if redirect_uri:
        action += f" --scrobble-redirect-uri {_wizard_quote_argument(redirect_uri)}"
    if include_api_key_placeholder:
        action += " --lastfm-api-key LASTFM_API_KEY"
    if include_refresh_token_placeholder:
        action += " --scrobble-refresh-token SPOTIFY_SCROBBLE_REFRESH_TOKEN"
    overrides, private_values = doctor_monitoring_overrides(cli_args) if cli_args is not None else ("", False)
    if overrides:
        action += f" {overrides}"
    command = _wizard_action_command(method, action, config_path, env_path)
    print(colorize('header', "\nNext steps\n"))
    _wizard_print_command("After Doctor passes, start scrobble health monitoring:" if doctor_exit else "Start scrobble health monitoring:", command)
    if include_api_key_placeholder or include_refresh_token_placeholder or private_values:
        print("Replace the uppercase credential placeholders before running. Doctor does not repeat private command-line values.\n")
    print(f"Guide: {colorize('link', QUICK_START_GUIDE_URL)}")


# Returns the path arguments for a command that writes the dotenv file, which is what makes the two sentinels differ
def _wizard_secret_command_paths(method: str, config_path, env_path) -> str:
    parts = ""
    if config_path is not None:
        # Passed through rather than resolved, since resolving it would name a file called "none" in the working directory
        selected_config = "none" if str(config_path).casefold() == "none" else _wizard_container_path(config_path) if method in ("docker", "compose") else str(Path(config_path).expanduser().resolve())
        parts += f" --config-file {_wizard_quote_argument(selected_config)}"
    # These commands write the dotenv file and refuse --env-file none, so repeating the sentinel would print a command the tool rejects
    if env_path is not None and str(env_path).casefold() != "none":
        selected_env = _wizard_container_path(env_path) if method in ("docker", "compose") else str(Path(env_path).expanduser().resolve())
        parts += f" --env-file {_wizard_quote_argument(selected_env)}"
    return parts


# Returns the Firefox import command with a read-only profile mount for the selected host
def _wizard_firefox_import_cmd(method: str, env_path=None, host_os: Optional[str] = None, config_path=None, target: Optional[str] = None, browser: str = "firefox") -> str:
    selected_host = host_os or "linux"
    prefix = _wizard_cmd_prefix(method, host_os=selected_host if method in ("docker", "compose") else host_os)
    if method == "docker":
        profile_mount = CONTAINER_FIREFOX_HOSTS[selected_host][1]
        prefix = prefix.replace("misiektoja/spotify-monitor", f"-v {profile_mount} misiektoja/spotify-monitor")
    elif method == "compose":
        profile_mount = CONTAINER_FIREFOX_HOSTS[selected_host][1]
        prefix = f"docker compose run --rm -v {profile_mount} spotify_monitor"
    command = f"{prefix} --import-browser-cookie --browser {browser}"
    if target:
        command += f" {_wizard_quote_argument(target)}"
    command += _wizard_secret_command_paths(method, config_path, env_path)
    return command


# Returns the hidden manual sp_dc entry command with optional setup context
def _wizard_set_sp_dc_cmd(method: str, env_path=None, host_os: Optional[str] = None, config_path=None) -> str:
    command = f"{_wizard_cmd_prefix(method, host_os=host_os)} --set-sp-dc"
    command += _wizard_secret_command_paths(method, config_path, env_path)
    return command


# Renders the --help examples: one heading per task, then a comment and the command it describes
def _render_help_examples(groups, guide_url: str) -> str:
    blocks = []
    for title, entries in groups:
        block = [f"{title}:"]
        for comment, command in entries:
            if len(block) > 1:
                block.append("")
            block.extend(f"  # {line}" for line in comment.split("\n"))
            if command:
                block.append(f"  {command}")
        blocks.append("\n".join(block))
    return "Examples:\n\n" + "\n\n".join(blocks) + f"\n\nGuide: {guide_url}\n"


# Returns the --help epilog, listing the commands worth knowing rather than every command there is
def _build_help_epilog() -> str:
    method = _wizard_install_method()
    prefix = _wizard_cmd_prefix(method)
    containerised = method in ("docker", "compose")
    container_env = Path.cwd() / ".env" if containerised else None
    if containerised:
        import_entry = ("Linux host example: mount a signed-in Firefox profile read-only\nOpen https://open.spotify.com/ in Firefox on the host and sign in first", _wizard_firefox_import_cmd(method, container_env, host_os="linux"))
    else:
        import_entry = ("Open https://open.spotify.com/ in Firefox and sign in first\nThen import Spotify login from Firefox (recommended for local installs)", _wizard_firefox_import_cmd(method))
    getting_started = [
        ("Guided setup, recommended for the first run", f"{prefix} --setup"),
        import_entry,
        ("Or use the most secure manual method to enter the Spotify cookie", _wizard_set_sp_dc_cmd(method, container_env)),
        ("Check the setup before relying on it", f"{prefix} --doctor <spotify_target>"),
        ("Start monitoring, a spotify:user URI or profile URL is also accepted", f"{prefix} <spotify_target>"),
        ("Advanced Spotify desktop client mode", f"{prefix} <spotify_target> --token-source client --login-request-body-file {'/data/login.protobuf' if containerised else '<protobuf_file>'}"),
    ]
    if method == "compose":
        getting_started.append(("Start from the target saved by setup", "docker compose up --no-log-prefix"))
    if containerised:
        # A note rather than an example: there is no command that makes host playback reachable from a container
        getting_started.append(("Host Spotify auto-play is unavailable by default inside containers\nRun Spotify Monitor locally for TRACK_SONGS or --track-in-spotify", ""))
    groups = (
        ("Getting started", tuple(getting_started)),
        ("Notifications", (
            ("Email when the user starts and stops listening", f"{prefix} <spotify_target> -a -i"),
            ("Send one test email", f"{prefix} --send-test-email"),
            ("Send one test webhook", f"{prefix} --send-test-webhook"),
        )),
        ("Information and diagnostics", (
            ("List friends visible to the configured Spotify account", f"{prefix} --list-friends"),
            ("Trace what the tool is doing", f"{prefix} <spotify_target> --debug"),
        )),
        ("Scrobble health mode", (
            ("Guided setup for Spotify-to-Last.fm monitoring", f"{prefix} --setup-scrobble-health"),
            ("Start Spotify-to-Last.fm monitoring", f"{prefix} --monitor-mode scrobble_health"),
        )),
    )
    notice = "Setting options apply to the current run and do not update the configuration file.\nInclude them on each run or save the settings through --setup or in a configuration file.\n\n"
    return notice + _render_help_examples(groups, QUICK_START_GUIDE_URL)


# Lists browsers supported by the setup wizard in the active environment
def _wizard_import_browsers(method: str) -> List[str]:
    if platform.system() == "Windows" or method in ("docker", "compose"):
        return ["firefox"]
    return list(IMPORT_BROWSERS)


# Per-browser profile counts for the setup menus, dropped before each menu so a login made while a prompt was waiting
# is picked up rather than answered from a stale count
_WIZARD_BROWSER_LOGIN_COUNTS: Dict[str, Optional[Tuple[int, int]]] = {}


# Counts one browser's profiles and how many hold a current Spotify login, or None when they could not be read
def _wizard_browser_login_counts(browser: str) -> Optional[Tuple[int, int]]:
    # The cookie name, host and expiry are stored in the clear, so this answers before pycookiecheat is installed
    if browser not in _WIZARD_BROWSER_LOGIN_COUNTS:
        try:
            is_firefox = browser == "firefox"
            profiles = discover_firefox_profiles() if is_firefox else discover_chromium_profiles(browser)
            states = [profile_has_live_spotify_cookie(profile["cookie_file"], firefox=is_firefox) for profile in profiles]
            _WIZARD_BROWSER_LOGIN_COUNTS[browser] = (len([state for state in states if state]), len(states))
        except Exception:
            _WIZARD_BROWSER_LOGIN_COUNTS[browser] = None
    return _WIZARD_BROWSER_LOGIN_COUNTS[browser]


# Describes what setup can see of one browser's profiles, so the login menu is not a blind choice between browsers
def _wizard_browser_login_note(browser: str) -> str:
    counts = _wizard_browser_login_counts(browser)
    if counts is None:
        return ""
    with_login, total = counts
    if not total:
        return f"No {browser_label(browser)} profiles were found on this machine."
    if not with_login:
        return f"No {browser_label(browser)} profile here holds a current Spotify login yet."
    return f"{with_login} of {total} profiles here hold a current Spotify login." if total > 1 else "This profile holds a current Spotify login."


# Summarises where a current Spotify login can be seen across the Chromium browsers offered as one menu entry
def _wizard_chromium_group_note(browsers: List[str]) -> str:
    counted = {browser: _wizard_browser_login_counts(browser) or (0, 0) for browser in browsers}
    with_login = [browser_label(browser) for browser, counts in counted.items() if counts[0]]
    if with_login:
        return f"Signed in to Spotify in {' and '.join(with_login)}."
    installed = [browser_label(browser) for browser, counts in counted.items() if counts[1]]
    if installed:
        return f"No current Spotify login found in {' or '.join(installed)}."
    return "No Chrome, Brave or Chromium profiles were found on this machine."


# Describes one browser import choice without exposing browser data
def _wizard_browser_description(browser: str) -> str:
    note = _wizard_browser_login_note(browser)
    if note:
        return note
    if browser == "firefox":
        return "Built-in reader for macOS, Linux and Windows with no extra package."
    return f"Import from the signed-in {browser_label(browser)} profile."


# Returns whether Chromium browser import support is available in the active Python environment
def _wizard_chromium_dependency_available() -> bool:
    try:
        return importlib.util.find_spec("pycookiecheat") is not None
    except (AttributeError, ImportError, ValueError):
        return False


# Installs Chromium browser import support into the active Python environment
def _wizard_install_chromium_dependency(method: str) -> bool:
    requirement = "spotify_monitor[browser]" if method == "pip" else "pycookiecheat>=0.8"
    executable = sys.executable or ("python" if platform.system() == "Windows" else "python3")
    command = [executable, "-m", "pip", "install", requirement]
    display_command = ["python" if platform.system() == "Windows" else "python3", *command[1:]]
    print(f"Installing Chromium browser support with:\n    {_wizard_render_command(display_command)}\n")
    try:
        result = subprocess.run(command, check=False)
    except OSError as exc:
        print(f"  Installation could not start: {exc}")
        return False
    importlib.invalidate_caches()
    if result.returncode == 0 and _wizard_chromium_dependency_available():
        print("\nChromium browser support was installed successfully.")
        return True
    print("\nChromium browser support could not be installed. Choose Firefox or another authentication method.")
    return False


# Returns whether ntfy artwork support is available in the active Python environment
def _wizard_notification_images_dependency_available() -> bool:
    try:
        return importlib.util.find_spec("PIL") is not None
    except (AttributeError, ImportError, ValueError):
        return False


# Installs ntfy artwork support into the active Python environment
def _wizard_install_notification_images_dependency(method: str) -> bool:
    requirement = "spotify_monitor[notification-images]" if method == "pip" else notification_images_requirement()
    executable = sys.executable or ("python" if platform.system() == "Windows" else "python3")
    command = [executable, "-m", "pip", "install", requirement]
    display_command = ["python" if platform.system() == "Windows" else "python3", *command[1:]]
    print(f"Installing ntfy artwork support with:\n    {_wizard_render_command(display_command)}\n")
    try:
        result = subprocess.run(command, check=False)
    except OSError as exc:
        print(f"  Installation could not start: {exc}")
        return False
    if result.returncode == 0 and refresh_notification_images_availability():
        print("\nntfy artwork support was installed successfully.")
        return True
    print("\nntfy artwork support could not be installed. Keeping ntfy alerts text-only.")
    return False


# Explains how setup displays and accepts recommended prompt defaults
def _wizard_print_default_guidance() -> None:
    print("Press Enter to accept the shown default. Ctrl+C cancels.\n")


# Prints the installation method and output files shared by both setup wizards
def _wizard_print_setup_destinations(method: str, config_path: Path, env_path: Path) -> None:
    print(f"Detected install method: {colorize('username', method)}")
    print(f"Configuration:          {config_path}")
    print(f"Dotenv:                 {env_path}\n")


# Reads one setup line, letting a cancelled prompt reach the handler that knows what was written
def _wizard_input(prompt_text: str) -> str:
    try:
        return read_interactively(input, colorize("info", prompt_text))
    except (EOFError, KeyboardInterrupt):
        # The interrupted prompt owns the line break, so every handler prints its message alone
        print()
        raise


# Prompts for optional or required text while applying an Enter default safely
def _wizard_ask_text(question: str, default: str = "", required: bool = False) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        value = _wizard_input(f"{question}{suffix}: ").strip()
        if not value:
            value = default
        if value or not required:
            return value
        print("  This value is required.")
        if not _wizard_offer_retry(question):
            return ""


# Prompts until the user provides a valid yes or no response
def _wizard_ask_yes_no(question: str, default: bool = True) -> bool:
    hint = "[Y/n]" if default else "[y/N]"
    while True:
        value = _wizard_input(f"{question} {hint}: ").strip().casefold()
        if not value:
            return default
        if value in ("y", "yes"):
            return True
        if value in ("n", "no"):
            return False
        print("  Please answer 'y' or 'n'.")


# Offers the one way out after an entry the wizard cannot use, so declining keeps every answer already given
def _wizard_offer_retry(label: str, consequence: str = "") -> bool:
    if consequence:
        return not _wizard_ask_yes_no(f"Continue without the {label}? {consequence}", default=False)
    return _wizard_ask_yes_no(f"Try entering the {label} again?", default=True)


# Displays numbered choices and returns the selected zero-based index
def _wizard_ask_choice(question: str, options, default_index: int = 0) -> int:
    print()
    print(question)
    for index, option in enumerate(options, start=1):
        label, description = option
        marker = " (default)" if index - 1 == default_index else ""
        print(f"  {colorize('username', str(index))}. {label}{colorize('info', marker)}")
        if description:
            for line in description.splitlines():
                print(f"     {line}")
    while True:
        value = _wizard_input(f"Choose [1-{len(options)}]: ").strip()
        if not value:
            return default_index
        if value.isdigit() and 1 <= int(value) <= len(options):
            return int(value) - 1
        print(f"  Enter a number between 1 and {len(options)}.")


# Trims the parenthetical hint from a question, so the retry offer that repeats it stays one readable line
def _wizard_retry_label(question: str) -> str:
    return question.split(" (")[0].strip()


# Prompts until the user provides a positive integer or accepts the default
def _wizard_ask_positive_int(question: str, default: int, maximum: Optional[int] = None) -> int:
    while True:
        value = _wizard_ask_text(question, default=str(default), required=True)
        # An empty answer means the retry offer was declined, so the default stands instead of asking again
        if not value:
            return int(default)
        try:
            parsed = int(value)
        except ValueError:
            parsed = 0
        if parsed > 0 and (maximum is None or parsed <= maximum):
            return parsed
        print(f"  Enter a whole number from 1 through {maximum}." if maximum is not None else "  Enter a positive whole number.")
        # A value the helper cannot use is a rejected entry, so it gets the same way out an empty one gets
        if not _wizard_offer_retry(_wizard_retry_label(question)):
            print(f"  Keeping {default}.")
            return int(default)


# Converts a duration to a compact seconds plus human-readable wizard label
def _wizard_format_duration(seconds: int) -> str:
    remaining = seconds
    parts = []
    for suffix, count in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        value, remaining = divmod(remaining, count)
        if value:
            parts.append(f"{value}{suffix}")
    raw = f"{seconds}s"
    readable = " ".join(parts) or raw
    return raw if readable == raw else f"{raw} - {readable}"


# Parses one positive setup duration from whole or compound time units
def _wizard_parse_duration(value: str) -> Optional[int]:
    normalized = value.strip().casefold()
    matches = list(re.finditer(r"(\d+(?:\.\d+)?)\s*([a-z]*)", normalized))
    if not matches:
        return None
    unit_seconds = {"": 1, "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1, "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60, "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600, "d": 86400, "day": 86400, "days": 86400}
    cursor = 0
    total = 0.0
    for match in matches:
        if normalized[cursor:match.start()].strip():
            return None
        multiplier = unit_seconds.get(match.group(2))
        if multiplier is None or len(matches) > 1 and not match.group(2):
            return None
        total += float(match.group(1)) * multiplier
        cursor = match.end()
    if normalized[cursor:].strip() or total < 1 or not total.is_integer():
        return None
    return int(total)


# Prompts until the user provides a positive duration or accepts the readable default
def _wizard_ask_duration(question: str, default: int) -> int:
    prompt_text = f"{question} [{_wizard_format_duration(default)}]: "
    while True:
        value = _wizard_input(prompt_text).strip()
        if not value:
            return default
        parsed = _wizard_parse_duration(value)
        if parsed is not None:
            return parsed
        print("  Enter a positive duration such as 120, 2m, 1.5h, 1h 30m or 1d.")
        if not _wizard_offer_retry(_wizard_retry_label(question)):
            print(f"  Keeping {_wizard_format_duration(default)}.")
            return default


# Reads a required secret through getpass without echoing it, coloured like the visible prompts and with debug output off
def _wizard_ask_secret(question: str) -> str:
    try:
        return str(read_secret_privately(getpass.getpass, colorize("info", f"{question}: ")))
    except (EOFError, KeyboardInterrupt):
        print()
        raise


# Resolves setup destinations without searching parent directories
def _wizard_destinations(config_file=None, env_file=None, method: Optional[str] = None, default_config_filename: str = DEFAULT_CONFIG_FILENAME, default_env_filename: str = DEFAULT_DOTENV_FILENAME):
    if env_file is not None and str(env_file).casefold() == "none":
        raise ValueError("--setup has nowhere to write the private settings")
    default_root = Path("/data") if method in ("docker", "compose") else Path.cwd()
    config_path = Path(config_file) if config_file is not None else default_root / default_config_filename
    env_path = Path(env_file) if env_file is not None else default_root / default_env_filename
    config_path = _wizard_validate_destination(method or "manual", config_path, "Configuration destination")
    env_path = _wizard_validate_destination(method or "manual", env_path, "Dotenv destination")
    return config_path, env_path


# Preserves a saved dotenv destination unless setup received an explicit override
def _wizard_saved_env_destination(values: dict, env_file, fallback: Path, method: str) -> Path:
    selected = env_file if env_file is not None else values.get("DOTENV_FILE") or fallback
    if str(selected).casefold() == "none":
        raise ValueError("Setup needs a writable dotenv destination. Pass --env-file PATH to choose one.")
    return _wizard_validate_destination(method, selected, "Dotenv destination")


# Seeds the proposed answers from the configuration the wizard is about to rebuild, which is what the rebuild question offers
def _wizard_seed_saved_settings(values: dict, config_path: Path) -> dict:
    if not config_path.is_file():
        return {}
    saved: dict = {}
    if not load_config_file(config_path, namespace=saved):
        raise ValueError(f"Configuration file '{config_path}' could not be read. Correct it before retrying setup.")
    values.update({key: value for key, value in saved.items() if key not in SENSITIVE_CONFIG_KEYS})
    return saved


# Confirms replacement or selects another config destination before secrets are collected
def _wizard_choose_config_destination(config_path: Path, method: str) -> Path:
    selected = config_path
    while selected.exists() and not _wizard_ask_yes_no(f"Configuration file '{selected}' exists. A timestamped backup is kept. Rebuild it from your answers, starting from its current settings?", default=False):
        alternative = _wizard_ask_text("Another config destination or leave empty to cancel")
        if not alternative:
            print("\n" + colorize("warning", "Setup cancelled. Destination files were not changed."))
            raise SystemExit(1)
        # The alternative gets the same checks as the destinations shown before the first question, so a bad path is refused here rather than at the save
        try:
            selected = _wizard_validate_destination(method, alternative, "Configuration destination")
        except ValueError as exc:
            print(f"  {exc}.")
    return selected


# Reports whether setup will retain a usable credential from the selected file or pending answers
def _wizard_existing_secret(key: str, env_path: Path, placeholders=(), secret_updates=None) -> bool:
    value = _wizard_exported_secrets().get(key)
    if value is None:
        value = (secret_updates or {}).get(key)
    if value is None:
        value = read_private_settings(env_path).get(key)
    return not is_missing_or_placeholder(value, placeholders)


# Queues one secret update after confirming replacement of an existing dotenv assignment
def _wizard_queue_secret(updates: dict, env_path: Path, key: str, value: str) -> bool:
    # A blank answer means the stored value stays, so there is nothing to queue and nothing to ask about
    if not value:
        return False
    try:
        existing_assignment = _dotenv_contains_key(env_path, key)
    except BrowserCookieImportError as exc:
        print(render_recovery_error(exc, "config_invalid"))
        raise SystemExit(1) from None
    if existing_assignment and not _wizard_ask_yes_no(f"The dotenv file already contains {key}. Replace that value?", default=False):
        print(f"  Existing {key} will be retained without being displayed or rewritten.")
        return False
    updates[key] = value
    return True


# Prompts for one valid Spotify target and returns its normalized user ID
def _wizard_target(initial_target: Optional[str] = None) -> str:
    default = initial_target or ""
    while True:
        raw_target = _wizard_ask_text("Spotify profile URL, spotify:user URI or user ID to monitor", default=default, required=True)
        if not raw_target:
            return ""
        try:
            return normalize_spotify_user_id(raw_target)
        except ValueError:
            print(colorize_links("  Use a raw user ID, spotify:user:USER_ID or https://open.spotify.com/user/USER_ID."))
            if not _wizard_offer_retry("Spotify profile"):
                return ""
            default = ""


# The mail server settings the wizard collects, and how long its sign-in check waits for the server
WIZARD_SMTP_CONFIG_KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_SSL", "SMTP_USER", "SENDER_EMAIL", "RECEIVER_EMAIL")
WIZARD_SMTP_TIMEOUT = 5


# Returns one saved value as a prompt default, treating the shipped 'your_...' placeholders as unset
def _wizard_default(value) -> str:
    text = str(value or "")
    return text if doctor_secret_is_set(text) else ""


# Signs in to the collected mail server without sending anything, so a refused login is caught during setup
def _wizard_verify_smtp(values: dict, password: str) -> Optional[RecoveryAdvice]:
    names = WIZARD_SMTP_CONFIG_KEYS + ("SMTP_PASSWORD",)
    previous = {name: globals()[name] for name in names}
    smtp_object = None
    try:
        globals().update(values)
        # Exactly what the caller resolved, since that is the value the next run will use
        globals()["SMTP_PASSWORD"] = password
        settings_problem = validate_smtp_configuration()
        if settings_problem is not None:
            return settings_problem if isinstance(settings_problem, RecoveryAdvice) else classify_recovery_error(context="smtp_config", detail=settings_problem)
        smtp_object = smtp_connect_and_login(SMTP_SSL, smtp_timeout=WIZARD_SMTP_TIMEOUT)
        return None
    except Exception as exc:
        return classify_recovery_error(exc, context="smtp")
    finally:
        if smtp_object is not None:
            try:
                smtp_object.quit()
            except Exception:
                pass
        globals().update(previous)


# Reports the outcome of the sign-in check: True to continue, False to ask again, None to switch email off
def _wizard_smtp_sign_in_accepted(values: dict, password: str) -> Optional[bool]:
    print("  Checking the sign-in with the mail server ...")
    advice = _wizard_verify_smtp(values, password)
    if advice is None:
        print("  The mail server accepted the sign-in. No email was sent.")
        return True
    print(f"  {advice.summary}: {advice.detail}" if advice.detail else f"  {advice.summary}")
    print(f"  To fix: {advice.fix}")
    if _wizard_offer_retry("mail server settings"):
        return False
    if advice.retryable:
        # Being offline is the usual reason a correct setup fails here, so the answers are kept rather than discarded
        print("  The settings were kept without being checked. Run --doctor to check the sign-in again.")
        return True
    print("  Email notifications stay off until the mail server accepts the settings.")
    return None


# Returns one declined section to the built-in template values, so nothing the user turned down is written
def _wizard_clear_section(config_values: dict, config_keys: Sequence[str], secret_updates: Optional[dict] = None, secret_keys: Sequence[str] = ()) -> None:
    defaults = _config_template_defaults()
    for name in config_keys:
        if name in defaults:
            config_values[name] = defaults[name]
        else:
            config_values.pop(name, None)
    for name in secret_keys:
        if secret_updates is not None:
            secret_updates.pop(name, None)


# Switches every email alert off together, so an abandoned answer cannot leave half a mail server configured
def _wizard_disable_email(config_values: dict, notification_names: Sequence[str], scrobble_health: bool, secret_updates: Optional[dict] = None) -> None:
    _wizard_clear_section(config_values, WIZARD_SMTP_CONFIG_KEYS, secret_updates, ("SMTP_PASSWORD",))
    config_values.update({name: False for name in notification_names})
    if scrobble_health:
        config_values["SCROBBLE_HEALTH_NOTIFICATION"] = False


# Reports whether one required mail server answer was abandoned, switching the channel off when it was
def _wizard_email_answer_missing(config_values: dict, notification_names: Sequence[str], scrobble_health: bool, answer: str, secret_updates: Optional[dict] = None) -> bool:
    if answer:
        return False
    print("  Email notifications stay off until every mail server setting is answered.")
    _wizard_disable_email(config_values, notification_names, scrobble_health, secret_updates)
    return True


# Reports whether the saved settings already send email, so a rerun proposes keeping the channel it has
def _wizard_email_enabled(config_values: dict, notification_names: Sequence[str], scrobble_health: bool) -> bool:
    # The error and scrobble health alerts ship switched on, so on their own they count only once a mail server has been named
    for key in notification_names:
        if key != "ERROR_NOTIFICATION" and bool(config_values.get(key)):
            return True
    shipped_on = bool(config_values.get("ERROR_NOTIFICATION")) or (scrobble_health and bool(config_values.get("SCROBBLE_HEALTH_NOTIFICATION")))
    return shipped_on and doctor_secret_is_set(config_values.get("SMTP_HOST"))


# Reads complete dotenv assignments without interpolation and reports invalid syntax
def read_private_settings(env_path: Path) -> dict:
    path = Path(env_path)
    if not path.exists():
        return {}
    bindings = list(_dotenv_bindings(path.read_text(encoding="utf-8")))
    invalid = next((binding for binding in bindings if binding.error), None)
    if invalid is not None:
        raise ValueError(f"Dotenv file '{path}' has invalid syntax near line {invalid.original.line}. Correct that assignment before retrying.")
    return {binding.key: binding.value for binding in bindings if binding.key is not None}


# Resolves allowlisted secrets and their origins using startup precedence
def resolve_secret_settings(configured: dict, saved: dict, exported: dict) -> Tuple[dict, dict]:
    values = {}
    sources = {}
    for key in SECRET_KEYS:
        if exported.get(key):
            values[key], sources[key] = exported[key], "environment"
        elif saved.get(key) is not None:
            values[key], sources[key] = saved[key], "dotenv file"
        else:
            values[key], sources[key] = configured.get(key), "configuration file or command line"
    return values, sources


# Returns the secret stored in the dotenv file or None when the file has no assignment for it
def _wizard_saved_secret_value(key: str, env_path: Path) -> Optional[str]:
    value = read_private_settings(env_path).get(key)
    return value if isinstance(value, str) else None


# Returns the effective credential and whether a startup export supplies it
def effective_secret_after_setup(key: str, env_path: Path, secret_updates: dict) -> Tuple[str, bool]:
    if key in command_line_secret_keys():
        return str(globals().get(key) or ""), False
    exported = _wizard_exported_secrets().get(key)
    if exported:
        return exported, True
    if key in secret_updates:
        return str(secret_updates[key] or ""), False
    saved = _wizard_saved_secret_value(key, env_path)
    if saved is not None:
        return saved, False
    # Nothing private holds it, so the configuration file is what a restart would read
    return str(globals().get(key) or ""), False


# Collects SMTP settings and mode-appropriate notification flags without opening a connection
def _wizard_collect_email(config_values: dict, secret_updates: dict, env_path: Path, scrobble_health: bool = False) -> List[str]:
    notification_names = ("ACTIVE_NOTIFICATION", "INACTIVE_NOTIFICATION", "TRACK_NOTIFICATION", "SONG_NOTIFICATION", "SONG_ON_LOOP_NOTIFICATION", "ERROR_NOTIFICATION")
    if not _wizard_ask_yes_no("Configure email notifications?", default=_wizard_email_enabled(config_values, notification_names, scrobble_health)):
        _wizard_disable_email(config_values, notification_names, scrobble_health, secret_updates)
        return []
    pending = dict(config_values)
    while True:
        host = _wizard_ask_text("SMTP host", default=_wizard_default(pending.get("SMTP_HOST")), required=True)
        if _wizard_email_answer_missing(config_values, notification_names, scrobble_health, host, secret_updates):
            return []
        port = _wizard_ask_positive_int("SMTP port", int(pending.get("SMTP_PORT") or 587), maximum=65535)
        use_ssl = _wizard_ask_yes_no("Enable TLS/SSL for SMTP?", default=bool(pending.get("SMTP_SSL", True)))
        user = _wizard_ask_text("SMTP username", default=_wizard_default(pending.get("SMTP_USER")), required=True)
        if _wizard_email_answer_missing(config_values, notification_names, scrobble_health, user, secret_updates):
            return []
        sender = _wizard_ask_text("Sender email", default=_wizard_default(pending.get("SENDER_EMAIL")), required=True)
        if _wizard_email_answer_missing(config_values, notification_names, scrobble_health, sender, secret_updates):
            return []
        receiver = _wizard_ask_text("Receiver email", default=_wizard_default(pending.get("RECEIVER_EMAIL")), required=True)
        if _wizard_email_answer_missing(config_values, notification_names, scrobble_health, receiver, secret_updates):
            return []
        smtp_values = {"SMTP_HOST": host, "SMTP_PORT": port, "SMTP_SSL": use_ssl, "SMTP_USER": user, "SENDER_EMAIL": sender, "RECEIVER_EMAIL": receiver}
        pending.update(smtp_values)
        smtp_password = _wizard_ask_secret("SMTP password")
        # Queued before the check rather than after it, so the sign-in proves the value the next run resolves. A
        # declined replacement and an exported variable both leave setup reporting success for an unused password
        _wizard_queue_secret(secret_updates, env_path, "SMTP_PASSWORD", smtp_password)
        effective_password, supplied_by_export = effective_secret_after_setup("SMTP_PASSWORD", env_path, secret_updates)
        if supplied_by_export and smtp_password:
            print("  SMTP_PASSWORD is exported in this environment and an export wins at startup, so the next run uses that value rather than the one just entered.")
            print("  The check below signs in with the exported value. Unset it to use the one saved here.")
        outcome = _wizard_smtp_sign_in_accepted(smtp_values, effective_password)
        if outcome is None:
            _wizard_disable_email(config_values, notification_names, scrobble_health, secret_updates)
            return []
        if outcome:
            break
    config_values.update(smtp_values)
    if scrobble_health:
        selected = {
            "SCROBBLE_HEALTH_NOTIFICATION": _wizard_ask_yes_no("Email when scrobbles are missing or start appearing again?", default=True),
            "ERROR_NOTIFICATION": _wizard_ask_yes_no("Email when a scrobble health check cannot run?", default=True),
        }
        config_values.update({name: False for name in notification_names})
        config_values.update(selected)
        labels = {"SCROBBLE_HEALTH_NOTIFICATION": "missing scrobbles and resumed scrobbling", "ERROR_NOTIFICATION": "operational errors"}
        return [labels[name] for name in ("SCROBBLE_HEALTH_NOTIFICATION", "ERROR_NOTIFICATION") if selected[name]]
    preset = _wizard_ask_choice("Which email notifications should be enabled?", [("Status and errors, recommended", "Active, inactive and error notifications."), ("Every supported event", "Enables all email notification types."), ("Custom", "Choose each notification type separately.")])
    if preset == 0:
        selected = {"ACTIVE_NOTIFICATION": True, "INACTIVE_NOTIFICATION": True, "TRACK_NOTIFICATION": False, "SONG_NOTIFICATION": False, "SONG_ON_LOOP_NOTIFICATION": False, "ERROR_NOTIFICATION": True}
    elif preset == 1:
        selected = {name: True for name in notification_names}
    else:
        print()
        questions = (("ACTIVE_NOTIFICATION", "Email when the user becomes active?"), ("INACTIVE_NOTIFICATION", "Email when the user becomes inactive?"), ("TRACK_NOTIFICATION", "Email when a tracked song plays?"), ("SONG_NOTIFICATION", "Email for every song change?"), ("SONG_ON_LOOP_NOTIFICATION", "Email when a song loops?"), ("ERROR_NOTIFICATION", "Email on monitoring errors?"))
        selected = {name: _wizard_ask_yes_no(question, default=False) for name, question in questions}
    config_values.update(selected)
    labels = {"ACTIVE_NOTIFICATION": "active", "INACTIVE_NOTIFICATION": "inactive", "TRACK_NOTIFICATION": "tracked song", "SONG_NOTIFICATION": "every song", "SONG_ON_LOOP_NOTIFICATION": "loop detection", "ERROR_NOTIFICATION": "errors"}
    return [labels[name] for name in notification_names if selected[name]]


# Collects an optional ntfy access token without displaying or contacting the service
def _wizard_collect_ntfy_access_token(secret_updates: dict, env_path: Path) -> None:
    existing_token = _wizard_existing_secret("NTFY_ACCESS_TOKEN", env_path, secret_updates=secret_updates)
    if existing_token:
        choice = _wizard_ask_choice("Which ntfy authentication should be used?", [("Keep the saved access token", "Keeps the private value without displaying or changing it."), ("Paste a new access token", "Uses a hidden prompt then saves the replacement in .env."), ("Do not use an access token", "Disables the saved token. Authentication in the topic URL still works.")])
        if choice == 0:
            return
        if choice == 2:
            secret_updates["NTFY_ACCESS_TOKEN"] = ""
            print("  The saved ntfy access token will be disabled without being displayed.")
            return
    elif not _wizard_ask_yes_no("Authenticate this ntfy topic with a separate access token?", default=False):
        print("  No separate access token selected. Authentication already present in the topic URL still works.")
        return
    while True:
        token = _wizard_ask_secret("Paste the ntfy access token only").strip()
        if not token:
            return
        if "\r" not in token and "\n" not in token and not token.casefold().startswith(("bearer ", "basic ")):
            break
        print("  Paste only the access token without a Bearer or Basic prefix.")
        if not _wizard_offer_retry("ntfy access token"):
            return
    if existing_token:
        secret_updates["NTFY_ACCESS_TOKEN"] = token
    else:
        _wizard_queue_secret(secret_updates, env_path, "NTFY_ACCESS_TOKEN", token)


# Offers artwork attachments for ntfy alerts and installs the optional Pillow dependency on request
def _wizard_collect_ntfy_images() -> bool:
    available = _wizard_notification_images_dependency_available()
    if not available:
        print("  Artwork attachments need the optional Pillow package, which is not installed.")
    if not _wizard_ask_yes_no("Attach playlist and album artwork to ntfy alerts?", default=available):
        return False
    if available:
        return True
    method = _wizard_install_method()
    if method in ("docker", "compose"):
        print("  This image was built without Pillow, so artwork cannot be attached.")
        print("  The published Docker images include it. Keeping ntfy alerts text-only.")
        return False
    if not _wizard_ask_yes_no("Install Pillow now?", default=True):
        print("  Keeping ntfy alerts text-only. Install Pillow later then set NTFY_IMAGES to True.")
        return False
    return _wizard_install_notification_images_dependency(method)


# Switches the channel and every alert it owns off together, so a half-configured webhook cannot be written
def _wizard_disable_webhook(config_values: dict, notification_names: Sequence[str], scrobble_health: bool, secret_updates: Optional[dict] = None) -> None:
    _wizard_clear_section(config_values, ("WEBHOOK_PROVIDER",), secret_updates, ("WEBHOOK_URL", "NTFY_ACCESS_TOKEN"))
    config_values["WEBHOOK_ENABLED"] = False
    config_values["NTFY_IMAGES"] = False
    config_values.update({name: False for name in notification_names})
    if scrobble_health:
        config_values["WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION"] = False


# Collects hidden webhook secrets and mode-appropriate alert choices without sending a message
def _wizard_collect_webhook(config_values: dict, secret_updates: dict, env_path: Path, scrobble_health: bool = False) -> List[str]:
    notification_names = ("WEBHOOK_ACTIVE_NOTIFICATION", "WEBHOOK_INACTIVE_NOTIFICATION", "WEBHOOK_TRACK_NOTIFICATION", "WEBHOOK_SONG_NOTIFICATION", "WEBHOOK_SONG_ON_LOOP_NOTIFICATION", "WEBHOOK_ERROR_NOTIFICATION")
    if not _wizard_ask_yes_no("Set up webhook alerts (Discord, ntfy etc.)?", default=bool(config_values.get("WEBHOOK_ENABLED"))):
        _wizard_disable_webhook(config_values, notification_names, scrobble_health, secret_updates)
        return []
    provider_choice = _wizard_ask_choice("Which webhook service should receive alerts?", [("Discord", "Sends a Discord embed to one channel webhook."), ("ntfy", "Sends a native notification to one ntfy topic URL.")])
    provider = "discord" if provider_choice == 0 else "ntfy"
    config_values["WEBHOOK_PROVIDER"] = provider
    if provider == "discord":
        print("  In Discord: Edit Channel > Integrations > Webhooks > New Webhook > Copy Webhook URL.")
    else:
        print("  In ntfy: choose a hard-to-guess topic. Paste its complete topic URL, or just the topic name when it is hosted on ntfy.sh.")
    existing_webhook = _wizard_existing_secret("WEBHOOK_URL", env_path, ("your_webhook_url", "your_discord_webhook_url"), secret_updates=secret_updates)
    replace_webhook = True
    if existing_webhook:
        choice = _wizard_ask_choice("Which webhook URL should be used?", [("Keep the saved URL", "Keeps the private value without displaying or changing it."), ("Paste a new URL", "Uses a hidden prompt then saves the new private value in .env.")])
        replace_webhook = choice == 1
    if replace_webhook:
        while True:
            webhook_input = _wizard_ask_secret("Paste the Discord webhook URL" if provider == "discord" else "Paste the ntfy topic URL or ntfy.sh topic name")
            webhook_url = normalize_ntfy_topic_url(webhook_input) if provider == "ntfy" else webhook_input.strip()
            if validate_webhook_url(webhook_url):
                break
            # Nothing can be delivered without a destination, so giving up has to stay reachable from the prompt
            if not webhook_input.strip():
                if _wizard_offer_retry("webhook URL", "Webhook alerts stay off until one is set"):
                    continue
                _wizard_disable_webhook(config_values, notification_names, scrobble_health, secret_updates)
                return []
            if provider == "ntfy":
                print("  Enter a complete HTTPS ntfy topic URL or a topic name containing up to 64 letters, numbers, dashes or underscores.")
            else:
                print("  That does not look like a complete HTTPS webhook URL. Copy it from the webhook service and try again.")
            if not _wizard_offer_retry("webhook URL"):
                _wizard_disable_webhook(config_values, notification_names, scrobble_health, secret_updates)
                return []
        if existing_webhook:
            secret_updates["WEBHOOK_URL"] = webhook_url
        else:
            _wizard_queue_secret(secret_updates, env_path, "WEBHOOK_URL", webhook_url)
    if provider == "ntfy":
        _wizard_collect_ntfy_access_token(secret_updates, env_path)
    config_values["NTFY_IMAGES"] = _wizard_collect_ntfy_images() if provider == "ntfy" and not scrobble_health else False
    config_values["WEBHOOK_ENABLED"] = True
    config_values["WEBHOOK_USERNAME"] = "Spotify Monitor"
    if scrobble_health:
        selected = {
            "WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION": _wizard_ask_yes_no("Send a webhook when scrobbles are missing or start appearing again?", default=True),
            "WEBHOOK_ERROR_NOTIFICATION": _wizard_ask_yes_no("Send a webhook when a scrobble health check cannot run?", default=True),
        }
        config_values.update({name: False for name in notification_names})
        config_values.update(selected)
        labels = {"WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION": "missing scrobbles and resumed scrobbling", "WEBHOOK_ERROR_NOTIFICATION": "operational errors"}
        return [labels[name] for name in ("WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION", "WEBHOOK_ERROR_NOTIFICATION") if selected[name]]
    preset = _wizard_ask_choice("Which webhook alerts should be sent?", [("Status and errors, recommended", "Alerts when the user becomes active, becomes inactive or monitoring has a problem."), ("Every supported alert", "Also sends tracked-song, every-song and loop alerts."), ("Custom", "Choose each webhook alert separately.")])
    if preset == 0:
        selected = {"WEBHOOK_ACTIVE_NOTIFICATION": True, "WEBHOOK_INACTIVE_NOTIFICATION": True, "WEBHOOK_TRACK_NOTIFICATION": False, "WEBHOOK_SONG_NOTIFICATION": False, "WEBHOOK_SONG_ON_LOOP_NOTIFICATION": False, "WEBHOOK_ERROR_NOTIFICATION": True}
    elif preset == 1:
        selected = {name: True for name in notification_names}
    else:
        print()
        questions = (("WEBHOOK_ACTIVE_NOTIFICATION", "Send a webhook alert when the user becomes active?"), ("WEBHOOK_INACTIVE_NOTIFICATION", "Send a webhook alert when the user becomes inactive?"), ("WEBHOOK_TRACK_NOTIFICATION", "Send a webhook alert when a tracked song plays?"), ("WEBHOOK_SONG_NOTIFICATION", "Send a webhook alert for every song change?"), ("WEBHOOK_SONG_ON_LOOP_NOTIFICATION", "Send a webhook alert when a song loops?"), ("WEBHOOK_ERROR_NOTIFICATION", "Send a webhook alert when monitoring has a problem?"))
        selected = {name: _wizard_ask_yes_no(question, default=False) for name, question in questions}
    config_values.update(selected)
    labels = {"WEBHOOK_ACTIVE_NOTIFICATION": "active", "WEBHOOK_INACTIVE_NOTIFICATION": "inactive", "WEBHOOK_TRACK_NOTIFICATION": "tracked song", "WEBHOOK_SONG_NOTIFICATION": "every song", "WEBHOOK_SONG_ON_LOOP_NOTIFICATION": "loop detection", "WEBHOOK_ERROR_NOTIFICATION": "errors"}
    return [labels[name] for name in notification_names if selected[name]]


# Selects one supported Docker host and Firefox profile layout for deferred import
def _wizard_select_container_firefox_host() -> Optional[str]:
    # Derived from the mount table so a host added there is offered here and maps back to the key that names its mount
    hosts = list(CONTAINER_FIREFOX_HOSTS)
    options = [(CONTAINER_FIREFOX_HOSTS[host][0], CONTAINER_FIREFOX_HOST_HINTS[host]) for host in hosts]
    options.append(("Another system", "Firefox import after Docker setup is not currently available for this host."))
    selected = _wizard_ask_choice("Which host environment runs Docker?", options)
    if selected >= len(hosts):
        print()
        print("  Firefox import after Docker setup is not currently available for this host.")
        print("  Choose private sp_dc entry or finish without credentials.")
        return None
    return hosts[selected]


# Collects cookie-mode choices while keeping all secret values out of output
def _wizard_collect_cookie_auth(method: str, env_path: Path, secret_updates: dict) -> dict:
    result = {"complete": False, "validated": False, "browser": None, "source": "not configured", "mount_required": False, "host_os": None}
    container_method = method in ("docker", "compose")
    existing_cookie = _wizard_existing_secret("SP_DC_COOKIE", env_path, ("your_sp_dc_cookie_value",), secret_updates=secret_updates)
    import_browsers = _wizard_import_browsers(method)
    chromium_browsers = [browser for browser in import_browsers if browser in CHROMIUM_IMPORT_BROWSERS]
    while True:
        if container_method:
            if existing_cookie:
                options = [("Retain the existing SP_DC_COOKIE", "Keep the non-placeholder value without displaying or rewriting it."), ("Import from Firefox after setup, recommended", "Reuses a signed-in host Firefox profile through one read-only import command."), ("Enter sp_dc privately", "Uses a hidden getpass prompt and stores the value only in the selected dotenv file."), ("Finish without credentials", "Save an incomplete setup and configure authentication later.")]
                actions = ("existing", "browser", "manual", "finish")
            else:
                options = [("Import from Firefox after setup, recommended", "Reuses a signed-in host Firefox profile through one read-only import command."), ("Enter sp_dc privately", "Uses a hidden getpass prompt and stores the value only in the selected dotenv file."), ("Finish without credentials", "Save an incomplete setup and configure authentication later.")]
                actions = ("browser", "manual", "finish")
        else:
            # A login may have been made while an earlier prompt was waiting, so the counts are taken fresh each time
            _WIZARD_BROWSER_LOGIN_COUNTS.clear()
            options = [("Import from Firefox, recommended", f"Uses Firefox directly with no additional package. {_wizard_browser_login_note('firefox')}".strip())]
            actions = ["firefox"]
            if chromium_browsers:
                chromium_description = _wizard_chromium_group_note(chromium_browsers)
                if not _wizard_chromium_dependency_available():
                    chromium_description = f"{chromium_description} Setup can install the required pycookiecheat package now."
                options.append(("Import from Chrome, Brave or Chromium", chromium_description))
                actions.append("chromium")
            options.extend((("Use an existing SP_DC_COOKIE", "Retain a non-placeholder value from the selected dotenv file or environment."), ("Paste an existing sp_dc value privately", "The value is read through getpass and saved only after confirmation."), ("Finish without credentials", "Save an incomplete setup and import later.")))
            actions.extend(("existing", "manual", "finish"))
        action = actions[_wizard_ask_choice("How should cookie authentication be configured?", options)]
        if action in ("browser", "firefox", "chromium"):
            selected_browser = "firefox"
            selected_host = None
            if container_method:
                selected_host = _wizard_select_container_firefox_host()
                if selected_host is None:
                    continue
            if action == "chromium":
                if not _wizard_chromium_dependency_available():
                    print()
                    if not _wizard_ask_yes_no("Chromium browser import requires pycookiecheat. Install it now?", default=True):
                        print("  Chromium import was not selected. Choose Firefox or another authentication method.")
                        continue
                    if not _wizard_install_chromium_dependency(method):
                        continue
                browser_index = _wizard_ask_choice("Which Chromium browser should be imported?", [(browser_label(browser), _wizard_browser_description(browser)) for browser in chromium_browsers])
                selected_browser = chromium_browsers[browser_index]
            result.update({"browser": selected_browser, "source": f"browser import ({browser_label(selected_browser)})", "host_os": selected_host})
            browser_location = f"{browser_label(selected_browser)} on the host" if method in ("docker", "compose") else browser_label(selected_browser)
            print()
            print(colorize_links(f"  Before import, open {SPOTIFY_WEB_LOGIN_URL} in {browser_location} and sign in to the Spotify account used for monitoring."))
            if method in ("docker", "compose"):
                host_label = CONTAINER_FIREFOX_HOSTS[cast(str, selected_host)][0]
                result.update({"source": f"Firefox import after setup from {host_label}", "mount_required": True})
                print("  Firefox import will run after setup with the host profile mounted read-only.")
                print(f"  Setup will show the one-time command for {host_label} after saving.")
                print("  Chromium cookie import is unavailable inside containers.")
            return result
        if action == "existing":
            if not existing_cookie:
                print("  No non-placeholder SP_DC_COOKIE was found.")
                continue
            print()
            if _wizard_ask_yes_no("Retain the existing SP_DC_COOKIE without displaying or rewriting it?", default=True):
                result.update({"complete": True, "source": "existing SP_DC_COOKIE"})
                return result
            continue
        if action == "manual":
            print(colorize_links(f"\nFind the sp_dc cookie first: {MANUAL_COOKIE_GUIDE_URL}"))
            print()
            cookie = _wizard_ask_secret("Existing sp_dc value")
            if not cookie:
                if _wizard_offer_retry("sp_dc cookie", "Monitoring cannot start until one is set"):
                    continue
                return result
            # Spotify is asked before the value is queued, so a stale cookie is caught here rather than at the first check
            print("  Checking the cookie with Spotify ...")
            try:
                validate_imported_sp_dc(cookie)
            except Exception as exc:
                print(render_recovery_error(exc, "set_sp_dc"))
                if _wizard_ask_yes_no("Try another authentication method?", default=True):
                    continue
                return result
            replaced = _wizard_queue_secret(secret_updates, env_path, "SP_DC_COOKIE", cookie)
            result.update({"complete": replaced or _wizard_existing_secret("SP_DC_COOKIE", env_path, ("your_sp_dc_cookie_value",), secret_updates=secret_updates), "source": "private manual entry" if replaced else "existing SP_DC_COOKIE"})
            return result
        return result


# Collects advanced client-mode Protobuf values through read-only parsers
def _wizard_collect_client_auth(config_values: dict, env_path: Path, secret_updates: dict) -> dict:
    print("Client mode is advanced.")
    print(colorize_links(f"Guide: {CLIENT_GUIDE_URL}\n"))
    result = {"complete": False, "validated": False, "browser": None, "source": "advanced client mode without credentials"}
    if not _wizard_ask_yes_no("Use an exported login request Protobuf file?", default=True):
        return result
    while True:
        login_path_text = _wizard_ask_text("Login request Protobuf path or leave empty to finish incomplete")
        if not login_path_text:
            return result
        login_path = Path(login_path_text).expanduser().resolve()
        try:
            device_id, system_id, user_uri_id, refresh_token = parse_login_request_body_file(login_path)
        except Exception:
            print(render_recovery_error(context="file_read", detail=f"Login Protobuf file '{login_path}' could not be parsed read-only"))
            if not _wizard_ask_yes_no("Try another login Protobuf file?", default=True):
                return result
            continue
        if not all(isinstance(value, str) and value for value in (device_id, system_id, user_uri_id, refresh_token)):
            print("The login Protobuf did not contain all required text values.")
            if not _wizard_ask_yes_no("Try another login Protobuf file?", default=True):
                return result
            continue
        config_values.update({"LOGIN_REQUEST_BODY_FILE": str(login_path), "DEVICE_ID": device_id, "SYSTEM_ID": system_id, "USER_URI_ID": user_uri_id})
        _wizard_queue_secret(secret_updates, env_path, "REFRESH_TOKEN", cast(str, refresh_token))
        result.update({"complete": True, "source": "login request Protobuf"})
        break
    if _wizard_ask_yes_no("Use an optional client-token request Protobuf file?", default=False):
        while True:
            client_path_text = _wizard_ask_text("Client-token request Protobuf path or leave empty to skip")
            if not client_path_text:
                break
            client_path = Path(client_path_text).expanduser().resolve()
            try:
                parsed = parse_clienttoken_request_body_file(client_path)
            except Exception:
                print(render_recovery_error(context="file_read", detail=f"Client-token Protobuf file '{client_path}' could not be parsed read-only"))
                if _wizard_ask_yes_no("Try another client-token Protobuf file?", default=True):
                    continue
                break
            names = ("APP_VERSION", "_DEVICE_ID", "_SYSTEM_ID", "CPU_ARCH", "OS_BUILD", "PLATFORM", "OS_MAJOR", "OS_MINOR", "CLIENT_MODEL")
            config_values.update({name: value for name, value in zip(names, parsed) if not name.startswith("_") and value is not None})
            config_values["CLIENTTOKEN_REQUEST_BODY_FILE"] = str(client_path)
            break
    return result


# Reports whether the target already appears in the activity response fetched by the authentication check
def _wizard_target_visible(report: DoctorReport, target_user_id: str) -> bool:
    if report.buddy_list is None:
        return False
    try:
        found, _ = spotify_get_friend_info(report.buddy_list, normalize_spotify_user_id(target_user_id))
    except Exception:
        return False
    return bool(found)


# Reports whether the backend that is not selected lists the target, which a backend switch can use
def _wizard_target_visible_in_other_backend(report: DoctorReport, target_user_id: str) -> bool:
    try:
        target_id = normalize_spotify_user_id(target_user_id)
    except ValueError:
        return False
    return bool(activity_lists_user(doctor_other_backend_list(report), target_id))


# Checks whether the target shares listening activity with the monitoring account and offers one confirmed follow only for a target that does not
def _wizard_check_target_sharing(target_user_id: str) -> str:
    print(colorize('header', "\nListening activity check\n"))
    report = DoctorReport()
    checks = doctor_check_authentication(report)
    if report.access_token is None:
        failed_check = next((check for check in checks if check.status == "FAIL"), None)
        detail = failed_check.label if failed_check is not None else "Authentication did not produce an access token"
        print(f"Listening activity could not be checked: {detail}")
        print("No follow request was sent. Run the doctor check below after fixing authentication.")
        return "unavailable"
    try:
        target_label = spotify_user_label(normalize_spotify_user_id(target_user_id), report.access_token)
    except ValueError:
        target_label = AlertTarget(target_user_id)
    if _wizard_target_visible(report, target_user_id):
        # The target user ID is public profile data, the scanner conflates it with the token that fetched it
        # codeql[py/clear-text-logging-sensitive-data]
        print(f"Target '{target_label}' shares listening activity with the monitoring account.")
        return "visible"
    # Each backend can list users the other omits, so a target missing from the selected one may still be monitorable
    if _wizard_target_visible_in_other_backend(report, target_user_id):
        # The target user ID is public profile data, the scanner conflates it with the token that fetched it
        # codeql[py/clear-text-logging-sensitive-data]
        print(f"Target '{target_label}' shares listening activity with the monitoring account, but only the {other_activity_backend()} backend lists it. The configuration uses the {FRIEND_ACTIVITY_BACKEND} backend.")
        return "other_backend"
    # Following matters only for a target that shares with all followers, so the follow state is read once the target is not visible
    # The target user ID is public profile data, the scanner conflates it with the token that fetched it
    # codeql[py/clear-text-logging-sensitive-data]
    print(f"Target '{target_label}' is not visible in listening activity.")
    try:
        is_followed = spotify_user_is_followed(report.access_token, target_user_id)
    except Exception as exc:
        print(f"Follow status could not be checked: {sanitize_error_text(exc)}")
        print("No follow request was sent. Run setup or doctor again after checking Spotify connectivity.")
        return "unavailable"
    if is_followed:
        private_session = " or is in a private session" if live_activity_backend() else ""
        print(f"The monitoring account follows the target, so the target is not sharing listening activity with this account{private_session}.")
        return "already_followed"
    print("The monitoring account does not follow the target. Following is needed when the target shares listening activity with all followers. When it shares with selected people, the target has to select this account instead.")
    print()
    if not _wizard_ask_yes_no(f"Follow '{target_label}' now using the configured Spotify account?", default=False):
        print("Follow skipped. Spotify Monitor will not change the account.")
        return "declined"
    mutation_error = ""
    mutation_accepted = False
    try:
        mutation_accepted = spotify_follow_user(report.access_token, target_user_id)
    except Exception as exc:
        mutation_error = sanitize_error_text(exc)
    try:
        verified = spotify_user_is_followed(report.access_token, target_user_id)
    except Exception as exc:
        print(f"Spotify follow verification failed: {sanitize_error_text(exc)}")
        return "follow_failed"
    if verified:
        # The target user ID is public profile data, the scanner conflates it with the token that fetched it
        # codeql[py/clear-text-logging-sensitive-data]
        print(f"Follow verified. The monitoring account now follows '{target_label}'.")
        return "followed"
    if mutation_error:
        print(f"Spotify could not follow the target: {mutation_error}")
    elif not mutation_accepted:
        print("Spotify did not accept the follow request.")
    else:
        print("Spotify accepted the follow request but verification still reports not followed.")
    print("The account was not verified as following the target.")
    return "follow_failed"


# Loads the generated config and only allowlisted dotenv secrets for the doctor offer
def _wizard_load_effective_setup(config_path: Path, env_path: Path) -> bool:
    global USER_AGENT
    exported = {key: os.environ.get(key) for key in SECRET_KEYS if SECRET_SOURCES.get(key) not in ("dotenv file", "dotenv file reload")}
    if not load_config_file(config_path):
        return False
    try:
        values, sources = resolve_secret_settings(globals(), read_private_settings(env_path), exported)
        for key, value in values.items():
            globals()[key] = value
            record_secret_source(key, sources[key])
    except (OSError, UnicodeError, ValueError) as exc:
        print(render_recovery_error(exc, "config_invalid", detail=f"Dotenv file '{env_path}' could not be loaded: {exc}"))
        return False
    if not USER_AGENT:
        USER_AGENT = get_random_spotify_user_agent() if TOKEN_SOURCE == "client" else get_random_user_agent()
    return True


# Offers the other import browsers after a failed attempt
def _wizard_switch_import_browser(method: str, current: str) -> Optional[str]:
    # A login missing from one browser is very often present in another, so declining a retry must not end the import
    others = [browser for browser in _wizard_import_browsers(method) if browser != current]
    if not others:
        return None
    options = [(browser_label(browser), _wizard_browser_description(browser)) for browser in others]
    options.append((f"Keep trying {browser_label(current)}", "Returns to the import with the browser unchanged."))
    choice = _wizard_ask_choice("Which browser should setup import from instead?", options)
    if choice == len(others):
        return None
    selected = others[choice]
    if selected in CHROMIUM_IMPORT_BROWSERS and not _wizard_chromium_dependency_available():
        print()
        if not _wizard_ask_yes_no("Chromium browser import requires pycookiecheat. Install it now?", default=True):
            return None
        if not _wizard_install_chromium_dependency(method):
            return None
    return selected


# Completes a deferred browser import with retry, private entry or incomplete recovery choices
def _wizard_finish_browser_import(auth: dict, env_path: Path, config_path: Path, target: str, saved_target: str, method: str = "manual") -> dict:
    browser = auth.get("browser")
    if not browser:
        return auth
    while True:
        try:
            run_browser_cookie_import(browser=browser, env_file=str(env_path), interactive=True, input_func=_wizard_input, config_path=str(config_path), target=target, saved_target=saved_target, print_next_steps=False)
            auth.update({"complete": True, "validated": True})
            return auth
        except BrowserCookieImportError as exc:
            print(render_recovery_error(exc, "browser_import"))
        # The counts shown by the switch menu are taken fresh, since the user may have signed in while this prompt waited
        _WIZARD_BROWSER_LOGIN_COUNTS.clear()
        label = browser_label(browser)
        others = [candidate for candidate in _wizard_import_browsers(method) if candidate != browser]
        options = [(f"Retry the {label} import", "Pick another profile, or sign in to Spotify in that browser first.")]
        actions = ["retry"]
        if others:
            options.append(("Import from a different browser", f"Setup can import from {' or '.join(browser_label(candidate) for candidate in others)} instead."))
            actions.append("switch")
        options.extend((("Enter sp_dc privately", "Validate and save a manually extracted value through getpass."), ("Finish without authentication", "Keep the generated config and authenticate later.")))
        actions.extend(("manual", "finish"))
        recovery = actions[_wizard_ask_choice(f"The {label} import did not complete. What next?", options)]
        if recovery == "retry":
            continue
        if recovery == "switch":
            selected = _wizard_switch_import_browser(method, browser)
            if selected:
                browser = selected
                auth.update({"browser": selected, "source": f"browser import ({browser_label(selected)})"})
            continue
        if recovery == "manual":
            cookie = _wizard_ask_secret("Existing sp_dc value")
            # Checked before the write, so this recovery path reports a stale cookie the way the import it replaces does
            print("  Checking the cookie with Spotify ...")
            try:
                validate_imported_sp_dc(cookie)
            except Exception as exc:
                print(render_recovery_error(exc, "set_sp_dc"))
                auth.update({"complete": False, "validated": False})
                return auth
            try:
                if _wizard_queue_secret({}, env_path, "SP_DC_COOKIE", cookie):
                    update_dotenv_file(env_path, {"SP_DC_COOKIE": cookie})
                    auth.update({"complete": True, "validated": True, "source": "private manual entry"})
            except Exception:
                print(f"Config was saved but dotenv destination '{env_path}' could not be updated.")
                auth.update({"complete": False, "validated": False})
            return auth
        auth.update({"complete": False, "validated": False})
        return auth


# Prints the setup file summary, naming the dotenv only when a step wrote it
def _wizard_print_saved_files(write_status: dict, dotenv_status: Optional[dict]) -> None:
    print(colorize('header', "\nSaved files\n"))
    print(f"  Configuration: {write_status['path']}")
    if write_status["backup_path"]:
        print(f"  Backup:        {write_status['backup_path']}")
    if dotenv_status:
        # The row prints the dotenv file path, not what the file holds
        # codeql[py/clear-text-logging-sensitive-data]
        print(f"  {'Secrets:':<15}{dotenv_status['path']}")


# Config values reset before one setup section is collected again
WIZARD_AUTH_CONFIG_KEYS = ("TOKEN_SOURCE", "LOGIN_REQUEST_BODY_FILE", "CLIENTTOKEN_REQUEST_BODY_FILE", "DEVICE_ID", "SYSTEM_ID", "USER_URI_ID", "APP_VERSION", "CPU_ARCH", "OS_BUILD", "PLATFORM", "OS_MAJOR", "OS_MINOR", "CLIENT_MODEL")
WIZARD_EMAIL_CONFIG_KEYS = ("SMTP_HOST", "SMTP_PORT", "SMTP_SSL", "SMTP_USER", "SENDER_EMAIL", "RECEIVER_EMAIL", "ACTIVE_NOTIFICATION", "INACTIVE_NOTIFICATION", "TRACK_NOTIFICATION", "SONG_NOTIFICATION", "SONG_ON_LOOP_NOTIFICATION", "ERROR_NOTIFICATION")
WIZARD_WEBHOOK_CONFIG_KEYS = ("WEBHOOK_ENABLED", "WEBHOOK_PROVIDER", "WEBHOOK_USERNAME", "NTFY_IMAGES", "WEBHOOK_ACTIVE_NOTIFICATION", "WEBHOOK_INACTIVE_NOTIFICATION", "WEBHOOK_TRACK_NOTIFICATION", "WEBHOOK_SONG_NOTIFICATION", "WEBHOOK_SONG_ON_LOOP_NOTIFICATION", "WEBHOOK_ERROR_NOTIFICATION")
WIZARD_OUTPUT_CONFIG_KEYS = ("DISABLE_LOGGING", "CSV_FILE")


# Holds editable setup answers until the user explicitly saves them
@dataclass
class WizardSetupState:
    config_path: Path
    env_path: Path
    baseline_values: dict
    config_values: dict
    secret_updates: dict
    target: str
    persist_target: bool
    auth: dict
    enabled_notifications: List[str]
    enabled_webhooks: List[str]
    retained_secrets: dict = field(default_factory=dict)


# Holds editable scrobble health answers until the user explicitly saves them
@dataclass
class ScrobbleHealthSetupState:
    config_path: Path
    env_path: Path
    baseline_values: dict
    config_values: dict
    secret_updates: dict
    username: str
    auth: dict
    enabled_notifications: List[str]
    enabled_webhooks: List[str]
    retained_secrets: dict = field(default_factory=dict)


# Restores one editable section to its setup-start values and drops pending secrets
def _wizard_reset_section(state: Union[WizardSetupState, ScrobbleHealthSetupState], config_keys: Sequence[str], secret_keys: Sequence[str]) -> None:
    for key in config_keys:
        if key in state.baseline_values:
            state.config_values[key] = state.baseline_values[key]
        else:
            state.config_values.pop(key, None)
    for key in secret_keys:
        state.secret_updates.pop(key, None)
        if key in state.retained_secrets:
            state.secret_updates[key] = state.retained_secrets[key]


# Collects the monitored target and whether it should be persisted
def _wizard_collect_target_section(state: WizardSetupState, initial_target: Optional[str] = None) -> None:
    state.target = _wizard_target(initial_target or state.target or None)
    # A declined target ends the section, so nothing asks about persisting a target that does not exist
    if not state.target:
        print("  No target selected. Run --setup again to save a target or pass the target on the command line each time you start monitoring.")
        state.config_values["TARGET_USER_URI_ID"] = ""
        return
    state.persist_target = _wizard_ask_yes_no("Persist this target in the generated config?", default=state.persist_target)
    state.config_values["TARGET_USER_URI_ID"] = state.target if state.persist_target else ""


# Collects one authentication mode after clearing pending answers from that section
def _wizard_collect_auth_section(state: WizardSetupState, method: str) -> None:
    _wizard_reset_section(state, WIZARD_AUTH_CONFIG_KEYS, ("SP_DC_COOKIE", "REFRESH_TOKEN"))
    cookie_onboarding = "Firefox import after setup through a one-time read-only host profile mount is recommended for Docker and Docker Compose." if method in ("docker", "compose") else "Browser import is the recommended local onboarding path and Firefox is the easiest source."
    auth_mode = _wizard_ask_choice("Choose an authentication mode", [("Cookie mode using sp_dc, recommended", cookie_onboarding), ("Client mode using Spotify desktop credentials, advanced", "Uses exported Protobuf request bodies.")])
    if auth_mode == 0:
        state.config_values["TOKEN_SOURCE"] = "cookie"
        state.auth = _wizard_collect_cookie_auth(method, state.env_path, state.secret_updates)
    else:
        print()
        state.config_values["TOKEN_SOURCE"] = "client"
        state.auth = _wizard_collect_client_auth(state.config_values, state.env_path, state.secret_updates)


# Collects the polling intervals of the selected activity backend using the current answers as defaults
def _wizard_collect_polling_section(state: WizardSetupState) -> None:
    if state.config_values.get("FRIEND_ACTIVITY_BACKEND", FRIEND_ACTIVITY_BACKEND) == "listening_activity":
        current_interval = int(state.config_values.get("SPOTIFY_LIVE_CHECK_INTERVAL", SPOTIFY_LIVE_CHECK_INTERVAL))
        state.config_values["SPOTIFY_LIVE_CHECK_INTERVAL"] = _wizard_ask_duration("Spotify polling interval while the user is not playing (seconds or use s/m/h/d)", current_interval)
        current_active_interval = int(state.config_values.get("SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL", SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL))
        state.config_values["SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL"] = _wizard_ask_duration("Spotify polling interval while the user is playing (seconds or use s/m/h/d)", current_active_interval)
        return
    current_interval = int(state.config_values.get("SPOTIFY_CHECK_INTERVAL", SPOTIFY_CHECK_INTERVAL))
    state.config_values["SPOTIFY_CHECK_INTERVAL"] = _wizard_ask_duration("Spotify polling interval (seconds or use s/m/h/d)", current_interval)


# Offers to save the other Friend Activity backend after the listening activity check found the target only there and returns whether it was saved
def _wizard_offer_backend_switch(state: WizardSetupState) -> bool:
    current_backend = FRIEND_ACTIVITY_BACKEND
    other_backend = other_activity_backend()
    print()
    if not _wizard_ask_yes_no(f"Switch to the {other_backend} backend and save it in the configuration file?", default=True):
        print(f"The configuration keeps the {current_backend} backend, which does not list the target.")
        return False
    previous_values = dict(state.config_values)
    state.config_values["FRIEND_ACTIVITY_BACKEND"] = other_backend
    # Each backend has its own polling timers, so the ones the new backend uses are asked now
    _wizard_collect_polling_section(state)
    try:
        # Setup wrote this file moments ago and already backed up the one it replaced
        write_config_file(state.config_path, generate_config_with_current_values(state.config_values), redact_secrets=True, backup=False)
    except Exception:
        state.config_values.clear()
        state.config_values.update(previous_values)
        print(f"Setup could not write configuration file '{state.config_path}'. It still uses the {current_backend} backend.")
        return False
    print(f"Saved FRIEND_ACTIVITY_BACKEND = \"{other_backend}\" in '{state.config_path}'.")
    return True


# Describes the polling intervals of the selected activity backend for the setup review
def _wizard_polling_summary(state: WizardSetupState) -> str:
    if state.config_values.get("FRIEND_ACTIVITY_BACKEND", FRIEND_ACTIVITY_BACKEND) == "listening_activity":
        offline = _wizard_format_duration(int(state.config_values.get("SPOTIFY_LIVE_CHECK_INTERVAL", SPOTIFY_LIVE_CHECK_INTERVAL)))
        active = _wizard_format_duration(int(state.config_values.get("SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL", SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL)))
        return f"{offline} when not playing, {active} when playing"
    return _wizard_format_duration(int(state.config_values.get("SPOTIFY_CHECK_INTERVAL", SPOTIFY_CHECK_INTERVAL)))


# Collects email settings after clearing pending answers from that section
def _wizard_collect_email_section(state: WizardSetupState) -> None:
    _wizard_reset_section(state, WIZARD_EMAIL_CONFIG_KEYS, ("SMTP_PASSWORD",))
    state.enabled_notifications = _wizard_collect_email(state.config_values, state.secret_updates, state.env_path)


# Collects webhook settings after clearing pending answers from that section
def _wizard_collect_webhook_section(state: WizardSetupState) -> None:
    _wizard_reset_section(state, WIZARD_WEBHOOK_CONFIG_KEYS, ("WEBHOOK_URL", "NTFY_ACCESS_TOKEN"))
    state.enabled_webhooks = _wizard_collect_webhook(state.config_values, state.secret_updates, state.env_path)


# Adds the .csv extension when the answer carries none, so a bare name still names a CSV file
def _wizard_normalize_csv_path(answer: str) -> str:
    text = str(answer).strip()
    if not text or Path(text).suffix:
        return text
    return text + ".csv"


# Collects the log and CSV output destinations monitoring would write
def _wizard_collect_output_section(state: WizardSetupState) -> None:
    _wizard_reset_section(state, WIZARD_OUTPUT_CONFIG_KEYS, ())
    state.config_values["DISABLE_LOGGING"] = not _wizard_ask_yes_no("Write the normal per-target log file?", default=not bool(state.config_values.get("DISABLE_LOGGING")))
    saved_csv = str(state.config_values.get("CSV_FILE") or "")
    # Asked as its own question, since Enter on the path prompt takes the shown default and so could never clear a saved one
    if _wizard_ask_yes_no("Write a CSV file of the changes?", default=bool(saved_csv)):
        state.config_values["CSV_FILE"] = _wizard_normalize_csv_path(_wizard_ask_text("CSV output path", default=saved_csv, required=True))
    else:
        state.config_values["CSV_FILE"] = ""


# Returns genuine environment credentials without treating previously loaded file values as exports
def _wizard_exported_secrets():
    state = globals().get("DOTENV_RELOAD_STATE", {})
    owned = set(globals().get("DOTENV_MANAGED_KEYS", ())) | set(globals().get("DOTENV_BASE_VALUES", ())) | set(state.get("base", ()))
    exported = set(globals().get("EXPORTED_ENVIRONMENT_KEYS", ())) | set(globals().get("EXPORTED_SECRET_KEYS", ())) | set(state.get("exported", ()))
    sources = globals().get("SECRET_SOURCES", {})
    return {key: os.environ[key] for key in SECRET_KEYS if os.environ.get(key) and key not in command_line_secret_keys() and (key in exported or (key not in owned and sources.get(key) not in ("dotenv file", "dotenv file reload")))}


# Rechecks retained answers against the new destination before collecting replacement choices
def _wizard_move_private_settings(state, selected_env):
    retained = read_private_settings(state.env_path)
    retained.update(state.secret_updates)
    selected = read_private_settings(selected_env)
    carried = {key: value for key, value in retained.items() if key in SECRET_KEYS and isinstance(value, str) and selected.get(key) is None}
    state.retained_secrets = dict(carried)
    state.secret_updates = dict(carried)
    state.env_path = selected_env
    for key in SECRET_KEYS:
        value = selected.get(key, carried.get(key))
        if isinstance(value, str):
            state.config_values[key] = value


# Lets the user change file destinations and recollects sections tied to a changed dotenv file
def _wizard_collect_destination_section(state: WizardSetupState, method: str) -> None:
    new_config_path = state.config_path
    while True:
        config_text = _wizard_ask_text("Configuration file destination", default=str(state.config_path), required=True)
        try:
            selected_config = _wizard_validate_destination(method, config_text, "Configuration destination")
            break
        except ValueError as exc:
            print(f"  {exc}.")
    if selected_config != state.config_path:
        new_config_path = _wizard_choose_config_destination(selected_config, method)
    while True:
        env_text = _wizard_ask_text("Dotenv file destination", default=str(state.env_path), required=True)
        if env_text.casefold() == "none":
            print("  Setup needs a writable dotenv file and cannot use 'none'.")
            continue
        try:
            selected_env = _wizard_validate_destination(method, env_text, "Dotenv destination")
            break
        except ValueError as exc:
            print(f"  {exc}.")
    if selected_env == Path(state.env_path).expanduser().resolve():
        state.config_path = new_config_path
        state.config_values["DOTENV_FILE"] = str(selected_env)
        return
    _wizard_move_private_settings(state, selected_env)
    state.config_path = new_config_path
    state.config_values["DOTENV_FILE"] = str(selected_env)
    print("  The dotenv destination changed. Review authentication and notification settings. Values in the selected file are kept unless you replace them.")
    _wizard_collect_auth_section(state, method)
    print()
    _wizard_collect_email_section(state)
    print()
    _wizard_collect_webhook_section(state)
    for key, value in state.retained_secrets.items():
        state.secret_updates.setdefault(key, value)


# Prints the current editable setup answers without exposing secrets
def _wizard_print_setup_summary(state: WizardSetupState, method: str) -> None:
    webhook_state = f"enabled ({webhook_provider_display_name(state.config_values.get('WEBHOOK_PROVIDER'))})" if state.enabled_webhooks else "disabled"
    rows = [
        ("Target", state.target),
        ("Persist target", "yes" if state.persist_target else "no"),
        ("Polling interval", _wizard_polling_summary(state)),
        ("Token source", state.auth["source"]),
        ("Authentication status", "complete" if state.auth["complete"] else "incomplete"),
    ]
    if state.auth.get("mount_required"):
        rows.append(("Required action", "run the host-specific Firefox import command shown after saving"))
    if state.auth.get("host_os"):
        rows.append(("Docker host", CONTAINER_FIREFOX_HOSTS[state.auth["host_os"]][0]))
    if state.auth.get("browser"):
        rows.append(("Browser", browser_label(state.auth["browser"])))
    rows.extend([
        ("Email", "enabled" if state.enabled_notifications else "disabled"),
        ("Email notifications", ", ".join(state.enabled_notifications) if state.enabled_notifications else "none"),
        ("Webhook", webhook_state),
        ("Webhook alerts", ", ".join(state.enabled_webhooks) if state.enabled_webhooks else "none"),
        ("Output log", "disabled" if state.config_values.get("DISABLE_LOGGING") else "enabled"),
        ("CSV output", state.config_values.get("CSV_FILE") or "disabled"),
        ("Config destination", state.config_path),
        ("Dotenv destination", state.env_path),
        ("Install method", method),
    ])
    print(colorize('header', "\nSetup summary\n"))
    _wizard_print_summary_rows(rows)


# Opens one selected setup section then returns to the summary
def _wizard_edit_setup_section(state: WizardSetupState, method: str) -> None:
    section = _wizard_ask_choice("Which setup section should be changed?", [("Target", "Change the Spotify profile that is monitored."), ("Polling interval", "Change how often Spotify is checked."), ("Authentication", "Choose cookie or advanced client authentication again."), ("Email notifications", "Change SMTP details and email events."), ("Webhook alerts", "Change Discord or ntfy details and events."), ("Output files", "Change log and CSV output settings."), ("File destinations", "Change the configuration or dotenv output path."), ("Return to summary", "Keep every current answer.")])
    if section == 0:
        print()
        _wizard_collect_target_section(state, state.target)
    elif section == 1:
        print()
        _wizard_collect_polling_section(state)
    elif section == 2:
        _wizard_collect_auth_section(state, method)
    elif section == 3:
        print()
        _wizard_collect_email_section(state)
    elif section == 4:
        print()
        _wizard_collect_webhook_section(state)
    elif section == 5:
        print()
        _wizard_collect_output_section(state)
    elif section == 6:
        print()
        _wizard_collect_destination_section(state, method)


# Reviews editable answers until the user saves or confirms a discard
def _wizard_review_setup(state: WizardSetupState, method: str) -> bool:
    while True:
        state.secret_updates = {**state.retained_secrets, **state.secret_updates}
        _wizard_print_setup_summary(state, method)
        action = _wizard_ask_choice("What would you like to do?", [("Save settings", "Write the displayed settings to the selected files."), ("Review or change settings", "Edit one section without losing the other answers."), ("Discard answers and exit", "Leave the destination files unchanged.")])
        if action == 0:
            return True
        if action == 1:
            _wizard_edit_setup_section(state, method)
            continue
        print()
        if _wizard_ask_yes_no("Discard all entered answers and exit?", default=False):
            return False
        print("  Setup answers retained.")


# Collects the Last.fm profile using the current answer as its default
def _wizard_collect_scrobble_health_profile_section(state: ScrobbleHealthSetupState) -> None:
    state.username = _wizard_ask_text("Last.fm username", default=state.username or LASTFM_USERNAME, required=True)
    state.config_values["LASTFM_USERNAME"] = state.username
    print()


# Collects scrobble health timing and evidence thresholds
def _wizard_collect_scrobble_health_threshold_section(state: ScrobbleHealthSetupState) -> None:
    state.config_values["SCROBBLE_HEALTH_CHECK_INTERVAL"] = _wizard_ask_duration("Comparison interval (seconds or use s/m/h/d)", int(state.config_values.get("SCROBBLE_HEALTH_CHECK_INTERVAL", SCROBBLE_HEALTH_CHECK_INTERVAL)))
    state.config_values["SCROBBLE_HEALTH_DEAD_PERIOD"] = _wizard_ask_duration("Dead period before an alert", int(state.config_values.get("SCROBBLE_HEALTH_DEAD_PERIOD", SCROBBLE_HEALTH_DEAD_PERIOD)))
    print()
    state.config_values["SCROBBLE_HEALTH_MIN_UNMATCHED"] = _wizard_ask_positive_int("Consecutive missing completed plays required for an alert", int(state.config_values.get("SCROBBLE_HEALTH_MIN_UNMATCHED", SCROBBLE_HEALTH_MIN_UNMATCHED)))


# Collects the Last.fm API key plus user-owned Spotify PKCE authorization
def _wizard_collect_scrobble_health_auth_section(state: ScrobbleHealthSetupState, method: str) -> None:
    for key in ("LASTFM_API_KEY", "SPOTIFY_SCROBBLE_REFRESH_TOKEN"):
        state.secret_updates.pop(key, None)
        if key in state.retained_secrets:
            state.secret_updates[key] = state.retained_secrets[key]
    existing_api_key = _wizard_existing_secret("LASTFM_API_KEY", state.env_path, secret_updates=state.secret_updates)
    if not existing_api_key or _wizard_ask_yes_no("Replace the existing Last.fm API key?", default=False):
        print(colorize_links(f"\nCreate or view your Last.fm API account: {LASTFM_API_ACCOUNTS_URL}"))
        print(f"{LASTFM_PRO_NOTICE}.")
        api_key = _wizard_ask_secret("Last.fm API key")
        while not api_key and _wizard_offer_retry("Last.fm API key", "Scrobble health checks stay off until one is set"):
            api_key = _wizard_ask_secret("Last.fm API key")
        if api_key:
            _wizard_queue_secret(state.secret_updates, state.env_path, "LASTFM_API_KEY", api_key)
    try:
        redirect_uri = validate_spotify_scrobble_redirect_uri(str(state.config_values.get("SPOTIFY_SCROBBLE_REDIRECT_URI") or SPOTIFY_SCROBBLE_REDIRECT_URI))
    except SpotifyScrobbleAuthorizationError as exc:
        print(f"\nThe configured Spotify app Redirect URI is invalid: {exc}.")
        print("Update SPOTIFY_SCROBBLE_REDIRECT_URI in the config file then rerun setup.")
        raise SystemExit(1) from None
    print_spotify_scrobble_app_guidance(redirect_uri)
    while True:
        client_id = _wizard_ask_text("Spotify app Client ID", default=str(state.config_values.get("SPOTIFY_SCROBBLE_CLIENT_ID") or SPOTIFY_SCROBBLE_CLIENT_ID), required=True)
        if not client_id:
            break
        try:
            client_id = validate_spotify_scrobble_client_id(client_id)
            break
        except SpotifyScrobbleAuthorizationError as exc:
            print(f"  {exc}.")
            if not _wizard_offer_retry("Spotify app Client ID"):
                client_id = ""
                break
    state.config_values["SPOTIFY_SCROBBLE_CLIENT_ID"] = client_id
    state.config_values["SPOTIFY_SCROBBLE_REDIRECT_URI"] = redirect_uri
    existing_refresh_token = _wizard_existing_secret("SPOTIFY_SCROBBLE_REFRESH_TOKEN", state.env_path, secret_updates=state.secret_updates)
    baseline_client_id = str(state.baseline_values.get("SPOTIFY_SCROBBLE_CLIENT_ID") or "")
    baseline_redirect_uri = str(state.baseline_values.get("SPOTIFY_SCROBBLE_REDIRECT_URI") or "")
    existing_matches_app = bool(client_id) and existing_refresh_token and client_id == baseline_client_id and redirect_uri == baseline_redirect_uri
    authorize_now = True
    if not client_id:
        # Authorization belongs to one Spotify app, so an abandoned Client ID finishes setup incomplete instead of looping
        authorize_now = False
    elif existing_matches_app:
        authorize_now = _wizard_ask_yes_no("Replace the existing Spotify recent-play authorization?", default=False)
    elif not _wizard_ask_yes_no("Authorize Spotify recent-play access now?", default=True):
        authorize_now = False
    if authorize_now:
        while True:
            try:
                token_data = spotify_authorize_scrobble_health(client_id, redirect_uri, input_func=_wizard_input, browser_open_func=webbrowser.open if method in ("manual", "pip") else lambda *args, **kwargs: False)
                _wizard_queue_secret(state.secret_updates, state.env_path, "SPOTIFY_SCROBBLE_REFRESH_TOKEN", token_data["refresh_token"])
                state.auth = {"complete": True, "validated": False, "source": "user-owned Spotify app with PKCE"}
                return
            except (SpotifyScrobbleAuthorizationError, req.RequestException, ValueError) as exc:
                print(f"\nSpotify recent-play authorization did not complete: {sanitize_error_text(exc)}")
            recovery = _wizard_ask_choice("What should setup do?", [("Retry Spotify authorization", "Open a fresh state-protected authorization URL."), ("Finish with incomplete authorization", "Save the app settings then authorize later.")])
            if recovery != 0:
                break
    state.auth = {"complete": bool(existing_matches_app and not authorize_now), "validated": False, "source": "existing user-owned Spotify app authorization" if existing_matches_app and not authorize_now else "Spotify recent-play authorization not completed"}


# Collects email settings and maps their enabled state to scrobble health alerts
def _wizard_collect_scrobble_health_email_section(state: ScrobbleHealthSetupState) -> None:
    _wizard_reset_section(state, WIZARD_EMAIL_CONFIG_KEYS, ("SMTP_PASSWORD",))
    state.enabled_notifications = _wizard_collect_email(state.config_values, state.secret_updates, state.env_path, scrobble_health=True)


# Collects webhook settings and maps their enabled state to scrobble health alerts
def _wizard_collect_scrobble_health_webhook_section(state: ScrobbleHealthSetupState) -> None:
    _wizard_reset_section(state, WIZARD_WEBHOOK_CONFIG_KEYS, ("WEBHOOK_URL", "NTFY_ACCESS_TOKEN"))
    state.enabled_webhooks = _wizard_collect_webhook(state.config_values, state.secret_updates, state.env_path, scrobble_health=True)


# Lets scrobble health setup change output files and recollect dotenv-backed answers
def _wizard_collect_scrobble_health_destination_section(state: ScrobbleHealthSetupState, method: str) -> None:
    new_config_path = state.config_path
    while True:
        config_text = _wizard_ask_text("Configuration file destination", default=str(state.config_path), required=True)
        try:
            selected_config = _wizard_validate_destination(method, config_text, "Configuration destination")
            break
        except ValueError as exc:
            print(f"  {exc}.")
    if selected_config != state.config_path:
        new_config_path = _wizard_choose_config_destination(selected_config, method)
    while True:
        env_text = _wizard_ask_text("Dotenv file destination", default=str(state.env_path), required=True)
        if env_text.casefold() == "none":
            print("  Setup needs a writable dotenv file and cannot use 'none'.")
            continue
        try:
            selected_env = _wizard_validate_destination(method, env_text, "Dotenv destination")
            break
        except ValueError as exc:
            print(f"  {exc}.")
    if selected_env == Path(state.env_path).expanduser().resolve():
        state.config_path = new_config_path
        state.config_values["DOTENV_FILE"] = str(selected_env)
        return
    _wizard_move_private_settings(state, selected_env)
    state.config_path = new_config_path
    state.config_values["DOTENV_FILE"] = str(selected_env)
    print("  The dotenv destination changed. Review authentication and notification settings. Values in the selected file are kept unless you replace them.")
    _wizard_collect_scrobble_health_auth_section(state, method)
    print()
    _wizard_collect_scrobble_health_email_section(state)
    print()
    _wizard_collect_scrobble_health_webhook_section(state)
    for key, value in state.retained_secrets.items():
        state.secret_updates.setdefault(key, value)


# Prints the current editable scrobble health answers without exposing secrets
def _wizard_print_scrobble_health_setup_summary(state: ScrobbleHealthSetupState, method: str) -> None:
    print(colorize('header', "\nSetup summary\n"))
    # The username is not a secret, the scanner conflates it with the hidden answers that share the wizard state
    # codeql[py/clear-text-logging-sensitive-data]
    print(f"  Last.fm user: {state.username}")
    print(f"  Missing-play threshold: {state.config_values['SCROBBLE_HEALTH_MIN_UNMATCHED']}")
    print(f"  Dead period: {_wizard_format_duration(int(state.config_values['SCROBBLE_HEALTH_DEAD_PERIOD']))}")
    print(f"  Comparison interval: {_wizard_format_duration(int(state.config_values['SCROBBLE_HEALTH_CHECK_INTERVAL']))}")
    print(f"  Spotify recent-play app: {state.auth['source']}")
    print(f"  Authentication status: {'complete' if state.auth['complete'] else 'incomplete'}")
    print(f"  Spotify redirect URI: {state.config_values['SPOTIFY_SCROBBLE_REDIRECT_URI']}")
    print(f"  Email scrobble alerts: {'enabled' if state.config_values.get('SCROBBLE_HEALTH_NOTIFICATION') else 'disabled'}")
    print(f"  Email operational error alerts: {'enabled' if state.config_values.get('ERROR_NOTIFICATION') else 'disabled'}")
    print(f"  Webhook scrobble alerts: {'enabled' if state.config_values.get('WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION') else 'disabled'}")
    print(f"  Webhook operational error alerts: {'enabled' if state.config_values.get('WEBHOOK_ERROR_NOTIFICATION') else 'disabled'}")
    print("  Console scrobble alerts: enabled")
    print(f"  Config destination: {state.config_path}")
    print(f"  Dotenv destination: {state.env_path}")
    print(f"  Install method: {method}")


# Opens one selected scrobble health section then returns to the summary
def _wizard_edit_scrobble_health_setup_section(state: ScrobbleHealthSetupState, method: str) -> None:
    section = _wizard_ask_choice("Which setup section should be changed?", [("Last.fm profile", "Change the profile whose scrobbles are checked."), ("Alert thresholds", "Change comparison timing and missing-play evidence."), ("Authentication", "Change the Last.fm API key or Spotify recent-play authorization."), ("Email notifications", "Change SMTP details and scrobble email alerts."), ("Webhook alerts", "Change Discord or ntfy scrobble alerts."), ("File destinations", "Change the configuration or dotenv output path."), ("Return to summary", "Keep every current answer.")])
    if section == 0:
        print()
        _wizard_collect_scrobble_health_profile_section(state)
    elif section == 1:
        print()
        _wizard_collect_scrobble_health_threshold_section(state)
    elif section == 2:
        print()
        _wizard_collect_scrobble_health_auth_section(state, method)
    elif section == 3:
        print()
        _wizard_collect_scrobble_health_email_section(state)
    elif section == 4:
        print()
        _wizard_collect_scrobble_health_webhook_section(state)
    elif section == 5:
        print()
        _wizard_collect_scrobble_health_destination_section(state, method)


# Reviews editable scrobble health answers until the user saves or confirms a discard
def _wizard_review_scrobble_health_setup(state: ScrobbleHealthSetupState, method: str) -> bool:
    while True:
        state.secret_updates = {**state.retained_secrets, **state.secret_updates}
        _wizard_print_scrobble_health_setup_summary(state, method)
        action = _wizard_ask_choice("What would you like to do?", [("Save settings", "Write the displayed settings to the selected files."), ("Review or change settings", "Edit one section without losing the other answers."), ("Discard answers and exit", "Leave the destination files unchanged.")])
        if action == 0:
            return True
        if action == 1:
            _wizard_edit_scrobble_health_setup_section(state, method)
            continue
        print()
        if _wizard_ask_yes_no("Discard all entered answers and exit?", default=False):
            return False
        print("  Setup answers retained.")


# Starts monitoring with a Windows-safe child process or a POSIX process replacement
def _wizard_launch_monitor(arguments: Sequence[str]) -> int:
    command = [str(argument) for argument in arguments]
    if platform.system() == "Windows":
        try:
            return subprocess.run(command, check=False).returncode
        except KeyboardInterrupt:
            return 0
    os.execv(command[0], command)
    return 0


# Prints a short no-argument welcome and optionally launches guided setup
def print_welcome_screen() -> None:
    method = _wizard_install_method()
    prefix = _wizard_cmd_prefix(method)
    interactive = sys.stdin.isatty()
    print("For <spotify_target>, use a complete Spotify profile URL, spotify:user URI or user ID.\n")
    _wizard_print_command("Quickest start (already configured):", f"{prefix} <spotify_target>")
    setup_suffix = "   (or just answer Y below)" if interactive else ""
    _wizard_print_command("Easiest start (guided setup wizard):", f"{prefix} --setup", setup_suffix)
    _wizard_print_command("Check setup before monitoring:", f"{prefix} --doctor <spotify_target>")
    print(f"Full options: {colorize('section', prefix + ' --help')}")
    print(f"\nGuide:        {colorize('link', QUICK_START_GUIDE_URL)}\n")
    if not interactive:
        return
    try:
        start_setup = _wizard_ask_yes_no("Run the guided setup wizard now?", default=True)
    except (EOFError, KeyboardInterrupt):
        # This prompt sits outside the wizard, which reports what happened to the destination files
        print(colorize("warning", "Setup cancelled."))
        raise SystemExit(1) from None
    if start_setup:
        print()
        run_setup_wizard()


# Runs the interactive Phase 4 wizard and persists confirmed settings through safe writers
def run_setup_wizard(initial_target: Optional[str] = None, config_file=None, env_file=None) -> None:
    if not sys.stdin.isatty():
        print("The setup wizard needs an interactive terminal (TTY).")
        print("Run --setup from an interactive shell or use --generate-config and edit the files manually.")
        print(colorize_links(f"Guide: {QUICK_START_GUIDE_URL}"))
        raise SystemExit(1)
    method = _wizard_install_method()
    try:
        config_path, env_path = _wizard_destinations(config_file, env_file, method=method)
    except ValueError as exc:
        print_recovery_error(context="setup.destination", detail=str(exc))
        raise SystemExit(1) from None
    print(colorize('header', "Setup Wizard\n"))
    print("This asks a few questions and writes a ready-to-run configuration.")
    _wizard_print_default_guidance()
    print("Secrets go to the dotenv file. Non-secret settings go to the config file.")
    print("Cookie mode is recommended. Client mode is advanced.\n")
    print("The target must share listening activity with the monitoring account. Setup checks this after authentication is saved.")
    print("Following is needed only when the target shares with all followers. Setup offers it when the target is not visible.")
    print(colorize_links(f"Sharing and following guide: {FOLLOWING_GUIDE_URL}\n"))
    _wizard_print_setup_destinations(method, config_path, env_path)
    try:
        config_path = _wizard_choose_config_destination(config_path, method)
        baseline_values = dict(globals())
        saved_settings = _wizard_seed_saved_settings(baseline_values, config_path)
        env_path = _wizard_saved_env_destination(saved_settings, env_file, env_path, method)
        if env_path == config_path.resolve():
            raise ValueError("Configuration and dotenv destinations must be different files. Pass --env-file with another path.")
        initial_auth = {"complete": False, "validated": False, "browser": None, "source": "not configured", "mount_required": False, "host_os": None}
        config_values = dict(baseline_values)
        config_values["DOTENV_FILE"] = str(env_path)
        state = WizardSetupState(config_path, env_path, baseline_values, config_values, {}, str(baseline_values.get("TARGET_USER_URI_ID") or ""), True, initial_auth, [], [])
        _wizard_collect_target_section(state, initial_target)
        print()
        _wizard_collect_polling_section(state)
        _wizard_collect_auth_section(state, method)
        print()
        _wizard_collect_email_section(state)
        print()
        _wizard_collect_webhook_section(state)
        print()
        _wizard_collect_output_section(state)
        if not _wizard_review_setup(state, method):
            print("\n" + colorize("warning", "Setup cancelled. Destination files were not changed."))
            raise SystemExit(1)
    except (OSError, UnicodeError, ValueError) as exc:
        print_recovery_error(exc, "config_invalid")
        print("Correct the selected file or pass --env-file with a writable destination.")
        raise SystemExit(1) from None
    except (EOFError, KeyboardInterrupt):
        print(colorize("warning", "Setup cancelled. Destination files were not changed."))
        raise SystemExit(1) from None
    config_path = state.config_path
    env_path = state.env_path
    target = state.target
    persist_target = state.persist_target
    config_values = state.config_values
    secret_updates = state.secret_updates
    auth = state.auth
    config_content = generate_config_with_current_values(config_values)
    try:
        preserved_dotenv = preserve_inline_config_secrets(config_path, env_path)
        write_status = write_config_file(config_path, config_content, redact_secrets=True)
    except Exception:
        print(f"Setup could not write configuration file '{config_path}'. The original configuration was kept. Any preserved credentials remain in the selected dotenv file.")
        raise SystemExit(1) from None
    dotenv_status = preserved_dotenv
    # A dotenv with nothing in it is noise beside the config, so an empty one is never created
    if secret_updates:
        try:
            dotenv_status = update_dotenv_file(env_path, secret_updates)
        except Exception:
            print(f"Configuration was saved but dotenv destination '{env_path}' could not be updated.")
            print("Setup remains incomplete.")
            raise SystemExit(1) from None
    doctor_failed = False
    doctor_ran = False
    checks_skipped = False
    # The import writes the cookie itself, so it runs before the file summary and the summary can list its dotenv
    if auth.get("browser") and method not in ("docker", "compose"):
        print(colorize('header', "\nBrowser cookie import\n"))
        try:
            auth = _wizard_finish_browser_import(auth, env_path, config_path, target, target if persist_target else "", method)
        except (EOFError, KeyboardInterrupt):
            # The config is already written, so an interrupt here leaves authentication to the printed commands
            checks_skipped = True
        if auth["complete"]:
            dotenv_status = {"path": str(env_path)}
    _wizard_print_saved_files(write_status, dotenv_status)
    if checks_skipped:
        print("\n" + colorize("warning", "Setup is saved. Use the commands below when ready."))
    try:
        if auth["complete"] and not checks_skipped:
            if _wizard_load_effective_setup(config_path, env_path):
                sharing_status = _wizard_check_target_sharing(target)
                if sharing_status == "other_backend" and _wizard_offer_backend_switch(state):
                    sharing_status = "backend_switched"
                if sharing_status in ("already_followed", "followed", "visible", "backend_switched"):
                    auth["validated"] = True
            else:
                print(colorize('header', "\nListening activity check\n"))
                print("Listening activity could not be checked because the saved setup could not be loaded.")
        # A container Firefox import still has to run on the host, so doctor would only report the missing login
        doctor_offered = bool(target) and not checks_skipped and not (auth.get("browser") and method in ("docker", "compose"))
        if doctor_offered:
            print()
        if doctor_offered and _wizard_ask_yes_no("Run doctor now? It writes no files and offers real delivery tests only with separate approval.", default=True):
            doctor_ran = True
            if _wizard_load_effective_setup(config_path, env_path):
                doctor_failed = run_doctor(target, str(config_path), str(env_path) if env_path.is_file() else None) != 0
                auth["validated"] = not doctor_failed
            else:
                doctor_failed = True
    except (EOFError, KeyboardInterrupt):
        # The files are already written, so an interrupt here only skips the optional checks
        print(colorize("warning", "Setup is saved. Use the commands below when ready."))
    host_os = auth.get("host_os")
    # A dotenv that was never written does not exist, so the commands that only read it leave it out unless a later step still has to write it
    saved_env = env_path if env_path.is_file() or not auth["complete"] else None
    doctor_target = None if persist_target else target
    doctor_command = _wizard_action_command(method, "--doctor", config_path, saved_env, doctor_target, host_os=host_os)
    monitor_target = None if persist_target else target
    monitor_command = _wizard_action_command(method, "", config_path, saved_env, monitor_target, host_os=host_os)
    print(colorize('header', "\nNext steps\n"))
    if not auth["complete"]:
        print("Setup was saved. Authentication still needs to be completed.\n")
        if config_values["TOKEN_SOURCE"] == "cookie" and method in ("docker", "compose") and auth.get("browser") and host_os:
            host_label = CONTAINER_FIREFOX_HOSTS[host_os][0]
            print(colorize_links(f"Before import, open {SPOTIFY_WEB_LOGIN_URL} in Firefox on the host and sign in to the Spotify account used for monitoring.\n"))
            _wizard_print_command(f"Import Spotify login from Firefox on {host_label}:", _wizard_firefox_import_cmd(method, env_path, host_os=host_os, config_path=config_path, target=doctor_target))
            _wizard_print_command("If Firefox import is unavailable, enter sp_dc privately:", _wizard_set_sp_dc_cmd(method, env_path, host_os=host_os, config_path=config_path))
        elif config_values["TOKEN_SOURCE"] == "cookie" and method in ("docker", "compose"):
            _wizard_print_command("Enter sp_dc privately:", _wizard_set_sp_dc_cmd(method, env_path, config_path=config_path))
            print("Run setup again to select a host-specific Firefox import command.\n")
        elif config_values["TOKEN_SOURCE"] == "cookie":
            chosen_browser = auth.get("browser") or "firefox"
            chosen_label = browser_label(chosen_browser)
            recommended = " (recommended locally)" if chosen_browser == "firefox" else ""
            _wizard_print_command(f"Import Spotify login from {chosen_label}{recommended}:", _wizard_firefox_import_cmd(method, env_path, browser=chosen_browser))
            _wizard_print_command("Or enter sp_dc privately:", _wizard_set_sp_dc_cmd(method, env_path, config_path=config_path))
        else:
            print("Complete advanced client authentication before running Doctor.")
            print(colorize_links(f"Client guide: {CLIENT_GUIDE_URL}\n"))
        if config_values["TOKEN_SOURCE"] == "cookie":
            cookie_guide_url = CONTAINER_FIREFOX_GUIDE_URL if method in ("docker", "compose") else COOKIE_GUIDE_URL
            print(f"Cookie guide: {cookie_guide_url}\n")
        _wizard_print_command("After authentication succeeds, verify authentication and the target:", doctor_command)
    else:
        _wizard_print_command("Check setup again:", doctor_command)
    start_label = "After Doctor passes, start monitoring:" if not auth["complete"] or doctor_failed else "Start monitoring:"
    compose_uses_default_files = method == "compose" and _wizard_container_path(config_path) == f"/data/{DEFAULT_CONFIG_FILENAME}" and _wizard_container_path(env_path) == "/data/.env"
    if method == "compose" and persist_target and compose_uses_default_files:
        _wizard_print_command(start_label, "docker compose up --no-log-prefix")
    else:
        # A compose run without a persisted target cannot use the short command, so the label explains the direct one
        direct_label = "docker compose up --no-log-prefix requires a persisted target. Use this direct command instead:" if method == "compose" and not persist_target else start_label
        _wizard_print_command(direct_label, monitor_command)
    print(f"Guide: {colorize('link', QUICK_START_GUIDE_URL)}\n")
    local_ready = method in ("manual", "pip") and auth["complete"] and not doctor_failed and (auth["validated"] or doctor_ran)
    try:
        start_monitoring = bool(local_ready and _wizard_ask_yes_no("Start monitoring now? Monitoring will continue until Ctrl+C.", default=True))
    except (EOFError, KeyboardInterrupt):
        # The files are already written, so an interrupt here only skips the optional launch
        print(colorize("warning", "Setup is saved. Start monitoring with the command above when ready."))
        raise SystemExit(0) from None
    if start_monitoring:
        exec_args = _wizard_local_command_args(method, exact=True)
        if not persist_target:
            exec_args.append(target)
        exec_args.extend(("--config-file", str(config_path)))
        if saved_env is not None:
            exec_args.extend(("--env-file", str(saved_env)))
        sys.stdout.flush()
        raise SystemExit(_wizard_launch_monitor(exec_args))
    elif method in ("manual", "pip") and auth["complete"] and not auth["validated"]:
        print("Monitoring was not offered because authentication has not been validated. Run the doctor command first.")
    if doctor_failed:
        print("Setup was saved but is not ready. Fix the doctor failures then rerun the doctor command.")
    raise SystemExit(0)


# Runs a focused setup wizard for Spotify-to-Last.fm scrobble health monitoring
def run_scrobble_health_setup_wizard(config_file=None, env_file=None) -> None:
    if not sys.stdin.isatty():
        print("The scrobble health setup wizard needs an interactive terminal (TTY).")
        print("Run --setup-scrobble-health from an interactive shell or use --generate-config and edit the files manually.")
        print(colorize_links(f"Guide: {QUICK_START_GUIDE_URL}"))
        raise SystemExit(1)
    method = _wizard_install_method()
    try:
        config_path, env_path = _wizard_destinations(config_file, env_file, method=method, default_config_filename=SCROBBLE_HEALTH_CONFIG_FILENAME, default_env_filename=SCROBBLE_HEALTH_DOTENV_FILENAME)
    except ValueError as exc:
        print_recovery_error(context="setup.destination", detail=str(exc))
        raise SystemExit(1) from None
    print("Spotify-to-Last.fm Scrobble Health Setup\n")
    print("This mode compares completed plays from your Spotify account with your public Last.fm recent tracks.")
    _wizard_print_default_guidance()
    print("Five consecutive missing plays and a 20 minute dead period are the default alert threshold.")
    print("Secrets go to the dotenv file. Non-secret settings go to the config file.\n")
    _wizard_print_setup_destinations(method, config_path, env_path)
    try:
        config_path = _wizard_choose_config_destination(config_path, method)
        baseline_values = dict(globals())
        saved_settings = _wizard_seed_saved_settings(baseline_values, config_path)
        env_path = _wizard_saved_env_destination(saved_settings, env_file, env_path, method)
        if env_path == config_path.resolve():
            raise ValueError("Configuration and dotenv destinations must be different files. Pass --env-file with another path.")
        config_values = dict(baseline_values)
        config_values.update({
            "MONITOR_MODE": "scrobble_health",
            "TOKEN_SOURCE": "cookie",
            "TARGET_USER_URI_ID": "",
            "DOTENV_FILE": str(env_path),
            "SCROBBLE_HEALTH_NOTIFICATION": True,
            "WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION": True,
        })
        initial_auth = {"complete": False, "validated": False, "source": "not configured"}
        state = ScrobbleHealthSetupState(config_path, env_path, baseline_values, config_values, {}, str(baseline_values.get("LASTFM_USERNAME") or ""), initial_auth, [], [])
        _wizard_collect_scrobble_health_profile_section(state)
        _wizard_collect_scrobble_health_threshold_section(state)
        _wizard_collect_scrobble_health_auth_section(state, method)
        print()
        _wizard_collect_scrobble_health_email_section(state)
        print()
        _wizard_collect_scrobble_health_webhook_section(state)
        if not _wizard_review_scrobble_health_setup(state, method):
            print("\n" + colorize("warning", "Setup cancelled. Destination files were not changed."))
            raise SystemExit(1)
    except (OSError, UnicodeError, ValueError) as exc:
        print_recovery_error(exc, "config_invalid")
        print("Correct the selected file or pass --env-file with a writable destination.")
        raise SystemExit(1) from None
    except (EOFError, KeyboardInterrupt):
        print(colorize("warning", "Setup cancelled. Destination files were not changed."))
        raise SystemExit(1) from None
    config_path = state.config_path
    env_path = state.env_path
    config_values = state.config_values
    secret_updates = state.secret_updates
    username = state.username
    auth = state.auth
    config_content = generate_config_with_current_values(config_values)
    try:
        preserved_dotenv = preserve_inline_config_secrets(config_path, env_path)
        write_status = write_config_file(config_path, config_content, redact_secrets=True)
    except Exception:
        print(f"Setup could not write configuration file '{config_path}'. The original configuration was kept. Any preserved credentials remain in the selected dotenv file.")
        raise SystemExit(1) from None
    dotenv_status = preserved_dotenv
    # A dotenv with nothing in it is noise beside the config, so an empty one is never created
    if secret_updates:
        try:
            dotenv_status = update_dotenv_file(env_path, secret_updates)
        except Exception:
            print(f"Configuration was saved but dotenv destination '{env_path}' could not be updated.")
            print("Setup remains incomplete.")
            raise SystemExit(1) from None
    _wizard_print_saved_files(write_status, dotenv_status)
    doctor_failed = False
    doctor_ran = False
    print()
    try:
        if auth["complete"] and _wizard_ask_yes_no("Run scrobble health Doctor now? It may update a rotated Spotify refresh token and offers real delivery tests only with separate approval.", default=True):
            doctor_ran = True
            if _wizard_load_effective_setup(config_path, env_path):
                doctor_failed = run_scrobble_health_doctor(username, str(config_path), str(env_path) if env_path.is_file() else None) != 0
            else:
                doctor_failed = True
    except (EOFError, KeyboardInterrupt):
        # The files are already written, so an interrupt here only skips the optional check
        print(colorize("warning", "Setup is saved. Use the commands below when ready."))
    authorize_command = _wizard_action_command(method, "--authorize-scrobble-health", config_path, env_path)
    # A dotenv that was never written does not exist, so the commands that only read it leave it out unless a later step still has to write it
    saved_env = env_path if env_path.is_file() or not auth["complete"] else None
    doctor_command = _wizard_action_command(method, "--monitor-mode scrobble_health --doctor", config_path, saved_env)
    monitor_command = _wizard_action_command(method, "--monitor-mode scrobble_health", config_path, saved_env)
    print(colorize('header', "\nNext steps\n"))
    if not auth["complete"]:
        print("Setup was saved. Spotify recent-play authorization still needs to be completed.\n")
        _wizard_print_command("Authorize the user-owned Spotify app:", authorize_command)
        print(colorize_links(f"Authorization guide: {SCROBBLE_AUTH_GUIDE_URL}\n"))
        _wizard_print_command("After authentication succeeds, verify scrobble health setup:", doctor_command)
    else:
        _wizard_print_command("Check scrobble health setup again:", doctor_command)
    start_label = "After Doctor passes, start scrobble health monitoring:" if not auth["complete"] or doctor_failed or not doctor_ran else "Start scrobble health monitoring:"
    compose_uses_default_files = method == "compose" and _wizard_container_path(config_path) == f"/data/{SCROBBLE_HEALTH_CONFIG_FILENAME}" and _wizard_container_path(env_path) == f"/data/{SCROBBLE_HEALTH_DOTENV_FILENAME}"
    if method == "compose" and compose_uses_default_files:
        _wizard_print_command(start_label, "docker compose up --no-log-prefix")
    else:
        _wizard_print_command(start_label, monitor_command)
    print(f"Guide: {colorize('link', SCROBBLE_AUTH_GUIDE_URL)}\n")
    local_ready = method in ("manual", "pip") and auth["complete"] and doctor_ran and not doctor_failed
    try:
        start_monitoring = bool(local_ready and _wizard_ask_yes_no("Start scrobble health monitoring now? Monitoring will continue until Ctrl+C.", default=True))
    except (EOFError, KeyboardInterrupt):
        # The files are already written, so an interrupt here only skips the optional launch
        print(colorize("warning", "Setup is saved. Start monitoring with the command above when ready."))
        raise SystemExit(0) from None
    if start_monitoring:
        exec_args = _wizard_local_command_args(method, exact=True)
        exec_args.extend(("--monitor-mode", "scrobble_health", "--config-file", str(config_path)))
        if saved_env is not None:
            exec_args.extend(("--env-file", str(saved_env)))
        sys.stdout.flush()
        raise SystemExit(_wizard_launch_monitor(exec_args))
    if method in ("manual", "pip") and auth["complete"] and not doctor_ran:
        print("Monitoring was not offered because scrobble health Doctor has not passed. Run the Doctor command first.")
    if doctor_failed:
        print("Setup was saved but is not ready. Fix the Doctor failures then rerun the Doctor command.")
    raise SystemExit(0)


# Monitors music activity of the specified Spotify friend's user URI ID
def spotify_monitor_friend_uri(user_uri_id, tracks, csv_file_name):
    global SP_CACHED_ACCESS_TOKEN
    sp_active_ts_start = 0
    sp_active_ts_stop = 0
    sp_active_ts_start_old = 0
    user_not_found = False
    listened_songs = 0
    listened_songs_old = 0
    looped_songs = 0
    looped_songs_old = 0
    skipped_songs = 0
    skipped_songs_old = 0
    sp_artist_old = ""
    sp_track_old = ""
    song_on_loop = 0
    recent_songs_session = []
    sp_accessToken = ""
    live_activity_seen_at = 0
    live_timing = LivePlaybackTiming()
    # Previous sample, the sample held back while the play that a proven restart began is reported first, and that restart moment
    live_last_sample = None
    live_replay = None
    live_restart_ts = None
    # Whether the last playback command left the local Spotify client paused, so inactivity does not pause it a second time
    local_playback_paused = False
    # Check time of the last response listing the target, when a confirmed absence began and whether its long-absence advice was printed
    visible_last_at = 0
    invisible_since = 0
    absence_advice_shown = False
    # Other friends in the last response listing the target, and whether the current absence was held as a feed glitch
    friends_seen_with_target: set[str] = set()
    glitch_hold_noticed = False
    # Length and count of confirmed absences during the open session
    invisible_seconds = 0
    invisible_periods = 0
    check_interval = activity_check_interval()
    recovery_hint_tracker = RecoveryHintTracker()
    outage = OutageReporter()

    # [NN] counts minutes from the "Friend is Active..." line, on the same clock as the printed times, rather than from the first song's start
    compact_view_started_at = time.time()
    metadata_outage = OutageReporter()

    # Prints the current song as one compact view line
    def print_compact_view_song():
        now = time.time()
        # A system clock set back must not print a negative count
        minutes = int(max(0.0, now - compact_view_started_at) // 60)
        print_compact_view_line(compact_view_song_text(minutes, sp_track, sp_artist, sp_album, sp_playlist if is_playlist else "", playlist_suffix), now)

    try:
        if csv_file_name:
            init_csv_file(csv_file_name)
    except Exception as e:
        print_recovery_error(e, "file_write", detail=f"CSV destination '{csv_file_name}' could not be initialized: {e}")

    email_sent = False
    webhook_sent = False
    # The error alert is tracked apart from the event alerts, once per channel and per outage
    error_alert = ErrorAlertState()
    # The display name last seen, so a check that fails before the next successful lookup still names the target
    sp_username = ""

    mark_monitoring_started()
    out = f"Monitoring user {user_uri_id}"
    print(out)
    # print("─" * len(out))
    print("─" * HORIZONTAL_LINE)

    tracks_upper = {t.upper() for t in tracks}

    # Start loop
    while True:
        retry_pending_activity_notifications()
        debug_print("Loop tick", token_source=TOKEN_SOURCE, check_interval=activity_check_interval(), error_interval=activity_error_interval())

        # Sometimes Spotify network functions halt even though we specified the timeout
        # To overcome this we use alarm signal functionality to kill it inevitably, not available on Windows
        alarm_state = _start_timeout_alarm(ALARM_TIMEOUT)
        try:
            if TOKEN_SOURCE == "client":
                sp_accessToken = spotify_get_access_token_from_client_auto(DEVICE_ID, SYSTEM_ID, USER_URI_ID, REFRESH_TOKEN)
            else:
                sp_accessToken = spotify_get_access_token_from_sp_dc(SP_DC_COOKIE)

            sp_friends = spotify_get_friends_json(sp_accessToken)
            sp_found, sp_data = spotify_get_friend_info(sp_friends, user_uri_id)
            recovery_hint_tracker.reset()
            outage_lasted = outage.recovered()
            if outage_lasted is not None:
                print_outage_recovery(AlertTarget(user_uri_id, sp_username), outage_lasted, error_alert)
            debug_print("Friend lookup", found=sp_found)
            email_sent = False
            webhook_sent = False
            error_alert.reset()
            _restore_timeout_alarm(alarm_state)
        except Exception as e:
            _restore_timeout_alarm(alarm_state)

            # A watchdog timeout is a failed check like any other, so it shares the outage report and the alert state
            # instead of printing its own block on every retry while never earning an alert
            timed_out = isinstance(e, TimeoutException)
            if timed_out:
                e = TimeoutException(f"Spotify request timed out after {display_time(ALARM_TIMEOUT)}")
            retry_seconds = ALARM_RETRY if timed_out else activity_error_interval()

            debug_print("Main monitor loop", outcome="failed", error=f"{type(e).__name__}: {e}")

            failure_context = "runtime" if timed_out else ("client_auth" if TOKEN_SOURCE == "client" else "cookie_auth")
            advice = classify_recovery_error(e, failure_context)

            # A failure that has not changed is left to the liveness cadence rather than repeated every check
            outage_outcome = outage.failed(advice)
            if outage_outcome == "full":
                print_recovery_error(e, failure_context, retry_note=f"retrying in {display_time(retry_seconds)}", tracker=recovery_hint_tracker)
            elif outage_outcome == "changed":
                print_outage_change(AlertTarget(user_uri_id, sp_username), advice)
            elif outage_outcome == "reminder":
                print_outage_liveness(AlertTarget(user_uri_id, sp_username), advice, outage.since, outage.failures, close=False)

            if advice.code in ("auth.cookie_invalid", "auth.client_invalid", "auth.rejected"):
                SP_CACHED_ACCESS_TOKEN = None

            delivery_reported = send_failure_alert(advice, AlertTarget(user_uri_id, sp_username), retry_seconds, outage, error_alert)

            # A retry can reach the screen on a check the outage reporter keeps quiet, and a delivery line
            # with nothing under it reads as a run that stopped there. The reminder closes last so the lines it
            # carries stay inside the report rather than landing under the separator that ended it
            if outage_outcome == "reminder":
                print_cur_ts("Liveness check, timestamp:\t")
            elif outage_outcome in ("full", "changed") or delivery_reported:
                print_cur_ts("Timestamp:\t\t\t")
            debug_print("Retry wait", due_in=display_time(retry_seconds), reason="a Spotify request timed out" if timed_out else "waiting the error interval after a failed check")
            time.sleep(retry_seconds)
            continue

        playlist_m_body = ""
        playlist_m_body_html = ""
        played_for_m_body = ""
        played_for_m_body_html = ""
        is_playlist = False
        sp_playlist_owner = ""
        sp_playlist_image_url = ""
        sp_album_image_url = ""
        playlist_suffix = ""

        # User is found in the Spotify's friend list just after starting the tool
        if sp_found:
            user_not_found = False
            visible_last_at = int(time.time())
            friends_seen_with_target = activity_friend_ids(sp_friends) - {user_uri_id}

            sp_track_uri = sp_data["sp_track_uri"]
            sp_track_uri_id = sp_data["sp_track_uri_id"]
            sp_playlist_uri = sp_data["sp_playlist_uri"]

            try:
                sp_track_data = spotify_get_track_info(sp_accessToken, sp_track_uri)
                spotify_complete_live_activity(sp_data, sp_accessToken, sp_track_data)
                sp_album_image_url = sp_track_data.get("sp_album_image_url", "")
                debug_print("Album image", url=sp_album_image_url)
                is_playlist = 'spotify:playlist:' in sp_playlist_uri
                if is_playlist:
                    sp_playlist_owner, sp_playlist_image_url = spotify_get_playlist_owner_and_image(sp_accessToken, sp_playlist_uri)
                    playlist_suffix = SPOTIFY_SUFFIX if sp_playlist_owner == "Spotify" else ""

            except Exception as e:
                print_recovery_error(e, "metadata", retry_note=f"retrying in {display_time(activity_error_interval())}", tracker=recovery_hint_tracker)
                print_cur_ts("Timestamp:\t\t\t")
                time.sleep(activity_error_interval())
                continue

            sp_username = sp_data["sp_username"]

            sp_artist = sp_data["sp_artist"]
            if not sp_artist:
                sp_artist = sp_track_data["sp_artist_name"]

            sp_track = sp_data["sp_track"]
            if not sp_track:
                sp_track = sp_track_data["sp_track_name"]

            sp_playlist = sp_data["sp_playlist"]

            sp_album = sp_data["sp_album"]
            if not sp_album:
                sp_album = sp_track_data["sp_album_name"]

            sp_ts = sp_data["sp_ts"]
            cur_ts = int(time.time())
            live_activity = "sp_is_playing" in sp_data
            activity_label = "Track" if sp_data.get("sp_is_playing") else "Last played"
            activity_tabs = "\t\t\t\t" if activity_label == "Track" else "\t\t\t"
            live_activity_seen_at = cur_ts if sp_data.get("sp_is_playing") else 0
            if live_activity:
                live_timing.observe(cur_ts, sp_data["sp_is_playing"], check_interval * 2, sp_ts)

            sp_track_duration = sp_track_data["sp_track_duration"]
            sp_track_url = sp_track_data["sp_track_url"]
            sp_artist_url = sp_track_data["sp_artist_url"]
            sp_album_url = sp_track_data["sp_album_url"]

            sp_playlist_url = ""
            if is_playlist:
                sp_playlist_url = spotify_convert_uri_to_url(sp_playlist_uri)
                playlist_m_body = f"\nPlaylist: {sp_playlist}{playlist_suffix}"
                playlist_m_body_html = f"<br>Playlist: <a href=\"{escape_html_attr(sp_playlist_url)}\">{escape(sp_playlist)}{playlist_suffix}</a>"

            print(f"Username:\t\t\t{sp_username}")
            print(f"User URI ID:\t\t\t{sp_data['sp_uri']}")
            print(f"\n{activity_label}:{activity_tabs}{sp_artist} - {sp_track}")
            print(f"Duration:\t\t\t{display_time(sp_track_duration)}\n")
            if is_playlist:
                print(f"Playlist:\t\t\t{sp_playlist}{playlist_suffix}")

            print(f"Album:\t\t\t\t{sp_album}")

            context_m_body = ""
            context_m_body_html = ""

            if 'spotify:album:' in sp_playlist_uri and sp_playlist != sp_album:
                print(f"\nContext (Album):\t\t{sp_playlist}")
                context_m_body += f"\nContext (Album): {sp_playlist}"
                context_m_body_html += f"<br>Context (Album): <a href=\"{escape_html_attr(spotify_convert_uri_to_url(sp_playlist_uri))}\">{escape(sp_playlist)}</a>"

            if 'spotify:artist:' in sp_playlist_uri:
                print(f"\nContext (Artist):\t\t{sp_playlist}")
                context_m_body += f"\nContext (Artist): {sp_playlist}"
                context_m_body_html += f"<br>Context (Artist): <a href=\"{escape_html_attr(spotify_convert_uri_to_url(sp_playlist_uri))}\">{escape(sp_playlist)}</a>"

            print(f"\nTrack URL:\t\t\t{sp_track_url}")
            if is_playlist:
                print(f"Playlist URL:\t\t\t{sp_playlist_url}")
            print(f"Album URL:\t\t\t{sp_album_url}")

            if 'spotify:album:' in sp_playlist_uri and sp_playlist != sp_album:
                print(f"Context (Album) URL:\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")

            if 'spotify:artist:' in sp_playlist_uri:
                print(f"Context (Artist) URL:\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")

            apple_search_url, genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url = get_apple_genius_search_urls(str(sp_artist), str(sp_track))

            music_urls_output = format_music_urls_console(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
            if music_urls_output:
                print(music_urls_output)
            lyrics_output = format_lyrics_urls_console(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
            if lyrics_output:
                print(lyrics_output)

            if not is_playlist:
                sp_playlist = ""

            print(f"\nLast activity:\t\t\t{get_date_from_ts(sp_ts)} ({calculate_timespan(int(time.time()), sp_ts)} ago)")

            # A live session requires observed playback while the legacy feed supplies completed tracks
            initially_active = bool(sp_data["sp_is_playing"]) if live_activity else cur_ts - sp_ts <= activity_inactivity_check()
            # Moment the current track is known to have started, used for session spans and the recent-track list
            activity_ts = sp_ts
            if initially_active:
                if live_activity:
                    live_timing.start_track(cur_ts, False, new_session=True, source_ts=sp_ts, duration=sp_track_duration, max_gap=check_interval * 2)
                    sp_active_ts_start = int(live_timing.session_started_at)
                    activity_ts = int(live_timing.track_started_at)
                else:
                    sp_active_ts_start = sp_ts - sp_track_duration
                sp_active_ts_stop = 0
                listened_songs = 1
                song_on_loop = 1
                recent_songs_session = [{'artist': sp_artist, 'track': sp_track, 'timestamp': activity_ts, 'skipped': False}]
                print("\n*** Friend is currently ACTIVE !")

                if FLAG_FILE:
                    flag_file_create()

                if sp_track.upper() in tracks_upper or sp_playlist.upper() in tracks_upper or sp_album.upper() in tracks_upper:
                    print("*** Track/playlist/album matched with the list!")

                try:
                    if csv_file_name:
                        write_csv_entry(csv_file_name, datetime.fromtimestamp(int(cur_ts)), sp_artist, sp_track, sp_playlist, sp_album, datetime.fromtimestamp(int(sp_ts)))
                except Exception as e:
                    print_recovery_error(e, "file_write", detail=f"CSV destination '{csv_file_name}' could not be written: {e}")

                if ACTIVE_NOTIFICATION or webhook_event_enabled("active"):
                    music_urls_text = format_music_urls_email_text(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
                    music_urls_html = format_music_urls_email_html(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url, sp_artist, sp_track)
                    lyrics_urls_text = format_lyrics_urls_email_text(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
                    lyrics_urls_html = format_lyrics_urls_email_html(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, sp_artist, sp_track)
                    music_section_text = f"\n\n{music_urls_text}" if music_urls_text else ""
                    music_section_html = f"<br><br>{music_urls_html}" if music_urls_html else ""
                    lyrics_section_text = f"\n\n{lyrics_urls_text}" if lyrics_urls_text else ""
                    lyrics_section_html = f"<br><br>{lyrics_urls_html}" if lyrics_urls_html else ""
                    m_subject = f"Spotify user {sp_username} is active: '{sp_artist} - {sp_track}'"
                    m_subject_short = f"{sp_username} is now active"
                    m_body = f"{activity_label}: {sp_artist} - {sp_track}\nDuration: {display_time(sp_track_duration)}{playlist_m_body}\nAlbum: {sp_album}{context_m_body}{music_section_text}{lyrics_section_text}\n\nLast activity: {get_date_from_ts(sp_ts)}{get_cur_ts(nl_ch + 'Timestamp: ')}"
                    m_body_html = f"<html><head></head><body>{escape(activity_label)}: <b><a href=\"{escape_html_attr(sp_artist_url)}\">{escape(sp_artist)}</a> - <a href=\"{escape_html_attr(sp_track_url)}\">{escape(sp_track)}</a></b><br>Duration: {display_time(sp_track_duration)}{playlist_m_body_html}<br>Album: <a href=\"{escape_html_attr(sp_album_url)}\">{escape(sp_album)}</a>{context_m_body_html}{music_section_html}{lyrics_section_html}<br><br>Last activity: <b>{get_date_from_ts(sp_ts)}</b>{get_cur_ts('<br>Timestamp: ')}</body></html>"
                    m_body_short = build_short_ntfy_body(sp_track, sp_artist, sp_album, sp_playlist if is_playlist else "", playlist_suffix)
                    send_notification_channels("active", m_subject, m_body, m_body_html, ACTIVE_NOTIFICATION, image_url=sp_playlist_image_url or sp_album_image_url, subject_short=m_subject_short, body_short=m_body_short)

                if TRACK_SONGS and sp_track_uri_id:
                    if platform.system() == 'Darwin':       # macOS
                        spotify_macos_play_song(sp_track_uri_id)
                    elif platform.system() == 'Windows':    # Windows
                        spotify_win_play_song(sp_track_uri_id)
                    else:                                   # Linux variants
                        spotify_linux_play_song(sp_track_uri_id)

            # Friend is currently offline (does not play music)
            else:
                sp_active_ts_stop = sp_ts
                print(f"\n*** Friend is OFFLINE for: {calculate_timespan(int(cur_ts), int(sp_ts))}")

            if listened_songs:
                print(f"\nSongs played:\t\t\t{songs_played_text(listened_songs, activity_ts, sp_active_ts_start)}")

            print(f"\nTracks/playlists/albums to monitor: {tracks}")
            print_cur_ts("\nTimestamp:\t\t\t")

            sp_ts_old = sp_ts
            sp_track_uri_old = sp_track_uri
            live_last_sample = sp_data
            alive_since = int(time.time())

            email_sent = False

            disappeared_counter = 0

            # Compact view takes the screen after the initial report. The first line prints before playlist_suffix is reset
            enter_compact_view_screen_mode()
            if COMPACT_VIEW and initially_active:
                compact_view_started_at = print_compact_view_active_banner()
                print_compact_view_song()

            playlist_suffix = ""
            check_count = 0

            # Primary loop
            while True:
                check_count += 1
                reports_before_check = REPORTS_PRINTED
                check_started_at = debug_monitor_check_start(check_count, user_uri_id)

                while True:
                    if live_replay is not None:
                        sp_found, sp_data = True, live_replay
                        live_replay = None
                        break
                    # Sometimes Spotify network functions halt even though we specified the timeout
                    # To overcome this we use alarm signal functionality to kill it inevitably, not available on Windows
                    alarm_state = _start_timeout_alarm(ALARM_TIMEOUT)
                    try:
                        if TOKEN_SOURCE == "client":
                            sp_accessToken = spotify_get_access_token_from_client_auto(DEVICE_ID, SYSTEM_ID, USER_URI_ID, REFRESH_TOKEN)
                        else:
                            sp_accessToken = spotify_get_access_token_from_sp_dc(SP_DC_COOKIE)

                        sp_friends = spotify_get_friends_json(sp_accessToken)
                        sp_found, sp_data = spotify_get_friend_info(sp_friends, user_uri_id)
                        outage_lasted = outage.recovered()
                        if outage_lasted is not None:
                            if COMPACT_VIEW:
                                print_compact_view_recovery(outage_lasted, "Activity checks")
                            print_outage_recovery(AlertTarget(user_uri_id, sp_username), outage_lasted, error_alert)
                        recovery_hint_tracker.reset()
                        email_sent = False
                        webhook_sent = False
                        error_alert.reset()
                        _restore_timeout_alarm(alarm_state)
                        break
                    except Exception as e:
                        _restore_timeout_alarm(alarm_state)

                        # A watchdog timeout is a failed check like any other, so it shares the outage report and the
                        # alert state instead of printing its own block on every retry while never earning an alert
                        timed_out = isinstance(e, TimeoutException)
                        if timed_out:
                            e = TimeoutException(f"Spotify request timed out after {display_time(ALARM_TIMEOUT)}")
                        retry_seconds = ALARM_RETRY if timed_out else activity_error_interval()

                        failure_context = "runtime" if timed_out else ("client_auth" if TOKEN_SOURCE == "client" else "cookie_auth")
                        advice = classify_recovery_error(e, failure_context)

                        if advice.code in ("auth.cookie_invalid", "auth.client_invalid", "auth.rejected"):
                            SP_CACHED_ACCESS_TOKEN = None

                        # A failure is reported once, then left to the hourly reminder rather than repeated on every check
                        outage_outcome = outage.failed(advice)
                        if COMPACT_VIEW and outage_outcome in ("full", "changed"):
                            print_compact_view_failure(advice.summary)
                        if outage_outcome == "full":
                            print(render_recovery_advice(advice, retry_note=f"retrying in {display_time(retry_seconds)}", with_fix=recovery_hint_tracker.should_render(advice)))
                        elif outage_outcome == "changed":
                            print_outage_change(AlertTarget(user_uri_id, sp_username), advice)
                        elif outage_outcome == "reminder":
                            print_outage_liveness(AlertTarget(user_uri_id, sp_username), advice, outage.since, outage.failures, close=False)

                        delivery_reported = send_failure_alert(advice, AlertTarget(user_uri_id, sp_username), retry_seconds, outage, error_alert)

                        # A retry can reach the screen on a check the outage reporter keeps quiet, and a delivery line
                        # with nothing under it reads as a run that stopped there. The reminder closes last so the
                        # lines it carries stay inside the report rather than landing under the separator that ended it
                        if outage_outcome == "reminder":
                            print_cur_ts("Liveness check, timestamp:\t")
                        elif outage_outcome in ("full", "changed") or delivery_reported:
                            print_cur_ts("Timestamp:\t\t\t")
                        time.sleep(retry_seconds)

                if sp_found is False:
                    # The target left the activity response, which the live feed does during a private session and both backends do after a sharing or follow change
                    disappeared_counter += 1
                    if disappeared_counter == 1:
                        glitch_hold_noticed = False
                        verbose_notice(f"Target {user_uri_id} was absent from one activity response. Waiting for confirmation before reporting disappearance")
                    now = int(time.time())
                    # Other friends leaving with the target point to a Spotify glitch rather than a private session or a sharing change
                    friends_missing = len(friends_seen_with_target - activity_friend_ids(sp_friends)) if user_not_found is False else 0
                    glitch_hold = friends_missing >= FRIEND_ACTIVITY_GLITCH_MIN_MISSING and now - visible_last_at < FRIEND_ACTIVITY_GLITCH_HOLD
                    if disappeared_counter < activity_disappeared_counter() or glitch_hold:
                        if glitch_hold and not glitch_hold_noticed and disappeared_counter >= activity_disappeared_counter():
                            glitch_hold_noticed = True
                            verbose_notice(f"Target {user_uri_id} and {friends_missing} other friends are missing from the activity response, which points to a Spotify glitch. Holding the disappearance report for up to {display_time(FRIEND_ACTIVITY_GLITCH_HOLD)} after the target was last seen")
                        debug_monitor_check_timing(check_count, user_uri_id, check_started_at, check_interval)
                        time.sleep(check_interval)
                        continue
                    if user_not_found is False:
                        invisible_since = visible_last_at or now
                        absence_advice_shown = False
                        if COMPACT_VIEW:
                            print_compact_view_line(colorize("warning", "*** Friend is no longer visible (playback unknown)"))
                        if is_user_removed(sp_accessToken, user_uri_id):
                            print(f"Spotify user {AlertTarget(user_uri_id, sp_username)} was probably removed! Retrying in {display_time(activity_disappeared_interval())} intervals")
                            not_found_advice = make_recovery_advice("target.not_found", "The Spotify target profile returned HTTP 404", recovery_fix_with_guide("Check the target ID, URI or profile URL then retry", TARGET_GUIDE_URL), False)
                            if COMPACT_VIEW:
                                print_compact_view_failure(not_found_advice.summary)
                            if recovery_hint_tracker.should_render(not_found_advice):
                                print(f"To fix: {not_found_advice.fix}")
                            if ERROR_NOTIFICATION or webhook_event_enabled("error"):
                                m_subject = f"Spotify Monitor error: Spotify user {alert_target_inline(AlertTarget(user_uri_id, sp_username))} was probably removed"
                                m_body = f"Spotify user {AlertTarget(user_uri_id, sp_username)} was probably removed\nRetrying in {display_time(activity_disappeared_interval())} intervals{get_cur_ts(nl_ch + nl_ch + 'Timestamp: ')}"
                                m_body_html = f"<html><head></head><body>Spotify user {spotify_user_html(user_uri_id, sp_username)} was probably removed<br>Retrying in <b>{display_time(activity_disappeared_interval())}</b> intervals{get_cur_ts('<br><br>Timestamp: ')}</body></html>"
                                send_notification_channels("error", m_subject, m_body, m_body_html, ERROR_NOTIFICATION)
                        else:
                            profile_url = spotify_user_profile_url(user_uri_id)
                            retry_text = f"Checking every {display_time(activity_disappeared_interval())}"
                            if live_activity:
                                # The live feed hides a user during a private session, so the follow advice waits until the absence outlasts one
                                reason_text = "private session, sharing turned off, unfollowed or blocked"
                                status_text = f"Spotify user {AlertTarget(user_uri_id, sp_username)} is no longer visible in listening activity"
                                status_html = f"Spotify user {spotify_user_html(user_uri_id, sp_username)} is no longer visible in listening activity"
                                print(f"Spotify user {AlertTarget(user_uri_id, sp_username)} is no longer visible in listening activity ({reason_text}). {retry_text}")
                            else:
                                reason_text = "sharing turned off, unfollowed or blocked"
                                status_text = f"Spotify user {AlertTarget(user_uri_id, sp_username)} has disappeared from Friend Activity"
                                status_html = f"Spotify user {spotify_user_html(user_uri_id, sp_username)} has disappeared from Friend Activity"
                                print(f"Spotify user {AlertTarget(user_uri_id, sp_username)} has disappeared from Friend Activity ({reason_text}). {retry_text}")
                                not_visible_advice = classify_recovery_error(context="target_not_visible", target_user_id=user_uri_id)
                                if recovery_hint_tracker.should_render(not_visible_advice):
                                    print(f"To fix: {not_visible_advice.fix}")
                            if INACTIVE_NOTIFICATION or webhook_event_enabled("inactive"):
                                m_subject = f"{status_text}!"
                                m_body = f"{status_text} ({reason_text})\nLast seen: {get_date_from_ts(invisible_since)}\nProfile: {profile_url}\n{retry_text}{get_cur_ts(nl_ch + nl_ch + 'Timestamp: ')}"
                                m_body_html = f"<html><head></head><body>{status_html} ({escape(reason_text)})<br>Last seen: <b>{get_date_from_ts(invisible_since)}</b><br>Profile: <a href=\"{escape_html_attr(profile_url)}\">{escape(profile_url)}</a><br>{escape(retry_text)}{get_cur_ts('<br><br>Timestamp: ')}</body></html>"
                                send_notification_channels("inactive", m_subject, m_body, m_body_html, INACTIVE_NOTIFICATION)
                        print_cur_ts("Timestamp:\t\t\t")
                        user_not_found = True
                    elif live_activity and not absence_advice_shown and now - invisible_since >= LIVE_ABSENCE_ADVICE_AFTER:
                        # A private session would have ended by now, so the absence most likely comes from a sharing or follow change
                        absence_advice_shown = True
                        if COMPACT_VIEW:
                            print_compact_view_failure(f"Friend has not been visible for {calculate_timespan(now, invisible_since)}. Check following and activity sharing", label="Warning")
                        print(f"Spotify user {AlertTarget(user_uri_id, sp_username)} has not been visible for {calculate_timespan(now, invisible_since)}, longer than a private session lasts")
                        not_visible_advice = classify_recovery_error(context="target_not_visible", target_user_id=user_uri_id)
                        print(f"To fix: {not_visible_advice.fix}")
                        print_cur_ts("Timestamp:\t\t\t")
                    debug_monitor_check_timing(check_count, user_uri_id, check_started_at, activity_disappeared_interval())
                    time.sleep(activity_disappeared_interval())
                    continue
                else:
                    # User is back in the activity response
                    transient_visibility_misses = disappeared_counter
                    disappeared_counter = 0
                    if transient_visibility_misses and user_not_found is False:
                        verbose_notice("Target visibility recovered before disappearance was confirmed")
                    if user_not_found is True:
                        now = int(time.time())
                        if sp_active_ts_start > 0:
                            invisible_seconds += max(0, now - invisible_since)
                            invisible_periods += 1
                        invisible_for = calculate_timespan(now, invisible_since)
                        if COMPACT_VIEW:
                            print_compact_view_line(colorize("info", f"*** Friend is visible again after {invisible_for}"))
                        if live_activity:
                            status_text = f"Spotify user {AlertTarget(user_uri_id, sp_username)} is visible again after {invisible_for}"
                            status_html = f"Spotify user {spotify_user_html(user_uri_id, sp_username)} is visible again after <b>{invisible_for}</b>"
                        else:
                            status_text = f"Spotify user {AlertTarget(user_uri_id, sp_username)} has reappeared after {invisible_for}"
                            status_html = f"Spotify user {spotify_user_html(user_uri_id, sp_username)} has reappeared after <b>{invisible_for}</b>"
                        print(status_text)
                        if ACTIVE_NOTIFICATION or webhook_event_enabled("active"):
                            m_subject = f"{status_text}!"
                            m_body = f"{status_text}\nNot visible since: {get_date_from_ts(invisible_since)}{get_cur_ts(nl_ch + nl_ch + 'Timestamp: ')}"
                            m_body_html = f"<html><head></head><body>{status_html}<br>Not visible since: <b>{get_date_from_ts(invisible_since)}</b>{get_cur_ts('<br><br>Timestamp: ')}</body></html>"
                            send_notification_channels("active", m_subject, m_body, m_body_html, ACTIVE_NOTIFICATION)
                        print_cur_ts("Timestamp:\t\t\t")
                    visible_last_at = int(time.time())
                    friends_seen_with_target = activity_friend_ids(sp_friends) - {user_uri_id}

                user_not_found = False
                sp_ts = sp_data["sp_ts"]
                cur_ts = int(time.time())
                live_activity = "sp_is_playing" in sp_data
                # A finish one track length after a position change proves that the change put the playhead at the track start, so the play that began there is reported first with its own start time and this sample right after it
                live_restart_ts = live_timing.proven_restart() if live_activity and live_last_sample is not None else None
                if live_restart_ts is not None:
                    live_replay = sp_data
                    sp_data = dict(live_last_sample)
                    sp_data["sp_ts"] = int(live_restart_ts)
                    sp_data["sp_is_playing"] = True
                    sp_ts = sp_data["sp_ts"]
                activity_label = "Track" if sp_data.get("sp_is_playing") else "Last played"
                activity_tabs = "\t\t\t\t" if activity_label == "Track" else "\t\t\t"
                resumed_live_session = live_activity and sp_active_ts_start == 0 and bool(sp_data["sp_is_playing"])
                if live_activity and sp_data["sp_is_playing"]:
                    live_activity_seen_at = cur_ts
                # Live timestamps can change on pause, resume or a position change without starting a different track, while a track seen finishing by the previous check and still playing now is the same track played again
                live_repeat = live_activity and bool(sp_data["sp_is_playing"]) and sp_data["sp_track_uri"] == sp_track_uri_old and not resumed_live_session and live_timing.repeat_confirmed()
                track_changed = (sp_data["sp_is_playing"] and (sp_data["sp_track_uri"] != sp_track_uri_old or resumed_live_session or live_repeat)) if live_activity else sp_ts != sp_ts_old
                if track_changed:
                    sp_artist_old = sp_artist
                    sp_track_old = sp_track
                    previous_track_duration = sp_track_duration
                    # A start is observed when the previous sample was close and the track differs from the last one seen
                    live_start_observed = live_activity and live_timing.continuous(cur_ts, check_interval * 2) and (not resumed_live_session or sp_data["sp_track_uri"] != sp_track_uri_old)
                    alive_since = int(time.time())
                    sp_playlist = sp_data["sp_playlist"]
                    sp_track_uri = sp_data["sp_track_uri"]
                    sp_track_uri_id = sp_data["sp_track_uri_id"]
                    sp_playlist_uri = sp_data["sp_playlist_uri"]
                    try:
                        sp_track_data = spotify_get_track_info(sp_accessToken, sp_track_uri)
                        spotify_complete_live_activity(sp_data, sp_accessToken, sp_track_data)
                        sp_playlist = sp_data["sp_playlist"]
                        sp_album_image_url = sp_track_data.get("sp_album_image_url", "")
                        debug_print("Album image", url=sp_album_image_url)
                        is_playlist = 'spotify:playlist:' in sp_playlist_uri
                        if is_playlist:
                            sp_playlist_owner, sp_playlist_image_url = spotify_get_playlist_owner_and_image(sp_accessToken, sp_playlist_uri)
                            playlist_suffix = SPOTIFY_SUFFIX if sp_playlist_owner == "Spotify" else ""
                        else:
                            sp_playlist_image_url = ""
                    except Exception as e:
                        if live_activity:
                            # The unreported sample becomes a gap so the retry cannot classify the change as observed
                            live_timing.sampled_at = None
                        advice = classify_recovery_error(e, "metadata")
                        if COMPACT_VIEW and metadata_outage.failed(advice) in ("full", "changed"):
                            print_compact_view_failure(f"Track metadata: {advice.summary}")
                        print(render_recovery_advice(advice, retry_note=f"retrying in {display_time(activity_error_interval())}", with_fix=recovery_hint_tracker.should_render(advice)))
                        print_cur_ts("Timestamp:\t\t\t")
                        time.sleep(activity_error_interval())
                        continue

                    metadata_outage_lasted = metadata_outage.recovered()
                    if COMPACT_VIEW and metadata_outage_lasted is not None:
                        print_compact_view_recovery(metadata_outage_lasted, "Track metadata")

                    sp_username = sp_data["sp_username"]

                    sp_artist = sp_data["sp_artist"]
                    if not sp_artist:
                        sp_artist = sp_track_data["sp_artist_name"]

                    sp_track = sp_data["sp_track"]
                    if not sp_track:
                        sp_track = sp_track_data["sp_track_name"]

                    sp_album = sp_data["sp_album"]
                    if not sp_album:
                        sp_album = sp_track_data["sp_album_name"]

                    sp_track_duration = sp_track_data["sp_track_duration"]
                    sp_track_url = sp_track_data["sp_track_url"]
                    sp_artist_url = sp_track_data["sp_artist_url"]
                    sp_album_url = sp_track_data["sp_album_url"]

                    # If tracking functionality is enabled then play the current song via Spotify client
                    # A play reported for an earlier restart is already over, so it does not restart local playback

                    if TRACK_SONGS and sp_track_uri_id and live_restart_ts is None:
                        if platform.system() == 'Darwin':       # macOS
                            spotify_macos_play_song(sp_track_uri_id)
                        elif platform.system() == 'Windows':    # Windows
                            spotify_win_play_song(sp_track_uri_id)
                        else:                                   # Linux variants
                            spotify_linux_play_song(sp_track_uri_id)
                        local_playback_paused = False

                    if is_playlist:
                        sp_playlist_url = spotify_convert_uri_to_url(sp_playlist_uri)
                        playlist_m_body = f"\nPlaylist: {sp_playlist}{playlist_suffix}"
                        playlist_m_body_html = f"<br>Playlist: <a href=\"{escape_html_attr(sp_playlist_url)}\">{escape(sp_playlist)}{playlist_suffix}</a>"
                    else:
                        playlist_m_body = ""
                        playlist_m_body_html = ""

                    if not resumed_live_session and sp_artist == sp_artist_old and sp_track == sp_track_old:
                        song_on_loop += 1
                        if song_on_loop == SONG_ON_LOOP_VALUE:
                            looped_songs += 1
                    else:
                        song_on_loop = 1

                    # Duration estimates require completed-play timestamps from one uninterrupted session
                    cur_ts = int(time.time())
                    resumed_after_offline = (sp_active_ts_stop > 0) and ((cur_ts - sp_ts_old) > activity_inactivity_check())
                    estimate_play_duration = not live_activity and not resumed_after_offline
                    song_skipped = False
                    if live_activity:
                        # The previous track is settled before its successor is reported
                        if live_restart_ts is not None:
                            playback_event, playback_duration = "", 0.0
                            live_timing.split_at_restart(live_restart_ts)
                        else:
                            playback_event, playback_duration = live_timing.observe(cur_ts, True, check_interval * 2, sp_ts, track_changed=True)
                        if playback_event == "resumed" and sp_active_ts_start > 0:
                            print(f"User RESUMED playing after {display_time(int(playback_duration))}")
                            print_cur_ts("\nTimestamp:\t\t\t")
                            if TRACK_SONGS:
                                if platform.system() == 'Darwin':
                                    spotify_macos_play_pause("play")
                                elif platform.system() != 'Windows':
                                    spotify_linux_play_pause("play")
                                local_playback_paused = False
                        played_for_m_body = ""
                        played_for_m_body_html = ""
                        if not resumed_live_session:
                            played_for_tolerance = PLAYED_FOR_DURATION_TOLERANCE if live_timing.precise else activity_check_interval(True) + 1
                            played_for, song_skipped, played_for_reported = live_timing.played_for(previous_track_duration, played_for_tolerance, followed=True)
                            if played_for_reported:
                                print(f"User played the previous track for: {played_for}")
                                print("─" * HORIZONTAL_LINE)
                                played_for_m_body = f"\n\nUser played the previous track ({sp_artist_old} - {sp_track_old}) for: {played_for}"
                                played_for_html = format_played_for_html(played_for)
                                played_for_m_body_html = f"<br><br>User played the previous track (<b>{escape(sp_artist_old)} - {escape(sp_track_old)}</b>) for: {played_for_html}"
                            if song_skipped:
                                skipped_songs += 1
                                if recent_songs_session:
                                    recent_songs_session[-1]['skipped'] = True
                        if live_restart_ts is not None:
                            live_timing.start_repeat(live_restart_ts)
                        else:
                            live_timing.start_track(cur_ts, live_start_observed, new_session=resumed_live_session, source_ts=sp_ts, duration=sp_track_duration, max_gap=check_interval * 2)
                        activity_ts = int(live_timing.track_started_at)
                    else:
                        activity_ts = sp_ts

                    # A return from offline opens a new session on the same condition as the "Friend got ACTIVE" block below
                    if COMPACT_VIEW:
                        if resumed_live_session or (not live_activity and resumed_after_offline):
                            compact_view_started_at = print_compact_view_active_banner()
                        print_compact_view_song()
                        print()

                    print(f"Spotify user:\t\t\t{sp_username}")
                    print(f"\n{activity_label}:{activity_tabs}{sp_artist} - {sp_track}")
                    print(f"Duration:\t\t\t{display_time(sp_track_duration)}")

                    listened_songs += 1

                    if estimate_play_duration and (sp_ts - sp_ts_old) < (sp_track_duration - 1):
                        played_for_time = sp_ts - sp_ts_old
                        listened_percentage = (played_for_time) / (sp_track_duration - 1)
                        played_for = display_time(played_for_time)
                        percentage_display = int(listened_percentage * 100)

                        if listened_percentage <= SKIPPED_SONG_THRESHOLD:
                            played_for += f" - SKIPPED ({percentage_display}%)"
                            skipped_songs += 1
                            song_skipped = True
                        else:
                            # Check for potential crossfade (within detection thresholds, not skipped)
                            # Use displayed percentage for comparison to match what user sees
                            crossfade_note = ""
                            if DETECT_CROSSFADED_SONGS:
                                percentage_for_check = percentage_display / 100.0
                                if CROSSFADE_DETECTION_MIN <= percentage_for_check <= CROSSFADE_DETECTION_MAX:
                                    crossfade_note = " - crossfade enabled"
                            played_for += f" ({percentage_display}%{crossfade_note})"
                        print(f"Played for:\t\t\t{played_for}")
                        played_for_m_body = f"\nPlayed for: {played_for}"
                        played_for_m_body_html = f"<br>Played for: {played_for}"
                    elif estimate_play_duration:
                        # Song played for full duration or longer (e.g. pause, ad etc.)
                        played_for_time = sp_ts - sp_ts_old
                        time_diff = abs(played_for_time - sp_track_duration)
                        if time_diff > PLAYED_FOR_DURATION_TOLERANCE:
                            # Song was played significantly longer or shorter than its duration
                            played_for = display_time(played_for_time)
                            print(f"Played for:\t\t\t{played_for}")
                            played_for_m_body = f"\nPlayed for: {played_for}"
                            played_for_m_body_html = f"<br>Played for: {played_for}"
                        else:
                            # Song played within tolerance of its duration (treat as full duration, suppress "Played for")
                            played_for_m_body = ""
                            played_for_m_body_html = ""
                    elif not live_activity:
                        # A resumed legacy session has no completed-play interval to compare
                        played_for_m_body = ""
                        played_for_m_body_html = ""

                    # Add current song to recent songs session list
                    recent_songs_session.append({
                        'artist': sp_artist,
                        'track': sp_track,
                        'timestamp': activity_ts,
                        'skipped': song_skipped if not live_activity else False
                    })
                    # Keep only last INACTIVE_EMAIL_RECENT_SONGS_COUNT songs (or 5 if not set)
                    max_songs = INACTIVE_EMAIL_RECENT_SONGS_COUNT if INACTIVE_EMAIL_RECENT_SONGS_COUNT > 0 else 5
                    if len(recent_songs_session) > max_songs:
                        recent_songs_session.pop(0)

                    if is_playlist:
                        print(f"Playlist:\t\t\t{sp_playlist}{playlist_suffix}")

                    print(f"Album:\t\t\t\t{sp_album}")

                    context_m_body = ""
                    context_m_body_html = ""

                    if 'spotify:album:' in sp_playlist_uri and sp_playlist != sp_album:
                        print(f"\nContext (Album):\t\t{sp_playlist}")
                        context_m_body += f"\nContext (Album): {sp_playlist}"
                        context_m_body_html += f"<br>Context (Album): <a href=\"{escape_html_attr(spotify_convert_uri_to_url(sp_playlist_uri))}\">{escape(sp_playlist)}</a>"

                    if 'spotify:artist:' in sp_playlist_uri:
                        print(f"\nContext (Artist):\t\t{sp_playlist}")
                        context_m_body += f"\nContext (Artist): {sp_playlist}"
                        context_m_body_html += f"<br>Context (Artist): <a href=\"{escape_html_attr(spotify_convert_uri_to_url(sp_playlist_uri))}\">{escape(sp_playlist)}</a>"

                    # Live reports end with the timestamp alone, since the feed timestamp is the track start they already show
                    last_activity_m_body = "\n" if live_activity else f"\n\nLast activity: {get_date_from_ts(sp_ts)}"
                    last_activity_m_body_html = "<br>" if live_activity else f"<br><br>Last activity: <b>{get_date_from_ts(sp_ts)}</b>"
                    if not live_activity:
                        print(f"Last activity:\t\t\t{get_date_from_ts(sp_ts)}")

                    print(f"\nTrack URL:\t\t\t{sp_track_url}")
                    if is_playlist:
                        print(f"Playlist URL:\t\t\t{sp_playlist_url}")
                    print(f"Album URL:\t\t\t{sp_album_url}")

                    if 'spotify:album:' in sp_playlist_uri and sp_playlist != sp_album:
                        print(f"Context (Album) URL:\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")

                    if 'spotify:artist:' in sp_playlist_uri:
                        print(f"Context (Artist) URL:\t\t{spotify_convert_uri_to_url(sp_playlist_uri)}")

                    apple_search_url, genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url = get_apple_genius_search_urls(str(sp_artist), str(sp_track))

                    music_urls_output = format_music_urls_console(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
                    if music_urls_output:
                        print(music_urls_output)
                    lyrics_output = format_lyrics_urls_console(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
                    if lyrics_output:
                        print(lyrics_output)

                    if not is_playlist:
                        sp_playlist = ""

                    if song_on_loop == SONG_ON_LOOP_VALUE:
                        print("─" * HORIZONTAL_LINE)
                        print(f"User plays song on LOOP ({song_on_loop} times)")
                        print("─" * HORIZONTAL_LINE)

                    # Friend got active after being offline
                    if resumed_live_session or (not live_activity and (cur_ts - sp_ts_old) > activity_inactivity_check() and sp_active_ts_stop > 0):

                        sp_active_ts_start = int(live_timing.session_started_at) if live_activity else sp_ts - sp_track_duration

                        listened_songs = 1
                        skipped_songs = 0
                        looped_songs = 0
                        song_on_loop = 1
                        invisible_seconds = 0
                        invisible_periods = 0
                        recent_songs_session = [{'artist': sp_artist, 'track': sp_track, 'timestamp': activity_ts, 'skipped': False}]

                        if FLAG_FILE:
                            flag_file_create()

                        print(f"\n*** Friend got ACTIVE after being offline for {calculate_timespan(int(sp_active_ts_start), int(sp_active_ts_stop))} ({get_date_from_ts(sp_active_ts_stop)})")
                        m_subject = f"Spotify user {sp_username} is active: '{sp_artist} - {sp_track}' (after {calculate_timespan(int(sp_active_ts_start), int(sp_active_ts_stop), show_seconds=False)} - {get_short_date_from_ts(sp_active_ts_stop)})"
                        m_subject_short = f"{sp_username} is active after {calculate_timespan(int(sp_active_ts_start), int(sp_active_ts_stop), show_seconds=False, short=True)}"
                        friend_active_m_body = f"Friend got active after being offline for {calculate_timespan(int(sp_active_ts_start), int(sp_active_ts_stop))}\nLast activity (before getting offline): {get_date_from_ts(sp_active_ts_stop)}"
                        friend_active_m_body_html = f"Friend got active after being offline for <b>{calculate_timespan(int(sp_active_ts_start), int(sp_active_ts_stop))}</b><br>Last activity (before getting offline): <b>{get_date_from_ts(sp_active_ts_stop)}</b>"
                        if not live_activity and (sp_active_ts_start - sp_active_ts_stop) < 30:
                            listened_songs = listened_songs_old
                            skipped_songs = skipped_songs_old
                            looped_songs = looped_songs_old
                            print(f"*** Inactivity timer ({display_time(activity_inactivity_check())}) value might be too low, readjusting session start back to {get_short_date_from_ts(sp_active_ts_start_old)}")
                            friend_active_m_body += f"\nInactivity timer ({display_time(activity_inactivity_check())}) value might be too low, readjusting session start back to {get_short_date_from_ts(sp_active_ts_start_old)}"
                            friend_active_m_body_html += f"<br>Inactivity timer (<b>{display_time(activity_inactivity_check())}</b>) value might be <b>too low</b>, readjusting session start back to <b>{get_short_date_from_ts(sp_active_ts_start_old)}</b>"
                            if sp_active_ts_start_old > 0:
                                sp_active_ts_start = sp_active_ts_start_old
                        sp_active_ts_stop = 0

                        music_urls_text = format_music_urls_email_text(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
                        music_urls_html = format_music_urls_email_html(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url, sp_artist, sp_track)
                        lyrics_urls_text = format_lyrics_urls_email_text(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
                        lyrics_urls_html = format_lyrics_urls_email_html(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, sp_artist, sp_track)
                        music_section_text = f"\n\n{music_urls_text}" if music_urls_text else ""
                        music_section_html = f"<br><br>{music_urls_html}" if music_urls_html else ""
                        lyrics_section_text = f"\n\n{lyrics_urls_text}" if lyrics_urls_text else ""
                        lyrics_section_html = f"<br><br>{lyrics_urls_html}" if lyrics_urls_html else ""
                        m_body = f"{activity_label}: {sp_artist} - {sp_track}\nDuration: {display_time(sp_track_duration)}{played_for_m_body}{playlist_m_body}\nAlbum: {sp_album}{context_m_body}{music_section_text}{lyrics_section_text}\n\n{friend_active_m_body}{last_activity_m_body}{get_cur_ts(nl_ch + 'Timestamp: ')}"
                        m_body_html = f"<html><head></head><body>{escape(activity_label)}: <b><a href=\"{escape_html_attr(sp_artist_url)}\">{escape(sp_artist)}</a> - <a href=\"{escape_html_attr(sp_track_url)}\">{escape(sp_track)}</a></b><br>Duration: {display_time(sp_track_duration)}{played_for_m_body_html}{playlist_m_body_html}<br>Album: <a href=\"{escape_html_attr(sp_album_url)}\">{escape(sp_album)}</a>{context_m_body_html}{music_section_html}{lyrics_section_html}<br><br>{friend_active_m_body_html}{last_activity_m_body_html}{get_cur_ts('<br>Timestamp: ')}</body></html>"
                        m_body_short = build_short_ntfy_body(sp_track, sp_artist, sp_album, sp_playlist if is_playlist else "", playlist_suffix)

                        if ACTIVE_NOTIFICATION or webhook_event_enabled("active"):
                            email_succeeded, webhook_succeeded = send_notification_channels("active", m_subject, m_body, m_body_html, ACTIVE_NOTIFICATION, image_url=sp_playlist_image_url or sp_album_image_url, subject_short=m_subject_short, body_short=m_body_short)
                            email_sent = email_sent or email_succeeded
                            webhook_sent = webhook_sent or webhook_succeeded

                    on_the_list = False
                    if sp_track.upper() in tracks_upper or sp_playlist.upper() in tracks_upper or sp_album.upper() in tracks_upper:
                        print("\n*** Track/playlist/album matched with the list!")
                        on_the_list = True

                    # Check for loop notification first so each channel can suppress its lower-priority song alert
                    if song_on_loop == SONG_ON_LOOP_VALUE and ((SONG_ON_LOOP_NOTIFICATION and not email_sent) or (webhook_event_enabled("loop") and not webhook_sent)):
                        music_urls_text = format_music_urls_email_text(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
                        music_urls_html = format_music_urls_email_html(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url, sp_artist, sp_track)
                        lyrics_urls_text = format_lyrics_urls_email_text(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
                        lyrics_urls_html = format_lyrics_urls_email_html(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, sp_artist, sp_track)
                        music_section_text = f"\n\n{music_urls_text}" if music_urls_text else ""
                        music_section_html = f"<br><br>{music_urls_html}" if music_urls_html else ""
                        lyrics_section_text = f"\n\n{lyrics_urls_text}" if lyrics_urls_text else ""
                        lyrics_section_html = f"<br><br>{lyrics_urls_html}" if lyrics_urls_html else ""
                        m_subject = f"Spotify user {sp_username} plays song on loop: '{sp_artist} - {sp_track}'"
                        m_subject_short = f"{sp_username} looped a song {song_on_loop} times"
                        m_body = f"{activity_label}: {sp_artist} - {sp_track}\nDuration: {display_time(sp_track_duration)}{played_for_m_body}{playlist_m_body}\nAlbum: {sp_album}{context_m_body}{music_section_text}{lyrics_section_text}\n\nUser plays song on LOOP ({song_on_loop} times)\n\nSongs played: {songs_played_text(listened_songs, activity_ts, sp_active_ts_start)}{last_activity_m_body}{get_cur_ts(nl_ch + 'Timestamp: ')}"
                        m_body_html = f"<html><head></head><body>{escape(activity_label)}: <b><a href=\"{escape_html_attr(sp_artist_url)}\">{escape(sp_artist)}</a> - <a href=\"{escape_html_attr(sp_track_url)}\">{escape(sp_track)}</a></b><br>Duration: {display_time(sp_track_duration)}{played_for_m_body_html}{playlist_m_body_html}<br>Album: <a href=\"{escape_html_attr(sp_album_url)}\">{escape(sp_album)}</a>{context_m_body_html}{music_section_html}{lyrics_section_html}<br><br>User plays song on LOOP (<b>{song_on_loop}</b> times)<br><br>Songs played: {songs_played_text(listened_songs, activity_ts, sp_active_ts_start)}{last_activity_m_body_html}{get_cur_ts('<br>Timestamp: ')}</body></html>"
                        m_body_short = build_short_ntfy_body(sp_track, sp_artist, sp_album, sp_playlist if is_playlist else "", playlist_suffix)
                        email_succeeded, webhook_succeeded = send_notification_channels("loop", m_subject, m_body, m_body_html, SONG_ON_LOOP_NOTIFICATION and not email_sent, webhook_event_enabled("loop") and not webhook_sent, image_url=sp_album_image_url, subject_short=m_subject_short, body_short=m_body_short)
                        email_sent = email_sent or email_succeeded
                        webhook_sent = webhook_sent or webhook_succeeded

                    email_song_enabled = ((TRACK_NOTIFICATION and on_the_list) or SONG_NOTIFICATION) and not email_sent
                    webhook_song_enabled = ((webhook_event_enabled("track") and on_the_list) or webhook_event_enabled("song")) and not webhook_sent
                    if email_song_enabled or webhook_song_enabled:
                        music_urls_text = format_music_urls_email_text(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
                        music_urls_html = format_music_urls_email_html(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url, sp_artist, sp_track)
                        lyrics_urls_text = format_lyrics_urls_email_text(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
                        lyrics_urls_html = format_lyrics_urls_email_html(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, sp_artist, sp_track)
                        music_section_text = f"\n\n{music_urls_text}" if music_urls_text else ""
                        music_section_html = f"<br><br>{music_urls_html}" if music_urls_html else ""
                        lyrics_section_text = f"\n\n{lyrics_urls_text}" if lyrics_urls_text else ""
                        lyrics_section_html = f"<br><br>{lyrics_urls_html}" if lyrics_urls_html else ""
                        m_subject = f"Spotify user {sp_username}: '{sp_artist} - {sp_track}'"
                        m_subject_short = build_short_ntfy_session_subject(sp_username, calculate_timespan(int(activity_ts), int(sp_active_ts_start), show_seconds=False, short=True), listened_songs)
                        m_body = f"{activity_label}: {sp_artist} - {sp_track}\nDuration: {display_time(sp_track_duration)}{played_for_m_body}{playlist_m_body}\nAlbum: {sp_album}{context_m_body}{music_section_text}{lyrics_section_text}\n\nSongs played: {songs_played_text(listened_songs, activity_ts, sp_active_ts_start)}{last_activity_m_body}{get_cur_ts(nl_ch + 'Timestamp: ')}"
                        m_body_html = f"<html><head></head><body>{escape(activity_label)}: <b><a href=\"{escape_html_attr(sp_artist_url)}\">{escape(sp_artist)}</a> - <a href=\"{escape_html_attr(sp_track_url)}\">{escape(sp_track)}</a></b><br>Duration: {display_time(sp_track_duration)}{played_for_m_body_html}{playlist_m_body_html}<br>Album: <a href=\"{escape_html_attr(sp_album_url)}\">{escape(sp_album)}</a>{context_m_body_html}{music_section_html}{lyrics_section_html}<br><br>Songs played: {songs_played_text(listened_songs, activity_ts, sp_active_ts_start)}{last_activity_m_body_html}{get_cur_ts('<br>Timestamp: ')}</body></html>"
                        m_body_short = build_short_ntfy_body(sp_track, sp_artist, sp_album, sp_playlist if is_playlist else "", playlist_suffix)
                        notification_type = "track" if on_the_list and ((TRACK_NOTIFICATION and email_song_enabled) or webhook_event_enabled("track")) else "song"
                        email_succeeded, webhook_succeeded = send_notification_channels(notification_type, m_subject, m_body, m_body_html, email_song_enabled, webhook_song_enabled, image_url=sp_album_image_url, subject_short=m_subject_short, body_short=m_body_short)
                        email_sent = email_sent or email_succeeded
                        webhook_sent = webhook_sent or webhook_succeeded

                    try:
                        if csv_file_name:
                            write_csv_entry(csv_file_name, datetime.fromtimestamp(int(cur_ts)), sp_artist, sp_track, sp_playlist, sp_album, datetime.fromtimestamp(int(sp_ts)))
                    except Exception as e:
                        print_recovery_error(e, "file_write", detail=f"CSV destination '{csv_file_name}' could not be written: {e}")

                    if listened_songs:
                        print(f"\nSongs played:\t\t\t{songs_played_text(listened_songs, activity_ts, sp_active_ts_start)}")

                    print_cur_ts("\nTimestamp:\t\t\t")
                    sp_ts_old = sp_ts
                    sp_track_uri_old = sp_track_uri
                # Track has not changed
                else:
                    if live_activity:
                        playback_event, playback_duration = live_timing.observe(cur_ts, sp_data["sp_is_playing"], check_interval * 2, sp_ts)
                        if playback_event == "paused" and live_timing.paused_at is not None:
                            # The pause moment is the last confirmed playback, so the inactivity timer starts there
                            live_activity_seen_at = int(live_timing.paused_at)
                        if playback_event and sp_active_ts_start > 0:
                            if playback_event == "paused":
                                print(f"User PAUSED playing after {display_time(int(playback_duration))}")
                                print(f"Last activity:\t\t\t{get_date_from_ts(live_activity_seen_at)}")
                            else:
                                print(f"User RESUMED playing after {display_time(int(playback_duration))}")
                            print_cur_ts("\nTimestamp:\t\t\t")
                            if TRACK_SONGS:
                                action = "pause" if playback_event == "paused" else "play"
                                if platform.system() == 'Darwin':
                                    spotify_macos_play_pause(action)
                                elif platform.system() != 'Windows':
                                    spotify_linux_play_pause(action)
                                local_playback_paused = action == "pause"
                    # Friend got inactive
                    last_activity_at = live_activity_seen_at if live_activity else sp_ts
                    if (cur_ts - last_activity_at) > activity_inactivity_check() and sp_active_ts_start > 0:
                        sp_active_ts_stop = last_activity_at
                        paused_text = ""
                        paused_m_body = ""
                        paused_m_body_html = ""
                        invisible_text = ""
                        invisible_m_body = ""
                        invisible_m_body_html = ""
                        last_track_m_body = ""
                        last_track_m_body_html = ""
                        if live_activity:
                            played_for_tolerance = PLAYED_FOR_DURATION_TOLERANCE if live_timing.precise else activity_check_interval(True) + 1
                            played_for, _, _ = live_timing.played_for(sp_track_duration, played_for_tolerance)
                            print(f"User played the last track for: {played_for}")
                            print("─" * HORIZONTAL_LINE)
                            # The line joins the session summary so the track block keeps its own fields
                            played_for_m_body = ""
                            played_for_m_body_html = ""
                            played_for_html = format_played_for_html(played_for)
                            last_track_m_body = f"\n\nUser played the last track for: {played_for}"
                            last_track_m_body_html = f"<br><br>User played the last track for: {played_for_html}"
                            # The final pause became the inactivity itself, so only completed pauses are summarized
                            completed_pauses = max(0, live_timing.pauses - 1)
                            if completed_pauses > 0 and live_timing.paused_seconds > 0 and sp_active_ts_stop > sp_active_ts_start:
                                paused_percentage = int(live_timing.paused_seconds / (sp_active_ts_stop - sp_active_ts_start) * 100)
                                paused_text = f"User paused music {completed_pauses} times for {display_time(int(live_timing.paused_seconds))} ({paused_percentage}%)"
                                paused_m_body = f"\n{paused_text}"
                                paused_m_body_html = f"<br>User paused music <b>{completed_pauses}</b> times for <b>{display_time(int(live_timing.paused_seconds))} ({paused_percentage}%)</b>"
                            if invisible_periods > 0 and invisible_seconds > 0:
                                invisible_text = f"User was not visible {invisible_periods} times for {display_time(int(invisible_seconds))}"
                                invisible_m_body = f"\n{invisible_text}"
                                invisible_m_body_html = f"<br>User was not visible <b>{invisible_periods}</b> times for <b>{display_time(int(invisible_seconds))}</b>"
                        if COMPACT_VIEW:
                            print_compact_view_inactive_banner()
                        print(f"*** Friend got INACTIVE after listening to music for {calculate_timespan(int(sp_active_ts_stop), int(sp_active_ts_start))}")
                        print(f"*** Friend played music from {get_range_of_dates_from_tss(sp_active_ts_start, sp_active_ts_stop, short=True, between_sep=' to ')}")
                        if paused_text:
                            print(f"*** {paused_text}")
                        if invisible_text:
                            print(f"*** {invisible_text}")

                        if FLAG_FILE:
                            flag_file_delete()

                        listened_songs_text = f"*** User played {listened_songs} songs"
                        listened_songs_mbody = f"\n\nUser played {listened_songs} songs"
                        listened_songs_mbody_html = f"<br><br>User played <b>{listened_songs}</b> songs"

                        if skipped_songs > 0:
                            skipped_songs_text = f", skipped {skipped_songs} songs ({int((skipped_songs / listened_songs) * 100)}%)"
                            listened_songs_text += skipped_songs_text
                            listened_songs_mbody += skipped_songs_text
                            listened_songs_mbody_html += f", skipped <b>{skipped_songs}</b> songs <b>({int((skipped_songs / listened_songs) * 100)}%)</b>"

                        if looped_songs > 0:
                            looped_songs_text = f"\n*** User played {looped_songs} songs on loop"
                            looped_songs_mbody = f"\nUser played {looped_songs} songs on loop"
                            looped_songs_mbody_html = f"<br>User played <b>{looped_songs}</b> songs on loop"
                            listened_songs_text += looped_songs_text
                            listened_songs_mbody += looped_songs_mbody
                            listened_songs_mbody_html += looped_songs_mbody_html

                        if is_playlist:
                            playlist_suffix = SPOTIFY_SUFFIX if sp_playlist_owner == "Spotify" else ""

                        print(f"{listened_songs_text}\n")

                        print(f"*** Last activity:\t\t{get_date_from_ts(sp_active_ts_stop)} (inactive timer: {display_time(activity_inactivity_check())})")
                        # If tracking functionality is enabled then either pause the current song via Spotify client or play the indicated SP_USER_GOT_OFFLINE_TRACK_ID "finishing" song
                        if TRACK_SONGS:
                            if SP_USER_GOT_OFFLINE_TRACK_ID:
                                if platform.system() == 'Darwin':       # macOS
                                    spotify_macos_play_song(SP_USER_GOT_OFFLINE_TRACK_ID)
                                    if SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE > 0:
                                        time.sleep(SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE)
                                        spotify_macos_play_pause("pause")
                                elif platform.system() == 'Windows':    # Windows
                                    pass
                                else:                                   # Linux variants
                                    spotify_linux_play_song(SP_USER_GOT_OFFLINE_TRACK_ID)
                                    if SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE > 0:
                                        time.sleep(SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE)
                                        spotify_linux_play_pause("pause")
                                local_playback_paused = SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE > 0
                            # The pause event already paused the client, so another pause would only stop music started locally since then
                            elif local_playback_paused:
                                debug_print("Spotify pause on inactivity", outcome="skipped", reason="already paused when the user paused")
                            else:
                                if platform.system() == 'Darwin':       # macOS
                                    spotify_macos_play_pause("pause")
                                elif platform.system() == 'Windows':    # Windows
                                    pass
                                else:                                   # Linux variants
                                    spotify_linux_play_pause("pause")
                                local_playback_paused = True
                        if INACTIVE_NOTIFICATION or webhook_event_enabled("inactive"):
                            # Format recently listened songs list for email (skip if only 1 song)
                            recent_songs_mbody = ""
                            recent_songs_mbody_html = ""
                            if listened_songs > 1 and len(recent_songs_session) > 0 and INACTIVE_EMAIL_RECENT_SONGS_COUNT > 0:
                                # Get last up to INACTIVE_EMAIL_RECENT_SONGS_COUNT songs
                                songs_to_show = recent_songs_session[-min(INACTIVE_EMAIL_RECENT_SONGS_COUNT, len(recent_songs_session)):]
                                recent_songs_list = []
                                recent_songs_list_html = []
                                for song in songs_to_show:
                                    song_date = get_date_from_ts(song['timestamp'])
                                    skipped_text = ", SKIPPED" if song.get('skipped', False) else ""
                                    recent_songs_list.append(f"{song['artist']} - {song['track']} ({song_date}{skipped_text})")
                                    skipped_html = ", <b>SKIPPED</b>" if song.get('skipped', False) else ""
                                    recent_songs_list_html.append(f"<b>{escape(song['artist'])} - {escape(song['track'])}</b> ({song_date}{skipped_html})")
                                if recent_songs_list:
                                    recent_songs_mbody = f"\n\nRecently listened songs in this session:\n" + "\n".join(recent_songs_list)
                                    recent_songs_mbody_html = f"<br><br>Recently listened songs in this session:<br>" + "<br>".join(recent_songs_list_html)

                            # Get URLs for the last played track
                            apple_search_url, genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url = get_apple_genius_search_urls(str(sp_artist), str(sp_track))
                            music_urls_text = format_music_urls_email_text(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url)
                            music_urls_html = format_music_urls_email_html(apple_search_url, youtube_music_search_url, amazon_music_search_url, deezer_search_url, tidal_search_url, sp_artist, sp_track)
                            lyrics_urls_text = format_lyrics_urls_email_text(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url)
                            lyrics_urls_html = format_lyrics_urls_email_html(genius_search_url, azlyrics_search_url, tekstowo_search_url, musixmatch_search_url, lyrics_com_search_url, sp_artist, sp_track)
                            music_section_text = f"\n\n{music_urls_text}" if music_urls_text else ""
                            music_section_html = f"<br><br>{music_urls_html}" if music_urls_html else ""
                            lyrics_section_text = f"\n\n{lyrics_urls_text}" if lyrics_urls_text else ""
                            lyrics_section_html = f"<br><br>{lyrics_urls_html}" if lyrics_urls_html else ""
                            m_subject = f"Spotify user {sp_username} is inactive: '{sp_artist} - {sp_track}' (after {calculate_timespan(int(sp_active_ts_stop), int(sp_active_ts_start), show_seconds=False)}: {get_range_of_dates_from_tss(sp_active_ts_start, sp_active_ts_stop, short=True)})"
                            m_subject_short = build_short_ntfy_session_subject(sp_username, calculate_timespan(int(sp_active_ts_stop), int(sp_active_ts_start), show_seconds=False, short=True), listened_songs, inactive=True)
                            m_body = f"{activity_label}: {sp_artist} - {sp_track}\nDuration: {display_time(sp_track_duration)}{played_for_m_body}{playlist_m_body}\nAlbum: {sp_album}{context_m_body}{music_section_text}{lyrics_section_text}\n\nFriend got inactive after listening to music for {calculate_timespan(int(sp_active_ts_stop), int(sp_active_ts_start))}\nFriend played music from {get_range_of_dates_from_tss(sp_active_ts_start, sp_active_ts_stop, short=True, between_sep=' to ')}{paused_m_body}{invisible_m_body}{listened_songs_mbody}{last_track_m_body}{recent_songs_mbody}\n\nLast activity: {get_date_from_ts(sp_active_ts_stop)}\nInactivity timer: {display_time(activity_inactivity_check())}{get_cur_ts(nl_ch + 'Timestamp: ')}"
                            m_body_html = f"<html><head></head><body>{escape(activity_label)}: <b><a href=\"{escape_html_attr(sp_artist_url)}\">{escape(sp_artist)}</a> - <a href=\"{escape_html_attr(sp_track_url)}\">{escape(sp_track)}</a></b><br>Duration: {display_time(sp_track_duration)}{played_for_m_body_html}{playlist_m_body_html}<br>Album: <a href=\"{escape_html_attr(sp_album_url)}\">{escape(sp_album)}</a>{context_m_body_html}{music_section_html}{lyrics_section_html}<br><br>Friend got inactive after listening to music for <b>{calculate_timespan(int(sp_active_ts_stop), int(sp_active_ts_start))}</b><br>Friend played music from <b>{get_range_of_dates_from_tss(sp_active_ts_start, sp_active_ts_stop, short=True, between_sep='</b> to <b>')}</b>{paused_m_body_html}{invisible_m_body_html}{listened_songs_mbody_html}{last_track_m_body_html}{recent_songs_mbody_html}<br><br>Last activity: <b>{get_date_from_ts(sp_active_ts_stop)}</b><br>Inactivity timer: {display_time(activity_inactivity_check())}{get_cur_ts('<br>Timestamp: ')}</body></html>"
                            m_body_short = build_short_ntfy_body(sp_track, sp_artist, sp_album, sp_playlist if is_playlist else "", playlist_suffix)
                            email_succeeded, webhook_succeeded = send_notification_channels("inactive", m_subject, m_body, m_body_html, INACTIVE_NOTIFICATION, image_url=sp_playlist_image_url or sp_album_image_url, subject_short=m_subject_short, body_short=m_body_short)
                            email_sent = email_sent or email_succeeded
                            webhook_sent = webhook_sent or webhook_succeeded
                        sp_active_ts_start_old = sp_active_ts_start
                        sp_active_ts_start = 0
                        listened_songs_old = listened_songs
                        skipped_songs_old = skipped_songs
                        looped_songs_old = looped_songs
                        listened_songs = 0
                        looped_songs = 0
                        skipped_songs = 0
                        song_on_loop = 0
                        invisible_seconds = 0
                        invisible_periods = 0
                        recent_songs_session = []
                        print_cur_ts("\nTimestamp:\t\t\t")

                    # The banner speaks for a quiet check, so anything this one reported restarts the clock instead of being contradicted by it
                    if REPORTS_PRINTED != reports_before_check:
                        alive_since = int(time.time())
                    elif LIVENESS_REMINDER_SECONDS and int(time.time()) - alive_since >= LIVENESS_REMINDER_SECONDS:
                        print_liveness_banner(f"Monitoring healthy for {AlertTarget(user_uri_id, sp_username)}. The target is visible with no activity change since the last check")
                        alive_since = int(time.time())

                live_last_sample = sp_data
                if live_replay is not None:
                    continue
                # An open session polls at the live active interval, so pauses and resumes are timed closely
                check_interval = activity_check_interval(sp_active_ts_start > 0)
                debug_monitor_check_timing(check_count, user_uri_id, check_started_at, check_interval)
                time.sleep(check_interval)

        # User is not found in the Spotify's friend list just after starting the tool
        else:
            if user_not_found is False:
                if is_user_removed(sp_accessToken, user_uri_id):
                    print(f"User '{user_uri_id}' does not exist! Retrying in {display_time(activity_disappeared_interval())} intervals")
                    not_found_advice = make_recovery_advice("target.not_found", "The Spotify target profile returned HTTP 404", recovery_fix_with_guide("Check the target ID, URI or profile URL then retry", TARGET_GUIDE_URL), False)
                    if recovery_hint_tracker.should_render(not_found_advice):
                        print(f"To fix: {not_found_advice.fix}")
                else:
                    print(f"User '{spotify_user_label(user_uri_id, sp_accessToken)}' not found in the {FRIEND_ACTIVITY_BACKEND} backend. Retrying in {display_time(activity_disappeared_interval())} intervals")
                    other_backend = other_activity_backend()
                    if target_visible_in_other_backend(sp_accessToken, user_uri_id):
                        print(f"The target is visible through the {other_backend} backend. {backend_switch_hint(other_backend)}")
                    else:
                        not_visible_advice = classify_recovery_error(context="target_not_visible", target_user_id=user_uri_id)
                        if recovery_hint_tracker.should_render(not_visible_advice):
                            print(f"To fix: {not_visible_advice.fix}")
                print_cur_ts("Timestamp:\t\t\t")
                user_not_found = True
            debug_monitor_wait_timing(user_uri_id, activity_disappeared_interval(), "the target profile is not visible")
            time.sleep(activity_disappeared_interval())
            continue


# Applies validated one-run webhook command-line overrides to runtime settings
def apply_webhook_cli_overrides(args: argparse.Namespace, parser: argparse.ArgumentParser) -> None:
    global WEBHOOK_ENABLED, WEBHOOK_URL, WEBHOOK_PROVIDER, WEBHOOK_ACTIVE_NOTIFICATION, WEBHOOK_INACTIVE_NOTIFICATION, WEBHOOK_TRACK_NOTIFICATION, WEBHOOK_SONG_NOTIFICATION, WEBHOOK_SONG_ON_LOOP_NOTIFICATION, WEBHOOK_ERROR_NOTIFICATION, WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION
    if args.webhook_provider is not None:
        WEBHOOK_PROVIDER = str(args.webhook_provider)
    if args.webhook_url is not None:
        if not validate_webhook_url(args.webhook_url):
            parser.error("--webhook-url must contain a complete HTTPS link without embedded credentials")
        WEBHOOK_URL = str(args.webhook_url).strip()
        record_secret_source("WEBHOOK_URL", "command line")
        WEBHOOK_ENABLED = True
    if args.webhook_enabled is not None:
        WEBHOOK_ENABLED = args.webhook_enabled
    if args.webhook_active is True:
        WEBHOOK_ENABLED = True
        WEBHOOK_ACTIVE_NOTIFICATION = True
    if args.webhook_inactive is True:
        WEBHOOK_ENABLED = True
        WEBHOOK_INACTIVE_NOTIFICATION = True
    if args.webhook_track is True:
        WEBHOOK_ENABLED = True
        WEBHOOK_TRACK_NOTIFICATION = True
    if args.webhook_song_changes is True:
        WEBHOOK_ENABLED = True
        WEBHOOK_SONG_NOTIFICATION = True
    if args.webhook_loop is True:
        WEBHOOK_ENABLED = True
        WEBHOOK_SONG_ON_LOOP_NOTIFICATION = True
    if args.webhook_errors is not None:
        WEBHOOK_ERROR_NOTIFICATION = args.webhook_errors
        if args.webhook_errors:
            WEBHOOK_ENABLED = True
    if args.webhook_scrobble_health is not None:
        WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION = args.webhook_scrobble_health
        if args.webhook_scrobble_health:
            WEBHOOK_ENABLED = True
    if args.webhook_provider is None:
        detected_provider = detect_webhook_provider(WEBHOOK_URL)
        configured_provider = normalized_webhook_provider()
        if detected_provider and detected_provider != configured_provider:
            WEBHOOK_PROVIDER = detected_provider
            # The built-in default is not a choice anyone made, so detection there is the documented behaviour
            # rather than a mismatch. Only a provider the configuration actually sets is worth warning about
            if "WEBHOOK_PROVIDER" in CONFIGURED_SETTING_NAMES:
                print(f"* Warning: Configured webhook provider did not match the URL. Using {webhook_provider_display_name(detected_provider)}.")
            else:
                verbose_print(f"Webhook provider detected from the URL: {webhook_provider_display_name(detected_provider)}")


# Resolves one monitoring mode from config plus an optional command-line selection
def select_monitor_mode(configured_mode: str, cli_mode: Optional[str] = None) -> str:
    selected_mode = cli_mode or str(configured_mode).strip()
    if selected_mode not in ("friend_activity", "scrobble_health"):
        raise ValueError(f"MONITOR_MODE must be friend_activity or scrobble_health, not {selected_mode!r}")
    return selected_mode


# Applies diagnostic flags both before config error reporting and after config precedence resolution
def apply_diagnostic_cli_overrides(args: argparse.Namespace) -> None:
    global DEBUG_MODE, VERBOSE_MODE
    if args.debug_mode is not None:
        DEBUG_MODE = args.debug_mode
    if args.verbose_mode is not None:
        VERBOSE_MODE = args.verbose_mode


# Parses command-line options then starts the selected command or monitoring mode
def main():
    global FRIEND_ACTIVITY_BACKEND
    global CLI_CONFIG_PATH, DOTENV_FILE, LIVENESS_REMINDER_SECONDS, LOGIN_REQUEST_BODY_FILE, CLIENTTOKEN_REQUEST_BODY_FILE, REFRESH_TOKEN, LOGIN_URL, USER_AGENT, DEVICE_ID, SYSTEM_ID, USER_URI_ID, SP_DC_COOKIE, CSV_FILE, MONITOR_LIST_FILE, FILE_SUFFIX, DISABLE_LOGGING, DEBUG_MODE, VERBOSE_MODE, SP_LOGFILE, ACTIVE_NOTIFICATION, INACTIVE_NOTIFICATION, TRACK_NOTIFICATION, SONG_NOTIFICATION, SONG_ON_LOOP_NOTIFICATION, ERROR_NOTIFICATION, SCROBBLE_HEALTH_NOTIFICATION, WEBHOOK_ENABLED, WEBHOOK_URL, WEBHOOK_ACTIVE_NOTIFICATION, WEBHOOK_INACTIVE_NOTIFICATION, WEBHOOK_TRACK_NOTIFICATION, WEBHOOK_SONG_NOTIFICATION, WEBHOOK_SONG_ON_LOOP_NOTIFICATION, WEBHOOK_ERROR_NOTIFICATION, WEBHOOK_SCROBBLE_HEALTH_NOTIFICATION, SPOTIFY_LIVE_CHECK_INTERVAL, SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL, SPOTIFY_LIVE_ERROR_INTERVAL, SPOTIFY_LIVE_INACTIVITY_CHECK, SPOTIFY_CHECK_INTERVAL, SPOTIFY_INACTIVITY_CHECK, SPOTIFY_ERROR_INTERVAL, SPOTIFY_DISAPPEARED_CHECK_INTERVAL, SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL, MONITOR_MODE, LASTFM_USERNAME, LASTFM_API_KEY, SPOTIFY_SCROBBLE_CLIENT_ID, SPOTIFY_SCROBBLE_REDIRECT_URI, SPOTIFY_SCROBBLE_REFRESH_TOKEN, SCROBBLE_HEALTH_CHECK_INTERVAL, SCROBBLE_HEALTH_DEAD_PERIOD, SCROBBLE_HEALTH_MIN_UNMATCHED, SCROBBLE_HEALTH_MATCH_WINDOW, SCROBBLE_HEALTH_LOOKBACK, SCROBBLE_HEALTH_REPEAT_INTERVAL, SCROBBLE_HEALTH_STATE_FILE, TRACK_SONGS, SMTP_PASSWORD, stdout_bck, APP_VERSION, CPU_ARCH, OS_BUILD, PLATFORM, OS_MAJOR, OS_MINOR, CLIENT_MODEL, TOKEN_SOURCE, pyotp, USER_AGENT, FLAG_FILE, TRUNCATE_CHARS, SP_APP_TOKENS_FILE, SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET, NTFY_IMAGES, NTFY_SHORT, COLORED_OUTPUT, COMPACT_VIEW, COLOR_THEME, EXPORTED_ENVIRONMENT_KEYS, CONFIG_DISCOVERY_DISABLED

    if "--generate-config" in sys.argv and "--setup" not in sys.argv and "--setup-scrobble-health" not in sys.argv and "--authorize-scrobble-health" not in sys.argv and "--set-sp-dc" not in sys.argv and "--set-lastfm-credentials" not in sys.argv and "--set-smtp-password" not in sys.argv and "--set-webhook-url" not in sys.argv:
        config_content = generate_config_with_current_values()
        # Check if a filename was provided after --generate-config
        try:
            idx = sys.argv.index("--generate-config")
            if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith("-"):
                # Write directly to file (bypasses PowerShell UTF-16 encoding issue on Windows)
                output_file = sys.argv[idx + 1]
                try:
                    backup_path, written = write_generated_config(output_file, config_content, force="--force" in sys.argv)
                except ConfigExistsError as exc:
                    print_recovery_error(context="file.exists", detail=str(exc))
                    sys.exit(1)
                except Exception as exc:
                    print_recovery_error(exc, "file_write", detail=f"Config file '{output_file}' could not be written: {exc}")
                    sys.exit(1)
                if not written:
                    print("Config was not replaced. The existing file is unchanged")
                    sys.exit(1)
                print(f"Config written to: {Path(output_file).expanduser()}")
                if backup_path:
                    print(f"Backup written to: {backup_path}")
                sys.exit(0)
        except (ValueError, IndexError):
            pass
        # No filename provided - write to stdout using buffer to ensure UTF-8
        sys.stdout.buffer.write(config_content.encode("utf-8"))
        sys.stdout.buffer.flush()
        sys.exit(0)

    if "--version" in sys.argv and "--setup" not in sys.argv and "--setup-scrobble-health" not in sys.argv and "--authorize-scrobble-health" not in sys.argv and "--set-sp-dc" not in sys.argv and "--set-lastfm-credentials" not in sys.argv and "--set-webhook-url" not in sys.argv:
        print(f"{os.path.basename(sys.argv[0])} v{VERSION}")
        sys.exit(0)

    stdout_bck = sys.stdout

    # The screen clear and the startup banner both run before arguments are parsed, so the few config
    # settings that decide them are read here too. Otherwise COLORED_OUTPUT = False in a config file
    # would still colour the banner
    apply_early_output_config()

    # Initialise colour handling based on CLI args (early check) and terminal capabilities
    if "--no-color" in sys.argv:
        globals()["COLORED_OUTPUT"] = False

    init_color_output(stdout_bck)

    if not isinstance(sys.stdout, TerminalStream):
        sys.stdout = TerminalStream(sys.stdout)

    # Read straight from sys.argv because argparse has not run yet, and the screen is cleared before it does
    if "--debug" in sys.argv:
        DEBUG_MODE = True
    if CLEAR_SCREEN and DEBUG_MODE:
        debug_print("Terminal screen clear skipped because debug mode is active")
    clear_screen(CLEAR_SCREEN and not keep_terminal_history() and not DEBUG_MODE)

    print_startup_banner()

    parser = ColoredHelpParser(
        prog="spotify_monitor",
        description=("Monitor Spotify friend activity or verify that Spotify plays reach Last.fm [ https://github.com/misiektoja/spotify_monitor/ ]"), formatter_class=argparse.RawTextHelpFormatter,
        epilog=_build_help_epilog(), **argparse_color_kwargs()
    )

    # Positional
    parser.add_argument(
        "user_id",
        nargs="?",
        metavar="SPOTIFY_USER_URI_ID",
        help="Spotify user ID, spotify:user URI or open.spotify.com profile URL for friend activity mode",
        type=str
    )

    # Version, just to list in help, it is handled earlier
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show the Spotify Monitor version and exit"
    )

    # Configuration & dotenv files
    conf = parser.add_argument_group("Configuration & dotenv files")
    conf.add_argument(
        "--setup",
        action="store_true",
        help="Run the guided setup and write a ready-to-run configuration",
    )
    conf.add_argument(
        "--setup-scrobble-health",
        dest="setup_scrobble_health",
        action="store_true",
        help="Run the focused Spotify-to-Last.fm scrobble health setup wizard",
    )
    conf.add_argument(
        "--authorize-scrobble-health",
        dest="authorize_scrobble_health",
        action="store_true",
        help="Authorize or reauthorize the user-owned Spotify app used by scrobble health mode",
    )
    conf.add_argument(
        "--set-sp-dc",
        dest="set_sp_dc",
        action="store_true",
        help="Privately validate and save SP_DC_COOKIE through a hidden prompt",
    )
    conf.add_argument(
        "--set-lastfm-credentials",
        dest="set_lastfm_credentials",
        action="store_true",
        help="Save LASTFM_API_KEY through a hidden prompt",
    )
    conf.add_argument(
        "--set-smtp-password",
        dest="set_smtp_password",
        action="store_true",
        help="Enter the SMTP password privately, check it against the mail server and save it to the dotenv file",
    )
    conf.add_argument(
        "--set-webhook-url",
        dest="set_webhook_url",
        action="store_true",
        help="Save a Discord or ntfy webhook URL through a hidden prompt",
    )
    conf.add_argument(
        "--config-file",
        dest="config_file",
        metavar="PATH",
        help="Path to a config file (mode-specific auto-search if omitted, disable with 'none')",
    )
    conf.add_argument(
        "--generate-config",
        dest="generate_config",
        nargs="?",
        const=True,
        metavar="FILENAME",
        help="Print default config template and exit (on Windows PowerShell, specify a filename to avoid redirect encoding issues)",
    )
    conf.add_argument(
        "--env-file",
        dest="env_file",
        metavar="PATH",
        help="Path to a dotenv file (mode-specific auto-search if omitted, disable with 'none')",
    )
    conf.add_argument(
        "--doctor",
        dest="doctor",
        action="store_true",
        help="Run read-only preflight checks and report what is ready and what is not",
    )

    monitor_mode_options = parser.add_argument_group("Monitoring mode")
    monitor_mode_options.add_argument(
        "--friend-activity-backend",
        choices=["listening_activity", "buddylist"],
        help="Select the Friend Activity source for this run (default: saved setting or listening_activity)",
    )
    monitor_mode_options.add_argument(
        "--monitor-mode",
        dest="monitor_mode",
        choices=["friend_activity", "scrobble_health"],
        help="Select the monitoring mode for this run (default: saved mode or friend_activity)",
    )
    monitor_mode_options.add_argument(
        "--lastfm-username",
        dest="lastfm_username",
        metavar="USERNAME",
        help="Last.fm profile to compare in scrobble_health mode",
    )
    monitor_mode_options.add_argument(
        "--lastfm-api-key",
        dest="lastfm_api_key",
        metavar="API_KEY",
        help="Last.fm API key for this run (may remain in shell history)",
    )
    monitor_mode_options.add_argument(
        "--scrobble-client-id",
        dest="scrobble_client_id",
        metavar="CLIENT_ID",
        help="Spotify Developer app Client ID for scrobble health mode",
    )
    monitor_mode_options.add_argument(
        "--scrobble-redirect-uri",
        dest="scrobble_redirect_uri",
        metavar="URI",
        help="Spotify Developer app redirect URI for scrobble health authorization",
    )
    monitor_mode_options.add_argument(
        "--scrobble-refresh-token",
        dest="scrobble_refresh_token",
        metavar="TOKEN",
        help="Spotify recent-play refresh token for this run (may remain in shell history)",
    )

    # Token source
    parser.add_argument(
        "--token-source",
        dest="token_source",
        choices=["cookie", "client"],
        help="Method to obtain Spotify access token: 'cookie' (via sp_dc cookie) or 'client' (via desktop client login protobuf)"
    )

    # Auth details used when token source is set to cookie
    cookie_auth = parser.add_argument_group("Auth details for 'cookie' token source")
    cookie_auth.add_argument(
        "-u", "--spotify-dc-cookie",
        dest="spotify_dc_cookie",
        metavar="SP_DC_COOKIE",
        type=str,
        help="Spotify sp_dc cookie"
    )

    # Browser cookie import
    browser_import = parser.add_argument_group("Browser sp_dc import")
    browser_import.add_argument(
        "--import-browser-cookie",
        action="store_true",
        help="Import, validate and save Spotify sp_dc from a supported browser"
    )
    browser_import.add_argument(
        "--browser",
        choices=list(IMPORT_BROWSERS),
        default=None,
        help="Browser source: firefox (default), chrome, brave or chromium"
    )
    browser_import.add_argument(
        "--browser-profile",
        metavar="PROFILE",
        help="Firefox friendly profile name or Chromium profile directory"
    )
    browser_import.add_argument(
        "--cookie-file",
        metavar="PATH",
        help="Advanced explicit browser cookie database override"
    )
    browser_import.add_argument(
        "--force",
        action="store_true",
        help="Replace without a prompt: the saved SP_DC_COOKIE here, or an existing file with --generate-config"
    )

    # Auth details used when token source is set to client
    client_auth = parser.add_argument_group("Auth details for 'client' token source")
    client_auth.add_argument(
        "-w", "--login-request-body-file",
        dest="login_request_body_file",
        metavar="PROTOBUF_FILENAME",
        help="Read device_id, system_id, user_uri_id and refresh_token from binary Protobuf login file"
    )

    client_auth.add_argument(
        "-z", "--clienttoken-request-body-file",
        dest="clienttoken_request_body_file",
        metavar="PROTOBUF_FILENAME",
        # help="Read app_version, cpu_arch, os_build, platform, os_major, os_minor and client_model from binary Protobuf client token file"
        help=argparse.SUPPRESS
    )

    # Optional OAuth app credentials preserve the legacy Web API metadata path when it remains available
    oauth_app_auth = parser.add_argument_group("Optional OAuth app credentials for legacy metadata calls")
    oauth_app_auth.add_argument(
        "-r", "--oauth-app-creds",
        dest="oauth_app_creds",
        metavar='SPOTIFY_APP_CLIENT_ID:SPOTIFY_APP_CLIENT_SECRET',
        help="Optional Spotify OAuth app credentials for legacy metadata calls - specify both values as SPOTIFY_APP_CLIENT_ID:SPOTIFY_APP_CLIENT_SECRET"
    )

    # Notifications
    notify = parser.add_argument_group("Email notifications")
    notify.add_argument(
        "-a", "--notify-active",
        dest="notify_active",
        action="store_true",
        default=None,
        help="Email when user becomes active"
    )
    notify.add_argument(
        "-i", "--notify-inactive",
        dest="notify_inactive",
        action="store_true",
        default=None,
        help="Email when user goes inactive"
    )
    notify.add_argument(
        "-t", "--notify-track",
        dest="notify_track",
        action="store_true",
        default=None,
        help="Email when a monitored track/playlist/album plays"
    )
    notify.add_argument(
        "-j", "--notify-song-changes",
        dest="notify_song_changes",
        action="store_true",
        default=None,
        help="Email on every song change"
    )
    notify.add_argument(
        "-x", "--notify-loop",
        dest="notify_loop",
        action="store_true",
        default=None,
        help="Email when user plays a song on loop"
    )
    notify.add_argument(
        "-e", "--no-error-notify",
        dest="notify_errors",
        action="store_false",
        default=None,
        help="Disable email on errors and the recovery alert that follows"
    )
    scrobble_health_toggle = notify.add_mutually_exclusive_group()
    scrobble_health_toggle.add_argument(
        "--notify-scrobble-health",
        dest="notify_scrobble_health",
        action="store_true",
        default=None,
        help="Email when scrobbles are missing or start appearing again (scrobble health mode)"
    )
    scrobble_health_toggle.add_argument(
        "--no-scrobble-health-notify",
        dest="notify_scrobble_health",
        action="store_false",
        default=None,
        help="Disable email when scrobbles are missing or start appearing again (scrobble health mode)"
    )
    notify.add_argument(
        "--send-test-email",
        dest="send_test_email",
        action="store_true",
        help="Send test email to verify SMTP settings"
    )

    webhook_notify = parser.add_argument_group("Webhook notifications")
    webhook_toggle = webhook_notify.add_mutually_exclusive_group()
    webhook_toggle.add_argument(
        "--webhook",
        dest="webhook_enabled",
        action="store_true",
        default=None,
        help="Enable the configured webhook alerts"
    )
    webhook_toggle.add_argument(
        "--no-webhook",
        dest="webhook_enabled",
        action="store_false",
        default=None,
        help="Disable the configured webhook alerts"
    )
    webhook_notify.add_argument(
        "--webhook-url",
        dest="webhook_url",
        metavar="URL",
        type=str,
        help="Use one Discord webhook or ntfy topic URL for this run (may remain in shell history)"
    )
    webhook_notify.add_argument(
        "--webhook-provider",
        dest="webhook_provider",
        choices=("discord", "ntfy"),
        help="Webhook request format for this run (default: configured provider)"
    )
    webhook_notify.add_argument(
        "--webhook-active",
        dest="webhook_active",
        action="store_true",
        default=None,
        help="Send a webhook alert when the user becomes active"
    )
    webhook_notify.add_argument(
        "--webhook-inactive",
        dest="webhook_inactive",
        action="store_true",
        default=None,
        help="Send a webhook alert when the user goes inactive"
    )
    webhook_notify.add_argument(
        "--webhook-track",
        dest="webhook_track",
        action="store_true",
        default=None,
        help="Send a webhook alert when a monitored track, playlist or album plays"
    )
    webhook_notify.add_argument(
        "--webhook-song-changes",
        dest="webhook_song_changes",
        action="store_true",
        default=None,
        help="Send a webhook alert on every song change"
    )
    webhook_notify.add_argument(
        "--webhook-loop",
        dest="webhook_loop",
        action="store_true",
        default=None,
        help="Send a webhook alert when the user plays a song on loop"
    )
    webhook_error_toggle = webhook_notify.add_mutually_exclusive_group()
    webhook_error_toggle.add_argument(
        "--webhook-errors",
        dest="webhook_errors",
        action="store_true",
        default=None,
        help="Send webhook alerts when monitoring has a problem and the recovery alert that follows"
    )
    webhook_error_toggle.add_argument(
        "--no-webhook-error-notify",
        dest="webhook_errors",
        action="store_false",
        default=None,
        help="Disable webhook alerts when monitoring has a problem and the recovery alert that follows"
    )
    webhook_scrobble_health_toggle = webhook_notify.add_mutually_exclusive_group()
    webhook_scrobble_health_toggle.add_argument(
        "--webhook-scrobble-health",
        dest="webhook_scrobble_health",
        action="store_true",
        default=None,
        help="Send a webhook alert when scrobbles are missing or start appearing again (scrobble health mode)"
    )
    webhook_scrobble_health_toggle.add_argument(
        "--no-webhook-scrobble-health-notify",
        dest="webhook_scrobble_health",
        action="store_false",
        default=None,
        help="Disable webhook alerts when scrobbles are missing or start appearing again (scrobble health mode)"
    )
    webhook_notify.add_argument(
        "--send-test-webhook",
        dest="send_test_webhook",
        action="store_true",
        help="Send one test webhook without starting monitoring"
    )

    # Intervals & timers
    times = parser.add_argument_group("Intervals & timers")
    times.add_argument(
        "-c", "--check-interval",
        dest="check_interval",
        metavar="SECONDS",
        type=int,
        help="Time between monitoring checks, in seconds"
    )
    times.add_argument(
        "-k", "--active-check-interval",
        dest="active_check_interval",
        metavar="SECONDS",
        type=int,
        help="Time between checks while a live listening session is open, in seconds (live backend only)"
    )
    times.add_argument(
        "-o", "--offline-timer",
        dest="offline_timer",
        metavar="SECONDS",
        type=int,
        help="Time required to mark inactive user as offline, in seconds"
    )
    times.add_argument(
        "-m", "--disappeared-timer",
        dest="disappeared_timer",
        metavar="SECONDS",
        type=int,
        help="Wait time between checks while the user is not visible, in seconds"
    )
    times.add_argument(
        "--scrobble-check-interval",
        dest="scrobble_check_interval",
        metavar="SECONDS",
        type=int,
        help="Time between Spotify-to-Last.fm comparisons",
    )
    times.add_argument(
        "--scrobble-dead-period",
        dest="scrobble_dead_period",
        metavar="SECONDS",
        type=int,
        help="Age required for the oldest missing play before a missing-scrobble alert",
    )
    times.add_argument(
        "--scrobble-min-unmatched",
        dest="scrobble_min_unmatched",
        metavar="PLAYS",
        type=int,
        help="Consecutive missing completed plays required for a missing-scrobble alert",
    )
    times.add_argument(
        "--scrobble-match-window",
        dest="scrobble_match_window",
        metavar="SECONDS",
        type=int,
        help="Maximum timestamp difference when matching the same track",
    )
    times.add_argument(
        "--scrobble-lookback",
        dest="scrobble_lookback",
        metavar="SECONDS",
        type=int,
        help="Recent Spotify and Last.fm history included in each comparison",
    )
    times.add_argument(
        "--scrobble-repeat-interval",
        dest="scrobble_repeat_interval",
        metavar="SECONDS",
        type=int,
        help="Minimum reminder interval while recent missing plays meet the alert threshold, use 0 to disable",
    )

    # Listing
    listing = parser.add_argument_group("User information & listing")
    listing.add_argument(
        "-l", "--list-friends",
        dest="list_friends",
        action="store_true",
        help="List Spotify friends with their last listened track"
    )

    # Features & output
    opts = parser.add_argument_group("Features & output")
    opts.add_argument(
        "-g", "--track-in-spotify",
        dest="track_in_spotify",
        action="store_true",
        default=None,
        help="Auto-play each listened song in your Spotify client"
    )
    opts.add_argument(
        "-b", "--csv-file",
        dest="csv_file",
        metavar="CSV_FILE",
        type=str,
        help="Write every listened track to CSV file"
    )
    opts.add_argument(
        "-s", "--monitor-list",
        dest="monitor_list",
        metavar="TRACKS_FILE",
        type=str,
        help="Filename with Spotify tracks/playlists/albums to alert on"
    )
    opts.add_argument(
        "--flag-file",
        dest="flag_file",
        metavar="PATH",
        help="Path to flag file that is created when the user is active and deleted when inactive",
    )
    opts.add_argument(
        "--scrobble-state-file",
        dest="scrobble_state_file",
        metavar="PATH",
        help="File used to preserve scrobble health alert state across restarts",
    )
    opts.add_argument(
        "--user-agent",
        dest="user_agent",
        metavar="USER_AGENT",
        type=str,
        help="Specify a custom user agent for Spotify API requests; leave empty to auto-generate it"
    )
    opts.add_argument(
        "-y", "--file-suffix",
        dest="file_suffix",
        metavar="SUFFIX",
        type=str,
        help="File suffix to append to output filenames instead of Spotify user URI ID"
    )
    opts.add_argument(
        "-d", "--disable-logging",
        dest="disable_logging",
        action="store_true",
        default=None,
        help="Disable logging to spotify_monitor_<user_uri_id/file_suffix>.log"
    )
    opts.add_argument(
        "--no-color",
        dest="no_color",
        action="store_true",
        default=None,
        help="Disable coloured output in the terminal"
    )
    opts.add_argument(
        "--compact-view",
        dest="compact_view",
        action="store_true",
        default=None,
        help="Show one line per song on screen and keep the full output in the log file"
    )
    opts.add_argument(
        "--debug",
        dest="debug_mode",
        action="store_true",
        default=None,
        help="Enable debug mode for technical logging"
    )
    opts.add_argument(
        "--verbose",
        dest="verbose_mode",
        action="store_true",
        default=None,
        help="Show rare operational events plus the complete startup summary"
    )
    opts.add_argument(
        "--truncate",
        dest="truncate",
        metavar="N",
        type=int,
        help="Max characters per screen line (not log), use 999 to auto-detect terminal width, ignored if -d is set"
    )

    args = parser.parse_args()

    apply_diagnostic_cli_overrides(args)

    if args.set_lastfm_credentials:
        conflicts = []
        argument_index = 1
        while argument_index < len(sys.argv):
            argument = sys.argv[argument_index]
            if argument == "--set-lastfm-credentials":
                argument_index += 1
                continue
            if argument in ("--config-file", "--env-file"):
                argument_index += 2
                continue
            if argument.startswith("--config-file=") or argument.startswith("--env-file="):
                argument_index += 1
                continue
            conflicts.append(argument if argument.startswith("-") else "SPOTIFY_USER_URI_ID")
            argument_index += 1
        if conflicts:
            parser.error("--set-lastfm-credentials cannot be combined with " + ", ".join(conflicts))
        if args.env_file is not None and args.env_file.casefold() == "none":
            parser.error("--set-lastfm-credentials requires a writable dotenv destination and cannot use --env-file none")
        try:
            run_set_lastfm_credentials(env_file=args.env_file, config_path=args.config_file)
        except (LastfmConfigurationError, RecoveryError) as exc:
            print_recovery_error(exc, "set_lastfm_credentials")
            sys.exit(1)
        sys.exit(0)

    if args.setup_scrobble_health:
        setup_scrobble_conflicts = []
        argument_index = 1
        while argument_index < len(sys.argv):
            argument = sys.argv[argument_index]
            if argument == "--setup-scrobble-health":
                argument_index += 1
                continue
            if argument in ("--config-file", "--env-file"):
                argument_index += 2
                continue
            if argument.startswith("--config-file=") or argument.startswith("--env-file="):
                argument_index += 1
                continue
            setup_scrobble_conflicts.append(argument if argument.startswith("-") else "SPOTIFY_USER_URI_ID")
            argument_index += 1
        if setup_scrobble_conflicts:
            parser.error("--setup-scrobble-health cannot be combined with " + ", ".join(setup_scrobble_conflicts))
        if args.config_file is not None and args.config_file.casefold() == "none":
            print(render_recovery_error(RecoveryError(setup_destination_advice("--config-file", "--setup-scrobble-health", SCROBBLE_HEALTH_CONFIG_FILENAME, SCROBBLE_HEALTH_DOTENV_FILENAME))))
            sys.exit(1)
        if args.env_file is not None and args.env_file.casefold() == "none":
            print(render_recovery_error(RecoveryError(setup_destination_advice("--env-file", "--setup-scrobble-health", SCROBBLE_HEALTH_CONFIG_FILENAME, SCROBBLE_HEALTH_DOTENV_FILENAME))))
            sys.exit(1)
        run_scrobble_health_setup_wizard(args.config_file, args.env_file)
        sys.exit(0)

    if args.authorize_scrobble_health:
        authorize_scrobble_conflicts = []
        argument_index = 1
        while argument_index < len(sys.argv):
            argument = sys.argv[argument_index]
            if argument == "--authorize-scrobble-health":
                argument_index += 1
                continue
            if argument in ("--config-file", "--env-file", "--scrobble-client-id", "--scrobble-redirect-uri"):
                argument_index += 2
                continue
            if any(argument.startswith(f"{option}=") for option in ("--config-file", "--env-file", "--scrobble-client-id", "--scrobble-redirect-uri")):
                argument_index += 1
                continue
            authorize_scrobble_conflicts.append(argument if argument.startswith("-") else "SPOTIFY_USER_URI_ID")
            argument_index += 1
        if authorize_scrobble_conflicts:
            parser.error("--authorize-scrobble-health cannot be combined with " + ", ".join(authorize_scrobble_conflicts))
        if args.env_file is not None and args.env_file.casefold() == "none":
            parser.error("--authorize-scrobble-health requires a writable dotenv destination and cannot use --env-file none")

    if args.set_sp_dc:
        set_sp_dc_conflicts = []
        conflict_values = (
            (args.user_id, "SPOTIFY_USER_URI_ID"),
            (args.setup, "--setup"),
            (args.authorize_scrobble_health, "--authorize-scrobble-health"),
            (args.set_webhook_url, "--set-webhook-url"),
            (args.doctor, "--doctor"),
            (args.version, "--version"),
            (args.generate_config, "--generate-config"),
            (args.import_browser_cookie, "--import-browser-cookie"),
            (args.send_test_email, "--send-test-email"),
            (args.send_test_webhook, "--send-test-webhook"),
            (args.list_friends, "--list-friends"),
            (args.token_source, "--token-source"),
            (args.friend_activity_backend, "--friend-activity-backend"),
            (args.spotify_dc_cookie, "--spotify-dc-cookie"),
            (args.login_request_body_file, "--login-request-body-file"),
            (args.clienttoken_request_body_file, "--clienttoken-request-body-file"),
            (args.oauth_app_creds, "--oauth-app-creds"),
            (args.webhook_url, "--webhook-url"),
            (args.webhook_provider, "--webhook-provider"),
            (args.check_interval, "--check-interval"),
            (args.active_check_interval, "--active-check-interval"),
            (args.offline_timer, "--offline-timer"),
            (args.disappeared_timer, "--disappeared-timer"),
            (args.monitor_mode, "--monitor-mode"),
            (args.lastfm_username, "--lastfm-username"),
            (args.lastfm_api_key, "--lastfm-api-key"),
            (args.scrobble_client_id, "--scrobble-client-id"),
            (args.scrobble_redirect_uri, "--scrobble-redirect-uri"),
            (args.scrobble_refresh_token, "--scrobble-refresh-token"),
            (args.scrobble_check_interval, "--scrobble-check-interval"),
            (args.scrobble_dead_period, "--scrobble-dead-period"),
            (args.scrobble_min_unmatched, "--scrobble-min-unmatched"),
            (args.scrobble_match_window, "--scrobble-match-window"),
            (args.scrobble_lookback, "--scrobble-lookback"),
            (args.scrobble_repeat_interval, "--scrobble-repeat-interval"),
            (args.scrobble_state_file, "--scrobble-state-file"),
            (args.monitor_list, "--monitor-list"),
            (args.csv_file, "--csv-file"),
            (args.flag_file, "--flag-file"),
            (args.user_agent, "--user-agent"),
            (args.file_suffix, "--file-suffix"),
            (args.truncate, "--truncate"),
            (args.browser, "--browser"),
            (args.browser_profile, "--browser-profile"),
            (args.cookie_file, "--cookie-file"),
            (args.force, "--force"),
        )
        set_sp_dc_conflicts.extend(flag for value, flag in conflict_values if value is not None and value is not False)
        boolean_conflicts = ((args.notify_active, "--notify-active"), (args.notify_inactive, "--notify-inactive"), (args.notify_track, "--notify-track"), (args.notify_song_changes, "--notify-song-changes"), (args.notify_loop, "--notify-loop"), (args.notify_errors, "--no-error-notify"), (args.notify_scrobble_health, "--notify-scrobble-health/--no-scrobble-health-notify"), (args.webhook_enabled, "--webhook/--no-webhook"), (args.webhook_active, "--webhook-active"), (args.webhook_inactive, "--webhook-inactive"), (args.webhook_track, "--webhook-track"), (args.webhook_song_changes, "--webhook-song-changes"), (args.webhook_loop, "--webhook-loop"), (args.webhook_errors, "--webhook-errors/--no-webhook-error-notify"), (args.webhook_scrobble_health, "--webhook-scrobble-health/--no-webhook-scrobble-health-notify"), (args.track_in_spotify, "--track-in-spotify"), (args.disable_logging, "--disable-logging"), (args.debug_mode, "--debug"), (args.verbose_mode, "--verbose"))
        set_sp_dc_conflicts.extend(flag for value, flag in boolean_conflicts if value is not None)
        if set_sp_dc_conflicts:
            parser.error("--set-sp-dc cannot be combined with " + ", ".join(set_sp_dc_conflicts))
        if args.env_file is not None and args.env_file.casefold() == "none":
            parser.error("--set-sp-dc requires a writable dotenv destination and cannot use --env-file none")
        _prepare_early_command_config(args.config_file)
        try:
            run_set_sp_dc(env_file=args.env_file, config_path=args.config_file)
        except (BrowserCookieImportError, RecoveryError) as exc:
            print_recovery_error(exc, "set_sp_dc")
            sys.exit(1)
        sys.exit(0)

    if args.set_webhook_url:
        set_webhook_conflicts = []
        conflict_values = (
            (args.user_id, "SPOTIFY_USER_URI_ID"),
            (args.setup, "--setup"),
            (args.authorize_scrobble_health, "--authorize-scrobble-health"),
            (args.set_sp_dc, "--set-sp-dc"),
            (args.doctor, "--doctor"),
            (args.version, "--version"),
            (args.generate_config, "--generate-config"),
            (args.config_file, "--config-file"),
            (args.import_browser_cookie, "--import-browser-cookie"),
            (args.send_test_email, "--send-test-email"),
            (args.send_test_webhook, "--send-test-webhook"),
            (args.list_friends, "--list-friends"),
            (args.token_source, "--token-source"),
            (args.friend_activity_backend, "--friend-activity-backend"),
            (args.spotify_dc_cookie, "--spotify-dc-cookie"),
            (args.login_request_body_file, "--login-request-body-file"),
            (args.clienttoken_request_body_file, "--clienttoken-request-body-file"),
            (args.oauth_app_creds, "--oauth-app-creds"),
            (args.webhook_url, "--webhook-url"),
            (args.webhook_provider, "--webhook-provider"),
            (args.check_interval, "--check-interval"),
            (args.active_check_interval, "--active-check-interval"),
            (args.offline_timer, "--offline-timer"),
            (args.disappeared_timer, "--disappeared-timer"),
            (args.monitor_mode, "--monitor-mode"),
            (args.lastfm_username, "--lastfm-username"),
            (args.lastfm_api_key, "--lastfm-api-key"),
            (args.scrobble_client_id, "--scrobble-client-id"),
            (args.scrobble_redirect_uri, "--scrobble-redirect-uri"),
            (args.scrobble_refresh_token, "--scrobble-refresh-token"),
            (args.scrobble_check_interval, "--scrobble-check-interval"),
            (args.scrobble_dead_period, "--scrobble-dead-period"),
            (args.scrobble_min_unmatched, "--scrobble-min-unmatched"),
            (args.scrobble_match_window, "--scrobble-match-window"),
            (args.scrobble_lookback, "--scrobble-lookback"),
            (args.scrobble_repeat_interval, "--scrobble-repeat-interval"),
            (args.scrobble_state_file, "--scrobble-state-file"),
            (args.monitor_list, "--monitor-list"),
            (args.csv_file, "--csv-file"),
            (args.flag_file, "--flag-file"),
            (args.user_agent, "--user-agent"),
            (args.file_suffix, "--file-suffix"),
            (args.truncate, "--truncate"),
            (args.browser, "--browser"),
            (args.browser_profile, "--browser-profile"),
            (args.cookie_file, "--cookie-file"),
            (args.force, "--force"),
        )
        set_webhook_conflicts.extend(flag for value, flag in conflict_values if value is not None and value is not False)
        boolean_conflicts = ((args.notify_active, "--notify-active"), (args.notify_inactive, "--notify-inactive"), (args.notify_track, "--notify-track"), (args.notify_song_changes, "--notify-song-changes"), (args.notify_loop, "--notify-loop"), (args.notify_errors, "--no-error-notify"), (args.notify_scrobble_health, "--notify-scrobble-health/--no-scrobble-health-notify"), (args.webhook_enabled, "--webhook/--no-webhook"), (args.webhook_active, "--webhook-active"), (args.webhook_inactive, "--webhook-inactive"), (args.webhook_track, "--webhook-track"), (args.webhook_song_changes, "--webhook-song-changes"), (args.webhook_loop, "--webhook-loop"), (args.webhook_errors, "--webhook-errors/--no-webhook-error-notify"), (args.webhook_scrobble_health, "--webhook-scrobble-health/--no-webhook-scrobble-health-notify"), (args.track_in_spotify, "--track-in-spotify"), (args.disable_logging, "--disable-logging"), (args.debug_mode, "--debug"), (args.verbose_mode, "--verbose"))
        set_webhook_conflicts.extend(flag for value, flag in boolean_conflicts if value is not None)
        if set_webhook_conflicts:
            parser.error("--set-webhook-url cannot be combined with " + ", ".join(set_webhook_conflicts))
        if args.env_file is not None and args.env_file.casefold() == "none":
            parser.error("--set-webhook-url requires a writable dotenv destination and cannot use --env-file none")
        try:
            run_set_webhook_url(env_file=args.env_file)
        except (WebhookConfigurationError, RecoveryError) as exc:
            print_recovery_error(exc, "set_webhook_url")
            sys.exit(1)
        sys.exit(0)

    if args.setup:
        setup_conflicts = []
        conflict_values = (
            (args.doctor, "--doctor"),
            (args.version, "--version"),
            (args.generate_config, "--generate-config"),
            (args.import_browser_cookie, "--import-browser-cookie"),
            (args.authorize_scrobble_health, "--authorize-scrobble-health"),
            (args.set_sp_dc, "--set-sp-dc"),
            (args.set_webhook_url, "--set-webhook-url"),
            (args.send_test_email, "--send-test-email"),
            (args.send_test_webhook, "--send-test-webhook"),
            (args.list_friends, "--list-friends"),
            (args.token_source, "--token-source"),
            (args.friend_activity_backend, "--friend-activity-backend"),
            (args.spotify_dc_cookie, "--spotify-dc-cookie"),
            (args.login_request_body_file, "--login-request-body-file"),
            (args.clienttoken_request_body_file, "--clienttoken-request-body-file"),
            (args.oauth_app_creds, "--oauth-app-creds"),
            (args.webhook_url, "--webhook-url"),
            (args.webhook_provider, "--webhook-provider"),
            (args.check_interval, "--check-interval"),
            (args.active_check_interval, "--active-check-interval"),
            (args.offline_timer, "--offline-timer"),
            (args.disappeared_timer, "--disappeared-timer"),
            (args.monitor_mode, "--monitor-mode"),
            (args.lastfm_username, "--lastfm-username"),
            (args.lastfm_api_key, "--lastfm-api-key"),
            (args.scrobble_client_id, "--scrobble-client-id"),
            (args.scrobble_redirect_uri, "--scrobble-redirect-uri"),
            (args.scrobble_refresh_token, "--scrobble-refresh-token"),
            (args.scrobble_check_interval, "--scrobble-check-interval"),
            (args.scrobble_dead_period, "--scrobble-dead-period"),
            (args.scrobble_min_unmatched, "--scrobble-min-unmatched"),
            (args.scrobble_match_window, "--scrobble-match-window"),
            (args.scrobble_lookback, "--scrobble-lookback"),
            (args.scrobble_repeat_interval, "--scrobble-repeat-interval"),
            (args.scrobble_state_file, "--scrobble-state-file"),
            (args.monitor_list, "--monitor-list"),
            (args.csv_file, "--csv-file"),
            (args.flag_file, "--flag-file"),
            (args.user_agent, "--user-agent"),
            (args.file_suffix, "--file-suffix"),
            (args.truncate, "--truncate"),
        )
        setup_conflicts.extend(flag for value, flag in conflict_values if value is not None and value is not False)
        boolean_conflicts = ((args.notify_active, "--notify-active"), (args.notify_inactive, "--notify-inactive"), (args.notify_track, "--notify-track"), (args.notify_song_changes, "--notify-song-changes"), (args.notify_loop, "--notify-loop"), (args.notify_errors, "--no-error-notify"), (args.notify_scrobble_health, "--notify-scrobble-health/--no-scrobble-health-notify"), (args.webhook_enabled, "--webhook/--no-webhook"), (args.webhook_active, "--webhook-active"), (args.webhook_inactive, "--webhook-inactive"), (args.webhook_track, "--webhook-track"), (args.webhook_song_changes, "--webhook-song-changes"), (args.webhook_loop, "--webhook-loop"), (args.webhook_errors, "--webhook-errors/--no-webhook-error-notify"), (args.webhook_scrobble_health, "--webhook-scrobble-health/--no-webhook-scrobble-health-notify"), (args.track_in_spotify, "--track-in-spotify"), (args.disable_logging, "--disable-logging"), (args.debug_mode, "--debug"), (args.verbose_mode, "--verbose"))
        setup_conflicts.extend(flag for value, flag in boolean_conflicts if value is not None)
        import_conflicts = ((args.browser, "--browser"), (args.browser_profile, "--browser-profile"), (args.cookie_file, "--cookie-file"), (args.force, "--force"))
        setup_conflicts.extend(flag for value, flag in import_conflicts if value is not None and value is not False)
        if setup_conflicts:
            parser.error("--setup cannot be combined with " + ", ".join(setup_conflicts))
        if args.config_file is not None and args.config_file.casefold() == "none":
            print(render_recovery_error(RecoveryError(setup_destination_advice("--config-file"))))
            sys.exit(1)
        if args.env_file is not None and args.env_file.casefold() == "none":
            print(render_recovery_error(RecoveryError(setup_destination_advice("--env-file"))))
            sys.exit(1)
        run_setup_wizard(args.user_id, args.config_file, args.env_file)
        sys.exit(0)

    if args.doctor:
        conflicting_actions = []
        if args.import_browser_cookie:
            conflicting_actions.append("--import-browser-cookie")
        if args.send_test_email:
            conflicting_actions.append("--send-test-email")
        if args.send_test_webhook:
            conflicting_actions.append("--send-test-webhook")
        if args.list_friends:
            conflicting_actions.append("--list-friends")
        if conflicting_actions:
            parser.error("--doctor cannot be combined with " + ", ".join(conflicting_actions))

    if not args.import_browser_cookie:
        import_only_flags = []
        if args.browser is not None:
            import_only_flags.append("--browser")
        if args.browser_profile is not None:
            import_only_flags.append("--browser-profile")
        if args.cookie_file is not None:
            import_only_flags.append("--cookie-file")
        if args.force:
            import_only_flags.append("--force")
        if import_only_flags:
            parser.error(f"{', '.join(import_only_flags)} require --import-browser-cookie")

    doctor_startup_checks = []

    CONFIG_DISCOVERY_DISABLED = args.config_file is not None and args.config_file.casefold() == "none"
    if CONFIG_DISCOVERY_DISABLED:
        CLI_CONFIG_PATH = None
    elif args.config_file:
        CLI_CONFIG_PATH = os.path.expanduser(args.config_file)

    scrobble_health_cli_mode = args.monitor_mode == "scrobble_health" or args.authorize_scrobble_health
    cfg_path = None if CONFIG_DISCOVERY_DISABLED else (find_scrobble_health_config_file(CLI_CONFIG_PATH) if scrobble_health_cli_mode else find_config_file(CLI_CONFIG_PATH))

    if not cfg_path and CLI_CONFIG_PATH:
        advice = classify_recovery_error(context="config_missing", detail=f"Configuration file not found: {CLI_CONFIG_PATH}")
        if args.doctor:
            doctor_startup_checks.append(make_doctor_check("Configuration", "FAIL", advice.summary, advice.detail, advice))
        else:
            print(render_recovery_error(RecoveryError(advice)))
            sys.exit(1)

    if cfg_path:
        config_errors = []
        config_retired = []
        if not load_config_file(cfg_path, error_out=config_errors, report_errors=not args.doctor, retired_out=config_retired):
            if args.doctor:
                for advice in config_errors:
                    doctor_startup_checks.append(make_doctor_check("Configuration", "FAIL", advice.summary, advice.detail, advice))
            else:
                sys.exit(1)
        elif config_retired and args.doctor:
            retired_advice = make_recovery_advice("config.invalid", "Configuration file contains removed settings", recovery_fix_with_guide("Delete the listed settings from the configuration file", CONFIG_GUIDE_URL), False)
            doctor_startup_checks.append(make_doctor_check("Configuration", "WARN", retired_advice.summary, describe_retired_settings(config_retired, cfg_path), retired_advice))

    # Config loading can replace these globals, so reapply explicit flags to preserve CLI precedence
    apply_diagnostic_cli_overrides(args)
    if args.friend_activity_backend is not None:
        FRIEND_ACTIVITY_BACKEND = args.friend_activity_backend

    apply_tls_verification_setting()

    try:
        requested_monitor_mode = "scrobble_health" if args.authorize_scrobble_health else args.monitor_mode
        MONITOR_MODE = select_monitor_mode(MONITOR_MODE, requested_monitor_mode)
    except ValueError as exc:
        print_recovery_error(context="config_invalid", detail=str(exc))
        sys.exit(1)
    scrobble_health_mode = MONITOR_MODE == "scrobble_health"
    if not scrobble_health_mode and not args.doctor:
        try:
            spotify_activity_endpoint()
        except ValueError as exc:
            print_recovery_error(exc, "config_invalid")
            sys.exit(1)
    if args.lastfm_username is not None:
        LASTFM_USERNAME = args.lastfm_username
    scrobble_health_username = str(LASTFM_USERNAME).strip() if scrobble_health_mode else ""

    if len(sys.argv) == 1 and not TARGET_USER_URI_ID and not scrobble_health_username:
        print_welcome_screen()
        sys.exit(0 if sys.stdin.isatty() else 1)

    if args.import_browser_cookie:
        if args.token_source:
            TOKEN_SOURCE = args.token_source
        if not TOKEN_SOURCE:
            TOKEN_SOURCE = "cookie"
        if args.debug_mode is not None:
            DEBUG_MODE = args.debug_mode
        if args.user_agent:
            USER_AGENT = args.user_agent
        try:
            run_browser_cookie_import(browser=args.browser or "firefox", browser_profile=args.browser_profile, cookie_file=args.cookie_file, env_file=args.env_file, force=args.force, config_path=args.config_file, target=args.user_id, saved_target=TARGET_USER_URI_ID)
        except BrowserCookieImportError as exc:
            print_recovery_error(exc, "browser_import")
            sys.exit(1)
        sys.exit(0)

    target_user_id = scrobble_health_username or None
    if not args.list_friends and not args.send_test_email and not args.send_test_webhook and not args.doctor and not args.authorize_scrobble_health:
        if scrobble_health_mode:
            if args.user_id is not None:
                parser.error("The positional Spotify target cannot be used in scrobble_health mode")
            if not scrobble_health_username:
                parser.error("Scrobble health mode needs a Last.fm username or configured LASTFM_USERNAME")
            if any(character.isspace() or ord(character) < 32 for character in scrobble_health_username):
                parser.error("The Last.fm username cannot contain whitespace or control characters")
        else:
            try:
                target_user_id = resolve_target_user_id(args.user_id, TARGET_USER_URI_ID)
            except ValueError as exc:
                print_recovery_error(exc, "target_invalid")
                sys.exit(1)

    prepare_configured_paths(args)

    if args.env_file:
        DOTENV_FILE = os.path.expanduser(args.env_file)
    else:
        if DOTENV_FILE:
            DOTENV_FILE = os.path.expanduser(DOTENV_FILE)

    # An empty export is treated as absent, so a stray "export NAME=" in a shell profile cannot blank a saved value.
    # It is dropped from the environment rather than only filtered here, since the loop that assigns the exported
    # values below reads os.getenv again and would otherwise overwrite what the config file or the dotenv file holds
    for environment_key in (*SECRET_KEYS, *ENVIRONMENT_SETTING_KEYS):
        if os.environ.get(environment_key) == "":
            os.environ.pop(environment_key)
    EXPORTED_ENVIRONMENT_KEYS = frozenset(key for key in (*SECRET_KEYS, *ENVIRONMENT_SETTING_KEYS) if os.getenv(key))
    SECRET_SOURCES.clear()
    for secret in SECRET_KEYS:
        if doctor_secret_is_set(globals().get(secret)):
            record_secret_source(secret, "configuration file or command line")

    env_path = None
    if DOTENV_FILE and DOTENV_FILE.lower() == 'none':
        env_path = None
    else:
        try:
            from dotenv import find_dotenv

            if DOTENV_FILE:
                env_path = DOTENV_FILE
                if not os.path.isfile(env_path):
                    advice = classify_recovery_error(context="config_missing", detail=f"Dotenv file not found: {env_path}")
                    if args.doctor:
                        doctor_startup_checks.append(make_doctor_check("Configuration", "WARN", "The requested dotenv file was not found", advice.detail, advice))
                    elif not args.authorize_scrobble_health:
                        print(f"* Warning: dotenv file '{env_path}' does not exist\n")
                    env_path = None
                else:
                    apply_dotenv_mapping(read_dotenv_mapping(env_path), initialize_base=True)
            else:
                default_dotenv_filename = SCROBBLE_HEALTH_DOTENV_FILENAME if scrobble_health_mode else DEFAULT_DOTENV_FILENAME
                env_path = find_dotenv(filename=default_dotenv_filename) or None
                if env_path:
                    apply_dotenv_mapping(read_dotenv_mapping(env_path), initialize_base=True)
                    DOTENV_FILE = env_path
        except ImportError as exc:
            env_path = DOTENV_FILE if DOTENV_FILE else None
            advice = classify_recovery_error(exc, "dependency", "python-dotenv is required to load dotenv files")
            if args.doctor:
                doctor_startup_checks.append(make_doctor_check("Configuration", "FAIL", advice.summary, advice.detail, advice))
            elif env_path:
                print(render_recovery_error(RecoveryError(advice)))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            advice = classify_recovery_error(exc, "config_invalid", f"Dotenv file '{env_path}' could not be loaded: {exc}")
            if args.doctor:
                doctor_startup_checks.append(make_doctor_check("Configuration", "FAIL", "The dotenv file could not be loaded", advice.detail, advice))
            else:
                print(render_recovery_error(RecoveryError(advice)))
                sys.exit(1)

    for environment_key in (*SECRET_KEYS, *ENVIRONMENT_SETTING_KEYS):
        val = os.getenv(environment_key)
        if val is not None:
            globals()[environment_key] = val
            if environment_key in EXPORTED_ENVIRONMENT_KEYS and environment_key in SECRET_KEYS:
                record_secret_source(environment_key, "environment")

    if args.no_color is True:
        COLORED_OUTPUT = False

    if args.compact_view is True:
        COMPACT_VIEW = True

    # Re-initialise colour output to pick up COLORED_OUTPUT and any COLOR_THEME changes from the config file
    init_color_output(stdout_bck)

    if args.token_source:
        TOKEN_SOURCE = args.token_source

    if not TOKEN_SOURCE:
        TOKEN_SOURCE = "cookie"

    if args.user_agent:
        USER_AGENT = args.user_agent

    if not USER_AGENT:
        if TOKEN_SOURCE == "client":
            USER_AGENT = get_random_spotify_user_agent()
        else:
            USER_AGENT = get_random_user_agent()

    if args.spotify_dc_cookie:
        SP_DC_COOKIE = args.spotify_dc_cookie
        record_secret_source("SP_DC_COOKIE", "command line")
    if args.lastfm_api_key is not None:
        LASTFM_API_KEY = args.lastfm_api_key
        record_secret_source("LASTFM_API_KEY", "command line")
    if args.scrobble_client_id is not None:
        SPOTIFY_SCROBBLE_CLIENT_ID = args.scrobble_client_id
    if args.scrobble_redirect_uri is not None:
        SPOTIFY_SCROBBLE_REDIRECT_URI = args.scrobble_redirect_uri
    if args.scrobble_refresh_token is not None:
        SPOTIFY_SCROBBLE_REFRESH_TOKEN = args.scrobble_refresh_token
        record_secret_source("SPOTIFY_SCROBBLE_REFRESH_TOKEN", "command line")

    if args.login_request_body_file:
        LOGIN_REQUEST_BODY_FILE = os.path.expanduser(args.login_request_body_file)
    elif LOGIN_REQUEST_BODY_FILE:
        LOGIN_REQUEST_BODY_FILE = os.path.expanduser(LOGIN_REQUEST_BODY_FILE)

    if args.clienttoken_request_body_file:
        CLIENTTOKEN_REQUEST_BODY_FILE = os.path.expanduser(args.clienttoken_request_body_file)
    elif CLIENTTOKEN_REQUEST_BODY_FILE:
        CLIENTTOKEN_REQUEST_BODY_FILE = os.path.expanduser(CLIENTTOKEN_REQUEST_BODY_FILE)

    if args.oauth_app_creds:
        try:
            SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET = args.oauth_app_creds.split(":", 1)
            record_secret_source("SP_APP_CLIENT_ID", "command line")
            record_secret_source("SP_APP_CLIENT_SECRET", "command line")
        except ValueError as exc:
            print_recovery_error(exc, "config_invalid", detail="--oauth-app-creds must use SP_APP_CLIENT_ID:SP_APP_CLIENT_SECRET format")
            sys.exit(1)

    # The timing flags apply to the backend selected by the configuration or --friend-activity-backend
    if args.check_interval is not None:
        if live_activity_backend():
            SPOTIFY_LIVE_CHECK_INTERVAL = args.check_interval
        else:
            SPOTIFY_CHECK_INTERVAL = args.check_interval
    if args.active_check_interval is not None:
        SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL = args.active_check_interval
    if args.offline_timer is not None:
        if live_activity_backend():
            SPOTIFY_LIVE_INACTIVITY_CHECK = args.offline_timer
        else:
            SPOTIFY_INACTIVITY_CHECK = args.offline_timer
    if args.disappeared_timer is not None:
        if live_activity_backend():
            SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL = args.disappeared_timer
        else:
            SPOTIFY_DISAPPEARED_CHECK_INTERVAL = args.disappeared_timer
    for value, option in ((args.check_interval, "--check-interval"), (args.active_check_interval, "--active-check-interval"), (args.offline_timer, "--offline-timer"), (args.disappeared_timer, "--disappeared-timer"), (args.scrobble_check_interval, "--scrobble-check-interval"), (args.scrobble_dead_period, "--scrobble-dead-period"), (args.scrobble_min_unmatched, "--scrobble-min-unmatched"), (args.scrobble_match_window, "--scrobble-match-window"), (args.scrobble_lookback, "--scrobble-lookback")):
        if value is not None and value <= 0:
            parser.error(f"{option} must be greater than zero")
    if args.scrobble_repeat_interval is not None and args.scrobble_repeat_interval < 0:
        parser.error("--scrobble-repeat-interval must be zero or greater")
    if args.scrobble_check_interval is not None:
        SCROBBLE_HEALTH_CHECK_INTERVAL = args.scrobble_check_interval
    if args.scrobble_dead_period is not None:
        SCROBBLE_HEALTH_DEAD_PERIOD = args.scrobble_dead_period
    if args.scrobble_min_unmatched is not None:
        SCROBBLE_HEALTH_MIN_UNMATCHED = args.scrobble_min_unmatched
    if args.scrobble_match_window is not None:
        SCROBBLE_HEALTH_MATCH_WINDOW = args.scrobble_match_window
    if args.scrobble_lookback is not None:
        SCROBBLE_HEALTH_LOOKBACK = args.scrobble_lookback
    if args.scrobble_repeat_interval is not None:
        SCROBBLE_HEALTH_REPEAT_INTERVAL = args.scrobble_repeat_interval
    if args.scrobble_state_file is not None:
        SCROBBLE_HEALTH_STATE_FILE = args.scrobble_state_file
    if args.monitor_list:
        MONITOR_LIST_FILE = os.path.expanduser(args.monitor_list)
    elif MONITOR_LIST_FILE:
        MONITOR_LIST_FILE = os.path.expanduser(MONITOR_LIST_FILE)
    if args.csv_file:
        CSV_FILE = os.path.expanduser(args.csv_file)
    elif CSV_FILE:
        CSV_FILE = os.path.expanduser(CSV_FILE)
    try:
        ascii_log_separators_enabled()
    except ValueError as e:
        print_recovery_error(RecoveryError(make_recovery_advice("config.invalid", str(e), recovery_fix_with_guide('Set ASCII_LOG_SEPARATORS to "Auto", "On" or "Off"', TERMINAL_GUIDE_URL), False)))
        sys.exit(1)
    if args.disable_logging is True:
        DISABLE_LOGGING = True
    if args.file_suffix:
        FILE_SUFFIX = str(args.file_suffix)
    if args.notify_active is True:
        ACTIVE_NOTIFICATION = True
    if args.notify_inactive is True:
        INACTIVE_NOTIFICATION = True
    if args.notify_track is True:
        TRACK_NOTIFICATION = True
    if args.notify_song_changes is True:
        SONG_NOTIFICATION = True
    if args.notify_loop is True:
        SONG_ON_LOOP_NOTIFICATION = True
    if args.notify_errors is False:
        ERROR_NOTIFICATION = False
    if args.notify_scrobble_health is not None:
        SCROBBLE_HEALTH_NOTIFICATION = args.notify_scrobble_health
    apply_webhook_cli_overrides(args, parser)
    trace_unresolved_secrets()
    if args.track_in_spotify is True:
        TRACK_SONGS = True

    numeric_errors = runtime_configuration_errors()
    if numeric_errors and not args.doctor:
        print_recovery_error(RecoveryError(make_recovery_advice("config.invalid", "One or more numeric settings are invalid: " + "; ".join(numeric_errors), recovery_fix_with_guide("Use the documented positive interval and count values then retry", INTERVALS_GUIDE_URL), False, "Invalid numeric settings: " + "; ".join(numeric_errors))))
        sys.exit(1)
    boolean_errors = runtime_boolean_errors()
    if boolean_errors and not args.doctor:
        print_recovery_error(RecoveryError(make_recovery_advice("config.invalid", "One or more on/off settings are invalid: " + "; ".join(boolean_errors), recovery_fix_with_guide("Set the reported settings to True or False in the configuration file", CONFIG_GUIDE_URL), False, "Invalid on/off settings: " + "; ".join(boolean_errors))))
        sys.exit(1)

    if args.set_smtp_password:
        # Runs after the config file so the mail server it signs in to is the one monitoring would use
        smtp_password_conflicts = [flag for value, flag in ((args.setup, "--setup"), (args.setup_scrobble_health, "--setup-scrobble-health"), (args.authorize_scrobble_health, "--authorize-scrobble-health"), (args.set_sp_dc, "--set-sp-dc"), (args.set_lastfm_credentials, "--set-lastfm-credentials"), (args.set_webhook_url, "--set-webhook-url"), (args.doctor, "--doctor"), (args.generate_config, "--generate-config"), (args.import_browser_cookie, "--import-browser-cookie"), (args.send_test_email, "--send-test-email"), (args.send_test_webhook, "--send-test-webhook")) if value]
        if smtp_password_conflicts:
            parser.error("--set-smtp-password cannot be combined with " + ", ".join(smtp_password_conflicts))
        try:
            run_set_smtp_password(env_file=args.env_file or env_path, config_path=cfg_path or CLI_CONFIG_PATH)
        except RecoveryError as exc:
            print_recovery_error(exc, "smtp")
            sys.exit(1)
        sys.exit(0)

    if args.authorize_scrobble_health:
        try:
            run_authorize_scrobble_health(SPOTIFY_SCROBBLE_CLIENT_ID, SPOTIFY_SCROBBLE_REDIRECT_URI, env_file=env_path or DOTENV_FILE or None, config_path=cfg_path or active_config_path())
        except (BrowserCookieImportError, SpotifyScrobbleAuthorizationError, OSError, req.RequestException) as exc:
            print_recovery_error(exc, "authorize_scrobble_health")
            sys.exit(1)
        sys.exit(0)

    if args.doctor:
        doctor_config = cfg_path or CLI_CONFIG_PATH
        command_config = "none" if args.config_file is not None and args.config_file.casefold() == "none" else doctor_config
        command_env = "none" if args.env_file is not None and args.env_file.casefold() == "none" else env_path
        if scrobble_health_mode:
            doctor_exit = run_scrobble_health_doctor(scrobble_health_username, doctor_config, env_path, doctor_startup_checks)
        else:
            doctor_target = args.user_id if args.user_id is not None else TARGET_USER_URI_ID
            doctor_exit = run_doctor(doctor_target, doctor_config, env_path, doctor_startup_checks)
        if scrobble_health_mode:
            _wizard_print_scrobble_health_monitor_after_doctor(command_config, command_env, args.lastfm_username, args.scrobble_client_id, args.scrobble_redirect_uri, args.lastfm_api_key is not None, args.scrobble_refresh_token is not None, doctor_exit=doctor_exit, cli_args=args)
        else:
            _wizard_print_monitor_after_doctor(command_config, command_env, args.user_id, TARGET_USER_URI_ID, doctor_exit=doctor_exit, cli_args=args)
        sys.exit(doctor_exit)

    LIVENESS_REMINDER_SECONDS = LIVENESS_CHECK_INTERVAL if LIVENESS_CHECK_INTERVAL > 0 else 0

    if args.send_test_webhook:
        if not validate_webhook_url():
            print_recovery_error(context="webhook_config", detail="WEBHOOK_URL must contain a complete HTTPS link")
            sys.exit(1)
        print("* Sending a test webhook ...\n")
        if send_webhook("Spotify Monitor test webhook", "This test notification was sent by --send-test-webhook. Your webhook settings work.", "song", force=True, report_delivery=False) == 0:
            print("* Test webhook sent successfully !")
        else:
            sys.exit(1)
        sys.exit(0)

    try:
        import pyotp
    except ModuleNotFoundError as exc:
        print_recovery_error(exc, "dependency", detail="pyotp")
        sys.exit(1)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    if args.flag_file:
        FLAG_FILE = os.path.expanduser(args.flag_file)
    else:
        if FLAG_FILE:
            FLAG_FILE = os.path.expanduser(FLAG_FILE)
    if FLAG_FILE and not flag_file_delete():
        sys.exit(1)

    if not check_internet():
        sys.exit(1)

    if args.send_test_email:
        # Checked before the attempt is announced, so a mail server that was never usable is not reported as a failed send
        validation_error = validate_smtp_configuration()
        if validation_error is not None:
            print(render_recovery_error(RecoveryError(validation_error)))
            sys.exit(1)
        print("* Sending test email notification ...\n")
        if send_email("Spotify Monitor test email", "This test email was sent by --send-test-email. Your SMTP settings work.", "", SMTP_SSL, smtp_timeout=5, report_delivery=False) == 0:
            print("* Email sent successfully !")
        else:
            sys.exit(1)
        sys.exit(0)

    # Checked before the credentials, so a first run is told the simplest missing thing first. The friend listing
    # and the Protobuf decoding modes below finish without a target, so they stay exempt
    protobuf_decode_only = TOKEN_SOURCE == "client" and not scrobble_health_mode and bool(args.login_request_body_file or args.clienttoken_request_body_file)
    if not target_user_id and not args.list_friends and not protobuf_decode_only:
        print_recovery_error(context="target_missing")
        sys.exit(1)

    if scrobble_health_mode:
        if is_missing_or_placeholder(LASTFM_API_KEY):
            print_recovery_error(context="secret", detail="LASTFM_API_KEY is missing. Use --lastfm-api-key, an environment variable or a selected dotenv file.")
            sys.exit(1)
        try:
            SPOTIFY_SCROBBLE_CLIENT_ID = validate_spotify_scrobble_client_id(SPOTIFY_SCROBBLE_CLIENT_ID)
            SPOTIFY_SCROBBLE_REDIRECT_URI = validate_spotify_scrobble_redirect_uri(SPOTIFY_SCROBBLE_REDIRECT_URI)
        except SpotifyScrobbleAuthorizationError as exc:
            print_recovery_error(exc, "auth.scrobble_expired")
            sys.exit(1)
        if is_missing_or_placeholder(SPOTIFY_SCROBBLE_REFRESH_TOKEN):
            print_recovery_error(context="secret", detail="SPOTIFY_SCROBBLE_REFRESH_TOKEN is missing. Run --setup-scrobble-health or --authorize-scrobble-health.")
            sys.exit(1)
        if SCROBBLE_HEALTH_STATE_FILE:
            SCROBBLE_HEALTH_STATE_FILE = os.path.expanduser(SCROBBLE_HEALTH_STATE_FILE)

    elif TOKEN_SOURCE == "client":
        login_request_body_file_param = False
        if args.login_request_body_file:
            LOGIN_REQUEST_BODY_FILE = os.path.expanduser(args.login_request_body_file)
            login_request_body_file_param = True
        else:
            if LOGIN_REQUEST_BODY_FILE:
                LOGIN_REQUEST_BODY_FILE = os.path.expanduser(LOGIN_REQUEST_BODY_FILE)

        if LOGIN_REQUEST_BODY_FILE:
            if os.path.isfile(LOGIN_REQUEST_BODY_FILE):
                try:
                    DEVICE_ID, SYSTEM_ID, USER_URI_ID, REFRESH_TOKEN = parse_login_request_body_file(LOGIN_REQUEST_BODY_FILE)
                except Exception as e:
                    print_recovery_error(e, "file_read", detail=f"Login Protobuf file '{LOGIN_REQUEST_BODY_FILE}' cannot be processed: {e}")
                    sys.exit(1)
                else:
                    if not target_user_id and not args.list_friends and login_request_body_file_param:
                        print(f"* Login data correctly read from Protobuf file ({LOGIN_REQUEST_BODY_FILE}):")
                        print(" - Device ID:\t\t", DEVICE_ID)
                        print(" - System ID:\t\t", SYSTEM_ID)
                        print(" - User URI ID:\t\t", USER_URI_ID)
                        print(" - Refresh Token:\t", REFRESH_TOKEN, "\n")
                        sys.exit(0)
            else:
                print_recovery_error(FileNotFoundError(LOGIN_REQUEST_BODY_FILE), "file_read", detail=f"Login Protobuf file does not exist: {LOGIN_REQUEST_BODY_FILE}")
                sys.exit(1)

        vals = {
            "LOGIN_URL": LOGIN_URL,
            "USER_AGENT": USER_AGENT,
            "DEVICE_ID": DEVICE_ID,
            "SYSTEM_ID": SYSTEM_ID,
            "USER_URI_ID": USER_URI_ID,
            "REFRESH_TOKEN": REFRESH_TOKEN,
        }
        placeholders = {
            "DEVICE_ID": "your_spotify_app_device_id",
            "SYSTEM_ID": "your_spotify_app_system_id",
            "USER_URI_ID": "your_spotify_user_uri_id",
            "REFRESH_TOKEN": "your_spotify_app_refresh_token",
        }

        bad = [
            f"{k} {'missing' if not v else 'is placeholder'}"
            for k, v in vals.items()
            if not v or placeholders.get(k) == v
        ]
        if bad:
            print_recovery_error(context="secret", detail="Client mode requirements: " + "; ".join(bad))
            sys.exit(1)

        clienttoken_request_body_file_param = False
        if args.clienttoken_request_body_file:
            CLIENTTOKEN_REQUEST_BODY_FILE = os.path.expanduser(args.clienttoken_request_body_file)
            clienttoken_request_body_file_param = True
        else:
            if CLIENTTOKEN_REQUEST_BODY_FILE:
                CLIENTTOKEN_REQUEST_BODY_FILE = os.path.expanduser(CLIENTTOKEN_REQUEST_BODY_FILE)

        if CLIENTTOKEN_REQUEST_BODY_FILE:
            if os.path.isfile(CLIENTTOKEN_REQUEST_BODY_FILE):
                try:

                    (APP_VERSION, _, _, CPU_ARCH, OS_BUILD, PLATFORM, OS_MAJOR, OS_MINOR, CLIENT_MODEL) = parse_clienttoken_request_body_file(CLIENTTOKEN_REQUEST_BODY_FILE)
                except Exception as e:
                    print_recovery_error(e, "file_read", detail=f"Client-token Protobuf file '{CLIENTTOKEN_REQUEST_BODY_FILE}' cannot be processed: {e}")
                    sys.exit(1)
                else:
                    if not target_user_id and not args.list_friends and clienttoken_request_body_file_param:
                        print(f"* Client token data correctly read from Protobuf file ({CLIENTTOKEN_REQUEST_BODY_FILE}):")
                        print(" - App version:\t\t", APP_VERSION)
                        print(" - CPU arch:\t\t", CPU_ARCH)
                        print(" - OS build:\t\t", OS_BUILD)
                        print(" - Platform:\t\t", PLATFORM)
                        print(" - OS major:\t\t", OS_MAJOR)
                        print(" - OS minor:\t\t", OS_MINOR)
                        print(" - Client model:\t", CLIENT_MODEL)
                        sys.exit(0)
            else:
                print_recovery_error(FileNotFoundError(CLIENTTOKEN_REQUEST_BODY_FILE), "file_read", detail=f"Client-token Protobuf file does not exist: {CLIENTTOKEN_REQUEST_BODY_FILE}")
                sys.exit(1)

        app_version_default = "1.2.62.580.g7e3d9a4f"
        if USER_AGENT and not APP_VERSION:
            try:
                APP_VERSION = ua_to_app_version(USER_AGENT)
            except Exception as e:
                print(f"Warning: wrong USER_AGENT defined, reverting to the default one for APP_VERSION: {e}")
                APP_VERSION = app_version_default
        else:
            APP_VERSION = app_version_default

    else:
        if args.spotify_dc_cookie:
            SP_DC_COOKIE = args.spotify_dc_cookie

        if not SP_DC_COOKIE or SP_DC_COOKIE == "your_sp_dc_cookie_value":
            advice = make_recovery_advice("secret.missing", "SP_DC_COOKIE is missing or still a placeholder", recovery_fix_with_guide(cookie_auth_recovery_fix(), cookie_auth_recovery_guide_url()), False)
            print(render_recovery_error(RecoveryError(advice)))
            sys.exit(1)

    if args.oauth_app_creds:
        try:
            SP_APP_CLIENT_ID, SP_APP_CLIENT_SECRET = args.oauth_app_creds.split(":", 1)
        except ValueError:
            print_recovery_error(context="config_invalid", detail="--oauth-app-creds must use SP_APP_CLIENT_ID:SP_APP_CLIENT_SECRET format")
            sys.exit(1)

    if SP_APP_TOKENS_FILE:
        SP_APP_TOKENS_FILE = os.path.expanduser(SP_APP_TOKENS_FILE)

    if args.list_friends:
        print("* Listing Spotify friends ...\n")
        try:
            if TOKEN_SOURCE == "client":
                sp_accessToken = spotify_get_access_token_from_client_auto(DEVICE_ID, SYSTEM_ID, USER_URI_ID, REFRESH_TOKEN)
            else:
                sp_accessToken = spotify_get_access_token_from_sp_dc(SP_DC_COOKIE)
            sp_friends = spotify_get_friends_json(sp_accessToken)
            spotify_list_friends(sp_friends, sp_accessToken)
            print("─" * HORIZONTAL_LINE)
            print_other_backend_friends(sp_friends, sp_accessToken)
        except Exception as e:
            auth_context = "client_auth" if TOKEN_SOURCE == "client" else "cookie_auth"
            print_recovery_error(e, auth_context)
            sys.exit(1)
        sys.exit(0)

    # Backstop for the exempt modes above, each of which exits on its own before monitoring starts
    if not target_user_id:
        print_recovery_error(context="target_missing")
        sys.exit(1)

    if args.monitor_list:
        MONITOR_LIST_FILE = os.path.expanduser(args.monitor_list)
    else:
        if MONITOR_LIST_FILE:
            MONITOR_LIST_FILE = os.path.expanduser(MONITOR_LIST_FILE)

    if MONITOR_LIST_FILE:
        try:
            try:
                with open(MONITOR_LIST_FILE, encoding="utf-8") as file:
                    lines = file.read().splitlines()
            except UnicodeDecodeError:
                with open(MONITOR_LIST_FILE, encoding="cp1252") as file:
                    lines = file.read().splitlines()

            sp_tracks = [
                line.strip()
                for line in lines
                if line.strip() and not line.strip().startswith("#")
            ]
        except Exception as e:
            print_recovery_error(e, "file_read", detail=f"Monitored-track file '{MONITOR_LIST_FILE}' cannot be opened: {e}")
            sys.exit(1)
    else:
        sp_tracks = []

    if args.csv_file:
        CSV_FILE = os.path.expanduser(args.csv_file)
    else:
        if CSV_FILE:
            CSV_FILE = os.path.expanduser(CSV_FILE)

    if CSV_FILE:
        try:
            with open(CSV_FILE, 'a', newline='', buffering=1, encoding="utf-8") as _:
                pass
        except Exception as e:
            print_recovery_error(e, "file_write", detail=f"CSV destination '{CSV_FILE}' cannot be opened for writing: {e}")
            sys.exit(1)

    if not FILE_SUFFIX:
        FILE_SUFFIX = resolve_log_file_suffix(target_user_id, scrobble_health_username if scrobble_health_mode else None)

    if args.disable_logging is True:
        DISABLE_LOGGING = True

    try:
        TRUNCATE_CHARS = resolve_truncate_chars(args.truncate, TRUNCATE_CHARS, DISABLE_LOGGING)
    except OSError as e:
        print_recovery_error(RecoveryError(make_recovery_advice("config.invalid", f"Cannot determine the terminal screen width: {e}", recovery_fix_with_guide("Set TRUNCATE_CHARS to a fixed width in a configuration file you load or include --truncate <chars> on each run", TERMINAL_GUIDE_URL), False)))
        sys.exit(1)

    if not DISABLE_LOGGING:
        try:
            log_path = build_log_path(SP_LOGFILE, FILE_SUFFIX)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            FINAL_LOG_PATH = str(log_path)
            sys.stdout = Logger(FINAL_LOG_PATH)
        except Exception as exc:
            print_recovery_error(exc, "file_write", detail=f"Log destination based on '{SP_LOGFILE}' cannot be opened: {exc}")
            sys.exit(1)
    else:
        FINAL_LOG_PATH = None

    if args.notify_active is True:
        ACTIVE_NOTIFICATION = True

    if args.notify_inactive is True:
        INACTIVE_NOTIFICATION = True

    if args.notify_track is True:
        TRACK_NOTIFICATION = True

    if args.notify_song_changes is True:
        SONG_NOTIFICATION = True

    if args.notify_loop is True:
        SONG_ON_LOOP_NOTIFICATION = True

    if args.notify_errors is False:
        ERROR_NOTIFICATION = False

    if args.notify_scrobble_health is not None:
        SCROBBLE_HEALTH_NOTIFICATION = args.notify_scrobble_health

    apply_webhook_cli_overrides(args, parser)
    trace_unresolved_secrets()

    if args.track_in_spotify is True:
        TRACK_SONGS = True

    if (not SMTP_HOST or SMTP_HOST.startswith("your_smtp_server_")) and set(_startup_notification_categories()) <= {"errors"}:
        verbose_print("Email notifications are off because SMTP_HOST is still the shipped placeholder")
        ACTIVE_NOTIFICATION = False
        INACTIVE_NOTIFICATION = False
        TRACK_NOTIFICATION = False
        SONG_NOTIFICATION = False
        SONG_ON_LOOP_NOTIFICATION = False
        ERROR_NOTIFICATION = False
        SCROBBLE_HEALTH_NOTIFICATION = False

    # Resolved before the summary so it can name both compared accounts, and passed on so the monitor reuses one lookup
    scrobble_account = spotify_get_scrobble_account() if scrobble_health_mode else None
    startup_rows = build_startup_summary(target_user_id, cfg_path, env_path, FINAL_LOG_PATH, scrobble_account)
    emit_startup_summary(startup_rows, show_full=bool(VERBOSE_MODE or DEBUG_MODE))
    playback_warning = container_playback_warning()
    if playback_warning is not None:
        print(f"* Warning: {playback_warning}\n")

    if NTFY_IMAGES and not NOTIFICATION_IMAGES_AVAILABLE:
        NTFY_IMAGES = False
        if WEBHOOK_ENABLED and normalized_webhook_provider() == "ntfy":
            install_command = notification_images_install_command()
            print("*" * HORIZONTAL_LINE)
            print(render_recovery_advice(missing_dependency_advice("Pillow", "ntfy alerts will be sent as text only", install_command, "Or set NTFY_IMAGES to False in the configuration file to stop this warning"), label="Warning"))
            print("*" * HORIZONTAL_LINE + "\n")

    # We define signal handlers only for Linux, Unix & MacOS since Windows has limited number of signals supported
    if platform.system() != 'Windows':
        signal.signal(signal.SIGUSR1, toggle_active_inactive_notifications_signal_handler)
        signal.signal(signal.SIGUSR2, toggle_song_notifications_signal_handler)
        signal.signal(signal.SIGCONT, toggle_track_notifications_signal_handler)
        signal.signal(signal.SIGPIPE, toggle_songs_on_loop_notifications_signal_handler)
        signal.signal(signal.SIGTRAP, increase_inactivity_check_signal_handler)
        signal.signal(signal.SIGABRT, decrease_inactivity_check_signal_handler)
        signal.signal(signal.SIGHUP, reload_secrets_signal_handler)

    if scrobble_health_mode:
        spotify_monitor_scrobble_health(scrobble_health_username, SCROBBLE_HEALTH_STATE_FILE, scrobble_account)
    else:
        spotify_monitor_friend_uri(target_user_id, sp_tracks, CSV_FILE)

    sys.stdout = stdout_bck
    sys.exit(0)


if __name__ == "__main__":
    main()
