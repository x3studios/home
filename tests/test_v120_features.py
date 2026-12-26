"""Offline feature tests for v1.2.0.

These tests never launch a browser, call a real AI provider or Sparx, touch
``schtasks``, show notifications or open the WPF error screen. The run.bat
failure fixture runs only the tail of ``:failed`` with the error-screen launch
disabled.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TURBOSPARX = ROOT / "TurboSparx"


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _ui() -> str:
    return _read("TurboSparx/app/launcher_ui.py")


def _flat(text: str) -> str:
    return " ".join(text.split())


# ── Docs, version pins and package limits ───────────────────────────────────


def test_v120_version_pins_and_docs():
    assert 'version = "1.3.7"' in _read("pyproject.toml")
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.3.7"') == 1
    assert "TurboSparx-Setup/1.3.7" in _read("TurboSparx/launcher/download_icons.ps1")

    for path in (
        "TurboSparx/README.txt",
        "TurboSparx/launcher/README.txt",
        "TurboSparx/launcher/INSTALLER_FILES.txt",
    ):
        assert "TurboSparx [v1.3.7]" in _read(path), path

    github = _read("README.md")
    assert "v1.3.7" in github
    for phrase in (
        "provider's logo",
        "Discord",
        "https://discord.gg/zY4wkTTwsG",
        "error screen",
    ):
        assert phrase.lower() in github.lower(), phrase

    launcher = _read("TurboSparx/launcher/README.txt")
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    for text in (launcher, manifest):
        assert "error_screen.ps1" in text
        assert "Discord" in text
    assert "TS-xxxx" in launcher
    for code in ("TS-1001", "TS-1013", "TS-1099"):
        assert code in manifest, code
    assert "TS-1012" in manifest and "launcher/error_screen.ps1" in manifest


def test_package_readme_stays_short_ascii_and_mentions_v120_behaviour():
    raw = (TURBOSPARX / "README.txt").read_bytes()
    assert len(raw) < 3000
    assert len(raw.splitlines()) <= 60
    assert raw.count(b"\r\n") == raw.count(b"\n")
    text = raw.decode("ascii")
    assert "TurboSparx [v1.3.7] - Quick Start" in text
    for phrase in (
        "provider logos",
        "installed automatically when TurboSparx opens",
        "catch up on launch",
        "custom dark Time picker",
        "Usage shows one first-request hint",
        "Startup skips the file-check delay",
        "themed error screen",
        "https://discord.gg/zY4wkTTwsG",
        "session history with per-session bookwork",
        "click-to-record",
    ):
        assert phrase in text, phrase


def test_website_docs_and_link_checker_cover_discord_button():
    html = _read("index.html")
    assert html.count('id="discord-btn"') == 1
    match = re.search(r'<a\b[^>]*\bid="discord-btn"[^>]*>(.*?)</a>', html, re.S)
    assert match
    tag = match.group(0)[: match.group(0).index(">") + 1]
    assert 'href="https://discord.gg/zY4wkTTwsG"' in tag
    assert 'target="_blank"' in tag and 'rel="noopener noreferrer"' in tag
    assert "header-discord" in tag
    assert "M20.317 4.3698" in match.group(1)
    assert "Join Discord" in match.group(1)
    assert html.index('id="support-btn"') < html.index('id="discord-btn"') < html.index('class="status-pill"')

    source = _read("scripts/check_links.py")
    assert 'DISCORD_URL = "https://discord.gg/zY4wkTTwsG"' in source
    assert 'DISCORD_SVG_PATH = "M20.317 4.3698"' in source
    assert '"https://discord.gg/zY4wkTTwsG",' in source
    assert "Discord button #discord-btn must appear exactly once" in source

    result = subprocess.run(
        [os.sys.executable, str(ROOT / "scripts/check_links.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Link/static check passed (offline)." in result.stdout


# ── Dashboard usage, updates, schedule picker and provider logos ─────────────


def test_usage_empty_state_is_rendered_once_and_history_adds_rows_only():
    ui = _ui()
    assert "Daily usage will appear here after your first API request." not in ui
    assert ui.count("Usage history will appear after your first API request.") == 1
    assert '<div id="usage-chart" class="usage-chart"><div class="usage-empty">Usage history will appear after your first request.</div></div>' in ui

    render = ui[ui.index("function renderUsagePage() {"):ui.index("function showPage(page) {", ui.index("function renderUsagePage() {"))]
    chart_block = render[render.index("const chart=document.getElementById('usage-chart');"):render.index("const list=document.getElementById('usage-history-list');")]
    assert "chart.innerHTML='';" in chart_block
    assert "if(!hist.length){chart.innerHTML='<div class=\"model-note\">' + (((u.history||[]).length) ? 'No usage history matches these filters.' : 'Usage history will appear after your first API request.') + '</div>';}" in chart_block
    list_block = render[render.index("const list=document.getElementById('usage-history-list');"):]
    assert "list.innerHTML='';" in list_block
    assert "filtered.slice().reverse().forEach(item=>{" in list_block
    assert "usage-history-empty" not in list_block
    assert "usage-history-empty</div>" not in ui
    # The stylesheet rule may remain, but no script/template may render it.
    script = ui[ui.rindex("<script>"):ui.rindex("</script>")]
    assert "usage-history-empty" not in script


def test_update_ui_shows_grey_up_to_date_label_and_yellow_actionable_prompts():
    ui = _ui()
    # A subtle grey, non-clickable "Up to date · vX" label is rendered in the
    # header once a check confirms nothing is pending; actionable prompts stay yellow.
    assert "Up to date" in ui
    assert "upToDate" in ui
    assert "noticeText = 'Up to date \\u00b7 v' + (state.version || latest);" in ui
    assert "noticeClass = 'update-header-notice is-current';" in ui
    assert "html[data-theme] .update-header-notice.is-current { color:#808080 !important; }" in ui
    assert "TurboSparx is up to date on v" in ui
    assert "noticeText = 'Update available (v' + latest + ') \\u2014 click to download';" in ui
    assert "noticeText = 'Update ready (v' + latest + ') \\u2014 click to restart & install';" in ui
    assert "notice.hidden = noticeHidden;" in ui
    assert "notice.disabled = noticeDisabled;" in ui
    assert "html[data-theme] .update-header-notice {" in ui
    notice_css = ui[ui.index("html[data-theme] .update-header-notice {"):ui.index(".update-header-notice:not([disabled]):hover", ui.index("html[data-theme] .update-header-notice {"))]
    assert "color:#f5c542 !important;" in notice_css
    assert "html[data-theme] .update-header-notice:not([disabled]):hover { color:#ffe27a !important; text-decoration:underline !important; }" in ui
    assert "if (statusEl) { statusEl.textContent = statusText; statusEl.className = cls; }" in ui

    block_start = ui.index("html[data-theme] #btn-check-update {")
    block_end = ui.index("/* Scrollbars */", block_start)
    block = ui[block_start:block_end]
    for required in (
        "border:1px solid #f5c542 !important; color:#ffe27a !important; background:transparent !important; border-radius:0 !important;",
        "html[data-theme] #btn-check-update:hover:not([disabled]) { border-color:#ffe27a !important; color:#ffe27a !important; background:rgba(245,197,66,.08) !important; }",
        "html[data-theme] #btn-check-update:focus-visible { outline:2px solid #f5c542 !important; outline-offset:2px !important; }",
        "html[data-theme] #btn-check-update[disabled] { border-color:rgba(245,197,66,.45) !important; color:rgba(255,226,122,.6) !important; opacity:1 !important; }",
    ):
        assert required in block, required
    assert ui.index("html[data-theme] .update-actions .btn-pill {") < block_start
    assert '<button id="btn-check-update" class="btn-pill btn-soft" type="button">Check for updates</button>' in ui


def test_schedule_time_picker_replaces_native_time_input_and_syncs_events():
    ui = _ui()
    assert '<input id="schedule-time" type="hidden" value="18:00" />' in ui
    assert re.search(r'<input[^>]*type="time"', ui) is None
    assert '<input id="schedule-time" class="input" type="time"' not in ui
    for required in (
        '<span class="label" id="schedule-time-label">Time</span>',
        '<button id="schedule-time-display" class="input schedule-time-display" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="schedule-time-panel"',
        '<span id="schedule-time-display-value">18:00</span>',
        '<span class="schedule-time-caret" aria-hidden="true"></span>',
        '<div id="schedule-time-panel" class="schedule-time-panel" role="dialog" aria-modal="false" aria-label="Choose a scheduled run time" hidden>',
        '<span id="schedule-time-panel-value" class="schedule-time-panel-value">18:00</span>',
        'data-schedule-preset="06:00">06:00</button>',
        'data-schedule-preset="21:00">21:00</button>',
        '<div id="schedule-time-hours" class="schedule-time-options" role="group" aria-label="Hour"></div>',
        '<div id="schedule-time-minutes" class="schedule-time-options" role="group" aria-label="Minute"></div>',
        '<button id="schedule-time-done" class="btn-pill btn-soft" type="button">Done</button>',
    ):
        assert required in ui, required
    for required in (
        "html[data-theme] .schedule-time-display { background:#0f0f0f !important; border:1px solid #363636 !important; border-radius:0 !important; color:#f5f5f5 !important;",
        ".schedule-time-panel[hidden] { display:none !important; }",
        "function normalizeScheduleTime(value) {",
        "function scheduleTimeValue() {",
        "function syncScheduleTimePicker() {",
        "function setScheduleTimeValue(value, notify) {",
        "function closeScheduleTimePanel(returnFocus) {",
        "function openScheduleTimePanel() {",
        "function buildScheduleTimeOptions() {",
        "for (let h = 0; h < 24; h += 1) {",
        "for (let m = 0; m < 60; m += 5) {",
        "btn.setAttribute('data-schedule-hour', value);",
        "btn.setAttribute('data-schedule-minute', value);",
        "const changed = scheduleTimeInput.value !== next;",
        "if (notify && changed) {",
        "scheduleTimeInput.dispatchEvent(new Event('input', { bubbles: true }));",
        "scheduleTimeInput.dispatchEvent(new Event('change', { bubbles: true }));",
        "scheduleTimePanel.hidden = false;",
        "scheduleTimeDisplay.setAttribute('aria-expanded', 'true');",
        "scheduleTimePanel.hidden = true;",
        "scheduleTimeDisplay.setAttribute('aria-expanded', 'false');",
        'if (event.key !== \'Escape\' || scheduleTimePanel.hidden) return;',
        "event.preventDefault();",
        "event.stopPropagation();",
        "if (scheduleTimePanel.contains(event.target) || scheduleTimeDisplay.contains(event.target)) return;",
        "if (scheduleTimeDisplay && scheduleTimePanel) {",
        "buildScheduleTimeOptions();",
        "syncScheduleTimePicker();",
    ):
        assert required in ui, required


def test_provider_logos_exist_and_are_wired_into_setup_settings_dashboard_and_status():
    expected = {
        "provider-gemini.svg": "M11.04 19.32",
        "provider-openai.svg": "M22.2819 9.8211",
        "provider-deepseek.svg": "M23.748 4.651",
        "provider-claude.svg": "m4.7144 15.9555",
    }
    for name, path_prefix in expected.items():
        svg = (TURBOSPARX / "icons" / name).read_text(encoding="utf-8")
        assert "<svg" in svg and path_prefix in svg, name
        assert "<title>" in svg, name

    ui = _ui()
    for required in (
        ".provider-logo {",
        "width:18px; height:18px;",
        "background-image:var(--provider-image);",
        ".provider-logo-gemini { --provider-image:url('/icons/provider-gemini.svg?v=3'); }",
        ".provider-logo-openai { --provider-image:url('/icons/provider-openai.svg?v=2'); }",
        ".provider-logo-deepseek { --provider-image:url('/icons/provider-deepseek.svg?v=2'); }",
        ".provider-logo-claude { --provider-image:url('/icons/provider-claude.svg?v=2'); }",
        ".provider-select-trigger {",
        "html[data-theme] .provider-select-wrap #f-provider { padding-left:10px !important; }",
        "id=\"provider-select-menu\"",
        "data-provider=\"gemini\"",
        "url('/icons/provider-gemini.svg?v=3')",
        '<span id="key-provider-logo" class="provider-logo provider-logo-gemini" aria-hidden="true"></span>',
        '<span id="f-provider-logo" class="provider-logo provider-logo-gemini" aria-hidden="true"></span>',
        '<button class="setup-provider-btn active" type="button" data-setup-provider="gemini"><span class="provider-logo provider-logo-gemini" aria-hidden="true"></span>Google Gemini <small>Recommended</small></button>',
        '<button class="setup-provider-btn" type="button" data-setup-provider="openai"><span class="provider-logo provider-logo-openai" aria-hidden="true"></span>OpenAI API</button>',
        '<button class="setup-provider-btn" type="button" data-setup-provider="deepseek"><span class="provider-logo provider-logo-deepseek" aria-hidden="true"></span>DeepSeek</button>',
        "const logoKey = (provider === 'openai' || provider === 'deepseek') ? provider : 'gemini';",
        "if (keyLogo) keyLogo.className = 'provider-logo provider-logo-' + logoKey;",
        "syncProviderDropdown();",
        "providerEl.className = 'dashboard-ai-provider provider-logo-' + logoKey;",
        "logo.className = 'provider-status-logo provider-logo provider-logo-' + key;",
        "if (key === 'gemini' || key === 'openai' || key === 'deepseek') {",
    ):
        assert required in ui, required

    assert 'id="key-dot"' not in ui
    assert "getElementById('key-dot')" not in ui
    assert ".sec-badge { font-size:9px !important; line-height:13px !important; }" in ui

    downloader = _read("TurboSparx/launcher/download_icons.ps1")
    for name in expected:
        assert f"'{name}'," in downloader, name
    assert "TurboSparx-Setup/1.3.7" in downloader
    assert "Simple Icons" in _read("TurboSparx/icons/README.txt")


# ── Startup, error screen and splash ────────────────────────────────────────


def test_startup_skips_file_preflight_and_checks_payload_after_98_percent():
    run_bat = _read("TurboSparx/run.bat")
    assert ":check_required_files" not in run_bat
    assert "call :check_required_files" not in run_bat
    assert "Checking installation files" not in run_bat

    bootstrap = run_bat[
        run_bat.index('if /i not "%~1"=="--worker" ('):
        run_bat.index("setlocal EnableDelayedExpansion")
    ]
    assert "call :failed" not in bootstrap
    assert "PAYLOAD_MISSING" not in bootstrap
    assert "run_hidden.vbs" in bootstrap
    assert "wscript.exe" in bootstrap

    progress98 = run_bat.index('call :progress 98 "Launching your TurboSparx workspace..."')
    payload = run_bat.index('set "PAYLOAD_MISSING="', progress98)
    payload_block = run_bat[payload:run_bat.index('set "SPARX_ROOT=%ROOT%"', payload)]
    for entry in (
        r"app\turbosparx_bot.py",
        r"app\launcher_ui.py",
        r"app\hud_script.py",
        r"app\maintenance_script.py",
        r"app\pricing.py",
        r"app\pricing.json",
        r"app\theme_data.py",
        r"launcher\startup.ps1",
        r"launcher\startup_splash.ps1",
        r"launcher\run_task.ps1",
        r"launcher\download_file.ps1",
        r"launcher\download_icons.ps1",
        r"launcher\browser_state.ps1",
        r"launcher\restore_update_backup.ps1",
        r"launcher\notify_done.ps1",
    ):
        assert entry in payload_block, entry
        assert (TURBOSPARX / entry.replace("\\", "/")).is_file(), entry
    assert 'if not exist "%ROOT%%%F" (' in payload_block
    assert r'echo [TurboSparx setup] Missing installation file: %%F' in payload_block
    assert 'set "PAYLOAD_MISSING=1"' in payload_block
    assert 'if defined PAYLOAD_MISSING (' in payload_block
    assert 'call :failed "TS-1012" "TurboSparx installation files are incomplete. Re-extract the full ZIP and relaunch run.bat."' in payload_block
    assert payload_block.index('if defined PAYLOAD_MISSING (') < payload_block.index('call :failed "TS-1012"')
    assert "requirements.txt" not in payload_block
    assert r"icons\\" not in payload_block


def test_error_screen_catalog_covers_all_codes_and_fixability():
    screen = _read("TurboSparx/launcher/error_screen.ps1")
    for required in (
        "[string]$RootPath = '',",
        "[string]$ErrorFile = 'runtime\\startup_error.txt',",
        "[string]$LogFile = 'runtime\\startup.log'",
        "if ($code -notmatch '^TS-[0-9]{4}$') { $code = 'TS-1099' }",
        "if (-not $message) { $message = 'TurboSparx stopped unexpectedly. Check runtime\\startup.log for details.' }",
        "if (-not $catalog.ContainsKey($code)) { $code = 'TS-1099' }",
        "if ($rawLog.Length -gt 8000) { $rawLog = $rawLog.Substring($rawLog.Length - 8000) }",
        "'Startup log (last 8000 characters):'",
        "$(if ($logTail) { $logTail } else { '(startup log unavailable)' })",
        "Title=\"TurboSparx setup error\"",
        'Width="560" SizeToContent="Height" MaxHeight="700"',
        'Background="#0d0d0d" BorderBrush="#3a3a3a"',
        'x:Name="CodeText"',
        'x:Name="TitleText"',
        'x:Name="FixableBadge"',
        'x:Name="FixableText"',
        'x:Name="MessageText"',
        'x:Name="StepsPanel"',
        'x:Name="DetailsBox" Style="{StaticResource FlatTextBox}" IsReadOnly="True" AcceptsReturn="True" TextWrapping="Wrap" VerticalScrollBarVisibility="Auto" Height="112"',
        'x:Name="CopyButton"',
        'x:Name="CloseButton"',
        'x:Name="DiscordButton" Grid.Column="0" Width="44" Height="44" Padding="0"',
        "Data=\"M20.317 4.3698",
        'Fill="#bdbdbd"',
        "Start-Process -FilePath 'https://discord.gg/zY4wkTTwsG'",
        "[System.Windows.Clipboard]::SetText($script:detailsText)",
        "if ($e.Key -eq [System.Windows.Input.Key]::Escape) { $window.Close() }",
        "$window.DragMove()",
        "$fixableText.Text = 'Fixable locally'",
        "$fixableText.Text = 'Not fixable locally'",
        "'Error code: ' + $code",
        "'Fixable locally: ' + $fixableWord",
        "'Message: ' + $message",
        "$ui = @'",
        "[void]$window.ShowDialog()",
    ):
        assert required in screen, required

    entries = list(re.finditer(r"(?m)^    '(TS-\d{4})' = @\{\n(.*?)^    \}", screen, re.S))
    catalog = {m.group(1): m.group(2) for m in entries}
    expected_fixable = {
        "TS-1001": True,
        "TS-1002": True,
        "TS-1003": True,
        "TS-1004": True,
        "TS-1005": True,
        "TS-1006": True,
        "TS-1007": True,
        "TS-1008": True,
        "TS-1009": True,
        "TS-1010": True,
        "TS-1011": False,
        "TS-1012": True,
        "TS-1013": True,
        "TS-1099": False,
    }
    assert set(catalog) == set(expected_fixable)
    for code, fixable in expected_fixable.items():
        body = catalog[code]
        assert "Title = '" in body and "Steps = @(" in body, code
        assert ("Fixable = $true" if fixable else "Fixable = $false") in body, code
        steps = re.findall(r"'(.*?)'\s*$", body, re.M)
        assert len(steps) >= 2, code
    assert "not fixable locally" in catalog["TS-1011"].lower()
    assert "not fixable locally" in catalog["TS-1099"].lower()
    for code in ("TS-1001", "TS-1002", "TS-1003", "TS-1004", "TS-1005", "TS-1006", "TS-1007", "TS-1008", "TS-1009", "TS-1010", "TS-1012", "TS-1013"):
        assert "Fixable = $true" in catalog[code], code
        assert "Not fixable locally" not in catalog[code], code


def test_run_bat_uses_coded_failures_and_launches_error_screen():
    run_bat = _read("TurboSparx/run.bat")
    for code in (
        "TS-1001", "TS-1002", "TS-1003", "TS-1004", "TS-1005", "TS-1006",
        "TS-1007", "TS-1008", "TS-1009", "TS-1010", "TS-1011", "TS-1012", "TS-1013",
    ):
        assert f'call :failed "{code}"' in run_bat, code
    calls = re.findall(r'call :failed "([^"]*)"(?: "([^"]*)")?', run_bat)
    assert calls
    for first, second in calls:
        assert re.fullmatch(r"TS-\d{4}", first), first
        assert second, first

    assert "rem %1 = error code (TS-xxxx), %2 = message. Legacy single-argument calls map to TS-1099." in run_bat
    assert 'set "FAIL_CODE=%~1"' in run_bat
    assert 'set "FAIL_MSG=%~2"' in run_bat
    assert 'set "FAIL_MSG=%~1"' in run_bat
    assert 'set "FAIL_CODE=TS-1099"' in run_bat
    assert '>>"%STARTUP_LOG%" echo [TurboSparx setup] FAILED: %FAIL_CODE% - %FAIL_MSG%' in run_bat
    assert 'set "ERROR_FILE=%RUNTIME%\\startup_error.txt"' in run_bat
    assert '> "!ERROR_TMP!" echo %FAIL_CODE%' in run_bat
    assert '>>"!ERROR_TMP!" echo %FAIL_MSG%' in run_bat
    assert 'echo FAILED^|%FAIL_CODE%^|%FAIL_MSG%' in run_bat
    assert "ping -n 2 127.0.0.1 >nul" in run_bat
    assert (
        'if exist "%ROOT%launcher\\error_screen.ps1" start "" powershell.exe -NoLogo -NoProfile '
        '-ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%ROOT%launcher\\error_screen.ps1" '
        '-RootPath "%ROOT_NOSLASH%" -ErrorFile "%ERROR_FILE%" -LogFile "%STARTUP_LOG%"'
    ) in run_bat


@pytest.mark.skipif(os.name != "nt", reason="cmd.exe run.bat :failed fixture")
def test_run_bat_failed_tail_writes_error_and_status_files(tmp_path):
    run_bat = _read("TurboSparx/run.bat")
    match = re.search(r"(?m)^:failed\r?\n", run_bat)
    assert match, "run.bat must define :failed"
    tail = run_bat[match.start():].replace("\r\n", "\n").replace("\n", "\r\n")

    def run_failed(args: str, name: str) -> tuple[Path, Path, Path, Path]:
        root = tmp_path / name
        runtime = root / "runtime"
        runtime.mkdir(parents=True)
        log = runtime / "startup.log"
        status = runtime / "status.txt"
        bat = root / "failed_fixture.bat"
        prefix = (
            "@echo off\r\n"
            "setlocal EnableExtensions EnableDelayedExpansion\r\n"
            f'set "ROOT={root}\\"\r\n'
            f'set "ROOT_NOSLASH={root}"\r\n'
            f'set "RUNTIME={runtime}"\r\n'
            f'set "STARTUP_LOG={log}"\r\n'
            f'set "STATUS_FILE={status}"\r\n'
            f"call :failed {args}\r\n"
            "exit /b %errorlevel%\r\n"
        )
        bat.write_bytes((prefix + tail).encode("ascii"))
        result = subprocess.run(
            ["cmd.exe", "/d", "/c", str(bat)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        assert result.returncode == 0, (result.stdout, result.stderr)
        return runtime / "startup_error.txt", status, log, root

    error_file, status_file, log_file, _ = run_failed('"TS-1004" "Could not create the isolated Python environment."', "coded")
    assert error_file.read_text(encoding="utf-8").splitlines() == [
        "TS-1004",
        "Could not create the isolated Python environment.",
    ]
    assert status_file.read_text(encoding="utf-8").strip() == "FAILED|TS-1004|Could not create the isolated Python environment."
    log_text = log_file.read_text(encoding="utf-8")
    assert "[TurboSparx setup] FAILED: TS-1004 - Could not create the isolated Python environment." in log_text
    # No launcher/error_screen.ps1 exists in the fixture root, so nothing launches.

    error_file, status_file, log_file, _ = run_failed('"Legacy single-argument failure."', "legacy")
    assert error_file.read_text(encoding="utf-8").splitlines() == [
        "TS-1099",
        "Legacy single-argument failure.",
    ]
    assert status_file.read_text(encoding="utf-8").strip() == "FAILED|TS-1099|Legacy single-argument failure."
    assert "[TurboSparx setup] FAILED: TS-1099 - Legacy single-argument failure." in log_file.read_text(encoding="utf-8")


def test_startup_splash_shows_coded_failure_and_closes_quickly():
    splash = _read("TurboSparx/launcher/startup_splash.ps1")
    for required in (
        "$script:failedSince = $null",
        "# New workers publish FAILED|TS-xxxx|message; legacy files only carry FAILED|message.",
        "if ($parts.Count -ge 3 -and $parts[1] -match '^TS-[0-9]{4}$') {",
        "$code = $parts[1]",
        "$msg = (@($parts[2..($parts.Count - 1)]) -join '|')",
        "} elseif ($parts.Count -gt 1 -and $parts[1]) {",
        "$msg = (@($parts[1..($parts.Count - 1)]) -join '|')",
        "if (-not $msg) { $msg = 'Setup failed' }",
        "$stageText.Text = if ($code) { $code + ' - ' + $msg } else { $msg }",
        "$detailText.Text = if ($code) { 'Setup stopped (' + $code + ')' } else { 'Setup stopped' }",
        "$footText.Text = 'Opening the TurboSparx error screen...'",
        "$script:failedSince = [DateTime]::UtcNow",
        "# On failure, get the splash out of the way quickly so the error screen is visible.",
        "if ($script:failedSince -and ([DateTime]::UtcNow - $script:failedSince).TotalSeconds -gt 0.55) {",
        "$timer.Stop(); $window.Close()",
    ):
        assert required in splash, required
    failure_branch = splash[splash.index("'FAILED' {"):splash.index("'CANCELLED' {")]
    assert "$script:failedSince = [DateTime]::UtcNow" in failure_branch
    auto_close = splash[splash.index("if ($script:failedSince -and"):]
    assert auto_close.index("$timer.Stop(); $window.Close()") < auto_close.index("})")
    assert "Check runtime\\startup.log, then relaunch run.bat." not in splash
