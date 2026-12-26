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


def _start_ui_server(store, update_state=None, auto_resume_queue=False, on_launched=None):
    handler = bot.make_app_handler(
        store=store,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=APP_TOKEN,
        update_state=update_state,
        auto_resume_queue=auto_resume_queue,
        on_launched=on_launched,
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

                key_input = page.locator("#f-apikey")
                assert key_input.get_attribute("type") == "password", label
                eye = page.locator("#btn-toggle-key")
                clear = page.locator("#btn-clear-key")
                assert eye.is_visible() and clear.is_visible(), label
                eye_box = eye.bounding_box()
                clear_box = clear.bounding_box()
                _assert_inside_width(eye_box, width, f"{label} API key view button")
                _assert_inside_width(clear_box, width, f"{label} API key clear button")
                gap = clear_box["x"] - (eye_box["x"] + eye_box["width"])
                assert -1 <= gap <= 8, f"{label} eye button is not next to Clear: gap {gap}px"
                assert eye_box["x"] >= key_box["x"] - 1, label
                assert clear_box["x"] + clear_box["width"] <= key_box["x"] + key_box["width"] + 1, label
                padding_right = key_input.evaluate("el => parseFloat(getComputedStyle(el).paddingRight)")
                content_right = key_box["x"] + key_box["width"] - padding_right
                assert content_right <= eye_box["x"] - 4, f"{label} API key text can run under the eye button"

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


def test_ui_smoke_api_key_eye_toggle_and_settings_save_persist(ui_env, monkeypatch):
    monkeypatch.setattr(bot, "discover_provider_models", lambda provider, key: list(UI_MODELS))
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                _open_settings(page)
                key_input = page.locator("#f-apikey")
                toggle = page.locator("#btn-toggle-key")
                key_input.fill("AIzaSySAVEDKEY_0123456789")
                assert key_input.get_attribute("type") == "password"
                toggle.click()
                assert key_input.get_attribute("type") == "text"
                assert toggle.get_attribute("aria-pressed") == "true"
                assert toggle.get_attribute("aria-label") == "Hide API key"
                toggle.click()
                assert key_input.get_attribute("type") == "password"
                assert toggle.get_attribute("aria-pressed") == "false"

                page.locator("#f-gemini-plan").select_option("paid")
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('Gemini paid plan saved')"
                )
                key_input.fill("AIzaSySAVEDKEY_0123456789")
                page.locator("#btn-save-settings").click()
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('Settings saved')"
                )
                saved = bot.load_ai_config()
                assert saved["providers"]["gemini"]["key"] == "AIzaSySAVEDKEY_0123456789"
                assert saved["gemini_plan"] == "paid"
                assert bot.load_api_key() == "AIzaSySAVEDKEY_0123456789"

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(
                    "() => document.documentElement.hasAttribute('data-theme')"
                    " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
                )
                _open_settings(page)
                assert page.locator("#f-gemini-plan").input_value() == "paid"
                assert page.locator("#f-apikey").input_value() == ""
                assert page.locator("#f-apikey").get_attribute("placeholder") == "Enter a new key to replace the saved key"
                assert "Encrypted locally" in page.locator("#key-storage-badge").inner_text()

                page.locator("#btn-clear-key").click()
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('key cleared')"
                )
                cleared = bot.load_ai_config()
                assert cleared["providers"]["gemini"]["key"] == ""
                assert cleared["providers"]["gemini"]["models"] == []
                assert cleared["model_order"] == []
                assert cleared["gemini_plan"] == "paid"
                assert bot.load_api_key() == ""
                assert not bot.API_KEY_ENC_FILE.exists()
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_setup_saves_key_profile_and_choices(ui_env, monkeypatch):
    monkeypatch.setattr(bot, "discover_provider_models", lambda provider, key: list(UI_MODELS))
    ui_env["profiles"] = {}
    ui_env["active_profile"] = ""
    ui_env["onboarding_complete"] = False
    bot.save_profiles_store(ui_env)
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.locator("#setup-apikey").wait_for(state="visible")
                page.locator("#setup-apikey").fill("AIzaSySETUPKEY_0123456789")
                page.locator("#setup-next").click()
                page.locator("#setup-profile-name").wait_for(state="visible")
                page.locator("#setup-profile-name").fill("Alex")
                page.locator("#setup-profile-school").fill("Northgate High School")
                page.locator("#setup-profile-username").fill("alex.student")
                page.locator("#setup-profile-password").fill(" pass with spaces ")
                page.locator("#setup-next").click()
                page.locator("#setup-browser").wait_for(state="visible")
                page.locator("#setup-browser").select_option("chrome")
                page.locator("#setup-next").click()
                page.locator('.setup-layout-btn[data-layout="top-wide"]').click()
                page.locator("#setup-next").click()
                page.locator("#setup-auto-update").uncheck()
                page.locator("#setup-next").click()
                page.wait_for_function(
                    "() => !document.getElementById('setup-wizard').classList.contains('open')"
                )

                ai = bot.load_ai_config()
                assert ai["providers"]["gemini"]["key"] == "AIzaSySETUPKEY_0123456789"
                assert len(ai["providers"]["gemini"]["models"]) == len(UI_MODELS)
                assert len(ai["model_order"]) == len(UI_MODELS)
                assert ai["layout"] == "top-wide"
                assert bot.load_api_key() == "AIzaSySETUPKEY_0123456789"
                store = bot.load_profiles_store()
                assert store["onboarding_complete"] is True
                assert store["active_profile"] == "Alex"
                assert store["preferred_browser"] == "chrome"
                assert store["auto_update"] is False
                assert store["profiles"]["Alex"]["school"] == "Northgate High School"
                assert store["profiles"]["Alex"]["username"] == "alex.student"
                assert store["profiles"]["Alex"]["password"] == " pass with spaces "

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(
                    "() => document.documentElement.hasAttribute('data-theme')"
                    " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
                )
                assert page.locator("#f-profile-name").inner_text().strip() == "Alex"
                _open_settings(page)
                assert page.locator("#f-layout").input_value() == "top-wide"
                assert page.locator("#f-browser").input_value() == "chrome"
                assert page.locator("#f-auto-update").is_checked() is False
                assert "Encrypted locally" in page.locator("#key-storage-badge").inner_text()
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_profile_login_mode_microsoft_is_optional_and_persists(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.locator("#btn-profiles-page").click()
                page.locator("#btn-new-profile-page").click()
                page.locator("#profile-create-panel").wait_for(state="visible")
                page.locator("#new-profile-name").fill("MS Pupil")
                page.locator("#new-profile-school").fill("Northgate High School")
                page.locator("#new-profile-login-mode").select_option("microsoft")
                assert not page.locator("#new-profile-username-field").is_visible()
                assert not page.locator("#new-profile-password-field").is_visible()
                assert "Microsoft" in page.locator("#new-profile-login-hint").inner_text()
                create = page.locator("#btn-create-profile")
                assert create.is_enabled()
                create.click()
                page.wait_for_function(
                    "() => document.getElementById('profile-create-message').textContent.includes('Created profile')"
                    " || [...document.querySelectorAll('.toast')].some(el => el.textContent.includes('Created profile'))"
                )
                store = bot.load_profiles_store()
                saved = store["profiles"]["MS Pupil"]
                assert saved["login_mode"] == "microsoft"
                assert saved["username"] == "" and saved["password"] == ""
                assert saved["school"] == "Northgate High School"
                assert store["active_profile"] == "MS Pupil"

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(
                    "() => document.documentElement.hasAttribute('data-theme')"
                    " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
                )
                assert "Microsoft sign in" in page.locator("#f-profile-meta").inner_text()
                page.locator("#btn-profiles-page").click()
                page.locator("#btn-edit-profile-page").click()
                page.locator("#profile-create-panel").wait_for(state="visible")
                assert page.locator("#new-profile-login-mode").input_value() == "microsoft"
                assert not page.locator("#new-profile-username-field").is_visible()
                assert not page.locator("#new-profile-password-field").is_visible()
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_queue_handoff_banner_shows_next_and_auto_resume(ui_env):
    _save_ui_ai_config()
    ui_env["profiles"]["Second Pupil"] = {
        "school": "Test School",
        "username": "second",
        "password": "secret2",
        "login_mode": "password",
        "delay_sec": 2,
        "model": "gemini:gemini-3.8-flash",
    }
    ui_env["queue"] = ["Test", "Second Pupil"]
    ui_env["queue_enabled"] = True
    ui_env["queue_progress"] = bot.normalise_queue_progress({
        "queue": ["Test", "Second Pupil"],
        "next_index": 1,
        "completed": 1,
        "total": 2,
    })
    bot.save_profiles_store(ui_env)
    ai = bot.load_ai_config()
    ai["providers"]["gemini"]["key"] = "test-key"
    bot.save_ai_config(ai)
    launched = []
    httpd, base_url, thread = _start_ui_server(
        ui_env, auto_resume_queue=True, on_launched=lambda cfg: launched.append(cfg)
    )
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.wait_for_function(
                    "() => document.getElementById('queue-resume-title')?.textContent.trim() === 'Queue continuing'"
                )
                banner = page.locator("#queue-resume-banner")
                assert banner.is_visible()
                text = page.locator("#queue-resume-text").inner_text()
                assert "finished and signed out" in text
                assert "Starting profile 2 of 2" in text
                assert "Second Pupil" in text
                assert page.evaluate("() => window.__TS_AUTO_RESUME_QUEUE__ === true")
                deadline = 6.0
                while not launched and deadline > 0:
                    page.wait_for_timeout(100)
                    deadline -= 0.1
                assert launched, "queue handoff dashboard did not auto-start the next profile"
                cfg = launched[0]
                assert cfg["queue_mode"] is True
                assert cfg["queue_start_index"] == 1
                assert [item["profile_name"] for item in cfg["queue"]] == ["Test", "Second Pupil"]
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_setup_creates_microsoft_profile_without_password(ui_env):
    ui_env["profiles"] = {}
    ui_env["active_profile"] = ""
    ui_env["onboarding_complete"] = False
    bot.save_profiles_store(ui_env)
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.locator("#setup-apikey").wait_for(state="visible")
                page.locator("#setup-next").click()
                page.locator("#setup-profile-name").wait_for(state="visible")
                page.locator("#setup-profile-name").fill("MS Pupil")
                page.locator("#setup-profile-school").fill("Northgate High School")
                page.locator("#setup-profile-login-mode").select_option("microsoft")
                assert not page.locator("#setup-profile-username-field").is_visible()
                assert not page.locator("#setup-profile-password-field").is_visible()
                page.locator("#setup-next").click()
                page.locator("#setup-browser").wait_for(state="visible")
                page.locator("#setup-next").click()
                page.locator("#setup-next").click()
                page.wait_for_function(
                    "() => document.getElementById('setup-next').textContent.trim() === 'Finish setup'"
                )
                page.locator("#setup-auto-update").uncheck()
                page.locator("#setup-next").click()
                page.wait_for_function(
                    "() => !document.getElementById('setup-wizard').classList.contains('open')"
                )
                store = bot.load_profiles_store()
                assert store["onboarding_complete"] is True
                assert store["active_profile"] == "MS Pupil"
                saved = store["profiles"]["MS Pupil"]
                assert saved["login_mode"] == "microsoft"
                assert saved["school"] == "Northgate High School"
                assert saved["username"] == "" and saved["password"] == ""
                assert "Microsoft sign in" in page.locator("#f-profile-meta").inner_text()
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)

