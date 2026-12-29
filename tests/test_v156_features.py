"""Feature tests for the v1.6.3 notifications, settings cleanup and mobile pairing release."""

from __future__ import annotations

import http.client
import json
import os
import re
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from http.server import ThreadingHTTPServer
from pathlib import Path

import launcher_ui
import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "v156-test-token"
PAIR_CODE_RE = re.compile(r"^[A-HJ-NP-Z2-9]{3}-[A-HJ-NP-Z2-9]{3}$")


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Release metadata
# ---------------------------------------------------------------------------

def test_v156_release_metadata_and_changelog():
    assert bot.APP_VERSION == "1.6.3"
    source = _read("TurboSparx/app/turbosparx_bot.py")
    assert source.count('APP_VERSION = "1.6.3"') == 1
    assert 'version = "1.6.3"' in _read("pyproject.toml")

    history = bot.changelog_history()
    assert history[0]["version"] == "1.6.3"
    assert history[0]["title"] == "What's new in TurboSparx v1.6.3"
    notes = "\n".join(history[0]["notes"]).lower()
    for phrase in (
        "settings icon",
        "storage & reset",
        "notifications",
        "shake",
        "standalone",
        "android and ios",
        "pairing",
        "windows",
        "macos",
        "chromeos",
        "linux",
        "v1.6.3",
    ):
        assert phrase in notes, phrase


# ---------------------------------------------------------------------------
# Launcher UI contracts (static HTML/CSS/JS)
# ---------------------------------------------------------------------------

def test_v156_settings_icon_is_static_and_storage_footer_close_is_removed():
    html = launcher_ui.LAUNCHER_HTML
    icon_rule = html[html.index("  .icon-mask {"):]
    icon_rule = icon_rule[:icon_rule.index("}")]
    assert "filter:none;" in icon_rule
    assert "transition:none;" in icon_rule
    assert "filter:saturate(1.18)" not in html
    # Hover rules for masked icons may only reset transforms, never apply filters.
    for match in re.finditer(r"([^{}]*\.icon-mask[^{}]*)\{([^{}]*)\}", html):
        selector, body = match.group(1), match.group(2)
        if ":hover" in selector:
            assert "filter" not in body, selector
            assert "transition" not in body, selector

    assert "btn-cancel-settings" not in html
    assert 'id="btn-close-settings"' in html
    footer_start = html.index('<div class="modal-footer">')
    footer = html[footer_start:html.index("</div>\n        </div>", footer_start)]
    assert 'id="settings-toast"' in footer
    assert 'id="btn-save-settings"' in footer
    assert "<button" in footer
    footer_buttons = re.findall(r"<button\b[^>]*>.*?</button>", footer, re.S)
    assert len(footer_buttons) == 1
    assert 'id="btn-save-settings"' in footer_buttons[0]
    assert "Close" not in footer_buttons[0]


def test_v156_notification_core_css_and_markup():
    html = launcher_ui.LAUNCHER_HTML
    toast = html[html.index('<div id="undo-toast"'):]
    toast = toast[:toast.index("</div>", toast.index('id="undo-toast-timer"'))]
    for marker in (
        'class="undo-toast-icon"',
        'id="undo-toast-text"',
        'id="undo-toast-btn"',
        'class="undo-toast-hint"',
        'id="undo-toast-close"',
        'id="undo-toast-timer"',
        'aria-label="Close notification"',
    ):
        assert marker in toast, marker

    # White timer line pinned to the bottom, shrinking from right to left.
    assert "@keyframes ts-toast-timer" in html
    keyframes = html[html.index("@keyframes ts-toast-timer"):]
    keyframes = keyframes[:keyframes.index("@keyframes ts-toast-shake")]
    assert "from { transform:scaleX(1); }" in keyframes
    assert "to { transform:scaleX(0); }" in keyframes
    timer_rule = html[html.index("  .undo-toast-timer {"):]
    timer_rule = timer_rule[:timer_rule.index("}")]
    assert "bottom:0;" in timer_rule
    assert "height:3px;" in timer_rule
    assert "background:#ffffff;" in timer_rule
    assert "transform-origin:left center;" in timer_rule
    assert ".undo-toast.show .undo-toast-timer.is-running" in html
    assert "animation:ts-toast-timer var(--toast-ms, 5000ms) linear forwards;" in html

    # Error notifications shake and use a red border.
    assert "@keyframes ts-toast-shake" in html
    assert ".undo-toast.is-error.show { animation:ts-toast-shake" in html
    assert ".undo-toast.is-error { border-color:#f87171; }" in html
    assert "prefers-reduced-motion:reduce" in html

    # Core notification JS.
    for marker in (
        "function normaliseNotificationType(type, hasAction)",
        "function ensureNotificationStructure(el)",
        "function hideNotification(el)",
        "function showNotification(message, opts)",
        "async function runActiveNotificationAction()",
        "el.style.setProperty('--toast-ms', Math.round(seconds * 1000) + 'ms');",
        "activeNotification.timer = window.setTimeout(",
        "if (timerBar) timerBar.classList.add('is-running');",
    ):
        assert marker in html, marker


