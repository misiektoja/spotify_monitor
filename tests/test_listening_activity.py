"""Offline coverage for selectable Spotify activity sources and live playback state."""

import copy
import errno
import re
from io import StringIO
from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
import requests
from requests.adapters import HTTPAdapter

import spotify_monitor as monitor
from test_monitoring_loop import LoopStopped, loop_environment as loop_environment
from test_doctor import run_cli


TRACK_URI = "spotify:track:4cOdK2wGLETKBW3PvgPWqT"
OTHER_TRACK_URI = "spotify:track:4N1MFKjziFHH4IS3RYYUrU"
THIRD_TRACK_URI = "spotify:track:0123456789abcdefghijkl"
USER_URI = "spotify:user:watched-user"


# Verifies the CLI overrides saved activity sources without modifying the configuration
@pytest.mark.parametrize("saved,override,expected", [("buddylist", None, "buddylist"), ("buddylist", "listening_activity", "listening_activity"), ("listening_activity", "buddylist", "buddylist"), ("invalid", "buddylist", "buddylist")])
def test_backend_cli_precedence(tmp_path, saved, override, expected):
    config = tmp_path / "monitor.conf"
    content = f'FRIEND_ACTIVITY_BACKEND = "{saved}"\n'
    config.write_text(content, encoding="utf-8")
    arguments = ["--config-file", str(config), "--env-file", "none", "--doctor"]
    if override is not None:
        arguments.extend(["--friend-activity-backend", override])
    result = run_cli(arguments, "runtime['run_doctor'] = lambda *args, **kwargs: (print('SELECTED_BACKEND=' + runtime['FRIEND_ACTIVITY_BACKEND']), 0)[1];")
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"SELECTED_BACKEND={expected}" in result.stdout
    assert config.read_text(encoding="utf-8") == content


# Rejects unsupported activity source names before startup
def test_backend_cli_invalid_choice():
    result = run_cli(["--friend-activity-backend", "invalid"])
    assert result.returncode == 2
    assert "invalid choice" in result.stderr


# Rejects runtime backend overrides in early commands that do not apply them
@pytest.mark.parametrize("command", ["--setup", "--set-sp-dc", "--set-webhook-url"])
def test_backend_cli_early_command_conflict(command):
    result = run_cli([command, "--friend-activity-backend", "buddylist"])
    assert result.returncode == 2
    assert f"{command} cannot be combined with --friend-activity-backend" in result.stderr


# Builds the sparse entity shape returned by the listening activity feed
def feed_entity(timestamp: float = 1_700_000_000, playing=True, track=TRACK_URI, kind="followEntity", user=USER_URI):
    return {kind: {"uri": user, "activity": {"entityUri": track, "isPlaying": playing, "timestamp": datetime.fromtimestamp(timestamp, timezone.utc).isoformat().replace("+00:00", "Z")}}}


# Builds a successful HTTP response carrying one selected payload
def response_for(payload, status=200):
    response = Mock(status_code=status)
    response.json.return_value = payload
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(f"HTTP {status}", response=response)
    return response


# Selects live activity with fresh metadata state for every test
@pytest.fixture(autouse=True)
def live_backend(monkeypatch):
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_BACKEND", "listening_activity")
    monkeypatch.setattr(monitor, "SP_ACTIVITY_METADATA_CACHE", {})


# Confirms old configuration files inherit the live default and an explicit legacy choice survives rendering
def test_backend_configuration_default_and_round_trip():
    defaults = monitor.parse_config_content(monitor.CONFIG_BLOCK)
    assert defaults["FRIEND_ACTIVITY_BACKEND"] == "listening_activity"
    defaults.update(monitor.parse_config_content('TOKEN_SOURCE = "cookie"'))
    assert defaults["FRIEND_ACTIVITY_BACKEND"] == "listening_activity"
    defaults["FRIEND_ACTIVITY_BACKEND"] = "buddylist"
    rendered = monitor.generate_config_with_current_values(defaults)
    assert monitor.parse_config_content(rendered)["FRIEND_ACTIVITY_BACKEND"] == "buddylist"


# Verifies activity requests and token checks share the selected method and request policy
@pytest.mark.parametrize("backend,method", [("listening_activity", "post"), ("buddylist", "get")])
@pytest.mark.parametrize("token_source", ["cookie", "client"])
def test_selected_endpoint_is_used_for_activity_and_token_validation(monkeypatch, backend, method, token_source):
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_BACKEND", backend)
    monkeypatch.setattr(monitor, "TOKEN_SOURCE", token_source)
    monkeypatch.setattr(monitor, "VERIFY_SSL", False)
    monkeypatch.setattr(monitor, "SP_CACHED_CLIENT_ID", "client-id")
    monkeypatch.setattr(monitor, "USER_AGENT", "test-agent")
    transport = Mock()
    result = {"entities": []} if backend == "listening_activity" else {"friends": []}
    getattr(transport, method).return_value = response_for(result)
    monkeypatch.setattr(monitor, "SESSION", transport)
    assert monitor.spotify_get_friends_json("test-token") == {"friends": []}
    call = getattr(transport, method).call_args
    assert call.args == (monitor.spotify_activity_endpoint()[0],)
    assert call.kwargs["headers"]["Authorization"] == "Bearer test-token"
    assert ("Client-Id" in call.kwargs["headers"]) == (token_source == "cookie")
    assert call.kwargs["timeout"] == monitor.FUNCTION_TIMEOUT
    assert call.kwargs["verify"] is False
    assert call.kwargs["allow_redirects"] is False
    if method == "post":
        assert call.kwargs["json"] == {"unused": True, "resultLimit": 100}
        transport.get.assert_not_called()
    else:
        assert "json" not in call.kwargs
        transport.post.assert_not_called()
    token_request = Mock(return_value=response_for({}))
    other_request = Mock(side_effect=AssertionError("wrong activity method"))
    monkeypatch.setattr(monitor.req, method, token_request)
    monkeypatch.setattr(monitor.req, "get" if method == "post" else "post", other_request)
    assert monitor.check_token_validity("test-token", "client-id", "test-agent")
    assert token_request.call_args == call


# Keeps OAuth metadata token validation independent of the activity selection
def test_oauth_validation_keeps_its_get_endpoint(monkeypatch):
    get = Mock(return_value=response_for({}, 403))
    monkeypatch.setattr(monitor.req, "get", get)
    monkeypatch.setattr(monitor.req, "post", Mock(side_effect=AssertionError("activity request")))
    assert monitor.check_token_validity("token", oauth_app=True)
    assert get.call_args.args[0].startswith("https://api.spotify.com/v1/tracks/")


# An anonymous token cannot validate a cookie even when the selected feed accepts it
def test_cookie_refresh_rejects_anonymous_tokens(monkeypatch):
    session = Mock()
    session.get.return_value = response_for({"accessToken": "anonymous-token", "isAnonymous": True, "clientId": "client", "accessTokenExpirationTimestampMs": 1_800_000_000_000})
    monkeypatch.setattr(monitor.req, "Session", Mock(return_value=session))
    monkeypatch.setattr(monitor, "fetch_server_time", Mock(return_value=1_700_000_000))
    monkeypatch.setattr(monitor, "check_token_validity", Mock(return_value=True))
    with pytest.raises(ValueError, match="anonymous token"):
        monitor.refresh_access_token_from_sp_dc("invalid-cookie")
    assert session.get.call_count == 2


# The init fallback may still authenticate a cookie after an anonymous transport response
def test_cookie_init_fallback_can_replace_anonymous_transport(monkeypatch):
    session = Mock()
    common = {"clientId": "client", "accessTokenExpirationTimestampMs": 1_800_000_000_000}
    session.get.side_effect = [response_for({**common, "accessToken": "anonymous-token", "isAnonymous": True}), response_for({**common, "accessToken": "authenticated-token", "isAnonymous": False})]
    monkeypatch.setattr(monitor.req, "Session", Mock(return_value=session))
    monkeypatch.setattr(monitor, "fetch_server_time", Mock(return_value=1_700_000_000))
    monkeypatch.setattr(monitor, "check_token_validity", Mock(return_value=True))
    assert monitor.refresh_access_token_from_sp_dc("valid-cookie")["access_token"] == "authenticated-token"


# Public metadata can continue obtaining anonymous tokens without supplying a cookie
def test_anonymous_metadata_tokens_remain_supported(monkeypatch):
    session = Mock()
    session.get.return_value = response_for({"accessToken": "anonymous-token", "isAnonymous": True, "accessTokenExpirationTimestampMs": 1_800_000_000_000})
    monkeypatch.setattr(monitor.req, "Session", Mock(return_value=session))
    monkeypatch.setattr(monitor, "fetch_server_time", Mock(return_value=1_700_000_000))
    assert monitor.refresh_access_token_from_sp_dc("")["access_token"] == "anonymous-token"
    assert session.get.call_count == 1


# Rejects invalid source selections before sending an authenticated request
@pytest.mark.parametrize("backend", ["", "auto", None, [], "https://example.test/feed"])
def test_invalid_backend_does_not_send_credentials(monkeypatch, backend):
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_BACKEND", backend)
    transport = Mock()
    monkeypatch.setattr(monitor, "SESSION", transport)
    with pytest.raises(ValueError, match="FRIEND_ACTIVITY_BACKEND"):
        monitor.spotify_get_friends_json("token")
    assert not transport.mock_calls
    checks = monitor.doctor_check_authentication(monitor.DoctorReport([]))
    assert checks[0].status == "SKIP"


# Normalizes both entity variants without losing timezone precision or optional playback fields
def test_normalization_merges_duplicate_users_and_keeps_newest_activity():
    older = feed_entity(1_700_000_000)
    newer = feed_entity(1_700_000_030.125, kind="userEntity")
    payload = {"entities": [older, newer, feed_entity(user="spotify:artist:ignored"), {"recommendationEntity": {}}]}
    original = copy.deepcopy(payload)
    result = monitor.spotify_normalize_listening_activity(payload)
    assert payload == original
    assert len(result["friends"]) == 1
    friend = result["friends"][0]
    assert friend["timestamp"] == 1_700_000_030_125
    assert friend["isPlaying"] is True
    assert friend["track"]["context"] == {"uri": "", "name": ""}
    found, info = monitor.spotify_get_friend_info(result, "watched-user")
    assert found
    assert info["sp_is_playing"] is True
    assert info["sp_ts"] == 1_700_000_030
    assert info["sp_track_uri"] == TRACK_URI


# Play from an artist's Popular section reports a list URI that must become that artist's context again
@pytest.mark.parametrize("context,expected", [("spotify:list:popular-release-segments-main-roles:artist_0zfZmpHTu0MlkkNr5KHeXE", "spotify:artist:0zfZmpHTu0MlkkNr5KHeXE"), ("spotify:list:popular-release-segments-main-roles:artist_short", "spotify:list:popular-release-segments-main-roles:artist_short"), ("spotify:list:liked-songs-artist:0zfZmpHTu0MlkkNr5KHeXE", "spotify:list:liked-songs-artist:0zfZmpHTu0MlkkNr5KHeXE"), ("spotify:artist:0zfZmpHTu0MlkkNr5KHeXE", "spotify:artist:0zfZmpHTu0MlkkNr5KHeXE"), ("", "")])
def test_artist_page_list_context_becomes_the_artist(context, expected):
    entity = feed_entity()
    entity["followEntity"]["activity"]["contextUri"] = context
    result = monitor.spotify_normalize_listening_activity({"entities": [entity]})
    assert result["friends"][0]["track"]["context"]["uri"] == expected


