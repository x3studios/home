"""Small browser smoke checks for the main launcher UI states.

These checks use the real local HTTP handler and a headless Chromium browser.
They run in CI and in the release workflow, where Playwright Chromium is
installed. If Playwright or a browser is not available locally, the tests skip
instead of failing unrelated development runs.
"""

from __future__ import annotations

import os
import threading
import time
from contextlib import contextmanager
from http.server import ThreadingHTTPServer

import pytest

import turbosparx_bot as bot

APP_TOKEN = "ui-smoke-token"
VERSION_LABEL = f"v{bot.APP_VERSION}"
APP_READY_WAIT = (
    "() => document.documentElement.hasAttribute('data-theme')"
    " && document.getElementById('btn-settings') !== null"
    " && document.getElementById('update-header-notice').textContent.trim() !== 'v__APP_VERSION__'"
    " && document.documentElement.hasAttribute('data-app-ready')"
)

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


def _start_ui_server(store, update_state=None, auto_resume_queue=False, on_launched=None,
                     schedule_registrar=None, home_opener=None):
    handler = bot.make_app_handler(
        store=store,
        session_store=bot.load_session_store(),
        usage_store=bot.load_usage_store(),
        app_token=APP_TOKEN,
        update_state=update_state,
        auto_resume_queue=auto_resume_queue,
        on_launched=on_launched,
        schedule_registrar=schedule_registrar,
        home_opener=home_opener,
    )
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/", thread


def _stop_ui_server(httpd, thread):
    httpd.shutdown()
    httpd.server_close()
    thread.join(timeout=5)


