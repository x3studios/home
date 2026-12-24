"""Tests for the local dashboard HTTP server and API-key storage.

These tests exercise the real ``ThreadingHTTPServer`` + handler factory built by
``make_app_handler`` on an ephemeral loopback port. All state files are
redirected into ``tmp_path`` so nothing touches a real TurboSparx install.
"""

from __future__ import annotations

import http.client
import json
import threading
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