# An artist context names any credited artist, while an album or artist the track does not name is looked up
@pytest.mark.parametrize("context,looked_up,expected", [
    ("spotify:artist:example", "", "Artist"),
    ("spotify:artist:0zfZmpHTu0MlkkNr5KHeXE", "", "Guest"),
    ("spotify:album:example", "", "Album"),
    ("spotify:artist:1dgdvbogmctybPrGEcnYf6", "Other Artist", "Other Artist"),
    ("spotify:album:4ZD1KnBqghtSAEyqrZAkU4", "Compilation", "Compilation"),
    ("spotify:album:4ZD1KnBqghtSAEyqrZAkU4", "", "spotify:album:4ZD1KnBqghtSAEyqrZAkU4"),
])
def test_artist_context_names_any_credited_artist(monkeypatch, context, looked_up, expected):
    lookups = []
    monkeypatch.setattr(monitor, "spotify_activity_metadata", lambda kind, uri, token: "Friend" if kind == "user" else lookups.append((kind, uri)) or looked_up)
    entity = feed_entity()
    entity["followEntity"]["activity"]["contextUri"] = context
    _, info = monitor.spotify_get_friend_info(monitor.spotify_normalize_listening_activity({"entities": [entity]}), "watched-user")
    track = {"sp_track_name": "Track", "sp_artist_name": "Artist", "sp_artist_uri": "spotify:artist:example", "sp_artists": {"spotify:artist:example": "Artist", "spotify:artist:0zfZmpHTu0MlkkNr5KHeXE": "Guest"}, "sp_album_name": "Album", "sp_album_uri": "spotify:album:example"}
    monitor.spotify_complete_live_activity(info, "token", track)
    assert info["sp_playlist"] == expected
    assert lookups == ([(context.split(":")[1], context)] if context.endswith(("1dgdvbogmctybPrGEcnYf6", "4ZD1KnBqghtSAEyqrZAkU4")) else [])


# The metadata service takes the hexadecimal form of an ID, checked against the gid values Spotify itself returns
@pytest.mark.parametrize("item_id,gid", [("6eJNFQ3WtEYfEBN7OKV7qd", "ccf3b08fd46e4095a0c7dc2a72ea478d"), ("0zfZmpHTu0MlkkNr5KHeXE", "12af557a79754a7eb0f84b4ab777c4d2"), ("0000000000000000000001", "00000000000000000000000000000001")])
def test_spotify_id_to_gid_matches_the_metadata_service(item_id, gid):
    assert monitor.spotify_id_to_gid(item_id) == gid


# Rejects IDs that would build a request for some other resource
@pytest.mark.parametrize("item_id", ["short", "0zfZmpHTu0MlkkNr5KHeX/", "0zfZmpHTu0MlkkNr5KHeXE0"])
def test_spotify_id_to_gid_rejects_malformed_ids(item_id):
    with pytest.raises(ValueError):
        monitor.spotify_id_to_gid(item_id)


# Album and artist names come from the metadata service without following redirects and are cached like other names
def test_album_and_artist_names_use_the_metadata_service(monkeypatch):
    monkeypatch.setattr(monitor, "TOKEN_SOURCE", "cookie")
    monkeypatch.setattr(monitor, "SP_CACHED_CLIENT_ID", "client-id")
    service = Mock(return_value=response_for({"name": "AURA"}))
    monkeypatch.setattr(monitor.SESSION, "get", service)
    assert monitor.spotify_activity_metadata("album", "spotify:album:6eJNFQ3WtEYfEBN7OKV7qd", "token") == "AURA"
    assert monitor.spotify_activity_metadata("album", "spotify:album:6eJNFQ3WtEYfEBN7OKV7qd", "token") == "AURA"
    assert service.call_count == 1
    assert service.call_args.args[0] == "https://spclient.wg.spotify.com/metadata/4/album/ccf3b08fd46e4095a0c7dc2a72ea478d"
    assert service.call_args.kwargs["headers"]["Client-Id"] == "client-id"
    assert service.call_args.kwargs["allow_redirects"] is False
    service.return_value = response_for({}, status=404)
    assert monitor.spotify_activity_metadata("artist", "spotify:artist:0zfZmpHTu0MlkkNr5KHeXE", "token") == ""
    assert monitor.spotify_activity_metadata("artist", "spotify:artist:malformed", "token") == ""


# Context shapes the live feed reports: an artist page, an album, a track played from search or its own page
# and a queued or autoplayed track without any context, which legacy showed as nothing beyond the album either
@pytest.mark.parametrize("context,expected", [
    ("spotify:list:popular-release-segments-main-roles:artist_0zfZmpHTu0MlkkNr5KHeXE", "\nContext (Artist):\t\tArtist\n"),
    ("spotify:album:4ZD1KnBqghtSAEyqrZAkU4", None),
    (TRACK_URI, None),
    (None, None),
])
def test_list_shows_only_the_contexts_legacy_showed(monkeypatch, capsys, context, expected):
    track = {"sp_track_duration": 200, "sp_track_name": "First", "sp_track_uri": TRACK_URI, "sp_track_url": "", "sp_artist_name": "Artist", "sp_artist_uri": "spotify:artist:0zfZmpHTu0MlkkNr5KHeXE", "sp_artists": {"spotify:artist:0zfZmpHTu0MlkkNr5KHeXE": "Artist"}, "sp_artist_url": "", "sp_album_name": "Album", "sp_album_uri": "spotify:album:4ZD1KnBqghtSAEyqrZAkU4", "sp_album_url": "", "sp_album_image_url": ""}
    monkeypatch.setattr(monitor, "spotify_get_track_info", lambda token, uri: track)
    monkeypatch.setattr(monitor, "spotify_activity_metadata", lambda kind, uri, token: "Friend")
    entity = feed_entity()
    if context is not None:
        entity["followEntity"]["activity"]["contextUri"] = context
    monitor.spotify_list_friends(monitor.spotify_normalize_listening_activity({"entities": [entity]}), "token")
    output = capsys.readouterr().out
    assert "Album:\t\t\t\tAlbum" in output
    assert "Playlist:" not in output
    assert "spotify:track:" not in output
    if expected:
        assert expected in output
    else:
        assert "Context (" not in output


# Treats unsupported media and users without shared activity as absent music activity
def test_nonmusic_and_missing_activity_are_skipped():
    result = monitor.spotify_normalize_listening_activity({"entities": [feed_entity(track="spotify:episode:example"), {"userEntity": {"uri": USER_URI}}]})
    assert result == {"friends": []}


# Reports malformed feed responses instead of turning them into apparent target disappearance
@pytest.mark.parametrize("payload", [None, [], {}, {"entities": None}, {"entities": [None]}, {"entities": [{"followEntity": []}]}])
def test_malformed_feed_is_not_an_empty_success(payload):
    with pytest.raises(ValueError, match="Spotify listening activity"):
        monitor.spotify_normalize_listening_activity(payload)


# Rejects unusable activity values before monitoring or date rendering consumes them
@pytest.mark.parametrize("key,value", [("timestamp", None), ("timestamp", "2026-09-15T12:00:00"), ("timestamp", "invalid"), ("timestamp", "0001-01-01T00:00:00Z"), ("isPlaying", "false"), ("entityUri", "spotify:track:bad"), ("contextUri", [])])
def test_malformed_activity_fields_are_rejected(key, value):
    entity = feed_entity()
    entity["followEntity"]["activity"][key] = value
    with pytest.raises(ValueError, match="malformed"):
        monitor.spotify_normalize_listening_activity({"entities": [entity]})


# Leaves endpoint failures visible without silently switching to legacy activity
@pytest.mark.parametrize("status", [302, 401, 403, 429, 500])
def test_feed_errors_do_not_fall_back(monkeypatch, status):
    transport = Mock()
    transport.post.return_value = response_for({}, status)
    monkeypatch.setattr(monitor, "SESSION", transport)
    with pytest.raises(Exception, match="HTTP|401 Unauthorized"):
        monitor.spotify_get_friends_json("token")
    transport.get.assert_not_called()


# Keeps POST retries restricted to the read-only feed path
def test_feed_has_bounded_post_retries():
    adapter = monitor.SESSION.get_adapter(monitor.SPOTIFY_LISTENING_ACTIVITY_URL)
    assert isinstance(adapter, HTTPAdapter)
    assert adapter.max_retries.allowed_methods is not None
    assert "POST" in adapter.max_retries.allowed_methods
    assert adapter.max_retries.total == 5
    other_adapter = monitor.SESSION.get_adapter("https://spclient.wg.spotify.com/unrelated")
    assert isinstance(other_adapter, HTTPAdapter)
    assert other_adapter.max_retries.allowed_methods is not None
    assert "POST" not in other_adapter.max_retries.allowed_methods


# Resolves missing names once and keeps track metadata separate from activity visibility
def test_metadata_enrichment_uses_profile_and_playlist_cache(monkeypatch):
    profile = Mock(return_value=response_for({"name": "Visible Friend"}))
    playlist = Mock(return_value={"sp_playlist_name": "Visible Playlist"})
    monkeypatch.setattr(monitor.SESSION, "get", profile)
    monkeypatch.setattr(monitor, "spotify_get_playlist_name_spclient", lambda uri, token: "")
    monkeypatch.setattr(monitor, "spotify_get_playlist_info_web", playlist)
    entity = feed_entity()
    entity["followEntity"]["activity"]["contextUri"] = "spotify:playlist:1234567890abcdefghijkl"
    result = monitor.spotify_normalize_listening_activity({"entities": [entity]})
    _, info = monitor.spotify_get_friend_info(result, "watched-user")
    track = {"sp_track_name": "Track", "sp_artist_name": "Artist", "sp_album_name": "Album", "sp_album_uri": "spotify:album:example"}
    monitor.spotify_complete_live_activity(info, "token", track)
    monitor.spotify_complete_live_activity(info, "token", track)
    assert info["sp_username"] == "Visible Friend"
    assert info["sp_playlist"] == "Visible Playlist"
    assert info["sp_track"] == "Track"
    assert profile.call_count == playlist.call_count == 1
    assert profile.call_args.kwargs["allow_redirects"] is False


# Personalized playlists such as Liked Songs resolve through the playlist service before the web-player query
def test_playlist_name_prefers_the_playlist_service(monkeypatch):
    service = Mock(return_value=response_for({"attributes": {"name": "Liked Songs"}}))
    monkeypatch.setattr(monitor.SESSION, "get", service)
    web_lookup = Mock(side_effect=RuntimeError("not found"))
    monkeypatch.setattr(monitor, "spotify_get_playlist_info_web", web_lookup)
    assert monitor.spotify_activity_metadata("playlist", "spotify:playlist:37i9dQZF1F5p3rmiWPIYgZ", "token") == "Liked Songs"
    assert service.call_args.args[0] == "https://spclient.wg.spotify.com/playlist/v2/playlist/37i9dQZF1F5p3rmiWPIYgZ/metadata"
    assert service.call_args.kwargs["headers"]["Accept"] == "application/json"
    assert service.call_args.kwargs["allow_redirects"] is False
    web_lookup.assert_not_called()


