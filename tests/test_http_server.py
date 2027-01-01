"""Tests for the local dashboard HTTP server and API-key storage.

These tests exercise the real ``ThreadingHTTPServer`` + handler factory built by
``make_app_handler`` on an ephemeral loopback port. All state files are
redirected into ``tmp_path`` so nothing touches a real TurboSparx install.
"""

from __future__ import annotations

import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError

import pytest

import turbosparx_bot as bot

TOKEN = "test-launch-token-0123456789abcdef"


def _write_update_zip(path, version="0.10.0"):
    path = Path(path)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("README.md", "TurboSparx Quick Start\n")
        archive.writestr("image.png", b"\x89PNG\r\n\x1a\n")
        archive.writestr("run.bat", "@echo off\n")
        archive.writestr("app/turbosparx_bot.py", f'APP_VERSION = "{version}"\n')
        archive.writestr("launcher/run_task.ps1", "Write-Output 'ok'\n")
    return path


LAUNCHER_DIR = Path(__file__).resolve().parents[1] / "TurboSparx" / "launcher"


def _make_shortcut(path, target, arguments, working_dir, icon):
    result = subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
         "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:TARGET_LNK);"
         "$s.TargetPath = $env:TARGET_PATH; $s.Arguments = $env:TARGET_ARGS;"
         "$s.WorkingDirectory = $env:TARGET_CWD; $s.IconLocation = $env:TARGET_ICON;"
         "$s.Save()"],
        env={
            **os.environ,
            "TARGET_LNK": str(path),
            "TARGET_PATH": str(target),
            "TARGET_ARGS": arguments,
            "TARGET_CWD": str(working_dir),
            "TARGET_ICON": icon,
        },
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr


def _read_shortcut(path):
    output = path.with_suffix(".read.txt")
    result = subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
         "$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:TARGET_LNK);"
         "[System.IO.File]::WriteAllLines($env:SHORTCUT_OUT, "
         "@($s.TargetPath, $s.Arguments, $s.WorkingDirectory, $s.IconLocation), [System.Text.Encoding]::UTF8)"],
        env={**os.environ, "TARGET_LNK": str(path), "SHORTCUT_OUT": str(output)},
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, result.stderr
    target, arguments, working_dir, icon = output.read_text(encoding="utf-8-sig").splitlines()[:4]
    return {"target": target, "arguments": arguments, "working_dir": working_dir, "icon": icon}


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
        "UPDATE_PENDING_FILE": runtime / "update_pending.json",
        "UPDATE_BACKUP_DIR": runtime / "backup",
        "WINDOW_STATE_FILE": runtime / "window_state.json",
        "PRICING_CACHE_FILE": runtime / "pricing_cache.json",
        "FLOW_CHECKPOINT_FILE": runtime / "flow_checkpoint.json",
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
    calls = {
        "scheduled": [],
        "maintenance": 0,
        "launched": [],
        "schedule_result": (True, ""),
        "task_sync": [],
        "task_result": {"ok": True, "message": "Scheduled tasks updated."},
        "shortcuts": [],
        "shortcut_result": (True, "Shortcut created."),
    }

    def fake_schedule(action):
        calls["scheduled"].append(action)
        return calls["schedule_result"]

    def fake_maintenance():
        calls["maintenance"] += 1

    def fake_launched(cfg):
        calls["launched"].append(cfg)

    def fake_registrar(schedules, old_schedules):
        calls["task_sync"].append((schedules, old_schedules))
        return calls["task_result"]

    def fake_shortcut(kind, name=""):
        calls["shortcuts"].append((kind, name))
        return calls["shortcut_result"]

    session_store = bot.load_session_store()
    handler = bot.make_app_handler(
        store=app_env,
        session_store=session_store,
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        on_launched=fake_launched,
        on_maintenance_started=fake_maintenance,
        schedule_action=fake_schedule,
        schedule_registrar=fake_registrar,
        shortcut_creator=fake_shortcut,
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
            "session_store": session_store,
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


def _wait_for_calls(calls, key, count, timeout=2.0):
    """Wait until a callback counter reaches ``count``.

    The handler replies and flushes before running its close/launch callbacks,
    so the acknowledgement can arrive before the callback record is updated.
    """
    def _count():
        value = calls.get(key, 0)
        if isinstance(value, (list, tuple)):
            return len(value)
        return int(value or 0)

    deadline = time.monotonic() + timeout
    while _count() < count and time.monotonic() < deadline:
        time.sleep(0.005)
    assert _count() >= count, f"{key} callback was not called"


def _wait_for_launches(server, count, timeout=2.0):
    """Wait until the server thread has run ``on_launched`` ``count`` times."""
    _wait_for_calls(server["calls"], "launched", count, timeout)


def test_gemini_provider_icon_route_serves_the_embedded_full_colour_svg(server):
    status, headers, raw = _request(
        server["port"], "GET", "/icons/provider-gemini.svg?v=3"
    )
    svg = raw.decode("utf-8")
    assert status == 200
    assert headers["content-type"].startswith("image/svg+xml")
    assert headers["cache-control"] == "no-store"
    assert "<title>Google Gemini</title>" in svg
    for colour in ("#EA4335", "#4285F4", "#34A853", "#FBBC05"):
        assert colour in svg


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


def test_rejected_post_drains_large_body_before_replying(server):
    """403 rejections must still reach the client when the request body is large.

    Closing the socket with unread body bytes sends a TCP reset on Windows, so
    the client used to see ConnectionAbortedError instead of the JSON error.
    """
    port = server["port"]
    body = json.dumps({"theme": "pitch", "pad": "a" * 200_000}).encode("utf-8")

    status, _, raw = _request(port, "POST", "/api/save_theme", headers=_auth(server, origin=False), body=body)
    assert status == 403
    assert _json(raw) == {"ok": False, "error": "Cross-origin request rejected."}

    no_token = {"Origin": server["origin"], "Content-Type": "application/json"}
    status, _, raw = _request(port, "POST", "/api/save_theme", headers=no_token, body=body)
    assert status == 403
    assert _json(raw) == {"ok": False, "error": "Missing or invalid app token."}

    assert server["store"]["theme"] == "bw-ascii-inverted"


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
    _wait_for_calls(calls, "maintenance", 1)
    assert calls["maintenance"] == 1


def test_uninstall_rejects_missing_origin_even_with_confirmation(server):
    body = json.dumps({"confirm": "UNINSTALL"}).encode("utf-8")
    status, _, raw = _request(server["port"], "POST", "/api/uninstall", headers=_auth(server, origin=False), body=body)
    assert status == 403
    assert server["calls"]["scheduled"] == []


def _wait_for_clear_cache(server, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status, _, raw = _request(server["port"], "GET", "/api/state", headers=_auth(server))
        if status == 200 and not _json(raw).get("clear_cache", {}).get("pending"):
            return _json(raw)
        time.sleep(0.02)
    raise AssertionError("clear-cache stayed pending")


def test_clear_cache_starts_maintenance_without_typed_confirmation(server, monkeypatch):
    monkeypatch.setattr(bot, "UNDO_WINDOW_SECONDS", 0.05)
    calls = server["calls"]
    status, _, raw = _request(server["port"], "POST", "/api/clear_cache", headers=_auth(server), body=b"{}")
    assert status == 200
    body = _json(raw)
    assert body["ok"] is True and body["action"] == "clear-cache"
    assert body["closing"] is False and body["pending"] is True
    assert body["undo"]["token"]
    assert calls["scheduled"] == []
    _wait_for_calls(calls, "scheduled", 1)
    assert calls["scheduled"] == ["clear-cache"]
    _wait_for_calls(calls, "maintenance", 1)
    assert calls["maintenance"] == 1
    state = _wait_for_clear_cache(server)
    assert state["clear_cache"] == {"pending": False, "error": ""}

    # Undo inside the 5-second window cancels the pending maintenance.
    _request(server["port"], "POST", "/api/clear_cache", headers=_auth(server), body=b"{}")
    # The first request already completed; finish it, then start a fresh pending window.
    time.sleep(0.8)
    monkeypatch.setattr(bot, "UNDO_WINDOW_SECONDS", 5.0)
    status, _, raw = _request(server["port"], "POST", "/api/clear_cache", headers=_auth(server), body=b"{}")
    assert status == 200
    token = _json(raw)["undo"]["token"]
    scheduled_before = len(calls["scheduled"])
    status, _, raw = _request(server["port"], "POST", "/api/undo", headers=_auth(server), body=json.dumps({"token": token}).encode("utf-8"))
    assert status == 200 and _json(raw)["ok"] is True
    assert _json(raw)["restored"] == "clear-cache"
    time.sleep(0.2)
    assert len(calls["scheduled"]) == scheduled_before


def test_failed_maintenance_schedule_reports_error_and_does_not_close(server, monkeypatch):
    monkeypatch.setattr(bot, "UNDO_WINDOW_SECONDS", 0.05)
    calls = server["calls"]
    calls["schedule_result"] = (False, "TurboSparx could not verify its install folder.")
    status, _, raw = _request(server["port"], "POST", "/api/clear_cache", headers=_auth(server), body=b"{}")
    assert status == 200 and _json(raw)["pending"] is True
    state = _wait_for_clear_cache(server)
    assert calls["maintenance"] == 0
    assert state["clear_cache"]["error"] == "TurboSparx could not verify its install folder."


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
    monkeypatch.setattr(bot.platform, "system", lambda: "Unknown")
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
    assert bot.parse_stable_version("0.9.7.1") == (0, 9, 7, 1)
    assert bot.parse_stable_version("v0.9.7.1") == (0, 9, 7, 1)
    assert bot.parse_stable_version("1") is None
    assert bot.parse_stable_version("v0.9.0-beta") is None
    assert bot.parse_stable_version("0.9.0+build") is None
    assert bot.parse_stable_version("0.9.0.1.2") is None
    assert bot.parse_stable_version("0.9.7.1-beta") is None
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

    patch_payload = {
        "tag_name": "v0.9.7.1",
        "name": "TurboSparx v0.9.7.1",
        "draft": False,
        "prerelease": False,
        "html_url": "https://github.com/x3studios/home/releases/tag/v0.9.7.1",
        "published_at": "2027-02-01T15:00:00Z",
        "assets": [
            {"name": "TurboSparx-v0.9.7.zip", "browser_download_url": "https://github.com/x3studios/home/releases/download/v0.9.7.1/TurboSparx-v0.9.7.zip", "size": 1234},
            {"name": "TurboSparx-v0.9.7.1.zip", "browser_download_url": "https://github.com/x3studios/home/releases/download/v0.9.7.1/TurboSparx-v0.9.7.1.zip", "size": 2345},
        ],
    }
    patch_info = bot._stable_release_info(patch_payload)
    assert patch_info["version"] == "0.9.7.1"
    assert patch_info["tag"] == "v0.9.7.1"
    assert patch_info["asset_name"] == "TurboSparx-v0.9.7.1.zip"
    assert patch_info["asset_size"] == 2345

    for bad in (
        {**payload, "draft": True},
        {**payload, "prerelease": True},
        {**payload, "tag_name": "v0.10.0-rc1"},
        {**payload, "tag_name": "v0.9.0.1.2"},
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

    # Four-part patch releases compare as expected against three-part versions.
    patch_release = {"version": "0.9.7.1"}
    upgrade = bot.check_for_update("0.9.7", release=patch_release)
    assert upgrade["ok"] is True and upgrade["available"] is True and upgrade["status"] == "available"
    assert upgrade["latest_version"] == "0.9.7.1"
    same_patch = bot.check_for_update("0.9.7.1", release=patch_release)
    assert same_patch["ok"] is True and same_patch["available"] is False and same_patch["status"] == "up_to_date"
    older = bot.check_for_update("0.9.7.2", release=patch_release)
    assert older["ok"] is True and older["available"] is False and older["status"] == "up_to_date"
    assert bot.check_for_update("0.9.7.0", release={"version": "0.9.7"})["status"] == "up_to_date"
    assert bot._version_newer("0.9.7.1", "0.9.7") is True
    assert bot._version_newer("0.9.7", "0.9.7.1") is False
    assert bot._version_newer("0.9.7.0", "0.9.7") is False
    assert bot._version_newer("0.9.8", "0.9.7.1") is True


def test_release_redirect_probe_helpers_do_not_touch_api(monkeypatch):
    assert bot._stable_version_from_release_location(
        "https://github.com/x3studios/home/releases/tag/v0.9.3"
    ) == "0.9.3"
    assert bot._stable_version_from_release_location(
        "https://github.com/x3studios/home/releases/tag/v0.9.7.1"
    ) == "0.9.7.1"
    assert bot._stable_version_from_release_location(
        "https://www.github.com/x3studios/home/releases/tag/1.2.0"
    ) == "1.2.0"
    assert bot._stable_version_from_release_location(
        "/x3studios/home/releases/tag/v0.10.0"
    ) == "0.10.0"
    for invalid in (
        "",
        "https://github.com/x3studios/home/releases/tag/v0.10.0-beta",
        "https://github.com/x3studios/home/releases/tag/v0.10.0.1.2",
        "https://github.com/x3studios/home/releases/tag/not-a-version",
        "https://github.com/x3studios/other/releases/tag/v0.10.0",
        "https://github.com/x3studios/home/releases/latest",
        "https://github.com/x3studios/home/releases/tag/v0.10.0/extra",
        "http://github.com/x3studios/home/releases/tag/v0.10.0",
        "https://github.com.evil.example/x3studios/home/releases/tag/v0.10.0",
    ):
        assert bot._stable_version_from_release_location(invalid) is None, invalid

    def api_forbidden(*args, **kwargs):
        raise AssertionError("GitHub REST API must not be used by the redirect probe")

    monkeypatch.setattr(bot, "urlopen", api_forbidden)

    class FakeResponse:
        def __init__(self, status, headers):
            self.status = status
            self.headers = headers
            self.closed = False

        def close(self):
            self.closed = True

    class FakeOpener:
        def __init__(self, response=None, error=None):
            self.response = response
            self.error = error
            self.requests = []
            self.timeouts = []

        def open(self, request, timeout=None):
            self.requests.append(request)
            self.timeouts.append(timeout)
            if self.error is not None:
                raise self.error
            return self.response

    response = FakeResponse(302, {"Location": "https://github.com/x3studios/home/releases/tag/v0.10.0"})
    opener = FakeOpener(response=response)
    assert bot.fetch_latest_stable_version(timeout=7, opener=opener) == "0.10.0"
    assert len(opener.requests) == 1
    request = opener.requests[0]
    assert request.full_url == bot.GITHUB_RELEASES_LATEST_URL
    assert request.get_method() == "HEAD"
    assert f"TurboSparx/{bot.APP_VERSION}" in request.get_header("User-agent")
    assert opener.timeouts == [7]
    assert response.closed is True

    # urllib raises HTTPError for the 302 when redirects are disabled.
    http_error = HTTPError(
        bot.GITHUB_RELEASES_LATEST_URL, 302, "Found",
        {"Location": "https://github.com/x3studios/home/releases/tag/v0.11.0"}, None,
    )
    opener = FakeOpener(error=http_error)
    assert bot.fetch_latest_stable_version(opener=opener) == "0.11.0"
    assert len(opener.requests) == 1

    with pytest.raises(ValueError):
        bot.fetch_latest_stable_version(opener=FakeOpener(response=FakeResponse(200, {})))
    with pytest.raises(ValueError):
        bot.fetch_latest_stable_version(opener=FakeOpener(response=FakeResponse(
            302, {"Location": "https://github.com/x3studios/home/releases/tag/v1.0.0-rc1"}
        )))
    not_found = HTTPError(bot.GITHUB_RELEASES_LATEST_URL, 404, "Not Found", {}, None)
    with pytest.raises(HTTPError):
        bot.fetch_latest_stable_version(opener=FakeOpener(error=not_found))


class _FakeStopEvent:
    def __init__(self, waits_until_stop=None):
        self.waits_until_stop = waits_until_stop
        self.set_flag = False
        self.wait_calls = []

    def is_set(self):
        return self.set_flag

    def set(self):
        self.set_flag = True

    def wait(self, timeout=None):
        self.wait_calls.append(timeout)
        if self.waits_until_stop is not None and len(self.wait_calls) >= self.waits_until_stop:
            self.set_flag = True
        return self.set_flag


def test_auto_update_worker_polls_redirect_every_second_and_stays_quiet_when_current():
    state = bot._empty_update_state()
    stop = _FakeStopEvent(waits_until_stop=1)
    calls = {"probe": 0, "check": 0, "apply": 0}

    def probe():
        calls["probe"] += 1
        return "0.9.3"

    def checker():
        calls["check"] += 1
        return bot.check_for_update("0.9.3", release={"version": "0.10.0"})

    def applier(release):
        calls["apply"] += 1
        return True, ""

    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=probe, update_checker=checker, update_applier=applier,
        current_version="0.9.3",
    )
    assert bot.AUTO_UPDATE_INTERVAL_SECONDS == 1800
    assert calls == {"probe": 1, "check": 0, "apply": 0}
    assert stop.wait_calls == [1800.0]
    assert state["checked"] is True
    assert state["available"] is False
    assert state["status"] == "up_to_date"
    assert state["latest_version"] == "0.9.3"
    assert state["error"] == ""


def test_auto_update_worker_stages_newer_version_on_open_and_waits_for_manual_restart():
    state = bot._empty_update_state()
    release = {
        "version": "0.10.0",
        "tag": "v0.10.0",
        "asset_name": "TurboSparx-v0.10.0.zip",
        "asset_url": "https://github.com/x3studios/home/releases/download/v0.10.0/TurboSparx-v0.10.0.zip",
    }
    stop = _FakeStopEvent()
    calls = {"probe": 0, "check": 0, "apply": [], "restart": 0, "started": 0}
    progress_seen = []

    def probe():
        calls["probe"] += 1
        return "0.10.0"

    def checker():
        calls["check"] += 1
        return bot.check_for_update("0.9.3", release=release)

    def applier(item, progress_callback=None):
        calls["apply"].append(item)
        if progress_callback:
            progress_callback("downloading", 25, 100)
            with bot.UPDATE_STATE_LOCK:
                progress_seen.append((
                    state["progress_phase"],
                    state["progress_percent"],
                    state["downloaded_bytes"],
                    state["total_bytes"],
                    state["message"],
                ))
            progress_callback("staging", 80, 100)
            with bot.UPDATE_STATE_LOCK:
                progress_seen.append((
                    state["progress_phase"],
                    state["progress_percent"],
                    state["downloaded_bytes"],
                    state["total_bytes"],
                    state["message"],
                ))
        return True, ""

    def restarter():
        calls["restart"] += 1
        return True, ""

    def on_started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=probe, update_checker=checker, update_applier=applier,
        update_restarter=restarter, on_update_started=on_started,
        current_version="0.9.3",
    )
    assert calls == {"probe": 1, "check": 1, "apply": [release], "restart": 0, "started": 0}
    assert progress_seen == [
        ("downloading", 25, 25, 100, "Downloading TurboSparx v0.10.0... 25%"),
        ("staging", 80, 80, 100, "Staging TurboSparx v0.10.0... 80%"),
    ]
    assert stop.wait_calls == []
    assert state["ready"] is True
    assert state["applying"] is False
    assert state["restarting"] is False
    assert state["available"] is False
    assert state["checked"] is True
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "ready"
    assert state["message"] == "TurboSparx v0.10.0 is ready. Restart to install."
    assert state["error"] == ""
    assert state["progress_phase"] == ""
    assert state["progress_percent"] == 100
    assert state["downloaded_bytes"] == 0
    assert state["total_bytes"] == 0


def test_auto_update_worker_reports_update_that_arrives_while_app_is_open():
    state = bot._empty_update_state()
    stop = _FakeStopEvent(waits_until_stop=3)
    probes = []
    applies = []

    def probe():
        probes.append("probe")
        return "0.9.3" if len(probes) == 1 else "0.10.0"

    def applier(item):
        applies.append(item)
        return True, ""

    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=probe, update_applier=applier, current_version="0.9.3",
    )
    assert probes == ["probe", "probe", "probe"]
    assert applies == []
    assert stop.wait_calls == [1800.0, 1800.0, 1800.0]
    assert state["checked"] is True
    assert state["available"] is True
    assert state["ready"] is False
    assert state["applying"] is False
    assert state["restarting"] is False
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "available"
    assert "v0.10.0 is available" in state["message"]


