"""Tests for the local dashboard HTTP server and API-key storage.

These tests exercise the real ``ThreadingHTTPServer`` + handler factory built by
``make_app_handler`` on an ephemeral loopback port. All state files are
redirected into ``tmp_path`` so nothing touches a real TurboSparx install.
"""

from __future__ import annotations

import http.client
import json
import threading
import zipfile
from http.server import ThreadingHTTPServer

import pytest

import turbosparx_bot as bot

TOKEN = "test-launch-token-0123456789abcdef"


@pytest.fixture
def app_env(tmp_path, monkeypatch):
    """Redirect every machine-local state path into a temporary directory."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    runtime = tmp_path / "runtime"
    paths = {
        "ROOT_DIR": tmp_path,
        "APP_ROOT_DIR": tmp_path,
        "RUNTIME_DIR": runtime,
        "STARTUP_STATUS_FILE": runtime / "startup_status.txt",
        "API_KEY_FILE": tmp_path / "apikey.txt",
        "API_KEY_ENC_FILE": tmp_path / "apikey.enc",
        "USAGE_FILE": tmp_path / "usage.json",
        "BOOKWORK_FILE": tmp_path / "bookwork_codes.txt",
        "SESSION_FILE": tmp_path / "session.json",
        "PROFILES_FILE": tmp_path / "profiles.json",
        "ICON_FILE": tmp_path / "image.png",
        "ICON_ASSET_DIR": tmp_path / "icons",
        "AI_CONFIG_FILE": tmp_path / "ai_config.json",
        "RESPONSE_CACHE_FILE": tmp_path / "response_cache.json",
        "RECENT_ACTIVITY_FILE": tmp_path / "recent_activity.json",
    }
    for name, value in paths.items():
        monkeypatch.setattr(bot, name, value)

    store = {
        "theme": "bw-ascii-inverted",
        "active_profile": "",
        "profiles": {},
        "preferred_browser": "auto",
        "browser_support": ["edge"],
        "accent_color": "",
        "onboarding_complete": True,
    }
    bot.save_profiles_store(store)
    return store


@pytest.fixture
def server(app_env):
    calls = {"scheduled": [], "maintenance": 0, "launched": [], "schedule_result": (True, "")}

    def fake_schedule(action):
        calls["scheduled"].append(action)
        return calls["schedule_result"]

    def fake_maintenance():
        calls["maintenance"] += 1

    def fake_launched(cfg):
        calls["launched"].append(cfg)

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        on_launched=fake_launched,
        on_maintenance_started=fake_maintenance,
        schedule_action=fake_schedule,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield {
            "port": port,
            "origin": f"http://127.0.0.1:{port}",
            "localhost_origin": f"http://localhost:{port}",
            "calls": calls,
            "store": app_env,
        }
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _request(port, method, path, *, headers=None, body=None, timeout=5):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        raw = resp.read()
        return resp.status, {k.lower(): v for k, v in resp.getheaders()}, raw
    finally:
        conn.close()


def _json(raw):
    return json.loads(raw.decode("utf-8"))


def _auth(server, *, origin=True):
    headers = {"X-App-Token": TOKEN, "Content-Type": "application/json"}
    if origin:
        headers["Origin"] = server["origin"]
    return headers


def test_index_is_served_with_per_launch_token(server):
    status, headers, raw = _request(server["port"], "GET", "/")
    html = raw.decode("utf-8")
    assert status == 200
    assert headers["content-type"].startswith("text/html")
    assert "__APP_TOKEN__" not in html
    assert f'<meta name="app-token" content="{TOKEN}" />' in html


def test_api_get_requires_valid_token(server):
    port = server["port"]

    status, _, raw = _request(port, "GET", "/api/state")
    assert status == 403
    assert _json(raw) == {"ok": False, "error": "Missing or invalid app token."}

    status, _, raw = _request(port, "GET", "/api/state", headers={"X-App-Token": "wrong-token"})
    assert status == 403
    assert _json(raw)["ok"] is False

    status, _, raw = _request(port, "GET", "/api/unknown", headers={"X-App-Token": TOKEN})
    assert status == 404

    status, _, raw = _request(port, "GET", "/api/usage")
    assert status == 403


def test_api_state_usage_and_storage_with_token(server):
    port = server["port"]
    headers = {"X-App-Token": TOKEN}

    status, _, raw = _request(port, "GET", "/api/state", headers=headers)
    assert status == 200
    state = _json(raw)
    assert state["theme"] == "bw-ascii-inverted"
    assert state["api_key"] == ""
    assert state["profiles"] == {}
    assert state["key_info"]["has_key"] is False

    status, _, raw = _request(port, "GET", "/api/usage", headers=headers)
    assert status == 200
    payload = _json(raw)
    assert payload["ok"] is True
    assert payload["usage"]["token_cap"] == 0

    status, _, raw = _request(port, "GET", "/api/storage", headers=headers)
    assert status == 200
    report = _json(raw)
    assert report["ok"] is True
    assert isinstance(report["items"], list) and report["items"]
    assert "removable_total" in report and "kept_total" in report


def test_state_never_exposes_the_api_key(server, app_env):
    secret = "AIzaSyTESTKEY_0123456789abcdef"
    bot.save_api_key(secret)
    status, _, raw = _request(server["port"], "GET", "/api/state", headers={"X-App-Token": TOKEN})
    assert status == 200
    body = raw.decode("utf-8")
    assert secret not in body
    state = _json(raw)
    assert state["api_key"] == ""
    assert state["key_info"]["has_key"] is True
    assert state["key_info"]["masked"] != secret


def test_post_requires_same_origin_and_token(server):
    port = server["port"]
    body = json.dumps({"theme": "cyber-mint"}).encode("utf-8")

    # Token, but no Origin header.
    status, _, raw = _request(port, "POST", "/api/save_theme", headers=_auth(server, origin=False), body=body)
    assert status == 403
    assert _json(raw) == {"ok": False, "error": "Cross-origin request rejected."}

    # Token, but a foreign Origin.
    evil = _auth(server)
    evil["Origin"] = "http://evil.example"
    status, _, raw = _request(port, "POST", "/api/save_theme", headers=evil, body=body)
    assert status == 403

    # Same Origin, but no token.
    no_token = {"Origin": server["origin"], "Content-Type": "application/json"}
    status, _, raw = _request(port, "POST", "/api/save_theme", headers=no_token, body=body)
    assert status == 403
    assert _json(raw)["error"] == "Missing or invalid app token."

    # Same Origin and token: accepted, and legacy theme ids resolve to the
    # single supported dynamic ASCII inverted theme.
    assert server["store"]["theme"] == "bw-ascii-inverted"
    status, _, raw = _request(port, "POST", "/api/save_theme", headers=_auth(server), body=body)
    assert status == 200
    assert _json(raw) == {"ok": True, "theme": "bw-ascii-inverted"}
    assert server["store"]["theme"] == "bw-ascii-inverted"
    assert bot.load_profiles_store()["theme"] == "bw-ascii-inverted"


def test_post_accepts_localhost_origin(server):
    headers = _auth(server)
    headers["Origin"] = server["localhost_origin"]
    body = json.dumps({"theme": "pitch"}).encode("utf-8")
    status, _, raw = _request(server["port"], "POST", "/api/save_theme", headers=headers, body=body)
    assert status == 200
    assert _json(raw)["theme"] == "bw-ascii-inverted"


def test_uninstall_requires_typed_confirmation(server):
    port = server["port"]
    calls = server["calls"]

    for payload in ({}, {"confirm": ""}, {"confirm": "yes"}, {"confirm": "UNINSTALL please"}):
        status, _, raw = _request(
            port, "POST", "/api/uninstall", headers=_auth(server), body=json.dumps(payload).encode("utf-8")
        )
        assert status == 400, payload
        assert _json(raw) == {"ok": False, "error": "Type UNINSTALL to confirm uninstalling TurboSparx."}
    assert calls["scheduled"] == []
    assert calls["maintenance"] == 0

    # The confirmation is case-insensitive and whitespace-trimmed.
    status, _, raw = _request(
        port,
        "POST",
        "/api/uninstall",
        headers=_auth(server),
        body=json.dumps({"confirm": "  Uninstall  "}).encode("utf-8"),
    )
    assert status == 200
    assert _json(raw) == {"ok": True, "action": "uninstall", "closing": True}
    assert calls["scheduled"] == ["uninstall"]
    assert calls["maintenance"] == 1


def test_uninstall_rejects_missing_origin_even_with_confirmation(server):
    body = json.dumps({"confirm": "UNINSTALL"}).encode("utf-8")
    status, _, raw = _request(server["port"], "POST", "/api/uninstall", headers=_auth(server, origin=False), body=body)
    assert status == 403
    assert server["calls"]["scheduled"] == []


def test_clear_cache_starts_maintenance_without_typed_confirmation(server):
    calls = server["calls"]
    status, _, raw = _request(server["port"], "POST", "/api/clear_cache", headers=_auth(server), body=b"{}")
    assert status == 200
    assert _json(raw) == {"ok": True, "action": "clear-cache", "closing": True}
    assert calls["scheduled"] == ["clear-cache"]
    assert calls["maintenance"] == 1


def test_failed_maintenance_schedule_reports_error_and_does_not_close(server):
    calls = server["calls"]
    calls["schedule_result"] = (False, "TurboSparx could not verify its install folder.")
    status, _, raw = _request(server["port"], "POST", "/api/clear_cache", headers=_auth(server), body=b"{}")
    assert status == 400
    assert _json(raw) == {"ok": False, "error": "TurboSparx could not verify its install folder."}
    assert calls["maintenance"] == 0


def test_oversized_post_body_is_rejected(server):
    conn = http.client.HTTPConnection("127.0.0.1", server["port"], timeout=5)
    try:
        conn.putrequest("POST", "/api/save_theme")
        conn.putheader("Origin", server["origin"])
        conn.putheader("X-App-Token", TOKEN)
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", str(bot.APP_MAX_POST_BYTES + 1))
        conn.endheaders()
        resp = conn.getresponse()
        raw = resp.read()
    finally:
        conn.close()
    assert resp.status == 413
    assert _json(raw) == {"ok": False, "error": "Request body too large."}


def test_legacy_plaintext_key_is_migrated_and_scrubbed(app_env):
    key = "AIzaSyLEGACYKEY_0123456789abcdef"
    bot.API_KEY_FILE.write_text(
        "# Paste your Gemini API key below\n" + key + "\n",
        encoding="utf-8",
    )

    assert bot.load_api_key() == key
    assert bot.API_KEY_ENC_FILE.exists()
    stored_text = bot.API_KEY_FILE.read_text(encoding="utf-8")
    assert key not in stored_text
    assert "# API key is encrypted" in stored_text
    assert key not in bot.API_KEY_ENC_FILE.read_text(encoding="utf-8")

    # Later loads decrypt from apikey.enc and keep the plaintext file scrubbed.
    assert bot.load_api_key() == key
    assert key not in bot.API_KEY_FILE.read_text(encoding="utf-8")

    # Clearing the key removes the encrypted file and restores the placeholder note.
    bot.save_api_key("")
    assert not bot.API_KEY_ENC_FILE.exists()
    cleared = bot.API_KEY_FILE.read_text(encoding="utf-8")
    assert key not in cleared
    assert "PASTE_YOUR_GEMINI_API_KEY_HERE" in cleared
    assert bot.load_api_key() == ""


def test_env_var_used_only_as_fallback(app_env, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyENVKEY_0123456789")
    assert bot.load_api_key() == "AIzaSyENVKEY_0123456789"

    bot.save_api_key("AIzaSySTOREDKEY_0123456789")
    assert bot.load_api_key() == "AIzaSySTOREDKEY_0123456789"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("top-wide", "top-wide"),
        ("side-left", "side-left"),
        ("side-right", "side-right"),
        ("corner", "corner"),
        ("side", "side-right"),
        (" SIDE ", "side-right"),
        ("island", "corner"),
        ("floating-island", "corner"),
        ("", "corner"),
        (None, "corner"),
    ],
)
def test_normalise_hud_layout_aliases(raw, expected):
    assert bot.normalise_hud_layout(raw) == expected


def test_browser_preference_and_support_model():
    assert bot.normalise_browser_preference(" Chrome ") == "chrome"
    assert bot.normalise_browser_preference("netscape") == "auto"
    assert bot.normalise_browser_preference(None) == "auto"
    for browser_id in ("edge", "chrome", "firefox", "brave"):
        assert bot.browser_support_for_preference(browser_id) == [browser_id]
    assert bot.browser_support_for_preference("auto") == []
    assert bot.browser_support_for_preference("chromium") == []
    assert bot.browser_support_for_preference("unknown") == []
    assert bot.normalise_browser_support(["Chrome", "firefox", "chrome", "junk"]) == ["chrome", "firefox"]
    assert bot.normalise_browser_support(None) == ["edge"]


def test_profiles_store_browser_migration(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")

    fresh = bot.load_profiles_store()
    assert fresh["preferred_browser"] == "auto"
    assert fresh["browser_support"] == []
    assert fresh["theme"] == "bw-ascii-inverted"

    # Legacy stores only saved the support checkbox list.
    bot.save_profiles_store({"browser_support": ["chrome", "firefox", "junk"], "theme": "cyber-mint"})
    legacy = bot.load_profiles_store()
    assert legacy["preferred_browser"] == "auto"
    assert legacy["browser_support"] == ["chrome", "firefox"]
    assert legacy["theme"] == "bw-ascii-inverted"

    # A store with a preference now derives support from that single choice.
    bot.save_profiles_store({"preferred_browser": "edge", "browser_support": ["chrome"]})
    migrated = bot.load_profiles_store()
    assert migrated["preferred_browser"] == "edge"
    assert migrated["browser_support"] == ["edge"]

    bot.save_profiles_store({"preferred_browser": "CHROMIUM"})
    chromium = bot.load_profiles_store()
    assert chromium["preferred_browser"] == "chromium"
    assert chromium["browser_support"] == []


def test_detect_windows_default_browser_maps_user_choice(monkeypatch):
    import sys
    import types

    monkeypatch.setattr(bot, "os", types.SimpleNamespace(name="nt"))

    class FakeKey:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class FakeWinreg(types.ModuleType):
        HKEY_CURRENT_USER = object()
        prog_id = None

        @classmethod
        def OpenKey(cls, hive, path):
            if cls.prog_id is None:
                raise OSError("missing")
            return FakeKey()

        @classmethod
        def QueryValueEx(cls, key, name):
            return (cls.prog_id, 1)

    fake_winreg = FakeWinreg("winreg")
    monkeypatch.setitem(sys.modules, "winreg", fake_winreg)

    cases = {
        "MSEdgeHTM": "edge",
        "MSEdgeDHTML": "edge",
        "ChromeHTML": "chrome",
        "FirefoxURL-308046B0AF4A39CB": "firefox",
        "BraveHTML": "brave",
        "SomeOtherBrowser": None,
        "": None,
        None: None,
    }
    for prog_id, expected in cases.items():
        FakeWinreg.prog_id = prog_id
        assert bot.detect_windows_default_browser() == expected, prog_id

    monkeypatch.setattr(bot, "os", types.SimpleNamespace(name="posix"))
    FakeWinreg.prog_id = "ChromeHTML"
    assert bot.detect_windows_default_browser() is None


def test_resolve_browser_falls_back_safely(monkeypatch):
    paths = {"brave": r"C:\Brave\brave.exe", "chrome": None, "edge": r"C:\Edge\msedge.exe", "firefox": None}
    engines = {"chromium": False, "firefox": False}
    monkeypatch.setattr(bot, "find_browser_paths", lambda: dict(paths))
    monkeypatch.setattr(bot, "playwright_engine_installed", lambda engine: engines.get(engine, False))
    monkeypatch.setattr(bot, "detect_windows_default_browser", lambda: None)

    assert bot.resolve_browser("auto") == ("edge", None)
    assert bot.resolve_browser("chrome") == ("edge", None)
    assert bot.resolve_browser("brave") == ("brave", paths["brave"])
    assert bot.resolve_browser("chromium") == ("edge", None)
    assert bot.resolve_browser("firefox") == ("edge", None)

    # The Windows default is used for automatic (and as fallback) when available.
    monkeypatch.setattr(bot, "detect_windows_default_browser", lambda: "chrome")
    paths["chrome"] = r"C:\Chrome\chrome.exe"
    assert bot.resolve_browser("auto") == ("chrome", None)
    assert bot.resolve_browser("brave") == ("brave", paths["brave"])

    # Chromium is used when nothing native/usable remains.
    paths.update({"brave": None, "chrome": None, "edge": None})
    monkeypatch.setattr(bot, "detect_windows_default_browser", lambda: "edge")
    assert bot.resolve_browser("auto") == ("chromium", None)
    assert bot.resolve_browser("brave") == ("chromium", None)

    engines["chromium"] = True
    assert bot.resolve_browser("auto") == ("chromium", None)
    assert bot.resolve_browser("chromium") == ("chromium", None)

    # Firefox is only available through Playwright's patched runtime engine.
    engines["firefox"] = True
    assert bot.resolve_browser("firefox") == ("firefox", None)


def test_compute_window_bounds_is_small_centered_16_by_9():
    left, top, width, height = bot.compute_window_bounds((0, 0, 1920, 1040), 1.0)
    assert (width, height) == (1200, 675)
    assert abs(width / height - 16 / 9) < 0.01
    assert (left, top) == (360, 182)
    assert width < 1920 and height < 1040

    # Scaled work areas snap to the same DIP rectangle.
    assert bot.compute_window_bounds((0, 0, 2880, 1560), 1.5) == (360, 182, 1200, 675)

    # Smaller work areas still get a centered 16:9 window that leaves a margin.
    left, top, width, height = bot.compute_window_bounds((0, 0, 1280, 680), 1.0)
    assert width <= 1200 and width < 1280 and height < 680
    assert abs(width / height - 16 / 9) < 0.01
    assert left >= 0 and top >= 0
    assert left + width <= 1280 and top + height <= 680

    # Malformed input falls back to a safe rectangle instead of raising.
    assert bot.compute_window_bounds(None) == (360, 182, 1200, 675)


def test_daily_token_total_sums_today_only():
    import datetime

    today = datetime.date.today().isoformat()
    obj = object.__new__(bot.SparxBot)
    obj.usage_store = {
        "history": [
            {"date": today, "tokens": 120},
            {"date": today, "tokens": "30"},
            {"date": "1999-01-01", "tokens": 999},
            {"date": today, "tokens": "bad"},
            "junk",
        ]
    }
    assert obj._daily_token_total() == 150


def test_save_settings_browser_preference_model(server):
    port = server["port"]
    headers = _auth(server)

    for sent, expected_pref, expected_support in (
        ("chrome", "chrome", ["chrome"]),
        ("Brave", "brave", ["brave"]),
        ("auto", "auto", []),
        ("chromium", "chromium", []),
        ("netscape", "auto", []),
    ):
        body = json.dumps({"preferred_browser": sent}).encode("utf-8")
        status, _, raw = _request(port, "POST", "/api/save_settings", headers=headers, body=body)
        assert status == 200
        payload = _json(raw)
        assert payload["ok"] is True
        assert payload["theme"] == "bw-ascii-inverted"
        assert payload["preferred_browser"] == expected_pref
        assert payload["browser_support"] == expected_support
        stored = bot.load_profiles_store()
        assert stored["preferred_browser"] == expected_pref
        assert stored["browser_support"] == expected_support

    status, _, raw = _request(port, "GET", "/api/state", headers={"X-App-Token": TOKEN})
    state = _json(raw)
    assert state["preferred_browser"] == "auto"
    assert state["browser_support"] == []
    assert state["theme"] == "bw-ascii-inverted"

    # Legacy clients that only send the old support list keep working.
    body = json.dumps({"browser_support": ["firefox", "junk", "firefox"]}).encode("utf-8")
    status, _, raw = _request(port, "POST", "/api/save_settings", headers=headers, body=body)
    assert status == 200
    payload = _json(raw)
    assert payload["preferred_browser"] == "auto"
    assert payload["browser_support"] == ["firefox"]

def _post_json(server, path, payload):
    return _request(
        server["port"],
        "POST",
        path,
        headers=_auth(server),
        body=json.dumps(payload).encode("utf-8"),
    )


def test_stable_version_and_release_helpers(monkeypatch):
    assert bot.parse_stable_version("v0.9.0") == (0, 9, 0)
    assert bot.parse_stable_version("1.2") == (1, 2, 0)
    assert bot.parse_stable_version("1") is None
    assert bot.parse_stable_version("v0.9.0-beta") is None
    assert bot.parse_stable_version("0.9.0+build") is None
    assert bot.parse_stable_version("0.9.0.1") is None
    assert bot.parse_stable_version("not-a-version") is None

    payload = {
        "tag_name": "v0.9.0",
        "name": "TurboSparx v0.9.0",
        "draft": False,
        "prerelease": False,
        "html_url": "https://github.com/x3studios/home/releases/tag/v0.9.0",
        "published_at": "2027-01-09T15:00:00Z",
        "assets": [
            {"name": "notes.txt", "browser_download_url": "https://example.invalid/notes.txt", "size": 10},
            {"name": "TurboSparx-v0.9.0.zip", "browser_download_url": "https://github.com/x3studios/home/releases/download/v0.9.0/TurboSparx-v0.9.0.zip", "size": 1234},
        ],
    }
    info = bot._stable_release_info(payload)
    assert info["version"] == "0.9.0"
    assert info["tag"] == "v0.9.0"
    assert info["asset_name"] == "TurboSparx-v0.9.0.zip"
    assert info["asset_size"] == 1234

    for bad in (
        {**payload, "draft": True},
        {**payload, "prerelease": True},
        {**payload, "tag_name": "v0.10.0-rc1"},
        {**payload, "assets": []},
    ):
        with pytest.raises(ValueError):
            bot._stable_release_info(bad)

    release = {"version": "0.10.0"}
    newer = bot.check_for_update("0.9.0", release=release)
    assert newer["ok"] is True and newer["available"] is True and newer["status"] == "available"
    same = bot.check_for_update("0.10.0", release=release)
    assert same["ok"] is True and same["available"] is False and same["status"] == "up_to_date"
    invalid = bot.check_for_update("0.9.0", release={"version": "1.0.0-beta"})
    assert invalid["ok"] is False and invalid["available"] is False


def test_validate_update_zip_requires_stable_payload(tmp_path):
    good = tmp_path / "TurboSparx-v0.9.0.zip"
    with zipfile.ZipFile(good, "w") as archive:
        archive.writestr("run.bat", "@echo off\n")
        archive.writestr("image.png", b"\x89PNG\r\n\x1a\n")
        archive.writestr("README.md", "# TurboSparx\n")
        archive.writestr("launcher/run_task.ps1", "Write-Output 'ok'\n")
        archive.writestr("app/turbosparx_bot.py", 'APP_VERSION = "0.9.0"\n')
    info = bot.validate_update_zip(good, expected_version="0.9.0")
    assert info == {"ok": True, "version": "0.9.0", "files": 5, "size": info["size"]}
    with pytest.raises(ValueError, match="does not match"):
        bot.validate_update_zip(good, expected_version="0.10.0")

    state_zip = tmp_path / "state.zip"
    with zipfile.ZipFile(state_zip, "w") as archive:
        archive.writestr("run.bat", "@echo off\n")
        archive.writestr("app/turbosparx_bot.py", 'APP_VERSION = "0.9.0"\n')
        archive.writestr("app/profiles.json", "{}")
    with pytest.raises(ValueError, match="saved user state"):
        bot.validate_update_zip(state_zip, expected_version="0.9.0")

    traversal = tmp_path / "traversal.zip"
    with zipfile.ZipFile(traversal, "w") as archive:
        archive.writestr("run.bat", "@echo off\n")
        archive.writestr("../evil.txt", "nope")
    with pytest.raises(ValueError, match="path traversal|unsafe path"):
        bot.validate_update_zip(traversal, expected_version="0.9.0")


def test_update_api_reports_available_and_applies(app_env):
    release = {
        "version": "0.10.0",
        "tag": "v0.10.0",
        "name": "TurboSparx v0.10.0",
        "html_url": "https://github.com/x3studios/home/releases/tag/v0.10.0",
        "published_at": "2027-02-01T15:00:00Z",
        "asset_name": "TurboSparx-v0.10.0.zip",
        "asset_url": "https://github.com/x3studios/home/releases/download/v0.10.0/TurboSparx-v0.10.0.zip",
        "asset_size": 1234,
    }
    calls = {"applied": [], "started": 0}
    state = bot._empty_update_state()

    def checker():
        return bot.check_for_update("0.9.0", release=release)

    def applier(item):
        calls["applied"].append(item)
        return True, ""

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_checker=checker,
        update_applier=applier,
        on_update_started=lambda: calls.__setitem__("started", calls["started"] + 1),
        update_state=state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    probe = {"port": port, "origin": f"http://127.0.0.1:{port}"}
    try:
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN})
        assert status == 200
        result = _json(raw)
        assert result["ok"] is True and result["available"] is True
        assert result["latest_version"] == "0.10.0"

        status, _, raw = _request(port, "GET", "/api/state", headers={"X-App-Token": TOKEN})
        assert status == 200
        snapshot = _json(raw)["update"]
        assert snapshot["checked"] is True and snapshot["available"] is True and snapshot["status"] == "available"

        status, _, raw = _post_json(probe, "/api/update/apply", {})
        assert status == 200
        applied = _json(raw)
        assert applied["ok"] is True and applied["closing"] is True and applied["version"] == "0.10.0"
        assert calls["applied"] == [release]
        assert calls["started"] == 1
        assert state["ready"] is True and state["applying"] is False and state["status"] == "ready"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_update_api_surfaces_apply_failure(app_env):
    release = {
        "version": "0.10.0",
        "asset_name": "TurboSparx-v0.10.0.zip",
        "asset_url": "https://github.com/x3studios/home/releases/download/v0.10.0/TurboSparx-v0.10.0.zip",
    }
    state = bot._empty_update_state()
    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_checker=lambda: bot.check_for_update("0.9.0", release=release),
        update_applier=lambda item: (False, "hash mismatch"),
        update_state=state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    probe = {"port": port, "origin": f"http://127.0.0.1:{port}"}
    try:
        status, _, raw = _post_json(probe, "/api/update/apply", {})
        assert status == 400
        body = _json(raw)
        assert body["ok"] is False and "hash mismatch" in body["error"]
        assert state["applying"] is False and state["ready"] is False and state["error"] == "hash mismatch"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_queue_save_and_launch_sequence(server, monkeypatch):
    port = server["port"]
    monkeypatch.setattr(bot, "resolve_browser", lambda pref: ("edge", "C:/Edge/msedge.exe"))
    monkeypatch.setattr(bot, "find_brave", lambda: "")

    def post_json(path, payload):
        return _request(port, "POST", path, headers=_auth(server), body=json.dumps(payload).encode("utf-8"))

    for name, username in (("Alice", "alice123"), ("Bob", "bob456")):
        status, _, raw = post_json("/api/save_profile", {
            "profile_name": name,
            "school": "Test School",
            "username": username,
            "password": "secret-" + name,
            "delay_sec": 2,
            "model": "gemini:gemini-test",
            "resume": False,
            "track_bookwork": True,
        })
        assert status == 200 and _json(raw)["ok"] is True

    status, _, raw = post_json("/api/save_queue", {"queue": ["Alice", "Missing"], "queue_enabled": True})
    assert status == 400 and "does not exist" in _json(raw)["error"]

    status, _, raw = post_json("/api/save_queue", {"queue": ["Alice", "Bob", "Alice"], "queue_enabled": True})
    assert status == 200
    saved = _json(raw)
    assert saved["ok"] is True and saved["queue"] == ["Alice", "Bob"] and saved["queue_enabled"] is True
    assert bot.load_profiles_store()["queue"] == ["Alice", "Bob"]

    status, _, raw = _request(port, "GET", "/api/state", headers={"X-App-Token": TOKEN})
    assert status == 200
    state = _json(raw)
    assert state["queue"] == ["Alice", "Bob"] and state["queue_enabled"] is True

    # Seed a verified provider catalogue (as /api/discover_models would), then
    # save the selected model order through the real settings endpoint.
    bot.save_ai_config({
        "providers": {"gemini": {"key": "AIzaSyTESTKEY_0123456789abcdef", "models": [{"id": "gemini-test", "name": "Test Model"}]}},
        "smart_save": True,
        "layout": "corner",
    })
    status, _, raw = post_json("/api/save_ai_config", {
        "provider": "gemini",
        "api_key": "AIzaSyTESTKEY_0123456789abcdef",
        "model_order": [{"provider": "gemini", "model": "gemini-test", "name": "Test Model", "vision": False, "tier": "free"}],
        "smart_save": True,
        "layout": "corner",
    })
    assert status == 200 and _json(raw)["ok"] is True

    status, _, raw = post_json("/api/launch", {
        "profile_name": "Alice",
        "school": "Test School",
        "username": "alice123",
        "password": "secret-Alice",
        "delay_sec": 2,
        "model": "gemini:gemini-test",
        "model_order": [{"provider": "gemini", "model": "gemini-test", "name": "Test Model", "vision": False, "tier": "free"}],
        "smart_save": True,
        "layout": "corner",
        "resume": False,
        "track_bookwork": True,
        "queue_mode": True,
        "queue": ["Bob", "Alice"],
    })
    assert status == 200
    launched = _json(raw)
    assert launched["ok"] is True and launched["queue_mode"] is True and launched["queue_count"] == 2
    assert server["calls"]["launched"], "launch callback was not called"
    cfg = server["calls"]["launched"][-1]
    assert cfg["queue_mode"] is True
    assert [item["profile_name"] for item in cfg["queue"]] == ["Bob", "Alice"]
    assert [item["username"] for item in cfg["queue"]] == ["bob456", "alice123"]
    assert [item["password"] for item in cfg["queue"]] == ["secret-Bob", "secret-Alice"]
    assert all(item["model"] == "gemini:gemini-test" for item in cfg["queue"])
    assert server["store"]["active_profile"] == "Bob"
    assert server["store"]["queue"] == ["Bob", "Alice"]
    assert server["store"]["queue_enabled"] is True


def test_queue_mode_launch_rejects_incomplete_queue(server, monkeypatch):
    port = server["port"]
    monkeypatch.setattr(bot, "resolve_browser", lambda pref: ("edge", "C:/Edge/msedge.exe"))
    monkeypatch.setattr(bot, "find_brave", lambda: "")
    for name in ("Alice", "Bob"):
        status, _, raw = _request(port, "POST", "/api/save_profile", headers=_auth(server), body=json.dumps({
            "profile_name": name, "school": "Test School", "username": name.lower(),
            "password": "secret", "delay_sec": 2, "model": "gemini:gemini-test",
        }).encode("utf-8"))
        assert status == 200 and _json(raw)["ok"] is True
    bot.save_ai_config({
        "providers": {"gemini": {"key": "AIzaSyTESTKEY_0123456789abcdef", "models": [{"id": "gemini-test", "name": "Test Model"}]}},
        "model_order": [{"provider": "gemini", "model": "gemini-test", "name": "Test Model"}],
    })
    # Corrupt one queued profile so queue launch must reject it before start.
    server["store"]["profiles"]["Bob"]["school"] = ""
    status, _, raw = _request(port, "POST", "/api/launch", headers=_auth(server), body=json.dumps({
        "profile_name": "Alice", "school": "Test School", "username": "alice", "password": "secret",
        "delay_sec": 2, "model": "gemini:gemini-test", "queue_mode": True, "queue": ["Alice", "Bob"],
    }).encode("utf-8"))
    assert status == 400
    assert "Complete the saved profiles" in _json(raw)["error"]
    assert server["calls"]["launched"] == []

def test_check_update_while_applying_returns_busy_without_deadlock(app_env):
    state = bot._empty_update_state()
    state["applying"] = True
    state["latest_version"] = "0.10.0"
    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_checker=lambda: bot.check_for_update("0.9.0", release={"version": "0.10.0"}),
        update_applier=lambda item: (True, ""),
        update_state=state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN}, timeout=3)
        assert status == 200
        body = _json(raw)
        assert body["ok"] is True and body["status"] == "applying"
        assert body["available"] is False and body["latest_version"] == "0.10.0"
        assert state["applying"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