def _wait_until(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return bool(predicate())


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
    page.wait_for_function(APP_READY_WAIT)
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
                assert page.locator("#top-credits-pill").count() == 0, label
                assert "this session" not in page.locator(".page-header").inner_text().lower(), label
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
            for width, height, scale in ((1366, 768, 1.0), (412, 915, 2.625), (360, 800, 3.0)):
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
                    _open_settings(page)
                    page.locator("#tab-btn-storage").click()
                    chip = page.locator("#update-version-chip")
                    chip.wait_for(state="visible")
                    assert chip.inner_text().strip() == "Downloading v9.9.9... 42%"
                    assert "is-progress" in (chip.get_attribute("class") or "")
                    chip_color = chip.evaluate("el => getComputedStyle(el).color")
                    assert chip_color == "rgb(245, 197, 66)", chip_color
                    overflow = page.evaluate(
                        "() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth"
                    )
                    assert overflow <= 2, f"settings overflows by {overflow}px at {width}px"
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
                page.wait_for_function(APP_READY_WAIT)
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
                page.wait_for_function(APP_READY_WAIT)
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
                assert page.evaluate("document.activeElement.id") == "setup-profile-name"
                page.locator("#setup-profile-name").fill("Alex")
                page.locator("#setup-profile-school").fill("Northgate High School")
                page.locator("#setup-profile-username").fill("alex.student")
                page.locator("#setup-profile-password").fill(" pass with spaces ")
                assert page.locator("#setup-profile-school").input_value() == "Northgate High School"
                assert page.locator("#setup-profile-username").input_value() == "alex.student"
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
                page.wait_for_function(APP_READY_WAIT)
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
                page.wait_for_function(APP_READY_WAIT)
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
                page.wait_for_function(APP_READY_WAIT)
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


def test_ui_smoke_v150_homework_picker_currency_and_offline_banner(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                rows = page.locator("#homework-picker-list .homework-picker-row")
                rows.first.wait_for(state="visible")
                assert rows.count() == 4
                labels = rows.locator("label span").all_inner_texts()
                assert labels == ["Homework", "Revision", "Times tables", "Flashcards"]
                rows.nth(1).locator("input[type=checkbox]").uncheck()
                picker_status = page.locator("#homework-picker-status")
                assert "Unsaved changes" in picker_status.inner_text()
                assert "err" in (picker_status.get_attribute("class") or "")
                assert picker_status.evaluate("el => getComputedStyle(el).color") == "rgb(248, 113, 113)"
                # Reverting the tick back to the saved setup clears the unsaved warning.
                rows.nth(1).locator("input[type=checkbox]").check()
                assert picker_status.inner_text().strip() == ""
                assert "err" not in (picker_status.get_attribute("class") or "")
                # Moving a row and moving it back also clears the unsaved warning.
                rows.nth(3).locator(".homework-picker-order button").first.click()
                assert "Unsaved changes" in picker_status.inner_text()
                rows.nth(2).locator(".homework-picker-order button").nth(1).click()
                assert picker_status.inner_text().strip() == ""
                # Combine a tick change and a move, then save.
                rows.nth(1).locator("input[type=checkbox]").uncheck()
                assert "Unsaved changes" in picker_status.inner_text()
                rows.nth(3).locator(".homework-picker-order button").first.click()
                page.locator("#btn-save-homework-picker").click()
                page.wait_for_function(
                    "() => document.getElementById('homework-picker-status').textContent.includes('saved')"
                )
                assert picker_status.inner_text().strip() == "Homework picker saved"
                assert "ok" in (picker_status.get_attribute("class") or "")
                assert picker_status.evaluate("el => getComputedStyle(el).color") == "rgb(107, 213, 134)"
                saved = bot.load_profiles_store()["task_picker"]
                assert [item["id"] for item in saved[:4]] == [
                    "homework", "revision", "flashcards", "times_tables"
                ]
                assert saved[1]["enabled"] is False
                assert all(item["enabled"] for item in saved if item["id"] != "revision")

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(APP_READY_WAIT)
                reloaded_rows = page.locator("#homework-picker-list .homework-picker-row")
                assert reloaded_rows.locator("label span").all_inner_texts() == [
                    "Homework", "Revision", "Flashcards", "Times tables"
                ]
                assert reloaded_rows.nth(1).locator("input[type=checkbox]").is_checked() is False

                banner = page.locator("#offline-banner")
                assert banner.is_hidden()
                context.set_offline(True)
                banner.wait_for(state="visible")
                assert "No internet" in banner.inner_text()
                page.locator("#btn-profiles-page").click()
                page.locator("#profiles-page.active").wait_for(state="visible")
                page.locator("#btn-history-page").click()
                page.locator("#history-page.active").wait_for(state="visible")
                context.set_offline(False)
                banner.wait_for(state="hidden")

                page.locator("#btn-dashboard").click()
                page.locator("#dashboard-page.active").wait_for(state="visible")
                _open_settings(page)
                page.locator("#f-currency").select_option("GBP")
                page.locator("#f-currency-rate").fill("0.75")
                page.locator("#f-study-mode").check()
                page.locator("#btn-save-settings").click()
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('Settings saved')"
                )
                usage = bot.load_usage_store()
                assert usage["currency"] == "GBP"
                assert abs(usage["currency_rate"] - 0.75) < 1e-6
                assert bot.load_ai_config()["study_mode"] is True
                page.locator("#f-currency").select_option("EUR")
                assert page.locator("#f-currency-rate").input_value() == "0.92"
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v150_profile_overrides_schools_and_edit(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.locator("#btn-profiles-page").click()
                page.locator("#btn-new-profile-page").click()
                page.locator("#profile-create-panel").wait_for(state="visible")
                page.locator("#new-profile-name").fill("Multi Pupil")
                page.locator("#new-profile-school").fill("Alpha School")
                page.locator("#new-profile-schools").fill("Beta School\nGamma Academy")
                page.locator("#new-profile-username").fill("multi1")
                page.locator("#new-profile-password").fill("secret1")
                page.locator("#new-profile-provider").select_option("openai")
                page.locator("#new-profile-model-order").fill("gemini:gemini-3.8-flash")
                page.locator("#new-profile-delay-override").fill("9")
                page.locator("#new-profile-hud-layout").select_option("side-left")
                page.locator("#new-profile-browser").select_option("firefox")
                page.locator("#new-profile-study-mode").select_option("true")
                page.locator("#btn-create-profile").click()
                page.wait_for_function(
                    "() => document.getElementById('profile-create-message').textContent.includes('Created profile')"
                    " || [...document.querySelectorAll('.toast')].some(el => el.textContent.includes('Created profile'))"
                )
                store = bot.load_profiles_store()
                saved = store["profiles"]["Multi Pupil"]
                assert saved["school"] == "Alpha School"
                assert saved["schools"] == ["Alpha School", "Beta School", "Gamma Academy"]
                assert saved["delay_sec"] == 2
                overrides = saved["overrides"]
                assert overrides["provider"] == "openai"
                assert overrides["model_order"][0]["model"] == "gemini-3.8-flash"
                assert overrides["delay_sec"] == 9
                assert overrides["hud_layout"] == "side-left"
                assert overrides["browser"] == "firefox"
                assert overrides["study_mode"] is True
                assert store["active_profile"] == "Multi Pupil"

                page.reload(wait_until="domcontentloaded")
                page.wait_for_function(APP_READY_WAIT)
                school_field = page.locator("#dashboard-school-field")
                school_field.wait_for(state="visible")
                school_select = page.locator("#dashboard-school-select")
                assert school_select.locator("option").all_inner_texts() == [
                    "Alpha School", "Beta School", "Gamma Academy"
                ]
                school_select.select_option("Beta School")
                assert school_select.input_value() == "Beta School"
                meta = page.locator("#f-profile-meta").inner_text()
                assert "Alpha School" in meta and "3 schools" in meta

                page.locator("#btn-profiles-page").click()
                page.locator("#btn-edit-profile-page").click()
                page.locator("#profile-create-panel").wait_for(state="visible")
                assert page.locator("#new-profile-schools").input_value() == "Beta School\nGamma Academy"
                assert page.locator("#new-profile-provider").input_value() == "openai"
                assert page.locator("#new-profile-model-order").input_value() == "gemini:gemini-3.8-flash"
                assert page.locator("#new-profile-delay-override").input_value() == "9"
                assert page.locator("#new-profile-hud-layout").input_value() == "side-left"
                assert page.locator("#new-profile-browser").input_value() == "firefox"
                assert page.locator("#new-profile-study-mode").input_value() == "true"
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v150_undo_toast_bottom_middle_button_and_ctrl_z(ui_env):
    _save_ui_ai_config()
    usage = bot.load_usage_store()
    usage["last_session"]["total_tokens"] = 4321
    usage["last_session"]["credits"] = 4.321
    bot.save_usage_store(usage)
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                _open_settings(page)
                page.locator("#btn-reset-session-usage").click()
                toast = page.locator("#undo-toast")
                toast.wait_for(state="visible")
                page.wait_for_function("() => document.getElementById('undo-toast').classList.contains('show')")
                assert "Session usage reset" in page.locator("#undo-toast-text").inner_text()
                assert page.locator("#undo-toast-btn").inner_text().strip() == "Undo"
                assert page.locator(".undo-toast-icon svg").is_visible()
                assert page.locator(".undo-toast-hint").inner_text().strip() == "Ctrl+Z"
                box = toast.bounding_box()
                assert box
                center = box["x"] + box["width"] / 2
                bottom_gap = 768 - (box["y"] + box["height"])
                assert abs(center - 683) <= 3, box
                assert 10 <= bottom_gap <= 40, box
                assert bot.load_usage_store()["last_session"]["total_tokens"] == 0
                page.keyboard.press("Control+z")
                toast.wait_for(state="hidden")
                deadline = 5.0
                while deadline > 0 and bot.load_usage_store()["last_session"]["total_tokens"] != 4321:
                    page.wait_for_timeout(100)
                    deadline -= 0.1
                assert bot.load_usage_store()["last_session"]["total_tokens"] == 4321

                page.keyboard.press("Escape")
                page.locator("#btn-profiles-page").click()
                page.locator("#profiles-page.active").wait_for(state="visible")
                page.once("dialog", lambda dialog: dialog.accept())
                page.locator("#btn-delete-profile-page").click()
                # The earlier usage notification may still be visible during the delete request.
                page.locator("#undo-toast-text").filter(has_text='Deleted "Test"').wait_for(
                    state="visible", timeout=5000
                )
                assert 'Deleted "Test"' in page.locator("#undo-toast-text").inner_text()
                deadline = 5.0
                while deadline > 0 and "Test" in bot.load_profiles_store()["profiles"]:
                    page.wait_for_timeout(100)
                    deadline -= 0.1
                assert "Test" not in bot.load_profiles_store()["profiles"]
                page.locator("#undo-toast-btn").click()
                toast.wait_for(state="hidden")
                deadline = 5.0
                while deadline > 0 and "Test" not in bot.load_profiles_store()["profiles"]:
                    page.wait_for_timeout(100)
                    deadline -= 0.1
                assert "Test" in bot.load_profiles_store()["profiles"]
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v150_history_attempts_and_retry_with(ui_env):
    _save_ui_ai_config()
    ai = bot.load_ai_config()
    ai["providers"]["gemini"]["key"] = "test-key"
    bot.save_ai_config(ai)
    bot.save_recent_activity_entry({
        "id": "1760000000000",
        "profile": "Test",
        "solved": 1,
        "duration_sec": 95,
        "started_at": "2026-12-27T16:00:00+00:00",
        "model": "gemini:gemini-3.8-flash",
        "created_at": "2026-12-27T16:01:35+00:00",
        "queue_mode": False,
        "study_mode": False,
        "attempts": [
            {
                "at": "2026-12-27T16:00:30+00:00",
                "code": "Q1",
                "answer": "5",
                "result": "rejected",
                "pass": "first",
                "feedback": "Not quite. Try again.",
                "model": "gemini:gemini-3.8-flash",
                "question": "What is 2 + 2?",
            },
            {
                "at": "2026-12-27T16:01:00+00:00",
                "code": "Q1",
                "answer": "4",
                "result": "accepted",
                "pass": "check_again",
                "feedback": "",
                "model": "gemini:gemini-3.6-flash",
                "question": "What is 2 + 2?",
            },
        ],
        "bookwork": [{"code": "Q1", "answer": "4"}],
        "logs": [],
    })
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                page.locator("#btn-history-page").click()
                page.locator("#history-page.active").wait_for(state="visible")
                card = page.locator("#recent-activity-row .activity-card")
                card.wait_for(state="visible")
                text = card.inner_text()
                assert "2 answer attempts" in text
                assert "1 rejected" in text and "1 accepted" in text
                card.locator(".activity-card-open").click()
                page.locator("#activity-modal.open").wait_for(state="visible")
                modal = page.locator("#activity-modal-detail")
                assert "answer attempts" in modal.inner_text().lower()
                attempt_rows = modal.locator(".activity-attempt-row")
                assert attempt_rows.count() == 2
                first = attempt_rows.nth(0).inner_text()
                assert "rejected" in first.lower() and "check again" not in first.lower()
                assert "Not quite. Try again." in first
                assert "What is 2 + 2?" in first
                second = attempt_rows.nth(1).inner_text()
                assert "accepted" in second.lower() and "check again" in second.lower()
                assert "gemini-3.6-flash" in second

                retry_select = modal.locator(".activity-retry-row select")
                retry_select.select_option("gemini:gemini-3.6-flash")
                retry_btn = modal.locator(".activity-retry-row button")
                assert retry_btn.inner_text().strip() == "Retry with…"
                retry_btn.click()
                page.wait_for_function(
                    "() => [...document.querySelectorAll('.toast')].some(el => el.textContent.includes('queued for the next'))"
                )
                pending = bot.load_profiles_store()["pending_retry"]
                assert pending["model"] == "gemini:gemini-3.6-flash"
                assert pending["profile"] == "Test"
                assert pending["code"] == "Q1"
                assert [m["model"] for m in bot.load_ai_config()["model_order"]][:2] == [
                    "gemini-3.8-flash", "gemini-3.6-flash"
                ]
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v150_hud_queue_study_currency_and_retry():
    from hud_script import HUD_SCRIPT

    with _playwright_browser() as browser:
        context = browser.new_context(viewport={"width": 1366, "height": 768})
        page = context.new_page()
        try:
            page.set_content("<!doctype html><html><body><div style='height:1200px'></div></body></html>")
            page.add_script_tag(content=HUD_SCRIPT)
            page.wait_for_function("() => document.getElementById('turbosparx-hud') !== null")
            page.evaluate(
                """() => window.__turbosparx_update_hud({
                    profile: 'Bob',
                    model: 'openai:o1',
                    session_cost: 2,
                    currency_symbol: '\\u00a3',
                    currency_rate: 0.5,
                    queue_mode: true,
                    queue_index: 1,
                    queue_total: 4,
                    queue_label: 'Profile 2 of 4',
                    question_label: 'Question 3',
                    current_code: 'Q7',
                    eta_label: '~2m left',
                    models: ['openai:o1', 'gemini:g1'],
                })"""
            )
            queue_card = page.locator("#ts-queue-card")
            assert queue_card.is_visible()
            assert page.locator("#ts-queue-profile").inner_text().strip() == "Profile 2 of 4"
            assert page.locator("#ts-queue-question").inner_text().strip() == "Question 3 · Q7"
            assert page.locator("#ts-queue-eta").inner_text().strip() == "~2m left"
            assert page.locator("#ts-info-cost").inner_text().strip() == "£1.0000"

            retry_select = page.locator("#ts-retry-model")
            options = retry_select.locator("option").evaluate_all("els => els.map(el => el.value)")
            assert options == ["auto", "openai:o1", "gemini:g1"]
            retry_select.select_option("gemini:g1")
            page.locator("#ts-btn-retry").click()
            assert page.evaluate("() => window.__turbosparx_retry_model") == "gemini:g1"
            assert page.evaluate("() => window.__turbosparx_retry_model_req") == 1
            assert "Retrying with" in page.locator("#ts-action").inner_text()

            page.evaluate("() => window.__turbosparx_show_study_answer('Q7', '4', 'cm')")
            study_card = page.locator("#ts-study-card")
            assert study_card.is_visible()
            assert page.locator("#ts-study-code").inner_text().strip() == "· Q7"
            assert page.locator("#ts-study-answer").inner_text().strip() == "4 cm"

            page.evaluate("() => window.__turbosparx_update_hud({current_code: 'Q8'})")
            assert study_card.is_hidden()

            page.evaluate("() => window.__turbosparx_update_hud({queue_mode: false, queue_total: 0})")
            assert queue_card.is_hidden()
        finally:
            context.close()


def test_ui_smoke_v151_changelog_reopen_and_version_history(ui_env):
    _save_ui_ai_config()
    httpd, base_url, thread = _start_ui_server(ui_env)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                _open_settings(page)
                page.locator("#tab-btn-storage").click()
                chip = page.locator("#update-version-chip")
                chip.wait_for(state="visible")
                assert chip.inner_text().strip() == "v" + bot.APP_VERSION
                assert chip.get_attribute("aria-label") == "View changelog for v" + bot.APP_VERSION
                assert chip.evaluate("el => getComputedStyle(el).color") == "rgb(149, 149, 149)"
                chip.click()
                modal = page.locator("#changelog-modal.open")
                modal.wait_for(state="visible")
                assert "v" + bot.APP_VERSION in page.locator("#changelog-title").inner_text()
                assert "macos" in page.locator("#changelog-notes").inner_text().lower()
                assert page.locator("#changelog-version").is_hidden()
                version_select = page.locator("#changelog-version-select")
                assert version_select.is_visible()
                assert version_select.input_value() == bot.APP_VERSION
                labels = version_select.locator("option").all_text_contents()
                assert len(labels) >= 10
                assert labels[0] == "v" + bot.APP_VERSION + " (current)"
                assert "v1.5.4" in labels and "v1.5.3" in labels and "v1.5.2" in labels and "v1.5.1" in labels and "v1.5.0" in labels and "v1.4.7" in labels
                assert page.locator("#changelog-versions").count() == 0
                assert page.locator(".changelog-version-btn").count() == 0
                assert version_select.evaluate("el => getComputedStyle(el).color") == "rgb(208, 208, 208)"
                version_select.select_option("1.5.0")
                assert "v1.5.0" in page.locator("#changelog-title").inner_text()
                assert version_select.input_value() == "1.5.0"
                assert "check-again" in page.locator("#changelog-notes").inner_text().lower()

                page.locator("#changelog-dismiss").click()
                modal.wait_for(state="hidden")

                page.locator("#btn-open-changelog").click()
                modal.wait_for(state="visible")
                assert "v" + bot.APP_VERSION in page.locator("#changelog-title").inner_text()
                assert version_select.input_value() == bot.APP_VERSION
                assert page.locator("#changelog-notes li").first.is_visible()
                page.locator("#changelog-close-x").click()
                modal.wait_for(state="hidden")
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v152_brand_link_and_model_fade(ui_env):
    _save_ui_ai_config()
    config = bot.load_ai_config()
    models = [
        {"id": f"gemini-3.{index}-flash", "name": f"Gemini 3.{index} Flash", "vision": True}
        for index in range(12)
    ]
    config["providers"]["gemini"]["models"] = models
    config["model_order"] = [
        {"provider": "gemini", "model": item["id"], "name": item["name"]}
        for item in models[:6]
    ]
    bot.save_ai_config(config)
    home_calls = []

    def fake_home_open(preference):
        home_calls.append(preference)
        return {"ok": True, "browser": preference, "url": bot.HOME_PAGE_URL, "new_tab": True, "message": "Opened."}

    httpd, base_url, thread = _start_ui_server(ui_env, home_opener=fake_home_open)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                brand = page.locator("a.sidebar-brand")
                assert brand.get_attribute("href") == "https://x3studios.github.io/home/"
                assert brand.get_attribute("target") == "_blank"
                assert brand.locator(".brand-title").inner_text().strip() == "TurboSparx"
                assert brand.evaluate("el => getComputedStyle(el).textDecorationLine") == "none"
                brand.click()
                assert _wait_until(lambda: len(home_calls) == 1)
                assert home_calls == ["auto"]
                assert page.url == base_url

                _open_settings(page)
                metrics = page.evaluate(
                    """() => {
                        const list = document.getElementById('model-list');
                        const wrap = document.getElementById('model-list-wrap');
                        const row = list.querySelector('.model-opt');
                        const wrapRect = wrap.getBoundingClientRect();
                        const rowRect = row.getBoundingClientRect();
                        const before = getComputedStyle(wrap, '::before');
                        const after = getComputedStyle(wrap, '::after');
                        return {
                            scrollable: list.scrollHeight > list.clientHeight,
                            scrollbar: list.offsetWidth - list.clientWidth,
                            cssScrollbar: parseFloat(getComputedStyle(wrap).getPropertyValue('--model-list-scrollbar')) || 0,
                            offset: wrapRect.right - rowRect.right,
                            beforeRight: parseFloat(before.right),
                            afterRight: parseFloat(after.right),
                            hasBottom: wrap.classList.contains('has-scroll-bottom')
                        };
                    }"""
                )
                assert metrics["scrollable"]
                assert metrics["scrollbar"] >= 0
                assert abs(metrics["cssScrollbar"] - metrics["scrollbar"]) <= 0.5
                fade_right = metrics["scrollbar"] + 4
                assert metrics["offset"] >= fade_right - 1
                assert abs(metrics["beforeRight"] - fade_right) <= 1.0
                assert abs(metrics["afterRight"] - fade_right) <= 1.0
                assert metrics["hasBottom"]

                # A classic 17px scrollbar pushes the fade 17px left of the wrap edge.
                classic_metrics = page.evaluate(
                    """() => {
                        const list = document.getElementById('model-list');
                        const wrap = document.getElementById('model-list-wrap');
                        Object.defineProperty(list, 'offsetWidth', { configurable: true, get: () => 300 });
                        Object.defineProperty(list, 'clientWidth', { configurable: true, get: () => 283 });
                        updateModelListFade();
                        const result = {
                            cssScrollbar: getComputedStyle(wrap).getPropertyValue('--model-list-scrollbar').trim(),
                            beforeRight: parseFloat(getComputedStyle(wrap, '::before').right),
                            afterRight: parseFloat(getComputedStyle(wrap, '::after').right)
                        };
                        delete list.offsetWidth;
                        delete list.clientWidth;
                        updateModelListFade();
                        return result;
                    }"""
                )
                assert classic_metrics["cssScrollbar"] == "17px"
                assert abs(classic_metrics["beforeRight"] - 21.0) <= 0.5
                assert abs(classic_metrics["afterRight"] - 21.0) <= 0.5

                page.locator("#model-list").evaluate("el => { el.scrollTop = el.scrollHeight; }")
                page.wait_for_function(
                    "() => document.getElementById('model-list-wrap').classList.contains('has-scroll-top')"
                )
                top_metrics = page.evaluate(
                    """() => {
                        const list = document.getElementById('model-list');
                        const wrap = document.getElementById('model-list-wrap');
                        const row = list.querySelector('.model-opt');
                        return {
                            offset: wrap.getBoundingClientRect().right - row.getBoundingClientRect().right,
                            beforeRight: parseFloat(getComputedStyle(wrap, '::before').right)
                        };
                    }"""
                )
                assert abs(top_metrics["beforeRight"] - top_metrics["offset"]) <= 1.0
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v153_brand_window_and_schedule_duplicates(ui_env):
    _save_ui_ai_config()
    sync_calls = []
    home_calls = []

    def fake_sync(schedules, old_schedules):
        sync_calls.append((schedules, old_schedules))
        return {"ok": True, "message": "Scheduled tasks updated."}

    def fake_home_open(preference):
        home_calls.append(preference)
        return {"ok": True, "browser": preference, "url": bot.HOME_PAGE_URL, "new_tab": True, "message": "Opened."}

    httpd, base_url, thread = _start_ui_server(
        ui_env, schedule_registrar=fake_sync, home_opener=fake_home_open
    )
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                brand = page.locator("a.sidebar-brand")
                assert brand.get_attribute("href") == "https://x3studios.github.io/home/"
                assert brand.get_attribute("target") == "_blank"
                page.evaluate(
                    """() => {
                        window.__tsOpenCalls = [];
                        window.open = (...args) => { window.__tsOpenCalls.push(args); return null; };
                    }"""
                )
                brand.click()
                assert _wait_until(lambda: len(home_calls) == 1)
                assert home_calls == ["auto"]
                assert page.evaluate("() => window.__tsOpenCalls") == []
                assert page.url == base_url

                _open_settings(page)
                rows = page.locator("#schedule-list .schedule-row")
                schedule_status = page.locator("#schedule-status")
                add = page.locator("#btn-add-schedule")

                def day(number):
                    return page.locator(f'.schedule-day[data-day="{number}"]')

                day(1).check()
                add.click()
                rows.first.wait_for(state="visible")
                assert rows.count() == 1
                assert "Added" in schedule_status.inner_text()
                # The same day and time cannot be picked twice.
                add.click()
                assert rows.count() == 1
                assert "already scheduled" in schedule_status.inner_text().lower()
                assert "Mon at 18:00" in schedule_status.inner_text()
                # The same time on another day is allowed.
                day(1).uncheck()
                day(2).check()
                add.click()
                assert rows.count() == 2
                assert "Added" in schedule_status.inner_text()
                # Another time on the same day is allowed.
                page.locator("#schedule-time-display").click()
                page.locator('.schedule-time-preset[data-schedule-preset="21:00"]').click()
                page.locator("#schedule-time-done").click()
                add.click()
                assert rows.count() == 3
                # A partially overlapping day and time is blocked too.
                page.locator("#schedule-time-display").click()
                page.locator('.schedule-time-preset[data-schedule-preset="18:00"]').click()
                page.locator("#schedule-time-done").click()
                day(2).uncheck()
                day(1).check()
                day(3).check()
                add.click()
                assert rows.count() == 3
                assert "already scheduled" in schedule_status.inner_text().lower()
                assert "Mon at 18:00" in schedule_status.inner_text()
                # Saving keeps the three unique schedules and syncs them once.
                page.locator("#btn-save-schedules").click()
                page.wait_for_function(
                    "() => document.getElementById('schedule-status').textContent.includes('Scheduled tasks updated.')"
                )
                saved = bot.load_profiles_store()["schedules"]
                assert [(item["time"], item["days"]) for item in saved] == [
                    ("18:00", [1]),
                    ("18:00", [2]),
                    ("21:00", [2]),
                ]
                assert len(sync_calls) == 1
                assert [item["id"] for item in sync_calls[0][0]] == [item["id"] for item in saved]
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)


def test_ui_smoke_v154_brand_click_uses_preferred_browser_without_window_open(ui_env):
    _save_ui_ai_config()
    ui_env["preferred_browser"] = "chrome"
    bot.save_profiles_store(ui_env)
    home_calls = []

    def fake_home_open(preference):
        home_calls.append(preference)
        return {
            "ok": True,
            "browser": preference,
            "browser_id": preference,
            "url": bot.HOME_PAGE_URL,
            "new_tab": False,
            "new_window": True,
            "message": f"Opened the TurboSparx home page in {preference}.",
        }

    httpd, base_url, thread = _start_ui_server(ui_env, home_opener=fake_home_open)
    try:
        with _playwright_browser() as browser:
            context, page = _open_loaded_page(browser, base_url, 1366, 768, 1.0)
            try:
                brand = page.locator("a.sidebar-brand")
                assert brand.get_attribute("href") == "https://x3studios.github.io/home/"
                assert brand.get_attribute("target") == "_blank"
                page.evaluate(
                    """() => {
                        window.__tsOpenCalls = [];
                        window.open = (...args) => { window.__tsOpenCalls.push(args); return null; };
                    }"""
                )
                requests = []
                page.on(
                    "request",
                    lambda req: requests.append((req.method, req.url))
                    if "/api/open_home" in req.url else None,
                )
                brand.click()
                assert _wait_until(lambda: len(home_calls) == 1)
                assert home_calls == ["chrome"]
                assert page.evaluate("() => window.__tsOpenCalls") == []
                assert page.url == base_url
                assert any(method == "POST" and url.endswith("/api/open_home") for method, url in requests)

                # A backend failure shows a clear error and never opens an app-sized window.
                page.route(
                    "**/api/open_home",
                    lambda route: route.fulfill(
                        status=400,
                        content_type="application/json",
                        body='{"ok": false, "error": "Could not find a browser."}',
                    ),
                )
                brand.click()
                page.wait_for_function(
                    "() => document.getElementById('toast').textContent.includes('Could not find a browser.')"
                )
                assert "Could not find a browser." in page.locator("#toast").inner_text()
                assert page.evaluate("() => window.__tsOpenCalls") == []
                assert page.url == base_url
                assert len(home_calls) == 1

                # The same error is visible on Settings and on pages without a header toast.
                _open_settings(page)
                brand.click()
                page.wait_for_function(
                    "() => document.getElementById('settings-toast').textContent.includes('Could not find a browser.')"
                )
                assert page.evaluate("() => window.__tsOpenCalls") == []
                page.locator("#btn-history-page").click()
                brand.click()
                fixed_toast = page.locator("#home-open-toast")
                fixed_toast.wait_for(state="visible")
                assert "Could not find a browser." in fixed_toast.inner_text()
                assert page.evaluate("() => window.__tsOpenCalls") == []
                assert page.url == base_url
            finally:
                context.close()
    finally:
        _stop_ui_server(httpd, thread)