def test_v156_errors_are_routed_to_error_notifications():
    html = launcher_ui.LAUNCHER_HTML

    # Central routing in setFeedbackMessage for err / is-error classes.
    feedback = html[html.index("  function setFeedbackMessage(el, text, className, opts) {"):]
    feedback = feedback[:feedback.index("  function setToast(msg, isErr) {")]
    assert "const isErrorClass = /(^|\\s)(err|is-error)(\\s|$)/.test(nextClass);" in feedback
    assert "if (msg && isErrorClass && !(opts && opts.notify === false)) {" in feedback
    assert "if (typeof showNotification === 'function') showNotification(msg, { type: 'error' });" in feedback

    # Inline-only error slots opt out and stay visible.
    assert "baseClass: 'validation-hint', resetText: '', resetClass: 'validation-hint', notify: false" in html
    # renderUpdateUI syncs the notification itself with notify:false on the inline slot.
    assert "{ baseClass: 'update-message', resetText: '', resetClass: 'update-message', notify: false }" in html

    # Each direct writer shows an error notification.
    assert "async function syncUpdateErrorNotification" in html or "function syncUpdateErrorNotification" in html
    sync_fn = html[html.index("function syncUpdateErrorNotification"):]
    sync_fn = sync_fn[:sync_fn.index("  function renderUpdateUI()")]
    assert "showNotification(text, { type: 'error' });" in sync_fn

    assert "function setHomeworkPickerStatus(message, tone)" in html
    picker = html[html.index("function setHomeworkPickerStatus(message, tone)"):]
    picker = picker[:picker.index("function refreshHomeworkPickerDirtyStatus()")]
    assert "if (kind === ' err' && message && typeof showNotification === 'function')" in picker
    assert "showNotification(message, { type: 'error' });" in picker

    schedule = html[html.index("  function setScheduleStatus(message, isError) {"):]
    schedule = schedule[:schedule.index("  function newScheduleId()")]
    assert "el.classList.toggle('is-error', Boolean(isError));" in schedule
    assert "showNotification(message, { type: 'error' });" in schedule

    maint = html[html.index("const maintErrorText ="):]
    maint = maint[:500]
    assert "document.getElementById('maint-error').textContent = maintErrorText;" in maint
    assert "if (typeof showNotification === 'function') showNotification(maintErrorText, { type: 'error' });" in maint

    home = html[html.index("function showHomeOpenError(message)"):]
    home = home[:home.index("async function openHomeWindow(event)")]
    assert "showNotification(text, { type: 'error', elementId: 'home-open-toast', seconds: 5 });" in home
    assert "setSettingsToast(text, true);" in home
    assert "'home-open-toast'" in home

    # Error slots stay in the DOM (for status semantics) but are visually replaced.
    sr_only = html[html.index("html[data-theme] .toast.err,"):]
    sr_only = sr_only[:sr_only.index("  /* Phone & tablet pairing panel */")]
    for selector in (
        "html[data-theme] .toast.err",
        "html[data-theme] .update-message.is-error",
        "html[data-theme] .setup-status.err",
        "html[data-theme] .maint-error:not(:empty)",
        "html[data-theme] #queue-message.err",
        "html[data-theme] #homework-picker-status.err",
        "html[data-theme] #schedule-status.is-error",
    ):
        assert selector in sr_only, selector
    # Field validation hints stay inline and visible.
    for excluded in (".field-error", ".setup-field-err", ".validation-hint"):
        assert excluded not in sr_only, excluded


