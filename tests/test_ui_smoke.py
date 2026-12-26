"""Small browser smoke checks for the main launcher UI states.

These checks use the real local HTTP handler and a headless Chromium browser.
They run in CI and in the release workflow, where Playwright Chromium is
installed. If Playwright or a browser is not available locally, the tests skip
instead of failing unrelated development runs.
"""

from __future__ import annotations

import os
import threading
from contextlib import contextmanager
from http.server import ThreadingHTTPServer

import pytest

import turbosparx_bot as bot

APP_TOKEN = "ui-smoke-token"
VERSION_LABEL = f"v{bot.APP_VERSION}"

# Common Windows high-DPI and narrow-window sizes, plus Android-like phones.
UI_VIEWPORTS = (
    ("windows-1080p-125", 1536, 864, 1.25),
    ("windows-1080p-150", 1280, 720, 1.5),
    ("windows-narrow-125", 1024, 768, 1.25),
    ("android-pixel", 412, 915, 2.625),
    ("android-small", 360, 800, 3.0),
)

UI_MODELS = (
    {"id": "gemini-3.8-flash", "name": "Gemini 3.8 Flash", "vision": True},
    {"id": "gemini-3.6-flash", "name": "Gemini 3.6 Flash", "vision": True},
    {"id": "gemini-2.5-flash-lite", "name": "Gemini 2.5 Flash Lite", "vision": True},
)


@pytest.fixture
def ui_env(tmp_path, monkeypatch):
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
        "active_profile": "Test",
        "profiles": {
            "Test": {
                "school": "Test School",
                "username": "student",
                "password": "secret",
                "delay_sec": 2,
                "model": "gemini:gemini-3.8-flash",
            }
        },
        "preferred_browser": "auto",
        "browser_support": ["edge"],
        "accent_color": "",
        "onboarding_complete": True,
    }
    bot.save_profiles_store(store)
    return store


def _save_ui_ai_config():
    bot.save_ai_config({
        "providers": {"gemini": {"key": "", "models": list(UI_MODELS)}},
        "model_order": [
            {"provider": "gemini", "model": "gemini-3.8-flash", "name": "Gemini 3.8 Flash"},
            {"provider": "gemini", "model": "gemini-3.6-flash", "name": "Gemini 3.6 Flash"},
        ],
        "smart_save": True,
        "layout": "corner",
        "gemini_plan": "free",
    })