# A playlist service failure or an answer without a name falls back to the web-player query, then to the URI
@pytest.mark.parametrize("service_response", [response_for({"error": "denied"}, status=403), response_for({"attributes": {}}), response_for("not json")])
def test_playlist_name_falls_back_to_the_web_query(monkeypatch, service_response):
    monkeypatch.setattr(monitor.SESSION, "get", Mock(return_value=service_response))
    monkeypatch.setattr(monitor, "spotify_get_playlist_info_web", Mock(return_value={"sp_playlist_name": "Visible Playlist"}))
    assert monitor.spotify_activity_metadata("playlist", "spotify:playlist:1234567890abcdefghijkl", "token") == "Visible Playlist"
    monitor.SP_ACTIVITY_METADATA_CACHE.clear()
    monkeypatch.setattr(monitor, "spotify_get_playlist_info_web", Mock(side_effect=RuntimeError("not found")))
    assert monitor.spotify_activity_metadata("playlist", "spotify:playlist:1234567890abcdefghijkl", "token") == ""


# A missing profile name keeps the known Spotify user ID usable
def test_optional_profile_failure_keeps_user_visible(monkeypatch):
    monkeypatch.setattr(monitor.SESSION, "get", Mock(side_effect=requests.Timeout()))
    assert monitor.spotify_activity_metadata("user", USER_URI, "token") == ""
    assert monitor.SP_ACTIVITY_METADATA_CACHE == {}


# Optional metadata cannot hide an exhausted local descriptor limit
def test_optional_profile_resource_exhaustion_stops(monkeypatch):
    monkeypatch.setattr(monitor.SESSION, "get", Mock(side_effect=OSError(errno.EMFILE, "Too many open files")))
    with pytest.raises(SystemExit) as error:
        monitor.spotify_activity_metadata("user", USER_URI, "token")
    assert error.value.code == 1


# An explicit backend reaches its own endpoint and skips the live normalization while the other backend stays selected
def test_friends_can_be_fetched_from_the_other_backend(monkeypatch):
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_BACKEND", "listening_activity")
    monkeypatch.setattr(monitor, "TOKEN_SOURCE", "cookie")
    legacy = {"friends": [{"user": {"uri": "spotify:user:legacy-only", "name": "Legacy"}, "track": {}, "timestamp": 1}]}
    get = Mock(return_value=response_for(legacy))
    monkeypatch.setattr(monitor.SESSION, "get", get)
    monkeypatch.setattr(monitor.SESSION, "post", Mock(side_effect=AssertionError("the live feed must not be requested")))
    assert monitor.spotify_activity_endpoint("buddylist") == (monitor.SPOTIFY_BUDDYLIST_URL, "GET")
    assert monitor.spotify_get_friends_json("token", backend="buddylist") == legacy
    assert get.call_args.args[0] == monitor.SPOTIFY_BUDDYLIST_URL
    assert monitor.other_activity_backend() == "buddylist"


# Friend listing names the users only one backend shows and how to switch, or confirms both agree
def test_list_friends_compares_both_backends(monkeypatch, capsys):
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_BACKEND", "listening_activity")
    monkeypatch.setattr(monitor, "spotify_activity_metadata", lambda kind, uri, token: "")
    legacy = {"friends": [{"user": {"uri": "spotify:user:legacy-only"}}, {"user": {"uri": USER_URI}}]}
    monkeypatch.setattr(monitor, "spotify_get_friends_json", lambda token, backend=None: legacy)
    feed = monitor.spotify_normalize_listening_activity({"entities": [feed_entity(), feed_entity(user="spotify:user:live-only")]})
    monitor.print_other_backend_friends(feed, "token")
    output = capsys.readouterr().out
    assert output == '* 1 user visible only through the buddylist backend: legacy-only\n* Use --friend-activity-backend buddylist on each run or save FRIEND_ACTIVITY_BACKEND = "buddylist" in a configuration file you load to monitor them\n* 1 user visible only through the listening_activity backend: live-only\n'
    monitor.print_other_backend_friends(monitor.spotify_normalize_listening_activity({"entities": [feed_entity(), feed_entity(user="spotify:user:legacy-only")]}), "token")
    assert capsys.readouterr().out == "* The buddylist backend lists the same users\n"
    monkeypatch.setattr(monitor, "spotify_get_friends_json", Mock(side_effect=RuntimeError("HTTP 500")))
    monitor.print_other_backend_friends(feed, "token")
    output = capsys.readouterr().out
    assert "* Warning: The buddylist backend could not be checked: " in output
    assert "To fix:" in output
    assert "visible only" not in output


# Friend listing shows each differing user as "Name (user ID)", or the ID alone when the name is unknown or the same
def test_list_friends_names_the_differing_users(monkeypatch, capsys):
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_BACKEND", "listening_activity")
    legacy = {"friends": [{"user": {"uri": "spotify:user:legacy-b", "name": "Zed"}}, {"user": {"uri": "spotify:user:legacy-a", "name": "adam"}}, {"user": {"uri": "spotify:user:legacy-same", "name": "legacy-same"}}, {"user": {"uri": USER_URI, "name": "Watched"}}]}
    monkeypatch.setattr(monitor, "spotify_get_friends_json", lambda token, backend=None: legacy)
    lookup = Mock(side_effect=lambda kind, uri, token: {"spotify:user:live-named": "Live Friend"}.get(uri, ""))
    monkeypatch.setattr(monitor, "spotify_activity_metadata", lookup)
    feed = monitor.spotify_normalize_listening_activity({"entities": [feed_entity(), feed_entity(user="spotify:user:live-named"), feed_entity(user="spotify:user:live-unnamed")]})
    monitor.print_other_backend_friends(feed, "token")
    output = capsys.readouterr().out
    assert "* 3 users visible only through the buddylist backend: adam (legacy-a), legacy-same, Zed (legacy-b)\n" in output
    assert "* 2 users visible only through the listening_activity backend: Live Friend (live-named), live-unnamed\n" in output
    # Names from the buddylist need no lookup, while live users and names equal to the ID are looked up
    assert sorted(call.args[1] for call in lookup.call_args_list) == ["spotify:user:legacy-same", "spotify:user:live-named", "spotify:user:live-unnamed"]
    # Names that the listing already resolved are reused
    lookup.reset_mock()
    feed["friends"][1]["user"]["name"] = "Listed Name"
    monitor.print_other_backend_friends(feed, "token")
    assert "Listed Name (live-named)" in capsys.readouterr().out
    assert "spotify:user:live-named" not in [call.args[1] for call in lookup.call_args_list]


# Listing resolves live metadata and reports playback state without relying on the legacy feed
def test_list_live_friends_resolves_names_and_now_playing(monkeypatch, capsys):
    monkeypatch.setattr(monitor, "spotify_get_track_info", live_track_info)
    monkeypatch.setattr(monitor, "spotify_activity_metadata", lambda kind, uri, token: "Visible Friend")
    feed = monitor.spotify_normalize_listening_activity({"entities": [feed_entity()]})
    monitor.spotify_list_friends(feed, "token")
    output = capsys.readouterr().out
    assert "Visible Friend" in output
    assert "\nTrack:\t\t\t\t" in output
    assert "Artist - First" in output
    assert "Album" in output


# Doctor validates the live feed without requiring metadata access
def test_doctor_reuses_live_feed_for_target_visibility(monkeypatch):
    monkeypatch.setattr(monitor, "TOKEN_SOURCE", "cookie")
    monkeypatch.setattr(monitor, "SP_DC_COOKIE", "test-cookie")
    monkeypatch.setattr(monitor, "spotify_get_access_token_from_sp_dc", Mock(return_value="token"))
    post = Mock(return_value=response_for({"entities": [feed_entity()]}))
    monkeypatch.setattr(monitor.SESSION, "post", post)
    monkeypatch.setattr(monitor.SESSION, "get", Mock(side_effect=AssertionError("metadata should not be needed")))
    report = monitor.DoctorReport([])
    checks = monitor.doctor_check_authentication(report)
    assert checks[-1].status == "PASS"
    assert "listening_activity" in checks[-1].detail
    assert monitor.doctor_check_target(report, "watched-user")[0].status == "PASS"
    assert post.call_count == 1


# Supplies complete public track details without contacting Spotify
def live_track_info(token, uri):
    return {"sp_track_duration": 1000 if uri == THIRD_TRACK_URI else 200, "sp_track_name": {TRACK_URI: "First", OTHER_TRACK_URI: "Second", THIRD_TRACK_URI: "Third"}[uri], "sp_track_uri": uri, "sp_track_url": "https://open.spotify.com/track/example", "sp_artist_name": "Artist", "sp_artist_uri": "spotify:artist:example", "sp_artist_url": "https://open.spotify.com/artist/example", "sp_album_name": "Album", "sp_album_uri": "spotify:album:example", "sp_album_url": "https://open.spotify.com/album/example", "sp_album_image_url": ""}


# Runs selected live snapshots through the real monitoring loop
def run_live_snapshots(monkeypatch, harness, snapshots, csv_file_name="", track_info=live_track_info):
    monkeypatch.setattr(monitor, "TOKEN_SOURCE", "cookie")
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_INACTIVITY_CHECK", 45)
    monkeypatch.setattr(monitor, "spotify_get_access_token_from_sp_dc", Mock(return_value="token"))
    monkeypatch.setattr(monitor, "spotify_get_track_info", track_info)
    monkeypatch.setattr(monitor, "spotify_activity_metadata", lambda kind, uri, token: "Friend")
    # A None snapshot stands for a response without the target, as the feed answers during a private session. An exception stands for a failed check
    # A list snapshot is one response with several users
    payloads = [snapshot if isinstance(snapshot, Exception) else monitor.spotify_normalize_listening_activity({"entities": snapshot if isinstance(snapshot, list) else [snapshot] if snapshot is not None else []}) for snapshot in snapshots]
    monkeypatch.setattr(monitor, "spotify_get_friends_json", Mock(side_effect=payloads))
    harness.stop_after = len(snapshots) - 1
    with pytest.raises(LoopStopped):
        monitor.spotify_monitor_friend_uri("watched-user", set(), csv_file_name)


# Same-track playing and pause updates neither add songs nor expire an ongoing long track
def test_live_pause_resume_and_timestamps_do_not_duplicate_tracks(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now), feed_entity(now), feed_entity(now + 30, playing=False), feed_entity(now + 60)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "\nTrack:\t\t\t\t" in output
    assert output.count("Songs played:") == 1
    assert f"User PAUSED playing after 30 seconds\nLast activity:\t\t\t{monitor.get_date_from_ts(now + 30)}\n\nTimestamp:" in output
    assert "User RESUMED playing after 30 seconds\n\nTimestamp:" in output
    assert "(estimated)" not in output
    assert "Songs played:\t\t\t1\n" in output
    assert "INACTIVE" not in output
    assert "Played for:" not in output


# A paused startup must not produce activity events or start local playback
@pytest.mark.parametrize("age", [0, 30, 300])
def test_live_paused_startup_has_no_activity_side_effects(loop_environment, monkeypatch, tmp_path, capsys, age):
    monkeypatch.setattr(monitor, "ACTIVE_NOTIFICATION", True)
    delivery = Mock()
    monkeypatch.setattr(monitor, "send_notification_channels", delivery)
    monkeypatch.setattr(monitor, "TRACK_SONGS", True)
    playback = Mock()
    for name in ("spotify_macos_play_song", "spotify_win_play_song", "spotify_linux_play_song"):
        monkeypatch.setattr(monitor, name, playback)
    timestamp = loop_environment.now - age
    destination = tmp_path / "observed.csv"
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(timestamp, playing=False), feed_entity(timestamp, playing=False)], str(destination))
    output = capsys.readouterr().out
    assert "Last played:\t\t\t" in output
    assert "Playback:" not in output
    assert "currently ACTIVE" not in output
    assert "Friend got ACTIVE" not in output
    assert "Songs played:" not in output
    delivery.assert_not_called()
    playback.assert_not_called()
    assert len(destination.read_text().splitlines()) == 1