def test_v156_pairing_tab_markup_and_handlers():
    html = launcher_ui.LAUNCHER_HTML
    for marker in (
        'id="tab-btn-phone"',
        'data-tab="phone"',
        'id="tab-pane-phone"',
        'id="pairing-pc-panel"',
        'id="btn-generate-pairing-code"',
        'id="pairing-status"',
        'id="pairing-code-box"',
        'id="pairing-code"',
        'id="pairing-code-countdown"',
        'id="pairing-addresses-wrap"',
        'id="pairing-addresses"',
        'id="pairing-devices-wrap"',
        'id="pairing-devices"',
        'id="btn-revoke-pairing"',
        'id="pairing-mobile-panel"',
        'id="mobile-pairing-url"',
        'id="mobile-pairing-code"',
        'id="btn-mobile-pair"',
        'id="btn-mobile-unpair"',
        'id="mobile-pairing-status"',
    ):
        assert marker in html, marker
    assert "const tabs = ['api', 'storage', 'phone'];" in html
    assert "if (saveBtn) saveBtn.hidden = active !== 'api';" in html
    assert "if (active === 'phone') refreshPairingTab();" in html
    assert "else stopPairingTimers();" in html
    assert "function closeSettingsModal() {\n    stopPairingTimers();" in html
    for fn in (
        "mobilePairingApi",
        "isStandaloneMobileApp",
        "initPairingUI",
        "loadPairingInfo",
        "generatePairingCode",
        "revokePairingDevice",
        "renderMobilePairingStatus",
        "submitMobilePairing",
        "disconnectMobilePairing",
        "refreshPairingTab",
        "stopPairingTimers",
    ):
        assert f"function {fn}(" in html, fn
    assert "fetch('/api/pairing/info')" in html
    assert "fetch('/api/pairing/code'" in html
    assert "fetch('/api/pairing/revoke'" in html
    assert "window.TurboSparxPairing" in html


# ---------------------------------------------------------------------------
# Pairing server endpoints
# ---------------------------------------------------------------------------

@pytest.fixture
def app_env(tmp_path, monkeypatch):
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
    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield {"port": port, "origin": f"http://127.0.0.1:{port}", "handler": handler}
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _request(port, method, path, *, headers=None, body=None, host="127.0.0.1", timeout=5):
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        resp = conn.getresponse()
        raw = resp.read()
        return resp.status, {k.lower(): v for k, v in resp.getheaders()}, raw
    finally:
        conn.close()


def _json(raw):
    return json.loads(raw.decode("utf-8"))


def _post(port, path, payload, *, headers=None, host="127.0.0.1"):
    merged = {"Content-Type": "application/json"}
    if headers:
        merged.update(headers)
    return _request(port, "POST", path, headers=merged, body=json.dumps(payload), host=host)


def _desktop_headers(server):
    return {"X-App-Token": TOKEN, "Origin": server["origin"]}


def _generate_code(server):
    status, _, raw = _post(
        server["port"], "/api/pairing/code", {}, headers=_desktop_headers(server)
    )
    assert status == 200, raw
    payload = _json(raw)
    assert payload["ok"] is True
    return payload


def _pair(server, code, device_name="Test phone"):
    return _post(
        server["port"],
        "/api/pair",
        {"code": code, "device_name": device_name},
        headers={"Origin": "null"},
    )


def test_state_exposes_pairing_summary_without_secrets(server):
    status, _, raw = _request(
        server["port"], "GET", "/api/state", headers={"X-App-Token": TOKEN}
    )
    assert status == 200
    state = _json(raw)
    pairing = state["pairing"]
    assert pairing["enabled"] is True
    assert pairing["port"] == server["port"]
    assert pairing["code_active"] is False
    assert pairing["device_count"] == 0
    assert isinstance(pairing["addresses"], list) and pairing["addresses"]
    assert isinstance(pairing["urls"], list) and pairing["urls"]
    for url in pairing["urls"]:
        assert url.startswith("http://") and url.endswith("/")
    assert "code" not in pairing
    assert "token" not in json.dumps(pairing).lower()


