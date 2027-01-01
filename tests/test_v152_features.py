"""Offline feature tests for the v1.5.2 UI changes."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_v152_release_metadata_and_changelog():
    text = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.APP_VERSION == "1.7.0"
    assert text.count('APP_VERSION = "1.7.0"') == 1
    assert '"1.5.2": [' in text
    start = text.index('"1.5.2": [')
    end = text.index('"1.5.1": [', start)
    notes = text[start:end].lower()
    for phrase in (
        "gradient",
        "scrollbar",
        "changelog",
        "dropdown",
        "homework picker",
        "green",
        "x3studios.github.io/home",
        "v1.5.2",
    ):
        assert phrase in notes, phrase
    assert 'version = "1.7.0"' in _read("pyproject.toml")
    assert "TurboSparx [v1.7.0] - Quick Start" in _read("TurboSparx/README.txt")
    assert "TurboSparx [v1.7.0] - Windows package" in _read("TurboSparx/launcher/README.txt")
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.7.0] installer package" in manifest
    assert "v1.7.0 RELEASE DETAILS" in manifest
    assert "v1.5.3 RELEASE DETAILS" in manifest
    assert "v1.5.2 RELEASE DETAILS" in manifest
    assert "v1.5.1 RELEASE DETAILS" in manifest
    assert "TurboSparx-Setup/1.7.0" in _read("TurboSparx/launcher/download_icons.ps1")

    history = bot.changelog_history()
    assert history[0]["version"] == "1.7.0"
    assert history[0]["title"] == "What's new in TurboSparx v1.7.0"
    assert [item["version"] for item in history[:5]] == ["1.7.0", "1.6.3", "1.6.2", "1.6.1", "1.6.0"]


def test_v152_ui_gradient_changelog_picker_homework_and_brand_links():
    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        "right:calc(var(--model-list-scrollbar, 0px) + 4px);",
        "wrap.style.setProperty('--model-list-scrollbar', scrollbarWidth + 'px');",
        'id="changelog-version-select"',
        "function renderChangelogVersionOptions(activeVersion)",
        "renderChangelogVersionOptions(version);",
        "changelogEntryFor(changelogVersionSelect.value)",
        "state.taskPickerSaved = taskPickerSnapshot(state.taskPicker);",
        "function homeworkPickerHasUnsavedChanges()",
        "function refreshHomeworkPickerDirtyStatus()",
        "setHomeworkPickerStatus('Homework picker saved', 'ok');",
        "html[data-theme] #homework-picker-status.ok { color:#6bd586 !important; }",
        "html[data-theme] .toast.ok { color:#6bd586 !important; }",
        '<a class="sidebar-brand" href="https://x3studios.github.io/home/" target="_blank" rel="noopener noreferrer" aria-label="Open the TurboSparx home page">',
    ):
        assert needle in ui, needle
    assert "renderChangelogVersionButtons" not in ui
    assert "changelog-version-btn" not in ui
    assert 'id="changelog-versions"' not in ui

    index = _read("index.html")
    assert '<a class="brand" href="https://x3studios.github.io/home/" target="_blank" rel="noopener noreferrer" aria-label="TurboSparx home">' in index
    assert "<span>Turbo Sparx</span>\n      </a>" in index
    assert '<div class="brand">' not in index
    brand_css = index[index.index("    .brand {"):index.index("    .brand-mark {")]
    assert "text-decoration: none;" in brand_css
    assert ".brand:focus-visible" in brand_css


def test_v152_ui_script_parses_with_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the launcher UI script syntax check")
    ui = _read("TurboSparx/app/launcher_ui.py")
    scripts = []
    cursor = 0
    while True:
        start = ui.find("<script>", cursor)
        if start < 0:
            break
        end = ui.find("</script>", start)
        assert end > start
        scripts.append(ui[start + len("<script>"):end])
        cursor = end + len("</script>")
    assert scripts
    with tempfile.TemporaryDirectory(prefix="ts_v152_script_") as tmp:
        for index, script in enumerate(scripts):
            path = Path(tmp) / f"script_{index}.js"
            path.write_text(script, encoding="utf-8")
            completed = subprocess.run(
                [node, "--check", str(path)],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            assert completed.returncode == 0, completed.stdout + completed.stderr


def test_v152_homework_picker_dirty_state_and_changelog_options_in_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the offline homework picker simulation")
    ui = _read("TurboSparx/app/launcher_ui.py")
    homework_start = ui.index("  function normaliseTaskPickerClient(raw) {")
    homework_end = ui.index("  function renderHomeworkPicker() {", homework_start)
    changelog_start = ui.index("  function changelogHistoryList() {")
    changelog_end = ui.index("  function renderChangelogEntry(entry, previous) {", changelog_start)
    runner = """
const fs = require('fs');
const vm = require('vm');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const results = {};

