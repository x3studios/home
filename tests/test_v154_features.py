"""Offline feature tests for the v1.7.0 preferred-browser home link changes."""

from __future__ import annotations

import os
from pathlib import Path

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]
HOME_URL = "https://x3studios.github.io/home/"


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_v154_release_metadata_and_changelog():
    text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.APP_VERSION == "1.7.0"
    assert text.count('APP_VERSION = "1.7.0"') == 1
    assert bot.HOME_PAGE_URL == HOME_URL
    assert '"1.5.4": [' in text
    start = text.index('"1.5.4": [')
    end = text.index('"1.5.3": [', start)
    notes = text[start:end].lower()
    for phrase in (
        "top-left",
        "x3studios.github.io/home/",
        "preferred browser",
        "not in a window the size",
        "new tab",
        "full-size",
        "normal border",
        "not borderless",
        "v1.5.4",
    ):
        assert phrase in notes, phrase
    assert 'version = "1.7.0"' in _read("pyproject.toml")
    assert "TurboSparx [v1.7.0] - Quick Start" in _read("TurboSparx/README.txt")
    assert "TurboSparx [v1.7.0] - Windows package" in _read("TurboSparx/launcher/README.txt")
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.7.0] installer package" in manifest
    for version in ("1.7.0", "1.6.2", "1.6.1", "1.6.0"):
        assert f"v{version} RELEASE DETAILS" in manifest
    assert "TurboSparx-Setup/1.7.0" in _read("TurboSparx/launcher/download_icons.ps1")

    history = bot.changelog_history()
    assert history[0]["version"] == "1.7.0"
    assert history[0]["title"] == "What's new in TurboSparx v1.7.0"
    assert [item["version"] for item in history[:5]] == ["1.7.0", "1.6.3", "1.6.2", "1.6.1", "1.6.0"]


def test_v154_app_brand_uses_preferred_browser_endpoint():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        'href="https://x3studios.github.io/home/" target="_blank" rel="noopener noreferrer" aria-label="Open the TurboSparx home page"',
        "const HOME_PAGE_URL = 'https://x3studios.github.io/home/';",
        "async function openHomeWindow(event)",
        "event.preventDefault();",
        "fetch('/api/open_home'",
        "method: 'POST'",
        "body: '{}'",
        "throw new Error(data.error || 'Could not open the TurboSparx home page.');",
        "brandHomeLink.addEventListener('click', openHomeWindow);",
        "function showHomeOpenError(message)",
        "setSettingsToast(text, true);",
        "'home-open-toast'",
    ):
        assert needle in ui, needle
    brand_start = ui.index("const HOME_PAGE_URL = 'https://x3studios.github.io/home/';")
    brand_end = ui.index("const brandHomeLink = document.querySelector('a.sidebar-brand');", brand_start)
    brand_handler = ui[brand_start:brand_end]
    assert "window.open" not in brand_handler
    assert "screen.availWidth" not in brand_handler
    assert "screen.availHeight" not in brand_handler
    assert "width=" not in brand_handler

    index = _read("index.html")
    for needle in (
        '<a class="brand" href="https://x3studios.github.io/home/" target="_blank" rel="noopener noreferrer" aria-label="TurboSparx home">',
        'const SITE_HOME_URL = "https://x3studios.github.io/home/";',
        'window.open(SITE_HOME_URL, "_blank", features)',
        '"resizable=yes,scrollbars=yes,menubar=yes,toolbar=yes,location=yes,status=yes"',
    ):
        assert needle in index, needle
    feature_lines = [line for line in index.splitlines() if "scrollbars=yes" in line]
    features = "\n".join(feature_lines)
    assert "fullscreen" not in features
    assert "popup" not in features


def test_v154_home_browser_launch_args_new_tab_vs_new_window():
    exe = r"C:\Chrome\chrome.exe"
    new_args = bot.home_browser_launch_args("chrome", exe, HOME_URL, browser_open=False)
    assert new_args == [exe, "--start-maximized", HOME_URL]
    joined = " ".join(new_args).lower()
    for forbidden in ("fullscreen", "--kiosk", "--app=", "--window-size", "borderless"):
        assert forbidden not in joined
    assert bot.home_browser_launch_args("chrome", exe, HOME_URL, browser_open=True) == [exe, HOME_URL]
    assert bot.home_browser_launch_args("edge", r"C:\Edge\msedge.exe", HOME_URL, browser_open=False) == [
        r"C:\Edge\msedge.exe", "--start-maximized", HOME_URL,
    ]
    assert bot.home_browser_launch_args("brave", r"C:\Brave\brave.exe", HOME_URL, browser_open=True) == [
        r"C:\Brave\brave.exe", HOME_URL,
    ]
    assert bot.home_browser_launch_args("chromium", r"C:\PW\chrome.exe", HOME_URL, browser_open=False) == [
        r"C:\PW\chrome.exe", "--start-maximized", HOME_URL,
    ]
    # Firefox gets a new tab when open and a new maximized window when closed.
    firefox = r"C:\Firefox\firefox.exe"
    assert bot.home_browser_launch_args("firefox", firefox, HOME_URL, browser_open=True) == [
        firefox, "-new-tab", HOME_URL,
    ]
    assert bot.home_browser_launch_args("firefox", firefox, HOME_URL, browser_open=False) == [
        firefox, "-new-window", HOME_URL,
    ]
    assert bot.home_browser_launch_args("chrome", exe) == [exe, "--start-maximized", HOME_URL]