def test_auto_update_worker_does_not_retry_a_failed_version_every_tick():
    state = bot._empty_update_state()
    release = {"version": "0.10.0"}
    stop = _FakeStopEvent(waits_until_stop=3)
    calls = {"probe": 0, "check": 0, "apply": 0}

    def probe():
        calls["probe"] += 1
        return "0.10.0"

    def checker():
        calls["check"] += 1
        return bot.check_for_update("0.9.3", release=release)

    def applier(item):
        calls["apply"] += 1
        return False, "download corrupted"

    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=probe, update_checker=checker, update_applier=applier,
        current_version="0.9.3",
    )
    assert calls == {"probe": 3, "check": 1, "apply": 1}
    assert stop.wait_calls == [1800.0, 1800.0, 1800.0]
    assert state["ready"] is False
    assert state["applying"] is False
    assert state["available"] is True
    assert state["latest_version"] == "0.10.0"
    assert state["error"] == "download corrupted"


def test_auto_update_worker_respects_toggle_stop_and_probe_errors():
    # Disabled in the live store: still checks and reports the available
    # update, but never stages or restarts automatically.
    state = bot._empty_update_state()
    stop = _FakeStopEvent(waits_until_stop=2)
    probes = []
    never = []

    def applier(_item):
        never.append("apply")
        return True, ""

    def restarter():
        never.append("restart")
        return True, ""

    bot._run_auto_update_worker(
        {"auto_update": False}, state, stop,
        probe=lambda: probes.append("probe") or "0.10.0",
        update_applier=applier,
        update_restarter=restarter,
        current_version="0.9.3",
    )
    assert probes == ["probe", "probe"]
    assert never == []
    assert stop.wait_calls == [1800.0, 1800.0]
    assert state["checked"] is True
    assert state["available"] is True
    assert state["ready"] is False
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "available"
    assert "v0.10.0 is available" in state["message"]

    # Already stopped: exits before any work or wait.
    state = bot._empty_update_state()
    stop = _FakeStopEvent()
    stop.set()
    probes = []
    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=lambda: probes.append("probe") or "0.10.0",
        current_version="0.9.3",
    )
    assert probes == []
    assert stop.wait_calls == []

    # Probe errors surface in state, then retry on the next interval.
    state = bot._empty_update_state()
    stop = _FakeStopEvent(waits_until_stop=2)
    probe_errors = []

    def failing_probe():
        probe_errors.append("offline")
        raise OSError("offline")

    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=failing_probe, current_version="0.9.3",
    )
    assert probe_errors == ["offline", "offline"]
    assert stop.wait_calls == [1800.0, 1800.0]
    assert state["checked"] is True
    assert state["available"] is False
    assert state["status"] == "error"
    assert state["error"] == "Could not check GitHub releases: offline"
    assert state["message"] == "Could not check GitHub releases: offline"

    # Ready state on open with auto-update ON never restarts by itself and
    # does not probe: the yellow prompt waits for a manual click.
    state = bot._empty_update_state()
    state["ready"] = True
    state["latest_version"] = "0.10.0"
    state["status"] = "ready"
    stop = _FakeStopEvent()
    probes = []
    restarts = []
    starts = []
    bot._run_auto_update_worker(
        {"auto_update": True}, state, stop,
        probe=lambda: probes.append("probe") or "0.10.0",
        update_restarter=lambda: restarts.append("restart") or (True, ""),
        on_update_started=lambda: starts.append("started"),
        current_version="0.9.3",
    )
    assert probes == []
    assert stop.wait_calls == []
    assert restarts == []
    assert starts == []
    assert state["ready"] is True
    assert state["restarting"] is False
    assert state["status"] == "ready"
    assert state["message"] == ""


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
    # Trailing zeros are padded, so 0.9.0 and 0.9.0.0 are the same version.
    assert bot.validate_update_zip(good, expected_version="0.9.0.0")["version"] == "0.9.0"
    with pytest.raises(ValueError, match="does not match"):
        bot.validate_update_zip(good, expected_version="0.10.0")

    patch_zip = tmp_path / "TurboSparx-v0.9.7.1.zip"
    with zipfile.ZipFile(patch_zip, "w") as archive:
        archive.writestr("run.bat", "@echo off\n")
        archive.writestr("image.png", b"\x89PNG\r\n\x1a\n")
        archive.writestr("README.md", "# TurboSparx\n")
        archive.writestr("launcher/run_task.ps1", "Write-Output 'ok'\n")
        archive.writestr("app/turbosparx_bot.py", 'APP_VERSION = "0.9.7.1"\n')
    patch_info = bot.validate_update_zip(patch_zip, expected_version="0.9.7.1")
    assert patch_info["ok"] is True and patch_info["version"] == "0.9.7.1"
    assert bot.validate_update_zip(patch_zip, expected_version="v0.9.7.1")["version"] == "0.9.7.1"
    with pytest.raises(ValueError, match="does not match"):
        bot.validate_update_zip(patch_zip, expected_version="0.9.7")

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
    calls = {"applied": [], "started": 0, "restarts": 0}
    state = bot._empty_update_state()

    def checker():
        return bot.check_for_update("0.9.0", release=release)

    def applier(item):
        calls["applied"].append(item)
        return True, ""

    def restarter():
        calls["restarts"] += 1
        return True, ""

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_checker=checker,
        update_applier=applier,
        update_restarter=restarter,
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

        # Applying only stages the update: it must not close the app or restart it.
        status, _, raw = _post_json(probe, "/api/update/apply", {})
        assert status == 200
        applied = _json(raw)
        assert applied["ok"] is True and applied["staged"] is True and applied["ready"] is True
        assert applied["closing"] is False and applied["version"] == "0.10.0"
        assert "Restart to install" in applied["message"]
        assert calls["applied"] == [release]
        assert calls["started"] == 0 and calls["restarts"] == 0
        assert state["ready"] is True and state["applying"] is False and state["status"] == "ready"
        assert "Restart to install" in state["message"]

        # A manual check while staged keeps the ready state instead of clearing it.
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN})
        assert status == 200
        ready_check = _json(raw)
        assert ready_check["ok"] is True and ready_check["status"] == "ready"
        assert ready_check["latest_version"] == "0.10.0" and ready_check["available"] is False
        assert state["ready"] is True

        # Only the explicit restart endpoint schedules the helper and closes the app.
        status, _, raw = _post_json(probe, "/api/update/restart", {})
        assert status == 200
        restarted = _json(raw)
        assert restarted["ok"] is True and restarted["closing"] is True and restarted["restarting"] is True
        assert restarted["version"] == "0.10.0"
        _wait_for_calls(calls, "started", 1)
        assert calls["restarts"] == 1 and calls["started"] == 1
        assert state["ready"] is True and state["restarting"] is True and state["status"] == "restarting"

        status, _, raw = _post_json(probe, "/api/update/restart", {})
        assert status == 409
        assert calls["restarts"] == 1 and calls["started"] == 1
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_update_restart_requires_ready_staged_update_and_surfaces_failure(app_env):
    state = bot._empty_update_state()
    calls = {"restarts": 0, "started": 0}

    def restarter():
        calls["restarts"] += 1
        return False, "Could not start the update helper."

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_restarter=restarter,
        on_update_started=lambda: calls.__setitem__("started", calls["started"] + 1),
        update_state=state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    probe = {"port": port, "origin": f"http://127.0.0.1:{port}"}
    try:
        status, _, raw = _post_json(probe, "/api/update/restart", {})
        assert status == 400
        assert "No staged update" in _json(raw)["error"]
        assert calls["restarts"] == 0 and calls["started"] == 0

        state.update({"ready": True, "latest_version": "0.10.0", "status": "ready"})
        status, _, raw = _post_json(probe, "/api/update/restart", {})
        assert status == 400
        assert "update helper" in _json(raw)["error"]
        assert calls["restarts"] == 1 and calls["started"] == 0
        assert state["restarting"] is False and state["ready"] is True
        assert "update helper" in state["error"]
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_apply_update_stages_and_persists_until_manual_restart(app_env, tmp_path, monkeypatch):
    # Model an installed v1.2.8 client receiving the v1.2.9 update.
    monkeypatch.setattr(bot, "IN_APP_UPDATES_SUPPORTED", True)
    monkeypatch.setattr(bot, "APP_VERSION", "1.2.8")
    release = {
        "version": "1.2.9",
        "asset_name": "TurboSparx-v1.2.9.zip",
        "asset_url": "https://github.com/x3studios/home/releases/download/v1.2.9/TurboSparx-v1.2.9.zip",
    }
    source_zip = _write_update_zip(tmp_path / "downloaded.zip", "1.2.9")
    downloads = []

    def fake_download(item, dest_dir=None, **kwargs):
        downloads.append(item)
        target = Path(dest_dir) / item["asset_name"]
        shutil.copyfile(source_zip, target)
        return target

    monkeypatch.setattr(bot, "download_update_zip", fake_download)
    ok, err = bot.apply_update(release)
    assert (ok, err) == (True, "")
    assert downloads == [release]

    zip_path, meta_path = bot._staged_update_paths()
    assert zip_path.is_file() and meta_path.is_file()
    staged = bot.load_staged_update()
    assert staged["version"] == "1.2.9" and staged["files"] == 5
    assert staged["zip_path"] == zip_path

    state = bot._empty_update_state()
    assert bot.restore_staged_update_state(state)["version"] == "1.2.9"
    assert state["ready"] is True and state["available"] is False and state["status"] == "ready"
    assert state["latest_version"] == "1.2.9"
    assert state["message"] == "TurboSparx v1.2.9 is ready. Restart to install."

    calls = []

    def fake_schedule(path, wait_pid=None):
        calls.append(Path(path))
        return True, ""

    monkeypatch.setattr(bot, "schedule_update_install", fake_schedule)
    assert bot.restart_to_install_update() == (True, "")
    assert calls == [zip_path]

    # A staged archive that is not newer than the running app is rejected and cleared.
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["version"] = bot.APP_VERSION
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    assert bot.load_staged_update() is None
    assert not zip_path.exists() and not meta_path.exists()


