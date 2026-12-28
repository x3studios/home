"""Static invariants for the landing page, README, launcher and packaging."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import check_links

ROOT = Path(__file__).resolve().parents[1]
TURBOSPARX = ROOT / "TurboSparx"


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_links_and_landing_page_check_clean():
    assert check_links.check_repository(ROOT) == []


def test_buy_me_a_coffee_placeholder_untouched():
    html = _read("index.html")
    assert check_links.BMC_COMMENT in html
    assert 'href="https://www.buymeacoffee.com/yourname"' in html
    assert "M9.197 0L7.578 3.735H5.171v3.359h.921l.943 5.975H5.562L7.51 24.042l1.249-.015L10.015 32" in html


def test_download_url_and_document_metadata():
    html = _read("index.html")
    assert check_links.DOWNLOAD_URL in html
    assert '<meta name="description"' in html
    assert '<meta property="og:title"' in html
    assert '<meta property="og:description"' in html
    assert 'rel="icon" type="image/svg+xml" href="data:image/svg+xml,' in html
    assert '<canvas id="ascii-field" aria-hidden="true"></canvas>' in html


def test_countdown_accessibility_markup():
    html = _read("index.html")
    grid = re.search(r'<div\b[^>]*class="countdown-grid"[^>]*>', html)
    assert grid and "aria-live" not in grid.group(0)
    live = re.search(r"<[^>]*\bid=\"countdown-live\"[^>]*>", html)
    assert live
    assert 'role="status"' in live.group(0)
    assert 'aria-live="polite"' in live.group(0)


def test_readme_matches_repository_layout():
    readme = _read("README.md")
    assert "icon.svg" not in readme
    assert "run the installer" not in readme.lower()
    assert "```" in readme
    assert readme.count("```") % 2 == 0
    for relative in (
        "index.html",
        "pyproject.toml",
        "TurboSparx/run.bat",
        "TurboSparx/README.txt",
        "TurboSparx/app/turbosparx_bot.py",
        "TurboSparx/app/launcher_ui.py",
        "TurboSparx/app/hud_script.py",
        "TurboSparx/app/maintenance_script.py",
        "TurboSparx/app/pricing.py",
        "TurboSparx/app/theme_data.py",
        "TurboSparx/launcher/INSTALLER_FILES.txt",
        "TurboSparx/launcher/download_icons.ps1",
        "TurboSparx/launcher/ensure_folder_name.ps1",
        "TurboSparx/launcher/run_task.ps1",
        "TurboSparx/launcher/startup.ps1",
        "scripts/check_links.py",
        "tests/test_extract.py",
        "tests/test_http_server.py",
        "tests/test_static.py",
        ".github/workflows/ci.yml",
        ".github/workflows/release.yml",
    ):
        assert (ROOT / relative).is_file(), relative
    assert not (ROOT / "requirements.txt").exists()
    assert "-r requirements.txt" not in readme
    assert "[requirements.txt]" not in readme
    assert "Saturday 9th January 2027 at 15:00 GMT" in readme
    assert "built for Windows, macOS, ChromeOS, Linux, Android and iOS" in readme
    assert "Queue mode" in readme
    assert "latest published **stable** release only" in readme
    assert not (ROOT / "icon.svg").exists()
    assert not (ROOT / "LICENSE").exists()


def test_version_and_dependencies_agree_across_sources():
    pyproject = tomllib.loads(_read("pyproject.toml"))
    assert pyproject["project"]["version"] == "1.5.6"
    assert pyproject["project"]["dependencies"] == ["google-genai==3.12.0", "playwright==1.66.1"]
    assert pyproject["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]
    assert "TurboSparx" in pyproject["tool"]["ruff"]["extend-exclude"]

    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.5.6"') == 1
    assert 'APP_NAME = f"TurboSparx v{APP_VERSION}"' in bot
    assert 'APP_BRAND = "TurboSparx"' in bot
    assert "latest published stable release" in bot.lower() or "latest GitHub release is not a stable release" in bot

    downloader = _read("TurboSparx/launcher/download_icons.ps1")
    assert "TurboSparx-Setup/1.5.6" in downloader

    task = _read("TurboSparx/launcher/run_task.ps1")
    assert "google-genai==3.12.0" in task
    assert "playwright==1.66.1" in task
    assert "'-r',$requirements" not in task
    assert "Join-Path $root 'requirements.txt'" not in task


def test_gitignore_blocks_secrets_and_runtime_state():
    lines = [line.strip() for line in _read(".gitignore").splitlines()]
    for entry in ("apikey.enc", "apikey.txt", "*.jsonl", ".env", "TurboSparx/runtime/"):
        assert entry in lines, entry


def test_run_bat_checks_payload_and_downloads_icons_during_setup():
    run_bat = _read("TurboSparx/run.bat")
    assert "requirements.txt" not in run_bat
    assert "TASK_KIND=pip-install-reqs" in run_bat
    assert "TASK_KIND=icons-download" in run_bat
    assert "Downloading interface icons from GitHub..." in run_bat
    assert "launcher\\download_icons.ps1" in run_bat
    # Opening TurboSparx no longer runs a blocking file preflight in the
    # visible bootstrap: it hands straight to the hidden worker, and missing
    # installation files are reported just before launch with TS-1012.
    assert ":check_required_files" not in run_bat
    bootstrap = run_bat[run_bat.index('if /i not "%~1"=="--worker" ('):run_bat.index("setlocal EnableDelayedExpansion")]
    assert "call :failed" not in bootstrap
    assert "PAYLOAD_MISSING" not in bootstrap
    for module in ("launcher_ui.py", "hud_script.py", "maintenance_script.py", "pricing.py", "theme_data.py"):
        assert f"app\\{module}" in run_bat
        assert (TURBOSPARX / "app" / module).is_file()
    fast_start = run_bat.index("rem Fast launch:")
    fast_end = run_bat.index("\n:normal_setup", fast_start)
    fast_path = run_bat[fast_start:fast_end]
    assert "find_spec(" not in fast_path
    assert '"%PYTHON%" -c' not in fast_path
    assert "find_spec('pip')" in run_bat
    assert "find_spec('keyboard')" in run_bat
    progress98 = run_bat.index('call :progress 98 "Launching your TurboSparx workspace..."')
    payload = run_bat.index('set "PAYLOAD_MISSING="')
    assert payload > progress98
    payload_end = run_bat.index('set "SPARX_ROOT=%ROOT%"', payload)
    payload_block = run_bat[payload:payload_end]
    for entry in (
        "app\\turbosparx_bot.py",
        "app\\launcher_ui.py",
        "app\\hud_script.py",
        "app\\maintenance_script.py",
        "app\\pricing.py",
        "app\\pricing.json",
        "app\\theme_data.py",
        "launcher\\startup.ps1",
        "launcher\\startup_splash.ps1",
        "launcher\\run_task.ps1",
        "launcher\\download_file.ps1",
        "launcher\\download_icons.ps1",
        "launcher\\browser_state.ps1",
        "launcher\\restore_update_backup.ps1",
        "launcher\\notify_done.ps1",
    ):
        assert entry in payload_block, entry
        assert (TURBOSPARX / entry.replace("\\", "/")).is_file(), entry
    failed_1012 = payload_block.index('call :failed "TS-1012"')
    assert payload_block.index("if defined PAYLOAD_MISSING (") < failed_1012
    assert "requirements.txt" not in payload_block
    assert "icons\\" not in payload_block
    # Launch-time catch-up for stale version-named install folders runs before
    # the visible bootstrap preflight and exits 42 after handing off.
    assert 'if defined TURBOSPARX_FOLDER_SKIP goto :folder_name_ready' in run_bat
    assert 'if not exist "%ROOT%launcher\\ensure_folder_name.ps1" goto :folder_name_ready' in run_bat
    assert 'findstr /b /c:"APP_VERSION = "' in run_bat
    assert 'if /i not "%INSTALL_LEAF:~0,11%"=="TurboSparx-" goto :folder_name_ready' in run_bat
    assert 'powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%ROOT%launcher\\ensure_folder_name.ps1"' in run_bat
    assert "if errorlevel 42 exit /b 0" in run_bat
    assert run_bat.index("if defined TURBOSPARX_FOLDER_SKIP") < run_bat.index('if /i not "%~1"=="--worker"')
    helper = _read("TurboSparx/launcher/ensure_folder_name.ps1")
    assert "Move-Item -LiteralPath $Root -Destination $target" in helper
    assert "Update-ShortcutFiles $oldRoot $finalRoot (Get-ShortcutRoots $ShortcutRoot)" in helper
    assert "Update-VenvConfig $finalRoot $oldRoot" in helper
    assert "set \"TURBOSPARX_FOLDER_SKIP=1\" && call" in helper
    assert "exit 42" in helper
    assert r"'^(?i)(TurboSparx-)(v?)(\d+(?:\.\d+){1,3})$'" in helper


def test_get_pip_is_commit_pinned_and_sha256_verified():
    download = _read("TurboSparx/launcher/download_file.ps1")
    assert "https://raw.githubusercontent.com/pypa/get-pip/3897b07008457fda1295d51757966f9190d612b1/public/get-pip.py" in download
    assert "5e94c07a6edd97b0253953e677990add4f01a9ae5a56ee3ff00fbfa17156985f" in download
    assert "bootstrap.pypa.io/get-pip.py" not in download
    assert "Get-Sha256Hex" in download
    assert "get-pip.py SHA-256 mismatch" in download


def test_run_task_installs_pinned_packages_and_downloads_icons():
    task = _read("TurboSparx/launcher/run_task.ps1")
    assert "pip-install-reqs" in task
    assert "google-genai==3.12.0" in task
    assert "playwright==1.66.1" in task
    assert "requirements.txt" not in task
    assert "icons-download" in task
    assert "download_icons.ps1" in task
    assert "'-TargetDir',$iconsDir" in task
    assert "'Downloading interface icons'" in task

    downloader = _read("TurboSparx/launcher/download_icons.ps1")
    assert "https://raw.githubusercontent.com/x3studios/home/main/TurboSparx/icons" in downloader
    assert "TargetDir" in downloader
    assert "Test-IconFile" in downloader
    assert "-le 3" in downloader
    icons_dir = TURBOSPARX / "icons"
    svgs = sorted(path.name for path in icons_dir.glob("*.svg"))
    assert len(svgs) == 24
    for name in svgs + ["LICENSE.txt", "README.txt"]:
        assert f"'{name}'" in downloader, name
        assert (icons_dir / name).is_file(), name


def test_package_readme_is_short_plain_text_and_separate_from_github_readme():
    github_readme = _read("README.md")
    package_readme = _read("TurboSparx/README.txt")

    assert package_readme != github_readme
    assert package_readme.strip() != github_readme.strip()
    assert "TurboSparx [v1.5.6] - Quick Start" in package_readme
    assert "HOW TO RUN" in package_readme
    assert "run.bat" in package_readme
    assert "Extract the whole ZIP" in package_readme
    assert "requirements.txt" in package_readme
    assert "launcher\\README.txt" in package_readme
    assert "https://github.com/x3studios/home" in package_readme
    assert "catch up on launch" in package_readme

    # Plain text only: Notepad has no Markdown or HTML renderer.
    assert package_readme.isascii()
    assert "\t" not in package_readme
    assert len(package_readme) < 3000
    assert len(package_readme.splitlines()) <= 60
    for marker in ("```", "**", "](http", "<div", "<details", "<summary", "<code>", "<br", "&nbsp;", "<!--"):
        assert marker not in package_readme, marker
    for line in package_readme.splitlines():
        stripped = line.lstrip()
        assert not stripped.startswith(("#", "|", "> ", "![")), line

    # The ZIP README.md comes from TurboSparx/README.txt, never the GitHub README.
    release = _read(".github/workflows/release.yml")
    assert 'Copy-Item -Path "TurboSparx/README.txt" -Destination (Join-Path $stage "README.md")' in release
    assert 'Copy-Item -Path "README.md"' not in release


def test_installer_manifest_lists_payload():
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    for item in (
        "run.bat",
        "image.png",
        "README.md",
        "app/",
        "launcher/",
        "app/turbosparx_bot.py",
        "app/launcher_ui.py",
        "app/hud_script.py",
        "app/maintenance_script.py",
        "app/pricing.py",
        "app/theme_data.py",
        "launcher/run_task.ps1",
        "launcher/download_file.ps1",
        "launcher/download_icons.ps1",
        "launcher/ensure_folder_name.ps1",
        "created during setup",
    ):
        assert item in manifest, item
    for entry in sorted((TURBOSPARX / "launcher").iterdir()):
        if entry.is_file():
            assert f"launcher/{entry.name}" in manifest, entry.name
    for entry in sorted((TURBOSPARX / "app").iterdir()):
        if entry.is_file() and entry.suffix == ".py":
            assert f"app/{entry.name}" in manifest, entry.name

    readme = _read("TurboSparx/launcher/README.txt")
    assert "TurboSparx [v1.5.6]" in readme
    assert "download_icons.ps1" in readme
    assert "ensure_folder_name.ps1" in readme
    assert "Queue mode" in readme
    assert "latest published stable release" in readme
    assert "red outline" in readme
    assert "There is no requirements.txt" in readme


def test_ci_and_release_workflows_cover_the_checks():
    ci = _read(".github/workflows/ci.yml")
    for needle in (
        "pytest",
        "ruff check scripts tests",
        "scripts/check_links.py --online",
        "Parser]::ParseFile",
        "cache-dependency-path: pyproject.toml",
        'google-genai==3.12.0',
        'playwright==1.66.1',
    ):
        assert needle in ci, needle
    assert "requirements.txt" not in ci

    release = _read(".github/workflows/release.yml")
    for needle in (
        "pytest",
        "Compress-Archive",
        "gh release create",
        "TurboSparx-",
        "cache-dependency-path: pyproject.toml",
        "TurboSparx/run.bat",
        "TurboSparx/image.png",
        "TurboSparx/README.txt",
        "README.md",
        '@("app", "image.png", "launcher", "README.md", "run.bat")',
        'Compare-Object -ReferenceObject $expected -DifferenceObject $actual',
    ):
        assert needle in release, needle
    assert "requirements.txt" not in release
    assert 'Copy-Item -Path "TurboSparx/*"' not in release


def test_launcher_single_theme_and_single_browser_select():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for removed in (
        "tab-btn-themes",
        "x3-appearance",
        'data-tab="themes"',
        "browser-support-grid",
        "browser-support-option",
        "setup-support-",
        "state.theme",
        "setupState.theme",
        'data-layout="island"',
        '<option value="side"',
    ):
        assert removed not in ui, removed

    for required in (
        'id="f-browser"',
        'id="setup-browser"',
        'data-layout="top-wide"',
        'data-layout="side-left"',
        'data-layout="side-right"',
        'data-layout="corner"',
        "bw-ascii-inverted",
        "Top navigation: primary workspace tabs sit in a horizontal bar above the content.",
        "flex-direction:row !important",
    ):
        assert required in ui, required


def test_hud_script_has_sidebar_layout_and_live_cards():
    hud = _read("TurboSparx/app/hud_script.py")
    for required in (
        "side-left",
        "side-right",
        "ts-graph-card",
        "ts-token-graph",
        "ts-info-card",
        "__turbosparx_update_hud",
        "__turbosparx_set_action",
        "__turbosparx_reset_action",
        "__turbosparx_normal_action",
        "TS_ACTION_HOLD_MS = 5200",
        "TS_ACTION_FADE_MS = 650",
        "function clearActionTimers()",
        "function normalActionLabel()",
        "function resetActionText(normal)",
        "function setActionText(text, opts)",
        "ts-action-fading",
        "drawTokenGraph",
        "borderLeft",
        "borderRight",
        "height:100vh",
    ):
        assert required in hud, required
    assert 'data-layout="island"]' not in hud
    assert 'data-layout="side"]' not in hud


def test_setup_wizard_flow_and_live_hud_preview_markup():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for removed in (
        "setup-tiles",
        "setup-tile",
        "setup-privacy",
        "setup-hud-top",
        'data-setup-step="welcome"',
        'data-setup-step="theme"',
        "sidebar-status",
        "Saved on this PC",
        "@media (max-height:440px)",
    ):
        assert removed not in ui, removed

    assert "const SETUP_STEPS = ['provider', 'profile', 'browser', 'hud', 'done'];" in ui
    assert "const SETUP_PIP_LABELS = ['API key', 'Profile', 'Browser', 'HUD', 'Finish'];" in ui
    for step in ("provider", "profile", "browser", "hud", "done"):
        assert f'data-setup-step="{step}"' in ui, step

    # Skip is offered only on the API-key step, never closes the wizard and never verifies a key.
    assert '<button id="setup-skip" class="setup-link" type="button">Skip for now</button>' in ui
    skip = re.search(r"function setupSkip\(\) \{(.*?)\n  \}", ui, re.S)
    assert skip, "setupSkip not found"
    assert "if (SETUP_STEPS[setupState.step] !== 'provider') return;" in skip.group(1)
    assert "setupGo(setupState.step + 1);" in skip.group(1)
    assert "setupComplete" not in skip.group(1)
    assert "setupVerifyKey" not in skip.group(1)
    assert "setupState.step = 0;" in ui
    assert "document.getElementById('setup-wizard').classList.remove('open');" in ui

    # First profile step is required inside the wizard; re-runs show a saved card + add button.
    for required in (
        'id="setup-profile-name"',
        'id="setup-profile-school"',
        'id="setup-profile-username"',
        'id="setup-profile-password"',
        'id="setup-err-profile-name"',
        'id="setup-err-profile-school"',
        'id="setup-err-profile-username"',
        'id="setup-err-profile-password"',
        'id="setup-profile-message"',
        'id="setup-profile-saved"',
        'id="setup-profile-add"',
        'id="setup-profile-form"',
        "Create your first profile",
        "Add another profile",
        "/api/save_profile",
        "setupCreateProfile()",
        "setupState.profileEditing = setupProfileNames().length === 0;",
    ):
        assert required in ui, required

    # Live HUD preview renders every layout and shows dynamic model/profile text.
    for required in (
        'id="setup-hud-preview"',
        'id="setup-hud-caption"',
        'id="setup-hud-card"',
        'id="setup-hud-graph"',
        'id="setup-hud-session"',
        'id="setup-layout-note"',
        'class="setup-hud-stage"',
        'class="setup-hud-side"',
        "function setupRenderHudPreview()",
        "function setupRenderHudGraph()",
        "function setupModelLabel()",
        '.setup-hud-preview[data-layout="top-wide"] .setup-hud-card',
        '.setup-hud-preview[data-layout="side-left"] .setup-hud-card',
        '.setup-hud-preview[data-layout="side-right"] .setup-hud-card',
        '.setup-hud-preview[data-layout="corner"] .setup-hud-card',
    ):
        assert required in ui, required


def test_launcher_fills_window_width_without_saved_status_chip():
    ui = _read("TurboSparx/app/launcher_ui.py")
    assert "sidebar-status" not in ui
    assert "Saved on this PC" not in ui
    assert (
        '<div class="sidebar-spacer"></div>\n'
        '      <button id="update-header-notice" class="update-header-notice is-current" type="button" disabled aria-live="polite">v__APP_VERSION__</button>\n'
        '      <button id="btn-settings"'
    ) in ui
    assert "is-up-to-date" not in ui
    assert "Up to date" in ui
    assert "upToDate" in ui
    assert "update-header-notice is-current" in ui
    for required in (
        ".page-content { width:100%; max-width:none; margin:0; }",
        ".page-header {\n    max-width:none;",
        "html[data-theme] .page-content, html[data-theme] .page-header { width:100% !important; max-width:none !important; }",
        "html[data-theme] .settings-page { max-width:none !important; gap:0 !important; }",
        ".page-content,.page-header,.dashboard-page,.usage-page,.settings-page,.profiles-page,.history-page { width:100% !important; max-width:none !important; }",
    ):
        assert required in ui, required


def test_setup_wizard_fits_small_windows():
    ui = _read("TurboSparx/app/launcher_ui.py")
    assert "width:680px; height:448px; max-width:100%; max-height:100%;" in ui
    assert "@media (max-height:440px)" not in ui
    assert "html[data-theme] .setup-body { flex:1 1 auto; min-height:0; overflow-y:auto; padding:12px 20px 8px; }" in ui
    for required in (
        "@media (max-width:560px)",
        "@media (max-width:420px)",
        'html[data-theme] .setup-step[data-setup-step="provider"] .setup-field { order:-1 !important; }',
        "html[data-theme] .sidebar-brand-copy { display:block !important; }",
        "html[data-theme] .brand-icon.icon-mask { background-color:#f5f5f5 !important; }",
    ):
        assert required in ui, required


def test_installer_splash_removes_brand_kickers():
    splash = _read("TurboSparx/launcher/startup_splash.ps1")
    assert "X3 // 01" not in splash
    assert "DYNAMIC ASCII INVERTED // SETUP" not in splash
    assert "Preparing your study workspace" in splash


def test_browser_scripts_follow_single_preference():
    state = _read("TurboSparx/launcher/browser_state.ps1")
    support = _read("TurboSparx/launcher/get_browser_support.ps1")
    for script in (state, support):
        assert "preferred_browser" in script
        assert "UserChoice" in script
        assert "Get-WindowsDefaultBrowser" in script
    assert "Get-EnabledForPreference" in state
    assert "browser_support" in state
    assert "browser_support" in support

def test_landing_release_date_locked_controls_and_all_platforms():
    html = _read("index.html")
    assert "const RELEASE_TIMESTAMP_MS = Date.UTC(2027, 0, 9, 15, 0, 0);" in html
    assert 'const DOWNLOAD_URL = "https://github.com/x3studios/home/releases/latest";' in html
    assert 'const GITHUB_LATEST_RELEASE_API = "https://api.github.com/repos/x3studios/home/releases/latest";' in html
    for needle in (
        "Saturday 9th January 2027 15:00 GMT",
        "Jan 9, 2027 15:00 GMT",
        '<span id="status-text">Releases Jan 9, 2027 15:00 GMT</span>',
        'id="github-btn" class="btn-github"',
        'id="dl-btn" class="btn-primary" type="button"',
        '<span id="dl-label">Download for Windows (.exe)</span>',
        "PRIMARY_DOWNLOAD_LABEL",
        "downloads-box",
        'data-asset="windows-exe"',
        'data-asset="windows-zip"',
        'data-asset="macos"',
        'data-asset="chromeos"',
        'data-asset="linux"',
        'data-asset="android"',
        'data-asset="ios"',
        "released",
        "releaseCelebrated",
        "const FIREWORKS_WINDOW_MS = 3 * 24 * 60 * 60 * 1000;",
        "now <= RELEASE_TIMESTAMP_MS + FIREWORKS_WINDOW_MS",
        "release.draft || release.prerelease",
        "RELEASE_ASSET_PREFIX",
        "RELEASE_ASSET_PATTERNS",
        "RELEASE_ZIP_PATTERN",
        "resolveLatestReleaseAssetUrl",
        "resolveLatestStableZipUrl",
        "window.location.href = url;",
        '<span class="chip windows">',
        '<span class="chip macos">',
        '<span class="chip chromeos">',
        '<span class="chip linux">',
        '<span class="chip android">',
        '<span class="chip ios">',
        "<span>Windows</span>",
        "<span>macOS</span>",
        "<span>ChromeOS</span>",
        "<span>Linux</span>",
        "<span>Android</span>",
        "<span>iOS</span>",
        ".chip.ios svg",
        ".chip.chromeos svg",
    ):
        assert needle in html, needle
    # Download and GitHub start greyed out and inert until the countdown ends.
    github_tag = html[html.index('<a id="github-btn"'):]
    github_tag = github_tag[:github_tag.index(">") + 1]
    assert 'data-href="https://github.com/x3studios/home"' in github_tag
    assert 'aria-disabled="true"' in github_tag
    assert 'tabindex="-1"' in github_tag
    assert " href=" not in github_tag
    dl_tag = html[html.index('<button id="dl-btn"'):]
    dl_tag = dl_tag[:dl_tag.index(">") + 1]
    assert "disabled" in dl_tag and 'aria-disabled="true"' in dl_tag
    assert ".btn-github.is-locked" not in html
    assert '.btn-primary:disabled,' in html
    assert '.btn-github[aria-disabled="true"] {' in html
    assert 'let releaseControlsUnlocked = false;' in html
    assert "function setReleaseLocked(locked)" in html
    assert "setReleaseLocked(false);" in html
    assert "githubBtn.addEventListener(\"click\"" in html


def test_sparx_browser_opens_as_normal_maximized_window():
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    for required in (
        "def get_visible_window_handles():",
        "def maximize_sparx_window(launch_handles=None):",
        "def sparx_browser_launch_args(target_dsf):",
        'return ["--start-maximized", f"--force-device-scale-factor={target_dsf}"]',
        "ShowWindow(hwnd, 3)",
        "async def apply_page_window_bounds(ctx, page, max_width=1200, max_height=675, fill=0.92, maximized=False, launch_handles=None):",
        '"bounds": {"windowState": "normal"},',
        '"bounds": {"windowState": "maximized"},',
        "if state == \"fullscreen\":",
        "launch_handles = get_visible_window_handles()",
        "await apply_page_window_bounds(ctx, page, maximized=True, launch_handles=launch_handles)",
        "await page.bring_to_front()",
    ):
        assert required in bot, required
    # Never launch borderless/kiosk/fullscreen for the Sparx browser.
    assert "--kiosk" not in bot
    assert "--start-fullscreen" not in bot
    launch_fn = bot[bot.index("def sparx_browser_launch_args(target_dsf):"):bot.index("def apply_window_icon_by_title")]
    assert "--start-fullscreen" not in launch_fn
    assert "--kiosk" not in launch_fn
    assert "--app=" not in launch_fn


def test_launcher_feedback_validation_and_queue_updates_ui():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for required in (
        "--error",
        "#e5484d",
        "@keyframes ts-shake",
        ".shake { animation:ts-shake",
        "@media (prefers-reduced-motion:reduce)",
        "function shakeField(el)",
        "function setFieldInvalid(input, invalid, opts = {})",
        "function resetFieldInvalid(input)",
        "TS_FEEDBACK_HOLD_MS = 5200",
        "TS_FEEDBACK_FADE_MS = 700",
        "function cancelFeedbackFade(el)",
        "function setFeedbackMessage(el, text, className, opts)",
        "setFeedbackMessage(document.getElementById('profile-create-message')",
        "function setSetupKeyStatus(text, kind)",
        "setSetupKeyStatus(SETUP_KEY_NORMAL)",
        "setupProfileMessage",
        "ts-feedback-fading",
        "tsUserActive = true",
        'id="queue-mode-row"',
        'id="queue-mode-switch"',
        'id="queue-mode-sub"',
        'id="queue-enable-row"',
        'id="queue-enable-switch"',
        'id="queue-card"',
        'id="queue-profile-select"',
        'id="btn-queue-add"',
        'id="btn-queue-save"',
        'id="update-version-chip"',
        'id="update-status-text"',
        'id="f-auto-update"',
        'id="btn-check-update"',
        'id="btn-apply-update"',
        "/api/save_queue",
        "/api/check_update",
        "/api/update/apply",
        "/api/update/restart",
    ):
        assert required in ui, required
    # The sound feature was removed completely; validation feedback is visual only.
    for forbidden in (
        "const Sound",
        "AudioContext",
        "createOscillator",
        "createDynamicsCompressor",
        "MASTER_GAIN",
        "btn-sound-toggle",
        "sound-toggle-label",
        "sound-toggle",
        "sound-waves",
        "renderSoundToggle",
        "Sound.",
        "turbosparx.sound",
    ):
        assert forbidden not in ui, forbidden
    assert "__APP_NAME__" in ui and "__APP_BRAND__" in ui and "__APP_VERSION__" in ui
    # Existing markup placeholders are substituted from the backend constants.
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    for placeholder in ("__APP_VERSION__", "__APP_NAME__", "__APP_BRAND__", "__APP_TOKEN__"):
        assert placeholder in bot


def test_dashboard_launch_action_sits_under_ai_assistant_without_footer_gap():
    ui = _read("TurboSparx/app/launcher_ui.py")
    ai_start = ui.index('<div class="styles-box dashboard-ai-card">')
    session_start = ui.index('<div class="session-box">', ai_start)
    ai_card = ui[ai_start:session_start]
    manage_start = ai_card.index('id="btn-open-model-settings"')
    launch_start = ai_card.index('<div class="dashboard-launch-row">')
    assert manage_start < launch_start
    launch_row = ai_card[launch_start:]
    launch_row = launch_row[:launch_row.index('</div>')]
    for expected in (
        'id="toast"',
        'id="dashboard-validation-hint"',
        'id="btn-launch"',
        'id="btn-launch-label"',
    ):
        assert expected in launch_row, expected
    assert ui.count('id="btn-launch"') == 1
    assert ui.count('id="toast"') == 1
    assert ui.count('id="dashboard-validation-hint"') == 1
    assert "footer-bar" not in ui
    assert "footer-actions" not in ui.replace("modal-footer-actions", "")

    ai_rule = ui[ui.index("  .dashboard-ai-card { position:relative;"):ui.index("  .dashboard-ai-card:after")]
    assert "display:flex; flex-direction:column;" in ai_rule
    launch_rule = ui[ui.index("  .dashboard-launch-row {"):ui.index("  .btn-launch { border:none;")]
    assert "margin-top:auto" in launch_rule
    assert "flex-direction:column" in launch_rule
    assert "html[data-theme] .dashboard-launch-row {" in ui
    assert "html[data-theme] .dashboard-launch-row .btn-launch { width:100%; }" in ui
    assert "html[data-theme] .validation-hint { text-align:left !important; }" in ui


def test_update_ui_shows_neutral_up_to_date_label_and_prompts_manual_download_and_restart():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for required in (
        'id="update-header-notice"',
        '<button id="update-header-notice" class="update-header-notice is-current" type="button" disabled aria-live="polite">v__APP_VERSION__</button>',
        "html[data-theme] .update-header-notice",
        "color:#f5c542 !important",
        "html[data-theme] .update-header-notice:not([disabled]):hover { color:#ffe27a !important; text-decoration:underline !important; }",
        "html[data-theme] .update-header-notice[disabled] { cursor:default !important; opacity:.86 !important; }",
        "html[data-theme] .update-header-notice.is-current { color:#808080 !important; }",
        "html[data-theme] .update-header-notice[hidden] { display:none !important; }",
        "function updateProgressText(u, latest, compact)",
        "if (phase === 'downloading') {",
        "if (phase === 'staging') return 'Staging ' + ver + '... ' + pct + '%';",
        "'Downloading ' + ver + '... ' + pct + '%'",
        "noticeText = 'Update available (v' + latest + ') \\u2014 click to download';",
        "noticeText = 'Update ready (v' + latest + ') \\u2014 click to restart & install';",
        "let noticeText = 'v' + (state.version || '');",
        "let noticeDisabled = true;",
        "noticeDisabled = false;",
        "notice.hidden = false;",
        "notice.disabled = noticeDisabled;",
        "notice.className = noticeClass;",
        "noticeClass = 'update-header-notice is-progress';",
        "const UPDATE_CHECK_COOLDOWN_SECONDS = 120;",
        "Check again in ",
        "function renderUpdateUI()",
        "function refreshUpdateState()",
        "async function checkForUpdates(silent)",
        "async function applyPendingUpdate()",
        "async function restartToInstallUpdate()",
        "document.getElementById('update-header-notice').addEventListener('click', () => {",
        "if (state.update && state.update.ready) restartToInstallUpdate();",
        "else applyPendingUpdate();",
        "async function refreshUpdateStateLoop()",
        "window.setTimeout(refreshUpdateStateLoop, updateBusy ? 1000 : (document.hidden ? 30000 : 15000));",
        "window.addEventListener('focus', () => { refreshUpdateState(); });",
        "document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshUpdateState(); });",
        "setSettingsToast('Update staged. Click Restart to install it.');",
        "restarting: false",
        "progress_phase: '', progress_percent: 0, downloaded_bytes: 0, total_bytes: 0",
    ):
        assert required in ui, required
    assert "Up to date" in ui
    assert "upToDate" in ui
    assert "noticeText = 'Up to date \\u00b7 v' + (state.version || latest);" in ui
    assert "noticeClass = 'update-header-notice is-current';" in ui
    assert "is-up-to-date" not in ui
    assert "Restarting to finish" not in ui
    # The current version stays visible in grey next to Settings; yellow
    # progress replaces it while downloading and is never hidden.
    assert "Checking GitHub for the latest stable release" not in ui
    render_fn = ui[ui.index("function renderUpdateUI()"):ui.index("async function refreshUpdateState()")]
    assert "const upToDate = Boolean(" in render_fn
    assert "u.checked && !u.checking && !u.applying && !u.restarting && !ready && !available" in render_fn
    assert "&& !u.error && u.status !== 'error'" in render_fn
    assert "let noticeText = 'v' + (state.version || '');" in render_fn
    assert "notice.hidden = false;" in render_fn
    assert "noticeDisabled = false;" in render_fn
    assert "noticeHidden" not in render_fn
    # The notice sits directly to the left of the Settings button.
    assert ui.index('id="update-header-notice"') < ui.index('id="btn-settings"')
    assert ui.index('class="sidebar-spacer"') < ui.index('id="update-header-notice"')

    # Settings apply only stages/downloads with progress; only the explicit
    # restart action calls the restart endpoint, and nothing auto-restarts.
    apply_fn = ui[ui.index("async function applyPendingUpdate()"):ui.index("async function restartToInstallUpdate()")]
    assert "/api/update/apply" in apply_fn
    assert "/api/update/restart" not in apply_fn
    assert "progress_phase" in apply_fn
    restart_fn = ui[ui.index("async function restartToInstallUpdate()"):]
    assert "/api/update/restart" in restart_fn

    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert "Restarting to finish" not in bot
    for required in (
        "def apply_update(release, progress_callback=None):",
        "def restart_to_install_update():",
        "def load_staged_update():",
        "def restore_staged_update_state(update_state):",
        "def clear_staged_update():",
        'update_state["restarting"] = True',
        'elif self.path == "/api/update/restart":',
        "Sync-PayloadDirectory",
        "Remove-RetiredPayloadFiles",
        "[System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $stage)",
        "pending-update.json",
        "update_manifest.txt",
        "protectedStateNames",
        'if update_state.get("applying") or update_state.get("restarting"):',
    ):
        assert required in bot, required

    # Staging (apply_update and the startup worker) must never schedule the
    # post-exit helper or close the app; only /api/update/restart does.
    apply_fn_bot = bot[bot.index("def apply_update(release, progress_callback=None):"):bot.index("def restart_to_install_update():")]
    assert "schedule_update_install" not in apply_fn_bot
    assert "_POST_EXIT_UPDATE_SCRIPT" not in apply_fn_bot
    apply_branch = bot[
        bot.index('elif self.path == "/api/update/apply":'):bot.index('elif self.path == "/api/update/restart":')
    ]
    assert "on_update_started" not in apply_branch
    assert "schedule_update_install" not in apply_branch
    restart_branch = bot[
        bot.index('elif self.path == "/api/update/restart":'):bot.index("async def launch_app_screen")
    ]
    assert "if on_update_started:" in restart_branch
    worker_start = bot.index("def _auto_update_worker():")
    worker = bot[worker_start:bot.index("AppHandler = make_app_handler(", worker_start)]
    assert "on_update_started=_on_update_started" in worker
    assert "update_restarter=restart_to_install_update" in worker
    assert "schedule_update_install" not in worker
    assert "worker_stop = threading.Event()" in bot
    assert "restore_staged_update_state(update_state)" in bot
    worker_body_start = bot.index("def _run_auto_update_worker(")
    worker_body = bot[worker_body_start:bot.index("_POST_EXIT_UPDATE_SCRIPT = r\"\"\"param(", worker_body_start)]
    assert "update_restarter=None, on_update_started=None" in worker_body
    assert "update_applier = update_applier or apply_update" in worker_body
    assert "first_successful_check = True" in worker_body
    assert "_invoke_update_applier(update_applier, release, progress_cb)" in worker_body
    assert "if update_restarter" not in worker_body
    assert "update_restarter()" not in worker_body
    assert "if on_update_started:" not in worker_body
    assert "on_update_started()" not in worker_body
    assert "schedule_update_install" not in worker_body
    auto_download = worker_body[worker_body.index("auto_download = ("):worker_body.index("if not auto_download:")]
    for required in ("_auto_enabled()", "first_successful_check", "candidate_version not in attempted_versions"):
        assert required in auto_download, required
    # Once a version is staged the worker stops and awaits a manual restart.
    assert "Staged: stop polling and wait for the user to click Restart to install." in worker_body
    assert "AUTO_UPDATE_INTERVAL_SECONDS = 1800" in bot
    assert '"DETACHED_PROCESS"' not in bot
    assert 'getattr(subprocess, "CREATE_NO_WINDOW", 0)' in bot
    assert "class _NoRedirectHandler(HTTPRedirectHandler):" in bot
    assert "def fetch_latest_stable_version(timeout=10, opener=None):" in bot
    assert "def _update_check_for_latest_version(latest_version, current_version=None):" in bot
    assert 'method="HEAD"' in bot


def test_title_session_switches_and_queue_ui_polish():
    ui = _read("TurboSparx/app/launcher_ui.py")
    # Window title and header name are just the app name.
    assert "<title>__APP_NAME__</title>" in ui
    assert "Study Workspace" not in ui
    assert 'class="brand-sub">Study workspace' not in ui
    assert "document.title = data.app_name;" in ui
    assert "document.title = data.app_name +" not in ui

    # Session option rows share transparent surfaces and identical subtext styling.
    toggle_rule = ui[ui.index("html[data-theme] .toggle-row {"):ui.index("html[data-theme] .toggle-row.is-busy")]
    assert "background:transparent !important" in toggle_rule
    assert "backdrop-filter:none !important" in toggle_rule
    assert "-webkit-backdrop-filter:none !important" in toggle_rule
    sub_rule = ui[ui.index("html[data-theme] #resume-sub"):ui.index("html[data-theme] #resume-sub") + 300]
    assert "#queue-mode-sub" in sub_rule
    assert "font-family:var(--sans) !important; font-size:11.5px !important; color:#808080 !important" in sub_rule

    # Real switch buttons with a centered knob and a focus/disabled state.
    for switch_id in ("resume-switch", "queue-mode-switch", "bookwork-switch", "queue-enable-switch"):
        marker = ui.index(f'id="{switch_id}"')
        tag_start = ui.rindex("<", 0, marker)
        assert ui[tag_start:tag_start + len("<button")] == "<button", switch_id
        assert 'role="switch"' in ui[marker:marker + 180], switch_id
    assert 'id="f-queue-enabled-page"' not in ui
    assert "html[data-theme] .switch {" in ui
    switch_theme = ui[ui.index("html[data-theme] .switch {"):ui.index("html[data-theme] .dashboard-launch-row {")]
    assert "width:44px !important; height:24px !important;" in switch_theme
    assert "top:50% !important; left:3px !important;" in switch_theme
    assert "left:calc(100% - 19px) !important" in switch_theme
    assert "html[data-theme] .switch:focus-visible" in ui
    assert "html[data-theme] .switch:disabled" in ui
    assert "html[data-theme] .toggle-row.is-busy" in ui
    assert "html[data-theme] .queue-enable-row.is-busy" in ui

    # Queue switches save safely, share state, and row clicks toggle exactly once.
    for needed in (
        "function syncSwitch(el, on)",
        "queueSaving: false",
        "await persistQueue();",
        "const snapshotQueue = (state.queue || []).slice();",
        "const snapshotEnabled = Boolean(state.queueEnabled);",
        "state.queueSaving = true;",
        "if (state.queueSaving) throw new Error('A queue save is already in progress.');",
        "document.getElementById('queue-enable-row').addEventListener('click', () => setQueueMode(!state.queueEnabled, true));",
        "document.getElementById('queue-mode-row').addEventListener('click', () => setQueueMode(!state.queueEnabled, true));",
        "Add at least one profile to the queue on the Profiles page first.",
        "if (launchBtn) launchBtn.disabled = queueSaving || !(formValid && aiReady && queueReady);",
    ):
        assert needed in ui, needed
    assert "document.getElementById('queue-mode-row').addEventListener('keydown'" not in ui
    assert "f-queue-enabled-page" not in ui
    assert "queue-mode-row-disabled" not in ui


def test_v0974_landing_confetti_and_exact_time_unlock():
    html = _read("index.html")
    assert '<canvas id="confetti-field" aria-hidden="true"></canvas>' in html
    css_block = html[html.index("#confetti-field {"):]
    css_block = css_block[:css_block.index("}")]
    for rule in ("position: fixed;", "inset: 0;", "z-index: 60;", "pointer-events: none;", "display: none;"):
        assert rule in css_block, rule
    confetti_start = html.index("1b. RELEASE CONFETTI")
    confetti_end = html.index("2. COUNTDOWN", confetti_start)
    confetti = html[confetti_start:confetti_end]
    for needle in (
        'const confettiCanvas = document.getElementById("confetti-field");',
        "window.crypto.getRandomValues(buf)",
        "const CONFETTI_GRAVITY = 1000;",
        "const CONFETTI_DRAG_FLOOR = 0.84;",
        "const CONFETTI_FIREWORK_PALETTES = [",
        "function spawnConfettiFan(cx, cy, count, minRise, maxRise, angleDeg, spreadDeg, options)",
        "function sizeConfettiCanvas()",
        "const areaScale = (confettiW * confettiH) / (1280 * 800);",
        "confettiPieceScale = Math.max(0.62, Math.min(1.3, Math.sqrt(areaScale)));",
        "confettiPhysicsScale = Math.max(0.45, Math.min(1.8, confettiH / 800));",
        "confettiCountScale = Math.max(0.45, Math.min(1.6, Math.sqrt(areaScale)));",
        "document.documentElement.clientWidth || window.innerWidth || 1",
        "document.documentElement.clientHeight || window.innerHeight || 1",
        "function confettiPiece(x, y, vx, vy, options)",
        "function planConfettiShow()",
        "random: true",
        "x: confettiW * confettiRange(0.07, 0.93)",
        "confettiReseed();",
        "const bottomY = confettiH + 8;",
        "const driftSpan = confettiW * 0.62;",
        "const lanes = compact ? 5 : 7;",
        "const lane = (i + 0.5) / lanes;",
        "const laneCount = Math.max(12, Math.round((compact ? 22 : 30) * confettiCountScale));",
        "minRise: 0.94,",
        "maxRise: 1.4,",
        "driftLimit: driftSpan",
        "const sideRows = compact ? [0.88, 0.58, 0.26] : [0.9, 0.68, 0.46, 0.24];",
        "const sideCount = Math.max(9, Math.round((compact ? 15 : 22) * confettiCountScale));",
        "x: fromLeft ? -10 : confettiW + 10,",
        "y: confettiH * sideRows[i],",
        "angle: fromLeft ? -90 + inwardTilt : -90 - inwardTilt,",
        "const fountainLanes = compact ? 14 : 22;",
        "const totalFountains = Math.max(12, Math.round(fountainLanes * Math.max(0.6, Math.min(1.5, confettiCountScale))));",
        "const lane = (i + confettiRange(0.15, 0.85)) / totalFountains;",
        "const inward = (0.5 - lane) * 2;",
        "minRise: confettiRange(0.55, 0.76),",
        "maxRise: confettiRange(0.98, 1.26),",
        "angle: -90 + inward * confettiRange(2, 12),",
        "const fireworkCols = compact ? 2 : 3;",
        "const fireworkRows = 2;",
        "const fireworkCells = [];",
        "const x = confettiW * (col + confettiRange(0.2, 0.8)) / fireworkCols;",
        "const y = confettiH * (row === 0 ? confettiRange(0.13, 0.33) : confettiRange(0.54, 0.74));",
        "at: fireworkStart + slot * confettiRange(520, 680),",
        'kind: "firework",',
        "function launchConfettiFirework(ev, now)",
        "function spawnConfettiBurst(cx, cy, count, palette)",
        "function burstConfettiFirework(rocket, now)",
        "function drawConfettiFlash(target, flash, now)",
        "function drawConfettiRocket(target, rocket, now)",
        "function handleConfettiResize()",
        'window.addEventListener("resize", handleConfettiResize);',
        'window.addEventListener("orientationchange", handleConfettiResize);',
        'window.visualViewport.addEventListener("resize", handleConfettiResize);',
        "function startConfetti()",
        "function confettiFinish()",
        "function confettiFrame(now)",
        "spawnConfettiFan(ev.x, ev.y, ev.count, ev.minRise, ev.maxRise, ev.angle, ev.spread, ev);",
        "if (prefersReducedMotion)",
    ):
        assert needle in confetti, needle
    for needle in (
        "const COUNTDOWN_TICK_MS = 100;",
        "const MAX_TIMEOUT_MS = 2147483647;",
        "function armExactUnlockTimer()",
        "}, diff + 5);",
        'document.addEventListener("visibilitychange", function () {',
        'window.addEventListener("focus", tick);',
        'window.addEventListener("pageshow", tick);',
        'window.addEventListener("online", tick);',
        "tick();\n      armExactUnlockTimer();",
        "startConfetti();",
        "if (!released) {",
        "if (!releaseCelebrated && now <= RELEASE_TIMESTAMP_MS + FIREWORKS_WINDOW_MS) {",
        "releaseCelebrated = true;",
    ):
        assert needle in html, needle
    # Emitters are laid out at the viewport edges (full-width bottom lanes,
    # left and right side cannons and grid fireworks) instead of an older
    # centre fan or cursor-tracked or rain-based show. Firework shells are the
    # only 360-degree bursts, and they are deliberate.
    for removed in (
        "rememberConfettiPointer",
        "confettiPointerX",
        "confettiPointerY",
        "confettiHasPointer",
        "confettiOrigin",
        "pointermove",
        "pointerdown",
        '"mousemove"',
        '"mousedown"',
        '"touchstart"',
        '"touchmove"',
        "spawnConfettiRain",
        "confettiRainUntil",
        "confettiNextRain",
        "confettiSpeedScale",
        "cullTop",
        "bottomX",
        "MIDDLE-BOTTOM",
        "const fanAngle",
        "firstFan",
        "secondFan",
        "thirdFan",
        "const fireworkCount",
        "x: ox",
        "y: oy",
        "y: confettiH * confettiRange(0.08, 0.86)",
        "x: confettiW * confettiRange(0.05, 0.95)",
        "confettiRange(-30, -6)",
        "y: confettiH - 6",
        "confettiW * confettiRange(0.42, 0.58)",
    ):
        assert removed not in confetti, removed
    # A firework shell is a radial burst (all 360 degrees), unlike the ground fans.
    burst = confetti[confetti.index("function spawnConfettiBurst("):confetti.index("function planConfettiShow()")]
    assert "Math.sin(angle) * speed" in burst
    assert "-upSpeed" not in burst
    # Release celebrations are gated to release time through three days after;
    # only the countdown unlocks Download and GitHub, and the hidden fireworks
    # test shortcut never touches lock state.
    tick_start = html.index("function tick()")
    tick_body = html[tick_start:html.index("function armExactUnlockTimer", tick_start)]
    assert "startConfetti();" in tick_body
    assert "if (exactUnlockTimer)" in tick_body
    assert "if (!unlocked)" not in html
    assert "setReleaseLocked(false);" in tick_body
    assert "setReleaseLocked(true);" in tick_body
    shortcut = html[html.index("const isCtrlQ ="):html.index("/* =========================================================", html.index("const isCtrlQ ="))]
    assert "startConfetti();" in shortcut
    assert "setReleaseLocked" not in shortcut
    github_click = html[html.index('githubBtn.addEventListener("click"'):]
    assert "preventDefault();" in github_click[:400]
    assert "releaseControlsUnlocked" in github_click[:400]
    dl_click = html[html.index("dlBtn.addEventListener(\"click\""):]
    assert "if (dlBtn.disabled) return;" in dl_click[:120]
    assert "if (!releaseControlsUnlocked) return;" in dl_click[:220]
    assert "tick();" not in dl_click[:260]

    # The update header notice shows the subtle grey up-to-date label once a
    # check confirms the installed version and nothing is pending.
    ui = _read("TurboSparx/app/launcher_ui.py")
    assert "Up to date" in ui
    assert "is-current" in ui
    assert "is-up-to-date" not in ui


def test_confetti_reaches_top_edge_descends_and_bursts_fireworks():
    html = _read("index.html")
    confetti_start = html.index("1b. RELEASE CONFETTI")
    confetti_end = html.index("2. COUNTDOWN", confetti_start)
    confetti = html[confetti_start:confetti_end]

    # Ballistic lift is solved from gravity and viewport height (rise given in
    # viewport heights), so every upward emitter clears the top edge instead of
    # peaking partway up: the opening wall lanes rise 0.94-1.4 viewport heights,
    # side cannons 0.56-1.3, and fountains 0.55-1.26. driftLimit is a fraction
    # of viewport width so side cannons cross the middle and bottom lanes fan
    # the full width on every aspect ratio.
    fan = confetti[confetti.index("function spawnConfettiFan("):confetti.index("function spawnConfettiBurst(")]
    assert "const opts = options || {};" in fan
    assert "const driftLimit = Math.max(40, opts.driftLimit === undefined ? confettiW * 0.5 : opts.driftLimit);" in fan
    assert "const rise = confettiRange(minRise, maxRise) * confettiH;" in fan
    assert "const upSpeed = Math.sqrt(2 * gravity * Math.max(1, rise));" in fan
    assert "confettiPieces.push(confettiPiece(" in fan
    assert "-upSpeed" in fan
    for rise in (
        "const lanes = compact ? 5 : 7;",
        "minRise: 0.94,",
        "maxRise: 1.4,",
        "const sideRows = compact ? [0.88, 0.58, 0.26] : [0.9, 0.68, 0.46, 0.24];",
        "minRise: 0.56 + (sideRows.length - 1 - i) * 0.06,",
        "maxRise: 1.18 + (sideRows.length - 1 - i) * 0.04,",
        "minRise: confettiRange(0.55, 0.76),",
        "maxRise: confettiRange(0.98, 1.26),",
        "const driftSpan = confettiW * 0.62;",
        "driftLimit: driftSpan",
    ):
        assert rise in confetti, rise

    # Vertical motion is gravity only (no vertical drag) and the lifetime is
    # always longer than the ballistic fall to the bottom cull line, so no
    # piece can fade or expire in mid-air on the way down.
    piece = confetti[confetti.index("function confettiPiece("):confetti.index("function spawnConfettiFan(")]
    assert "const gravity = CONFETTI_GRAVITY * confettiPhysicsScale;" in piece
    assert "const driftLimit = Math.max(36, opts.driftLimit === undefined ? confettiW * 0.46 : opts.driftLimit);" in piece
    assert "const drift = Math.max(36, driftLimit * confettiRange(0.7, 1));" in piece
    assert "const fallTo = confettiH + Math.max(80, confettiH * 0.15);" in piece
    assert "const flight = (-vy + Math.sqrt(Math.max(0, vy * vy + 2 * gravity * fallDistance))) / gravity;" in piece
    assert "life: Math.max(1.6, flight + 2.2)" in piece
    assert "gravity: gravity," in piece
    assert "drag: Math.max(CONFETTI_DRAG_FLOOR, Math.min(0.992, 1 - Math.abs(vx) / (60 * drift)))," in piece
    assert "function confettiLimitVx(vx, limit)" in confetti
    frame_start = html.index("function confettiFrame(now)")
    frame = html[frame_start:html.index("function startConfetti()", frame_start)]
    assert "p.vx *= Math.pow(p.drag, dragStep);" in frame
    assert "p.vy += p.gravity * dt;" in frame
    assert "p.vy = p.vy *" not in frame
    assert "p.vy *=" not in frame
    assert "spawnConfettiFan(ev.x, ev.y, ev.count, ev.minRise, ev.maxRise, ev.angle, ev.spread, ev);" in frame

    # Culling happens only at the bottom and sides: there is no top cut-off,
    # so pieces that travel above the viewport arc back down into view.
    assert "const cullBottom = confettiH + Math.max(80, confettiH * 0.15);" in frame
    assert "const cullSide = Math.max(140, confettiW * 0.2);" in frame
    assert "if (p.age < p.life && p.y < cullBottom && p.x > -cullSide && p.x < confettiW + cullSide) {" in frame
    assert "cullTop" not in confetti
    assert "p.y > -" not in confetti

    # The plan lays emitters out in viewport fractions: full-width bottom lane
    # cannons, left/right side cannons at staggered heights, repeated
    # full-width bottom fountains and a shuffled 2x2 or 3x2 firework grid.
    plan = confetti[confetti.index("function planConfettiShow()"):confetti.index("function launchConfettiFirework(")]
    assert "const lanes = compact ? 5 : 7;" in plan
    assert "const lane = (i + 0.5) / lanes;" in plan
    assert "x: fromLeft ? -10 : confettiW + 10," in plan
    assert "const sideRows = compact ? [0.88, 0.58, 0.26] : [0.9, 0.68, 0.46, 0.24];" in plan
    assert "angle: fromLeft ? -90 + inwardTilt : -90 - inwardTilt," in plan
    assert "const fountainLanes = compact ? 14 : 22;" in plan
    assert "const totalFountains = Math.max(12, Math.round(fountainLanes * Math.max(0.6, Math.min(1.5, confettiCountScale))));" in plan
    assert "const fireworkCols = compact ? 2 : 3;" in plan
    assert "const fireworkRows = 2;" in plan
    assert "const fireworkCells = [];" in plan
    assert "const x = confettiW * (col + confettiRange(0.2, 0.8)) / fireworkCols;" in plan
    assert "const y = confettiH * (row === 0 ? confettiRange(0.13, 0.33) : confettiRange(0.54, 0.74));" in plan
    assert "at: fireworkStart + slot * confettiRange(520, 680)," in plan
    assert 'kind: "firework",' in plan

    # Firework confetti: scheduled shells launch as rockets, then burst into a
    # 360-degree palette-coloured spray with an expanding flash. Speed is
    # solved from viewport height and the drift limit from viewport width.
    burst = confetti[confetti.index("function spawnConfettiBurst("):confetti.index("function planConfettiShow()")]
    assert "const peakSpeed = Math.sqrt(2 * gravity * Math.max(1, confettiH * 0.46));" in burst
    assert "const limit = Math.max(48, Math.min(confettiW * 0.36, Math.min(cx, confettiW - cx) * 0.86));" in burst
    assert "const angle = (i / count) * Math.PI * 2 + confettiRange(-0.1, 0.1);" in burst
    assert "const outer = i % 5 < 3;" in burst
    assert "const speed = confettiRange(outer ? 0.72 : 0.36, outer ? 1 : 0.58) * peakSpeed;" in burst
    assert "confettiLimitVx(Math.cos(angle) * speed, limit)" in burst
    assert "{ color: confettiPick(colors), driftLimit: limit }" in burst
    launch = confetti[confetti.index("function launchConfettiFirework("):confetti.index("function confettiRocketPosition(")]
    assert "burnMs: confettiRange(520, 760)," in launch
    assert "palette: confettiPick(CONFETTI_FIREWORK_PALETTES)," in launch
    assert "count: Math.max(32, Math.round((compact ? 38 : 52) * Math.max(0.55, confettiCountScale)))" in launch
    assert 'if (ev.kind === "firework") {\n            launchConfettiFirework(ev, now);' in frame
    assert "if (now - rocket.start >= rocket.burnMs) {" in frame
    assert "burstConfettiFirework(rocket, now);" in frame
    assert "function burstConfettiFirework(rocket, now)" in confetti
    assert "spawnConfettiBurst(rocket.x, rocket.y, rocket.count, rocket.palette);" in confetti
    assert "confettiFlashes.push({" in confetti
    assert "duration: 460," in confetti
    assert "if (confettiPending.length || confettiPieces.length || confettiRockets.length || confettiFlashes.length) {" in frame

    # Reduced motion keeps a calm still frame (clamping edge emitters into the
    # viewport and passing the event drift limit) and still includes bursts.
    reduced = confetti[confetti.index("if (prefersReducedMotion)"):]
    assert "const ox = Math.max(0, Math.min(confettiW, ev.x));" in reduced
    assert "const oy = Math.max(0, Math.min(confettiH - 6, ev.y));" in reduced
    assert "spawnConfettiBurst(\n" in reduced
    assert "CONFETTI_FIREWORK_PALETTES[i % CONFETTI_FIREWORK_PALETTES.length]" in reduced
    assert "ev.angle, ev.spread, ev);" in reduced
    assert "confettiRockets = [];\n          confettiFlashes = [];" in reduced


def test_confetti_plays_the_attached_sound_effect():
    html = _read("index.html")
    assert '<audio id="confetti-sound" src="confetti-sound.mp3" preload="auto"></audio>' in html
    assert "function playConfettiSound()" in html
    assert "const sound = document.getElementById(\"confetti-sound\");" in html
    assert "sound.pause();" in html
    assert "sound.currentTime = 0;" in html
    assert "sound.play();" in html
    start = html.index("function startConfetti() {")
    body = html[start:html.index("function handleConfettiResize()", start)]
    assert "playConfettiSound();" in body
    sound = Path(__file__).resolve().parents[1] / "confetti-sound.mp3"
    assert sound.is_file()
    raw = sound.read_bytes()
    assert len(raw) > 40000
    assert raw[:3] == b"ID3" or raw[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")


def test_hidden_ctrl_q_confetti_trigger_respects_full_show_cooldown():
    html = _read("index.html")
    marker = (
        "const isCtrlQ = e.ctrlKey && !e.altKey && !e.metaKey && !e.shiftKey"
    )
    start = html.index(marker)
    handler_start = html.rindex(
        'window.addEventListener("keydown", function (e) {', 0, start
    )
    handler = html[handler_start:html.index("});", start) + 3]
    assert 'String(e.key || "").toLowerCase() === "q"' in handler
    assert "e.preventDefault();" in handler
    assert "if (e.repeat || confettiRunning) return;" in handler
    assert handler.index("e.preventDefault();") < handler.index(
        "if (e.repeat || confettiRunning) return;"
    )
    assert handler.index("if (e.repeat || confettiRunning) return;") < handler.index(
        "startConfetti();"
    )
    # Cooldown covers the whole show: startConfetti refuses overlapping runs,
    # and confettiFinish only runs once pending sprays, pieces, rockets and
    # flashes are all gone.
    assert "if (!confettiCanvas || !confettiCtx || confettiRunning) return;" in html
    frame_start = html.index("function confettiFrame(now)")
    frame = html[frame_start:html.index("function startConfetti()", frame_start)]
    assert "if (confettiPending.length || confettiPieces.length || confettiRockets.length || confettiFlashes.length) {" in frame
    assert "confettiFinish();" in frame
    finish_start = html.index("function confettiFinish()")
    finish = html[finish_start:html.index("function confettiFrame(now)", finish_start)]
    for cleared in ("confettiPieces = [];", "confettiPending = [];", "confettiRockets = [];", "confettiFlashes = [];"):
        assert cleared in finish, cleared
    # Hidden: nothing about the shortcut is surfaced in the page markup or text.
    non_script = re.sub(r"<script\b[^>]*>.*?</script>", "", html, flags=re.S | re.I)
    assert "ctrl" not in non_script.lower()


def test_v0974_launcher_ui_queue_search_hotkeys_schedules_and_shortcuts():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for required in (
        'id="btn-queue-page" class="nav-btn nav-queue" type="button" hidden',
        'id="queue-page"',
        'id="queue-list-page"',
        'id="queue-resume-banner"',
        'id="btn-queue-resume"',
        'id="btn-queue-start-over"',
        "function queueFeatureAvailable()",
        "function normaliseQueueProgress(raw)",
        "function renderQueueResumeBanner()",
        "function renderQueuePage()",
        "state.queueDragName = name;",
        "startSessionLaunch({ resumeQueue: true })",
        "if (opts && opts.resumeQueue)",
        "/api/clear_queue_progress",
        "function matchesDateRange(value, from, to)",
        "function matchesSearchQuery(query, parts)",
        "function filteredUsageHistory()",
        'id="recent-search"',
        'id="recent-from"',
        'id="recent-to"',
        'id="usage-search"',
        'id="usage-from"',
        'id="usage-to"',
        'id="usage-history-list"',
        'id="btn-history-page" class="nav-btn nav-history" type="button"',
        '<section id="history-page" class="history-page">',
        "async function exportBookwork(sessionId)",
        "/api/export_bookwork?format=txt&session=",
        "btn.textContent = 'Export .txt';",
        'id="f-hotkey-pause"',
        'id="f-hotkey-skip"',
        'id="f-hotkey-stop"',
        'id="f-hotkey-screenshot"',
        "function hydrateHotkeyInputs()",
        "function collectHotkeyInputs()",
        "hotkeys:collectHotkeyInputs()",
        'id="btn-create-desktop-shortcut"',
        'id="btn-create-startmenu-shortcut"',
        "function bindShortcutButton(id, kind)",
        "/api/create_shortcut",
        'id="schedule-list"',
        'id="schedule-time"',
        'class="schedule-day" data-day="1"',
        'class="schedule-day" data-day="0"',
        'id="schedule-queue"',
        'id="btn-add-schedule"',
        'id="btn-save-schedules"',
        'id="schedule-status"',
        "function renderSchedules()",
        "/api/save_schedules",
        "async function startSessionLaunch(opts = {})",
        "async function reportWindowState()",
        "function scheduleWindowStateReport()",
        "/api/window_state",
        "window.addEventListener('resize', scheduleWindowStateReport);",
        "window.addEventListener('focus', scheduleWindowStateReport);",
        "window.addEventListener('pagehide', () => { reportWindowState(); });",
    ):
        assert required in ui, required
    assert ui.index('id="btn-queue-page"') < ui.index('<div class="sidebar-spacer"></div>')
    assert "fetch('/api/window_state'" in ui
    assert "lastWindowStateSent" in ui
    assert "draggable" in ui and "dragstart" in ui and "dragover" in ui


def test_v0974_hud_controls_and_bot_feature_surface():
    hud = _read("TurboSparx/app/hud_script.py")
    for required in (
        'id="ts-btn-recapture"',
        'id="ts-btn-skip"',
        'id="ts-btn-pause"',
        'id="ts-btn-terminate"',
        "Recapture Screenshot",
        "Skip Question",
        "Stop after current",
        "function hotkeyLabel(name, fallback)",
        "function comboMatches(e, combo)",
        "function triggerSkipQuestion()",
        "function triggerRecapture()",
        "window.__turbosparx_skip_question_req = (window.__turbosparx_skip_question_req || 0) + 1;",
        "window.__turbosparx_recapture_req = (window.__turbosparx_recapture_req || 0) + 1;",
        "window.__turbosparx_hotkeys",
        "window.addEventListener('keydown', function(e) {",
    ):
        assert required in hud, required

    bot_src = _read("TurboSparx/app/turbosparx_bot.py")
    for required in (
        "def normalise_hotkeys(raw):",
        "def normalise_schedules(raw):",
        "def sync_scheduled_tasks(schedules, old_schedules, root, runner=None):",
        'def create_shortcut(kind="desktop", name="", root=None):',
        "def clamp_window_bounds(data, work_area=None, scale=None):",
        "def load_window_state(path=None, work_area=None, scale=None):",
        "def save_window_state(data, path=None, work_area=None, scale=None):",
        "async def apply_saved_window_bounds(ctx, page, rect):",
        "def normalise_queue_progress(raw):",
        "def save_queue_progress(",
        "def clear_queue_progress():",
        "async def _run_queue(queue, *, total=None, start_index=0):",
        "def notify_scheduled_done(",
        "async def async_scheduled_main():",
        "def is_scheduled_run():",
        "def clear_update_pending_marker(path=None):",
        "def _bookwork_export_txt(entries, title=None, subtitle=None):",
        "def _bookwork_entries_from_activity(item):",
        "def _bookwork_session_export(item):",
        "async def _role_control(self, page, roles, name, timeout=None, exact=False, last=False):",
        "async def _label_control(self, page, label, timeout=180):",
        "async def _text_control(self, page, text, timeout=180, exact=False):",
        "async def _sync_hud_controls(self, page):",
        "keyboard_api.add_hotkey(",
        'elif self.path.startswith("/api/export_bookwork"):',
        'elif self.path == "/api/window_state":',
        'elif self.path == "/api/save_schedules":',
        'elif self.path == "/api/create_shortcut":',
        'elif self.path == "/api/clear_queue_progress":',
        'resume_queue = bool(data.get("resume_queue"))',
        "ensure_pricing_loaded(cache_path=PRICING_CACHE_FILE)",
        "TURBOSPARX_DISABLE_NOTIFY",
        "TURBOSPARX_SCHEDULED",
    ):
        assert required in bot_src, required
    for removed in (
        "def _bookwork_export_entries(",
        "def _bookwork_export_html(",
        "def _bookwork_export_markdown(",
        "turbosparx-bookwork-sheet",
        "turbosparx-bookwork-profile",
    ):
        assert removed not in bot_src, removed
    # The dashboard launch path clears the pending update marker once READY.
    launch_fn = bot_src[bot_src.index("async def launch_app_screen():"):]
    ready_block = launch_fn[launch_fn.index('STARTUP_STATUS_FILE.write_text("READY"'):]
    assert "clear_update_pending_marker()" in ready_block[:260]


def test_v0974_payload_scripts_and_manifest_cover_new_features():
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.5.6]" in manifest
    for entry in (
        "app/pricing.py",
        "app/pricing.json",
        "launcher/restore_update_backup.ps1",
        "launcher/notify_done.ps1",
    ):
        assert entry in manifest, entry

    pricing_json = _read("TurboSparx/app/pricing.json")
    for needle in ('"version": 1', '"gemini-3.6-flash"', '"gemini-2.5-flash-lite"', '"input": 0.75', '"output": 3.75'):
        assert needle in pricing_json, needle

    run_bat = _read("TurboSparx/run.bat")
    for required in (
        'if /i "%~1"=="--scheduled" set "TURBOSPARX_SCHEDULED=1"',
        'if exist "%ROOT%runtime\\update_pending.json" if exist "%ROOT%launcher\\restore_update_backup.ps1" (',
        'restore_update_backup.ps1" -Root "%ROOT_NOSLASH%"',
        "app\\pricing.json",
        "app\\pricing.py",
        "launcher\\notify_done.ps1",
        "launcher\\restore_update_backup.ps1",
    ):
        assert required in run_bat, required

    vbs = _read("TurboSparx/launcher/run_hidden.vbs")
    assert '"--scheduled"' in vbs and " --scheduled" in vbs

    folder_script = _read("TurboSparx/launcher/ensure_folder_name.ps1")
    for required in (
        "[switch]$CreateShortcut",
        "[string]$ShortcutKind = 'desktop'",
        "[string]$ShortcutDir = ''",
        "[string]$ShortcutName = ''",
        "ShortcutKind",
        "TURBOSPARX_FOLDER_SKIP=1",
    ):
        assert required in folder_script, required

    restore_script = _read("TurboSparx/launcher/restore_update_backup.ps1")
    for required in (
        "update_pending.json",
        "runtime",
        "backup",
        "Copy-Tree",
        "Restored previous payload",
        "TURBOSPARX_FOLDER_SKIP=1",
    ):
        assert required in restore_script, required

    notify_script = _read("TurboSparx/launcher/notify_done.ps1")
    for required in ("NotifyIcon", "ShowBalloonTip(8000)", "BalloonTipText"):
        assert required in notify_script, required


def test_dashboard_profile_display_is_read_only_and_profiles_page_owns_editing():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for forbidden in (
        'id="f-school"',
        'id="f-username"',
        'id="f-password"',
        'id="f-delay"',
        'id="err-school"',
        'id="err-username"',
        'id="err-password"',
        'id="err-delay"',
        'id="btn-save-profile"',
    ):
        assert forbidden not in ui, forbidden
    assert '<div id="f-profile-name" class="profile-current-name is-empty" role="status" aria-live="polite" aria-label="Active profile">No active profile</div>' in ui
    assert '<input id="f-profile-name"' not in ui
    assert "nameEl.textContent = name; nameEl.classList.remove('is-empty');" in ui
    assert "nameEl.textContent = 'No active profile'; nameEl.classList.add('is-empty');" in ui
    assert '<span class="label">Active profile</span>' in ui
    assert 'Read-only</span>' not in ui
    assert 'optional-mark' not in ui
    assert 'id="f-profile-meta" class="profile-current-meta"' in ui
    for removed in (
        'for="f-profile-name"',
        "#f-profile-name[readonly]",
        ".profile-current-field .input",
    ):
        assert removed not in ui, removed
    assert "Edit profile details on the Profiles page." in ui
    assert 'id="btn-dashboard-manage-profiles"' in ui
    assert 'id="btn-edit-profile-page"' in ui
    assert 'id="new-profile-delay"' in ui
    assert 'id="err-new-profile-delay"' in ui
    assert "editingProfile: ''" in ui
    assert "function profileDetailsComplete(profile)" in ui
    assert "function profileDelaySeconds(profile)" in ui
    assert "const formValid = profileDetailsComplete(profile);" in ui
    assert "if (launchBtn) launchBtn.disabled = queueSaving || !(formValid && aiReady && queueReady);" in ui
    assert "original_name: editingName," in ui
    assert "const editing = Boolean(editName && state.profiles && state.profiles[editName]);" in ui
    assert "function openProfileEdit(name)" in ui
    assert "function resetProfileCreatePanel()" in ui
    assert "document.getElementById('new-profile-password').type = editing ? 'text' : 'password';" in ui
    assert "document.getElementById('btn-edit-profile-page').addEventListener('click', () => openProfileEdit(state.active_profile));" in ui
    gather = ui[ui.index("  function gatherPayload() {"):]
    gather = gather[:gather.index("\n  }\n")]
    for field in ("f-school", "f-username", "f-password", "f-delay"):
        assert field not in gather, field


def test_v100_docs_describe_profiles_page_editing():
    readme = _read("README.md")
    assert "Create, edit (rename, school, username, password, answer delay) and delete profiles on the Profiles page" in readme
    assert "the dashboard shows the active profile read-only" in readme
    assert "latest published **stable** release only" in readme

    package = _read("TurboSparx/README.txt")
    assert "TurboSparx [v1.5.6] - Quick Start" in package
    assert "create, edit and queue them on the Profiles" in package
    assert "dashboard shows the active profile read-only" in package

    launcher = _read("TurboSparx/launcher/README.txt")
    assert "TurboSparx [v1.5.6] - Windows package" in launcher
    assert "profiles are created, edited (including rename, school, username, password and answer delay) and deleted on the Profiles page" in launcher
    assert "shows the active profile read-only" in launcher

    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.5.6] installer package" in manifest
    assert "v1.3.2 APP BEHAVIOUR" in manifest
    assert "Saved profiles are created, edited (including rename, school, username, password and answer delay) and deleted on the Profiles page." in manifest