def test_v154_resolve_home_browser_uses_preferred_then_default(monkeypatch):
    paths = {
        "brave": None,
        "edge": r"C:\Edge\msedge.exe",
        "chrome": r"C:\Chrome\chrome.exe",
        "firefox": None,
    }
    engines = {
        "chromium": r"C:\PW\chromium\chrome.exe",
        "firefox": r"C:\PW\firefox\firefox.exe",
    }
    monkeypatch.setattr(bot, "find_browser_paths", lambda: dict(paths))
    monkeypatch.setattr(bot, "detect_windows_default_browser", lambda: "chrome")
    monkeypatch.setattr(bot, "find_playwright_engine_executable", lambda engine: engines.get(engine))

    assert bot.resolve_home_browser("auto") == ("chrome", paths["chrome"])
    assert bot.resolve_home_browser("edge") == ("edge", paths["edge"])
    assert bot.resolve_home_browser("chrome") == ("chrome", paths["chrome"])
    assert bot.resolve_home_browser("brave") == ("chrome", paths["chrome"])
    assert bot.resolve_home_browser("chromium") == ("chromium", engines["chromium"])
    assert bot.resolve_home_browser("firefox") == ("firefox", engines["firefox"])
    assert bot.resolve_home_browser("unknown") == ("chrome", paths["chrome"])

    # Automatic respects the Windows default when it is installed.
    monkeypatch.setattr(bot, "detect_windows_default_browser", lambda: "edge")
    assert bot.resolve_home_browser("auto") == ("edge", paths["edge"])

    # With no native browser, automatic falls back to app-managed Chromium.
    paths.update({"edge": None, "chrome": None})
    monkeypatch.setattr(bot, "detect_windows_default_browser", lambda: None)
    assert bot.resolve_home_browser("auto") == ("chromium", engines["chromium"])
    monkeypatch.setattr(bot, "find_playwright_engine_executable", lambda engine: None)
    assert bot.resolve_home_browser("auto") == ("auto", None)
    assert bot.resolve_home_browser("chrome") == ("chrome", None)


def test_v154_open_home_new_window_is_maximized_and_not_app_sized(monkeypatch):
    events = []

    def fake_popen(args, **kwargs):
        events.append(("popen", list(args), kwargs))
        return object()

    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("chrome", r"C:\Chrome\chrome.exe"))
    monkeypatch.setattr(bot, "browser_window_is_open", lambda browser_id, executable=None: False)
    monkeypatch.setattr(
        bot, "get_visible_window_handles",
        lambda: events.append(("handles",)) or {11, 22},
    )
    monkeypatch.setattr(bot.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(
        bot, "maximize_new_browser_window",
        lambda handles, timeout=3.0, executable=None, browser_id=None: (
            events.append(("maximize", set(handles), timeout, executable, browser_id)) or True
        ),
    )

    result = bot.open_home_in_preferred_browser("chrome")
    assert result["ok"] is True
    assert result["browser"] == "chrome"
    assert result["url"] == HOME_URL
    assert result["new_window"] is True
    assert result["new_tab"] is False
    assert [event[0] for event in events] == ["handles", "popen", "maximize"]
    popen_args = events[1][1]
    assert popen_args == [r"C:\Chrome\chrome.exe", "--start-maximized", HOME_URL]
    joined = " ".join(popen_args).lower()
    for forbidden in ("fullscreen", "--kiosk", "--app=", "--window-size", "borderless"):
        assert forbidden not in joined
    assert "--start-maximized" in popen_args
    assert events[2][1] == {11, 22}
    assert events[2][3] == r"C:\Chrome\chrome.exe"
    assert events[2][4] == "chrome"


def test_v154_open_home_existing_browser_opens_new_tab(monkeypatch):
    popen_calls = []
    maximize_calls = []

    def fake_popen(args, **kwargs):
        popen_calls.append((list(args), kwargs))
        return object()

    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("chrome", r"C:\Chrome\chrome.exe"))
    monkeypatch.setattr(bot, "browser_window_is_open", lambda browser_id, executable=None: True)
    monkeypatch.setattr(bot.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(
        bot, "get_visible_window_handles",
        lambda: (_ for _ in ()).throw(AssertionError("handles must not be read for an open browser")),
    )
    monkeypatch.setattr(
        bot, "maximize_new_browser_window",
        lambda handles, timeout=3.0, executable=None, browser_id=None: (
            maximize_calls.append((handles, timeout)) or True
        ),
    )

    result = bot.open_home_in_preferred_browser("chrome")
    assert result["ok"] is True
    assert result["new_tab"] is True
    assert result["new_window"] is False
    assert [call[0] for call in popen_calls] == [[r"C:\Chrome\chrome.exe", HOME_URL]]
    assert "--start-maximized" not in popen_calls[0][0]
    assert maximize_calls == []

    popen_calls.clear()
    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("firefox", r"C:\Firefox\firefox.exe"))
    result = bot.open_home_in_preferred_browser("firefox")
    assert result["ok"] is True and result["new_tab"] is True
    assert popen_calls[0][0] == [r"C:\Firefox\firefox.exe", "-new-tab", HOME_URL]
    assert maximize_calls == []


