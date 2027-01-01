"""Offline feature tests for the v1.2.8 UI, icon and performance fixes."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TURBOSPARX = ROOT / "TurboSparx"


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _ui() -> str:
    return _read("TurboSparx/app/launcher_ui.py")


def _index() -> str:
    return _read("index.html")


def test_v128_changelog_and_version_notes_remain_available():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.2.8": [')
    end = bot.index('"1.2.7": [', start)
    notes = bot[start:end]
    assert notes.count("\n        \"") == 6
    for phrase in (
        "Download Installer",
        "ASCII background",
        "Provider logos",
        "borderless",
        "Uses Windows Task Scheduler for every enabled run.",
        "Up to date",
    ):
        assert phrase.lower() in notes.lower(), phrase



def test_v130_changelog_describes_interface_and_idle_performance_updates():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.0": [')
    end = bot.index('"1.2.9": [', start)
    notes = bot[start:end]
    assert notes.count("\n        \"") == 5
    for phrase in (
        "square corners",
        "v1.2.5 layout",
        "Google Gemini",
        "10 FPS",
        "updater worker",
    ):
        assert phrase.lower() in notes.lower(), phrase


def test_landing_download_and_github_buttons_stay_locked_until_countdown_ends():
    html = _index()
    dl_tag = html[html.index('<button id="dl-btn"'):]
    dl_tag = dl_tag[:dl_tag.index(">") + 1]
    assert 'disabled aria-disabled="true"' in dl_tag

    github_tag = html[html.index('<a id="github-btn"'):]
    github_tag = github_tag[:github_tag.index(">") + 1]
    assert 'data-href="https://github.com/x3studios/home"' in github_tag
    assert 'aria-disabled="true"' in github_tag
    assert 'tabindex="-1"' in github_tag
    assert " href=" not in github_tag

    style_start = html.index(".btn-github:hover")
    style = html[style_start:html.index("INTERACTIVE MINI-FAQ TABS", style_start)]
    assert '.btn-primary:disabled,' in style
    assert '.btn-github[aria-disabled="true"] {' in style
    for needle in ("cursor: not-allowed;", "opacity: 0.46;", "filter: grayscale(1);"):
        assert needle in style, needle
    assert "html[data-theme] .btn-primary:disabled" not in style

    # Only the countdown tick unlocks the controls, and only once diff <= 0.
    assert html.count("setReleaseLocked(false);") == 1
    tick_start = html.index("function tick()")
    tick_body = html[tick_start:html.index("function armExactUnlockTimer", tick_start)]
    unlock_at = tick_body.index("setReleaseLocked(false);")
    assert unlock_at > tick_body.index("if (diff <= 0)")
    assert unlock_at < tick_body.index("const sec = Math.floor(diff / 1000);")
    assert tick_body.count("setReleaseLocked(true);") == 1
    assert tick_body.index("setReleaseLocked(true);") > tick_body.index("if (diff <= 0)")
    assert tick_body.index("setReleaseLocked(true);") < tick_body.index("const sec = Math.floor(diff / 1000);")

    # The hidden fireworks test shortcut only starts confetti and never unlocks.
    shortcut_start = html.index("const isCtrlQ =")
    shortcut = html[shortcut_start:html.index("/* =========================================================", shortcut_start)]
    assert "startConfetti();" in shortcut
    assert "setReleaseLocked" not in shortcut
    assert "releaseControlsUnlocked" not in shortcut

    # Confetti code has no reference to the release lock at all.
    confetti_start = html.index("1b. RELEASE CONFETTI")
    confetti_end = html.index("2. COUNTDOWN", confetti_start)
    confetti = html[confetti_start:confetti_end]
    assert "setReleaseLocked" not in confetti
    assert "releaseControlsUnlocked" not in confetti

    # Both controls block activation while locked and work normally after unlock.
    lock_fn = html[html.index("function setReleaseLocked(locked)"):html.index("async function resolveLatestStableZipUrl()")]
    assert 'githubBtn.removeAttribute("href");' in lock_fn
    assert 'githubBtn.setAttribute("aria-disabled", "true");' in lock_fn
    assert 'githubBtn.setAttribute("href", githubBtn.getAttribute("data-href") || "https://github.com/x3studios/home");' in lock_fn
    assert 'githubBtn.setAttribute("aria-disabled", "false");' in lock_fn
    assert "githubBtn.removeAttribute(\"tabindex\");" in lock_fn
    assert "applyDownloadButtonState();" in lock_fn
    assert "dlBtn.disabled = locked || downloadBusy;" in html
    github_click = html[html.index('githubBtn.addEventListener("click"'):]
    assert "if (!releaseControlsUnlocked" in github_click[:260]
    assert "event.preventDefault();" in github_click[:320]
    dl_click = html[html.index('dlBtn.addEventListener("click"'):]
    assert "if (dlBtn.disabled) return;" in dl_click[:120]
    assert "if (!releaseControlsUnlocked) return;" in dl_click[:240]


def test_ascii_background_uses_precomputed_waves_and_sprite_atlas_without_per_cell_text():
    ui = _ui()
    start = ui.index("  const asciiEngine = (() => {")
    end = ui.index("  function cleanBrandLogo(img)", start)
    engine = ui[start:end]

    for needle in (
        "const MIN_GLYPH_IDX = 3;",
        "const CELL_W = 16;",
        "const CELL_H = 20;",
        "const POINTER_RADIUS = 245;",
        "let targetFps = 60;",
        "let frameInterval = 1000 / targetFps;",
        "let nextFrameAt = 0;",
        "nextFrameAt += frameInterval;",
        "const ALPHA_LEVELS = 29;",
        "function buildAtlas(isInverted) {",
        "sheet.width = count * CELL_W;",
        "sheet.height = ALPHA_LEVELS * CELL_H;",
        "octx.fillText(glyphs[MIN_GLYPH_IDX + gi], gi * CELL_W, level * CELL_H);",
        "colWave = new Float64Array(cols);",
        "rowWave = new Float64Array(rows);",
        "diagWave = new Float64Array(cols + rows);",
        "for (let c = 0; c < cols; c++) colWave[c] = Math.sin(c * 0.16 + t * 1.3);",
        "for (let r = 0; r < rows; r++) rowWave[r] = Math.cos(r * 0.21 - t * 0.9);",
        "for (let k = 0, n = cols + rows; k < n; k++) diagWave[k] = Math.sin(k * 0.11 + t * 0.7);",
        "function cancelScheduledFrame() {",
        "function requestFrame() {",
        "if (targetFps === 60) {",
        "rafId = requestAnimationFrame(draw);",
        "frameTimer = window.setTimeout(() => {",
        "const remaining = nextFrameAt ? nextFrameAt - performance.now() : frameInterval;",
        "}, Math.max(0, remaining - 4));",
        "if (frameTimer !== null) clearTimeout(frameTimer);",
        "if (document.hidden) {",
        "document.hasFocus()",
        "ctx.drawImage(",
        "ctx.imageSmoothingEnabled = false;",
    ):
        assert needle in engine, needle

    draw_fn = engine[engine.index("function draw(ts) {"):engine.index("window.addEventListener('resize'")]
    assert "fillText" not in draw_fn
    assert "ctx.font" not in draw_fn
    assert "ctx.fillStyle" not in draw_fn
    assert "requestFrame();" in draw_fn
    assert "requestAnimationFrame(draw)" not in draw_fn
    assert "const rowCos = rowWave[r];" in draw_fn
    assert "let v = (colWave[c] + rowCos + diagWave[c + r]) * 0.333;" in draw_fn
    assert "devicePixelRatio" not in engine
    assert "scheduleNextFrame" not in engine
    # Pointer-distance math only runs inside the pointer's bounding box.
    assert "if (rowPointerActive && c >= cMin && c <= cMax) {" in draw_fn
    assert "if (pointerActive) {" in draw_fn


def test_provider_logos_are_full_colour_and_stale_icons_refresh_automatically():
    icons = TURBOSPARX / "icons"
    expected_colours = {
        "provider-gemini.svg": ("#EA4335", "#4285F4", "#34A853", "#FBBC05", "gradient"),
        "provider-openai.svg": ('fill="#FFFFFF"',),
        "provider-deepseek.svg": ("#4D6BFE", "gradient"),
        "provider-claude.svg": ("#D97757",),
    }
    for name, markers in expected_colours.items():
        svg = (icons / name).read_text(encoding="utf-8")
        for marker in markers:
            assert marker in svg, (name, marker)

    ui = _ui()
    for provider in ("openai", "deepseek", "claude"):
        assert f"--provider-image:url('/icons/provider-{provider}.svg?v=2');" in ui
    assert "--provider-image:url('/icons/provider-gemini.svg?v=3');" in ui
    assert "url('/icons/provider-gemini.svg?v=3')" in ui
    assert "url('/icons/provider-gemini.svg')" not in ui
    assert "url('/icons/provider-openai.svg')" not in ui
    assert "url('/icons/provider-deepseek.svg')" not in ui
    assert "url('/icons/provider-claude.svg')" not in ui

    bot = _read("TurboSparx/app/turbosparx_bot.py")
    icon_handler = bot[bot.index('elif self.path.startswith("/icons/"):'):]
    icon_handler = icon_handler[:icon_handler.index("elif self.path == \"/api/state\":")]
    assert 'self.send_header("Cache-Control", "no-store")' in icon_handler
    assert icon_handler.index('raw = GEMINI_PROVIDER_ICON_SVG.encode("utf-8")') < icon_handler.index('self.send_response(200)') < icon_handler.index("self.wfile.write(raw)")
    assert 'self.send_header("Content-Type", "image/svg+xml; charset=utf-8")' in icon_handler
    assert 'if icon_name == "provider-gemini.svg":' in icon_handler
    assert 'raw = GEMINI_PROVIDER_ICON_SVG.encode("utf-8")' in icon_handler
    assert 'GEMINI_PROVIDER_ICON_SVG = """' in bot

    downloader = _read("TurboSparx/launcher/download_icons.ps1")
    for needle in (
        "function Test-IconContent([string]$Name, [string]$Text) {",
        "function Test-IconFile([string]$Path, [string]$Name) {",
        "return (Test-IconContent $Name $text)",
        "Test-IconContent $name $text",
        "'provider-gemini.svg' { return ($Text -match '#EA4335' -and $Text -match '#4285F4' -and $Text -match '#34A853' -and $Text -match '#FBBC05' -and $Text -match 'gradient') }",
        "'provider-openai.svg' { return ($Text -match 'fill=\"#FFFFFF\"') }",
        "'provider-deepseek.svg' { return ($Text -match '#4D6BFE' -and $Text -match 'gradient') }",
        "'provider-claude.svg' { return ($Text -match '#D97757') }",
        "TurboSparx-Setup/1.7.0",
    ):
        assert needle in downloader, needle
    assert "Test-IconFile (Join-Path $TargetDir $name) $name" in downloader

    run_bat = _read("TurboSparx/run.bat")
    fast_start = run_bat.index("rem Fast launch:")
    fast_end = run_bat.index("\n:normal_setup", fast_start)
    fast_path = run_bat[fast_start:fast_end]
    assert 'findstr /c:"icons-v2" "%READY_STAMP%" >nul 2>&1' in fast_path
    assert "if errorlevel 1 goto :normal_setup" in fast_path
    assert fast_path.index('findstr /c:"icons-v2"') < fast_path.index('if errorlevel 1 goto :normal_setup')
    assert '> "%READY_STAMP%" echo ready icons-v2' in run_bat
    assert "find_spec(" not in fast_path
    assert '"%PYTHON%" -c' not in fast_path