# First observed playback of a paused startup track must open a session even with an unchanged timestamp
def test_live_first_playback_after_paused_startup_opens_session(loop_environment, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(monitor, "ACTIVE_NOTIFICATION", True)
    delivery = Mock(return_value=(True, False))
    monkeypatch.setattr(monitor, "send_notification_channels", delivery)
    timestamp = loop_environment.now - 30
    destination = tmp_path / "observed.csv"
    snapshots = [feed_entity(timestamp, playing=False), feed_entity(timestamp, playing=False), feed_entity(timestamp)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots, str(destination))
    output = capsys.readouterr().out
    assert "currently ACTIVE" not in output
    assert output.count("Friend got ACTIVE") == 1
    assert "\nTrack:\t\t\t\t" in output
    # The stale paused timestamp is not evidence of when playback resumed, so the session starts at the sample
    assert "Songs played:\t\t\t1\n" in output
    delivery.assert_called_once()
    assert delivery.call_args.args[0] == "active"
    assert delivery.call_args.args[2].startswith("Track: ")
    assert len(destination.read_text().splitlines()) == 2


# The session length follows the count only once a later track starts
@pytest.mark.parametrize("track_started_at,session_started_at,expected", [(1000, 1000, "1"), (1000, 0, "1"), (1000.6, 1000.2, "1"), (1245, 1000, "1 (4 minutes, 5 seconds)")])
def test_songs_played_text_omits_the_span_on_the_first_track(track_started_at, session_started_at, expected):
    assert monitor.songs_played_text(1, track_started_at, session_started_at) == expected


# A track first seen at startup reports its played time without a skip label
def test_live_track_change_reports_partial_startup_track_without_skip(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now), feed_entity(now), feed_entity(now + 1, track=OTHER_TRACK_URI)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "Artist - Second" in output
    assert "Songs played:\t\t\t2 (1 second)" in output
    assert "SKIPPED" not in output
    assert "Played for:" not in output
    assert "User played the previous track for: 1 second (out of 3 minutes, 20 seconds) (0%)\n─" in output
    assert output.index("User played the previous track for:") < output.index("Spotify user:")


# The time that opens every compact view line, such as "27 Sep, 17:10:18"
COMPACT_STAMP = r"\d{2} [A-Z][a-z]{2}, \d{2}:\d{2}:\d{2}"


# Compact view opens each session with a blank line and "Friend is Active..." and closes it with "Friend is Inactive..."
def test_compact_view_frames_each_session_with_activity_banners(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "COMPACT_VIEW", True)
    now = loop_environment.now
    snapshots = [feed_entity(now), feed_entity(now, playing=False), feed_entity(now, playing=False), feed_entity(now, playing=False), feed_entity(now)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    lines = capsys.readouterr().out.splitlines()

    banner_re = re.compile(COMPACT_STAMP + r": \*\*\* Friend is (Active|Inactive)\.\.\.$")
    song_re = re.compile(COMPACT_STAMP + r": \[\d+\] First - Artist \(Album\)$")
    events = []
    for index, line in enumerate(lines):
        banner = banner_re.match(line)
        if banner:
            events.append(banner.group(1))
            assert lines[index - 1 if banner.group(1) == "Active" else index + 1] == ""
        elif song_re.match(line):
            events.append("song")

    assert events == ["Active", "song", "Inactive", "Active", "song"]


# [NN] counts whole minutes from the "Friend is Active..." line, so it agrees with the printed times when monitoring starts mid-song
def test_compact_view_counts_minutes_from_the_active_banner(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "COMPACT_VIEW", True)
    now = loop_environment.now
    # Already two minutes into the first song when monitoring starts
    snapshots = [feed_entity(now - 120)] * 6 + [feed_entity(now + 180, track=OTHER_TRACK_URI)] * 2
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    lines = capsys.readouterr().out.splitlines()

    stamp = f"({COMPACT_STAMP})"
    banner = next(match.group(1) for match in (re.match(stamp + r": \*\*\* Friend is Active\.\.\.$", line) for line in lines) if match)
    songs = [match.groups() for match in (re.match(stamp + r": \[(\d+)\] ", line) for line in lines) if match]

    # The printed times carry no year. A leap year keeps 29 February parseable
    def parse(printed):
        return datetime.strptime(f"2000 {printed}", "%Y %d %b, %H:%M:%S")

    assert [minutes for _, minutes in songs] == ["00", "02"], songs
    for printed, minutes in songs:
        assert int(minutes) == int((parse(printed) - parse(banner)).total_seconds() // 60), (printed, minutes)


# A failing check and the recovery after it each get one compact view line
def test_compact_view_reports_a_failure_and_its_recovery(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "COMPACT_VIEW", True)
    now = loop_environment.now
    rejected = Exception("401 Unauthorized for url: https://spclient.wg.spotify.com/listening-activity/v1/feed")
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now), rejected, feed_entity(now)])
    lines = capsys.readouterr().out.splitlines()

    errors = [line for line in lines if re.match(COMPACT_STAMP + r": \*\*\* Error: ", line)]
    recoveries = [line for line in lines if re.match(COMPACT_STAMP + r": \*\*\* Activity checks recovered after ", line)]
    assert len(errors) == 1 and errors[0].endswith("*** Error: Spotify rejected the sp_dc cookie"), errors
    assert len(recoveries) == 1, recoveries


# After the initial report the screen shows only compact view lines, while the log, when enabled, keeps the full output
@pytest.mark.parametrize("logging_enabled", [True, False])
def test_compact_view_keeps_the_full_output_off_the_screen(loop_environment, monkeypatch, tmp_path, logging_enabled):
    monkeypatch.setattr(monitor, "COMPACT_VIEW", True)
    terminal = StringIO()
    monkeypatch.setattr(monitor.sys, "stdout", monitor.TerminalStream(terminal))
    logger = monitor.Logger(str(tmp_path / "monitor.log")) if logging_enabled else None
    if logger is not None:
        monkeypatch.setattr(monitor.sys, "stdout", logger)
    now = loop_environment.now
    rejected = Exception("401 Unauthorized for url: https://spclient.wg.spotify.com/listening-activity/v1/feed")
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now + 250, track=OTHER_TRACK_URI), rejected, feed_entity(now + 250, track=OTHER_TRACK_URI)])

    screen = terminal.getvalue().splitlines()
    start = next(index for index, line in enumerate(screen) if line.endswith("*** Friend is Active..."))
    assert "Username:\t\t\tFriend" in screen[:start]
    assert all(line == "" or re.match(COMPACT_STAMP + ": ", line) for line in screen[start:]), screen[start:]
    assert any(re.match(COMPACT_STAMP + r": \[\d+\] Second - Artist \(Album\)$", line) for line in screen)
    assert any(line.endswith("*** Error: Spotify rejected the sp_dc cookie" + (" (details in log)" if logging_enabled else "")) for line in screen)
    assert sum("*** Error:" in line for line in screen) == 1
    if logger is not None:
        logger.logfile.close()
        log = (tmp_path / "monitor.log").read_text(encoding="utf-8")
        for full_output in ("Spotify user:", "* Error: Spotify rejected the sp_dc cookie", "* Monitoring recovered for"):
            assert full_output in log


# Builds compact streams for installation during the test call after pytest resets stdout
@pytest.fixture(params=[False, True], ids=["screen", "log"])
def compact_output(monkeypatch, tmp_path, request):
    monkeypatch.setattr(monitor, "COMPACT_VIEW", True)
    terminal = StringIO()
    stream = monitor.TerminalStream(terminal)
    log_path = tmp_path / "monitor.log"
    with monkeypatch.context() as patch:
        patch.setattr(monitor.sys, "stdout", stream)
        logger = monitor.Logger(str(log_path)) if request.param else None
    yield terminal, log_path if logger is not None else None, logger if logger is not None else stream
    if logger is not None:
        logger.logfile.close()


# Metadata retries stay visible once per outage and recover independently of feed requests
@pytest.mark.parametrize("metadata_kind", ["track", "playlist"])
@pytest.mark.parametrize("feed_outage", [False, True])
def test_compact_view_reports_metadata_outages(loop_environment, monkeypatch, compact_output, metadata_kind, feed_outage):
    terminal, log_path, stream = compact_output
    monkeypatch.setattr(monitor.sys, "stdout", stream)
    now = loop_environment.now
    snapshots: list = [feed_entity(now), feed_entity(now), feed_entity(now + 30, track=OTHER_TRACK_URI)]
    if feed_outage:
        snapshots.append(requests.Timeout("feed timeout"))
    snapshots.extend([feed_entity(now + 30, track=OTHER_TRACK_URI)] * 2)
    first = live_track_info("token", TRACK_URI) if metadata_kind == "track" else ("Spotify", "")
    recovered = live_track_info("token", OTHER_TRACK_URI) if metadata_kind == "track" else ("Spotify", "")
    metadata = Mock(side_effect=[first, requests.Timeout("metadata timeout"), requests.Timeout("metadata timeout"), recovered])
    if metadata_kind == "playlist":
        for snapshot in snapshots:
            if isinstance(snapshot, dict):
                snapshot["followEntity"]["activity"]["contextUri"] = "spotify:playlist:1234567890abcdefghijkl"
        monkeypatch.setattr(monitor, "spotify_get_playlist_owner_and_image", metadata)
    run_live_snapshots(monkeypatch, loop_environment, snapshots, track_info=metadata if metadata_kind == "track" else live_track_info)

    screen = terminal.getvalue()
    assert metadata.call_count == 4
    assert screen.count("*** Error: Track metadata:") == 1
    assert screen.count("*** Track metadata recovered after") == 1
    assert screen.index("*** Error: Track metadata:") < screen.index("*** Track metadata recovered after") < screen.index("Second - Artist")
    if feed_outage:
        assert screen.count("*** Activity checks recovered after") == 1
        assert screen.index("*** Activity checks recovered after") < screen.index("*** Track metadata recovered after")
        assert "*** Monitoring recovered" not in screen
    if log_path is not None:
        assert "To fix:" in log_path.read_text(encoding="utf-8")


# The real metadata selector reports a fatal resource error before exiting a quiet screen
def test_compact_view_reports_fatal_metadata_errors(loop_environment, monkeypatch, compact_output):
    terminal, log_path, stream = compact_output
    monkeypatch.setattr(monitor.sys, "stdout", stream)
    monkeypatch.setattr(monitor, "spotify_has_oauth_app_credentials", lambda: False)
    error = OSError(errno.EMFILE, "Too many open files")
    monkeypatch.setattr(monitor, "spotify_get_track_info_web", Mock(side_effect=[live_track_info("token", TRACK_URI), error]))
    now = loop_environment.now
    with pytest.raises(SystemExit) as exited:
        run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now + 30, track=OTHER_TRACK_URI)], track_info=monitor.spotify_get_track_info)

    assert exited.value.code == 1
    screen = terminal.getvalue()
    assert screen.count("*** Error:") == 1
    assert monitor.classify_recovery_error(error).summary in screen
    if log_path is not None:
        assert "To fix:" in log_path.read_text(encoding="utf-8")