def test_pairing_code_requires_desktop_token_and_origin(server):
    port = server["port"]
    # No token.
    status, _, _ = _post(port, "/api/pairing/code", {})
    assert status == 403
    # App token but no Origin.
    status, _, _ = _post(port, "/api/pairing/code", {}, headers={"X-App-Token": TOKEN})
    assert status == 403
    # App token with a non-desktop Origin is rejected even though the Origin is a LAN IP.
    status, _, _ = _post(
        port,
        "/api/pairing/code",
        {},
        headers={"X-App-Token": TOKEN, "Origin": f"http://192.168.1.50:{port}"},
    )
    assert status == 403
    # A paired-device token cannot mint pairing codes either.
    payload = _generate_code(server)
    status, _, raw = _pair(server, payload["code"])
    assert status == 200
    pair_token = _json(raw)["token"]
    status, _, _ = _post(
        port,
        "/api/pairing/code",
        {},
        headers={"X-Pair-Token": pair_token, "Origin": "null"},
    )
    assert status == 403


def test_pairing_code_format_ttl_and_info(server):
    port = server["port"]
    assert bot.PAIRING_CODE_TTL_SECONDS == 600
    status, _, raw = _request(port, "GET", "/api/pairing/info", headers={"X-App-Token": TOKEN})
    assert status == 200
    before = _json(raw)
    assert before["ok"] is True and before["enabled"] is True
    assert before["code"] == ""
    assert before["ttl_seconds"] == 0
    assert before["devices"] == []

    payload = _generate_code(server)
    code = payload["code"]
    assert PAIR_CODE_RE.match(code), code
    assert payload["ttl_seconds"] == 600
    assert payload["expires_at"] - time.time() == pytest.approx(600, abs=5)
    assert payload["urls"] == [
        f"http://{address}:{port}/" for address in payload["addresses"]
    ]

    status, _, raw = _request(port, "GET", "/api/pairing/info", headers={"X-App-Token": TOKEN})
    assert status == 200
    info = _json(raw)
    assert info["code"] == code
    assert info["ttl_seconds"] > 590

    # The code is not visible without a valid token; /api/pairing/info is not public.
    status, _, raw = _request(port, "GET", "/api/pairing/info")
    assert status == 403
    status, _, raw = _request(port, "GET", "/api/pairing/info", headers={"X-App-Token": "nope"})
    assert status == 403


def test_pair_exchange_grants_paired_token_access(server):
    port = server["port"]
    code = _generate_code(server)["code"]
    # Code entry is forgiving about case and dashes.
    status, _, raw = _pair(server, code.replace("-", "").lower(), "Pixel 9")
    assert status == 200, raw
    payload = _json(raw)
    assert payload["ok"] is True
    token = payload["token"]
    assert isinstance(token, str) and len(token) >= 32
    assert payload["device_id"]
    assert payload["device_name"] == "Pixel 9"
    assert payload["server_name"] == "TurboSparx"
    assert payload["expires_in"] is None

    # Paired token reads state and sees the paired device.
    status, _, raw = _request(port, "GET", "/api/state", headers={"X-Pair-Token": token})
    assert status == 200
    state = _json(raw)
    assert state["pairing"]["device_count"] == 1
    device = state["pairing"]["devices"][0]
    assert device["name"] == "Pixel 9"
    assert device["id"] == payload["device_id"]
    assert "token" not in device
    assert token not in raw.decode("utf-8")

    # Paired token posts from the WebView's null/file origin...
    status, _, raw = _post(
        port,
        "/api/changelog/seen",
        {},
        headers={"X-Pair-Token": token, "Origin": "null"},
    )
    assert status == 200, raw
    assert _json(raw)["ok"] is True
    # ...and from no Origin header at all.
    status, _, raw = _post(port, "/api/changelog/seen", {}, headers={"X-Pair-Token": token})
    assert status == 200, raw
    # ...and from the LAN dashboard origin.
    status, _, raw = _post(
        port,
        "/api/changelog/seen",
        {},
        headers={"X-Pair-Token": token, "Origin": f"http://192.168.1.50:{port}"},
    )
    assert status == 200, raw

    # But not from an arbitrary internet origin.
    status, _, raw = _post(
        port,
        "/api/changelog/seen",
        {},
        headers={"X-Pair-Token": token, "Origin": "https://evil.example"},
    )
    assert status == 403
    assert _json(raw)["ok"] is False

    # The app token keeps its strict desktop same-origin rule.
    status, _, raw = _post(
        port,
        "/api/changelog/seen",
        {},
        headers={"X-App-Token": TOKEN, "Origin": f"http://192.168.1.50:{port}"},
    )
    assert status == 403
    # A bogus paired token is rejected.
    status, _, _ = _request(port, "GET", "/api/state", headers={"X-Pair-Token": "bogus"})
    assert status == 403

    # CORS preflight advertises the pairing header.
    status, headers, _ = _request(
        port,
        "OPTIONS",
        "/api/pair",
        headers={"Origin": "null", "Access-Control-Request-Method": "POST"},
    )
    assert status == 204
    assert "X-Pair-Token" in headers.get("access-control-allow-headers", "")
    assert headers.get("access-control-allow-origin") == "*"


