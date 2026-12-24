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