# A failed CSV write remains visible while later songs keep being reported
def test_compact_view_reports_csv_errors(loop_environment, monkeypatch, tmp_path, compact_output):
    terminal, log_path, stream = compact_output
    monkeypatch.setattr(monitor.sys, "stdout", stream)
    error = PermissionError("CSV is not writable")
    writer = Mock(side_effect=[None, error, None])
    monkeypatch.setattr(monitor, "write_csv_entry", writer)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now + 30, track=OTHER_TRACK_URI), feed_entity(now + 60, track=THIRD_TRACK_URI)], str(tmp_path / "tracks.csv"))

    screen = terminal.getvalue()
    assert writer.call_count == 3
    assert screen.count("*** Error:") == 1
    assert monitor.classify_recovery_error(error, "file_write").summary in screen
    assert screen.index("*** Error:") < screen.index("Third - Artist")
    if log_path is not None:
        assert "To fix:" in log_path.read_text(encoding="utf-8")


# Only confirmed visibility loss and its return get compact status lines without closing the session
@pytest.mark.parametrize("misses", [1, 3])
@pytest.mark.parametrize("removed", [False, True])
def test_compact_view_reports_confirmed_visibility_changes(loop_environment, monkeypatch, compact_output, misses, removed):
    terminal, log_path, stream = compact_output
    monkeypatch.setattr(monitor.sys, "stdout", stream)
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_COUNTER", 2)
    lookup = Mock(return_value=removed)
    monkeypatch.setattr(monitor, "is_user_removed", lookup)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now)] * 2 + [None] * misses + [feed_entity(now)])

    screen = terminal.getvalue()
    expected = int(misses >= 2)
    assert lookup.call_count == expected
    assert screen.count("*** Friend is no longer visible (playback unknown)") == expected
    assert screen.count("*** Friend is visible again after") == expected
    assert screen.count("*** Error: The Spotify target profile returned HTTP 404") == expected * int(removed)
    assert screen.count("*** Friend is Active...") == 1
    assert "*** Friend is Inactive..." not in screen
    if log_path is not None and expected:
        assert "is visible again after" in log_path.read_text(encoding="utf-8")


# A long confirmed absence keeps its follow and sharing advice visible once
def test_compact_view_reports_long_absence_advice(loop_environment, monkeypatch, compact_output):
    terminal, _, stream = compact_output
    monkeypatch.setattr(monitor.sys, "stdout", stream)
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_COUNTER", 2)
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL", 4 * 3600)
    monkeypatch.setattr(monitor, "is_user_removed", lambda *args, **kwargs: False)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now)] * 2 + [None] * 5)

    screen = terminal.getvalue()
    assert screen.count("*** Friend is no longer visible") == 1
    assert screen.count("*** Warning: Friend has not been visible") == 1
    assert "Check following and activity sharing" in screen


# Stopped playback ends after the inactivity timer and a same-track restart opens one session
def test_live_inactivity_and_same_track_restart(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now), feed_entity(now, playing=False), feed_entity(now, playing=False), feed_entity(now, playing=False), feed_entity(now)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert output.count("Friend got INACTIVE") == 1
    assert output.count("Friend got ACTIVE") == 1
    assert "User played the last track for: 0 seconds (out of 3 minutes, 20 seconds) (0%)\n─" in output
    assert "*** User played 1 songs" in output
    assert "User paused music" not in output
    assert "Songs played:\t\t\t2" not in output


# Fresh paused timestamps and track changes cannot open a session without observed playback
def test_recent_stopped_activity_does_not_start_a_session(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now - 300, playing=False), feed_entity(now, playing=False, track=OTHER_TRACK_URI)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "Friend got ACTIVE" not in output
    assert "Last played:" in output
    assert "\nTrack:\t\t\t\t" not in output
    assert "Songs played:" not in output


# Feed timestamps time the pause, resume and next-track boundaries while pauses are excluded from played time
def test_live_timing_uses_feed_timestamps_and_subtracts_pauses():
    timing = monitor.LivePlaybackTiming()
    timing.observe(1000, True, 60, 990)
    timing.start_track(1000, False, new_session=True, source_ts=990, duration=200, max_gap=60)
    assert timing.track_started_at == timing.session_started_at == 990
    timing.observe(1030, True, 60, 990)
    assert timing.observe(1060, False, 60, 1050) == ("paused", 60)
    timing.observe(1090, False, 60, 1050)
    assert timing.observe(1120, True, 60, 1110) == ("resumed", 60)
    timing.observe(1150, True, 60, 1110)
    assert timing.played_seconds(1150) == 100
    assert (timing.pauses, timing.paused_seconds) == (1, 60)
    timing.observe(1180, True, 60, 1170, track_changed=True)
    assert timing.track_seconds == 120
    assert timing.played_for(200, 1, followed=True) == ("2 minutes (out of 3 minutes, 20 seconds) (60%)", False, True)
    timing.start_track(1180, True, source_ts=1170, duration=200, max_gap=60)
    assert timing.precise and timing.track_started_at == 1170
    timing.observe(1210, True, 60, 1170)
    timing.observe(1240, True, 60, 1230, track_changed=True)
    assert timing.track_seconds == 60
    assert timing.played_for(200, 1, followed=True) == ("1 minute (out of 3 minutes, 20 seconds) - SKIPPED (30%)", True, True)
    timing.start_track(1240, True, source_ts=1230, duration=200, max_gap=60)
    for sample in range(1270, 1441, 30):
        timing.observe(sample, True, 60, 1230)
    assert timing.played_seconds(1440) == 210
    timing.observe(1470, True, 60, 1431, track_changed=True)
    assert timing.played_for(200, 1) == ("3 minutes, 21 seconds", False, False)


# Unchanged or future feed timestamps fall back to local sample times and mark the track imprecise
def test_live_timing_ignores_untrusted_feed_timestamps():
    timing = monitor.LivePlaybackTiming()
    timing.observe(1000, True, 60, 1000)
    timing.start_track(1000, False, new_session=True, source_ts=1000, duration=200, max_gap=60)
    assert timing.observe(1030, False, 60, 1000) == ("paused", 0)
    assert timing.observe(1060, True, 60, 1000) == ("resumed", 60)
    timing.observe(1090, True, 60, 1160, track_changed=True)
    assert timing.track_seconds == 30
    assert not timing.precise


# Missing observations and backward clock changes invalidate skip classification without inventing playback time
@pytest.mark.parametrize("next_sample", [1300, 1040])
def test_live_timing_gaps_disable_skip_estimates(next_sample):
    timing = monitor.LivePlaybackTiming()
    timing.observe(1000, True, 60, 990)
    timing.start_track(1000, False, new_session=True, source_ts=990, duration=200, max_gap=60)
    timing.observe(1030, True, 60, 1020, track_changed=True)
    timing.start_track(1030, True, source_ts=1020, duration=200, max_gap=60)
    assert timing.start_observed and timing.precise
    timing.observe(1060, True, 60, 1020)
    timing.observe(next_sample, True, 60, 1020)
    assert timing.played_seconds(next_sample) == 40
    assert not timing.start_observed and not timing.precise
    timing.observe(next_sample + 30, True, 60, next_sample + 20, track_changed=True)
    assert timing.track_seconds == 60
    assert timing.played_for(200, 31, followed=True) == ("1 minute (out of 3 minutes, 20 seconds) (30%)", False, True)


# Supplies track durations matching a real three-track listening session
def session_track_info(token, uri):
    info = live_track_info(token, uri)
    info["sp_track_duration"] = {TRACK_URI: 202, OTHER_TRACK_URI: 239, THIRD_TRACK_URI: 268}[uri]
    return info