def test_apply_update_rejects_version_mismatch_without_staging(app_env, tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "IN_APP_UPDATES_SUPPORTED", True)
    release = {
        "version": "0.10.0",
        "asset_name": "TurboSparx-v0.10.0.zip",
        "asset_url": "https://github.com/x3studios/home/releases/download/v0.10.0/TurboSparx-v0.10.0.zip",
    }
    source_zip = _write_update_zip(tmp_path / "wrong.zip", "0.9.0")

    def fake_download(item, dest_dir=None, **kwargs):
        target = Path(dest_dir) / item["asset_name"]
        shutil.copyfile(source_zip, target)
        return target

    monkeypatch.setattr(bot, "download_update_zip", fake_download)
    ok, err = bot.apply_update(release)
    assert ok is False and "does not match" in err
    zip_path, meta_path = bot._staged_update_paths()
    assert not zip_path.exists() and not meta_path.exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell update helper")
def test_update_helper_replaces_all_files_removes_renames_and_keeps_user_state(tmp_path):
    root = tmp_path / "TurboSparxInstall"
    (root / "app" / "__pycache__").mkdir(parents=True)
    (root / "launcher").mkdir()
    (root / "runtime" / "update_staging").mkdir(parents=True)
    (root / "profiles.json").write_text('{"keep": true}', encoding="utf-8")
    (root / "runtime" / "keep.txt").write_text("runtime stays", encoding="utf-8")
    (root / "run.bat").write_text("@echo off\r\nexit /b 0\r\n", encoding="ascii")
    (root / "README.md").write_text("old readme\n", encoding="utf-8")
    (root / "image.png").write_bytes(b"old image")
    (root / "app" / "turbosparx_bot.py").write_text("old bot\n", encoding="utf-8")
    (root / "app" / "old_module.py").write_text("old module\n", encoding="utf-8")
    (root / "app" / "__pycache__" / "junk.pyc").write_bytes(b"pyc")
    (root / "launcher" / "old_helper.ps1").write_text("old helper\n", encoding="utf-8")
    (root / "launcher" / "README.txt").write_text("old launcher readme\n", encoding="utf-8")
    (root / "runtime" / "update_manifest.txt").write_text(
        "README.md\napp/old_module.py\napp/turbosparx_bot.py\nimage.png\n"
        "launcher/README.txt\nlauncher/old_helper.ps1\nrun.bat\n",
        encoding="utf-8",
    )

    stage = tmp_path / "stage"
    (stage / "app" / "sub").mkdir(parents=True)
    (stage / "launcher").mkdir()
    (stage / "README.md").write_text("new readme\n", encoding="utf-8")
    (stage / "image.png").write_bytes(b"new image")
    (stage / "run.bat").write_text("@echo off\r\nexit /b 0\r\n", encoding="ascii")
    (stage / "app" / "turbosparx_bot.py").write_text("new bot\n", encoding="utf-8")
    (stage / "app" / "new_module.py").write_text("new module\n", encoding="utf-8")
    (stage / "app" / "sub" / "nested.py").write_text("nested\n", encoding="utf-8")
    (stage / "launcher" / "new_helper.ps1").write_text("new helper\n", encoding="utf-8")
    (stage / "launcher" / "README.txt").write_text("new launcher readme\n", encoding="utf-8")

    zip_path = root / "runtime" / "update_staging" / "pending-update.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for file in sorted(stage.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(stage).as_posix())
    (root / "runtime" / "update_staging" / "pending-update.json").write_text(
        json.dumps({"version": "0.10.0"}), encoding="utf-8"
    )

    helper = tmp_path / "helper.ps1"
    helper.write_text(bot._POST_EXIT_UPDATE_SCRIPT, encoding="utf-8-sig")
    result = subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(helper), "-WaitPid", "999999", "-Root", str(root), "-ZipPath", str(zip_path)],
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0

    assert (root / "profiles.json").read_text(encoding="utf-8") == '{"keep": true}'
    assert (root / "runtime" / "keep.txt").read_text(encoding="utf-8") == "runtime stays"
    assert not (root / "app" / "old_module.py").exists()
    assert not (root / "app" / "__pycache__").exists()
    assert (root / "app" / "new_module.py").read_text(encoding="utf-8") == "new module\n"
    assert (root / "app" / "sub" / "nested.py").is_file()
    assert (root / "app" / "turbosparx_bot.py").read_text(encoding="utf-8") == "new bot\n"
    assert not (root / "launcher" / "old_helper.ps1").exists()
    assert (root / "launcher" / "new_helper.ps1").is_file()
    assert (root / "launcher" / "README.txt").read_text(encoding="utf-8") == "new launcher readme\n"
    assert (root / "README.md").read_text(encoding="utf-8") == "new readme\n"
    assert (root / "image.png").read_bytes() == b"new image"
    assert not zip_path.exists()
    assert not (root / "runtime" / "update_staging" / "pending-update.json").exists()
    manifest = (root / "runtime" / "update_manifest.txt").read_text(encoding="utf-8").splitlines()
    for entry in ("README.md", "app/new_module.py", "app/sub/nested.py", "launcher/new_helper.ps1", "run.bat"):
        assert entry in manifest
    assert "app/old_module.py" not in manifest and "launcher/old_helper.ps1" not in manifest


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell update helper")
def test_update_helper_renames_versioned_install_folder_and_updates_shortcuts(tmp_path):
    old_root = tmp_path / "TurboSparx-v0.9.0"
    (old_root / "app").mkdir(parents=True)
    (old_root / "launcher").mkdir()
    (old_root / "runtime" / "update_staging").mkdir(parents=True)
    (old_root / "runtime" / "venv" / "Scripts").mkdir(parents=True)
    run_bat = (
        "@echo off\r\n"
        'echo relaunched>"%TURBOSPARX_TEST_RELAUNCH_MARKER%"\r\n'
        'echo %~dp0>"%TURBOSPARX_TEST_RELAUNCH_CWD%"\r\n'
        "exit /b 0\r\n"
    )
    (old_root / "run.bat").write_text(run_bat, encoding="ascii")
    (old_root / "README.md").write_text("old readme\n", encoding="utf-8")
    (old_root / "image.png").write_bytes(b"old image")
    (old_root / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.9.0"\n', encoding="utf-8")
    (old_root / "launcher" / "README.txt").write_text("old launcher\n", encoding="utf-8")
    (old_root / "runtime" / "venv" / "pyvenv.cfg").write_text(
        f"command = python -m venv {old_root / 'runtime' / 'venv'}\n", encoding="utf-8"
    )
    (old_root / "runtime" / "venv" / "Scripts" / "activate.bat").write_text(
        f'set VIRTUAL_ENV={old_root / "runtime" / "venv"}\r\n', encoding="utf-8"
    )

    shortcuts = tmp_path / "shortcuts"
    shortcuts.mkdir()
    shortcut_path = shortcuts / "TurboSparx.lnk"
    _make_shortcut(
        shortcut_path,
        old_root / "run.bat",
        f'--root "{old_root}"',
        old_root,
        f"{old_root / 'image.png'},0",
    )

    stage = tmp_path / "stage"
    (stage / "app").mkdir(parents=True)
    (stage / "launcher").mkdir()
    (stage / "README.md").write_text("new readme\n", encoding="utf-8")
    (stage / "image.png").write_bytes(b"new image")
    (stage / "run.bat").write_text(run_bat, encoding="ascii")
    (stage / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.10.0"\n', encoding="utf-8")
    (stage / "launcher" / "README.txt").write_text("new launcher\n", encoding="utf-8")

    zip_path = old_root / "runtime" / "update_staging" / "pending-update.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for file in sorted(stage.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(stage).as_posix())
    (old_root / "runtime" / "update_staging" / "pending-update.json").write_text(
        json.dumps({"version": "0.10.0"}), encoding="utf-8"
    )

    helper = tmp_path / "helper.ps1"
    helper.write_text(bot._POST_EXIT_UPDATE_SCRIPT, encoding="utf-8-sig")
    marker = tmp_path / "relaunched.txt"
    cwd_file = tmp_path / "relaunch_cwd.txt"
    result = subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(helper), "-WaitPid", "999999", "-Root", str(old_root),
         "-ZipPath", str(zip_path), "-ShortcutRoot", str(shortcuts)],
        env={
            **os.environ,
            "TURBOSPARX_TEST_RELAUNCH_MARKER": str(marker),
            "TURBOSPARX_TEST_RELAUNCH_CWD": str(cwd_file),
        },
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0

    new_root = tmp_path / "TurboSparx-v0.10.0"
    assert new_root.is_dir()
    assert not old_root.exists()
    assert (new_root / "app" / "turbosparx_bot.py").read_text(encoding="utf-8") == 'APP_VERSION = "0.10.0"\n'
    assert (new_root / "README.md").read_text(encoding="utf-8") == "new readme\n"
    assert (new_root / "launcher" / "README.txt").read_text(encoding="utf-8") == "new launcher\n"
    assert (new_root / "runtime" / "update_manifest.txt").is_file()
    assert not (new_root / "runtime" / "update_staging" / "pending-update.zip").exists()
    assert not (new_root / "runtime" / "update_staging" / "pending-update.json").exists()
    assert str(new_root / "runtime" / "venv") in (new_root / "runtime" / "venv" / "pyvenv.cfg").read_text(encoding="utf-8")
    assert str(new_root / "runtime" / "venv") in (
        new_root / "runtime" / "venv" / "Scripts" / "activate.bat"
    ).read_text(encoding="utf-8")

    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and not (marker.is_file() and cwd_file.is_file()):
        time.sleep(0.2)
    assert marker.is_file()
    assert marker.read_text(encoding="utf-8").strip() == "relaunched"
    assert cwd_file.is_file()
    assert Path(cwd_file.read_text(encoding="utf-8").strip().rstrip("\\")) == new_root

    shortcut_out = _read_shortcut(shortcut_path)
    assert shortcut_out["target"] == str(new_root / "run.bat")
    assert shortcut_out["arguments"] == f'--root "{new_root}"'
    assert Path(shortcut_out["working_dir"]) == new_root
    assert shortcut_out["icon"].startswith(str(new_root / "image.png"))


def _write_rename_helper(tmp_path, name="ensure_folder_name.ps1"):
    source = (LAUNCHER_DIR / "ensure_folder_name.ps1").read_text(encoding="utf-8")
    helper = tmp_path / name
    helper.write_text(source, encoding="utf-8-sig")
    return helper


def _rename_test_env(tmp_path, **extra):
    return {
        **os.environ,
        "TEMP": str(tmp_path),
        "TMP": str(tmp_path),
        **extra,
    }


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell folder rename helper")
def test_ensure_folder_name_detached_helper_renames_updates_paths_and_relaunches(tmp_path):
    old_root = tmp_path / "TurboSparx-v0.9.5"
    new_root = tmp_path / "TurboSparx-v0.9.7.3"
    (old_root / "app").mkdir(parents=True)
    (old_root / "runtime" / "venv" / "Scripts").mkdir(parents=True)
    marker = tmp_path / "relaunched.txt"
    env_file = tmp_path / "relaunched_env.txt"
    cwd_file = tmp_path / "relaunch_cwd.txt"
    run_bat = (
        "@echo off\r\n"
        'echo relaunched>"%TURBOSPARX_TEST_RELAUNCH_MARKER%"\r\n'
        'echo [%TURBOSPARX_FOLDER_SKIP%]>"%TURBOSPARX_TEST_RELAUNCH_ENV%"\r\n'
        'echo %~dp0>"%TURBOSPARX_TEST_RELAUNCH_CWD%"\r\n'
        "exit /b 0\r\n"
    )
    (old_root / "run.bat").write_text(run_bat, encoding="ascii")
    (old_root / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.9.7.3"\n', encoding="utf-8")
    (old_root / "runtime" / "venv" / "pyvenv.cfg").write_text(
        f"command = python -m venv {old_root / 'runtime' / 'venv'}\n", encoding="utf-8"
    )
    (old_root / "runtime" / "venv" / "Scripts" / "activate.bat").write_text(
        f'set VIRTUAL_ENV={old_root / "runtime" / "venv"}\r\n', encoding="utf-8"
    )

    shortcuts = tmp_path / "shortcuts"
    shortcuts.mkdir()
    shortcut_path = shortcuts / "TurboSparx.lnk"
    _make_shortcut(
        shortcut_path,
        old_root / "run.bat",
        f'--root "{old_root}"',
        old_root,
        f"{old_root / 'image.png'},0",
    )

    helper = _write_rename_helper(tmp_path, name="turbosparx_folder_rename_99999.ps1")
    result = subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(helper), "-Root", str(old_root), "-WaitPid", "999999",
         "-ShortcutRoot", str(shortcuts)],
        env=_rename_test_env(
            tmp_path,
            TURBOSPARX_TEST_RELAUNCH_MARKER=str(marker),
            TURBOSPARX_TEST_RELAUNCH_ENV=str(env_file),
            TURBOSPARX_TEST_RELAUNCH_CWD=str(cwd_file),
        ),
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)

    assert new_root.is_dir()
    assert not old_root.exists()
    assert str(new_root / "runtime" / "venv") in (
        new_root / "runtime" / "venv" / "pyvenv.cfg"
    ).read_text(encoding="utf-8")
    assert str(new_root / "runtime" / "venv") in (
        new_root / "runtime" / "venv" / "Scripts" / "activate.bat"
    ).read_text(encoding="utf-8")

    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and not (marker.is_file() and env_file.is_file() and cwd_file.is_file()):
        time.sleep(0.2)
    assert marker.is_file()
    assert marker.read_text(encoding="utf-8").strip() == "relaunched"
    assert env_file.read_text(encoding="utf-8").strip() == "[1]"
    assert Path(cwd_file.read_text(encoding="utf-8").strip().rstrip("\\")) == new_root

    shortcut_out = _read_shortcut(shortcut_path)
    assert shortcut_out["target"] == str(new_root / "run.bat")
    assert shortcut_out["arguments"] == f'--root "{new_root}"'
    assert Path(shortcut_out["working_dir"]) == new_root
    assert shortcut_out["icon"].startswith(str(new_root / "image.png"))
    assert not helper.exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell folder rename helper")
