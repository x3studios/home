"""Offline feature tests for the v1.5.3 UI changes."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_v153_release_metadata_and_changelog():
    text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.APP_VERSION == "1.5.3"
    assert text.count('APP_VERSION = "1.5.3"') == 1
    assert '"1.5.3": [' in text
    start = text.index('"1.5.3": [')
    end = text.index('"1.5.2": [', start)
    notes = text[start:end].lower()
    for phrase in (
        "top-left",
        "browser window",
        "normal border",
        "browser controls",
        "zoom saved",
        "website header",
        "scheduled runs",
        "same day and time",
        "ignores duplicates",
        "cleaned up",
        "v1.5.3",
    ):
        assert phrase in notes, phrase
    assert 'version = "1.5.3"' in _read("pyproject.toml")
    assert "TurboSparx [v1.5.3] - Quick Start" in _read("TurboSparx/README.txt")
    assert "TurboSparx [v1.5.3] - Windows package" in _read("TurboSparx/launcher/README.txt")
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.5.3] installer package" in manifest
    assert "v1.5.3 RELEASE DETAILS" in manifest
    assert "v1.5.2 RELEASE DETAILS" in manifest
    assert "v1.5.1 RELEASE DETAILS" in manifest
    assert "TurboSparx-Setup/1.5.3" in _read("TurboSparx/launcher/download_icons.ps1")

    history = bot.changelog_history()
    assert history[0]["version"] == "1.5.3"
    assert history[0]["title"] == "What's new in TurboSparx v1.5.3"
    assert [item["version"] for item in history[:4]] == ["1.5.3", "1.5.2", "1.5.1", "1.5.0"]


def test_v153_brand_window_handlers_and_schedule_duplicate_ui():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        "const HOME_PAGE_URL = 'https://x3studios.github.io/home';",
        "function openHomeWindow(event)",
        "Math.max(640, Number(window.screen && window.screen.availWidth) || 1024)",
        "Math.max(480, Number(window.screen && window.screen.availHeight) || 768)",
        "'resizable=yes,scrollbars=yes,menubar=yes,toolbar=yes,location=yes,status=yes'",
        "window.open(HOME_PAGE_URL, '_blank', features)",
        "brandHomeLink.addEventListener('click', openHomeWindow);",
        "function normaliseScheduleTimeText(value)",
        "function scheduleSlotConflict(candidate, ignoreIndex)",
        "That day and time is already scheduled:",
        "Each day and time can only be scheduled once.",
        "Cannot restore: ",
    ):
        assert needle in ui, needle

    index = _read("index.html")
    for needle in (
        '<a class="brand" href="https://x3studios.github.io/home" target="_blank" rel="noopener noreferrer" aria-label="TurboSparx home">',
        'const SITE_HOME_URL = "https://x3studios.github.io/home";',
        'const brandLink = document.querySelector("a.brand");',
        "window.screen.availWidth",
        "window.screen.availHeight",
        '"resizable=yes,scrollbars=yes,menubar=yes,toolbar=yes,location=yes,status=yes"',
        'brandLink.addEventListener("click"',
    ):
        assert needle in index, needle

    feature_lines = [line for line in index.splitlines() if "scrollbars=yes" in line]
    features = "\n".join(feature_lines)
    assert "fullscreen" not in features
    assert "zoom" not in features
    assert "popup" not in features


def test_v153_index_script_parses_with_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the website script syntax check")
    index = _read("index.html")
    scripts = []
    cursor = 0
    while True:
        start = index.find("<script>", cursor)
        if start < 0:
            break
        end = index.find("</script>", start)
        assert end > start
        scripts.append(index[start + len("<script>"):end])
        cursor = end + len("</script>")
    assert scripts
    with tempfile.TemporaryDirectory(prefix="ts_v153_index_") as tmp:
        for number, script in enumerate(scripts):
            path = Path(tmp) / f"script_{number}.js"
            path.write_text(script, encoding="utf-8")
            completed = subprocess.run(
                [node, "--check", str(path)],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            assert completed.returncode == 0, completed.stdout + completed.stderr


def test_normalise_schedules_rejects_duplicate_days_and_times():
    schedules = bot.normalise_schedules([
        {"id": "mon-wed", "days": [3, 1, 1], "time": "7:05", "enabled": True},
        {"id": "mon-dup", "days": [1], "time": "07:05", "enabled": True},
        {"id": "wed-fri", "days": [5, 3], "time": "7:05", "enabled": True},
        {"id": "mon-later", "days": [1], "time": "8:00", "enabled": True},
        {"id": "tue-same", "days": [2], "time": "07:05", "enabled": True},
        {"id": "sun-evening", "days": [0], "time": "18:00", "enabled": False},
        {"id": "sun-dup", "days": [0], "time": "18:00", "enabled": True},
    ])
    assert schedules == [
        {"id": "mon-wed", "days": [1, 3], "time": "07:05", "queue": True, "enabled": True},
        {"id": "mon-later", "days": [1], "time": "08:00", "queue": True, "enabled": True},
        {"id": "tue-same", "days": [2], "time": "07:05", "queue": True, "enabled": True},
        {"id": "sun-evening", "days": [0], "time": "18:00", "queue": True, "enabled": False},
    ]
    assert bot.normalise_schedules("not a list") == []
