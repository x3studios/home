"""Offline feature tests for the v1.5.1 UI changes."""

from __future__ import annotations

from pathlib import Path

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_v151_release_metadata_and_changelog():
    text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.APP_VERSION == "1.7.1"
    assert text.count('APP_VERSION = "1.7.1"') == 1
    assert '"1.5.1": [' in text
    start = text.index('"1.5.1": [')
    end = text.index('"1.5.0": [', start)
    notes = text[start:end].lower()
    for phrase in ("changelog", "yellow", "homework picker", "session credits label", "v1.5.1"):
        assert phrase in notes, phrase
    assert 'version = "1.7.1"' in _read("pyproject.toml")
    assert "TurboSparx [v1.7.1] - Quick Start" in _read("TurboSparx/README.txt")
    assert "TurboSparx [v1.7.1] - Windows package" in _read("TurboSparx/launcher/README.txt")
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.7.1] installer package" in manifest
    assert "v1.5.3 RELEASE DETAILS" in manifest
    assert "v1.5.2 RELEASE DETAILS" in manifest
    assert "v1.5.1 RELEASE DETAILS" in manifest
    assert "v1.5.0 RELEASE DETAILS" in manifest
    assert "TurboSparx-Setup/1.7.1" in _read("TurboSparx/launcher/download_icons.ps1")


def test_v151_changelog_history_is_newest_first_and_includes_old_versions():
    history = bot.changelog_history()
    assert history[0]["version"] == "1.7.1"
    assert history[0]["title"] == "What's new in TurboSparx v1.7.1"
    versions = [item["version"] for item in history]
    assert versions[:5] == ["1.7.1", "1.7.0", "1.6.3", "1.6.2", "1.6.1"]
    assert len(versions) == len(set(versions))
    assert len(versions) > 20
    assert bot._changelog_version_key("1.7.1") > bot._changelog_version_key("1.5.4")
    assert bot._changelog_version_key("1.5.4") > bot._changelog_version_key("1.5.3")
    assert bot._changelog_version_key("1.5.3") > bot._changelog_version_key("1.5.2")
    assert bot._changelog_version_key("1.5.2") > bot._changelog_version_key("1.5.1")
    assert bot._changelog_version_key("1.5.1") > bot._changelog_version_key("1.5.0")
    assert bot._changelog_version_key("1.5.0") > bot._changelog_version_key("1.4.7")
    entry = next(item for item in history if item["version"] == "1.5.0")
    assert any("check-again" in note.lower() for note in entry["notes"])
    assert all(item["notes"] for item in history)


def test_v151_ui_controls_for_changelog_progress_red_status_and_removed_label():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        'id="btn-open-changelog"',
        'id="update-version-chip"',
        'class="sec-badge update-version-chip"',
        'id="changelog-version-select"',
        "function renderChangelogVersionOptions(activeVersion)",
        "function openChangelogFromSettings(version)",
        "openChangelogFromSettings(state.version)",
        "changelog-version-select",
        "changelogHistoryList()",
        "html[data-theme] #homework-picker-status.err { color:#f87171 !important; }",
        "setHomeworkPickerStatus('Unsaved changes. Click Save homework picker.', true);",
        "progressPhase === 'downloading'",
        "chip.className = 'sec-badge update-version-chip is-progress';",
        "html[data-theme] .update-version-chip.is-progress",
        "state.changelogHistory = Array.isArray(data.changelog_history)",
    ):
        assert needle in ui, needle
    assert "changelog-version-btn" not in ui
    assert 'id="changelog-versions"' not in ui
    assert 'id="top-credits-pill"' not in ui
    assert "top-credits-text" not in ui
    header = ui[ui.index('<header class="page-header">'):ui.index('<div class="page-content">')]
    assert "this session" not in header