def test_available_model_rows_use_normal_outlines_without_left_stripes():
    ui = _ui()
    base_start = ui.index("  .model-opt, .model-manager-panel .model-opt {")
    base_end = ui.index("  .model-opt .model-order-num {", base_start)
    base = ui[base_start:base_end]
    assert "border:1px solid var(--ts-line) !important;" in base
    assert "border:0 !important;" not in base
    assert "box-shadow:none !important;" in base
    assert ".model-opt:hover { background:var(--surface-hover) !important; border-color:color-mix(in srgb,var(--indigo) 28%,var(--ts-line)) !important;" in base
    assert "box-shadow:inset 3px 0 0" not in base

    theme_start = ui.index("  html[data-theme] .model-opt, html[data-theme] .model-manager-panel .model-opt {")
    theme_end = ui.index("  html[data-theme] .model-opt .model-order-num {", theme_start)
    theme = ui[theme_start:theme_end]
    assert "background:#0a0a0a !important; border:1px solid #2a2a2a !important; border-radius:0 !important;" in theme
    assert "border:0 !important;" not in theme
    assert "box-shadow:none !important;" in theme
    assert "html[data-theme] .model-opt:hover { background:#1a1a1a !important; border-color:#484848 !important; transform:none !important; }" in theme
    assert "html[data-theme] .model-opt.selected { background:rgba(220,220,220,.07) !important; border-color:rgba(220,220,220,.5) !important; box-shadow:none !important; }" in theme

    for needle in (
        ".model-opt .model-tag { display:inline-flex; align-items:center; padding:2px 7px; border:0; border-radius:5px;",
        ".model-opt .model-tier { display:inline-flex !important; align-items:center; width:auto !important; margin:0 !important; padding:2px 7px !important; border:0 !important; border-radius:5px !important;",
        ".model-selected-badge { display:none; align-items:center; padding:3px 8px; border:0; border-radius:5px;",
        ".model-note.model-empty { display:flex !important; align-items:center; justify-content:center; width:100%; min-height:78px; padding:16px !important; border:0 !important; border-radius:10px !important;",
        "html[data-theme] .model-opt .model-tag { background:#1d1d1d !important; border:0 !important;",
        "html[data-theme] .model-opt .model-tier { border-radius:5px !important;",
        "html[data-theme] .model-opt .model-tier.tier-free { color:#d2d2d2 !important; background:#1e1e1e !important; border:0 !important; }",
        "html[data-theme] .model-opt .model-tier.tier-paid { color:#f2f2f2 !important; background:#2a2a2a !important; border:0 !important; }",
        "html[data-theme] .model-selected-badge { background:#2a2a2a !important; color:#ededed !important; border:0 !important;",
        "html[data-theme] .model-note.model-empty { background:#101010 !important; border:0 !important; border-radius:8px !important;",
    ):
        assert needle in ui, needle
    assert "border:1px dashed #363636" not in base
    assert "border:1px dashed #363636" not in theme