def test_v154_open_home_new_firefox_window_is_maximized(monkeypatch):
    popen_calls = []
    maximize_calls = []
    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("firefox", r"C:\Firefox\firefox.exe"))
    monkeypatch.setattr(bot, "browser_window_is_open", lambda browser_id, executable=None: False)
    monkeypatch.setattr(bot, "get_visible_window_handles", lambda: {5})
    monkeypatch.setattr(bot.subprocess, "Popen", lambda args, **kw: popen_calls.append(list(args)) or object())
    monkeypatch.setattr(
        bot, "maximize_new_browser_window",
        lambda handles, timeout=3.0, executable=None, browser_id=None: (
            maximize_calls.append((set(handles), timeout, executable, browser_id)) or True
        ),
    )

    result = bot.open_home_in_preferred_browser("firefox")
    assert result["ok"] is True
    assert result["new_window"] is True
    assert popen_calls == [[r"C:\Firefox\firefox.exe", "-new-window", HOME_URL]]
    assert maximize_calls and maximize_calls[0][0] == {5}
    assert maximize_calls[0][2] == r"C:\Firefox\firefox.exe"
    assert maximize_calls[0][3] == "firefox"


def test_v154_open_home_handles_missing_browser_and_launch_errors(monkeypatch):
    popen_calls = []
    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("edge", None))
    monkeypatch.setattr(bot.subprocess, "Popen", lambda *a, **kw: popen_calls.append(a) or object())
    if os.name == "nt" and hasattr(os, "startfile"):
        monkeypatch.setattr(os, "startfile", lambda path: (_ for _ in ()).throw(OSError("no browser")))
    result = bot.open_home_in_preferred_browser("edge")
    assert result["ok"] is False
    assert result["error"]
    assert popen_calls == []

    def failing_popen(*args, **kwargs):
        raise OSError("launch failed")

    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("chrome", r"C:\Chrome\chrome.exe"))
    monkeypatch.setattr(bot, "browser_window_is_open", lambda browser_id, executable=None: True)
    monkeypatch.setattr(bot.subprocess, "Popen", failing_popen)
    result = bot.open_home_in_preferred_browser("chrome")
    assert result["ok"] is False
    assert "launch failed" in result["error"]


def test_v154_chromium_preference_uses_new_tab_when_open_and_window_when_closed(monkeypatch):
    exe = r"C:\Playwright\chromium-1200\chrome-win\chrome.exe"
    popen_calls = []
    maximize_calls = []
    monkeypatch.setattr(bot, "resolve_home_browser", lambda pref: ("chromium", exe))
    monkeypatch.setattr(bot.subprocess, "Popen", lambda args, **kw: popen_calls.append(list(args)) or object())
    monkeypatch.setattr(bot, "get_visible_window_handles", lambda: {7, 8})
    monkeypatch.setattr(
        bot, "maximize_new_browser_window",
        lambda handles, timeout=3.0, executable=None, browser_id=None: (
            maximize_calls.append((set(handles), executable, browser_id)) or True
        ),
    )
    seen = []

    def fake_is_open(browser_id, executable=None):
        seen.append((browser_id, executable))
        return is_open

    monkeypatch.setattr(bot, "browser_window_is_open", fake_is_open)
    is_open = True
    result = bot.open_home_in_preferred_browser("chromium")
    assert result["ok"] is True and result["new_tab"] is True
    assert popen_calls == [[exe, HOME_URL]]
    assert maximize_calls == []

    is_open = False
    result = bot.open_home_in_preferred_browser("chromium")
    assert result["ok"] is True and result["new_window"] is True
    assert popen_calls[-1] == [exe, "--start-maximized", HOME_URL]
    assert maximize_calls and maximize_calls[0] == ({7, 8}, exe, "chromium")
    assert seen == [("chromium", exe), ("chromium", exe)]


def test_v154_browser_window_is_open_is_safe_off_windows(monkeypatch):
    if os.name != "nt":
        assert bot.browser_window_is_open("chrome") is False
        assert bot.browser_window_is_open("firefox") is False
        assert bot.browser_window_is_open("chromium", r"C:\PW\chrome.exe") is False
    assert bot.browser_window_is_open("") is False
    assert bot._normalised_exe_path(r" C:\PW\Chrome.exe ") == "c:/pw/chrome.exe"
    assert bot._normalised_exe_path("C:/PW/chrome.exe/") == "c:/pw/chrome.exe"