def test_ui_smoke_v143_custom_fps_saves_and_branding_is_clean(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                assert page.title() == f"TurboSparx {VERSION_LABEL}"
                assert "[" not in page.title() and "]" not in page.title()
                assert page.locator(".brand-title").inner_text().strip() == "TurboSparx"
                _open_settings(page)
                custom = page.locator("#f-ascii-custom-fps")
                custom.fill("45")
                page.locator("#btn-apply-custom-fps").click()
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('saved at 45 FPS')"
                )
                assert bot.load_profiles_store()["ascii_fps"] == 45
                assert page.locator("#f-ascii-fps").input_value() == "45"

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(
                    "() => document.documentElement.hasAttribute('data-theme')"
                    " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
                )
                _open_settings(page)
                assert page.locator("#f-ascii-custom-fps").input_value() == "45"
                assert page.locator("#f-ascii-fps").input_value() == "45"

                # A typed custom value is also kept when Save Settings is used directly.
                page.locator("#f-ascii-custom-fps").fill("37")
                page.locator("#btn-save-settings").click()
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('Settings saved')"
                )
                assert bot.load_profiles_store()["ascii_fps"] == 37
                assert page.locator("#f-ascii-fps").input_value() == "37"
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)

def test_ui_smoke_v146_dropdown_arrows_are_wide_and_rotate(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                _open_settings(page)
                plan = page.locator("#f-gemini-plan")
                plan.scroll_into_view_if_needed()
                wrap = plan.locator("xpath=..")
                arrow = wrap.locator(":scope > .ts-select-chevron")
                box = arrow.bounding_box()
                assert box and 16 <= box["width"] <= 20 and 8 <= box["height"] <= 12, box
                assert plan.evaluate("el => getComputedStyle(el).appearance") == "none"
                closed = arrow.evaluate("el => getComputedStyle(el).transform")
                plan_box = plan.bounding_box()
                assert plan_box
                click_x = plan_box["x"] + plan_box["width"] / 2
                click_y = plan_box["y"] + plan_box["height"] / 2
                page.mouse.click(click_x, click_y)
                page.wait_for_timeout(320)
                assert plan.evaluate("el => el.matches(':open')") is True
                opened = arrow.evaluate("el => getComputedStyle(el).transform")
                assert opened != closed, (closed, opened)
                page.mouse.click(click_x, click_y)
                page.wait_for_timeout(320)
                assert plan.evaluate("el => el.matches(':open')") is False
                assert "is-open" not in (wrap.get_attribute("class") or "")
                assert arrow.evaluate("el => getComputedStyle(el).transform") == closed

                provider_arrow = page.locator("#provider-select-trigger .provider-select-chevron")
                pbox = provider_arrow.bounding_box()
                assert pbox and 16 <= pbox["width"] <= 20 and 8 <= pbox["height"] <= 12, pbox
                pclosed = provider_arrow.evaluate("el => getComputedStyle(el).transform")
                page.locator("#provider-select-trigger").click()
                page.wait_for_timeout(320)
                popened = provider_arrow.evaluate("el => getComputedStyle(el).transform")
                assert popened != pclosed, (pclosed, popened)
                page.locator("#provider-select-trigger").click()
                assert not page.locator("#provider-select-menu").is_visible()

                time_display = page.locator("#schedule-time-display")
                time_display.scroll_into_view_if_needed()
                time_arrow = page.locator("#schedule-time-display .schedule-time-caret")
                tbox = time_arrow.bounding_box()
                assert tbox and 16 <= tbox["width"] <= 20 and 8 <= tbox["height"] <= 12, tbox
                tclosed = time_arrow.evaluate("el => getComputedStyle(el).transform")
                time_display.click()
                page.wait_for_timeout(320)
                assert time_display.get_attribute("aria-expanded") == "true"
                topened = time_arrow.evaluate("el => getComputedStyle(el).transform")
                assert topened != tclosed, (tclosed, topened)
                page.locator("#schedule-time-done").click()
                page.wait_for_timeout(320)
                assert time_display.get_attribute("aria-expanded") == "false"
                assert time_arrow.evaluate("el => getComputedStyle(el).transform") == tclosed

                visible_arrows = page.locator(".ts-select-wrap > .ts-select-chevron").evaluate_all(
                    "els => els.filter(el => el.getBoundingClientRect().width > 0).map(el => ({"
                    "id: el.parentElement.querySelector('select')?.id, "
                    "width: el.getBoundingClientRect().width, height: el.getBoundingClientRect().height}))"
                )
                visible = {item["id"]: item for item in visible_arrows}
                assert {"f-gemini-plan", "f-cap-action", "f-browser", "f-layout"} <= set(visible)
                for item in visible.values():
                    assert 16 <= item["width"] <= 20 and 8 <= item["height"] <= 12, item
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v144_usage_empty_hint_sits_below_chart_line(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.locator("#btn-usage-page").click()
                page.locator("#usage-page.active").wait_for(state="visible")
                hint = page.locator("#usage-history-list .usage-history-empty")
                hint.wait_for(state="visible")
                assert hint.inner_text().strip() == "Usage history will appear after your first API request."
                assert page.locator("#usage-chart").inner_text().strip() == ""
                chart_box = page.locator("#usage-chart").bounding_box()
                hint_box = hint.bounding_box()
                assert chart_box and hint_box
                line_y = chart_box["y"] + chart_box["height"]
                assert hint_box["y"] >= line_y - 1, (chart_box, hint_box)
                assert hint_box["x"] <= chart_box["x"] + 4, (chart_box, hint_box)
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)
