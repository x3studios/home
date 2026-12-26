"""Offline feature tests for v1.1.0.

These tests never launch a browser, call a real AI provider or Sparx, touch
``schtasks``, create shortcuts, show notifications or touch a live install.
The PowerShell ``-CheckOnly`` check reads local icon files only and never
downloads anything.
"""

from __future__ import annotations

import asyncio
import shutil
import subprocess
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _ui() -> str:
    return _read("TurboSparx/app/launcher_ui.py")


def _flat(text: str) -> str:
    return " ".join(text.split())


# ── Docs and manifest ───────────────────────────────────────────────────────


def test_v110_docs_describe_lazy_splash_browser_close_and_settings():
    readme = _flat(_read("TurboSparx/README.txt"))
    for phrase in (
        "The splash appears only when setup must install",
        "Closing the Sparx browser while it is working stops that session cleanly",
        "reopens the dashboard without setup or the splash",
        "Settings > Storage & Reset shows total tracked size, approximate freed size",
        "a dark Usage-style schedule panel, square checkboxes and a red-outlined Uninstall",
    ):
        assert phrase in readme, phrase

    launcher = _flat(_read("TurboSparx/launcher/README.txt"))
    for phrase in (
        "The setup splash window is started lazily and appears only when a launch actually has to install, repair or download something",
        "Closing the Sparx browser while TurboSparx is working stops that session cleanly and reopens the dashboard directly without rerunning setup or the splash",
        "total size across all tracked files",
        "an approximate freed size beside Clear downloads & cache",
        "Checkboxes and radios are sharp monochrome squares",
        "schedule time inputs use a dark color scheme",
        "red-outlined",
        "no duplicate Uninstall kicker",
        "dark themed time input, a live summary",
        "Every scheduled run always runs the saved queue",
    ):
        assert phrase in launcher, phrase

    manifest = _flat(_read("TurboSparx/launcher/INSTALLER_FILES.txt"))
    for phrase in (
        "launcher/download_icons.ps1 -CheckOnly",
        ":ensure_splash helper",
        "SPLASH_STARTED",
        "A normal launch with a ready runtime and valid icons never starts the splash",
        "~N MB",
        "no duplicate Uninstall kicker",
        "Usage-style #0f0f0f panel",
        "reopens the dashboard directly without rerunning setup or the splash",
        "Checkboxes and radios are sharp monochrome squares",
    ):
        assert phrase in manifest, phrase

    github = _flat(_read("README.md"))
    for phrase in (
        "**Browser-close recovery**",
        "**Settings & maintenance**",
        "The setup splash window appears only when these steps actually need to run",
    ):
        assert phrase in github, phrase


# ── Lazy setup splash and icon precheck ─────────────────────────────────────


