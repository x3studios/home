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
        "requirements.txt",
        "pyproject.toml",
        "TurboSparx/run.bat",
        "TurboSparx/app/turbosparx_bot.py",
        "TurboSparx/app/launcher_ui.py",
        "TurboSparx/app/hud_script.py",
        "TurboSparx/app/maintenance_script.py",
        "TurboSparx/app/pricing.py",
        "TurboSparx/app/theme_data.py",
        "TurboSparx/launcher/INSTALLER_FILES.txt",
        "scripts/check_links.py",
        "tests/test_extract.py",
        "tests/test_http_server.py",
        "tests/test_static.py",
        ".github/workflows/ci.yml",
        ".github/workflows/release.yml",
    ):
        assert (ROOT / relative).is_file(), relative
    assert not (ROOT / "icon.svg").exists()
    assert not (ROOT / "LICENSE").exists()


def test_requirements_and_pyproject_agree():
    requirements = [
        line.strip()
        for line in _read("requirements.txt").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert requirements == ["google-genai==3.12.0", "playwright==1.66.1"]

    pyproject = tomllib.loads(_read("pyproject.toml"))
    assert pyproject["project"]["dependencies"] == requirements
    assert pyproject["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]
    assert "TurboSparx" in pyproject["tool"]["ruff"]["extend-exclude"]


def test_gitignore_blocks_secrets_and_runtime_state():
    lines = [line.strip() for line in _read(".gitignore").splitlines()]
    for entry in ("apikey.enc", "apikey.txt", "*.jsonl", ".env", "TurboSparx/runtime/"):
        assert entry in lines, entry


def test_run_bat_uses_requirements_and_checks_new_modules():
    run_bat = _read("TurboSparx/run.bat")
    assert "requirements.txt" in run_bat
    assert "TASK_KIND=pip-install-reqs" in run_bat
    assert "pip show playwright" in run_bat
    assert "pip show google-genai" in run_bat
    for module in ("launcher_ui.py", "hud_script.py", "maintenance_script.py", "pricing.py", "theme_data.py"):
        assert f"app\\{module}" in run_bat
        assert (TURBOSPARX / "app" / module).is_file()


def test_get_pip_is_commit_pinned_and_sha256_verified():
    download = _read("TurboSparx/launcher/download_file.ps1")
    assert "https://raw.githubusercontent.com/pypa/get-pip/3897b07008457fda1295d51757966f9190d612b1/public/get-pip.py" in download
    assert "5e94c07a6edd97b0253953e677990add4f01a9ae5a56ee3ff00fbfa17156985f" in download
    assert "bootstrap.pypa.io/get-pip.py" not in download
    assert "Get-Sha256Hex" in download
    assert "get-pip.py SHA-256 mismatch" in download


def test_run_task_handles_requirements_install():
    task = _read("TurboSparx/launcher/run_task.ps1")
    assert "pip-install-reqs" in task
    assert "requirements.txt" in task
    assert "'-r',$requirements" in task


def test_installer_manifest_lists_payload():
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    for item in (
        "requirements.txt",
        "run.bat",
        "app/turbosparx_bot.py",
        "app/launcher_ui.py",
        "app/hud_script.py",
        "app/maintenance_script.py",
        "app/pricing.py",
        "app/theme_data.py",
        "launcher/run_task.ps1",
        "launcher/download_file.ps1",
    ):
        assert item in manifest, item
    for entry in sorted((TURBOSPARX / "launcher").iterdir()):
        if entry.is_file():
            assert f"launcher/{entry.name}" in manifest, entry.name
    for entry in sorted((TURBOSPARX / "app").iterdir()):
        if entry.is_file() and entry.suffix == ".py":
            assert f"app/{entry.name}" in manifest, entry.name


def test_ci_and_release_workflows_cover_the_checks():
    ci = _read(".github/workflows/ci.yml")
    for needle in ("pytest", "ruff check scripts tests", "scripts/check_links.py --online", "Parser]::ParseFile"):
        assert needle in ci, needle

    release = _read(".github/workflows/release.yml")
    for needle in ("pytest", "requirements.txt", "Compress-Archive", "gh release create", "TurboSparx-"):
        assert needle in release, needle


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
    assert "<div class=\"sidebar-spacer\"></div>\n      <button id=\"btn-settings\"" in ui
    for required in (
        ".page-content { width:100%; max-width:none; margin:0; }",
        ".page-header {\n    max-width:none;",
        "html[data-theme] .page-content, html[data-theme] .page-header { width:100% !important; max-width:none !important; }",
        "html[data-theme] .settings-page { max-width:none !important; gap:0 !important; }",
        ".page-content,.page-header,.dashboard-page,.usage-page,.settings-page,.profiles-page { width:100% !important; max-width:none !important; }",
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