def test_ensure_folder_name_bootstrap_hands_off_returns_42_and_renames(tmp_path):
    old_root = tmp_path / "TurboSparx-v0.9.5"
    new_root = tmp_path / "TurboSparx-v0.9.7.3"
    (old_root / "app").mkdir(parents=True)
    marker = tmp_path / "relaunched.txt"
    (old_root / "run.bat").write_text(
        "@echo off\r\n"
        'echo relaunched>"%TURBOSPARX_TEST_RELAUNCH_MARKER%"\r\n'
        "exit /b 0\r\n",
        encoding="ascii",
    )
    (old_root / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.9.7.3"\n', encoding="utf-8")

    helper = _write_rename_helper(tmp_path)
    result = subprocess.run(
        ["cmd.exe", "/d", "/c", "powershell.exe", "-NoLogo", "-NoProfile",
         "-ExecutionPolicy", "Bypass", "-File", str(helper), "-Root", str(old_root)],
        env=_rename_test_env(tmp_path, TURBOSPARX_TEST_RELAUNCH_MARKER=str(marker)),
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 42, (result.stdout, result.stderr)

    deadline = time.monotonic() + 25
    while time.monotonic() < deadline and not (new_root.is_dir() and marker.is_file()):
        time.sleep(0.25)
    assert new_root.is_dir()
    assert not old_root.exists()
    assert marker.is_file()
    assert marker.read_text(encoding="utf-8").strip() == "relaunched"


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell folder rename helper")
def test_ensure_folder_name_bootstrap_leaves_custom_and_existing_target_folders(tmp_path):
    cases = (
        ("TurboSparxInstall", ()),
        ("TurboSparx-v0.9.0", ("TurboSparx-v0.9.7.3",)),
    )
    for leaf, existing in cases:
        root = tmp_path / leaf
        (root / "app").mkdir(parents=True)
        (root / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.9.7.3"\n', encoding="utf-8")
        for name in existing:
            (tmp_path / name).mkdir()
        helper = _write_rename_helper(tmp_path)
        result = subprocess.run(
            ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", str(helper), "-Root", str(root)],
            env=_rename_test_env(tmp_path),
            capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert root.is_dir()
        for name in existing:
            assert (tmp_path / name).is_dir()
        assert helper.is_file()
        helper.unlink()


def _run_bat_migration_block():
    repo_run = (Path(__file__).resolve().parents[1] / "TurboSparx" / "run.bat").read_text(encoding="utf-8")
    return repo_run[:repo_run.index('if /i not "%~1"=="--worker"')]


@pytest.mark.skipif(os.name != "nt", reason="Windows batch launcher migration")
def test_run_bat_migration_renames_stale_versioned_folder_and_relaunches_with_skip(tmp_path):
    old_root = tmp_path / "TurboSparx-v0.9.5"
    new_root = tmp_path / "TurboSparx-v0.9.7.3"
    (old_root / "app").mkdir(parents=True)
    (old_root / "launcher").mkdir()
    (old_root / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.9.7.3"\n', encoding="utf-8")
    source = (LAUNCHER_DIR / "ensure_folder_name.ps1").read_text(encoding="utf-8")
    (old_root / "launcher" / "ensure_folder_name.ps1").write_text(source, encoding="utf-8-sig")

    root_file = tmp_path / "runbat_root.txt"
    skip_file = tmp_path / "runbat_skip.txt"
    count_file = tmp_path / "runbat_count.txt"
    tail = (
        'echo %~dp0>"%RUNBAT_TEST_ROOT%"\n'
        'echo [%TURBOSPARX_FOLDER_SKIP%]>"%RUNBAT_TEST_SKIP%"\n'
        'echo ran>>"%RUNBAT_TEST_COUNT%"\n'
        "exit /b 0\n"
    )
    (old_root / "run.bat").write_text(_run_bat_migration_block() + tail, encoding="ascii")

    result = subprocess.run(
        ["cmd.exe", "/d", "/c", "call", str(old_root / "run.bat")],
        env=_rename_test_env(
            tmp_path,
            RUNBAT_TEST_ROOT=str(root_file),
            RUNBAT_TEST_SKIP=str(skip_file),
            RUNBAT_TEST_COUNT=str(count_file),
        ),
        capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)

    deadline = time.monotonic() + 25
    while time.monotonic() < deadline and not (
        new_root.is_dir() and root_file.is_file() and skip_file.is_file() and count_file.is_file()
    ):
        time.sleep(0.25)
    assert new_root.is_dir()
    assert not old_root.exists()
    assert root_file.is_file()
    assert Path(root_file.read_text(encoding="utf-8").strip().rstrip("\\")) == new_root
    assert skip_file.read_text(encoding="utf-8").strip() == "[1]"
    time.sleep(0.5)
    assert count_file.read_text(encoding="utf-8").splitlines() == ["ran"]


@pytest.mark.skipif(os.name != "nt", reason="Windows batch launcher migration")
def test_run_bat_migration_skips_custom_and_current_version_folders(tmp_path):
    block = _run_bat_migration_block()
    source = (LAUNCHER_DIR / "ensure_folder_name.ps1").read_text(encoding="utf-8")
    for leaf in ("TurboSparxInstall", "TurboSparx-v0.9.7.3"):
        case = tmp_path / leaf
        (case / "app").mkdir(parents=True)
        (case / "launcher").mkdir()
        (case / "app" / "turbosparx_bot.py").write_text('APP_VERSION = "0.9.7.3"\n', encoding="utf-8")
        (case / "launcher" / "ensure_folder_name.ps1").write_text(source, encoding="utf-8-sig")
        root_file = tmp_path / f"{leaf}_root.txt"
        skip_file = tmp_path / f"{leaf}_skip.txt"
        tail = (
            'echo %~dp0>"%RUNBAT_TEST_ROOT%"\n'
            'echo [%TURBOSPARX_FOLDER_SKIP%]>"%RUNBAT_TEST_SKIP%"\n'
            "exit /b 0\n"
        )
        (case / "run.bat").write_text(block + tail, encoding="ascii")
        result = subprocess.run(
            ["cmd.exe", "/d", "/c", "call", str(case / "run.bat")],
            env=_rename_test_env(tmp_path, RUNBAT_TEST_ROOT=str(root_file), RUNBAT_TEST_SKIP=str(skip_file)),
            capture_output=True, text=True, timeout=60,
        )
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert case.is_dir()
        assert Path(root_file.read_text(encoding="utf-8").strip().rstrip("\\")).name == leaf
        assert skip_file.read_text(encoding="utf-8").strip() == "[]"


@pytest.mark.skipif(os.name != "nt", reason="Windows PowerShell update helper")
def test_schedule_update_install_runs_hidden_helper_and_applies_after_exit(app_env, tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setenv("TURBOSPARX_TEST_RELAUNCH_MARKER", str(tmp_path / "relaunched.txt"))
    (root / "app").mkdir(exist_ok=True)
    (root / "launcher").mkdir(exist_ok=True)
    (root / "runtime" / "update_staging").mkdir(parents=True, exist_ok=True)
    relaunch_marker = tmp_path / "relaunched.txt"
    run_bat = ('@echo off\r\necho relaunched>"%TURBOSPARX_TEST_RELAUNCH_MARKER%"\r\nexit /b 0\r\n')
    (root / "run.bat").write_text(run_bat, encoding="ascii")
    (root / "README.md").write_text("old readme\n", encoding="utf-8")
    (root / "image.png").write_bytes(b"old image")
    (root / "app" / "turbosparx_bot.py").write_text("old bot\n", encoding="utf-8")
    (root / "launcher" / "README.txt").write_text("old launcher\n", encoding="utf-8")

    stage = tmp_path / "stage"
    (stage / "app").mkdir(parents=True)
    (stage / "launcher").mkdir()
    (stage / "README.md").write_text("new readme\n", encoding="utf-8")
    (stage / "image.png").write_bytes(b"new image")
    (stage / "run.bat").write_text(run_bat, encoding="ascii")
    (stage / "app" / "turbosparx_bot.py").write_text("new bot\n", encoding="utf-8")
    (stage / "launcher" / "README.txt").write_text("new launcher\n", encoding="utf-8")

    zip_path = root / "runtime" / "update_staging" / "pending-update.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for file in sorted(stage.rglob("*")):
            if file.is_file():
                archive.write(file, file.relative_to(stage).as_posix())

    running_app = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(1.2)"])
    try:
        ok, err = bot.schedule_update_install(zip_path, wait_pid=running_app.pid)
        assert (ok, err) == (True, "")
        running_app.wait(timeout=10)
    finally:
        if running_app.poll() is None:
            running_app.kill()
            running_app.wait(timeout=10)

    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if ((root / "app" / "turbosparx_bot.py").read_text(encoding="utf-8") == "new bot\n"
                and not zip_path.exists() and relaunch_marker.is_file()):
            break
        time.sleep(0.2)
    else:
        pytest.fail("The hidden post-exit update helper did not apply and relaunch the staged update.")

    assert relaunch_marker.read_text(encoding="utf-8").strip() == "relaunched"
    assert (root / "README.md").read_text(encoding="utf-8") == "new readme\n"
    assert (root / "image.png").read_bytes() == b"new image"
    assert (root / "launcher" / "README.txt").read_text(encoding="utf-8") == "new launcher\n"
    assert not (root / "runtime" / "update_staging" / "pending-update.json").exists()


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
    _wait_for_launches(server, 1)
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


def test_sparx_browser_launch_args_request_normal_maximized_window():
    assert bot.sparx_browser_launch_args(1.25) == [
        "--start-maximized",
        "--force-device-scale-factor=1.25",
    ]
    args = bot.sparx_browser_launch_args(1.0)
    assert not any("fullscreen" in arg or "kiosk" in arg for arg in args)
    assert not any(arg.startswith("--window-size") or arg.startswith("--window-position") for arg in args)


def test_visible_window_handles_and_maximize_fallback_are_safe_off_windows(monkeypatch):
    import types

    monkeypatch.setattr(bot, "os", types.SimpleNamespace(name="posix"))
    assert bot.get_visible_window_handles() == set()
    assert bot.maximize_sparx_window(set()) is False
    assert bot.maximize_sparx_window(None) is False


def _fake_window_cdp(bounds_state="normal", fail_get=False, fail_get_bounds=False):
    class FakeCDP:
        def __init__(self):
            self.sent = []

        async def send(self, method, params=None):
            self.sent.append((method, params))
            if method == "Browser.getWindowForTarget":
                if fail_get:
                    raise RuntimeError("cdp unavailable")
                return {"windowId": 7}
            if method == "Browser.getWindowBounds":
                if fail_get_bounds:
                    raise RuntimeError("bounds unavailable")
                return {"bounds": {"windowState": bounds_state}}
            if method == "Browser.setWindowBounds":
                return {}
            raise AssertionError(f"unexpected CDP method: {method}")

    return FakeCDP()


class _FakeWindowCtx:
    def __init__(self, cdp):
        self.cdp = cdp

    async def new_cdp_session(self, page):
        return self.cdp


def test_apply_page_window_bounds_maximized_is_normal_os_maximized():
    import asyncio

    for initial, expected_states in (
        ("normal", ["maximized"]),
        ("maximized", []),
        ("fullscreen", ["normal", "maximized"]),
    ):
        cdp = _fake_window_cdp(bounds_state=initial)
        ctx = _FakeWindowCtx(cdp)
        asyncio.run(bot.apply_page_window_bounds(ctx, object(), maximized=True))
        set_calls = [params["bounds"]["windowState"] for method, params in cdp.sent if method == "Browser.setWindowBounds"]
        assert set_calls == expected_states, initial
        assert all(params["windowId"] == 7 for method, params in cdp.sent if method == "Browser.setWindowBounds")
        # Never requests borderless fullscreen.
        assert "fullscreen" not in [(params or {}).get("bounds", {}).get("windowState") for method, params in cdp.sent]


def test_apply_page_window_bounds_maximized_falls_back_to_win32(monkeypatch):
    import asyncio
    import types

    calls = []
    monkeypatch.setattr(bot, "os", types.SimpleNamespace(name="nt"))
    monkeypatch.setattr(bot, "maximize_sparx_window", lambda handles=None: calls.append(handles) or True)
    handles = {101, 202}
    cdp = _fake_window_cdp(fail_get=True)
    ctx = _FakeWindowCtx(cdp)
    asyncio.run(bot.apply_page_window_bounds(ctx, object(), maximized=True, launch_handles=handles))
    assert calls == [handles]

    # A failing CDP bounds lookup also uses the fallback.
    cdp2 = _fake_window_cdp(fail_get_bounds=True)
    ctx2 = _FakeWindowCtx(cdp2)
    asyncio.run(bot.apply_page_window_bounds(ctx2, object(), maximized=True, launch_handles=handles))
    assert calls == [handles, handles]


def test_apply_page_window_bounds_default_dashboard_rectangle_unchanged(monkeypatch):
    import asyncio

    monkeypatch.setattr(bot, "get_windows_work_area", lambda: (0, 0, 1920, 1040))
    monkeypatch.setattr(bot, "get_windows_dpi_scale", lambda: 1.0)
    cdp = _fake_window_cdp()
    ctx = _FakeWindowCtx(cdp)
    asyncio.run(bot.apply_page_window_bounds(ctx, object()))
    calls = [(method, params) for method, params in cdp.sent if method == "Browser.setWindowBounds"]
    assert calls[0] == ("Browser.setWindowBounds", {"windowId": 7, "bounds": {"windowState": "normal"}})
    assert calls[1] == (
        "Browser.setWindowBounds",
        {"windowId": 7, "bounds": {"left": 360, "top": 182, "width": 1200, "height": 675}},
    )


def test_launch_browser_uses_start_maximized_flag(monkeypatch):
    import asyncio

    launched = {}

    class FakeChromium:
        async def launch(self, **kwargs):
            launched.update(kwargs)
            return "browser-object"

    fake_pw = type("FakePW", (), {"chromium": FakeChromium()})()
    obj = object.__new__(bot.SparxBot)
    obj.cfg = {"browser_id": "chromium", "browser_path": None}
    monkeypatch.setattr(bot, "get_target_device_scale_factor", lambda: 1.25)
    monkeypatch.setattr(bot, "get_windows_work_area", lambda: (0, 0, 1920, 1040))
    monkeypatch.setattr(bot, "browser_playwright_channel", lambda browser_id, browser_path: None)
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    result = asyncio.run(obj._launch_browser(fake_pw))
    assert result == "browser-object"
    assert launched["args"] == ["--start-maximized", "--force-device-scale-factor=1.25"]
    assert launched["headless"] is False
    assert not any("window-size" in arg or "window-position" in arg for arg in launched["args"])


def test_export_bookwork_endpoint_requires_a_session_and_only_serves_txt(server):
    bot.BOOKWORK_FILE.write_text(
        "# saved bookwork\n\nGLOBAL1 = 7\n",
        encoding="utf-8",
    )
    status, headers, raw = _request(
        server["port"], "GET", "/api/export_bookwork?format=txt",
        headers={"X-App-Token": TOKEN},
    )
    assert status == 400
    assert headers["content-type"].startswith("application/json")
    assert _json(raw) == {"ok": False, "error": "A session is required."}

    status, _, raw = _request(
        server["port"], "GET", "/api/export_bookwork?format=txt&session=",
        headers={"X-App-Token": TOKEN},
    )
    assert status == 400
    assert _json(raw) == {"ok": False, "error": "A session is required."}

    for fmt in ("html", "md", "markdown", "pdf"):
        status, _, raw = _request(
            server["port"], "GET", f"/api/export_bookwork?format={fmt}&session=any",
            headers={"X-App-Token": TOKEN},
        )
        assert status == 400, fmt
        assert _json(raw) == {"ok": False, "error": "Unsupported export format."}

    # The standalone/global bookwork sheet export is gone.
    assert not hasattr(bot, "_bookwork_export_entries")
    assert not hasattr(bot, "_bookwork_export_html")
    assert not hasattr(bot, "_bookwork_export_markdown")
    assert bot.BOOKWORK_FILE.read_text(encoding="utf-8") == "# saved bookwork\n\nGLOBAL1 = 7\n"


def test_export_bookwork_endpoint_supports_per_session_txt_downloads(server):
    other = {
        "id": "session-other",
        "profile": "Other Profile",
        "solved": 2,
        "duration_sec": 30,
        "model": "gemini:other",
        "created_at": "2026-12-25T09:00:00+11:00",
        "queue_mode": True,
        "queue_run_id": "queue-999-ffffff",
        "queue_index": 0,
        "queue_total": 2,
        "bookwork": [{"code": "Z9", "answer": "999"}],
        "logs": [],
    }
    target = {
        "id": "session-1700",
        "profile": "Alice / Math",
        "solved": 7,
        "duration_sec": 125,
        "model": "gemini:gemini-2.5-flash",
        "created_at": "2026-12-25T10:00:00+11:00",
        "started_at": "2026-12-25T09:57:55+11:00",
        "queue_mode": True,
        "queue_run_id": "queue-123-abcdef",
        "queue_index": 1,
        "queue_total": 3,
        "bookwork": [
            {"code": "Q1", "answer": "42"},
            {"code": "Q2", "answer": "<x> & | y"},
        ],
        "logs": [],
    }
    bot.save_recent_activity_entry(other)
    bot.save_recent_activity_entry(target)
    bot.BOOKWORK_FILE.write_text("GLOBAL1 = 7\n", encoding="utf-8")

    status, headers, raw = _request(
        server["port"],
        "GET",
        "/api/export_bookwork?format=txt&session=session-1700",
        headers={"X-App-Token": TOKEN},
    )
    assert status == 200
    assert headers["content-type"].startswith("text/plain")
    assert headers["cache-control"] == "no-store"
    assert "attachment" in headers["content-disposition"]
    assert (
        'filename="turbosparx-bookwork-Alice-Math-session-1700.txt"'
        in headers["content-disposition"]
    )
    text = raw.decode("utf-8")
    lines = text.splitlines()
    assert lines[0] == "# TurboSparx Bookwork - Alice / Math"
    assert lines[1] == (
        "# Alice / Math · Queue 2/3 · Queue run queue-123-abcdef · "
        "Time taken 2m 05s · 7 solved"
    )
    assert lines[2].startswith("# 2 saved codes - generated ")
    assert lines[3] == ""
    assert "Q1 = 42" in lines
    assert "Q2 = <x> & | y" in lines
    assert text.endswith("\n")
    assert "GLOBAL1" not in text and "Z9" not in text and "999" not in text
    assert "<html" not in text and "| ---" not in text

    # Omitting format defaults to txt as well.
    status, headers, raw = _request(
        server["port"],
        "GET",
        "/api/export_bookwork?session=session-1700",
        headers={"X-App-Token": TOKEN},
    )
    assert status == 200
    assert headers["content-type"].startswith("text/plain")
    assert "turbosparx-bookwork-Alice-Math-session-1700.txt" in headers["content-disposition"]
    default_text = raw.decode("utf-8")
    assert "# TurboSparx Bookwork - Alice / Math" in default_text
    assert "Q1 = 42" in default_text

    # A session without saved bookwork still exports a valid .txt file.
    bot.save_recent_activity_entry({
        "id": "session-empty",
        "profile": "Empty Profile",
        "solved": 1,
        "duration_sec": 0,
        "bookwork": [],
        "logs": [],
    })
    status, headers, raw = _request(
        server["port"],
        "GET",
        "/api/export_bookwork?format=text&session=session-empty",
        headers={"X-App-Token": TOKEN},
    )
    assert status == 200
    assert (
        'filename="turbosparx-bookwork-Empty-Profile-session-empty.txt"'
        in headers["content-disposition"]
    )
    empty_text = raw.decode("utf-8")
    assert "# 0 saved codes - generated " in empty_text
    assert "No saved bookwork codes yet." in empty_text

    status, headers, raw = _request(
        server["port"],
        "GET",
        "/api/export_bookwork?format=txt&session=missing-session",
        headers={"X-App-Token": TOKEN},
    )
    assert status == 404
    assert headers["content-type"].startswith("application/json")
    assert _json(raw) == {"ok": False, "error": "Session not found."}


def test_save_settings_hotkeys_are_normalised_and_returned(server):
    status, _, raw = _post_json(server, "/api/save_settings", {
        "hotkeys": {
            "pause": " Alt+P ",
            "skip": "not valid!",
            "stop": "CTRL+SHIFT+O",
            "screenshot": "alt+r",
        },
    })
    assert status == 200
    expected = {
        "pause": "alt+p",
        "skip": "alt+s",
        "stop": "ctrl+shift+o",
        "screenshot": "alt+r",
    }
    assert _json(raw)["hotkeys"] == expected
    assert bot.load_profiles_store()["hotkeys"] == expected

    status, _, raw = _request(
        server["port"], "GET", "/api/state", headers={"X-App-Token": TOKEN}
    )
    assert status == 200
    assert _json(raw)["hotkeys"] == expected


def test_save_settings_auto_update_round_trips_to_state(server):
    status, _, raw = _post_json(server, "/api/save_settings", {"auto_update": False})
    assert status == 200
    assert _json(raw)["auto_update"] is False
    assert bot.load_profiles_store()["auto_update"] is False
    status, _, raw = _request(
        server["port"], "GET", "/api/state", headers={"X-App-Token": TOKEN}
    )
    assert status == 200
    assert _json(raw)["auto_update"] is False

    status, _, raw = _post_json(server, "/api/save_settings", {"auto_update": True})
    assert status == 200
    assert _json(raw)["auto_update"] is True
    assert bot.load_profiles_store()["auto_update"] is True
    status, _, raw = _request(
        server["port"], "GET", "/api/state", headers={"X-App-Token": TOKEN}
    )
    assert status == 200
    assert _json(raw)["auto_update"] is True


def test_save_settings_ascii_fps_round_trips_and_rejects_unsupported_values(server):
    assert bot.normalise_ascii_fps(None) == 60
    assert bot.normalise_ascii_fps("invalid") == 60
    assert bot.normalise_ascii_fps(-1) == 60
    assert bot.normalise_ascii_fps(361) == 60
    assert bot.normalise_ascii_fps("monitor") == 60
    assert bot.normalise_ascii_fps("off") == 0
    assert bot.normalise_ascii_mouse_reactivity(None) is True
    assert bot.normalise_ascii_mouse_reactivity(False) is False
    assert bot.normalise_ascii_mouse_reactivity("off") is False
    for requested, expected in ((0, 0), (5, 5), (15, 15), (24, 24), (30, 30), (60, 60),
                                (144, 144), ("monitor", 60)):
        status, _, raw = _post_json(server, "/api/save_settings", {"ascii_fps": requested})
        assert status == 200
        assert _json(raw)["ascii_fps"] == expected
        assert server["store"]["ascii_fps"] == expected
        assert bot.load_profiles_store()["ascii_fps"] == expected
        status, _, raw = _request(
            server["port"], "GET", "/api/state", headers={"X-App-Token": TOKEN}
        )
        assert status == 200
        assert _json(raw)["ascii_fps"] == expected

    status, _, raw = _post_json(server, "/api/save_settings", {"ascii_mouse_reactivity": False})
    assert status == 200
    assert _json(raw)["ascii_mouse_reactivity"] is False
    assert server["store"]["ascii_mouse_reactivity"] is False
    assert bot.load_profiles_store()["ascii_mouse_reactivity"] is False
    status, _, raw = _post_json(server, "/api/save_settings", {"ascii_mouse_reactivity": True})
    assert status == 200
    assert _json(raw)["ascii_mouse_reactivity"] is True
    assert bot.load_profiles_store()["ascii_mouse_reactivity"] is True


def test_queue_save_clears_progress_only_when_queue_changes_and_clear_endpoint(server):
    for name in ("Alice", "Bob"):
        server["store"]["profiles"][name] = {
            "school": "Test School", "username": name.lower(), "password": "secret",
        }

    def seed_progress():
        server["store"]["queue"] = ["Alice", "Bob"]
        server["store"]["queue_progress"] = bot.normalise_queue_progress({
            "queue": ["Alice", "Bob"], "next_index": 1, "completed": 1,
        })
        bot.save_profiles_store(server["store"])

    seed_progress()
    status, _, raw = _post_json(server, "/api/save_queue", {"queue": ["Alice", "Bob"], "queue_enabled": True})
    assert status == 200
    body = _json(raw)
    assert body["queue"] == ["Alice", "Bob"]
    assert body["queue_progress"]["next_index"] == 1
    assert body["queue_progress"]["queue"] == ["Alice", "Bob"]

    seed_progress()
    status, _, raw = _post_json(server, "/api/save_queue", {"queue": ["Bob", "Alice"], "queue_enabled": True})
    assert status == 200
    body = _json(raw)
    assert body["queue"] == ["Bob", "Alice"]
    assert body["queue_progress"] == bot._empty_queue_progress()
    assert bot.load_profiles_store()["queue_progress"] == bot._empty_queue_progress()

    seed_progress()
    status, _, raw = _post_json(server, "/api/clear_queue_progress", {})
    assert status == 200
    assert _json(raw)["queue_progress"] == bot._empty_queue_progress()
    assert bot.load_profiles_store()["queue_progress"] == bot._empty_queue_progress()


def test_window_state_endpoint_persists_clamped_geometry(server, monkeypatch):
    monkeypatch.setattr(bot, "get_windows_work_area", lambda: (0, 0, 1920, 1040))
    monkeypatch.setattr(bot, "get_windows_dpi_scale", lambda: 1.0)

    status, _, raw = _post_json(server, "/api/window_state", {
        "x": -50, "y": 900, "width": 300, "height": 150,
    })
    assert status == 200
    body = _json(raw)
    assert body["ok"] is True
    expected = {"x": 0, "y": 680, "width": 480, "height": 360}
    assert body["window_state"] == expected
    assert json.loads(bot.WINDOW_STATE_FILE.read_text(encoding="utf-8")) == expected

    status, _, raw = _post_json(server, "/api/window_state", {"x": "bad"})
    assert status == 400
    assert _json(raw)["ok"] is False
    assert json.loads(bot.WINDOW_STATE_FILE.read_text(encoding="utf-8")) == expected


def test_save_schedules_endpoint_normalises_stores_and_reports_task_sync(server):
    calls = server["calls"]
    status, _, raw = _post_json(server, "/api/save_schedules", {
        "schedules": [
            {"id": "morning", "days": [3, 1, 1, 9], "time": "7:05", "queue": True, "enabled": True},
            {"id": "bad id", "days": [1], "time": "10:00"},
            {"id": "off", "days": [2], "time": "18:00", "enabled": False},
        ],
    })
    assert status == 200
    body = _json(raw)
    expected = [
        {"id": "morning", "days": [1, 3], "time": "07:05", "queue": True, "enabled": True},
        {"id": "off", "days": [2], "time": "18:00", "queue": True, "enabled": False},
    ]
    assert body["ok"] is True
    assert body["schedules"] == expected
    assert body["task_sync"] == {"ok": True, "message": "Scheduled tasks updated."}
    assert calls["task_sync"] == [(expected, [])]
    assert server["store"]["schedules"] == expected
    assert bot.load_profiles_store()["schedules"] == expected

    calls["task_result"] = {"ok": False, "message": "schtasks failed"}
    status, _, raw = _post_json(server, "/api/save_schedules", {"schedules": []})
    assert status == 200
    body = _json(raw)
    assert body["schedules"] == []
    assert body["task_sync"] == {"ok": False, "message": "schtasks failed"}
    assert calls["task_sync"][-1] == ([], expected)
    assert bot.load_profiles_store()["schedules"] == []


def test_save_schedules_endpoint_drops_duplicate_day_and_time_slots(server):
    status, _, raw = _post_json(server, "/api/save_schedules", {
        "schedules": [
            {"id": "mon-wed", "days": [1, 3], "time": "7:05", "enabled": True},
            {"id": "mon-dup", "days": [1], "time": "07:05", "enabled": True},
            {"id": "wed-fri", "days": [3, 5], "time": "07:05", "enabled": True},
            {"id": "mon-later", "days": [1], "time": "08:00", "enabled": True},
            {"id": "tue-same", "days": [2], "time": "07:05", "enabled": True},
        ],
    })
    assert status == 200
    body = _json(raw)
    expected = [
        {"id": "mon-wed", "days": [1, 3], "time": "07:05", "queue": True, "enabled": True},
        {"id": "mon-later", "days": [1], "time": "08:00", "queue": True, "enabled": True},
        {"id": "tue-same", "days": [2], "time": "07:05", "queue": True, "enabled": True},
    ]
    assert body["ok"] is True
    assert body["schedules"] == expected
    assert body["task_sync"] == {"ok": True, "message": "Scheduled tasks updated."}
    assert server["store"]["schedules"] == expected
    assert bot.load_profiles_store()["schedules"] == expected
    assert server["calls"]["task_sync"] == [(expected, [])]


def test_create_shortcut_endpoint_validates_kind_and_reports_result(server):
    calls = server["calls"]
    status, _, raw = _post_json(server, "/api/create_shortcut", {"kind": "desktop", "name": "  Study App  "})
    assert status == 200
    assert _json(raw) == {"ok": True, "kind": "desktop", "message": "Shortcut created."}
    assert calls["shortcuts"] == [("desktop", "Study App")]

    status, _, raw = _post_json(server, "/api/create_shortcut", {"kind": "startmenu", "name": ""})
    assert status == 200
    assert _json(raw)["ok"] is True and _json(raw)["kind"] == "startmenu"
    assert calls["shortcuts"][-1] == ("startmenu", "")

    status, _, raw = _post_json(server, "/api/create_shortcut", {"kind": "taskbar"})
    assert status == 400
    assert _json(raw)["ok"] is False
    assert len(calls["shortcuts"]) == 2

    calls["shortcut_result"] = (False, "PowerShell helper failed")
    status, _, raw = _post_json(server, "/api/create_shortcut", {"kind": "desktop"})
    assert status == 400
    assert _json(raw) == {"ok": False, "error": "PowerShell helper failed"}


def test_launch_resume_queue_uses_saved_progress_only_for_matching_queue(server, monkeypatch):
    port = server["port"]
    monkeypatch.setattr(bot, "resolve_browser", lambda pref: ("edge", "C:/Edge/msedge.exe"))
    monkeypatch.setattr(bot, "find_brave", lambda: "")

    for name, username in (("Alice", "alice123"), ("Bob", "bob456")):
        server["store"]["profiles"][name] = {
            "school": "Test School", "username": username, "password": "secret-" + name,
        }
    server["store"]["queue"] = ["Alice", "Bob"]
    server["store"]["queue_enabled"] = True
    server["store"]["queue_progress"] = bot.normalise_queue_progress({
        "queue": ["Alice", "Bob"], "next_index": 1, "completed": 1,
    })
    bot.save_profiles_store(server["store"])
    bot.save_ai_config({
        "providers": {"gemini": {"key": "AIzaSyTESTKEY_0123456789abcdef", "models": [{"id": "gemini-test", "name": "Test Model"}]}},
        "model_order": [{"provider": "gemini", "model": "gemini-test", "name": "Test Model"}],
    })

    def launch_payload(queue, resume):
        return {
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
            "queue": queue,
            "resume_queue": resume,
        }

    status, _, raw = _request(
        port, "POST", "/api/launch", headers=_auth(server),
        body=json.dumps(launch_payload(["Alice", "Bob"], True)).encode("utf-8"),
    )
    assert status == 200
    body = _json(raw)
    assert body["ok"] is True
    assert body["queue_count"] == 1 and body["queue_start_index"] == 1
    _wait_for_launches(server, 1)
    cfg = server["calls"]["launched"][-1]
    assert cfg["queue_mode"] is True and cfg["queue_start_index"] == 1
    assert [item["profile_name"] for item in cfg["queue"]] == ["Alice", "Bob"]
    assert server["store"]["active_profile"] == "Bob"

    # Progress for a different queue is ignored.
    server["store"]["queue_progress"] = bot.normalise_queue_progress({
        "queue": ["Bob", "Alice"], "next_index": 1, "completed": 1,
    })
    bot.save_profiles_store(server["store"])
    status, _, raw = _request(
        port, "POST", "/api/launch", headers=_auth(server),
        body=json.dumps(launch_payload(["Alice", "Bob"], True)).encode("utf-8"),
    )
    assert status == 200
    body = _json(raw)
    assert body["queue_count"] == 2 and body["queue_start_index"] == 0
    assert server["store"]["active_profile"] == "Alice"
    _wait_for_launches(server, 2)

    # Without resume_queue the queue always starts from the first profile.
    server["store"]["queue_progress"] = bot.normalise_queue_progress({
        "queue": ["Alice", "Bob"], "next_index": 1, "completed": 1,
    })
    bot.save_profiles_store(server["store"])
    status, _, raw = _request(
        port, "POST", "/api/launch", headers=_auth(server),
        body=json.dumps(launch_payload(["Alice", "Bob"], False)).encode("utf-8"),
    )
    assert status == 200
    body = _json(raw)
    assert body["queue_count"] == 2 and body["queue_start_index"] == 0
    _wait_for_launches(server, 3)
    assert server["calls"]["launched"][-1]["queue_start_index"] == 0


def test_save_profile_edit_preserves_hidden_fields_and_validates_input(server):
    port = server["port"]

    def post(payload):
        return _request(
            port, "POST", "/api/save_profile", headers=_auth(server),
            body=json.dumps(payload).encode("utf-8"),
        )

    status, _, raw = post({
        "profile_name": "Alice",
        "school": "Original School",
        "username": "alice1",
        "password": "secret1",
        "delay_sec": 7,
        "model": "gemini:custom",
        "resume": True,
        "track_bookwork": False,
    })
    assert status == 200
    body = _json(raw)
    assert body["ok"] is True
    assert body["active_profile"] == "Alice"
    assert body["queue"] == [] and body["queue_enabled"] is False
    assert body["queue_progress"]["queue"] == []
    assert server["store"]["profiles"]["Alice"]["model"] == "gemini:custom"
    assert server["store"]["track_bookwork"] is False

    # Editing without model/resume/track_bookwork/delay preserves them.
    status, _, raw = post({
        "original_name": "Alice",
        "profile_name": "Alice",
        "school": "Updated School",
        "username": "alice2",
        "password": "secret2",
    })
    assert status == 200
    saved = _json(raw)["profiles"]["Alice"]
    assert saved == {
        "school": "Updated School",
        "username": "alice2",
        "password": "secret2",
        "login_mode": "password",
        "delay_sec": 7,
        "model": "gemini:custom",
        "track_bookwork": False,
        "resume": True,
    }
    assert server["store"]["track_bookwork"] is False
    persisted = bot.load_profiles_store()
    assert persisted["profiles"]["Alice"] == saved
    assert persisted["active_profile"] == "Alice"

    # Explicit delay updates it; omitting delay again preserves it.
    status, _, raw = post({
        "original_name": "Alice",
        "profile_name": "Alice",
        "school": "Updated School",
        "username": "alice2",
        "password": "secret2",
        "delay_sec": "12",
    })
    assert status == 200
    assert _json(raw)["profiles"]["Alice"]["delay_sec"] == 12
    status, _, raw = post({
        "original_name": "Alice",
        "profile_name": "Alice",
        "school": "Updated School",
        "username": "alice2",
        "password": "secret2",
    })
    assert status == 200
    assert _json(raw)["profiles"]["Alice"]["delay_sec"] == 12

    # Unknown original profile is rejected.
    status, _, raw = post({
        "original_name": "Missing",
        "profile_name": "Missing",
        "school": "School",
        "username": "user",
        "password": "pw",
    })
    assert status == 400 and "does not exist" in _json(raw)["error"]

    # Invalid delays are rejected and leave the saved profile untouched.
    for bad_delay in (-1, 61, "abc", 2.5, True, None):
        status, _, raw = post({
            "original_name": "Alice",
            "profile_name": "Alice",
            "school": "Updated School",
            "username": "alice2",
            "password": "secret2",
            "delay_sec": bad_delay,
        })
        assert status == 400, bad_delay
        assert "Answer delay" in _json(raw)["error"]
        assert server["store"]["profiles"]["Alice"]["delay_sec"] == 12

    # Case-insensitive duplicates are rejected for create and rename.
    status, _, raw = post({
        "profile_name": "Bob",
        "school": "Bob School",
        "username": "bob1",
        "password": "bobpass",
    })
    assert status == 200
    assert _json(raw)["profiles"]["Bob"]["delay_sec"] == 2
    for payload in (
        {
            "profile_name": "alice",
            "school": "Dup School",
            "username": "dup",
            "password": "dup",
        },
        {
            "original_name": "Bob",
            "profile_name": "ALICE",
            "school": "Dup School",
            "username": "dup",
            "password": "dup",
        },
    ):
        status, _, raw = post(payload)
        assert status == 400
        assert "already exists" in _json(raw)["error"]
    assert sorted(server["store"]["profiles"]) == ["Alice", "Bob"]

    # Renaming only the profile's own letter case is allowed.
    status, _, raw = post({
        "original_name": "Bob",
        "profile_name": "bob",
        "school": "Bob School",
        "username": "bob1",
        "password": "bobpass",
    })
    assert status == 200
    assert sorted(_json(raw)["profiles"]) == ["Alice", "bob"]


def test_save_profile_rename_updates_active_queue_progress_and_sessions(server):
    port = server["port"]

    def post(path, payload):
        return _request(
            port, "POST", path, headers=_auth(server),
            body=json.dumps(payload).encode("utf-8"),
        )

    for name in ("Alice", "Bob"):
        status, _, raw = post("/api/save_profile", {
            "profile_name": name,
            "school": "Test School",
            "username": name.lower(),
            "password": "secret-" + name,
            "delay_sec": 3,
            "model": "gemini:custom",
        })
        assert status == 200
    status, _, raw = post("/api/save_queue", {"queue": ["Alice", "Bob"], "queue_enabled": True})
    assert status == 200
    server["store"]["active_profile"] = "Alice"
    server["store"]["queue_progress"] = bot.normalise_queue_progress({
        "queue": ["Alice", "Bob"], "next_index": 1, "completed": 1,
        "updated_at": "2026-01-01T00:00:00",
    })
    server["session_store"]["profiles"]["Alice"] = {
        "questions_solved": 5, "last_updated": "2026-01-01T00:00:00",
    }
    bot.save_profiles_store(server["store"])
    bot.save_session_store(server["session_store"])

    status, _, raw = post("/api/save_profile", {
        "original_name": "Alice",
        "profile_name": "Alicia",
        "school": "Renamed School",
        "username": "alicia",
        "password": "secret-Alicia",
        "delay_sec": 8,
    })
    assert status == 200
    body = _json(raw)
    assert list(body["profiles"]) == ["Alicia", "Bob"]
    assert body["active_profile"] == "Alicia"
    assert body["queue"] == ["Alicia", "Bob"]
    assert body["queue_enabled"] is True
    assert body["queue_progress"]["queue"] == ["Alicia", "Bob"]
    assert body["queue_progress"]["next_index"] == 1
    assert "Alice" not in body["sessions"]["profiles"]
    assert body["sessions"]["profiles"]["Alicia"]["questions_solved"] == 5
    assert body["profiles"]["Alicia"]["model"] == "gemini:custom"
    assert body["profiles"]["Alicia"]["delay_sec"] == 8
    persisted = bot.load_profiles_store()
    assert persisted["active_profile"] == "Alicia"
    assert persisted["queue"] == ["Alicia", "Bob"]
    assert persisted["queue_enabled"] is True
    assert persisted["queue_progress"]["queue"] == ["Alicia", "Bob"]
    assert bot.load_session_store()["profiles"]["Alicia"]["questions_solved"] == 5

    # Renaming the inactive queued profile keeps the active profile and order.
    status, _, raw = post("/api/save_profile", {
        "original_name": "Bob",
        "profile_name": "Bobby",
        "school": "Test School",
        "username": "bob",
        "password": "secret-Bob",
    })
    assert status == 200
    body = _json(raw)
    assert list(body["profiles"]) == ["Alicia", "Bobby"]
    assert body["active_profile"] == "Alicia"
    assert body["queue"] == ["Alicia", "Bobby"]
    assert body["queue_enabled"] is True
    assert body["queue_progress"]["queue"] == ["Alicia", "Bobby"]


def test_launch_uses_saved_profile_and_rejects_incomplete_saved_profile(server, monkeypatch):
    port = server["port"]
    monkeypatch.setattr(bot, "resolve_browser", lambda pref: ("edge", "C:/Edge/msedge.exe"))
    monkeypatch.setattr(bot, "find_brave", lambda: "")
    bot.save_ai_config({
        "providers": {"gemini": {"key": "AIzaSyTESTKEY_0123456789abcdef", "models": [{"id": "gemini-test", "name": "Test Model"}]}},
        "model_order": [{"provider": "gemini", "model": "gemini-test", "name": "Test Model"}],
    })

    def post(path, payload):
        return _request(
            port, "POST", path, headers=_auth(server),
            body=json.dumps(payload).encode("utf-8"),
        )

    status, _, raw = post("/api/save_profile", {
        "profile_name": "Alice", "school": "Saved School", "username": "saveduser",
        "password": "savedpass", "delay_sec": 9, "model": "gemini:saved-model",
        "resume": False, "track_bookwork": True,
    })
    assert status == 200

    status, _, raw = post("/api/launch", {
        "profile_name": "Alice",
        "school": "Payload School", "username": "payloaduser", "password": "payloadpass",
        "delay_sec": 42, "model": "gemini:payload-model",
        "resume": True, "track_bookwork": False,
        "queue_mode": False, "queue": [],
    })
    assert status == 200
    assert _json(raw)["ok"] is True
    _wait_for_launches(server, 1)
    cfg = server["calls"]["launched"][-1]
    assert cfg["school"] == "Saved School"
    assert cfg["username"] == "saveduser"
    assert cfg["password"] == "savedpass"
    assert cfg["delay_sec"] == 9
    assert cfg["model"] == "gemini:gemini-test"
    saved = server["store"]["profiles"]["Alice"]
    assert saved["school"] == "Saved School"
    assert saved["username"] == "saveduser"
    assert saved["password"] == "savedpass"
    assert saved["delay_sec"] == 9
    assert saved["model"] == "gemini:saved-model"
    assert saved["resume"] is True and saved["track_bookwork"] is False
    assert server["store"]["track_bookwork"] is False

    # Omitting the session switches leaves the saved values unchanged.
    status, _, raw = post("/api/launch", {
        "profile_name": "Alice", "queue_mode": False, "queue": [],
    })
    assert status == 200
    _wait_for_launches(server, 2)
    saved = server["store"]["profiles"]["Alice"]
    assert saved["resume"] is True and saved["track_bookwork"] is False

    # Even a complete launch payload cannot rescue an incomplete saved profile.
    launches_before = len(server["calls"]["launched"])
    server["store"]["profiles"]["Alice"]["school"] = ""
    bot.save_profiles_store(server["store"])
    status, _, raw = post("/api/launch", {
        "profile_name": "Alice", "school": "Payload School", "username": "payloaduser",
        "password": "payloadpass", "delay_sec": 2, "model": "gemini:gemini-test",
    })
    assert status == 400
    assert "Complete the profile before launching" in _json(raw)["error"]
    assert len(server["calls"]["launched"]) == launches_before


def test_changelog_is_silent_on_first_install_and_writes_marker(app_env):
    marker = bot.RUNTIME_DIR / bot.CHANGELOG_MARKER_NAME
    assert not marker.exists()

    state = bot.prepare_changelog_state()
    assert state["show"] is False
    assert state["seen"] is True
    assert state["notes"] == []
    assert state["title"] == ""
    assert marker.read_text(encoding="utf-8").strip() == bot.APP_VERSION

    snapshot = bot._changelog_snapshot(state)
    assert snapshot["show"] is False
    assert snapshot["notes"] == []


def test_changelog_shows_after_version_change_and_marks_seen(app_env):
    marker = bot.RUNTIME_DIR / bot.CHANGELOG_MARKER_NAME
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("1.2.6\n", encoding="utf-8")

    state = bot.prepare_changelog_state()
    assert state["show"] is True
    assert state["seen"] is False
    assert state["previous_version"] == "1.2.6"
    assert state["version"] == bot.APP_VERSION
    assert f"v{bot.APP_VERSION}" in state["title"]
    assert state["notes"] == bot.CHANGELOG_NOTES[bot.APP_VERSION]

    hidden = bot.mark_changelog_seen(state)
    assert hidden["show"] is False
    assert hidden["seen"] is True
    assert hidden["notes"] == []
    assert hidden["title"] == ""
    assert marker.read_text(encoding="utf-8").strip() == bot.APP_VERSION
    assert bot.prepare_changelog_state()["show"] is False


def test_changelog_falls_back_to_generic_notes_for_unknown_version(app_env, monkeypatch):
    monkeypatch.setattr(bot, "APP_VERSION", "9.9.9")
    marker = bot.RUNTIME_DIR / bot.CHANGELOG_MARKER_NAME
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("1.2.7\n", encoding="utf-8")

    state = bot.prepare_changelog_state()
    assert state["show"] is True
    assert state["previous_version"] == "1.2.7"
    assert state["notes"] == ["Bug fixes and improvements."]


def test_changelog_api_state_and_seen_endpoint(app_env):
    marker = bot.RUNTIME_DIR / bot.CHANGELOG_MARKER_NAME
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text("1.2.6\n", encoding="utf-8")
    changelog_state = bot.prepare_changelog_state()
    assert changelog_state["show"] is True

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        changelog_state=changelog_state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    probe = {"port": port, "origin": f"http://127.0.0.1:{port}"}
    try:
        status, _, raw = _request(port, "GET", "/api/state", headers={"X-App-Token": TOKEN})
        assert status == 200
        state_payload = _json(raw)
        snapshot = state_payload["changelog"]
        assert snapshot["show"] is True
        assert snapshot["notes"] == bot.CHANGELOG_NOTES[bot.APP_VERSION]
        history = state_payload["changelog_history"]
        assert history[0]["version"] == bot.APP_VERSION
        assert [item["version"] for item in history[:4]] == [bot.APP_VERSION, "1.7.0", "1.6.3", "1.6.2"]

        # The endpoint requires the app token like every other POST.
        status, _, _ = _request(port, "POST", "/api/changelog/seen", body=b"{}")
        assert status == 403

        status, _, raw = _post_json(probe, "/api/changelog/seen", {})
        assert status == 200
        payload = _json(raw)
        assert payload["ok"] is True
        assert payload["changelog"]["show"] is False
        assert payload["changelog"]["seen"] is True
        assert marker.read_text(encoding="utf-8").strip() == bot.APP_VERSION

        status, _, raw = _request(port, "GET", "/api/state", headers={"X-App-Token": TOKEN})
        assert status == 200
        assert _json(raw)["changelog"]["show"] is False
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_update_progress_without_content_length_reports_downloaded_mb_and_finishing(app_env):
    state = bot._empty_update_state()
    state["applying"] = True
    state["latest_version"] = "0.10.0"
    progress = bot._record_update_progress(state)
    progress("downloading", 0, 0)
    assert state["message"] == "Downloading TurboSparx v0.10.0..."
    assert state["progress_percent"] == 0
    progress("downloading", 2 * 1048576 + 512 * 1024, 0)
    assert state["message"] == "Downloading TurboSparx v0.10.0... 2.5 MB"
    assert state["downloaded_bytes"] == 2621440 and state["total_bytes"] == 0
    progress("downloading", 25, 100)
    assert state["message"] == "Downloading TurboSparx v0.10.0... 25%"
    progress("downloading", 100, 100)
    assert state["message"] == "Finishing TurboSparx v0.10.0..."
    assert state["progress_percent"] == 100


def test_v138_ai_config_keeps_fallback_order_and_gemini_plan(app_env):
    ai = {
        "providers": {"gemini": {"key": "", "models": [
            {"id": "gemini-3.8-flash", "name": "3.8 Flash"},
            {"id": "gemini-3.6-flash", "name": "3.6 Flash"},
            {"id": "gemini-2.5-flash-lite", "name": "2.5 Flash Lite"},
            {"id": "gemini-4-argon", "name": "4 Argon"},
        ]}},
        "model_order": [
            {"provider": "gemini", "model": "gemini-2.5-flash-lite", "name": "2.5 Flash Lite"},
            {"provider": "gemini", "model": "gemini-4-argon", "name": "4 Argon"},
            {"provider": "gemini", "model": "gemini-3.8-flash", "name": "3.8 Flash"},
        ],
        "gemini_plan": "paid",
        "smart_save": True,
        "layout": "corner",
    }
    saved = bot.save_ai_config(ai)
    expected = ["gemini-2.5-flash-lite", "gemini-4-argon", "gemini-3.8-flash"]
    assert [m["model"] for m in saved["model_order"]] == expected
    assert saved["gemini_plan"] == "paid"
    loaded = bot.load_ai_config()
    assert [m["model"] for m in loaded["model_order"]] == expected
    assert loaded["gemini_plan"] == "paid"
    assert bot.public_ai_config(loaded)["gemini_plan"] == "paid"
    merged = bot.merge_discovered_models(loaded, "gemini", [
        {"id": "gemini-3.8-flash", "name": "3.8 Flash"},
        {"id": "gemini-3.6-flash", "name": "3.6 Flash"},
        {"id": "gemini-2.5-flash-lite", "name": "2.5 Flash Lite"},
        {"id": "gemini-4-argon", "name": "4 Argon"},
        {"id": "gemini-9.0-pro", "name": "9 Pro"},
    ])
    order = [m["model"] for m in merged["model_order"] if m["provider"] == "gemini"]
    assert order[:3] == expected
    assert "gemini-3.6-flash" in order and "gemini-9.0-pro" in order
    assert bot.normalise_gemini_plan(None) == "free"
    assert bot.normalise_gemini_plan("paid") == "paid"
    assert bot.normalise_gemini_plan(" FREE ") == "free"


def test_check_update_endpoint_enforces_cooldown(app_env):
    state = bot._empty_update_state()
    calls = {"checks": 0}

    def checker():
        calls["checks"] += 1
        return bot.check_for_update("0.9.0", release={"version": "0.10.0"})

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_checker=checker,
        update_applier=lambda item: (True, ""),
        update_state=state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN})
        assert status == 200
        first = _json(raw)
        assert first["ok"] is True and first["available"] is True
        assert calls["checks"] == 1
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN})
        assert status == 200
        second = _json(raw)
        assert second["ok"] is True and second["status"] == "cooldown"
        assert second["available"] is False and second["release"] is None
        assert bot.UPDATE_CHECK_RETRY_SECONDS < second["retry_after_seconds"] <= bot.UPDATE_CHECK_COOLDOWN_SECONDS
        assert calls["checks"] == 1
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_check_for_update_fast_avoids_api_when_up_to_date(monkeypatch):
    monkeypatch.setattr(bot, "fetch_latest_stable_version", lambda: "1.4.7")

    def no_api(*args, **kwargs):
        raise AssertionError("GitHub API should not be called when up to date")

    monkeypatch.setattr(bot, "fetch_latest_stable_release", no_api)
    result = bot.check_for_update_fast("1.4.7")
    assert result["ok"] is True and result["available"] is False
    assert result["status"] == "up_to_date"

    monkeypatch.setattr(bot, "fetch_latest_stable_version", lambda: "9.9.9")
    monkeypatch.setattr(bot, "fetch_latest_stable_release",
                        lambda *args, **kwargs: {"version": "9.9.9"})
    result = bot.check_for_update_fast("1.4.7")
    assert result["ok"] is True and result["available"] is True
    assert result["release"] == {"version": "9.9.9"}


def test_check_update_failed_check_uses_short_retry_cooldown(app_env):
    state = bot._empty_update_state()
    calls = {"checks": 0}

    def checker():
        calls["checks"] += 1
        return {"ok": False, "status": "error", "current_version": bot.APP_VERSION,
                "latest_version": "", "available": False, "release": None,
                "message": "Could not check GitHub releases: offline"}

    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
        update_checker=checker,
        update_state=state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN})
        assert status == 200
        first = _json(raw)
        assert first["ok"] is False and first["status"] == "error"
        assert calls["checks"] == 1
        status, _, raw = _request(port, "GET", "/api/check_update", headers={"X-App-Token": TOKEN})
        assert status == 200
        second = _json(raw)
        assert second["ok"] is True and second["status"] == "cooldown"
        assert 1 <= second["retry_after_seconds"] <= bot.UPDATE_CHECK_RETRY_SECONDS
        assert second["retry_after_seconds"] < bot.UPDATE_CHECK_COOLDOWN_SECONDS
        assert calls["checks"] == 1
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def test_v141_save_ai_config_persists_gemini_plan_and_clears_legacy_key(server, app_env):
    status, _, raw = _post_json(server, "/api/save_ai_config", {
        "provider": "gemini",
        "api_key": "AIzaSyNEWKEY_0123456789abcdef",
        "gemini_plan": "paid",
    })
    assert status == 200
    first = _json(raw)
    assert first["ok"] is True
    assert first["ai_config"]["gemini_plan"] == "paid"
    assert first["ai_config"]["providers"]["gemini"]["has_key"] is True
    assert bot.load_ai_config()["gemini_plan"] == "paid"
    assert bot.load_api_key() == "AIzaSyNEWKEY_0123456789abcdef"

    # Seed a model catalogue, then clear the Gemini key. The old legacy
    # apikey.enc fallback must not bring the cleared key back.
    bot.save_ai_config({
        "providers": {"gemini": {"key": "AIzaSyNEWKEY_0123456789abcdef",
                                   "models": [{"id": "gemini-3.8-flash", "name": "Gemini 3.8 Flash"}]}},
        "model_order": [{"provider": "gemini", "model": "gemini-3.8-flash", "name": "Gemini 3.8 Flash"}],
        "gemini_plan": "paid",
    })
    assert bot.API_KEY_ENC_FILE.exists()
    status, _, raw = _post_json(server, "/api/save_ai_config", {
        "provider": "gemini",
        "clear_key": True,
    })
    assert status == 200
    cleared = _json(raw)
    assert cleared["ok"] is True
    assert cleared["ai_config"]["providers"]["gemini"]["has_key"] is False
    assert cleared["ai_config"]["providers"]["gemini"]["models"] == []
    assert cleared["ai_config"]["model_order"] == []
    assert cleared["ai_config"]["gemini_plan"] == "paid"
    loaded = bot.load_ai_config()
    assert loaded["providers"]["gemini"]["key"] == ""
    assert loaded["providers"]["gemini"]["models"] == []
    assert loaded["model_order"] == []
    assert loaded["gemini_plan"] == "paid"
    assert bot.load_api_key() == ""
    assert not bot.API_KEY_ENC_FILE.exists()

    status, _, raw = _post_json(server, "/api/save_ai_config", {
        "provider": "gemini",
        "gemini_plan": "free",
    })
    assert status == 200
    assert _json(raw)["ai_config"]["gemini_plan"] == "free"
    assert bot.load_ai_config()["gemini_plan"] == "free"