def test_run_bat_starts_splash_lazily_only_for_real_setup_work():
    run_bat = _read("TurboSparx/run.bat")
    splash_start = (
        'start /b powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -STA '
        '-WindowStyle Hidden -File "%ROOT%launcher\\startup.ps1" '
        '-StatusFile "%STATUS_FILE%" -ControlFile "%CONTROL_FILE%" -RootPath "%ROOT_NOSLASH%"'
    )
    assert run_bat.count(splash_start) == 1
    helper = run_bat[run_bat.index("\n:ensure_splash\n"):run_bat.index("\n:refresh_browser_state\n")]
    for required in (
        'if defined SPLASH_STARTED exit /b 0',
        'set "SPLASH_STARTED=1"',
        splash_start,
        "exit /b 0",
    ):
        assert required in helper, required

    # The flag is cleared before any progress or splash helper could run, and
    # the normal straight-to-dashboard path never starts the splash.
    assert run_bat.index('set "SPLASH_STARTED="') < run_bat.index('call :progress 0 "Starting')
    assert run_bat.count("call :ensure_splash") >= 12
    for required in (
        'if exist "%PYDIR%\\python312._pth" (\n    call :ensure_splash',
        'call :ensure_splash\n    >>"%STARTUP_LOG%" echo [TurboSparx setup] Existing private Python runtime is incomplete; rebuilding it.',
        'if defined PYTHON goto :ensure_pip\n\ncall :ensure_splash\nset "PYTHON_DOWNLOAD_OK=0"',
        'call :ensure_splash\n        call :progress 40 "Creating an isolated Python environment..."',
        'call :ensure_splash\n    call :progress 42 "Repairing Python\'s pip installation..."',
        'call :ensure_splash\n    set "PIP_DOWNLOAD_OK=0"',
        'if "!REQS_MISSING!"=="1" (\n    call :ensure_splash',
        'if errorlevel 1 (\n    call :ensure_splash\n    call :progress 82 "Installing optional keyboard shortcuts..."',
        'if "!BS_NEEDCHROMIUM!"=="1" (\n    call :ensure_splash',
        'if "!BROWSER_INSTALLED!"=="1" (',
        'call :ensure_splash\nif /i "!BROWSER_ID!"=="brave" goto :install_brave',
    ):
        assert required in run_bat, required
    # A ready, already-installed browser returns before the splash is started.
    browser_helper = run_bat[run_bat.index("\n:ensure_browser\n"):]
    installed_check = browser_helper.index('if "!BROWSER_INSTALLED!"=="1" (')
    splash_call = browser_helper.index("call :ensure_splash", installed_check)
    assert "exit /b 0" in browser_helper[installed_check:splash_call]
    assert splash_call < browser_helper.index('if /i "!BROWSER_ID!"=="brave" goto :install_brave', splash_call)


def test_run_bat_checks_icons_before_downloading_them():
    run_bat = _read("TurboSparx/run.bat")
    check = (
        'powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%ROOT%launcher\\download_icons.ps1" '
        '-TargetDir "%ROOT%icons" -CheckOnly >>"%STARTUP_LOG%" 2>&1'
    )
    assert check in run_bat
    start = run_bat.index(check)
    icons_region = run_bat[start:run_bat.index('call :progress 98 "Launching your TurboSparx workspace..."', start)]
    assert "if errorlevel 1 (" in icons_region
    assert icons_region.index(check) < icons_region.index("if errorlevel 1 (")
    assert icons_region.index("if errorlevel 1 (") < icons_region.index("call :ensure_splash")
    assert icons_region.index("call :ensure_splash") < icons_region.index("call :progress 96")
    assert icons_region.index("call :progress 96") < icons_region.index('set "TASK_KIND=icons-download"')
    assert "Interface icons are already present; skipping download." in icons_region


def test_download_icons_supports_check_only_before_any_download_or_mkdir():
    script = _read("TurboSparx/launcher/download_icons.ps1")
    for required in (
        "[switch]$CheckOnly",
        "if ($CheckOnly) {",
        "$missing = New-Object 'System.Collections.Generic.List[string]'",
        "if (-not (Test-IconFile (Join-Path $TargetDir $name) $name)) { $missing.Add($name) }",
        "if ($missing.Count -gt 0) {",
        'Write-Output ("[icons] Missing or invalid: " + ($missing -join \', \'))',
        "exit 1",
        "Write-Output \"[icons] All $($files.Count) interface icon files are ready.\"",
        "exit 0",
    ):
        assert required in script, required
    assert script.index("if ($CheckOnly) {") < script.index("[void][System.IO.Directory]::CreateDirectory($TargetDir)")
    assert script.index("if ($CheckOnly) {") < script.index("$request = [System.Net.HttpWebRequest]::Create($uri)")