# Played time follows the feed's track-start timestamps rather than polling moments, so fully played tracks are not reported as cut short
def test_live_full_tracks_follow_feed_timestamps(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    starts = [(now - 5, TRACK_URI), (now + 198, OTHER_TRACK_URI), (now + 438, THIRD_TRACK_URI)]
    snapshots = []
    # The loop processes the first two snapshots at the same moment, then one per polling interval
    for sample in range(17):
        sampled_at = now if sample == 0 else now + 30 * (sample - 1)
        started, track = [entry for entry in starts if entry[0] <= sampled_at][-1]
        snapshots.append(feed_entity(started, track=track))
    run_live_snapshots(monkeypatch, loop_environment, snapshots, track_info=session_track_info)
    output = capsys.readouterr().out
    assert "User played the previous track for" not in output
    assert "Songs played:\t\t\t2 (3 minutes, 23 seconds)" in output
    assert "Songs played:\t\t\t3 (7 minutes, 23 seconds)" in output


# Cut-short tracks are measured between feed timestamps and only observed starts can be skipped
def test_live_cut_short_tracks_use_feed_timestamps(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    # Track changes are noticed 20 and 5 seconds after the feed timestamps, so local sample times alone would report 60 and 90 seconds
    snapshots = [feed_entity(now - 5), feed_entity(now - 5), feed_entity(now - 5), feed_entity(now + 40, track=OTHER_TRACK_URI), feed_entity(now + 40, track=OTHER_TRACK_URI), feed_entity(now + 40, track=OTHER_TRACK_URI), feed_entity(now + 145, track=THIRD_TRACK_URI)]
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "User played the previous track for: 45 seconds (out of 3 minutes, 20 seconds) (22%)" in output
    assert "User played the previous track for: 1 minute, 45 seconds (out of 3 minutes, 20 seconds) - SKIPPED (52%)" in output
    assert "Songs played:\t\t\t2 (45 seconds)" in output
    assert "Songs played:\t\t\t3 (2 minutes, 30 seconds)" in output


# Skips belong to the previous track and inactive reports summarize the last track, pauses and skips
def test_live_skips_follow_previous_track_and_inactive_report_summarizes_session(loop_environment, monkeypatch, tmp_path, capsys):
    for setting in ("ACTIVE_NOTIFICATION", "SONG_NOTIFICATION", "INACTIVE_NOTIFICATION"):
        monkeypatch.setattr(monitor, setting, True)
    delivery = Mock(return_value=(True, False))
    monkeypatch.setattr(monitor, "send_notification_channels", delivery)
    now = loop_environment.now
    snapshots = [
        feed_entity(now),
        feed_entity(now),
        feed_entity(now, track=OTHER_TRACK_URI),
        feed_entity(now, track=OTHER_TRACK_URI),
        feed_entity(now, playing=False, track=OTHER_TRACK_URI),
        feed_entity(now, track=OTHER_TRACK_URI),
        feed_entity(now, track=THIRD_TRACK_URI),
        feed_entity(now, playing=False, track=THIRD_TRACK_URI),
        feed_entity(now, playing=False, track=THIRD_TRACK_URI),
        feed_entity(now, playing=False, track=THIRD_TRACK_URI),
    ]
    destination = tmp_path / "observed.csv"
    run_live_snapshots(monkeypatch, loop_environment, snapshots, str(destination))
    output = capsys.readouterr().out
    assert "User played the previous track for: 30 seconds (out of 3 minutes, 20 seconds) (15%)\n─" in output
    assert "User played the previous track for: 1 minute (out of 3 minutes, 20 seconds) - SKIPPED (30%)\n─" in output
    assert output.count("SKIPPED") == 1
    assert "User PAUSED playing after 1 minute\nLast activity:\t\t\t" in output
    assert "User RESUMED playing after 1 minute\n\nTimestamp:" in output
    assert "User played the last track for: 0 seconds (out of 16 minutes, 40 seconds) (0%)\n─" in output
    assert "*** User paused music 1 times for 1 minute (40%)" in output
    assert "*** User played 3 songs, skipped 1 songs (33%)" in output
    assert "estimated" not in output
    assert output.count("Friend got INACTIVE") == 1
    assert len(destination.read_text().splitlines()) == 4
    assert [call.args[0] for call in delivery.call_args_list] == ["active", "song", "song", "inactive"]
    assert "User played the previous track (Artist - First) for: 30 seconds (out of 3 minutes, 20 seconds) (15%)" in delivery.call_args_list[1].args[2]
    body = delivery.call_args.args[2]
    assert "User paused music 1 times for 1 minute (40%)" in body
    assert "User played 3 songs, skipped 1 songs (33%)" in body
    assert "Second" in body.split("Recently listened songs in this session:", 1)[1].split("SKIPPED", 1)[0]
    assert "Third" not in body.split("Recently listened songs in this session:", 1)[1].split("SKIPPED", 1)[0]
    # The last-track line joins the session summary after the song counts with the time in bold
    assert "User played 3 songs, skipped 1 songs (33%)\n\nUser played the last track for: 0 seconds (out of 16 minutes, 40 seconds) (0%)\n\nRecently listened songs in this session:" in body
    assert "Duration: 16 minutes, 40 seconds\n\nUser played the last track" not in body
    assert "User played the last track for: <b>0 seconds</b> (out of 16 minutes, 40 seconds) (0%)<br><br>Recently listened songs" in delivery.call_args.args[3]
    assert "for: <b>30 seconds</b> (out of 3 minutes, 20 seconds) (15%)" in delivery.call_args_list[1].args[3]


# Same-track timestamp moves are position changes unless they land on a predicted finish, and a finish is settled by the next sample
def test_live_timing_classifies_same_track_timestamp_moves():
    timing = monitor.LivePlaybackTiming()
    timing.observe(900, True, 60, 900)
    timing.start_track(900, True, new_session=True, source_ts=900, duration=50, max_gap=60)
    assert timing.observe(1000, True, 60, 1000, track_changed=True) == ("", 0)
    timing.start_track(1000, True, source_ts=1000, duration=50, max_gap=60)
    assert timing.finishes == [(1050, 1000, "start")]
    # Spotify reports the same start again two seconds later, which keeps the original anchor
    assert timing.observe(1005, True, 60, 1002) == ("", 0)
    assert timing.anchor_ts == 1000
    assert timing.observe(1040, True, 60, 1037) == ("", 0)
    assert timing.anchor_ts == 1037 and timing.finishes[-1] == (1087, 1037, "seek") and not timing.repeat_confirmed()
    # The finish lands where the observed start predicts it, so the earlier update did not move the playhead
    assert timing.observe(1050, True, 60, 1048) == ("", 0)
    assert timing.repeat_confirmed() and timing.proven_restart() is None
    assert timing.observe(1055, True, 60, 1049, track_changed=True) == ("", 0)
    assert timing.event_trusted and timing.track_seconds == 50
    assert timing.played_for(50, 1) == ("50 seconds", False, False)
    timing.start_track(1055, True, source_ts=1049, duration=50, max_gap=60)
    assert not timing.repeat_confirmed() and timing.finishes == [(1099, 1049, "start")]


# Starts timing a 200 second track whose start at 1000 was observed at a change and confirmed by steady checks until 1075
def steady_live_timing():
    timing = monitor.LivePlaybackTiming()
    timing.observe(900, True, 60, 900)
    timing.start_track(900, True, new_session=True, source_ts=900, duration=200, max_gap=60)
    timing.observe(950, True, 60, 900)
    timing.observe(1005, True, 60, 1000, track_changed=True)
    timing.start_track(1005, True, source_ts=1000, duration=200, max_gap=60)
    for sampled_at in (1015, 1045, 1075):
        timing.observe(sampled_at, True, 60, 1000)
    return timing


# A track change seen while the feed republishes the playing track starts the new track where the previous one was predicted to finish, since its first timestamp may be a republish
@pytest.mark.parametrize("finishing", [False, True])
def test_live_timing_storm_starts_the_next_track_at_the_predicted_finish(finishing):
    timing = steady_live_timing()
    for sampled_at in range(1100, 1200, 10):
        timing.observe(sampled_at, True, 60, sampled_at - 2)
    assert timing.storming() and timing.finishes == [(1200, 1000, "start")]
    if finishing:
        timing.observe(1200, True, 60, 1197)
        assert timing.repeat_confirmed()
    timing.observe(1210, True, 60, 1206, track_changed=True)
    assert timing.track_seconds == 200 and timing.precise
    assert timing.played_for(200, 1, followed=True) == ("3 minutes, 20 seconds", False, False)
    timing.start_track(1210, True, source_ts=1206, duration=180, max_gap=60)
    assert timing.track_started_at == 1200 and timing.precise and timing.finishes == [(1380, 1200, "start")]


# A skip during a storm is placed between the two checks around it and leaves both tracks without a precise boundary
def test_live_timing_storm_places_a_skip_between_the_checks():
    timing = steady_live_timing()
    for sampled_at in (1100, 1110, 1120):
        timing.observe(sampled_at, True, 60, sampled_at - 2)
    timing.observe(1130, True, 60, 1128, track_changed=True)
    assert timing.track_seconds == 123 and not timing.precise
    timing.start_track(1130, True, source_ts=1128, duration=180, max_gap=60)
    assert timing.track_started_at == 1123 and not timing.precise
    # The finish follows the latest possible start, so a republish cannot settle it before the track can have ended
    assert timing.finishes == [(1308, 1128, "unobserved")]


# A storm that begins with a track shows that its first timestamp may be a republish, so the start moves to the middle of its window unless a steady check confirmed it first
@pytest.mark.parametrize("confirmed", [False, True])
def test_live_timing_storm_reopens_an_unconfirmed_start(confirmed):
    timing = monitor.LivePlaybackTiming()
    timing.observe(900, True, 60, 900)
    timing.start_track(900, True, new_session=True, source_ts=900, duration=200, max_gap=60)
    timing.observe(950, True, 60, 900)
    timing.observe(1000, True, 60, 900)
    timing.observe(1010, True, 60, 1008, track_changed=True)
    timing.start_track(1010, True, source_ts=1008, duration=200, max_gap=60)
    assert timing.start_window == (997, 1008) and timing.precise
    if confirmed:
        timing.observe(1020, True, 60, 1008)
    for sampled_at in (1030, 1040):
        timing.observe(sampled_at, True, 60, sampled_at - 2)
    assert timing.storming()
    if confirmed:
        assert timing.track_started_at == 1008 and timing.precise and timing.finishes == [(1208, 1008, "start")]
    else:
        assert timing.track_started_at == 1002.5 and not timing.precise and timing.finishes == [(1208, 1008, "unobserved")]
        assert timing.played_seconds(1040) == 37.5


# Moved timestamps separated by a steady check or a pause are position changes rather than a storm and keep their restart proofs
def test_live_timing_separate_moves_are_not_a_storm():
    timing = steady_live_timing()
    timing.observe(1100, True, 60, 1098)
    timing.observe(1110, True, 60, 1098)
    timing.observe(1120, True, 60, 1118)
    timing.observe(1130, False, 60, 1128)
    timing.observe(1140, True, 60, 1138)
    timing.observe(1150, True, 60, 1148)
    assert not timing.storming()
    assert [kind for _, _, kind in timing.finishes] == ["start", "seek", "seek", "seek"]


# Formats the played-for text for HTML bodies with the time and the SKIPPED mark in bold
@pytest.mark.parametrize("text,expected", [("30 seconds (out of 3 minutes) (16%)", "<b>30 seconds</b> (out of 3 minutes) (16%)"), ("1 minute (out of 3 minutes) - SKIPPED (33%)", "<b>1 minute</b> (out of 3 minutes) - <b>SKIPPED</b> (33%)"), ("3 minutes", "<b>3 minutes</b>")])
def test_format_played_for_html(text, expected):
    assert monitor.format_played_for_html(text) == expected


# A feed timestamp landing where the track is predicted to finish, followed by the same track still playing, is the same track played again and counted as a song on loop
def test_live_repeats_count_as_plays_and_loops(loop_environment, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(monitor, "SONG_ON_LOOP_VALUE", 3)
    now = loop_environment.now
    starts = [now, now + 200, now + 400]
    snapshots = []
    for sample in range(17):
        sampled_at = now if sample == 0 else now + 30 * (sample - 1)
        snapshots.append(feed_entity([started for started in starts if started <= sampled_at][-1]))
    snapshots.extend(feed_entity(now + 460, playing=False) for _ in range(3))
    destination = tmp_path / "observed.csv"
    run_live_snapshots(monkeypatch, loop_environment, snapshots, str(destination))
    output = capsys.readouterr().out
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 3
    assert "User played the previous track for" not in output
    assert "Songs played:\t\t\t2 (3 minutes, 20 seconds)" in output
    assert "Songs played:\t\t\t3 (6 minutes, 40 seconds)" in output
    assert output.count("User plays song on LOOP (3 times)") == 1
    assert f"Last activity:\t\t\t{monitor.get_date_from_ts(now + 200)}" not in output
    assert "User played the last track for: 1 minute (out of 3 minutes, 20 seconds) (30%)\n─" in output
    assert "*** User played 3 songs\n*** User played 1 songs on loop\n\n*** Last activity:" in output
    assert len(destination.read_text().splitlines()) == 4


# A same-track timestamp move that lands on no predicted finish moved the playhead, which shows as an overlong played time once the track finishes late
def test_live_position_changes_extend_the_played_time(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now, track=OTHER_TRACK_URI)] * 2 + [feed_entity(now + 30)] * 5 + [feed_entity(now + 180)] * 6 + [feed_entity(now + 360)] * 2 + [feed_entity(now + 400, track=OTHER_TRACK_URI)] + [feed_entity(now + 430, playing=False, track=OTHER_TRACK_URI)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "User played the previous track for: 5 minutes, 30 seconds (out of 3 minutes, 20 seconds) (165%)\n─" in output
    assert "User played the previous track for: 40 seconds (out of 3 minutes, 20 seconds) - SKIPPED (20%)\n─" in output
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 2
    assert "Songs played:\t\t\t3 (6 minutes)" in output
    assert "LOOP" not in output


# Local playback mirrors pause and resume without restarting the current track
@pytest.mark.parametrize("system,function", [("Darwin", "spotify_macos_play_pause"), ("Linux", "spotify_linux_play_pause")])
def test_live_pause_resume_controls_local_playback(loop_environment, monkeypatch, system, function):
    monkeypatch.setattr(monitor, "TRACK_SONGS", True)
    monkeypatch.setattr(monitor.platform, "system", lambda: system)
    start = Mock()
    for name in ("spotify_macos_play_song", "spotify_linux_play_song"):
        monkeypatch.setattr(monitor, name, start)
    control = Mock()
    monkeypatch.setattr(monitor, function, control)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now), feed_entity(now, playing=False), feed_entity(now)])
    start.assert_called_once()
    assert [call.args[0] for call in control.call_args_list] == ["pause", "play"]


# Resuming with a different track reports the resume before settling the previous track and starting the new one
def test_live_resume_with_a_different_track_reports_resume_first(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "TRACK_SONGS", True)
    monkeypatch.setattr(monitor.platform, "system", lambda: "Darwin")
    start = Mock()
    monkeypatch.setattr(monitor, "spotify_macos_play_song", start)
    control = Mock()
    monkeypatch.setattr(monitor, "spotify_macos_play_pause", control)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now, playing=False), feed_entity(now + 25, track=OTHER_TRACK_URI)])
    output = capsys.readouterr().out
    assert "User RESUMED playing after 25 seconds\n\nTimestamp:" in output
    assert output.index("User RESUMED playing") < output.index("User played the previous track for: 0 seconds (out of 3 minutes, 20 seconds) (0%)") < output.index("Spotify user:")
    assert "Songs played:\t\t\t2 (25 seconds)" in output
    assert start.call_count == 2
    assert [call.args[0] for call in control.call_args_list] == ["pause", "play"]