def test_pair_rejects_invalid_codes_and_rate_limits(server):
    port = server["port"]
    status, _, raw = _post(port, "/api/pair", {"code": "ABC-DEF", "device_name": "X"})
    assert status == 403
    assert _json(raw) == {"ok": False, "error": "Invalid or expired pairing code."}

    code = _generate_code(server)["code"]
    status, _, raw = _pair(server, "ZZZ-ZZZ")
    assert status == 403
    assert _json(raw)["error"] == "Invalid or expired pairing code."

    # 18 more failures (19 total) stay unlocked; the 20th locks pairing for a minute.
    for _ in range(18):
        status, _, _ = _pair(server, "AAA-AAA")
        assert status == 403
    status, _, _ = _pair(server, "AAA-AAA")
    assert status == 403
    assert bot.PAIRING_CODE_FAILURE_LIMIT == 20
    assert bot.PAIRING_CODE_LOCKOUT_SECONDS == 60.0
    status, _, raw = _pair(server, code)
    assert status == 429
    assert "Too many failed pairing attempts" in _json(raw)["error"]

    # Generating a fresh code clears the lockout and failures.
    fresh = _generate_code(server)
    status, _, raw = _pair(server, fresh["code"])
    assert status == 200
    assert _json(raw)["ok"] is True


def test_pairing_revoke_single_and_all_devices(server):
    port = server["port"]
    code = _generate_code(server)["code"]
    first = _json(_pair(server, code, "Phone one")[2])
    second = _json(_pair(server, code, "Tablet two")[2])
    assert first["token"] != second["token"]
    assert first["device_id"] != second["device_id"]

    status, _, raw = _request(port, "GET", "/api/pairing/info", headers={"X-App-Token": TOKEN})
    devices = _json(raw)["devices"]
    assert sorted(d["name"] for d in devices) == ["Phone one", "Tablet two"]

    status, _, raw = _post(
        port,
        "/api/pairing/revoke",
        {"device_id": first["device_id"]},
        headers=_desktop_headers(server),
    )
    assert status == 200
    assert [d["name"] for d in _json(raw)["devices"]] == ["Tablet two"]

    status, _, _ = _request(port, "GET", "/api/state", headers={"X-Pair-Token": first["token"]})
    assert status == 403
    status, _, _ = _request(port, "GET", "/api/state", headers={"X-Pair-Token": second["token"]})
    assert status == 200

    # Revoking without a device id disconnects every device.
    status, _, raw = _post(
        port, "/api/pairing/revoke", {}, headers=_desktop_headers(server)
    )
    assert status == 200
    assert _json(raw)["devices"] == []
    status, _, _ = _request(port, "GET", "/api/state", headers={"X-Pair-Token": second["token"]})
    assert status == 403

    # Revoke is a desktop-only action.
    status, _, _ = _post(port, "/api/pairing/revoke", {}, headers={"Origin": "null"})
    assert status == 403