def test_v141_save_profile_keeps_password_spaces(server):
    password = " pass with spaces "
    status, _, raw = _post_json(server, "/api/save_profile", {
        "profile_name": "Space User",
        "school": "Test School",
        "username": "space.user",
        "password": password,
        "delay_sec": 2,
        "model": "gemini:gemini-3.8-flash",
    })
    assert status == 200 and _json(raw)["ok"] is True
    saved = bot.load_profiles_store()["profiles"]["Space User"]
    assert saved["password"] == password


def test_v142_microsoft_login_mode_profile_save_launch_and_queue(server):
    port = server["port"]
    bot.save_ai_config({
        "providers": {"gemini": {"key": "test-key", "models": [{"id": "gemini-test"}]}},
        "model_order": [{"provider": "gemini", "model": "gemini-test"}],
    })

    def post(path, payload):
        return _request(
            port, "POST", path, headers=_auth(server),
            body=json.dumps(payload).encode("utf-8"),
        )

    # Password mode still requires username and password.
    status, _, raw = post("/api/save_profile", {
        "profile_name": "NoCreds",
        "school": "Northgate",
        "login_mode": "password",
    })
    assert status == 400
    assert "Sparx username" in _json(raw)["error"]
    assert "Sparx password" in _json(raw)["error"]

    # Microsoft mode saves without Sparx username or password.
    status, _, raw = post("/api/save_profile", {
        "profile_name": "MS Pupil",
        "school": "Northgate High School",
        "username": "",
        "password": "",
        "login_mode": "microsoft",
        "delay_sec": 3,
    })
    assert status == 200
    saved = _json(raw)["profiles"]["MS Pupil"]
    assert saved["login_mode"] == "microsoft"
    assert saved["username"] == "" and saved["password"] == ""
    assert bot.profile_missing_login_fields(saved) == []

    # A password profile with full details plus a Microsoft profile can queue together.
    status, _, raw = post("/api/save_profile", {
        "profile_name": "Password Pupil",
        "school": "Northgate High School",
        "username": "pupil01",
        "password": "secret",
        "login_mode": "password",
    })
    assert status == 200
    assert bot.profile_missing_login_fields(server["store"]["profiles"]["Password Pupil"]) == []
    assert bot.normalise_login_mode("Microsoft") == "microsoft"
    assert bot.normalise_login_mode("") == "password"

    # Single Microsoft launch succeeds with no username or password.
    status, _, raw = post("/api/launch", {
        "profile_name": "MS Pupil", "queue_mode": False, "queue": [],
    })
    assert status == 200
    _wait_for_launches(server, 1)
    cfg = server["calls"]["launched"][-1]
    assert cfg["login_mode"] == "microsoft"
    assert cfg["username"] == "" and cfg["password"] == ""

    # Queue launch accepts mixed login modes and keeps each profile's mode.
    status, _, raw = post("/api/launch", {
        "profile_name": "Password Pupil",
        "queue_mode": True,
        "queue": ["MS Pupil", "Password Pupil"],
    })
    assert status == 200
    assert _json(raw)["queue_count"] == 2
    _wait_for_launches(server, 2)
    qcfg = server["calls"]["launched"][-1]
    assert [item["profile_name"] for item in qcfg["queue"]] == ["MS Pupil", "Password Pupil"]
    assert [item["login_mode"] for item in qcfg["queue"]] == ["microsoft", "password"]

    # Switching a saved profile back to password mode requires both credentials.
    status, _, raw = post("/api/save_profile", {
        "original_name": "MS Pupil",
        "profile_name": "MS Pupil",
        "school": "Northgate High School",
        "login_mode": "password",
        "username": "",
        "password": "",
    })
    assert status == 400
    assert "Sparx username" in _json(raw)["error"] and "Sparx password" in _json(raw)["error"]
    assert server["store"]["profiles"]["MS Pupil"]["login_mode"] == "microsoft"

    # And switching it to password with credentials works.
    status, _, raw = post("/api/save_profile", {
        "original_name": "MS Pupil",
        "profile_name": "MS Pupil",
        "school": "Northgate High School",
        "login_mode": "password",
        "username": "ms.pupil",
        "password": "secret",
    })
    assert status == 200
    switched = _json(raw)["profiles"]["MS Pupil"]
    assert switched["login_mode"] == "password"
    assert switched["username"] == "ms.pupil"