# Inactivity after a live pause leaves the local client alone, so music started locally after the pause keeps playing
@pytest.mark.parametrize("system,function", [("Darwin", "spotify_macos_play_pause"), ("Linux", "spotify_linux_play_pause")])
def test_live_inactivity_after_a_pause_does_not_pause_again(loop_environment, monkeypatch, capsys, system, function):
    monkeypatch.setattr(monitor, "TRACK_SONGS", True)
    monkeypatch.setattr(monitor.platform, "system", lambda: system)
    for name in ("spotify_macos_play_song", "spotify_linux_play_song"):
        monkeypatch.setattr(monitor, name, Mock())
    control = Mock()
    monkeypatch.setattr(monitor, function, control)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now)] + [feed_entity(now, playing=False)] * 4)
    assert capsys.readouterr().out.count("Friend got INACTIVE") == 1
    assert [call.args[0] for call in control.call_args_list] == ["pause"]


# A resume clears the earlier pause, so only the last pause before inactivity counts
def test_live_inactivity_after_pause_resume_pause_does_not_pause_again(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "TRACK_SONGS", True)
    monkeypatch.setattr(monitor.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(monitor, "spotify_macos_play_song", Mock())
    control = Mock()
    monkeypatch.setattr(monitor, "spotify_macos_play_pause", control)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now), feed_entity(now, playing=False), feed_entity(now)] + [feed_entity(now, playing=False)] * 4)
    assert capsys.readouterr().out.count("Friend got INACTIVE") == 1
    assert [call.args[0] for call in control.call_args_list] == ["pause", "play", "pause"]