def test_schedule_footer_uses_new_task_scheduler_wording():
    ui = _ui()
    assert '<div class="schedule-foot-note">Uses Windows Task Scheduler for every enabled run.</div>' in ui
    assert "Saving updates Windows Task Scheduler for every enabled run." not in ui
    assert ui.count("Uses Windows Task Scheduler for every enabled run.") == 1
    foot_start = ui.index(".schedule-panel-foot {")
    foot_end = ui.index("}", foot_start)
    assert "border-top" not in ui[foot_start:foot_end]
    assert "html[data-theme] .schedule-panel-foot { border-top:0 !important; }" in ui


def test_up_to_date_header_notice_is_neutral_disabled_and_only_when_current():
    ui = _ui()
    assert ".update-header-notice.is-current { color:var(--muted); }" in ui
    assert "html[data-theme] .update-header-notice.is-current { color:#808080 !important; }" in ui
    assert "noticeText = 'Up to date \\u00b7 v' + (state.version || latest);" in ui
    assert "noticeTitle = 'TurboSparx is up to date on v' + (state.version || latest);" in ui
    assert "noticeClass = 'update-header-notice is-current';" in ui
    assert "noticeDisabled = true;" in ui
    render_fn = ui[ui.index("  function renderUpdateUI() {"):ui.index("  async function refreshUpdateState()")]
    assert "const upToDate = Boolean(" in render_fn
    assert "u.checked && !u.checking && !u.applying && !u.restarting && !ready && !available" in render_fn
    assert "&& !u.error && u.status !== 'error'" in render_fn
    assert "} else if (upToDate) {" in render_fn
    assert "notice.hidden = false;" in render_fn
    assert "let noticeText = 'v' + (state.version || '');" in render_fn
    assert "noticeTitle = 'TurboSparx is up to date on v' + (state.version || latest);" in render_fn
    assert "Checking GitHub for the latest stable release" not in ui

    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the offline update-notice render simulation")

    runner = """
const fs = require('fs');
const vm = require('vm');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const results = {};
for (const spec of payload.specs) {
  const nodes = {};
  function node(id) {
    if (!nodes[id]) nodes[id] = { hidden: false, disabled: false, className: '', textContent: '', title: '', innerHTML: '', checked: false, attrs: {}, setAttribute: function (name, value) { this.attrs[name] = value; } };
    return nodes[id];
  }
  const sandbox = {
    document: { getElementById: node },
    state: JSON.parse(JSON.stringify(spec.state)),
    setFeedbackMessage: function () {},
  };
  vm.createContext(sandbox);
  vm.runInContext(payload.source, sandbox);
  const notice = nodes['update-header-notice'];
  results[spec.key] = {
    hidden: notice.hidden,
    disabled: notice.disabled,
    className: notice.className,
    textContent: notice.textContent,
    title: notice.title,
    statusText: (nodes['update-status-text'] || {}).textContent || '',
  };
}
fs.writeFileSync(process.argv[3], JSON.stringify(results));
"""
    base_update = {
        "checked": False,
        "checking": False,
        "applying": False,
        "restarting": False,
        "ready": False,
        "available": False,
        "error": "",
        "status": "",
        "latest_version": "",
        "progress_phase": "",
        "progress_percent": 0,
        "downloaded_bytes": 0,
        "total_bytes": 0,
        "message": "",
    }
    specs = [
        {
            "key": "current",
            "state": {
                "version": "1.3.2",
                "autoUpdate": True,
                "update": {**base_update, "checked": True, "status": "up_to_date", "latest_version": "1.3.2"},
            },
        },
        {
            "key": "available",
            "state": {
                "version": "1.3.1",
                "autoUpdate": True,
                "update": {**base_update, "checked": True, "available": True, "status": "available", "latest_version": "1.3.2"},
            },
        },
        {
            "key": "unchecked",
            "state": {"version": "1.3.1", "autoUpdate": True, "update": dict(base_update)},
        },
        {
            "key": "checking",
            "state": {
                "version": "1.3.1",
                "autoUpdate": True,
                "update": {**base_update, "checking": True, "status": "checking"},
            },
        },
        {
            "key": "error",
            "state": {
                "version": "1.3.1",
                "autoUpdate": True,
                "update": {**base_update, "checked": True, "status": "error", "error": "offline"},
            },
        },
    ]
    source = ui[ui.index("  function renderUpdateUI() {"):ui.index("  async function refreshUpdateState()")] + "\nrenderUpdateUI();"
    with tempfile.TemporaryDirectory(prefix="ts_v128_update_") as tmp:
        tmpdir = Path(tmp)
        runner_path = tmpdir / "runner.js"
        payload_path = tmpdir / "payload.json"
        out_path = tmpdir / "out.json"
        runner_path.write_text(runner, encoding="utf-8")
        payload_path.write_text(json.dumps({"source": source, "specs": specs}), encoding="utf-8")
        completed = subprocess.run(
            [node, str(runner_path), str(payload_path), str(out_path)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        results = json.loads(out_path.read_text(encoding="utf-8"))

    current = results["current"]
    assert current["hidden"] is False
    assert current["disabled"] is True
    assert current["className"] == "update-header-notice is-current"
    assert current["textContent"] == "Up to date · v1.3.2"
    assert current["title"] == "TurboSparx is up to date on v1.3.2"

    available = results["available"]
    assert available["hidden"] is False
    assert available["disabled"] is False
    assert available["className"] == "update-header-notice"
    assert "Update available (v1.3.2)" in available["textContent"]

    for key in ("unchecked", "checking", "error"):
        item = results[key]
        assert item["hidden"] is False, key
        assert item["className"] == "update-header-notice is-current", key
        assert item["textContent"] == "v1.3.1", key
        assert item["title"] == "TurboSparx v1.3.1", key
        assert item["disabled"] is True, key
        if key == "error":
            assert item["statusText"] == "Update check failed.", key
        else:
            assert item["statusText"] == "", key


def test_v129_provider_status_uses_logo_without_redundant_dot():
    ui = _read("TurboSparx/app/launcher_ui.py")
    start = ui.index("async function renderProviderStatus()")
    end = ui.index("\n  function usageFilterValues()", start)
    render = ui[start:end]
    assert "provider-status-logo provider-logo provider-logo-" in render
    assert "const dot = document.createElement('i')" not in render
    assert "name.appendChild(dot)" not in render
    assert ".provider-status-name i" not in ui

def test_changelog_and_provider_dropdowns_have_square_corners():
    ui = _ui()
    assert "html[data-theme] .setup-window.changelog-window {\n    width:470px; height:auto; max-height:min(540px, calc(100vh - 32px)); border-radius:0;" in ui
    assert "border-radius:0 !important; background:var(--surface) !important;" in ui
    assert "border:1px solid var(--card-border); border-radius:0;" in ui
    assert "border:1px solid transparent; border-radius:0;" in ui


def test_idle_ui_pauses_animation_and_does_not_spawn_pricing_worker():
    ui = _ui()
    engine = ui[ui.index("  const asciiEngine = (() => {"):ui.index("  function cleanBrandLogo(img)")]
    assert "let targetFps = 60;" in engine
    assert "if (targetFps === 60)" in engine
    assert "rafId = requestAnimationFrame(draw);" in engine
    assert "targetFps <= 0" in engine
    assert "cancelScheduledFrame();" in engine
    assert "document.addEventListener('visibilitychange', () => {" in engine
    assert "window.addEventListener('blur', () => {" in engine
    assert "window.addEventListener('focus', () => {" in engine
    assert "requestAnimationFrame(draw)" in engine
    assert 'id="background-performance-section"' in ui
    assert '<input id="f-ascii-fps" type="hidden" value="60" />' in ui
    for option in ('data-ascii-fps="off"', 'data-ascii-fps="5"', 'data-ascii-fps="15"', 'data-ascii-fps="24"',
                   'data-ascii-fps="30"', 'data-ascii-fps="60"'):
        assert option in ui
    assert 'data-ascii-fps="monitor"' not in ui
    assert 'id="f-ascii-custom-fps"' in ui
    assert 'id="f-ascii-mouse-reactivity"' in ui
    assert "ascii_fps:asciiFps," in ui
    assert "async function persistAsciiFps(value)" in ui
    assert "state.asciiFps = normaliseAsciiFps(data.ascii_fps);" in ui
    assert "window.setTimeout(refreshUpdateStateLoop, updateBusy ? 1000 : (document.hidden ? 30000 : 15000));" in ui
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert "sync_pricing_async(cache_path=PRICING_CACHE_FILE)" not in bot
    assert "await asyncio.to_thread(auto_update_thread.join, 2.0)" in bot


def test_dashboard_defers_heavy_optional_imports_until_needed():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    top_level = "\\n".join(
        line for line in bot.splitlines()
        if line and not line[0].isspace()
    )
    assert "from google import genai" not in top_level
    assert "from google.genai import types" not in top_level
    assert "from playwright.async_api import async_playwright" not in top_level
    assert "import keyboard" not in top_level
    assert "from hud_script import HUD_SCRIPT" not in top_level
    assert "from maintenance_script import _POST_EXIT_MAINTENANCE_SCRIPT" not in top_level
    assert "def _ensure_genai_sdk():" in bot
    assert "def _ensure_keyboard():" in bot
    assert "from playwright.async_api import async_playwright" in bot[bot.index("async def launch_app_screen()"):]
    assert "from hud_script import HUD_SCRIPT" in bot[bot.index("async def run(self):"):]
    assert "from maintenance_script import _POST_EXIT_MAINTENANCE_SCRIPT" in bot[bot.index("def schedule_post_exit_action"):]
    assert "AUTO_UPDATE_INTERVAL_SECONDS = 1800" in bot
    dashboard_start = bot.index("async def launch_app_screen():")
    dashboard_end = bot.index("\nclass SparxBot", dashboard_start)
    dashboard = bot[dashboard_start:dashboard_end]
    assert 'await page.wait_for_load_state("load", timeout=3000)' not in dashboard
    assert "await page.wait_for_timeout(300)" not in dashboard

def test_v131_changelog_documents_gemini_delivery_and_low_idle_work():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.1": [')
    end = bot.index('"1.3.0": [', start)
    notes = bot[start:end]
    assert sum(1 for line in notes.splitlines() if line.startswith("        ") and line.strip().startswith(chr(34))) == 4
    for phrase in (
        "Gemini provider icon endpoint",
        "30 minutes",
        "5 FPS",
        "redundant second Python dependency probe",
        "window closes",
    ):
        assert phrase.lower() in notes.lower(), phrase

def test_v132_changelog_documents_60_fps_default_and_settings_control():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.2": [')
    end = bot.index('"1.3.1": [', start)
    notes = bot[start:end]
    assert "60 FPS" in notes
    assert "15 FPS" in notes
    assert "30 FPS" in notes
    ui = _ui()
    assert 'id="f-ascii-fps"' in ui
    assert "targetFps = 60" in ui




def test_v135_model_list_top_fade_gradient():
    ui = _ui()
    for needle in (
        'class="model-list-wrap" id="model-list-wrap"',
        ".model-list-wrap { position:relative; }",
        ".model-list-wrap::before, .model-list-wrap::after {",
        "background:linear-gradient(to bottom, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%);",
        ".model-list-wrap::before { top:0; }",
        ".model-list-wrap::after {",
        "background:linear-gradient(to top, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%);",
        "html[data-theme] .model-list-wrap::before {",
        "html[data-theme] .model-list-wrap::after {",
        "pointer-events:none;",
        "function updateModelListFade()",
        "wrap.classList.toggle('has-scroll-top', list.scrollTop > 2);",
        "wrap.classList.toggle('has-scroll-bottom', list.scrollTop + list.clientHeight < list.scrollHeight - 2);",
        ".model-list-wrap.has-scroll-top::before { opacity:1; }",
        ".model-list-wrap.has-scroll-bottom::after { opacity:1; }",
        "modelListEl.addEventListener('scroll', updateModelListFade, { passive: true });",
    ):
        assert needle in ui, needle
    assert "linear-gradient(to bottom, #000 0%" not in ui
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.5": [')
    end = bot.index('"1.3.4": [', start)
    notes = bot[start:end]
    assert "gradient" in notes.lower()
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.5 RELEASE DETAILS" in manifest
    assert "v1.3.4 RELEASE DETAILS" in manifest


def test_v134_models_and_background_settings_controls():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.4": [')
    end = bot.index('"1.3.3": [', start)
    notes = bot[start:end]
    for phrase in ("checkbox", "monospace", "Monitor Auto", "React to mouse", "random non-blank still frame"):
        assert phrase.lower() in notes.lower(), phrase

    ui = _ui()
    for needle in (
        "model-available-check",
        "saveModelAvailability",
        "function modelCatalogueEntries(provider)",
        "tier-free",
        "tier-paid",
        "font-family:var(--mono) !important;",
        "function refreshAsciiFpsControls()",
        "function drawRandomStaticFrame()",
        "function drawStaticField(seedT, threshold, alphaBoost)",
        "setMouseReactivity(enabled)",
        "ascii_mouse_reactivity",
        "data-ascii-fps=\"off\"",
        "data-ascii-fps=\"24\"",
    ):
        assert needle in ui, needle
    assert "measureAsciiMonitorRate" not in ui
    assert "detectAsciiMonitorRate" not in ui
    assert "setMonitorRefreshRate" not in ui
    assert "ascii-monitor" not in ui
    assert 'id="refresh-background"' not in ui
    assert "Refresh background" not in ui
    assert 'select id="f-ascii-fps"' not in ui

    # Off picks a new random frame and protects it from being almost blank.
    engine = ui[ui.index("  const asciiEngine = (() => {"):ui.index("  function cleanBrandLogo(img)")]
    assert "staticFrameT = Math.random() * Math.PI * 8;" in engine
    assert "for (let attempt = 0; attempt < 16; attempt++) {" in engine
    assert "Math.ceil(cols * rows * 0.24)" in engine
    assert "drawRandomStaticFrame();" in engine
    assert "redrawStaticFrame();" in engine

    # Backend accepts presets, custom values up to 360 and the saved
    # mouse-reactivity flag.
    assert "ASCII_FPS_PRESETS = (5, 15, 24, 30, 60)" in bot
    assert "MIN_CUSTOM_ASCII_FPS = 1" in bot
    assert "MAX_CUSTOM_ASCII_FPS = 360" in bot
    assert "def normalise_ascii_mouse_reactivity(raw):" in bot
    assert '"ascii_mouse_reactivity": True' in bot

    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.4 RELEASE DETAILS" in manifest



def test_v136_bottom_gradient_square_fps_and_free_plan_model_locking():
    import turbosparx_bot as bot_mod

    ui = _ui()
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    for needle in (
        "background:linear-gradient(to top, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%);",
        "wrap.classList.toggle('has-scroll-bottom', list.scrollTop + list.clientHeight < list.scrollHeight - 2);",
        ".ascii-fps-option { min-height:34px; padding:7px 9px; border:1px solid var(--card-border); border-radius:0;",
        "html[data-theme] .ascii-fps-option { background:#0f0f0f !important; border:1px solid #2a2a2a !important; color:#f5f5f5 !important; border-radius:0 !important; }",
        "html[data-theme] .toggle-input-row.ascii-reactivity-row { align-self:stretch !important; width:100% !important; justify-content:space-between !important; }",
        "padding-top:18px !important; margin-top:0 !important; border-top:0 !important;",
        "function isModelLocked(entry)",
        "checkbox.disabled = locked;",
        "function refreshModelsAutomatically()",
        "fetch('/api/refresh_models'",
        "Paid models are locked on the free plan.",
    ):
        assert needle in ui, needle
    for removed in ("f-ascii-fps-current", "describeAsciiFps", "ascii-monitor-fps-option",
                    "ascii-monitor-note", "Off · random still frame"):
        assert removed not in ui, removed
    for needle in (
        '"1.3.6": [',
        "def merge_discovered_models(current_ai, provider, models):",
        'elif self.path == "/api/refresh_models":',
        '"flash" in model_id and "pro" not in model_id',
        "def normalise_ascii_fps(raw):",
    ):
        assert needle in bot_text, needle
    assert bot_mod.normalise_ascii_fps("monitor") == 60
    assert bot_mod.model_access_tier("gemini", "gemini-9.0-flash") == "free"
    assert bot_mod.model_access_tier("gemini", "gemini-9.0-flash-lite") == "free"
    assert bot_mod.model_access_tier("gemini", "gemini-9.0-pro") == "paid"

    ai = {
        "providers": {"gemini": {"key": "k", "models": []}},
        "model_order": [
            {"provider": "gemini", "model": "gemini-3.8-flash", "name": "old", "tier": "free"},
            {"provider": "gemini", "model": "gemini-4-argon", "name": "paid", "tier": "paid"},
            {"provider": "openai", "model": "gpt-old", "name": "openai", "tier": "paid"},
        ],
    }
    merged = bot_mod.merge_discovered_models(ai, "gemini", [
        {"id": "gemini-3.8-flash", "name": "old"},
        {"id": "gemini-4-argon", "name": "paid"},
        {"id": "gemini-9.0-flash", "name": "new free"},
    ])
    gemini_order = [m["model"] for m in merged["model_order"] if m["provider"] == "gemini"]
    assert gemini_order == ["gemini-3.8-flash", "gemini-9.0-flash"]
    assert [m["id"] for m in merged["providers"]["gemini"]["models"]] == [
        "gemini-3.8-flash", "gemini-4-argon", "gemini-9.0-flash"
    ]
    assert any(m["model"] == "gpt-old" for m in merged["model_order"])
    merged = bot_mod.merge_discovered_models(merged, "openai", [
        {"id": "gpt-new", "name": "new paid"},
    ])
    assert any(m["provider"] == "openai" and m["model"] == "gpt-new" for m in merged["model_order"])

    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.6 RELEASE DETAILS" in manifest
    assert "v1.3.5 RELEASE DETAILS" in manifest


def test_v137_update_progress_gradient_drag_order_and_provider_alignment():
    ui = _ui()
    for needle in (
        "if (phase === 'downloading') {",
        "return 'Downloading ' + ver + '... ' + pct + '%';",
        "noticeClass = 'update-header-notice is-progress';",
        "html[data-theme] .update-header-notice.is-progress { color:#f5c542 !important; }",
        ".model-list-wrap::before, .model-list-wrap::after {",
        ".model-list-wrap::before { top:0; }",
        ".model-list-wrap::after {",
        "wrap.classList.toggle('has-scroll-top', list.scrollTop > 2);",
        "wrap.classList.toggle('has-scroll-bottom', list.scrollTop + list.clientHeight < list.scrollHeight - 2);",
        ".model-list-wrap.has-scroll-top::before { opacity:1; }",
        ".model-list-wrap.has-scroll-bottom::after { opacity:1; }",
        "html[data-theme] .model-list-wrap::before {",
        "html[data-theme] .model-list-wrap::after {",
        "function modelFallbackIndex(entry)",
        "function modelFallbackRank(entry)",
        "function compareModelDisplay(a, b)",
        "function saveModelFallbackOrder(previousOrder, provider)",
        "row.draggable = available;",
        "row.addEventListener('dragstart', event => {",
        "row.addEventListener('dragover', event => {",
        "row.addEventListener('drop', event => {",
        "next.splice(targetIndex, 0, moved);",
        "Drag available rows to change fallback order.",
        "html[data-theme] .provider-grid .field > .label { display:flex !important; align-items:center !important; min-height:24px !important; margin:0 !important; }",
        "html[data-theme] .provider-grid .provider-select-trigger,",
        "height:44px !important; min-height:44px !important; box-sizing:border-box !important;",
        "html[data-theme] .provider-grid .input-wrap.has-actions { height:44px !important; }",
    ):
        assert needle in ui, needle
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.7": [')
    end = bot.index('"1.3.6": [', start)
    notes = bot[start:end].lower()
    for phrase in ("download percentage", "top and bottom", "drag", "fallback order", "line up"):
        assert phrase in notes, phrase
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.7 RELEASE DETAILS" in manifest
    assert "v1.3.6 RELEASE DETAILS" in manifest


def test_v138_paid_gemini_plan_fallback_order_and_update_progress_fallbacks():
    ui = _ui()
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    for needle in (
        'id="f-gemini-plan"',
        'value="free"',
        'value="paid"',
        "function geminiPaidPlan()",
        "return ((state.aiConfig && state.aiConfig.gemini_plan) || 'free') === 'paid';",
        "entry.provider === 'gemini' && !geminiPaidPlan() && modelTier(entry) !== 'free'",
        "function refreshGeminiPlanUI()",
        "gemini_plan: plan, model_order: order",
        "document.getElementById('f-gemini-plan').addEventListener('change'",
        "if (total > 0 && done >= total) return 'Finishing ' + ver + '...';",
        "if (total > 0) return 'Downloading ' + ver + '... ' + pct + '%';",
        "if (done > 0) return 'Downloading ' + ver + '... ' + (done / 1048576).toFixed(1) + ' MB';",
        "doneBytes >= Number(u.total_bytes) ? 'Finishing...' : ('Downloading... ' + pct + '%')",
    ):
        assert needle in ui, needle
    for needle in (
        '"1.3.8": [',
        "def normalise_gemini_plan(value):",
        '"model_order": clean_order,',
        '"gemini_plan": normalise_gemini_plan',
        "gemini_paid = normalise_gemini_plan(current_ai.get(\"gemini_plan\")) == \"paid\"",
        "if total_value <= 0:",
        "MB",
    ):
        assert needle in bot_text, needle
    assert 'stored["model_order"] = sort_model_entries(stored["model_order"])' not in bot_text
    assert '"model_order": sort_model_entries(clean_order)' not in bot_text


def test_v139_visible_version_notice_no_checking_text_and_update_cooldown():
    ui = _ui()
    for needle in (
        '<button id="update-header-notice" class="update-header-notice is-current" type="button" disabled aria-live="polite">v__APP_VERSION__</button>',
        "let noticeText = 'v' + (state.version || '');",
        "notice.hidden = false;",
        "noticeClass = 'update-header-notice is-progress';",
        "const applying = Boolean(inProgress);",
        "progressPhase === 'downloading'",
        "html[data-theme] .update-header-notice.is-progress { color:#f5c542 !important; }",
        "html[data-theme] .update-header-notice.is-current { color:#808080 !important; }",
        "const UPDATE_CHECK_COOLDOWN_SECONDS = 120;",
        "function setUpdateCheckCooldown(seconds)",
        "checkBtn.disabled = busy || cooldownLeft > 0;",
        "Check again in ",
        "if (data && data.status === 'cooldown') {",
    ):
        assert needle in ui, needle
    assert "Checking GitHub for the latest stable release" not in ui
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    for needle in (
        '"1.3.9": [',
        "UPDATE_CHECK_COOLDOWN_SECONDS = 120",
        "def check_for_update_fast(current_version=None):",
        "update_checker = update_checker or check_for_update_fast",
        "last_manual_update_check",
        "if last_at > 0 and elapsed < wait_seconds:",
        '"status": "cooldown"',
        '"retry_after_seconds": cooldown_remaining',
    ):
        assert needle in bot_text, needle
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.9 RELEASE DETAILS" in manifest
    assert "v1.3.8 RELEASE DETAILS" in manifest


def test_v140_short_retry_on_failed_check_and_browser_release_checks():
    ui = _ui()
    for needle in (
        "const UPDATE_CHECK_RETRY_SECONDS = 15;",
        "setUpdateCheckCooldown(data.ok ? UPDATE_CHECK_COOLDOWN_SECONDS : UPDATE_CHECK_RETRY_SECONDS);",
        "setUpdateCheckCooldown(UPDATE_CHECK_RETRY_SECONDS);",
        "html[data-theme] .model-manager-hint { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#808080 !important; white-space:normal !important; overflow-wrap:anywhere !important; min-width:0 !important; }",
    ):
        assert needle in ui, needle
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    for needle in (
        "UPDATE_CHECK_RETRY_SECONDS = 15",
        'last_manual_update_check = {"at": 0.0, "retry_after": UPDATE_CHECK_RETRY_SECONDS}',
        'wait_seconds = float(last_manual_update_check.get("retry_after") or UPDATE_CHECK_RETRY_SECONDS)',
        "UPDATE_CHECK_COOLDOWN_SECONDS\n                            if isinstance(result, dict) and result.get(\"ok\")\n                            else UPDATE_CHECK_RETRY_SECONDS",
    ):
        assert needle in bot_text, needle
    smoke = _read("tests/test_ui_smoke.py")
    for needle in (
        "playwright.sync_api",
        "device_scale_factor=scale",
        '("windows-1080p-125", 1536, 864, 1.25)',
        '("windows-narrow-125", 1024, 768, 1.25)',
        '("android-pixel", 412, 915, 2.625)',
        "def test_ui_smoke_main_layout_states_at_common_viewports",
        "def test_ui_smoke_yellow_download_notice",
        "def test_ui_smoke_model_drag_order_persists",
        "rgb(128, 128, 128)",
        "rgb(245, 197, 66)",
        "#f-gemini-plan",
        "#provider-select-trigger",
        "#f-apikey",
        "DragEvent('drop'",
    ):
        assert needle in smoke, needle
    for workflow in (".github/workflows/ci.yml", ".github/workflows/release.yml"):
        workflow_text = _read(workflow)
        assert "python -m playwright install chromium" in workflow_text, workflow
        assert "python -m pytest -q" in workflow_text, workflow
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.0 RELEASE DETAILS" in manifest
    assert "v1.3.9 RELEASE DETAILS" in manifest


def test_v141_key_eye_next_to_clear_and_save_fixes():
    ui = _ui()
    for needle in (
        'id="btn-toggle-key" class="input-action-btn input-action-icon"',
        'id="btn-clear-key" class="input-action-btn input-action-danger"',
        ".input-action-btn.input-action-icon { display:inline-flex; align-items:center; justify-content:center; width:30px; min-width:30px; padding:0; }",
        "html[data-theme] .input-action-btn.input-action-icon { width:30px !important; min-width:30px !important; padding:0 !important; display:inline-flex !important; align-items:center !important; justify-content:center !important; }",
        '.input-wrap.has-actions input[type="password"]::-ms-reveal',
        '.input-wrap.has-actions input[type="password"]::-ms-clear',
        "html[data-theme] .input-wrap.has-actions input::-webkit-credentials-auto-fill-button",
        "document.getElementById('btn-toggle-key').addEventListener('click', () => {",
        "const show = input.type === 'password';",
        "gemini_plan: geminiPlan",
        "setSettingsToast('Saving settings...');",
        "if (!aiRes.ok || !aiData || !aiData.ok) {",
        "if (!res.ok || !data || !data.ok) {",
        "API key saved. Click Verify & load models to fetch available models.",
        "values[field.key] = field.key === 'password' ? raw : raw.trim();",
        "setupSaveMessage('Saving your setup...', 'pending');",
        "if (!aiRes.ok || !aiData || !aiData.ok) {",
        "if (!settingsRes.ok || !settingsData || !settingsData.ok) {",
        "if (!onboardingRes.ok || !onboardingData || !onboardingData.ok) {",
        "setupSaveMessage((error && error.message) || 'Could not save setup. Please try again.', 'err');",
        "document.getElementById('setup-save-message')",
    ):
        assert needle in ui, needle
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    for needle in (
        '"1.4.1": [',
        'if "gemini_plan" in data:',
        'current_ai["gemini_plan"] = normalise_gemini_plan(data.get("gemini_plan"))',
        'if provider == "gemini":\n                            save_api_key("")',
        'elif provider == "gemini" and requested_key:\n                        save_api_key(requested_key)',
        'if provider == "gemini" and key:\n                        save_api_key(key)',
    ):
        assert needle in bot_text, needle
    smoke = _read("tests/test_ui_smoke.py")
    for needle in (
        "def test_ui_smoke_api_key_eye_toggle_and_settings_save_persist",
        "def test_ui_smoke_setup_saves_key_profile_and_choices",
        "API key text can run under the eye button",
        "eye button is not next to Clear",
        'assert toggle.get_attribute("aria-pressed") == "true"',
        'assert store["profiles"]["Alex"]["password"] == " pass with spaces "',
    ):
        assert needle in smoke, needle
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.1 RELEASE DETAILS" in manifest
    assert "v1.4.0 RELEASE DETAILS" in manifest


def test_v142_profile_microsoft_login_and_browser_close_queue_handoff():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        'id="new-profile-login-mode"',
        '<option value="microsoft">Microsoft sign in</option>',
        'id="setup-profile-login-mode"',
        'id="new-profile-username-field"',
        'id="new-profile-password-field"',
        'id="setup-profile-username-field"',
        'id="setup-profile-password-field"',
        "function normaliseLoginMode(mode)",
        "function profileDetailsComplete(profile)",
        "function createLoginMode()",
        "login_mode: createLoginMode()",
        "function setupLoginMode()",
        "login_mode: loginMode",
        "profileLoginLabel(profile)",
        "finished and signed out",
        "Queue continuing",
        "window.__TS_AUTO_RESUME_QUEUE__ = Boolean(__AUTO_RESUME_QUEUE__);",
        "if (state.queueAutoResume && queueResumeState().active)",
        "startSessionLaunch({ resumeQueue: true })",
    ):
        assert needle in ui, needle
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    for needle in (
        '"1.4.2": [',
        "MICROSOFT_LOGIN_SELECTORS = (",
        "def normalise_login_mode(raw):",
        "def profile_missing_login_fields(profile):",
        "LOGIN_MODE_MICROSOFT = \"microsoft\"",
        "async def _find_microsoft_login_button(self, page):",
        "async def _submit_microsoft_login(self, page):",
        "if normalise_login_mode(self.cfg.get(\"login_mode\")) == LOGIN_MODE_MICROSOFT:",
        "return await self._submit_microsoft_login(page)",
        'return "microsoft", info',
        "Waiting for Microsoft sign-in to complete...",
        "async def _queue_handoff_dashboard():",
        "_QUEUE_HANDOFF_HOOK",
        "_QUEUE_HANDOFF_AUTO",
        "_QUEUE_HANDOFF_CANCELLED",
        "auto_resume_queue=auto_resume_queue",
        "auto_resume_queue=False):",
        ".replace(\"__AUTO_RESUME_QUEUE__\", \"true\" if auto_resume_queue else \"false\")",
        "keep_going = await handoff()",
    ):
        assert needle in bot_text, needle
    for needle in (
        "def test_v142_microsoft_login_mode_profile_save_launch_and_queue",
        "def test_microsoft_mode_clicks_microsoft_and_never_uses_password_fields",
        "def test_password_mode_never_clicks_microsoft_even_when_button_is_visible",
        "def test_ui_smoke_profile_login_mode_microsoft_is_optional_and_persists",
        "def test_ui_smoke_queue_handoff_banner_shows_next_and_auto_resume",
        "def test_ui_smoke_setup_creates_microsoft_profile_without_password",
    ):
        found = any(needle in _read(str(path)) for path in Path("tests").glob("*.py"))
        assert found, needle
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.2 RELEASE DETAILS" in manifest
    assert "v1.4.1 RELEASE DETAILS" in manifest
    readme = _read("README.md")
    assert "Microsoft sign in" in readme
    assert "queue handoff" in readme


def test_v143_custom_fps_saves_and_clean_titles():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        '<div class="brand-title">__APP_BRAND__</div>',
        '<img id="brand-img" class="brand-icon" alt="__APP_BRAND__"',
        'id="setup-wizard-title">__APP_BRAND__</div>',
        '<title>__APP_NAME__</title>',
        "async function persistAsciiFps(value)",
        "body: JSON.stringify({ ascii_fps: mode })",
        "const saved = await applyAsciiFpsMode(parsed);",
        "Custom frame rate saved at ' + parsed + ' FPS.",
        "const customFpsRaw = (document.getElementById('f-ascii-custom-fps')?.value || '').trim();",
        "ascii_fps:asciiFps,",
    ):
        assert needle in ui, needle
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot_text.count('APP_VERSION = "1.7.0"') == 1
    for needle in (
        'APP_NAME = f"TurboSparx v{APP_VERSION}"',
        'APP_BRAND = "TurboSparx"',
        '.replace("__APP_BRAND__", APP_BRAND)',
        '"1.4.3": [',
        "Custom background FPS now saves as soon as you click Apply",
    ):
        assert needle in bot_text, needle
    assert 'APP_NAME = f"TurboSparx [v{APP_VERSION}]"' not in bot_text
    pyproject = _read("pyproject.toml")
    assert 'version = "1.7.0"' in pyproject
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.3 RELEASE DETAILS" in manifest
    assert "v1.4.2 RELEASE DETAILS" in manifest
    smoke = _read("tests/test_ui_smoke.py")
    assert "def test_ui_smoke_v143_custom_fps_saves_and_branding_is_clean" in smoke