# ── v1.5.0 feature endpoints ────────────────────────────────────────────────


def test_v150_currency_and_task_picker_roundtrip(server):
    port = server["port"]
    status, _, raw = _request(
        port, "POST", "/api/save_settings", headers=_auth(server),
        body=json.dumps({"currency": "GBP", "currency_rate": 0.77}).encode("utf-8"),
    )
    assert status == 200
    body = _json(raw)
    assert body["usage"]["currency"] == "GBP"
    assert body["usage"]["currency_rate"] == pytest.approx(0.77)
    status, _, raw = _request(port, "GET", "/api/state", headers=_auth(server))
    assert _json(raw)["usage"]["currency"] == "GBP"

    status, _, raw = _request(
        port, "POST", "/api/save_settings", headers=_auth(server),
        body=json.dumps({"currency": "EUR", "currency_rate": 0}).encode("utf-8"),
    )
    assert status == 400

    picker = [
        {"id": "flashcards", "label": "Flashcards", "enabled": False},
        {"id": "times_tables", "label": "Times tables", "enabled": True},
        {"id": "homework", "label": "Homework", "enabled": True},
    ]
    status, _, raw = _request(
        port, "POST", "/api/save_task_picker", headers=_auth(server),
        body=json.dumps({"task_picker": picker}).encode("utf-8"),
    )
    assert status == 200
    saved = _json(raw)["task_picker"]
    assert [item["id"] for item in saved[:3]] == ["flashcards", "times_tables", "homework"]
    assert saved[0]["enabled"] is False
    assert "revision" in [item["id"] for item in saved]
    status, _, raw = _request(port, "GET", "/api/state", headers=_auth(server))
    assert _json(raw)["task_picker"] == saved
    assert bot.load_profiles_store()["task_picker"] == saved


