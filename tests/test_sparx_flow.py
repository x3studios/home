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
        return False

    async def goto(self, url, wait_until=None, timeout=None):
        self.goto_calls.append(url)
        self.url = url

    def is_closed(self):
        return self.closed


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


def test_interface_sound_engine_is_quiet_and_has_no_noise_or_sawtooth():
    ui = (ROOT / "TurboSparx" / "app" / "launcher_ui.py").read_text(encoding="utf-8")
    assert "const MASTER_GAIN = 0.12;" in ui
    assert "noiseBuffer" not in ui
    assert "createBufferSource" not in ui
    assert "createBiquadFilter" not in ui
    assert "'sawtooth'" not in ui
    assert '"sawtooth"' not in ui
    assert "if (target.closest('#btn-sound-toggle')) return;" in ui
    assert "if (now - lastHover < 140) return;" in ui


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