def test_v144_usage_empty_hint_moves_below_chart_line():
    ui = _read("TurboSparx/app/launcher_ui.py")
    assert '<div id="usage-chart" class="usage-chart"></div>' in ui
    assert '<div id="usage-history-list" class="usage-history-list" aria-label="Daily usage list"></div>' in ui
    render = ui[ui.index("function renderUsagePage() {"):ui.index("function showPage(page) {", ui.index("function renderUsagePage() {"))]
    chart_block = render[render.index("const chart=document.getElementById('usage-chart');"):render.index("const list=document.getElementById('usage-history-list');")]
    list_block = render[render.index("const list=document.getElementById('usage-history-list');"):]
    assert "Usage history will appear after your first API request." not in chart_block
    assert "empty.className='usage-history-empty';" in list_block
    assert "Usage history will appear after your first API request." in list_block
    assert "list.appendChild(empty);" in list_block
    assert ".usage-history-empty { color:var(--muted); font-size:11px; padding:8px 2px; }" in ui
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot_text.count('APP_VERSION = "1.7.0"') == 1
    assert '"1.4.4": [' in bot_text
    assert "Moved the empty usage history hint below the chart line" in bot_text
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.4 RELEASE DETAILS" in manifest
    assert "v1.4.3 RELEASE DETAILS" in manifest
    smoke = _read("tests/test_ui_smoke.py")
    assert "def test_ui_smoke_v144_usage_empty_hint_sits_below_chart_line" in smoke