def test_v150_profile_overrides_schools_launch_and_pending_retry(server, monkeypatch):
    port = server["port"]
    bot.save_ai_config({
        "providers": {
            "gemini": {"key": "AIzaSyTESTKEY_0123456789abcdef", "models": [{"id": "g1", "name": "G1"}]},
            "openai": {"key": "sk-test", "models": [{"id": "o1", "name": "O1"}]},
        },
        "model_order": [
            {"provider": "gemini", "model": "g1", "name": "G1"},
            {"provider": "openai", "model": "o1", "name": "O1"},
        ],
        "layout": "corner",
        "study_mode": False,
    })
    status, _, raw = _request(
        port, "POST", "/api/save_profile", headers=_auth(server),
        body=json.dumps({
            "profile_name": "Multi",
            "school": "Alpha School",
            "schools": ["Alpha School", "Beta School"],
            "username": "multi1",
            "password": "secret",
            "delay_sec": 4,
            "overrides": {
                "provider": "openai",
                "model_order": [{"provider": "openai", "model": "o1", "name": "O1"}],
                "delay_sec": 9,
                "hud_layout": "side-left",
                "browser": "chrome",
                "study_mode": True,
            },
        }).encode("utf-8"),
    )
    assert status == 200
    saved = _json(raw)["profiles"]["Multi"]
    assert saved["schools"] == ["Alpha School", "Beta School"]
    assert saved["overrides"]["hud_layout"] == "side-left"
    assert saved["overrides"]["study_mode"] is True

    seen_prefs = []
    monkeypatch.setattr(bot, "resolve_browser", lambda pref: (seen_prefs.append(pref) or (pref, "C:/browser.exe")))
    status, _, raw = _request(
        port, "POST", "/api/launch", headers=_auth(server),
        body=json.dumps({"profile_name": "Multi", "school": "Beta School", "queue_mode": False}).encode("utf-8"),
    )
    assert status == 200, raw
    _wait_for_launches(server, 1)
    cfg = server["calls"]["launched"][-1]
    assert cfg["school"] == "Beta School"
    assert cfg["delay_sec"] == 9
    assert cfg["layout"] == "side-left"
    assert cfg["study_mode"] is True
    assert cfg["browser_id"] == "chrome"
    assert [m["model"] for m in cfg["model_order"]] == ["o1"]
    assert "chrome" in seen_prefs
    assert [m["model"] for m in bot.load_ai_config()["model_order"]] == ["g1", "o1"]

    # History Retry with... queues one model for the next run only.
    status, _, raw = _request(
        port, "POST", "/api/retry_question", headers=_auth(server),
        body=json.dumps({"model": "gemini:g1", "profile": "Multi", "code": "Q7"}).encode("utf-8"),
    )
    assert status == 200
    assert _json(raw)["pending_retry"]["model"] == "gemini:g1"
    assert bot.load_profiles_store()["pending_retry"]["model"] == "gemini:g1"
    status, _, raw = _request(
        port, "POST", "/api/retry_question", headers=_auth(server),
        body=json.dumps({"model": "bad-model", "profile": "Multi"}).encode("utf-8"),
    )
    assert status == 400

    status, _, raw = _request(
        port, "POST", "/api/launch", headers=_auth(server),
        body=json.dumps({"profile_name": "Multi", "school": "Alpha School", "queue_mode": False}).encode("utf-8"),
    )
    assert status == 200, raw
    _wait_for_launches(server, 2)
    cfg = server["calls"]["launched"][-1]
    assert cfg["retry_model"] == "gemini:g1"
    assert cfg["retry_code"] == "Q7"
    assert cfg["school"] == "Alpha School"
    assert [m["model"] for m in cfg["model_order"]] == ["o1"]
    assert server["store"].get("pending_retry") is None
    assert [m["model"] for m in bot.load_ai_config()["model_order"]] == ["g1", "o1"]