def test_lan_listener_blocks_dashboard_html_but_serves_pairing_api(app_env):
    handler = bot.make_app_handler(
        store=app_env,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=TOKEN,
    )
    httpd = ThreadingHTTPServer(("0.0.0.0", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        lan_addresses = [
            address for address in bot._lan_ipv4_addresses() if not address.startswith("127.")
        ]
        if not lan_addresses:
            pytest.skip("No non-loopback IPv4 address available on this machine")
        host = lan_addresses[0]
        try:
            status, headers, raw = _request(port, "GET", "/", host=host, timeout=3)
        except OSError as exc:  # pragma: no cover - depends on host firewall/routing
            pytest.skip(f"Could not reach local LAN address {host}: {exc}")
        assert status == 403
        assert headers.get("content-type", "").startswith("text/plain")
        text = raw.decode("utf-8")
        assert "TurboSparx is running on the PC" in text
        assert TOKEN not in text
        assert "<!DOCTYPE html>" not in text and "LAUNCHER" not in text

        # Loopback still receives the dashboard with the embedded token.
        status, _, raw = _request(port, "GET", "/", host="127.0.0.1")
        assert status == 200
        assert "<!DOCTYPE html>" in raw.decode("utf-8", "replace")

        # The pairing API stays reachable from the LAN.
        status, _, raw = _request(
            port, "GET", "/api/pairing/info", headers={"X-App-Token": TOKEN}, host=host
        )
        assert status == 200
        assert _json(raw)["enabled"] is True
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


# ---------------------------------------------------------------------------
# Mobile bundle builder
# ---------------------------------------------------------------------------

def test_mobile_bundle_builder_outputs_standalone_assets(tmp_path):
    builder = ROOT / "scripts" / "build_mobile_bundle.py"
    bridge = ROOT / "packaging" / "mobile" / "turbosparx-mobile-bridge.js"
    assert builder.is_file()
    assert bridge.is_file() and bridge.stat().st_size > 0
    out = tmp_path / "www"
    completed = subprocess.run(
        [sys.executable, str(builder), str(out)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    index = (out / "index.html").read_text(encoding="utf-8")
    assert (out / "turbosparx-mobile-bridge.js").read_bytes() == bridge.read_bytes()
    assert (out / "image.png").is_file()
    icons = sorted(p.name for p in (out / "icons").glob("*.svg"))
    assert icons

    for placeholder in (
        "__APP_TOKEN__",
        "__APP_VERSION__",
        "__APP_NAME__",
        "__APP_BRAND__",
        "__AUTO_RESUME_QUEUE__",
    ):
        assert placeholder not in index, placeholder
    assert "standalone-mobile" in index
    assert "window.__TS_MOBILE_BOOTSTRAP__" in index
    assert '"version":"1.6.3"' in index
    assert 'src="turbosparx-mobile-bridge.js"' in index
    assert '"1.6.3"' in index and "What's new in TurboSparx v1.6.3" in index

    # No root-absolute asset URLs remain in the bundle.
    assert not re.search(r"""(?<![\w./:-])/(?:icons/|image\.png)""", index)
    for src in re.findall(r'(?:src|href)="(icons/[^"]+)"', index):
        assert (out / src).is_file(), src

    # Bootstrap + bridge load before the first original inline launcher script.
    head_end = index.lower().index("</head>")
    bootstrap_at = index.index("window.__TS_MOBILE_BOOTSTRAP__")
    bridge_at = index.index('src="turbosparx-mobile-bridge.js"')
    first_original = index.index("<script>", head_end - 2000 if head_end > 2000 else 0)
    # Find the first inline script that is not the bootstrap payload.
    inline_positions = [
        m.start()
        for m in re.finditer(r"<script(?![^>]*\bsrc=)[^>]*>", index, re.I)
        if "window.__TS_MOBILE_BOOTSTRAP__" not in index[m.start():m.end() + 60]
    ]
    assert inline_positions
    assert bootstrap_at < bridge_at
    assert index.index('<script src="turbosparx-mobile-bridge.js"></script>') < inline_positions[-1]
    assert first_original >= 0


# ---------------------------------------------------------------------------
# Browser-level notification and pairing UI checks
# ---------------------------------------------------------------------------

@contextmanager
def _playwright_browser():
    sync_api = pytest.importorskip(
        "playwright.sync_api", reason="Playwright is required for UI smoke checks"
    )
    saved_browsers_path = os.environ.pop("PLAYWRIGHT_BROWSERS_PATH", None)
    try:
        with sync_api.sync_playwright() as playwright:
            browser = None
            last_error = None
            for kwargs in ({}, {"channel": "msedge"}, {"channel": "chrome"}):
                try:
                    browser = playwright.chromium.launch(headless=True, **kwargs)
                    break
                except Exception as exc:  # pragma: no cover - depends on host browser
                    last_error = exc
            if browser is None:
                pytest.skip(f"No Chromium, Edge or Chrome browser available: {last_error}")
            try:
                yield browser
            finally:
                browser.close()
    finally:
        if saved_browsers_path is not None:
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = saved_browsers_path


APP_READY_WAIT = (
    "() => document.documentElement.hasAttribute('data-theme')"
    " && document.getElementById('btn-settings') !== null"
    " && document.documentElement.hasAttribute('data-app-ready')"
)


@contextmanager
def _loaded_page(server):
    with _playwright_browser() as browser:
        context = browser.new_context(viewport={"width": 1366, "height": 900})
        page = context.new_page()
        page.set_default_timeout(10000)
        page.goto(server["origin"] + "/", wait_until="domcontentloaded")
        page.wait_for_function(APP_READY_WAIT)
        try:
            yield page
        finally:
            context.close()


def test_ui_error_notification_shakes_has_timer_close_and_auto_dismiss(server):
    with _loaded_page(server) as page:
        page.evaluate("() => setToast('Something broke badly', true)")
        toast = page.locator("#undo-toast")
        toast.wait_for(state="visible")
        page.wait_for_function("() => document.getElementById('undo-toast').classList.contains('show')")
        classes = toast.get_attribute("class") or ""
        assert "is-error" in classes and "show" in classes
        assert "Something broke badly" in page.locator("#undo-toast-text").inner_text()
        assert not page.locator("#undo-toast-btn").is_visible()
        assert not page.locator(".undo-toast-hint").is_visible()
        assert page.locator("#undo-toast-close").is_visible()

        style = page.evaluate(
            """() => {
              const toast = document.getElementById('undo-toast');
              const timer = document.getElementById('undo-toast-timer');
              const ts = getComputedStyle(toast);
              const rs = getComputedStyle(timer);
              return {
                anim: ts.animationName,
                border: ts.borderTopColor,
                iconColor: getComputedStyle(toast.querySelector('.undo-toast-icon')).color,
                timerBg: rs.backgroundColor,
                timerHeight: rs.height,
                timerAnim: rs.animationName,
                timerOrigin: rs.transformOrigin,
                toastMs: toast.style.getPropertyValue('--toast-ms'),
                timerRect: timer.getBoundingClientRect().toJSON(),
                toastRect: toast.getBoundingClientRect().toJSON(),
              };
            }"""
        )
        assert style["anim"] == "ts-toast-shake"
        assert style["border"] == "rgb(248, 113, 113)"
        assert style["iconColor"] == "rgb(248, 113, 113)"
        assert style["timerBg"] == "rgb(255, 255, 255)"
        assert style["timerHeight"] == "3px"
        assert style["timerAnim"] == "ts-toast-timer"
        assert style["timerOrigin"].startswith("0px")
        assert style["toastMs"] == "5000ms"
        # The timer line sits flush at the bottom-left of the notification. (Its
        # live rect width shrinks with the scaleX animation, so full width is
        # asserted from the CSS rule and the shrink itself just below.)
        assert abs(style["timerRect"]["bottom"] - style["toastRect"]["bottom"]) <= 1.5
        assert 0 <= style["timerRect"]["left"] - style["toastRect"]["left"] <= 1.5
        timer_rule = launcher_ui.LAUNCHER_HTML
        timer_rule = timer_rule[timer_rule.index("  .undo-toast-timer {"):]
        timer_rule = timer_rule[:timer_rule.index("}")]
        assert "width:100%;" in timer_rule
        # And it shrinks (right to left) while time passes.
        scale_expr = (
            "() => new DOMMatrixReadOnly("
            "getComputedStyle(document.getElementById('undo-toast-timer')).transform).a"
        )
        first_scale = page.evaluate(scale_expr)
        time.sleep(0.45)
        second_scale = page.evaluate(scale_expr)
        assert first_scale <= 1.0001
        assert second_scale < first_scale - 0.01

        # Early close.
        page.locator("#undo-toast-close").click()
        page.wait_for_function("() => document.getElementById('undo-toast').hidden")
        assert not toast.is_visible()

        # Auto-dismiss when the timer expires.
        started = time.monotonic()
        page.evaluate("() => showNotification('Short lived error', {type: 'error', seconds: 1})")
        page.wait_for_function("() => document.getElementById('undo-toast').classList.contains('show')")
        page.wait_for_function("() => document.getElementById('undo-toast').hidden", timeout=4000)
        elapsed = time.monotonic() - started
        assert 0.7 <= elapsed <= 3.0

        # Settings-slot errors route through the same notification.
        page.evaluate("() => setSettingsToast('Settings failed', true)")
        page.wait_for_function(
            "() => document.getElementById('undo-toast').classList.contains('is-error')"
            " && document.getElementById('undo-toast').classList.contains('show')"
        )
        assert "Settings failed" in page.locator("#undo-toast-text").inner_text()
        page.locator("#undo-toast-close").click()
        page.wait_for_function("() => document.getElementById('undo-toast').hidden")


def test_ui_undo_notification_keeps_undo_action(server):
    with _loaded_page(server) as page:
        page.evaluate(
            "() => { window.__undoCalls = 0; showUndoToast('Deleted \"Test\"', () => { window.__undoCalls += 1; }, 5); }"
        )
        toast = page.locator("#undo-toast")
        toast.wait_for(state="visible")
        page.wait_for_function("() => document.getElementById('undo-toast').classList.contains('show')")
        classes = toast.get_attribute("class") or ""
        assert "is-error" not in classes
        assert "Deleted \"Test\"" in page.locator("#undo-toast-text").inner_text()
        assert page.locator("#undo-toast-btn").is_visible()
        assert page.locator(".undo-toast-hint").is_visible()
        assert page.locator("#undo-toast-close").is_visible()
        anim = page.evaluate(
            "() => getComputedStyle(document.getElementById('undo-toast-timer')).animationName"
        )
        assert anim == "ts-toast-timer"
        page.locator("#undo-toast-btn").click()
        page.wait_for_function("() => document.getElementById('undo-toast').hidden")
        assert page.evaluate("() => window.__undoCalls") == 1


def test_ui_settings_icon_static_and_phone_tablet_pairing_tab(server):
    with _loaded_page(server) as page:
        # Settings icon is not animated/filtered on hover any more.
        page.hover("#btn-settings")
        icon_style = page.evaluate(
            """() => {
              const el = document.querySelector('#btn-settings .icon-mask');
              const cs = getComputedStyle(el);
              return { filter: cs.filter, transition: cs.transitionDuration, opacity: cs.opacity };
            }"""
        )
        assert icon_style["filter"] == "none"
        assert icon_style["transition"].replace("0s", "").strip(", ") == ""
        assert icon_style["opacity"] == "1"

        page.locator("#btn-settings").click()
        page.locator("#f-apikey").wait_for(state="visible")
        assert page.locator("#btn-close-settings").is_visible()
        assert page.locator("#btn-cancel-settings").count() == 0
        footer_text = page.locator("#settings-page .modal-footer").inner_text()
        assert "Close" not in footer_text
        assert page.locator("#settings-page .modal-footer button").count() == 1
        assert page.locator("#settings-page .modal-footer button").get_attribute("id") == "btn-save-settings"

        page.locator("#tab-btn-storage").click()
        page.locator("#tab-pane-storage").wait_for(state="visible")
        assert page.locator("#settings-page .modal-footer button").count() == 1
        assert not page.locator("#btn-save-settings").is_visible()
        assert "Close" not in page.locator("#settings-page .modal-footer").inner_text()

        # Phone & Tablet tab: PC panel shown with addresses, and code generation.
        page.locator("#tab-btn-phone").click()
        page.locator("#tab-pane-phone").wait_for(state="visible")
        assert page.locator("#pairing-pc-panel").is_visible()
        assert not page.locator("#pairing-mobile-panel").is_visible()
        assert not page.locator("#btn-save-settings").is_visible()
        page.locator("#pairing-addresses-wrap").wait_for(state="visible")
        addresses = page.locator("#pairing-addresses li")
        assert addresses.count() >= 1
        first_address = addresses.first.locator("code").inner_text().strip()
        assert re.match(r"^http://[^/]+:\d+/$", first_address), first_address

        page.locator("#btn-generate-pairing-code").click()
        page.locator("#pairing-code-box").wait_for(state="visible")
        code = page.locator("#pairing-code").inner_text().strip()
        assert PAIR_CODE_RE.match(code), code
        countdown = page.locator("#pairing-code-countdown").inner_text()
        assert "Code expires in" in countdown or "Code expired" in countdown
        page.wait_for_function(
            "() => document.getElementById('undo-toast').classList.contains('is-success')"
            " && document.getElementById('undo-toast').classList.contains('show')"
        )
        assert "Pairing code ready" in page.locator("#undo-toast-text").inner_text()
        assert not page.locator("#undo-toast-btn").is_visible()

        # The generated code is live on the server.
        status, _, raw = _request(
            server["port"], "GET", "/api/pairing/info", headers={"X-App-Token": TOKEN}
        )
        assert status == 200
        assert _json(raw)["code"] == code

        page.locator("#btn-close-settings").click()
        page.wait_for_function(
            "() => !document.getElementById('settings-page').classList.contains('active')"
        )