def test_v145_website_settings_removed_and_confetti_slower():
    html = _read("index.html")
    for removed in (
        'id="settings-btn"',
        'id="settings-overlay"',
        'id="settings-dialog"',
        "Animation settings",
        'id="fps-options"',
        "custom-fps-input",
        "mouse-reactivity",
        "settings-monitor-note",
        "turbosparx-background-settings",
        "BACKGROUND_SETTINGS_KEY",
        "FPS_PRESETS",
        "resolveTargetFps",
        "openSettings",
        "closeSettings",
        "updateFpsControls",
    ):
        assert removed not in html, removed
    assert 'const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;' in html
    assert "let targetFps = prefersReducedMotion ? 0 : 60;" in html
    assert "restartAnimation();" in html
    assert "const CONFETTI_GRAVITY = 1000;" in html
    assert "const CONFETTI_GRAVITY = 1400;" not in html
    # The app Settings page must stay untouched.
    ui = _read("TurboSparx/app/launcher_ui.py")
    assert 'id="btn-settings"' in ui
    assert 'id="f-ascii-custom-fps"' in ui
    assert 'id="f-ascii-mouse-reactivity"' in ui
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot_text.count('APP_VERSION = "1.7.0"') == 1
    assert '"1.4.5": [' in bot_text
    assert "Removed the website Settings button" in bot_text
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.5 RELEASE DETAILS" in manifest
    assert "v1.4.4 RELEASE DETAILS" in manifest