const statusEl = { textContent: '', className: 'toast' };
const nodes = { 'homework-picker-status': statusEl };
const homeworkSandbox = {
  document: { getElementById: id => nodes[id] || null },
  state: JSON.parse(JSON.stringify(payload.state)),
};
vm.createContext(homeworkSandbox);
vm.runInContext(payload.homeworkSource + `
  const snapStatus = () => ({
    text: document.getElementById('homework-picker-status').textContent,
    cls: document.getElementById('homework-picker-status').className
  });
  const out = {};
  state.taskPicker[1].enabled = false;
  refreshHomeworkPickerDirtyStatus();
  out.changed = snapStatus();
  state.taskPicker[1].enabled = true;
  refreshHomeworkPickerDirtyStatus();
  out.reverted = snapStatus();
  const moved = state.taskPicker.splice(3, 1)[0];
  state.taskPicker.splice(2, 0, moved);
  refreshHomeworkPickerDirtyStatus();
  out.reordered = snapStatus();
  const back = state.taskPicker.splice(2, 1)[0];
  state.taskPicker.splice(3, 0, back);
  refreshHomeworkPickerDirtyStatus();
  out.reorderReverted = snapStatus();
  setHomeworkPickerStatus('Homework picker saved', 'ok');
  out.saved = snapStatus();
  out.snapshot = taskPickerSnapshot(state.taskPicker);
  globalThis.__homeworkOut = out;
`, homeworkSandbox);
results.homework = homeworkSandbox.__homeworkOut;

const select = { options: [], _html: '', _value: '' };
Object.defineProperty(select, 'innerHTML', {
  set(value) { this.options = []; this._html = value; },
  get() { return this._html; }
});
Object.defineProperty(select, 'value', {
  set(value) { this._value = value; },
  get() { return this._value; }
});
select.appendChild = function (option) {
  this.options.push(option);
  if (option.selected) this._value = option.value;
};
const selectNodes = { 'changelog-version-select': select };
const changelogSandbox = {
  document: {
    getElementById: id => selectNodes[id] || null,
    createElement: tag => ({ tag, value: '', textContent: '', selected: false }),
  },
  state: { version: payload.currentVersion, changelogHistory: payload.history },
};
vm.createContext(changelogSandbox);
vm.runInContext(payload.changelogSource + `
  renderChangelogVersionOptions('1.5.0');
  globalThis.__first = {
    value: document.getElementById('changelog-version-select').value,
    labels: document.getElementById('changelog-version-select').options.map(option => option.textContent),
    values: document.getElementById('changelog-version-select').options.map(option => option.value)
  };
  renderChangelogVersionOptions('1.5.9');
  globalThis.__fallback = {
    value: document.getElementById('changelog-version-select').value,
    labels: document.getElementById('changelog-version-select').options.map(option => option.textContent),
    values: document.getElementById('changelog-version-select').options.map(option => option.value)
  };
`, changelogSandbox);
results.changelog = {
  first: changelogSandbox.__first,
  fallback: changelogSandbox.__fallback,
};
fs.writeFileSync(process.argv[3], JSON.stringify(results));
"""
    history = bot.changelog_history()[:5]
    state = {
        "taskPicker": [
            {"id": "homework", "label": "Homework", "enabled": True},
            {"id": "revision", "label": "Revision", "enabled": True},
            {"id": "times_tables", "label": "Times tables", "enabled": True},
            {"id": "flashcards", "label": "Flashcards", "enabled": True},
        ]
    }
    state["taskPickerSaved"] = json.loads(json.dumps(state["taskPicker"]))
    payload = {
        "homeworkSource": ui[homework_start:homework_end],
        "changelogSource": ui[changelog_start:changelog_end],
        "state": state,
        "history": history,
        "currentVersion": bot.APP_VERSION,
    }
    with tempfile.TemporaryDirectory(prefix="ts_v152_ui_") as tmp:
        tmpdir = Path(tmp)
        runner_path = tmpdir / "runner.js"
        payload_path = tmpdir / "payload.json"
        out_path = tmpdir / "out.json"
        runner_path.write_text(runner, encoding="utf-8")
        payload_path.write_text(json.dumps(payload), encoding="utf-8")
        completed = subprocess.run(
            [node, str(runner_path), str(payload_path), str(out_path)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        results = json.loads(out_path.read_text(encoding="utf-8"))

    homework = results["homework"]
    assert "Unsaved changes" in homework["changed"]["text"]
    assert homework["changed"]["cls"] == "toast err"
    assert homework["reverted"] == {"text": "", "cls": "toast"}
    assert "Unsaved changes" in homework["reordered"]["text"]
    assert homework["reordered"]["cls"] == "toast err"
    assert homework["reorderReverted"] == {"text": "", "cls": "toast"}
    assert homework["saved"] == {"text": "Homework picker saved", "cls": "toast ok"}
    assert homework["snapshot"] == state["taskPickerSaved"]

    changelog = results["changelog"]
    assert changelog["first"]["value"] == "1.5.0"
    assert changelog["first"]["values"] == ["1.7.0", "1.6.3", "1.6.2", "1.6.1", "1.6.0", "1.5.0"]
    assert changelog["first"]["labels"] == ["v1.7.0 (current)", "v1.6.3", "v1.6.2", "v1.6.1", "v1.6.0", "v1.5.0"]
    assert changelog["fallback"]["value"] == "1.5.9"
    assert changelog["fallback"]["labels"][-1] == "v1.5.9"
