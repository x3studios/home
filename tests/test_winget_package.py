"""Tests for the winget portable launcher and manifest templates."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WINGET_DIR = ROOT / "packaging" / "winget"


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_winget_manifest_templates_are_portable_exe_with_current_schema():
    version = _read("packaging/winget/x3studios.TurboSparx.yaml")
    installer = _read("packaging/winget/x3studios.TurboSparx.installer.yaml")
    locale = _read("packaging/winget/x3studios.TurboSparx.locale.en-GB.yaml")

    for name, content in (
        ("version", version),
        ("installer", installer),
        ("defaultLocale", locale),
    ):
        assert content.startswith("# yaml-language-server: $schema=https://aka.ms/winget-manifest.")
        assert "ManifestVersion: 1.28.0" in content
        assert f"winget-manifest.{name}.1.28.0.schema.json" in content
        assert "PackageVersion: __VERSION__" in content

    assert "InstallerType: portable" in installer
    assert "UpgradeBehavior: install" in installer
    assert "Commands:\n  - turbosparx" in installer
    assert "InstallerUrl: https://github.com/x3studios/home/releases/download/__TAG__/TurboSparx-__TAG__.exe" in installer
    assert "InstallerSha256: __EXE_SHA256__" in installer
    assert "InstallerType: zip" not in installer
    assert "NestedInstaller" not in installer
    assert "run.bat" not in installer
    assert "__SHA256__" not in installer

    for placeholder in ("__VERSION__", "__TAG__", "__EXE_SHA256__"):
        assert placeholder in installer


def test_winget_launcher_source_and_build_script():
    main = _read("packaging/winget/launcher/main.go")
    for needle in (
        "//go:embed payload.zip",
        "archive/zip",
        "winget_launcher_version.txt",
        "run.bat",
        "app/turbosparx_bot.py",
        "launcher/run_hidden.vbs",
        "LOCALAPPDATA",
        "turbosparx_launcher_error.log",
        "unsafe path in embedded payload",
        "--self-test",
    ):
        assert needle in main, needle

    windows = _read("packaging/winget/launcher/platform_windows.go")
    assert "//go:build windows" in windows
    assert "HideWindow: true" in windows
    assert "createNoWindow" in windows
    assert "cmd.exe" in windows
    assert '"/d", "/c", "call", runBat' in windows

    other = _read("packaging/winget/launcher/platform_other.go")
    assert "//go:build !windows" in other

    script = _read("scripts/build_winget_launcher.py")
    for needle in (
        "payload.zip",
        "go.mod",
        "GOOS",
        "windows",
        "amd64",
        "windowsgui",
        "main.launcherVersion",
        "-trimpath",
        "-buildvcs=false",
    ):
        assert needle in script, needle


def test_winget_release_and_backfill_workflows_build_and_publish_exe():
    release = _read(".github/workflows/release.yml")
    for needle in (
        "actions/setup-go@v5",
        "scripts/build_winget_launcher.py",
        "EXE_PATH",
        "TurboSparx-$tag.exe",
        "ExeSha256",
        "ZipSha256",
    ):
        assert needle in release, needle

    backfill = _read(".github/workflows/winget-release.yml")
    for needle in (
        "windows-latest",
        "actions/setup-go@v5",
        "gh release download",
        "scripts/build_winget_launcher.py",
        "TurboSparx-$tag.exe",
        "ExeSha256",
        "ZipSha256",
        "gh release upload",
        "GH_TOKEN: ${{ github.token }}",
    ):
        assert needle in backfill, needle

    manifests = _read("scripts/build_manifests.ps1")
    for needle in (
        "$ZipSha256",
        "$ExeSha256",
        "__EXE_SHA256__",
        "__SHA256__",
        "packaging/winget",
        "packaging/scoop/turbosparx.json",
    ):
        assert needle in manifests, needle


def test_winget_templates_contain_no_leftover_placeholders_after_rendering():
    templates = sorted(WINGET_DIR.glob("*.yaml"))
    assert len(templates) == 3
    for template in templates:
        text = template.read_text(encoding="utf-8")
        rendered = (
            text.replace("__VERSION__", "1.5.1")
            .replace("__TAG__", "v1.5.1")
            .replace("__EXE_SHA256__", "a" * 64)
            .replace("__SHA256__", "b" * 64)
        )
        assert "__" not in rendered, template.name
        assert "1.5.1" in rendered