def test_v150_undo_restores_deleted_profile_and_reset_usage(server):
    port = server["port"]
    status, _, raw = _request(
        port, "POST", "/api/save_profile", headers=_auth(server),
        body=json.dumps({
            "profile_name": "Alice",
            "school": "Test School",
            "username": "alice1",
            "password": "secret1",
            "delay_sec": 3,
            "track_bookwork": True,
        }).encode("utf-8"),
    )
    assert status == 200
    status, _, raw = _request(
        port, "POST", "/api/delete_profile", headers=_auth(server),
        body=json.dumps({"name": "Alice"}).encode("utf-8"),
    )
    assert status == 200
    body = _json(raw)
    assert "Alice" not in body["profiles"]
    token = body["undo"]["token"]
    assert body["undo"]["seconds"] == 5
    status, _, raw = _request(
        port, "POST", "/api/undo", headers=_auth(server),
        body=json.dumps({"token": token}).encode("utf-8"),
    )
    assert status == 200
    restored = _json(raw)
    assert restored["kind"] == "profile-delete"
    assert restored["profiles"]["Alice"]["username"] == "alice1"
    assert server["store"]["profiles"]["Alice"]["school"] == "Test School"
    # Reusing the same token after it was consumed fails cleanly.
    status, _, raw = _request(
        port, "POST", "/api/undo", headers=_auth(server),
        body=json.dumps({"token": token}).encode("utf-8"),
    )
    assert status == 400

    usage = bot.load_usage_store()
    usage["last_session"]["total_tokens"] = 1234
    usage["lifetime"]["total_tokens"] = 1234
    bot.save_usage_store(usage)
    status, _, raw = _request(
        port, "POST", "/api/reset_usage", headers=_auth(server),
        body=json.dumps({"scope": "all"}).encode("utf-8"),
    )
    assert status == 200
    body = _json(raw)
    assert body["usage"]["lifetime"]["total_tokens"] == 0
    token = body["undo"]["token"]
    status, _, raw = _request(
        port, "POST", "/api/undo", headers=_auth(server),
        body=json.dumps({"token": token}).encode("utf-8"),
    )
    assert status == 200
    assert _json(raw)["usage"]["lifetime"]["total_tokens"] == 1234
    assert bot.load_usage_store()["lifetime"]["total_tokens"] == 1234


def test_open_home_endpoint_uses_preferred_browser_and_reports_errors(server, monkeypatch):
    seen = []

    def fake_open(preference):
        seen.append(preference)
        return {
            "ok": True,
            "browser": preference,
            "browser_id": preference,
            "url": bot.HOME_PAGE_URL,
            "new_tab": True,
            "new_window": False,
            "message": "Opened.",
        }

    monkeypatch.setattr(bot, "open_home_in_preferred_browser", fake_open)
    status, _, raw = _request(
        server["port"], "POST", "/api/open_home", headers=_auth(server), body=b"{}",
    )
    assert status == 200
    body = _json(raw)
    assert body["ok"] is True
    assert body["url"] == "https://x3studios.github.io/home/"
    assert seen == ["auto"]

    # The endpoint always uses the saved preferred browser.
    server["store"]["preferred_browser"] = "chrome"
    bot.save_profiles_store(server["store"])
    status, _, raw = _request(
        server["port"], "POST", "/api/open_home", headers=_auth(server), body=b"{}",
    )
    assert status == 200
    assert _json(raw)["browser"] == "chrome"
    assert seen == ["auto", "chrome"]

    # Requests without the app token are rejected.
    status, _, _ = _request(server["port"], "POST", "/api/open_home", body=b"{}")
    assert status == 403

    monkeypatch.setattr(
        bot, "open_home_in_preferred_browser",
        lambda pref: {"ok": False, "error": "No browser found."},
    )
    status, _, raw = _request(
        server["port"], "POST", "/api/open_home", headers=_auth(server), body=b"{}",
    )
    assert status == 400
    assert _json(raw) == {
        "ok": False,
        "error": "No browser found.",
        "browser": "",
        "url": "https://x3studios.github.io/home/",
    }

    def boom(pref):
        raise RuntimeError("browser launch exploded")

    monkeypatch.setattr(bot, "open_home_in_preferred_browser", boom)
    status, _, raw = _request(
        server["port"], "POST", "/api/open_home", headers=_auth(server), body=b"{}",
    )
    assert status == 400
    assert _json(raw)["error"] == "browser launch exploded"