def test_v146_dropdown_arrows_are_wider_and_animated():
    ui = _ui()
    for select_id in (
        "new-profile-login-mode",
        "queue-profile-select",
        "f-gemini-plan",
        "f-cap-action",
        "f-browser",
        "f-layout",
        "setup-profile-login-mode",
        "setup-browser",
    ):
        assert f'id="{select_id}"' in ui, select_id
    assert ui.count('<span class="ts-select-wrap">') == 14
    assert ui.count('<span class="ts-select-chevron" aria-hidden="true"></span>') == 15
    assert '<span class="ts-select-wrap changelog-version-wrap">' in ui
    assert 'class="provider-select-chevron ts-select-chevron"' in ui
    assert 'class="schedule-time-caret ts-select-chevron"' in ui
    for needle in (
        "html[data-theme] .ts-select-wrap > select { appearance:none !important; -webkit-appearance:none !important; cursor:pointer; padding-right:40px !important; }",
        ".ts-select-chevron {",
        "width:18px; height:10px;",
        "transition:transform .22s cubic-bezier(.2,.8,.2,1), color .18s ease;",
        "color:var(--muted); transform:translateY(-50%);",
        ".ts-select-wrap.is-open > .ts-select-chevron { transform:translateY(-50%) rotate(180deg); }",
        ".ts-select-wrap:has(select:open) > .ts-select-chevron { transform:translateY(-50%) rotate(180deg); }",
        ".provider-select-trigger[aria-expanded=\"true\"] .provider-select-chevron { transform:rotate(180deg); }",
        ".schedule-time-display[aria-expanded=\"true\"] .schedule-time-caret { transform:rotate(180deg); }",
        "const supportsNativeSelectOpen = (() => {",
        "CSS.supports('selector(select:open)') && CSS.supports('selector(:has(*))')",
        "function initNativeSelectArrows()",
        "if (supportsNativeSelectOpen) return;",
        "select.addEventListener('pointerdown', () => {",
        "if (wrap.classList.contains('is-open')) setOpen(false);",
        "else setOpen(true);",
        "initNativeSelectArrows();",
    ):
        assert needle in ui, needle
    assert "width:7px; height:7px; flex:none" not in ui
    assert "border-bottom:1.6px solid var(--muted)" not in ui
    assert "border-left:4px solid transparent" not in ui
    assert "rotate(225deg)" not in ui
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot_text.count('APP_VERSION = "1.7.0"') == 1
    assert '"1.4.6": [' in bot_text
    assert "wider chevron" in bot_text
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.6 RELEASE DETAILS" in manifest
    assert "wider chevron" in manifest
    assert 'version = "1.7.0"' in _read("pyproject.toml")