def _start_ui_server(store, update_state=None):
    handler = bot.make_app_handler(
        store=store,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=APP_TOKEN,
        update_state=update_state,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/", thread


def _stop_ui_server(httpd, thread):
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


@pytest.fixture
def ui_server(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        yield base_url
    finally:
        _stop_ui_server(httpd, thread)


@contextmanager
def _playwright_browser():
    sync_api = pytest.importorskip(
        "playwright.sync_api", reason="Playwright is required for UI smoke checks"
    )
    # The app module redirects PLAYWRIGHT_BROWSERS_PATH to its app-managed runtime
    # cache. CI installs the browser into Playwright's default cache, so use the
    # default path for these tests, then restore the app setting afterwards.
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


def _open_loaded_page(browser, base_url, width, height, scale):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=scale,
    )
    page = context.new_page()
    page.set_default_timeout(10000)
    page.goto(base_url, wait_until="domcontentloaded")
    page.wait_for_function(
        "() => document.documentElement.hasAttribute('data-theme')"
        " && document.getElementById('btn-settings') !== null"
        " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
    )
    return context, page


def _open_settings(page):
    page.locator("#btn-settings").click()
    page.locator("#f-apikey").wait_for(state="visible")
    page.locator("#model-list .model-opt").first.wait_for(state="visible")


def _assert_inside_width(box, width, label):
    assert box is not None, label
    assert box["width"] > 0 and box["height"] > 0, label
    assert box["x"] >= -1, f"{label} starts left of the viewport: {box}"
    assert box["x"] + box["width"] <= width + 1, f"{label} overflows the viewport: {box}"


def test_ui_smoke_main_layout_states_at_common_viewports(ui_server):
    with _playwright_browser() as browser:
        for label, width, height, scale in UI_VIEWPORTS:
            context, page = _open_loaded_page(browser, ui_server, width, height, scale)
            try:
                notice = page.locator("#update-header-notice")
                assert notice.is_visible(), label
                assert notice.inner_text().strip() == VERSION_LABEL, label
                assert "is-current" in (notice.get_attribute("class") or ""), label
                color = notice.evaluate("el => getComputedStyle(el).color")
                assert color == "rgb(128, 128, 128)", f"{label} version label color {color}"
                _assert_inside_width(notice.bounding_box(), width, f"{label} version notice")

                _open_settings(page)
                plan = page.locator("#f-gemini-plan")
                assert plan.is_visible(), label
                assert plan.input_value() == "free", label
                _assert_inside_width(plan.bounding_box(), width, f"{label} Gemini plan")
                plan_row = page.locator("#gemini-plan-row")
                _assert_inside_width(plan_row.bounding_box(), width, f"{label} Gemini plan row")

                provider_box = page.locator("#provider-select-trigger").bounding_box()
                key_box = page.locator("#f-apikey").bounding_box()
                _assert_inside_width(provider_box, width, f"{label} provider select")
                _assert_inside_width(key_box, width, f"{label} provider API key")
                assert provider_box["width"] > 80 and key_box["width"] > 80, label
                assert provider_box["height"] >= 40 and key_box["height"] >= 40, label
                if width > 980:
                    assert abs(provider_box["y"] - key_box["y"]) <= 2, f"{label} provider row is out of line"
                    assert abs(provider_box["height"] - key_box["height"]) <= 2, f"{label} provider boxes differ in height"

                model_rows = page.locator("#model-list .model-opt")
                assert model_rows.count() >= 2, label
                keys = model_rows.evaluate_all("els => els.map(el => el.dataset.model)")
                assert keys[0] == "gemini:gemini-3.8-flash", label
                assert keys[1] == "gemini:gemini-3.6-flash", label

                overflow = page.evaluate(
                    "() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth"
                )
                assert overflow <= 2, f"{label} page overflows horizontally by {overflow}px"
            finally:
                context.close()


def test_ui_smoke_yellow_download_notice(ui_env):
    _save_ui_ai_config()
    update_state = bot._empty_update_state()
    update_state.update({
        "checked": True,
        "applying": True,
        "available": True,
        "status": "applying",
        "latest_version": "9.9.9",
        "progress_phase": "downloading",
        "progress_percent": 42,
        "downloaded_bytes": 42,
        "total_bytes": 100,
    })
    httpd, base_url, thread = _start_ui_server(ui_env, update_state=update_state)
    try:
        with _playwright_browser() as browser:
            for width, height, scale in ((1366, 768, 1.0), (412, 915, 2.625)):
                context, page = _open_loaded_page(browser, base_url, width, height, scale)
                try:
                    page.wait_for_function(
                        "() => document.getElementById('update-header-notice').classList.contains('is-progress')"
                    )
                    notice = page.locator("#update-header-notice")
                    assert notice.is_visible()
                    assert notice.inner_text().strip() == "Downloading v9.9.9... 42%"
                    assert "is-progress" in (notice.get_attribute("class") or "")
                    color = notice.evaluate("el => getComputedStyle(el).color")
                    assert color == "rgb(245, 197, 66)", color
                    _assert_inside_width(notice.bounding_box(), width, "download notice")
                finally:
                    context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_model_drag_order_persists(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                _open_settings(page)
                rows = page.locator("#model-list .model-opt")
                keys = rows.evaluate_all("els => els.map(el => el.dataset.model)")
                assert keys[:2] == ["gemini:gemini-3.8-flash", "gemini:gemini-3.6-flash"]
                page.evaluate(
                    """() => {
                        const rows = Array.from(document.querySelectorAll('#model-list .model-opt'));
                        const source = rows[1];
                        const target = rows[0];
                        const dataTransfer = new DataTransfer();
                        source.dispatchEvent(new DragEvent('dragstart', {bubbles: true, cancelable: true, dataTransfer}));
                        target.dispatchEvent(new DragEvent('dragover', {bubbles: true, cancelable: true, dataTransfer}));
                        target.dispatchEvent(new DragEvent('drop', {bubbles: true, cancelable: true, dataTransfer}));
                        source.dispatchEvent(new DragEvent('dragend', {bubbles: true, cancelable: true, dataTransfer}));
                    }"""
                )
                page.wait_for_function(
                    "() => document.querySelector('#model-list .model-opt')?.dataset.model === 'gemini:gemini-3.6-flash'"
                )
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('fallback order saved')"
                )
                deadline = 5.0
                saved_order = []
                while deadline > 0:
                    saved_order = [
                        item["model"] for item in bot.load_ai_config()["model_order"]
                    ]
                    if saved_order[:2] == ["gemini-3.6-flash", "gemini-3.8-flash"]:
                        break
                    page.wait_for_timeout(100)
                    deadline -= 0.1
                assert saved_order[:2] == ["gemini-3.6-flash", "gemini-3.8-flash"]

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(
                    "() => document.documentElement.hasAttribute('data-theme')"
                    " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
                )
                _open_settings(page)
                reloaded_keys = page.locator("#model-list .model-opt").evaluate_all(
                    "els => els.map(el => el.dataset.model)"
                )
                assert reloaded_keys[:2] == ["gemini:gemini-3.6-flash", "gemini:gemini-3.8-flash"]
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)
