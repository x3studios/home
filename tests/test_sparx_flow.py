"""Behavioural tests for the Sparx login flow, 75% zoom and interruption recovery.

These tests never launch a browser or contact Sparx: page objects are small
in-memory fakes, so the state-driven login, cookie acceptance, school picker,
single-submit guard and click-recovery helpers are exercised deterministically.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]
INVALID_MSG = "The credentials you provided are invalid. Please check your username or password."
CONTINUE_SELECTOR = (
    "button:visible:has-text('Continue'), [role='button']:visible:has-text('Continue'), "
    "button:visible:has-text('Confirm'), button:visible:has-text('Next')"
)


def _bot_source() -> str:
    return (ROOT / "TurboSparx" / "app" / "turbosparx_bot.py").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# In-memory page / locator fakes
# ---------------------------------------------------------------------------


class FakeLocator:
    def __init__(self, page, selector="", *, exists=True, visible=False, enabled=False, text=""):
        self.page = page
        self.selector = selector
        self.exists = exists
        self.visible = visible
        self.enabled = enabled
        self.text = text
        self.value = ""
        self.detached = False
        self.state = None
        self.on_click = None
        self.on_key = None
        self.on_typed = None
        self.raise_on_click = False
        self.click_calls = []
        self.keys = []
        self.typed = []

    @property
    def first(self):
        return self

    def nth(self, index):
        return self

    async def count(self):
        return 1 if (self.exists and not self.detached) else 0

    async def is_visible(self, timeout=None):
        return bool(self.exists and self.visible and not self.detached)

    async def inner_text(self, timeout=None):
        if self.detached:
            raise RuntimeError("element detached")
        return self.text

    async def input_value(self, timeout=None):
        return self.value

    async def scroll_into_view_if_needed(self, timeout=None):
        return None

    async def _fire(self, hook):
        if hook is None:
            return
        result = hook(self)
        if asyncio.iscoroutine(result):
            await result

    async def click(self, position=None, timeout=None, force=False):
        self.click_calls.append({"position": position, "timeout": timeout, "force": force})
        await self._fire(self.on_click)
        if self.raise_on_click:
            raise RuntimeError("click intercepted")

    async def press(self, key, timeout=None):
        self.keys.append(key)
        if key == "Backspace" and self.value:
            self.value = self.value[:-1]
        await self._fire(self.on_key)

    async def press_sequentially(self, text, delay=None):
        self.typed.append(text)
        self.value += text
        await self._fire(self.on_typed)

    async def fill(self, text, timeout=None):
        self.value = text

    async def evaluate(self, script, arg=None):
        if "isConnected" in script:
            if self.detached or self.state is None:
                return None
            state = dict(self.state)
            state["url"] = self.page.url
            return state
        if "pointerEvents" in script:
            return bool(self.exists and self.visible and self.enabled and not self.detached)
        if "el.click()" in script:
            self.click_calls.append({"dom": True})
            await self._fire(self.on_click)
            return None
        raise RuntimeError("unexpected locator script")


class FakePage:
    def __init__(self, url="https://maths.sparx-learning.com/", body=""):
        self.url = url
        self.body = body
        self.frames = []
        self.closed = False
        self.selector_map = {}
        self.selector_log = []
        self.evaluated = []
        self.goto_calls = []
        self.goto_timeouts = []
        self.goto_failures = []
        self.ready_state = None
        self.listeners = {}
        self.on_wait = None
        self.marked = FakeLocator(self, "[data-ts-click='1']", visible=True)
        self.marked.state = {"visible": True, "expanded": None, "text": ""}

    def register(self, selector, locator):
        locator.page = self
        self.selector_map[selector] = locator
        return locator

    def locator(self, selector):
        self.selector_log.append(selector)
        if selector == "[data-ts-click='1']":
            return self.marked
        locator = self.selector_map.get(selector)
        if locator is not None:
            return locator
        return FakeLocator(self, selector, exists=False)

    async def inner_text(self, selector, timeout=None):
        if selector == "body":
            return self.body
        locator = self.selector_map.get(selector)
        if locator is None:
            raise RuntimeError("no such element")
        return await locator.inner_text()

    async def wait_for_timeout(self, ms):
        await asyncio.sleep(0)
        if self.on_wait:
            hook, self.on_wait = self.on_wait, None
            hook()

    async def evaluate(self, script, arg=None):
        self.evaluated.append(script)
        if "readyState" in script:
            return self.ready_state
        return False

    async def goto(self, url, wait_until=None, timeout=None):
        self.goto_calls.append(url)
        self.goto_timeouts.append(timeout)
        if self.goto_failures:
            failure = self.goto_failures.pop(0)
            if failure:
                raise RuntimeError(failure)
        self.url = url

    def is_closed(self):
        return self.closed

    def on(self, event, handler):
        self.listeners.setdefault(event, []).append(handler)

    def remove_listener(self, event, handler):
        handlers = self.listeners.get(event, [])
        if handler in handlers:
            handlers.remove(handler)

    def emit(self, event, *args):
        for handler in list(self.listeners.get(event, [])):
            handler(*args)


def _make_bot(tmp_path, monkeypatch, cfg=None):
    monkeypatch.setattr(bot, "RUNTIME_DIR", tmp_path)
    monkeypatch.setattr(bot, "FLOW_CHECKPOINT_FILE", tmp_path / "flow_checkpoint.json")
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    obj = object.__new__(bot.SparxBot)
    obj.cfg = {"school": "tibhs", "username": "pupil01", "password": "correcthorse"}
    if cfg:
        obj.cfg.update(cfg)
    obj.profile_name = "Test"
    obj.terminate_requested = False
    obj.paused = False
    obj.login_complete = False
    obj._login_blocked_error = ""
    obj._login_submit_at = 0.0
    obj._login_submit_sig = None
    obj._pending_action = None
    obj._flow_checkpoint = {}
    obj.hud = []

    async def hud(page, action=""):
        obj.hud.append(action)

    async def noop(page, *args, **kwargs):
        return None

    obj._update_hud = hud
    obj._wait_if_paused = noop
    return obj


def _auth_page(body="Log in as a student or teacher"):
    page = FakePage(url="https://auth.sparx-learning.com/oauth2/auth?client_id=sparx-learning", body=body)
    user = page.register("#username", FakeLocator(page, "#username", visible=True, enabled=True))
    password = page.register("#password", FakeLocator(page, "#password", visible=True, enabled=True))
    login = page.register(
        "button.login-button[type='submit']",
        FakeLocator(page, "button.login-button[type='submit']", visible=True, enabled=False, text="Log in"),
    )
    error = page.register("div.error:visible", FakeLocator(page, "div.error:visible", visible=False, text=""))
    return page, user, password, login, error


def _reject_on_click(error, msg=INVALID_MSG):
    def handler(locator):
        error.visible = True
        error.text = msg

    return handler


# ---------------------------------------------------------------------------
# Zoom (75%) and browser launch
# ---------------------------------------------------------------------------


def test_page_zoom_is_75_percent_for_every_os_scale(monkeypatch):
    assert bot.PAGE_ZOOM == 0.75
    for os_scale, expected in ((1.0, 0.75), (1.25, 0.94), (1.5, 1.12), (2.0, 1.5), (0.5, 0.5)):
        monkeypatch.setattr(bot, "get_windows_dpi_scale", lambda s=os_scale: s)
        assert bot.get_target_device_scale_factor() == expected
    assert "75% zoom" in bot.get_target_device_scale_factor.__doc__


def test_firefox_browser_uses_75_percent_device_pixel_pref(monkeypatch):
    launched = {}

    class FakeFirefox:
        async def launch(self, **kwargs):
            launched.update(kwargs)
            return "firefox-browser"

    fake_pw = type("FakePW", (), {"firefox": FakeFirefox()})()
    obj = object.__new__(bot.SparxBot)
    obj.cfg = {"browser_id": "firefox", "browser_path": "C:/Program Files/Firefox/firefox.exe"}
    monkeypatch.setattr(bot, "get_target_device_scale_factor", lambda: 0.75)
    monkeypatch.setattr(bot, "get_windows_work_area", lambda: (0, 0, 1920, 1040))
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    assert asyncio.run(obj._launch_browser(fake_pw)) == "firefox-browser"
    assert launched["firefox_user_prefs"] == {"layout.css.devPixelsPerPx": "0.75"}
    assert launched["executable_path"] == "C:/Program Files/Firefox/firefox.exe"
    assert launched["headless"] is False
    assert launched["args"] == ["--new-window"]
    assert "--force-device-scale-factor=0.75" not in launched["args"]


def test_chromium_browser_opens_maximized_at_75_percent_not_fullscreen(monkeypatch):
    launched = {}

    class FakeChromium:
        async def launch(self, **kwargs):
            launched.update(kwargs)
            return "chromium-browser"

    fake_pw = type("FakePW", (), {"chromium": FakeChromium()})()
    obj = object.__new__(bot.SparxBot)
    obj.cfg = {"browser_id": "chromium", "browser_path": None}
    monkeypatch.setattr(bot, "get_windows_dpi_scale", lambda: 1.0)
    monkeypatch.setattr(bot, "get_windows_work_area", lambda: (0, 0, 1920, 1040))
    monkeypatch.setattr(bot, "browser_playwright_channel", lambda *args: None)
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    assert asyncio.run(obj._launch_browser(fake_pw)) == "chromium-browser"
    assert launched["args"] == ["--start-maximized", "--force-device-scale-factor=0.75"]
    assert not any("fullscreen" in arg or "kiosk" in arg for arg in launched["args"])


# ---------------------------------------------------------------------------
# DOM contract / source invariants
# ---------------------------------------------------------------------------


def test_sparx_dom_contract_matches_verified_live_login_page():
    src = _bot_source()
    assert bot.COOKIE_ACCEPT_SELECTORS[0] == "#cookiescript_accept"
    assert "cookiescript_accept_all" in src
    assert bot.SCHOOL_OPTION_SELECTORS[0] == "[class*='SchoolResult_']:visible"
    # The wrapper element `_SelectSchoolResults_<hash>` must never match.
    assert "SchoolResult' i" not in src
    assert "[class*='SchoolResult']" not in src
    assert "#username" in bot.USERNAME_INPUT_SELECTORS
    assert "#password" in bot.PASSWORD_INPUT_SELECTORS
    assert bot.LOGIN_BUTTON_SELECTORS[0] == "button.login-button[type='submit']"
    assert "layout.css.devPixelsPerPx" in src
    assert '"firefox_user_prefs": {"layout.css.devPixelsPerPx": f"{target_dsf:.2f}"}' in src
    assert bot.FLOW_CHECKPOINT_FILE.name == "flow_checkpoint.json"
    assert src.index("await self._recover_previous_checkpoint(page)") < src.index("await self._login(page)")


def test_interface_sound_engine_is_removed_and_validation_feedback_stays_visual():
    ui = (ROOT / "TurboSparx" / "app" / "launcher_ui.py").read_text(encoding="utf-8")
    for removed in (
        "const Sound",
        "AudioContext",
        "webkitAudioContext",
        "createOscillator",
        "createGain",
        "createDynamicsCompressor",
        "MASTER_GAIN",
        "btn-sound-toggle",
        "sound-toggle-label",
        "renderSoundToggle",
        "Sound.",
        "turbosparx.sound",
        "sound-waves",
        "sawtooth",
        "noiseBuffer",
    ):
        assert removed not in ui, removed
    assert "function shakeField(el)" in ui
    assert "function setFieldInvalid(input, invalid, opts = {})" in ui
    assert "if (!opts.silent) shakeField(input);" in ui
    assert "tsUserActive = true" in ui
    assert "shakeField(input)" in ui


# ---------------------------------------------------------------------------
# Login state detection
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url, body, expected",
    [
        ("https://selectschool.sparx-learning.com/?app=sparx_learning", "Select your school", "select_school"),
        ("https://maths.sparx-learning.com/", "Please select your school below", "select_school"),
        ("https://auth.sparx-learning.com/oauth2/auth?client_id=sparx-learning", "Log in as a student", "auth"),
        ("https://maths.sparx-learning.com/", "Log in as a student or teacher", "auth"),
        ("https://maths.sparx-learning.com/", "Log in to Sparx Maths", "landing"),
        ("https://app.sparx-learning.com/student/homework", "Homework", "homework"),
        ("https://maths.sparx-learning.com/", "Homework due Friday, 100% completed", "homework"),
        ("https://app.sparx-learning.com/student/dashboard", "My Homework", "app"),
        ("https://example.com/", "Nothing to see here", "other"),
    ],
)
def test_login_page_state_detects_each_stage(url, body, expected):
    page = FakePage(url=url, body=body)
    obj = object.__new__(bot.SparxBot)
    state, info = asyncio.run(obj._login_page_state(page))
    assert state == expected
    assert info["url"] == url


def test_login_page_state_accepts_saved_school_cookie_over_auth_host():
    page = FakePage(url="https://auth.sparx-learning.com/oauth2/auth", body="Select your school to continue")
    obj = object.__new__(bot.SparxBot)
    state, _ = asyncio.run(obj._login_page_state(page))
    assert state == "select_school"


# ---------------------------------------------------------------------------
# Flow checkpoints / interruption recovery
# ---------------------------------------------------------------------------


def test_flow_checkpoint_round_trip_and_pending_flag(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="https://auth.sparx-learning.com/oauth2/auth?client_id=sparx-learning")
    checkpoint_file = tmp_path / "flow_checkpoint.json"

    data = obj._begin_action("login:submit", "Click the Log in button", page)
    assert data["pending"] is True
    on_disk = json.loads(checkpoint_file.read_text(encoding="utf-8"))
    assert on_disk["version"] == bot.APP_VERSION
    assert on_disk["profile"] == "Test"
    assert on_disk["step"] == "login:submit"
    assert on_disk["action"] == "Click the Log in button"
    assert on_disk["pending"] is True
    assert on_disk["url"] == page.url
    assert obj._load_flow_checkpoint()["step"] == "login:submit"
    assert list(tmp_path.glob("*.tmp")) == []

    done = obj._finish_action("session:ready", "done")
    assert done["pending"] is False
    assert obj._pending_action is None
    assert obj._load_flow_checkpoint()["pending"] is False
    assert obj._load_flow_checkpoint()["step"] == "session:ready"

    # A missing or corrupted checkpoint never raises and reads as empty.
    checkpoint_file.write_text("{not json", encoding="utf-8")
    assert obj._load_flow_checkpoint() == {}
    checkpoint_file.unlink()
    assert obj._load_flow_checkpoint() == {}


def test_recover_previous_checkpoint_reports_only_pending_actions(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    logged = []
    monkeypatch.setattr(bot, "add_live_log", lambda msg, level="info": logged.append((level, msg)))
    obj._begin_action("login:select_school", "Search school 'tibhs'")
    page = FakePage()
    asyncio.run(obj._recover_previous_checkpoint(page))
    assert "Recovering interrupted action..." in obj.hud
    assert any(
        level == "info" and "Recovering interrupted step: login:select_school" in msg and "Search school 'tibhs'" in msg
        for level, msg in logged
    )

    obj._finish_action("session:ready", "Logged in")
    obj.hud.clear()
    logged.clear()
    asyncio.run(obj._recover_previous_checkpoint(page))
    assert obj.hud == []
    assert logged == []


# ---------------------------------------------------------------------------
# Click recovery
# ---------------------------------------------------------------------------


def test_action_took_effect_detects_any_real_change():
    base = {"visible": True, "expanded": "false", "text": "Latest homework", "url": "https://app/student/homework"}
    took = bot.SparxBot._action_took_effect
    assert took(base, dict(base)) is False
    assert took(base, None) is True
    assert took(None, dict(base)) is True
    assert took(base, dict(base, visible=False)) is True
    assert took(base, dict(base, expanded="true")) is True
    assert took(base, dict(base, text="Latest homework - 40%")) is True
    assert took(base, dict(base, url="https://app/student/task/1")) is True


def test_click_marked_target_retries_only_when_first_click_had_no_effect(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(bot, "add_live_log", lambda msg, level="info": logs.append((level, msg)))
    page = FakePage(url="https://app.sparx-learning.com/student/homework")
    marked = page.marked
    marked.state = {"visible": True, "expanded": "false", "text": "Latest homework"}

    def on_click(locator):
        if len(locator.click_calls) == 2:
            locator.state = dict(locator.state, expanded="true")

    marked.on_click = on_click
    ok = asyncio.run(
        obj._click_marked_target(
            page,
            position={"x": 12, "y": 8},
            action_name="Open latest homework",
            detail="Latest homework",
            wait_ms=10,
            attempts=3,
        )
    )
    assert ok is True
    assert len(marked.click_calls) == 2
    assert marked.click_calls[0]["position"] == {"x": 12, "y": 8}
    assert any("retrying (2/3): Open latest homework" in msg for _level, msg in logs)
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "Open latest homework"
    assert saved["pending"] is False
    assert obj._pending_action is None
    assert any("removeAttribute('data-ts-click')" in script for script in page.evaluated)


def test_click_marked_target_never_reclicks_after_navigation(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="https://app.sparx-learning.com/student/homework")
    page.marked.state = {"visible": True, "expanded": None, "text": "Open"}

    def on_click(locator):
        page.url = "https://app.sparx-learning.com/student/task/1"

    page.marked.on_click = on_click
    ok = asyncio.run(obj._click_marked_target(page, action_name="Open next task", wait_ms=50, attempts=3))
    assert ok is True
    assert len(page.marked.click_calls) == 1
    assert obj._pending_action is None


def test_click_marked_target_treats_detached_target_as_done(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="https://app.sparx-learning.com/student/homework")
    page.marked.state = {"visible": True, "expanded": None, "text": "Continue homework"}
    page.marked.on_click = lambda locator: setattr(locator, "detached", True)
    ok = asyncio.run(obj._click_marked_target(page, action_name="Open My Homework", wait_ms=50, attempts=3))
    assert ok is True
    assert len(page.marked.click_calls) == 1


def test_click_marked_target_without_marked_element_is_a_noop(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage()
    page.marked.detached = True
    ok = asyncio.run(obj._click_marked_target(page))
    assert ok is False
    assert page.marked.click_calls == []
    assert not (tmp_path / "flow_checkpoint.json").exists()


def test_click_marked_target_reports_no_effect_after_all_attempts(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="https://app.sparx-learning.com/student/homework")
    page.marked.state = {"visible": True, "expanded": None, "text": "Stuck button"}
    ok = asyncio.run(
        obj._click_marked_target(
            page,
            action_name="Open My Homework",
            detail="My Homework",
            wait_ms=10,
            attempts=2,
        )
    )
    assert ok is False
    assert len(page.marked.click_calls) == 2
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "Open My Homework"
    assert saved["pending"] is False
    assert "no effect after 2 attempts" in saved["action"]
    assert obj._pending_action is None


def test_safe_click_clicks_once_when_click_succeeds(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    btn = FakeLocator(FakePage(), visible=True, enabled=True)
    assert asyncio.run(obj._safe_click(btn)) is True
    assert btn.click_calls == [{"position": None, "timeout": 3500, "force": False}]


def test_safe_click_does_not_reclick_after_target_detaches(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    btn = FakeLocator(FakePage(), visible=True, enabled=True)

    def detach_then_fail(locator):
        locator.detached = True
        locator.visible = False
        locator.raise_on_click = True

    btn.on_click = detach_then_fail
    assert asyncio.run(obj._safe_click(btn)) is True
    assert len(btn.click_calls) == 1
    assert not any(call.get("force") or call.get("dom") for call in btn.click_calls)


def test_safe_click_retries_still_enabled_target_with_force_then_dom_click(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    btn = FakeLocator(FakePage(), visible=True, enabled=True)
    btn.raise_on_click = True
    assert asyncio.run(obj._safe_click(btn)) is True
    assert btn.click_calls == [
        {"position": None, "timeout": 3500, "force": False},
        {"position": None, "timeout": 2500, "force": True},
        {"dom": True},
    ]


def test_safe_click_gives_up_when_target_is_disabled(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    btn = FakeLocator(FakePage(), visible=True, enabled=False)
    btn.raise_on_click = True
    assert asyncio.run(obj._safe_click(btn)) is False
    assert len(btn.click_calls) == 1


# ---------------------------------------------------------------------------
# Cookie consent
# ---------------------------------------------------------------------------


def test_handle_cookies_clicks_cookiescript_accept_first(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage()
    accept = FakeLocator(page, "#cookiescript_accept", visible=True, enabled=True)
    page.register("#cookiescript_accept", accept)
    assert asyncio.run(obj._handle_cookies(page)) is True
    assert len(accept.click_calls) == 1
    assert page.selector_log[0] == "#cookiescript_accept"
    assert "Accepted cookies banner." in obj.hud


def test_handle_cookies_is_a_noop_without_a_banner(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage()
    assert asyncio.run(obj._handle_cookies(page)) is False
    assert obj.hud == []


# ---------------------------------------------------------------------------
# School picker
# ---------------------------------------------------------------------------


def _school_page():
    page = FakePage(url="https://selectschool.sparx-learning.com/?app=sparx_learning", body="Select your school")
    school_input = page.register(
        "input[placeholder*='school' i]:visible", FakeLocator(page, "school-input", visible=True, enabled=True)
    )
    option = page.register(
        "[class*='SchoolResult_']:visible",
        FakeLocator(page, "school-option", visible=True, enabled=True, text="The British International School"),
    )
    cont = page.register(CONTINUE_SELECTOR, FakeLocator(page, "continue", visible=True, enabled=True, text="Continue"))

    def go_auth():
        page.url = "https://auth.sparx-learning.com/oauth2/auth?client_id=sparx-learning"
        page.body = "Log in as a student or teacher"
        school_input.visible = False
        option.visible = False
        cont.visible = False

    cont.on_click = lambda locator: go_auth()
    return page, school_input, option, cont


def test_select_school_types_school_clicks_result_and_continues(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, school_input, option, cont = _school_page()
    ok = asyncio.run(obj._select_school(page))
    assert ok is True
    assert school_input.typed == ["tibhs"]
    assert len(option.click_calls) == 1
    assert len(cont.click_calls) == 1
    assert "Selected school." in obj.hud
    result_selectors = [s for s in page.selector_log if "SchoolResult" in s]
    assert result_selectors and set(result_selectors) == {"[class*='SchoolResult_']:visible"}
    assert not any("SelectSchoolResults" in s for s in page.selector_log)
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:continue_school"
    assert saved["pending"] is False
    assert "auth" in saved["action"]


def test_select_school_resumes_with_continue_when_school_already_chosen(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="https://selectschool.sparx-learning.com/?app=sparx_learning", body="Select your school")
    cont = page.register(CONTINUE_SELECTOR, FakeLocator(page, "continue", visible=True, enabled=True, text="Continue"))

    def go_auth():
        page.url = "https://auth.sparx-learning.com/oauth2/auth?client_id=sparx-learning"
        page.body = "Log in as a student or teacher"
        cont.visible = False

    cont.on_click = lambda locator: go_auth()
    ok = asyncio.run(obj._select_school(page))
    assert ok is True
    assert len(cont.click_calls) == 1
    assert not any("SchoolResult" in s for s in page.selector_log)
    assert not any("Entering school" in m for m in obj.hud)


def test_select_school_without_saved_school_is_skipped(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch, cfg={"school": ""})
    page, _school_input, _option, cont = _school_page()
    assert asyncio.run(obj._select_school(page)) is False
    assert cont.click_calls == []


# ---------------------------------------------------------------------------
# Login form (real key events, single submit, invalid credentials)
# ---------------------------------------------------------------------------


def test_submit_login_form_clicks_enabled_button_once_and_reports_invalid(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    password.on_typed = lambda locator: setattr(login, "enabled", True)
    login.on_click = _reject_on_click(error)

    result = asyncio.run(obj._submit_login_form(page))
    assert result == "invalid"
    assert user.value == "pupil01"
    assert password.value == "correcthorse"
    assert password.typed == ["correcthorse"]
    assert "Enter" not in password.keys
    assert login.click_calls == [{"position": None, "timeout": 3500, "force": False}]
    assert "Entering username..." in obj.hud
    assert "Entering password..." in obj.hud
    assert "Signing in with Sparx login..." in obj.hud
    assert not any("Submitting login with Enter" in m for m in obj.hud)
    assert obj._login_submit_sig == ("pupil01", "correcthorse")
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:submit"
    assert saved["pending"] is False
    assert saved["action"] == "Sparx rejected the saved credentials"


def test_submit_login_form_falls_back_to_enter_when_button_stays_disabled(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    monkeypatch.setattr(bot, "LOGIN_BUTTON_ENABLE_TIMEOUT_S", 0.2)
    page, user, password, login, error = _auth_page()

    def on_key(locator):
        if locator.keys and locator.keys[-1] == "Enter":
            error.visible = True
            error.text = INVALID_MSG

    password.on_key = on_key
    result = asyncio.run(obj._submit_login_form(page))
    assert result == "invalid"
    assert "Enter" in password.keys
    assert login.click_calls == []
    assert "Submitting login with Enter..." in obj.hud
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:submit_enter"
    assert saved["pending"] is False
    assert saved["action"] == "Sparx rejected the saved credentials"


def test_submit_login_form_enter_fallback_succeeds_when_page_leaves_auth(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    monkeypatch.setattr(bot, "LOGIN_BUTTON_ENABLE_TIMEOUT_S", 0.2)
    page, user, password, login, error = _auth_page()

    def on_key(locator):
        if locator.keys and locator.keys[-1] == "Enter":
            page.url = "https://app.sparx-learning.com/student/homework"
            page.body = "Homework due tomorrow"

    password.on_key = on_key
    result = asyncio.run(obj._submit_login_form(page))
    assert result == "success"
    assert login.click_calls == []
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:submit_enter"
    assert saved["pending"] is False
    assert saved["action"] == "Login submitted with Enter"


def test_submit_login_form_returns_success_when_sparx_navigates_away(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    password.on_typed = lambda locator: setattr(login, "enabled", True)

    def accept(locator):
        page.url = "https://app.sparx-learning.com/student/homework"
        page.body = "Homework due tomorrow"

    login.on_click = accept
    result = asyncio.run(obj._submit_login_form(page))
    assert result == "success"
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:submit"
    assert saved["pending"] is False
    assert saved["action"] == "Login accepted"


def test_submit_login_form_returns_invalid_without_typing_when_error_already_visible(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    error.visible = True
    error.text = INVALID_MSG
    result = asyncio.run(obj._submit_login_form(page))
    assert result == "invalid"
    assert user.typed == [] and password.typed == []
    assert login.click_calls == []


def test_submit_login_form_needs_both_credentials(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch, cfg={"username": "", "password": ""})
    page, user, password, login, error = _auth_page()
    result = asyncio.run(obj._submit_login_form(page))
    assert result == "incomplete"
    assert "Sparx login needs both a username and password." in obj.hud
    assert user.typed == [] and password.typed == []
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:form"
    assert saved["pending"] is False


def test_submit_login_form_never_types_username_without_password_field(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    password.visible = False  # password form has not rendered yet
    page.on_wait = lambda: setattr(page, "body", "Select your school")

    result = asyncio.run(obj._submit_login_form(page))
    assert result == "pending"
    assert user.typed == [] and user.value == ""
    assert login.click_calls == []
    assert not any("Entering username" in m for m in obj.hud)


def test_submit_login_form_does_not_resubmit_within_the_click_window(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    waited = []

    async def fake_wait(p, timeout_ms=9000):
        waited.append(timeout_ms)
        return "pending"

    monkeypatch.setattr(obj, "_wait_for_login_result", fake_wait)

    async def scenario():
        obj._login_submit_sig = ("pupil01", "correcthorse")
        obj._login_submit_at = asyncio.get_running_loop().time()
        return await obj._submit_login_form(page)

    assert asyncio.run(scenario()) == "pending"
    assert waited == [3500]
    assert user.typed == [] and password.typed == []
    assert login.click_calls == []


# ---------------------------------------------------------------------------
# _login / _mark_logged_in state machine
# ---------------------------------------------------------------------------


def test_login_marks_ready_when_sparx_already_shows_homework(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="https://maths.sparx-learning.com/", body="Homework due Friday")
    assert asyncio.run(obj._login(page)) is True
    assert page.goto_calls == [bot.SPARX_URL]
    assert obj.login_complete is True
    assert obj._login_blocked_error == ""
    assert "Signed in to Sparx." in obj.hud
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "session:ready"
    assert saved["pending"] is False


def test_login_reports_invalid_credentials_once_and_never_resubmits(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    errors = []
    monkeypatch.setattr(bot, "add_live_log", lambda msg, level="info": errors.append((level, msg)))
    page, user, password, login, error = _auth_page()
    error.visible = True
    error.text = INVALID_MSG

    assert asyncio.run(obj._login(page, initial_nav=False)) is False
    assert obj.login_complete is False
    assert obj._login_blocked_error == INVALID_MSG
    assert ("error", f"Login failed: {INVALID_MSG}") in errors
    assert f"Login failed: {INVALID_MSG}" in obj.hud
    assert "Opening Sparx Maths..." in obj.hud
    saved = obj._load_flow_checkpoint()
    assert saved["step"] == "login:manual_sign_in"
    assert saved["pending"] is False
    assert saved["action"] == INVALID_MSG
    assert user.typed == [] and password.typed == [] and login.click_calls == []

    # Calling the login flow again while the error is on screen must not hammer
    # the account or resubmit the rejected credentials.
    obj.hud.clear()
    assert asyncio.run(obj._login(page, initial_nav=False)) is False
    assert obj._login_blocked_error == INVALID_MSG
    assert user.typed == [] and password.typed == [] and login.click_calls == []
    assert obj.hud == ["Opening Sparx Maths...", f"Login failed: {INVALID_MSG}"]


# ---------------------------------------------------------------------------
# Slow Wi-Fi / slow PC adaptive waiting
# ---------------------------------------------------------------------------


def test_adaptive_timing_scales_waits_from_observed_latency():
    timing = bot.AdaptiveTiming()
    assert timing.factor == 1.0
    assert timing.ms(3500) == 3500
    assert timing.seconds(7.0) == 7.0

    timing.observe(6.0, reference_s=1.0)
    assert timing.factor == bot.ADAPTIVE_MAX_FACTOR
    assert timing.ms(1000) == 8000
    assert timing.ms(1000, maximum=5000) == 5000
    assert timing.seconds(2.0, minimum=1.0, maximum=60.0) == 16.0

    for _ in range(400):
        timing.observe(0.05, reference_s=1.0)
    assert timing.factor == 1.0

    timing.observe(3.0, reference_s=1.0)  # ratio 3 -> 1 + (3-1)*1.5 = 4
    assert timing.factor == 4.0


def test_safe_click_scales_click_timeouts_with_network_latency(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    obj._adaptive_timing().factor = 2.0
    btn = FakeLocator(FakePage(), visible=True, enabled=True)
    btn.raise_on_click = True
    assert asyncio.run(obj._safe_click(btn)) is True
    assert btn.click_calls == [
        {"position": None, "timeout": 7000, "force": False},
        {"position": None, "timeout": 5000, "force": True},
        {"dom": True},
    ]


def test_slow_body_read_is_reported_as_loading_and_waited_out(tmp_path, monkeypatch):
    class SlowLoadPage(FakePage):
        def __init__(self):
            super().__init__(url="https://maths.sparx-learning.com/", body="")
            self.ready_state = "loading"
            self.fail_reads = 2

        async def inner_text(self, selector, timeout=None):
            if selector == "body" and self.fail_reads > 0:
                self.fail_reads -= 1
                raise RuntimeError("body not ready")
            return await super().inner_text(selector, timeout)

        async def wait_for_timeout(self, ms):
            await super().wait_for_timeout(ms)
            if self.fail_reads == 0:
                self.ready_state = "complete"
                self.body = "Homework due Friday"

    obj = _make_bot(tmp_path, monkeypatch)
    page = SlowLoadPage()
    state, info = asyncio.run(obj._login_page_state(page))
    assert state == "other"
    assert info["loading"] is True
    state = asyncio.run(obj._wait_for_login_state(page, wanted=("homework",), timeout_ms=200))
    assert state == "homework"


def test_click_marked_target_waits_for_slow_loading_page_before_retrying(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(bot, "add_live_log", lambda msg, level="info": logs.append((level, msg)))

    class SlowPage(FakePage):
        def __init__(self):
            super().__init__(url="https://app.sparx-learning.com/student/homework")
            self.ready_state = "loading"
            self.waits = 0
            self.marked.state = {"visible": True, "expanded": "false", "text": "Latest homework"}

        async def wait_for_timeout(self, ms):
            self.waits += 1
            await asyncio.sleep(0.002)
            if self.waits >= 3:
                self.ready_state = "complete"
                self.marked.state = dict(self.marked.state, expanded="true")

    page = SlowPage()
    ok = asyncio.run(
        obj._click_marked_target(
            page, action_name="Open latest homework", detail="Latest homework", wait_ms=10, attempts=3
        )
    )
    assert ok is True
    assert len(page.marked.click_calls) == 1
    assert any("still loading on this connection" in msg for _lvl, msg in logs)
    assert not any("had no effect" in msg for _lvl, msg in logs)
    saved = obj._load_flow_checkpoint()
    assert saved["pending"] is False
    assert "still loading" not in saved["action"]


def test_click_marked_target_never_reclicks_while_load_stays_in_flight(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    monkeypatch.setattr(bot, "ACTION_MAX_BUSY_WAIT_S", 0.02)
    page = FakePage(url="https://app.sparx-learning.com/student/homework")
    page.ready_state = "loading"
    page.marked.state = {"visible": True, "expanded": "false", "text": "Latest homework"}

    async def slow_wait(ms):
        await asyncio.sleep(0.005)

    page.wait_for_timeout = slow_wait
    ok = asyncio.run(
        obj._click_marked_target(
            page, action_name="Open latest homework", detail="Latest homework", wait_ms=10, attempts=3
        )
    )
    assert ok is True
    assert len(page.marked.click_calls) == 1
    saved = obj._load_flow_checkpoint()
    assert saved["pending"] is False
    assert "still loading" in saved["action"]


def test_click_marked_target_waits_for_in_flight_navigation_request(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)

    class FakeRequest:
        def is_navigation_request(self):
            return True

    class NavPage(FakePage):
        def __init__(self):
            super().__init__(url="https://app.sparx-learning.com/student/homework")
            self.ready_state = "complete"
            self.req = FakeRequest()
            self.request_started = False
            self.waits = 0
            self.marked.state = {"visible": True, "expanded": None, "text": "Open task"}

        async def wait_for_timeout(self, ms):
            self.waits += 1
            await asyncio.sleep(0.002)
            if self.waits == 2:
                self.emit("requestfinished", self.req)
                self.marked.state = dict(self.marked.state, text="Opened task")

    page = NavPage()

    def on_click(locator):
        page.request_started = True
        page.emit("request", page.req)

    page.marked.on_click = on_click
    ok = asyncio.run(obj._click_marked_target(page, action_name="Open next task", wait_ms=10, attempts=3))
    assert ok is True
    assert page.request_started is True
    assert len(page.marked.click_calls) == 1
    saved = obj._load_flow_checkpoint()
    assert saved["pending"] is False
    assert "still loading" not in saved["action"]
    assert all(handlers == [] for handlers in page.listeners.values())


def test_goto_with_retry_retries_failed_load_and_stops_on_success(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    logs = []
    monkeypatch.setattr(bot, "add_live_log", lambda msg, level="info": logs.append((level, msg)))
    page = FakePage(url="about:blank", body="")
    page.goto_failures = ["Page.goto: Timeout 35000ms exceeded.", ""]
    ok, err = asyncio.run(obj._goto_with_retry(page, bot.SPARX_URL, timeout_ms=1000, attempts=3))
    assert ok is True and err == ""
    assert page.goto_calls == [bot.SPARX_URL, bot.SPARX_URL]
    assert any("did not load yet" in msg for _lvl, msg in logs)
    assert obj._adaptive_timing().samples >= 2


def test_goto_with_retry_gives_up_after_bounded_attempts(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="about:blank", body="")
    page.goto_failures = [
        "ERR_INTERNET_DISCONNECTED",
        "ERR_INTERNET_DISCONNECTED",
        "ERR_INTERNET_DISCONNECTED",
    ]
    ok, err = asyncio.run(obj._goto_with_retry(page, bot.SPARX_URL, timeout_ms=1000, attempts=2))
    assert ok is False
    assert "ERR_INTERNET_DISCONNECTED" in err
    assert len(page.goto_calls) == 2


def test_goto_with_retry_retries_browser_error_page(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)

    class ErrorPage(FakePage):
        async def goto(self, url, wait_until=None, timeout=None):
            self.goto_calls.append(url)
            self.goto_timeouts.append(timeout)
            self.url = url
            self.body = "This site can't be reached" if len(self.goto_calls) == 1 else "Homework due Friday"

    page = ErrorPage()
    ok, err = asyncio.run(obj._goto_with_retry(page, bot.SPARX_URL, timeout_ms=1000, attempts=3))
    assert ok is True and err == ""
    assert len(page.goto_calls) == 2


def test_login_retries_interrupted_first_load_then_marks_ready(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page = FakePage(url="about:blank", body="Homework due Friday")
    page.goto_failures = ["Page.goto: Timeout 35000ms exceeded.", ""]
    assert asyncio.run(obj._login(page)) is True
    assert page.goto_calls == [bot.SPARX_URL, bot.SPARX_URL]
    assert obj.login_complete is True


def test_login_extends_deadline_while_slow_page_is_loading(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    monkeypatch.setattr(bot, "LOGIN_TOTAL_TIMEOUT_S", 0.03)
    monkeypatch.setattr(bot, "LOGIN_PROGRESS_EXTENSION_S", 1.0)
    monkeypatch.setattr(bot, "LOGIN_MAX_TOTAL_TIMEOUT_S", 5.0)

    class LoadingLoginPage(FakePage):
        def __init__(self):
            super().__init__(url="https://maths.sparx-learning.com/", body="")
            self.ready_state = "loading"
            self.waits = 0

        async def wait_for_timeout(self, ms):
            self.waits += 1
            await asyncio.sleep(0.015)
            if self.waits >= 5:
                self.ready_state = "complete"
                self.body = "Homework due Friday"

    page = LoadingLoginPage()
    assert asyncio.run(obj._login(page, initial_nav=False)) is True
    assert obj.login_complete is True
    assert "Signed in to Sparx." in obj.hud
    assert page.waits >= 5


def test_login_reloads_browser_error_page_then_recovers(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)

    class ErrorThenHomePage(FakePage):
        def __init__(self):
            super().__init__(url="chrome-error://chromewebdata/", body="This site can't be reached")

        async def goto(self, url, wait_until=None, timeout=None):
            self.goto_calls.append(url)
            self.goto_timeouts.append(timeout)
            self.url = url
            self.body = "Homework due Friday"

    page = ErrorThenHomePage()
    assert asyncio.run(obj._login(page, initial_nav=False)) is True
    assert page.goto_calls == [bot.SPARX_URL]
    assert obj.login_complete is True
    assert "Signed in to Sparx." in obj.hud


def test_submit_login_form_keeps_guard_open_for_slow_pending_auth(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    waited = []

    async def fake_wait(p, timeout_ms=9000):
        waited.append(timeout_ms)
        return "pending"

    monkeypatch.setattr(obj, "_wait_for_login_result", fake_wait)

    async def scenario():
        obj._login_submit_sig = ("pupil01", "correcthorse")
        obj._login_submit_at = asyncio.get_running_loop().time() - 20.0
        return await obj._submit_login_form(page)

    assert asyncio.run(scenario()) == "pending"
    assert waited == [3500]
    assert user.typed == [] and password.typed == []
    assert user.click_calls == [] and password.click_calls == []
    assert login.click_calls == []


def test_submit_login_form_extends_expired_guard_while_auth_redirect_is_loading(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)
    page, user, password, login, error = _auth_page()
    page.ready_state = "loading"
    waited = []

    async def fake_wait(p, timeout_ms=9000):
        waited.append(timeout_ms)
        return "pending"

    monkeypatch.setattr(obj, "_wait_for_login_result", fake_wait)

    async def scenario():
        before = asyncio.get_running_loop().time()
        obj._login_submit_sig = ("pupil01", "correcthorse")
        obj._login_submit_at = before - 60.0
        return await obj._submit_login_form(page)

    assert asyncio.run(scenario()) == "pending"
    assert waited == [3500]
    assert user.typed == [] and password.typed == []
    assert login.click_calls == []
    assert obj._login_submit_at > 0.0


def test_wait_for_login_result_does_not_treat_unreadable_slow_page_as_success(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)

    class UnreadableAuthPage(FakePage):
        def __init__(self):
            super().__init__(url="https://auth.sparx-learning.com/oauth2/auth", body="")
            self.ready_state = "loading"

        async def inner_text(self, selector, timeout=None):
            if selector == "body":
                raise RuntimeError("still rendering")
            return await super().inner_text(selector, timeout)

        async def wait_for_timeout(self, ms):
            await asyncio.sleep(0.002)

    page = UnreadableAuthPage()
    assert asyncio.run(obj._wait_for_login_result(page, timeout_ms=60)) == "pending"


def test_wait_for_login_result_survives_transient_read_failure_then_succeeds(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch)

    class FlakyAuthPage(FakePage):
        def __init__(self):
            super().__init__(
                url="https://auth.sparx-learning.com/oauth2/auth",
                body="Log in as a student or teacher",
            )
            self.ready_state = "complete"
            self.fail_reads = 3

        async def inner_text(self, selector, timeout=None):
            if selector == "body" and self.fail_reads > 0:
                self.fail_reads -= 1
                self.ready_state = "loading"
                raise RuntimeError("slow render")
            return await super().inner_text(selector, timeout)

        async def wait_for_timeout(self, ms):
            await super().wait_for_timeout(ms)
            if self.fail_reads == 0:
                self.ready_state = "complete"
                self.url = "https://app.sparx-learning.com/student/homework"
                self.body = "Homework due Friday"

    page = FlakyAuthPage()
    assert asyncio.run(obj._wait_for_login_result(page, timeout_ms=1000)) == "success"


# ---------------------------------------------------------------------------
# Microsoft sign-in mode (per-profile)
# ---------------------------------------------------------------------------


def test_microsoft_mode_clicks_microsoft_and_never_uses_password_fields(tmp_path, monkeypatch):
    obj = _make_bot(
        tmp_path, monkeypatch,
        cfg={"login_mode": "microsoft", "username": "pupil01", "password": "correcthorse"},
    )
    page, user, password, login, error = _auth_page()
    ms = page.register(
        "button:has-text('Microsoft'):visible",
        FakeLocator(
            page, "button:has-text('Microsoft'):visible",
            visible=True, enabled=True, text="Log in with Microsoft",
        ),
    )

    def go_to_microsoft(_locator):
        page.url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"

    ms.on_click = go_to_microsoft
    result = asyncio.run(obj._submit_login_form(page))
    assert result == "pending"
    assert len(ms.click_calls) == 1
    assert user.typed == [] and password.typed == []
    assert login.click_calls == []
    assert "Opening Microsoft sign-in..." in obj.hud
    assert obj.cfg["login_mode"] == "microsoft"


def test_microsoft_mode_works_without_saved_credentials_and_waits_on_microsoft_page(tmp_path, monkeypatch):
    obj = _make_bot(
        tmp_path, monkeypatch,
        cfg={"login_mode": "microsoft", "username": "", "password": ""},
    )
    page, user, password, login, error = _auth_page()
    ms = page.register(
        "button:has-text('Microsoft'):visible",
        FakeLocator(
            page, "button:has-text('Microsoft'):visible",
            visible=True, enabled=True, text="Sign in with Microsoft",
        ),
    )

    def go_to_microsoft(_locator):
        page.url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
        page.body = "Sign in to your account"

    ms.on_click = go_to_microsoft
    assert asyncio.run(obj._submit_login_form(page)) == "pending"
    assert len(ms.click_calls) == 1
    assert user.typed == [] and password.typed == [] and login.click_calls == []

    state, _info = asyncio.run(obj._login_page_state(page))
    assert state == "microsoft"
    assert asyncio.run(obj._submit_login_form(page)) == "pending"
    assert len(ms.click_calls) == 1
    assert "Waiting for Microsoft sign-in to complete..." in obj.hud


def test_password_mode_never_clicks_microsoft_even_when_button_is_visible(tmp_path, monkeypatch):
    obj = _make_bot(tmp_path, monkeypatch, cfg={"login_mode": "password"})
    page, user, password, login, error = _auth_page()
    ms = page.register(
        "button[aria-label*='Microsoft' i]:visible",
        FakeLocator(
            page, "button[aria-label*='Microsoft' i]:visible",
            visible=True, enabled=True, text="Microsoft",
        ),
    )
    password.on_typed = lambda locator: setattr(login, "enabled", True)

    def succeed(_locator):
        page.url = "https://maths.sparx-learning.com/student/homework"
        page.body = "Homework due Friday"

    login.on_click = succeed
    assert asyncio.run(obj._submit_login_form(page)) == "success"
    assert ms.click_calls == []
    assert user.typed == ["pupil01"] and password.typed == ["correcthorse"]
    assert len(login.click_calls) == 1
    assert "Entering username..." in obj.hud
    assert "Opening Microsoft sign-in..." not in obj.hud