def test_v147_native_dropdown_arrow_turns_back_on_second_click():
    ui = _ui()
    for needle in (
        "const supportsNativeSelectOpen = (() => {",
        "CSS.supports('selector(select:open)') && CSS.supports('selector(:has(*))')",
        "if (supportsNativeSelectOpen) return;",
        "if (wrap.classList.contains('is-open')) setOpen(false);",
        ".ts-select-wrap:has(select:open) > .ts-select-chevron { transform:translateY(-50%) rotate(180deg); }",
    ):
        assert needle in ui, needle
    assert "select.addEventListener('mousedown', open);" not in ui
    bot_text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot_text.count('APP_VERSION = "1.7.0"') == 1
    assert '"1.4.7": [' in bot_text
    assert "turn back down" in bot_text
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.4.7 RELEASE DETAILS" in manifest
    assert "turn back down" in manifest
    smoke = _read("tests/test_ui_smoke.py")
    assert "page.mouse.click(click_x, click_y)" in smoke
    assert "assert plan.evaluate(\"el => el.matches(':open')\") is True" in smoke
    assert "assert plan.evaluate(\"el => el.matches(':open')\") is False" in smoke


def test_v133_release_metadata_has_a_changelog_entry():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.7.0"') == 1
    start = bot.index('"1.3.3": [')
    end = bot.index('"1.3.2": [', start)
    notes = bot[start:end]
    assert "release metadata" in notes.lower()

    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.3 RELEASE DETAILS" in manifest
    assert "not part of the Windows installer ZIP" in manifest