# A configured finishing track still plays on inactivity after a live pause and is paused after its delay
def test_live_inactivity_after_a_pause_still_plays_the_finishing_track(loop_environment, monkeypatch):
    monkeypatch.setattr(monitor, "TRACK_SONGS", True)
    monkeypatch.setattr(monitor.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(monitor, "SP_USER_GOT_OFFLINE_TRACK_ID", "finishingtrack")
    monkeypatch.setattr(monitor, "SP_USER_GOT_OFFLINE_DELAY_BEFORE_PAUSE", 5)
    start = Mock()
    monkeypatch.setattr(monitor, "spotify_macos_play_song", start)
    control = Mock()
    monkeypatch.setattr(monitor, "spotify_macos_play_pause", control)
    now = loop_environment.now
    # The finishing track delay is one more sleep, so one more snapshot keeps the run going until the loop waits again
    run_live_snapshots(monkeypatch, loop_environment, [feed_entity(now), feed_entity(now)] + [feed_entity(now, playing=False)] * 5)
    assert [call.args[0] for call in start.call_args_list] == [TRACK_URI.split(":")[-1], "finishingtrack"]
    assert [call.args[0] for call in control.call_args_list] == ["pause", "pause"]


# The live backend polls at the active interval while a session is open and at the offline interval otherwise
def test_live_polling_follows_the_session_state(loop_environment, monkeypatch):
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_ACTIVE_CHECK_INTERVAL", 10)
    now = loop_environment.now
    snapshots = [feed_entity(now, playing=False), feed_entity(now, playing=False), feed_entity(now + 30), feed_entity(now + 30)] + [feed_entity(now + 30, playing=False)] * 5
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    assert loop_environment.sleeps == [30, 10, 10, 10, 10, 10, 10, 30]


# Pause updates leave CSV and notification counts unchanged while one new track adds one event
def test_live_csv_and_notifications_count_track_changes(loop_environment, monkeypatch, tmp_path):
    monkeypatch.setattr(monitor, "ACTIVE_NOTIFICATION", True)
    monkeypatch.setattr(monitor, "SONG_NOTIFICATION", True)
    delivery = Mock(return_value=(True, False))
    monkeypatch.setattr(monitor, "send_notification_channels", delivery)
    now = loop_environment.now
    snapshots = [feed_entity(now), feed_entity(now + 1, playing=False), feed_entity(now + 30), feed_entity(now + 60, track=OTHER_TRACK_URI)]
    destination = tmp_path / "observed.csv"
    run_live_snapshots(monkeypatch, loop_environment, snapshots, str(destination))
    assert len(destination.read_text().splitlines()) == 3
    assert delivery.call_count == 2
    assert delivery.call_args.args[2].startswith("Track: ")
    assert "Songs played: 2 (1 minute)" in delivery.call_args.args[2]
    assert "User played the previous track (Artist - First) for: 30 seconds (out of 3 minutes, 20 seconds) (15%)" in delivery.call_args.args[2]
    assert "SKIPPED" not in delivery.call_args.args[2]


# The predicted finish moves by the paused time, so a track that plays to its end after a resume finishes where expected
def test_live_timing_shifts_the_finish_by_the_paused_time():
    timing = monitor.LivePlaybackTiming()
    timing.observe(900, True, 60, 900)
    timing.start_track(900, True, new_session=True, source_ts=900, duration=200, max_gap=60)
    assert timing.observe(950, True, 60, 950, track_changed=True) == ("", 0)
    timing.start_track(950, True, source_ts=950, duration=200, max_gap=60)
    assert timing.finishes == [(1150, 950, "start")]
    assert timing.observe(1010, False, 60, 1000) == ("paused", 100)
    assert timing.observe(1070, True, 60, 1060) == ("resumed", 60)
    assert timing.finishes == [(1210, 950, "start")]
    assert timing.observe(1120, True, 60, 1060) == ("", 0)
    assert timing.observe(1160, True, 60, 1150) == ("", 0)
    assert not timing.repeat_confirmed()
    assert timing.observe(1215, True, 60, 1208) == ("", 0)
    assert timing.repeat_confirmed()


# A finish one track length after a position change proves that the change put the playhead at the track start, so the play that began there can be split off
def test_live_timing_proves_a_restart_after_a_position_change():
    timing = monitor.LivePlaybackTiming()
    timing.observe(1000, True, 60, 1000)
    timing.start_track(1000, True, new_session=True, source_ts=1000, duration=200, max_gap=60)
    assert timing.finishes == [(1200, 1000, "unobserved")]
    assert timing.observe(1055, True, 60, 1050) == ("", 0)
    for sampled_at in (1105, 1155, 1205):
        assert timing.observe(sampled_at, True, 60, 1050) == ("", 0)
    assert timing.observe(1255, True, 60, 1250) == ("", 0)
    assert timing.repeat_confirmed() and timing.proven_restart() == 1050
    timing.split_at_restart(1050)
    assert timing.played_for(200, 1) == ("50 seconds (out of 3 minutes, 20 seconds) (25%)", False, True)
    timing.start_repeat(1050)
    assert timing.track_started_at == 1050 and timing.finishes == [(1250, 1050, "start")]
    assert timing.repeat_confirmed() and timing.proven_restart() is None
    assert timing.observe(1255, True, 60, 1250, track_changed=True) == ("", 0)
    assert timing.played_for(200, 1) == ("3 minutes, 20 seconds", False, False)
    timing.start_track(1255, True, source_ts=1250, duration=200, max_gap=60)
    assert not timing.repeat_confirmed() and timing.finishes == [(1450, 1250, "start")]


# A position change that lands a few seconds into the track ends sooner than a restart would, so the finish credits the play from its start
@pytest.mark.parametrize("finish_ts, proven", [(1247, True), (1246, False)])
def test_live_timing_proves_a_restart_only_when_the_finish_lands_close_to_one_length_after_the_move(finish_ts, proven):
    timing = monitor.LivePlaybackTiming()
    timing.observe(1000, True, 60, 1000)
    timing.start_track(1000, True, new_session=True, source_ts=1000, duration=200, max_gap=60)
    assert timing.observe(1055, True, 60, 1050) == ("", 0)
    for sampled_at in (1105, 1155, 1205):
        assert timing.observe(sampled_at, True, 60, 1050) == ("", 0)
    assert timing.observe(finish_ts + 2, True, 60, finish_ts) == ("", 0)
    assert timing.repeat_confirmed()
    assert (timing.proven_restart() == 1050) == proven
    if not proven:
        assert timing.observe(1251, True, 60, finish_ts + 1, track_changed=True) == ("", 0)
        assert timing.played_for(200, 1) == ("4 minutes, 6 seconds (out of 3 minutes, 20 seconds) (123%)", False, True)


# A position change landing a few seconds into the track is not turned into a backdated play when the track finishes sooner than a restart would
def test_live_position_change_near_the_start_is_not_a_restart(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now)] * 3 + [feed_entity(now + 50)] * 7 + [feed_entity(now + 245)] + [feed_entity(now + 246)] * 2 + [feed_entity(now + 330, playing=False)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "SKIPPED" not in output
    assert "User played the previous track for: 4 minutes, 5 seconds (out of 3 minutes, 20 seconds) (123%)\n─" in output
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 2
    assert "Songs played:\t\t\t2 (4 minutes, 6 seconds)" in output
    assert "*** User played 2 songs" in output


# A track restarted part-way through a play is reported once the next full play proves it, as a backdated track block that counts and loops like any other play
def test_live_restart_part_way_through_a_play_is_reported_when_the_next_play_proves_it(loop_environment, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(monitor, "SONG_ON_LOOP_VALUE", 3)
    now = loop_environment.now
    snapshots = [feed_entity(now)] * 3 + [feed_entity(now + 50)] * 3 + [feed_entity(now + 150)] * 7 + [feed_entity(now + 350)] * 2 + [feed_entity(now + 380, playing=False)] * 3
    destination = tmp_path / "observed.csv"
    run_live_snapshots(monkeypatch, loop_environment, snapshots, str(destination))
    output = capsys.readouterr().out
    assert "User played the previous track for: 2 minutes, 30 seconds (out of 3 minutes, 20 seconds) (75%)\n─" in output
    assert output.count("User played the previous track for") == 1
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 3
    assert "Songs played:\t\t\t2 (2 minutes, 30 seconds)" in output
    assert "Songs played:\t\t\t3 (5 minutes, 50 seconds)" in output
    assert output.count("User plays song on LOOP (3 times)") == 1
    assert "User played the last track for: 30 seconds (out of 3 minutes, 20 seconds) (15%)\n─" in output
    assert "*** User played 3 songs\n*** User played 1 songs on loop" in output
    assert len(destination.read_text().splitlines()) == 4
    # The backdated play is reported without another check or sleep
    assert len(loop_environment.sleeps) == len(snapshots) - 1


# A track that plays to its end after a pause and resume counts as a repeat
def test_live_restart_after_a_resume_counts_as_a_play(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now, track=OTHER_TRACK_URI)] * 2 + [feed_entity(now + 30)] + [feed_entity(now + 55, playing=False)] * 2 + [feed_entity(now + 110)] * 6 + [feed_entity(now + 285)] * 2 + [feed_entity(now + 340, playing=False)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "User PAUSED playing after 55 seconds" in output
    assert "User RESUMED playing after 55 seconds" in output
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 2
    assert "Songs played:\t\t\t3 (4 minutes, 45 seconds)" in output
    assert "*** User played 3 songs" in output


# A track that ended a few seconds before its length and was followed by another one is labelled as crossfaded, as with the legacy backend
@pytest.mark.parametrize("played,followed,expected", [(194, True, "3 minutes, 14 seconds (out of 3 minutes, 20 seconds) (97% - crossfade enabled)"), (194, False, "3 minutes, 14 seconds (out of 3 minutes, 20 seconds) (97%)"), (188, True, "3 minutes, 8 seconds (out of 3 minutes, 20 seconds) (94%)")])
def test_live_timing_labels_crossfaded_tracks(monkeypatch, played, followed, expected):
    monkeypatch.setattr(monitor, "DETECT_CROSSFADED_SONGS", True)
    monkeypatch.setattr(monitor, "CROSSFADE_DETECTION_MIN", 0.96)
    monkeypatch.setattr(monitor, "CROSSFADE_DETECTION_MAX", 0.99)
    timing = monitor.LivePlaybackTiming()
    timing.observe(1000, True, 60, 1000)
    timing.start_track(1000, True, new_session=True, source_ts=1000, duration=200, max_gap=60)
    for sampled_at in (1050, 1100, 1150):
        timing.observe(sampled_at, True, 60, 1000)
    timing.observe(1000 + played + 2, True, 60, 1000 + played, track_changed=True)
    assert timing.played_for(200, 1, followed=followed) == (expected, False, True)
    monkeypatch.setattr(monitor, "DETECT_CROSSFADED_SONGS", False)
    assert "crossfade" not in timing.played_for(200, 1, followed=followed)[0]


# A track that the next one cut short by a few seconds is reported as crossfaded before the next track block
def test_live_crossfaded_track_is_labelled_before_the_next_track(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "DETECT_CROSSFADED_SONGS", True)
    monkeypatch.setattr(monitor, "CROSSFADE_DETECTION_MIN", 0.96)
    monkeypatch.setattr(monitor, "CROSSFADE_DETECTION_MAX", 0.99)
    now = loop_environment.now
    snapshots = [feed_entity(now, track=OTHER_TRACK_URI)] * 2 + [feed_entity(now + 30)] * 7 + [feed_entity(now + 224, track=OTHER_TRACK_URI)] + [feed_entity(now + 260, playing=False, track=OTHER_TRACK_URI)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "User played the previous track for: 3 minutes, 14 seconds (out of 3 minutes, 20 seconds) (97% - crossfade enabled)\n─" in output
    assert "User played the last track for: 36 seconds (out of 3 minutes, 20 seconds) (18%)\n─" in output
    assert output.count("crossfade enabled") == 1


# The live feed drops a user who starts a private session, so a short absence is confirmed by two checks, timed on return, sent as an activity notification and listed in the session summary
def test_live_target_out_of_view_is_reported_timed_and_summarized(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_COUNTER", 2)
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL", 180)
    monkeypatch.setattr(monitor, "ACTIVE_NOTIFICATION", True)
    monkeypatch.setattr(monitor, "INACTIVE_NOTIFICATION", True)
    delivery = Mock(return_value=(False, False))
    monkeypatch.setattr(monitor, "send_notification_channels", delivery)
    monkeypatch.setattr(monitor, "is_user_removed", lambda *arguments, **keywords: False)
    now = loop_environment.now
    snapshots = [feed_entity(now)] * 2 + [None, None] + [feed_entity(now + 240, track=OTHER_TRACK_URI)] + [feed_entity(now + 270, playing=False, track=OTHER_TRACK_URI)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert "is no longer visible in listening activity (private session, sharing turned off, unfollowed or blocked). Checking every 3 minutes\nTimestamp:" in output
    assert "is visible again after 4 minutes\nTimestamp:" in output
    assert "To fix:" not in output
    assert "SKIPPED" not in output
    assert "*** User was not visible 1 times for 4 minutes\n" in output
    assert [call.args[0] for call in delivery.call_args_list] == ["active", "inactive", "active", "inactive"]
    assert delivery.call_args_list[1].args[1].endswith("is no longer visible in listening activity!")
    assert "Last seen: " in delivery.call_args_list[1].args[2]
    assert "Not visible since: " in delivery.call_args_list[2].args[2]
    assert "User was not visible 1 times for 4 minutes" in delivery.call_args_list[3].args[2]


# A private session ends within hours, so a longer absence earns the follow and sharing advice once
def test_live_long_absence_prints_the_follow_advice_once(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_COUNTER", 2)
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL", 4 * 3600)
    monkeypatch.setattr(monitor, "is_user_removed", lambda *arguments, **keywords: False)
    now = loop_environment.now
    snapshots = [feed_entity(now)] * 2 + [None] * 5
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert output.count("is no longer visible in listening activity") == 1
    assert "has not been visible for 8 hours, 1 minute, longer than a private session lasts\nTo fix: Follow this profile" in output
    assert "A private session hides the target until it ends" in output
    assert output.count("To fix:") == 1


# Builds one feed response with the target and two other friends, leaving out the given users
def feed_with_friends(now, missing=()):
    users = {"target": feed_entity(now), "first": feed_entity(now, user="spotify:user:first-friend"), "second": feed_entity(now, user="spotify:user:second-friend")}
    return [entity for name, entity in users.items() if name not in missing]


# Selects the glitch hold settings and records the visibility notifications
def glitch_hold_environment(monkeypatch, hold=300):
    monkeypatch.setattr(monitor, "SPOTIFY_LIVE_DISAPPEARED_COUNTER", 2)
    monkeypatch.setattr(monitor, "FRIEND_ACTIVITY_GLITCH_HOLD", hold)
    monkeypatch.setattr(monitor, "INACTIVE_NOTIFICATION", True)
    monkeypatch.setattr(monitor, "ACTIVE_NOTIFICATION", True)
    monkeypatch.setattr(monitor, "is_user_removed", lambda *arguments, **keywords: False)
    delivery = Mock(return_value=(False, False))
    monkeypatch.setattr(monitor, "send_notification_channels", delivery)
    return delivery


# Friends leaving with the target hold the report, which never comes when they all return in time
def test_live_feed_glitch_holds_the_disappearance_report(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "VERBOSE_MODE", True)
    delivery = glitch_hold_environment(monkeypatch)
    now = loop_environment.now
    gone = feed_with_friends(now, missing=("target", "first", "second"))
    run_live_snapshots(monkeypatch, loop_environment, [feed_with_friends(now)] * 2 + [gone] * 4 + [feed_with_friends(now)] * 2)

    output = capsys.readouterr().out
    assert "no longer visible" not in output
    assert "visible again" not in output
    assert output.count("Target watched-user and 2 other friends are missing from the activity response, which points to a Spotify glitch. Holding the disappearance report for up to 5 minutes after the target was last seen") == 1
    assert "Target visibility recovered before disappearance was confirmed" in output
    assert [call.args[0] for call in delivery.call_args_list] == ["active"]


# A target that leaves alone, or with only one other friend, is reported after the usual checks
@pytest.mark.parametrize("missing", [("target",), ("target", "first")])
def test_live_absence_without_a_feed_glitch_is_reported_at_once(loop_environment, monkeypatch, capsys, missing):
    delivery = glitch_hold_environment(monkeypatch)
    now = loop_environment.now
    run_live_snapshots(monkeypatch, loop_environment, [feed_with_friends(now)] * 2 + [feed_with_friends(now, missing=missing)] * 2)

    output = capsys.readouterr().out
    assert output.count("is no longer visible in listening activity") == 1
    assert [call.args[0] for call in delivery.call_args_list] == ["active", "inactive"]


# The hold ends once the other friends return or the hold time passes, and the report keeps the last seen time
@pytest.mark.parametrize("hold,later", [(300, "others_back"), (90, "still_gone"), (0, "still_gone")])
def test_live_feed_glitch_hold_ends_and_reports_the_last_seen_time(loop_environment, monkeypatch, capsys, hold, later):
    delivery = glitch_hold_environment(monkeypatch, hold)
    now = loop_environment.now
    gone = feed_with_friends(now, missing=("target", "first", "second"))
    after = feed_with_friends(now, missing=("target",)) if later == "others_back" else gone
    run_live_snapshots(monkeypatch, loop_environment, [feed_with_friends(now)] * 2 + [gone] * 2 + [after] * 2)

    output = capsys.readouterr().out
    assert output.count("is no longer visible in listening activity") == 1
    assert [call.args[0] for call in delivery.call_args_list] == ["active", "inactive"]
    assert f"Last seen: {monitor.get_date_from_ts(int(now))}\n" in delivery.call_args_list[1].args[2]
    # The report switches the loop to the longer disappeared interval, so its first use marks the reporting check
    assert loop_environment.sleeps.index(monitor.SPOTIFY_LIVE_DISAPPEARED_CHECK_INTERVAL) == (2 if hold == 0 else 3)


# Spotify announces a finishing track a moment before its end, so a finish followed by another track is one complete play and no repeat
def test_live_finish_before_another_track_is_not_a_repeat(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now)] * 8 + [feed_entity(now + 198)] + [feed_entity(now + 200, track=OTHER_TRACK_URI)] + [feed_entity(now + 230, playing=False, track=OTHER_TRACK_URI)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 1
    assert output.count("\nTrack:\t\t\t\tArtist - Second") == 1
    assert "User played the previous track for" not in output
    assert "Songs played:\t\t\t2 (3 minutes, 20 seconds)" in output
    assert "User played the last track for: 30 seconds (out of 3 minutes, 20 seconds) (15%)\n─" in output
    assert "*** User played 2 songs" in output


# A same-track update that does not move the playhead does not hide the repeat that the finish predicted by the start confirms
def test_live_update_without_a_position_change_does_not_hide_the_repeat(loop_environment, monkeypatch, capsys):
    now = loop_environment.now
    snapshots = [feed_entity(now, track=OTHER_TRACK_URI)] * 2 + [feed_entity(now + 30)] + [feed_entity(now + 45)] * 6 + [feed_entity(now + 228)] * 2 + [feed_entity(now + 260, playing=False)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 2
    assert output.count("User played the previous track for") == 1
    assert "Songs played:\t\t\t3 (3 minutes, 48 seconds)" in output
    assert "User played the last track for: 32 seconds (out of 3 minutes, 20 seconds) (16%)\n─" in output
    assert "*** User played 3 songs" in output


# A storm that starts with a track and outlasts it does not turn full plays into short or crossfaded ones
def test_live_storm_keeps_full_plays_whole(loop_environment, monkeypatch, capsys):
    monkeypatch.setattr(monitor, "DETECT_CROSSFADED_SONGS", True)
    now = loop_environment.now
    # The second track starts at +40 and the first one again at +240, but the feed republishes each with a fresh timestamp two seconds before every check until +328
    storm = [feed_entity(now + 58, track=OTHER_TRACK_URI)] + [feed_entity(now + sampled_at - 2, track=OTHER_TRACK_URI) for sampled_at in range(90, 241, 30)] + [feed_entity(now + sampled_at - 2) for sampled_at in range(270, 331, 30)]
    snapshots = [feed_entity(now - 5)] * 3 + storm + [feed_entity(now + 328)] * 3 + [feed_entity(now + 440, track=OTHER_TRACK_URI)] + [feed_entity(now + 470, playing=False, track=OTHER_TRACK_URI)] * 3
    run_live_snapshots(monkeypatch, loop_environment, snapshots)
    output = capsys.readouterr().out
    assert output.count("\nTrack:\t\t\t\tArtist - First") == 2
    assert output.count("\nTrack:\t\t\t\tArtist - Second") == 2
    # Only the first track, which the second one cut short, is reported
    assert output.count("User played the previous track for") == 1
    assert "crossfade" not in output
    # The track that followed during the storm starts midway between the checks around it rather than at the republished +268
    assert "Songs played:\t\t\t3 (4 minutes, 18 seconds)" in output