def test_download_icons_check_only_reports_valid_repo_icons_and_missing_files(tmp_path):
    shell = shutil.which("pwsh") or shutil.which("powershell.exe") or shutil.which("powershell")
    if not shell:
        pytest.skip("PowerShell is not available")
    script = ROOT / "TurboSparx" / "launcher" / "download_icons.ps1"
    base = [shell, "-NoLogo", "-NoProfile"]

    valid = subprocess.run(
        [*base, "-File", str(script), "-TargetDir", str(ROOT / "TurboSparx" / "icons"), "-CheckOnly"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert valid.returncode == 0, valid.stdout + valid.stderr
    assert "[icons] All 24 interface icon files are ready." in valid.stdout

    empty_dir = tmp_path / "not-created-icons"
    missing = subprocess.run(
        [*base, "-File", str(script), "-TargetDir", str(empty_dir), "-CheckOnly"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert missing.returncode == 1, missing.stdout + missing.stderr
    assert "[icons] Missing or invalid:" in missing.stdout
    for name in ("book-open-check.svg", "bot.svg", "LICENSE.txt", "README.txt"):
        assert name in missing.stdout
    assert not empty_dir.exists()


# ── Browser-close dashboards reopen ─────────────────────────────────────────


def test_browser_close_handler_and_cleanup_guard():
    obj = bot.SparxBot.__new__(bot.SparxBot)
    obj.terminate_requested = False
    obj.browser_closed = False
    obj._cleanup_started = False
    obj._on_browser_gone()
    assert obj.terminate_requested is True
    assert obj.browser_closed is True

    obj = bot.SparxBot.__new__(bot.SparxBot)
    obj.terminate_requested = False
    obj.browser_closed = False
    obj._cleanup_started = True
    obj._on_browser_gone()
    assert obj.terminate_requested is False
    assert obj.browser_closed is False

    source = _read("TurboSparx/app/turbosparx_bot.py")
    for required in (
        "self.browser_closed      = False",
        "self._cleanup_started    = False",
        "def _on_browser_gone(self, *_):",
        'browser.on("disconnected", self._on_browser_gone)',
        'page.on("close", self._on_browser_gone)',
        "self._cleanup_started = True",
    ):
        assert required in source, required
    assert "_LAST_SESSION_BROWSER_CLOSED = False" in source


def test_async_main_reopens_dashboard_after_single_browser_close(monkeypatch):
    launches = []
    runs = []

    class FakeBot:
        def __init__(self, cfg):
            self.cfg = cfg
            self.browser_closed = len(launches) == 1

        async def run(self):
            runs.append(self.cfg)

    async def fake_launcher():
        launches.append(True)
        if len(launches) == 1:
            return {"profile_name": "A"}
        return None

    monkeypatch.delenv("TURBOSPARX_SCHEDULED", raising=False)
    monkeypatch.setattr(bot, "launch_app_screen", fake_launcher)
    monkeypatch.setattr(bot, "SparxBot", FakeBot)
    asyncio.run(bot.async_main())
    assert launches == [True, True]
    assert len(runs) == 1
    assert runs[0]["profile_name"] == "A"
    assert runs[0]["queue_mode"] is False
    assert runs[0]["logout_after"] is False


def test_async_main_reopens_dashboard_after_a_normal_single_session(monkeypatch):
    launches = []
    runs = []

    class FakeBot:
        def __init__(self, cfg):
            self.browser_closed = False

        async def run(self):
            runs.append(True)

    async def fake_launcher():
        launches.append(True)
        if len(launches) == 1:
            return {"profile_name": "A"}
        return None

    monkeypatch.delenv("TURBOSPARX_SCHEDULED", raising=False)
    monkeypatch.setattr(bot, "launch_app_screen", fake_launcher)
    monkeypatch.setattr(bot, "SparxBot", FakeBot)
    asyncio.run(bot.async_main())
    assert launches == [True, True]
    assert runs == [True]


def test_async_main_reopens_dashboard_after_queue_browser_close(monkeypatch):
    launches = []
    queue_calls = []

    class NoDirectBot:
        def __init__(self, cfg):
            raise AssertionError("queue sessions must run through _run_queue")

    async def fake_launcher():
        launches.append(True)
        if len(launches) == 1:
            return {
                "queue_mode": True,
                "queue": [{"profile_name": "A"}],
                "queue_total": 1,
                "queue_start_index": 0,
            }
        return None

    async def fake_queue(queue, *, total=None, start_index=0):
        queue_calls.append((queue, total, start_index))
        bot._LAST_SESSION_BROWSER_CLOSED = True
        return False

    monkeypatch.delenv("TURBOSPARX_SCHEDULED", raising=False)
    monkeypatch.setattr(bot, "_LAST_SESSION_BROWSER_CLOSED", False)
    monkeypatch.setattr(bot, "launch_app_screen", fake_launcher)
    monkeypatch.setattr(bot, "_run_queue", fake_queue)
    monkeypatch.setattr(bot, "SparxBot", NoDirectBot)
    asyncio.run(bot.async_main())
    assert launches == [True, True]
    assert queue_calls == [([{"profile_name": "A"}], 1, 0)]


def test_async_main_reopens_dashboard_after_a_normal_queue_run(monkeypatch):
    launches = []
    queue_calls = []

    async def fake_launcher():
        launches.append(True)
        if len(launches) == 1:
            return {"queue_mode": True, "queue": [{"profile_name": "A"}], "queue_total": 1}
        return None

    async def fake_queue(queue, *, total=None, start_index=0):
        queue_calls.append((total, start_index))
        bot._LAST_SESSION_BROWSER_CLOSED = False
        return True

    monkeypatch.delenv("TURBOSPARX_SCHEDULED", raising=False)
    monkeypatch.setattr(bot, "_LAST_SESSION_BROWSER_CLOSED", False)
    monkeypatch.setattr(bot, "launch_app_screen", fake_launcher)
    monkeypatch.setattr(bot, "_run_queue", fake_queue)
    asyncio.run(bot.async_main())
    assert launches == [True, True]
    assert queue_calls == [(1, 0)]


def test_async_main_queue_handoff_opens_dashboard_and_auto_resumes_next(monkeypatch):
    launches = []
    auto_flags = []

    async def fake_launcher():
        auto_flags.append(bool(bot._QUEUE_HANDOFF_AUTO))
        bot._QUEUE_HANDOFF_AUTO = False
        launches.append(True)
        if len(launches) == 1:
            return {
                "queue_mode": True,
                "queue": [{"profile_name": "A"}, {"profile_name": "B"}],
                "queue_total": 2,
                "queue_start_index": 0,
            }
        if len(launches) == 2:
            return {
                "queue_mode": True,
                "queue": [{"profile_name": "A"}, {"profile_name": "B"}],
                "queue_total": 2,
                "queue_start_index": 1,
            }
        return None

    async def fake_queue(queue, *, total=None, start_index=0):
        hook = bot._QUEUE_HANDOFF_HOOK
        assert hook is not None
        assert await hook() is True

    monkeypatch.delenv("TURBOSPARX_SCHEDULED", raising=False)
    monkeypatch.setattr(bot, "_QUEUE_HANDOFF_AUTO", False)
    monkeypatch.setattr(bot, "_QUEUE_HANDOFF_CANCELLED", False)
    monkeypatch.setattr(bot, "_QUEUE_HANDOFF_HOOK", None)
    monkeypatch.setattr(bot, "launch_app_screen", fake_launcher)
    monkeypatch.setattr(bot, "_run_queue", fake_queue)
    asyncio.run(bot.async_main())
    # User launches queue, handoff dashboard opens with auto-resume for the
    # next profile, then the final dashboard opens normally.
    assert launches == [True, True, True]
    assert auto_flags == [False, True, False]
    assert bot._QUEUE_HANDOFF_HOOK is None


def test_run_queue_handoff_between_profiles_and_cancel(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(bot, "keyboard", None)
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    bot.save_profiles_store({"profiles": {}, "queue": [], "queue_enabled": False})

    class FakeQueueBot:
        instances = []

        def __init__(self, cfg):
            self.cfg = cfg
            self.terminate_requested = False
            self.browser_closed = False
            FakeQueueBot.instances.append(cfg["profile_name"])

        async def run(self):
            return None

    monkeypatch.setattr(bot, "SparxBot", FakeQueueBot)
    calls = []

    async def keep_going():
        calls.append("handoff")
        return True

    monkeypatch.setattr(bot, "_QUEUE_HANDOFF_HOOK", keep_going)
    queue = [
        {"profile_name": name, "school": "s", "login_mode": "microsoft"}
        for name in ("A", "B", "C")
    ]
    assert asyncio.run(bot._run_queue(queue)) is True
    assert FakeQueueBot.instances == ["A", "B", "C"]
    assert len(calls) == 2
    assert bot.load_profiles_store()["queue_progress"] == bot._empty_queue_progress()

    FakeQueueBot.instances = []
    calls.clear()

    async def cancel_queue():
        calls.append("handoff")
        return False

    monkeypatch.setattr(bot, "_QUEUE_HANDOFF_HOOK", cancel_queue)
    assert asyncio.run(bot._run_queue(queue)) is False
    assert FakeQueueBot.instances == ["A"]
    assert len(calls) == 1


def test_run_queue_sets_browser_closed_flag_and_clears_it_for_the_next_run(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(bot, "keyboard", None)
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(bot, "_LAST_SESSION_BROWSER_CLOSED", True)
    bot.save_profiles_store({"profiles": {}, "queue": [], "queue_enabled": False})

    class FakeQueueBot:
        close_on = {"B"}

        def __init__(self, cfg):
            self.cfg = cfg
            self.terminate_requested = False
            self.browser_closed = False

        async def run(self):
            if self.cfg["profile_name"] in FakeQueueBot.close_on:
                self.terminate_requested = True
                self.browser_closed = True

    monkeypatch.setattr(bot, "SparxBot", FakeQueueBot)
    queue = [
        {"profile_name": name, "school": "s", "username": "u", "password": "p"}
        for name in ("A", "B", "C")
    ]

    assert asyncio.run(bot._run_queue(queue)) is False
    assert bot._LAST_SESSION_BROWSER_CLOSED is True

    FakeQueueBot.close_on = set()
    assert asyncio.run(bot._run_queue(queue)) is True
    assert bot._LAST_SESSION_BROWSER_CLOSED is False


# ── Settings, storage, updates and uninstall UI ─────────────────────────────


def test_storage_totals_approximate_freed_size_and_clear_label():
    ui = _ui()
    for required in (
        '<div class="storage-total"><b id="storage-total-size">--</b> total across all tracked files</div>',
        '<span id="clear-cache-size" class="maint-action-note" title="Approximate space freed by this action">~-- MB</span>',
        "const allTotal = data.items.reduce((sum, item) => sum + (Number(item && item.size) || 0), 0);",
        "if (total) total.textContent = formatStorageBytes(allTotal);",
        "if (clearSize) clearSize.textContent = '~' + Math.max(0, Math.round((Number(data.removable_total) || 0) / 1048576)) + ' MB';",
        "if (total) total.textContent = '--';",
        "if (clearSize) clearSize.textContent = '~-- MB';",
        "function storageItemHtml(item) {",
        "function formatStorageBytes(bytes) {",
        "html[data-theme] .storage-total b {",
    ):
        assert required in ui, required
    for removed in ("can be freed", "Can be freed", "space used by downloads"):
        assert removed not in ui, removed


def test_update_card_layout_aligns_header_actions_and_auto_update_row():
    ui = _ui()
    for required in (
        '<div class="maint-card update-card" id="update-card">',
        '<div class="update-head">',
        '<div class="update-actions">',
        '<button id="btn-check-update" class="btn-pill btn-soft" type="button">Check for updates</button>',
        '<button id="btn-apply-update" class="btn-pill btn-dark" type="button" hidden disabled>Update now</button>',
        '<div id="update-status-text" class="update-status-text">Not checked yet.</div>',
        '<label class="update-toggle-row" for="f-auto-update">',
        '<input id="f-auto-update" type="checkbox" checked />',
        "html[data-theme] .maint-card.update-card {",
        "flex-direction:column !important; align-items:stretch !important; justify-content:flex-start !important; gap:14px !important;",
        "html[data-theme] .update-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important; width:100% !important; }",
        "html[data-theme] .update-head .maint-copy { flex:1 1 340px !important; display:flex !important; flex-direction:column !important; gap:8px !important; }",
        "html[data-theme] .update-toggle-row {",
        "display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important;",
        "width:100% !important; max-width:none !important; box-sizing:border-box !important;",
        "padding:12px 14px !important; border:1px solid #2a2a2a !important; border-radius:0 !important; background:rgba(16,16,16,.72) !important;",
        "html[data-theme] .update-toggle-row input { width:20px !important; height:20px !important; min-width:20px !important; flex:0 0 20px !important; margin:0 !important; }",
        "html[data-theme] .update-actions { display:flex !important; flex-direction:row !important; align-items:center !important; justify-content:flex-end !important; gap:8px !important; flex-wrap:wrap !important; flex:0 0 auto !important; }",
        "html[data-theme] .update-actions .btn-pill { border-radius:0 !important; margin:0 !important; white-space:nowrap !important; }",
    ):
        assert required in ui, required
    update_card = ui[
        ui.index('<div class="maint-card update-card" id="update-card">'):
        ui.index('<div class="maint-section-label">Maintenance</div>')
    ]
    assert update_card.index('<div class="maint-copy">') < update_card.index('<div class="update-actions">')
    assert update_card.index('<div class="update-actions">') < update_card.index('id="update-status-text"')
    assert update_card.index('id="update-status-text"') < update_card.index('<label class="update-toggle-row"')
    assert update_card.index('id="f-auto-update"') < update_card.index('<div id="update-message"')


def test_uninstall_button_is_red_outlined_dark_and_dialog_has_no_duplicate_kicker():
    ui = _ui()
    for required in (
        '<button id="btn-uninstall-app" class="btn-pill btn-uninstall" type="button">Uninstall</button>',
        "html[data-theme] .btn-pill.btn-uninstall { background:#0f0f0f !important; color:#ff6b6b !important; border:1px solid #e5484d !important; }",
        "html[data-theme] .btn-pill.btn-uninstall:hover { background:rgba(229,72,77,.14) !important; border-color:#ff6b6b !important; color:#ff8a8a !important; }",
        "html[data-theme] .btn-pill.btn-uninstall:focus-visible { outline:2px solid #e5484d !important; outline-offset:2px !important; }",
        '<div id="maint-modal" class="maint-backdrop" role="dialog" aria-modal="true" aria-labelledby="maint-title">',
        '<h2 class="setup-title" id="maint-title"></h2>',
        "document.getElementById('maint-title').textContent = cfg.title;",
    ):
        assert required in ui, required
    for removed in ('id="maint-kicker"', "maint-kicker", "kicker: 'Uninstall'", 'kicker: "Uninstall"'):
        assert removed not in ui, removed
    modal = ui[ui.index('<div id="maint-modal"'):ui.index("<script>", ui.index('<div id="maint-modal"'))]
    assert modal.index('id="maint-title"') < modal.index('id="maint-desc"')
    assert ">Uninstall<" not in modal.split('id="maint-title"')[0]


def test_active_profile_meta_uses_slash_separator():
    ui = _ui()
    assert "meta.textContent = school + ' / ' + username + ' / ' + profileDelaySeconds(profile) + 's delay';" in ui
    assert "school + ' · ' + username" not in ui
    assert "school + ' / ' + username + ' / '" in ui


def test_schedule_rows_editor_summary_and_saved_queue_javascript():
    ui = _ui()
    for required in (
        "function scheduleDayNames(days) {",
        "const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];",
        "return clean.length ? clean.map(d => dayNames[d]).filter(Boolean).join(', ') : 'No days';",
        "function updateScheduleEditorSummary() {",
        "summary.textContent = 'Runs ' + scheduleDayNames(days) + ' at ' + time + ' · saved queue starts automatically.';",
        "if (count) count.textContent = schedules.length",
        "metaEl.textContent = (schedule.enabled === false ? 'Paused · ' : '') + 'Runs your saved queue';",
        "toggleLabel.className = 'schedule-queue-label';",
        "toggleLabel.append(toggle, document.createTextNode('Enabled'));",
        "remove.textContent = 'Remove';",
        "setScheduleStatus('Unsaved changes. Click Save schedules.');",
        "queue: true,",
        "setScheduleStatus('Added. Click Save schedules to register it with Windows.');",
        "document.querySelectorAll('.schedule-day').forEach(el => el.addEventListener('change', updateScheduleEditorSummary));",
    ):
        assert required in ui, required
