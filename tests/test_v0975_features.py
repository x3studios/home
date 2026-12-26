"""Feature tests for v0.9.7.5.

These tests are fully offline: they never launch a browser, call an AI
provider, touch a real Sparx session, invoke ``schtasks``, create real
shortcuts, or show real Windows notifications. Update-worker tests inject
fake probe/apply/restart hooks and never invoke the real install helper.
"""

from __future__ import annotations

import asyncio
import datetime
import json
import re
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _ui() -> str:
    return _read("TurboSparx/app/launcher_ui.py")


class _FakeStopEvent:
    def __init__(self, waits_until_stop=None):
        self.waits_until_stop = waits_until_stop
        self.set_flag = False
        self.wait_calls = []

    def is_set(self):
        return self.set_flag

    def set(self):
        self.set_flag = True

    def wait(self, timeout=None):
        self.wait_calls.append(timeout)
        if self.waits_until_stop is not None and len(self.wait_calls) >= self.waits_until_stop:
            self.set_flag = True
        return self.set_flag


def _release(version="0.10.0"):
    return {
        "version": version,
        "tag": "v" + version,
        "asset_name": f"TurboSparx-v{version}.zip",
        "asset_url": (
            f"https://github.com/x3studios/home/releases/download/v{version}/"
            f"TurboSparx-v{version}.zip"
        ),
    }


# ── UI static pins ────────────────────────────────────────────────────────────


def test_schedule_cards_editor_and_day_chips_use_sharp_usage_style_panel():
    ui = _ui()
    for required in (
        ".schedule-panel { display:flex; flex-direction:column; gap:14px; padding:16px; border:1px solid var(--card-border); border-radius:0;",
        ".schedule-row { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; padding:11px 12px; border:1px solid var(--card-border); border-radius:0;",
        ".schedule-editor { display:flex; flex-direction:column; gap:12px; padding:12px; border:1px solid var(--card-border); border-radius:0;",
        ".schedule-day-chip { display:inline-flex; align-items:center; gap:6px; min-height:34px; padding:5px 10px; border:1px solid var(--card-border); border-radius:0;",
        "html[data-theme] .schedule-panel { background:#0f0f0f !important; border:1px solid #2a2a2a !important; border-radius:0 !important; padding:18px !important;",
        "html[data-theme] .schedule-row { background:#141414 !important; border-color:#2a2a2a !important; }",
        "html[data-theme] .schedule-editor { background:#0a0a0a !important; border:1px solid #2a2a2a !important; border-radius:0 !important; }",
        "html[data-theme] .schedule-day-chip { border-color:#363636 !important; background:#0f0f0f !important; color:#e8e8e8 !important;",
    ):
        assert required in ui, required
    for selector in (".schedule-panel {", ".schedule-row {", ".schedule-editor {", ".schedule-day-chip {"):
        start = ui.index(selector)
        block = ui[start:ui.index("}", start) + 1]
        assert "border-radius:0;" in block, selector
    # The older darker boxed schedule look is gone in favour of the Usage-style panel.
    assert "html[data-theme] .schedule-row, html[data-theme] .schedule-editor { background:#101010 !important;" not in ui
    assert "html[data-theme] .schedule-day-chip { border-color:#2a2a2a !important; color:#e8e8e8 !important; }" not in ui


def test_schedule_panel_markup_keeps_saved_queue_hidden_and_compatible():
    ui = _ui()
    for required in (
        '<div class="schedule-panel">',
        '<div class="schedule-panel-title">Saved scheduled runs</div>',
        '<div id="schedule-count" class="schedule-panel-sub">No scheduled runs saved yet.</div>',
        '<div id="schedule-list" class="schedule-list"><div class="schedule-empty">No scheduled runs yet. Choose days and a time below, then add one.</div></div>',
        '<div class="schedule-editor-title">Add a scheduled run</div>',
        '<div class="schedule-editor-sub">Each scheduled run always works through your saved queue in order.</div>',
        '<div class="schedule-days" role="group" aria-label="Days of the week">',
        '<label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="1" /> Mon</label>',
        '<label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="0" /> Sun</label>',
        '<input id="schedule-time" type="hidden" value="18:00" />',
        '<button id="schedule-time-display" class="input schedule-time-display" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="schedule-time-panel" aria-labelledby="schedule-time-label schedule-time-display-value">',
        '<div id="schedule-time-panel" class="schedule-time-panel" role="dialog" aria-modal="false" aria-label="Choose a scheduled run time" hidden>',
        '<div class="schedule-time-presets" role="group" aria-label="Common times">',
        '<button type="button" class="schedule-time-preset" data-schedule-preset="06:00">06:00</button>',
        '<div id="schedule-time-hours" class="schedule-time-options" role="group" aria-label="Hour"></div>',
        '<div id="schedule-time-minutes" class="schedule-time-options" role="group" aria-label="Minute"></div>',
        '<button id="schedule-time-done" class="btn-pill btn-soft" type="button">Done</button>',
        '<div id="schedule-time-summary" class="schedule-time-summary">Pick at least one day to add a scheduled run.</div>',
        '<button id="btn-add-schedule" class="btn-pill btn-soft" type="button">Add scheduled run</button>',
        '<input id="schedule-queue" type="checkbox" checked hidden />',
        '<div id="schedule-status" class="hint-small" role="status"></div>',
        '<div class="schedule-panel-foot">',
        '<div class="schedule-foot-note">Uses Windows Task Scheduler for every enabled run.</div>',
        '<button id="btn-save-schedules" class="btn-pill btn-dark" type="button">Save schedules</button>',
    ):
        assert required in ui, required
    assert '<input id="schedule-time" class="input" type="time" value="18:00" />' not in ui
    for removed in (
        "Only this session",
        "Save this session only",
        "queue-amazon-mode",
        "Queue only this session",
        "Session only",
    ):
        assert removed not in ui, removed


def test_checkboxes_and_time_input_are_dark_monochrome_and_square():
    ui = _ui()
    for required in (
        'html[data-theme] input[type="checkbox"], html[data-theme] input[type="radio"] {',
        "appearance:none !important; -webkit-appearance:none !important;",
        "width:18px !important; height:18px !important; min-width:18px !important; flex:0 0 18px !important;",
        "margin:0 !important; padding:0 !important; border:1px solid #5a5a5a !important; border-radius:0 !important;",
        "background:#0f0f0f !important; box-shadow:none !important; outline:none !important;",
        "display:inline-grid !important; place-content:center !important; vertical-align:middle !important;",
        "html[data-theme] input[type=\"checkbox\"]:hover, html[data-theme] input[type=\"radio\"]:hover { border-color:#f5f5f5 !important; background:#1a1a1a !important; }",
        "html[data-theme] input[type=\"checkbox\"]:checked {",
        "background-color:#f2f2f2 !important; border-color:#f2f2f2 !important;",
        "html[data-theme] input[type=\"radio\"]:checked {",
        "html[data-theme] input[type=\"checkbox\"]:focus-visible, html[data-theme] input[type=\"radio\"]:focus-visible {",
        "html[data-theme] input[type=\"checkbox\"][hidden], html[data-theme] input[type=\"radio\"][hidden] { display:none !important; }",
        "html[data-theme] input[type=\"time\"] {",
        "color-scheme:dark !important; background:#0f0f0f !important; color:#f5f5f5 !important;",
        "border:1px solid #363636 !important; border-radius:0 !important; font-family:var(--mono) !important;",
        "html[data-theme] input[type=\"time\"]::-webkit-calendar-picker-indicator { filter:invert(1) brightness(1.05) !important; opacity:.85 !important; cursor:pointer !important; }",
        "html[data-theme] input[type=\"time\"]::-webkit-datetime-edit,",
        "html[data-theme] input[type=\"time\"]::-webkit-datetime-edit-fields-wrapper { color:#f5f5f5 !important; }",
    ):
        assert required in ui, required
    # Checkbox/radio and time rules must precede the legacy native light fallbacks.
    assert ui.index('html[data-theme] input[type="checkbox"], html[data-theme] input[type="radio"] {') < ui.index(".schedule-panel {")


def test_hotkey_buttons_record_full_combos_including_shift_and_modifiers():
    ui = _ui()
    for required in (
        '<button id="f-hotkey-pause" class="input hotkey-record" type="button" aria-label="Record Pause / Resume hotkey">alt+h</button>',
        '<button id="f-hotkey-skip" class="input hotkey-record" type="button" aria-label="Record Skip Question hotkey">alt+s</button>',
        '<button id="f-hotkey-stop" class="input hotkey-record" type="button" aria-label="Record Stop after current hotkey">ctrl+o</button>',
        '<button id="f-hotkey-screenshot" class="input hotkey-record" type="button" aria-label="Record Recapture Screenshot hotkey">alt+r</button>',
        ".hotkey-record { display:flex; align-items:center; justify-content:flex-start; width:100%; min-height:42px; text-align:left; cursor:pointer;",
        "html[data-theme] .hotkey-record { background:#0f0f0f !important; color:#f5f5f5 !important; border-color:#363636 !important;",
    ):
        assert required in ui, required
    assert '<input id="f-hotkey-' not in ui

    for required in (
        "const HOTKEY_MODIFIER_KEYS = new Set(['Control', 'Alt', 'Shift', 'Meta', 'OS']);",
        "function hotkeyComboFromEvent(e) {",
        "if (HOTKEY_MODIFIER_KEYS.has(raw) || raw === 'Escape' || raw === 'Dead' || raw === 'Unidentified') return '';",
        "if (/^[a-z0-9]$/i.test(raw)) key = raw.toLowerCase();",
        "else if (/^F(?:[1-9]|1[0-2])$/i.test(raw)) key = raw.toLowerCase();",
        "const match = /^(?:Key([A-Z])|Digit([0-9]))$/.exec(String(e.code || ''));",
        "if (e.ctrlKey) parts.push('ctrl');",
        "if (e.altKey) parts.push('alt');",
        "if (e.shiftKey) parts.push('shift');",
        "if (e.metaKey) parts.push('windows');",
        "parts.push(key);",
        "return parts.join('+');",
        "function startHotkeyRecording(el) {",
        "el.addEventListener('click', () => startHotkeyRecording(el));",
        "el.textContent = 'Press a hotkey (Esc cancels)';",
        "el.classList.add('is-recording');",
        "el.setAttribute('aria-pressed', 'true');",
        "if (HOTKEY_MODIFIER_KEYS.has(e.key)) {",
        "// Ignore pure modifier presses so Shift+S records the whole combo, never just Shift.",
        "const held = [];",
        "if (e.ctrlKey) held.push('Ctrl');",
        "if (e.altKey) held.push('Alt');",
        "if (e.shiftKey) held.push('Shift');",
        "if (e.metaKey) held.push('Windows');",
        "el.textContent = held.length ? (held.join('+') + '+...') : 'Press a hotkey (Esc cancels)';",
        "if (e.key === 'Escape') {",
        "stopHotkeyRecording(true);",
        "el.addEventListener('blur', () => {",
        "if (recordingHotkey === el) stopHotkeyRecording(true);",
        "el.value = combo;",
        "el.textContent = combo;",
        "recordingHotkey = null;",
        "el.classList.remove('is-recording');",
        "el.title = 'Click, then press a hotkey such as Shift+S. Escape cancels.';",
        "el.value = value;",
        "el.textContent = value;",
    ):
        assert required in ui, required

    handler_start = ui.index("el.addEventListener('keydown', (e) => {")
    handler_end = ui.index("el.addEventListener('blur'", handler_start)
    handler = ui[handler_start:handler_end]
    # Pure modifier keydowns return early; they must never be recorded as a
    # finished combo before the real key (e.g. S in Shift+S) arrives.
    modifier_branch = handler.index("if (HOTKEY_MODIFIER_KEYS.has(e.key)) {")
    combo_call = handler.index("const combo = hotkeyComboFromEvent(e);")
    assert modifier_branch < combo_call
    assert "return;" in handler[modifier_branch:combo_call]

    # The browser-combo format matches the backend validator and the HUD matcher.
    assert bot.normalise_hotkeys({"skip": "Shift+S"})["skip"] == "shift+s"
    assert bot.normalise_hotkeys({"stop": "CTRL+SHIFT+O"})["stop"] == "ctrl+shift+o"
    assert bot.normalise_hotkeys({"pause": "windows+shift+p"})["pause"] == "windows+shift+p"
    hud = _read("TurboSparx/app/hud_script.py")
    assert "function comboMatches(e, combo) {" in hud
    assert "if (mods.includes('shift') !== Boolean(e.shiftKey)) return false;" in hud
    assert "String(e.key || '').toLowerCase() === key" in hud


def test_key_storage_badge_is_green_when_encrypted_locally():
    ui = _ui()
    for required in (
        ".sec-badge.is-encrypted { background:#e6f6ec; color:#166534; }",
        ".sec-badge { font-size:9px !important; line-height:13px !important; }",
        "font-size:9px !important; line-height:12px !important;",
        "html[data-theme] .sec-badge.is-encrypted {",
        "background:#0f2418 !important; color:#4ade80 !important; border-color:#1f5133 !important;",
        "function refreshApiKeyBadge() {",
        "const badge = document.getElementById('key-storage-badge');",
        "if (badge) {",
        "badge.innerText = hasKey ? 'Encrypted locally' : 'Not configured';",
        "badge.classList.toggle('is-encrypted', hasKey);",
        'id="key-storage-badge" class="sec-badge"',
        'for="f-apikey">API key <span id="key-storage-badge" class="sec-badge">',
    ):
        assert required in ui, required
    assert "badge.classList.add('is-encrypted')" not in ui
    assert "Stored securely" not in ui


def test_update_settings_copy_and_setup_wizard_auto_update_choice():
    ui = _ui()
    for required in (
        "Checks GitHub for the latest stable release only. Drafts and pre-releases are ignored, and the ZIP is validated and staged before it can install. With Automatic updates on, a new release found when TurboSparx opens is downloaded and staged automatically in the background; TurboSparx never closes or restarts on its own. Click the yellow update prompt to download it (or, once staged, to restart and install). With it off, TurboSparx only reports that an update is available so you can download and install it manually.",
        "Install new stable releases automatically when TurboSparx opens. Turn off to only be notified and update manually from Settings.",
        '<label class="update-toggle-row setup-auto-update-row" for="setup-auto-update">',
        '<span class="model-note">Install new stable releases automatically when TurboSparx opens. Turn off to only be notified and update manually from Settings.</span>',
        '<input id="setup-auto-update" type="checkbox" checked />',
        "html[data-theme] .setup-auto-update-row { max-width:none !important; }",
        "autoUpdate: true,",
        "setupState.autoUpdate = state.autoUpdate !== false;",
        "const autoOn = setupState.autoUpdate !== false;",
        "const autoInput = document.getElementById('setup-auto-update');",
        "if (autoInput) autoInput.checked = autoOn;",
        "'<div class=\"setup-summary-row\"><div class=\"setup-summary-k\">Auto update</div><div class=\"setup-summary-v\">' + (autoOn ? 'On' : 'Off') + '<small>' + (autoOn ? 'Downloads and stages new stable releases when TurboSparx opens' : 'Only reports available updates so you can install them manually') + '</small></div></div>';",
        "const setupAutoUpdateInput = document.getElementById('setup-auto-update');",
        "if (setupAutoUpdateInput) setupAutoUpdateInput.addEventListener('change', (e) => {",
        "setupState.autoUpdate = Boolean(e.target.checked);",
        "const autoUpdate = setupState.autoUpdate !== false;",
        "body: JSON.stringify({ preferred_browser: preferred, auto_update: autoUpdate })",
        "state.autoUpdate = settingsData.auto_update !== false;",
    ):
        assert required in ui, required
    for removed in (
        "Updates never restart TurboSparx on their own.",
        "You choose when to restart and install.",
        "Check in the background at startup and stage the latest stable release.",
        "Installs new stable releases and restarts when TurboSparx opens",
    ):
        assert removed not in ui, removed


def test_history_page_groups_queue_runs_and_exports_per_session_txt():
    ui = _ui()
    for required in (
        '<div id="activity-modal-detail" class="activity-detail-list"></div>',
        'id="btn-history-page" class="nav-btn nav-history" type="button"',
        '<section id="history-page" class="history-page">',
        ".history-page .activity-row { flex-direction:column; align-items:stretch;",
        ".history-page .activity-card { flex:none; width:100%; min-width:0;",
        ".activity-queue-card {",
        ".activity-profile-row {",
        ".activity-download-btn {",
        "html[data-theme] .activity-card { border-radius:0 !important;",
        "html[data-theme] .activity-download-btn { border:1px solid #3a3a3a !important;",
        "function activityBookworkEntries(item) {",
        "function activityBookworkPreview(entries) {",
        "function activityQueuePosition(item) {",
        "function activityDownloadButtons(item) {",
        "function renderSingleActivityCard(item) {",
        "function renderQueueActivityCard(items) {",
        "function appendActivitySection(detail, item, showLogs) {",
        "const byRun = new Map();",
        "const runId = String(item.queue_run_id || '').trim();",
        "group = { type: 'queue', items: [] };",
        "group.type === 'queue' ? renderQueueActivityCard(group.items) : renderSingleActivityCard(group.items[0])",
        "btn.textContent = 'Export .txt';",
        "btn.setAttribute('data-export-format', 'txt');",
        "btn.setAttribute('data-export-session', String((item && item.id) || ''));",
        "exportBookwork(item && item.id);",
        "const sorted = items.slice().sort((a, b) => activityQueuePosition(a).idx - activityQueuePosition(b).idx);",
        "title.textContent = `Queue run  ·  ${sorted.length} of ${totalProfiles} profile${totalProfiles === 1 ? '' : 's'}`;",
        "sub.textContent = `${totalSolved} solved  ·  ${formatDuration(totalDuration)} total  ·  ${relativeAge(newest && newest.created_at)}`;",
        "name.textContent = `${item.profile || 'Default profile'}  ·  ${pos.idx}/${pos.total}`;",
        "meta.textContent = `${item.solved || 0} solved  ·  ${formatDuration(item.duration_sec)} taken  ·  ${modelLabel}`;",
        "bookwork.textContent = previewText;",
        "timeLine.textContent = `Time taken to complete: ${formatDuration(item.duration_sec)}`;",
        "intro.textContent = `Queue run  ·  ${profiles.length} profiles  ·  ${totalSolved} solved  ·  ${formatDuration(totalDuration)} total`;",
        "String(profileItem.id || '') === String(item.id || '') || profiles.length === 1",
        "async function exportBookwork(sessionId) {",
        "const sid = String(sessionId || '').trim();",
        "const exportUrl = '/api/export_bookwork?format=txt&session=' + encodeURIComponent(sid);",
        "const filename = match ? match[1] : 'turbosparx-bookwork-session.txt';",
        "setToast('Bookwork .txt exported');",
        "if (err && err.error) message = err.error;",
        "history ? 'Session history'",
        "if (history) renderRecentActivity();",
        "document.getElementById('btn-history-page').addEventListener('click', () => showPage('history'));",
    ):
        assert required in ui, required
    assert '<pre id="activity-modal-detail"' not in ui
    assert ui.index('id="history-page"') < ui.index('id="recent-activity-wrap"')
    assert ui.index('id="recent-activity-wrap"') < ui.index('id="queue-page"')
    for removed in (
        'id="btn-export-bookwork-dashboard"',
        'id="btn-export-bookwork-html"',
        'id="btn-export-bookwork-md"',
        'id="bookwork-export-section"',
        'id="bookwork-export-status"',
        "Export Bookwork Sheet",
        "Export Markdown",
        "[['html', 'HTML'], ['md', 'Markdown']]",
        "bookwork-export-row",
    ):
        assert removed not in ui, removed
    dashboard_start = ui.index('<section id="dashboard-page"')
    dashboard_end = ui.index('</section>', dashboard_start)
    assert 'id="recent-activity-wrap"' not in ui[dashboard_start:dashboard_end]


def test_v0975_docs_cover_auto_update_choice_exports_and_package_limits():
    readme_path = ROOT / "TurboSparx/README.txt"
    raw = readme_path.read_bytes()
    assert len(raw) < 3000
    assert raw.count(b"\r\n") == raw.count(b"\n")
    readme = raw.decode("utf-8")
    assert readme.isascii()
    assert len(readme.splitlines()) <= 60
    assert "TurboSparx [v1.4.4] - Quick Start" in readme
    assert "with Automatic updates on" in readme
    assert "installed automatically when TurboSparx opens" in readme
    assert "session history with per-session bookwork .txt downloads" in readme
    assert "HTML or Markdown" not in readme
    assert "click-to-record hotkeys" in readme

    launcher = _read("TurboSparx/launcher/README.txt")
    assert "TurboSparx [v1.4.4] - Windows package" in launcher
    assert "whether Automatic updates is on" in launcher
    assert "never stages, restarts or installs anything on its own" in launcher
    assert "Each completed session, including every profile in a queued run, can be reviewed on the History page" in launcher
    assert "saved bookwork and an Export .txt button" in launcher
    assert "HTML or Markdown" not in launcher
    assert "green \"Encrypted locally\"" in launcher
    assert "sharp corners" in launcher

    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.4.4] installer package" in manifest
    assert "v1.3.2 APP BEHAVIOUR" in manifest
    assert "With Automatic updates on" in manifest
    assert "With Automatic updates off" in manifest
    assert "per-session .txt downloads" in manifest
    assert "HTML or Markdown" not in manifest
    assert "pressing the full key combination" in manifest
    assert "green \"Encrypted locally\"" in manifest

    github = _read("README.md")
    assert "chosen in the setup wizard" in github
    assert "With Automatic updates off" in github
    assert "Download each session's saved bookwork as a `.txt` file from the History page" in github
    assert "Export .txt" in github
    assert "HTML or Markdown" not in github


# ── Recent activity retention and metadata ───────────────────────────────────


def test_recent_activity_keeps_every_dict_entry_for_history(tmp_path, monkeypatch):
    path = tmp_path / "recent_activity.json"
    monkeypatch.setattr(bot, "RECENT_ACTIVITY_FILE", path)
    assert not hasattr(bot, "RECENT_ACTIVITY_LIMIT")

    assert bot.load_recent_activity() == []
    path.write_text("not json", encoding="utf-8")
    assert bot.load_recent_activity() == []
    path.write_text(json.dumps({"id": "1"}), encoding="utf-8")
    assert bot.load_recent_activity() == []
    path.write_text("[]", encoding="utf-8")

    for index in range(130):
        bot.save_recent_activity_entry({"id": str(index)})
    saved = json.loads(path.read_text(encoding="utf-8"))
    expected_ids = [str(i) for i in range(130)]
    assert [item["id"] for item in saved] == expected_ids
    assert [item["id"] for item in bot.load_recent_activity()] == expected_ids

    bot.save_recent_activity_entry("junk")
    bot.save_recent_activity_entry(None)
    assert [item["id"] for item in json.loads(path.read_text(encoding="utf-8"))] == expected_ids

    mixed = [{"id": f"x{i}"} for i in range(105)] + ["junk", 7, None, []]
    path.write_text(json.dumps(mixed), encoding="utf-8")
    loaded = bot.load_recent_activity()
    assert len(loaded) == 105
    assert loaded[0] == {"id": "x0"}
    assert loaded[-1] == {"id": "x104"}
    assert all(isinstance(item, dict) for item in loaded)


def test_run_queue_tags_all_profiles_with_shared_run_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(bot, "keyboard", None)
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    bot.save_profiles_store({"profiles": {}, "queue": [], "queue_enabled": False})

    class FakeQueueBot:
        instances = []

        def __init__(self, cfg):
            self.cfg = cfg
            self.terminate_requested = False
            self.run_called = False
            FakeQueueBot.instances.append(self)

        async def run(self):
            self.run_called = True

    monkeypatch.setattr(bot, "SparxBot", FakeQueueBot)
    queue = [
        {"profile_name": name, "school": "s", "username": "u", "password": "p"}
        for name in ("A", "B", "C")
    ]

    assert asyncio.run(bot._run_queue(queue)) is True
    first = [instance.cfg for instance in FakeQueueBot.instances]
    assert [cfg["profile_name"] for cfg in first] == ["A", "B", "C"]
    run_ids = {cfg["queue_run_id"] for cfg in first}
    assert len(run_ids) == 1
    first_run_id = next(iter(run_ids))
    assert re.fullmatch(r"queue-\d+-[0-9a-f]{6}", first_run_id)
    assert all(cfg["queue_mode"] is True for cfg in first)
    assert [cfg["queue_index"] for cfg in first] == [0, 1, 2]
    assert [cfg["queue_total"] for cfg in first] == [3, 3, 3]
    assert [cfg["queue_start_index"] for cfg in first] == [0, 0, 0]
    assert [cfg["logout_after"] for cfg in first] == [True, True, False]
    assert all(instance.run_called for instance in FakeQueueBot.instances)
    assert bot.load_profiles_store()["queue_progress"] == bot._empty_queue_progress()

    FakeQueueBot.instances.clear()
    assert asyncio.run(bot._run_queue(queue, total=3, start_index=1)) is True
    resumed = [instance.cfg for instance in FakeQueueBot.instances]
    assert [cfg["profile_name"] for cfg in resumed] == ["B", "C"]
    resumed_ids = {cfg["queue_run_id"] for cfg in resumed}
    assert len(resumed_ids) == 1
    resumed_run_id = next(iter(resumed_ids))
    assert resumed_run_id != first_run_id
    assert [cfg["queue_index"] for cfg in resumed] == [1, 2]
    assert [cfg["queue_total"] for cfg in resumed] == [3, 3]
    assert [cfg["queue_start_index"] for cfg in resumed] == [1, 1]
    assert [cfg["logout_after"] for cfg in resumed] == [True, False]


def test_sparbot_reads_queue_metadata_and_validates_values(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(bot, "USAGE_FILE", tmp_path / "usage.json")
    monkeypatch.setattr(bot, "RESPONSE_CACHE_FILE", tmp_path / "response_cache.json")
    monkeypatch.setattr(bot, "BOOKWORK_FILE", tmp_path / "bookwork_codes.txt")
    monkeypatch.setattr(bot, "AI_CONFIG_FILE", tmp_path / "ai_config.json")
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    base_cfg = {
        "profile_name": " Alice ",
        "resume": False,
        "track_bookwork": False,
        "logout_after": True,
        "ai_config": {
            "providers": {},
            "model_order": [{"provider": "gemini", "model": "test"}],
            "smart_save": True,
            "layout": "corner",
        },
        "model_order": [{"provider": "gemini", "model": "test"}],
        "hotkeys": {
            "pause": "alt+h",
            "skip": "shift+s",
            "stop": "ctrl+o",
            "screenshot": "alt+r",
        },
    }

    cfg = dict(
        base_cfg,
        queue_mode=True,
        queue_run_id=" queue-1-abc ",
        queue_index="2",
        queue_total="4",
    )
    instance = bot.SparxBot(cfg)
    assert instance.profile_name == "Alice"
    assert instance.queue_mode is True
    assert instance.queue_run_id == "queue-1-abc"
    assert instance.queue_index == 2
    assert instance.queue_total == 4
    assert instance.logout_after is True
    assert instance.hotkeys["skip"] == "shift+s"

    cfg = dict(
        base_cfg,
        queue_mode=False,
        queue_run_id=None,
        queue_index="bad",
        queue_total="bad",
    )
    instance = bot.SparxBot(cfg)
    assert instance.queue_mode is False
    assert instance.queue_run_id == ""
    assert instance.queue_index == -1
    assert instance.queue_total == 0


def test_record_recent_activity_saves_queue_metadata_bookwork_and_time(tmp_path, monkeypatch):
    path = tmp_path / "recent_activity.json"
    monkeypatch.setattr(bot, "RECENT_ACTIVITY_FILE", path)
    monkeypatch.setattr(
        bot,
        "LIVE_SESSION_LOGS",
        [{"id": 1, "time": "10:00:00", "message": "Session started", "latency_ms": None}],
    )
    monkeypatch.setattr(bot.time, "time", lambda: 1_800_000_000.0)

    instance = object.__new__(bot.SparxBot)
    instance.session_solved = 5
    instance.profile_name = "Alice"
    instance.model_name = "gemini:flash"
    instance.base_model = "gemini:flash"
    instance.session_started_at = 1_799_999_875.0
    instance.session_bookwork = {"Q1": "42", "Q2": "<x>"}
    instance.queue_mode = True
    instance.queue_run_id = "queue-1-abc123"
    instance.queue_index = 1
    instance.queue_total = 3
    instance._record_recent_activity()

    entries = bot.load_recent_activity()
    assert len(entries) == 1
    entry = entries[0]
    assert entry["id"] == str(int(1_800_000_000.0 * 1000))
    assert entry["profile"] == "Alice"
    assert entry["solved"] == 5
    assert entry["duration_sec"] == 125
    assert entry["model"] == "gemini:flash"
    assert entry["queue_mode"] is True
    assert entry["queue_run_id"] == "queue-1-abc123"
    assert entry["queue_index"] == 1
    assert entry["queue_total"] == 3
    assert entry["bookwork"] == [{"code": "Q1", "answer": "42"}, {"code": "Q2", "answer": "<x>"}]
    assert entry["logs"] == [
        {"id": 1, "time": "10:00:00", "message": "Session started", "latency_ms": None}
    ]
    started = datetime.datetime.fromisoformat(entry["started_at"])
    created = datetime.datetime.fromisoformat(entry["created_at"])
    assert started.timestamp() == pytest.approx(1_799_999_875.0, abs=0.001)
    assert created.tzinfo is not None

    # Zero solved sessions are not recorded.
    instance.session_solved = 0
    instance._record_recent_activity()
    assert len(bot.load_recent_activity()) == 1

    # A non-queue session clears stale queue metadata and uses fallback labels.
    path.unlink()
    instance.session_solved = 3
    instance.profile_name = ""
    instance.model_name = ""
    instance.base_model = ""
    instance.queue_mode = False
    instance.queue_run_id = "stale-run"
    instance.queue_index = 2
    instance.queue_total = 5
    instance.session_bookwork = {}
    instance._record_recent_activity()
    entries = bot.load_recent_activity()
    assert len(entries) == 1
    entry = entries[0]
    assert entry["profile"] == "Default profile"
    assert entry["model"] == "Unknown model"
    assert entry["queue_mode"] is False
    assert entry["queue_run_id"] == ""
    assert entry["queue_index"] == -1
    assert entry["queue_total"] == 0
    assert entry["bookwork"] == []


# ── Per-session bookwork exports ─────────────────────────────────────────────


def test_bookwork_entries_from_activity_filters_invalid_pairs():
    assert bot._bookwork_entries_from_activity(None) == []
    assert bot._bookwork_entries_from_activity({}) == []
    assert bot._bookwork_entries_from_activity({"bookwork": "nope"}) == []
    item = {
        "bookwork": [
            {"code": " Q1 ", "answer": " 42 "},
            {"code": "Q2", "answer": ""},
            {"code": "", "answer": "7"},
            {"code": "Q3"},
            "Q4 = 9",
            None,
            {"code": 123, "answer": 456},
        ]
    }
    assert bot._bookwork_entries_from_activity(item) == [("Q1", "42"), ("123", "456")]


def test_find_recent_activity_entry_matches_id_and_newest_wins(tmp_path, monkeypatch):
    path = tmp_path / "recent_activity.json"
    monkeypatch.setattr(bot, "RECENT_ACTIVITY_FILE", path)
    assert bot.find_recent_activity_entry("missing") is None
    assert bot.find_recent_activity_entry("") is None
    assert bot.find_recent_activity_entry(None) is None
    entries = [
        {"id": "1", "profile": "Old"},
        {"id": "2", "profile": "Two"},
        {"id": "1", "profile": "New"},
    ]
    path.write_text(json.dumps(entries), encoding="utf-8")
    assert bot.find_recent_activity_entry("1")["profile"] == "New"
    assert bot.find_recent_activity_entry(" 2 ")["profile"] == "Two"
    assert bot.find_recent_activity_entry("3") is None


def test_format_bookwork_duration():
    assert bot._format_bookwork_duration(0) == "0m 00s"
    assert bot._format_bookwork_duration(None) == "0m 00s"
    assert bot._format_bookwork_duration(-5) == "0m 00s"
    assert bot._format_bookwork_duration(59) == "0m 59s"
    assert bot._format_bookwork_duration(60) == "1m 00s"
    assert bot._format_bookwork_duration(125) == "2m 05s"
    assert bot._format_bookwork_duration("bad") == "0m 00s"
    assert bot._format_bookwork_duration("65.4") == "1m 05s"


def test_bookwork_session_export_builds_title_subtitle_slug_and_entries():
    item = {
        "profile": " Alice / Math ",
        "bookwork": [
            {"code": "Q1", "answer": "42"},
            {"code": "Q2", "answer": "<x> & | y"},
        ],
        "duration_sec": 125,
        "solved": 7,
        "queue_mode": True,
        "queue_run_id": "queue-123-abcdef",
        "queue_index": 1,
        "queue_total": 3,
    }
    entries, title, subtitle, slug = bot._bookwork_session_export(item)
    assert entries == [("Q1", "42"), ("Q2", "<x> & | y")]
    assert title == "TurboSparx Bookwork - Alice / Math"
    assert subtitle == (
        "Alice / Math · Queue 2/3 · Queue run queue-123-abcdef · "
        "Time taken 2m 05s · 7 solved"
    )
    assert slug == "Alice-Math"

    entries, title, subtitle, slug = bot._bookwork_session_export({})
    assert entries == []
    assert title == "TurboSparx Bookwork - Profile"
    assert subtitle == "Profile · Time taken 0m 00s · 0 solved"
    assert slug == "Profile"

    _, _, subtitle, slug = bot._bookwork_session_export(
        {
            "profile": "Bob",
            "queue_mode": True,
            "queue_run_id": "",
            "queue_index": "bad",
            "queue_total": 0,
        }
    )
    assert subtitle == "Bob · Time taken 0m 00s · 0 solved"
    assert slug == "Bob"


def test_bookwork_export_txt_formats_title_metadata_and_entries():
    out = bot._bookwork_export_txt(
        [("A<1>", "x & y | z"), ("Q2", "line1\nline2")],
        title="Sheet <Alice & Co>",
        subtitle="Queue 1/2 · <b>safe</b>",
    )
    lines = out.splitlines()
    assert lines[0] == "# Sheet <Alice & Co>"
    assert lines[1] == "# Queue 1/2 · <b>safe</b>"
    assert lines[2].startswith("# 2 saved codes - generated ")
    assert lines[3] == ""
    assert lines[4] == "A<1> = x & y | z"
    assert lines[5] == "Q2 = line1 line2"
    assert out.endswith("\n")
    assert "<html" not in out and "@media print" not in out
    assert "| Code | Answer |" not in out

    default_out = bot._bookwork_export_txt([])
    default_lines = default_out.splitlines()
    assert default_lines[0] == "# TurboSparx Bookwork"
    assert default_lines[1].startswith("# 0 saved codes - generated ")
    assert default_lines[2] == ""
    assert default_lines[3] == "No saved bookwork codes yet."

    single = bot._bookwork_export_txt([("A", "1")], title="  \n ", subtitle="  ")
    assert single.splitlines()[0] == "# TurboSparx Bookwork"
    assert "# 1 saved code - generated " in single
    assert "\nA = 1\n" in single

    for removed in (
        "_bookwork_export_entries",
        "_bookwork_export_html",
        "_bookwork_export_markdown",
    ):
        assert not hasattr(bot, removed)


# ── Automatic update worker edge behaviour ──────────────────────────────────


def test_auto_update_worker_off_with_ready_update_exits_without_restarting():
    state = bot._empty_update_state()
    state["ready"] = True
    state["latest_version"] = "0.10.0"
    state["status"] = "ready"
    state["message"] = bot._ready_update_message("0.10.0")
    stop = _FakeStopEvent()
    calls = {"probe": 0, "apply": 0, "restart": 0, "started": 0}

    def probe():
        calls["probe"] += 1
        return "0.10.0"

    def applier(_release):
        calls["apply"] += 1
        return True, ""

    def restarter():
        calls["restart"] += 1
        return True, ""

    def started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        {"auto_update": False},
        state,
        stop,
        probe=probe,
        update_applier=applier,
        update_restarter=restarter,
        on_update_started=started,
        current_version="0.9.3",
    )
    assert calls == {"probe": 0, "apply": 0, "restart": 0, "started": 0}
    assert stop.wait_calls == []
    assert state["ready"] is True
    assert state["restarting"] is False
    assert state["status"] == "ready"
    assert state["latest_version"] == "0.10.0"
    assert state["error"] == ""


def test_auto_update_worker_does_not_double_restart_an_active_update():
    for active_key in ("restarting", "applying"):
        state = bot._empty_update_state()
        state["ready"] = True
        state["latest_version"] = "0.10.0"
        state[active_key] = True
        stop = _FakeStopEvent()
        calls = {"probe": 0, "restart": 0, "started": 0}

        bot._run_auto_update_worker(
            {"auto_update": True},
            state,
            stop,
            probe=lambda: calls.__setitem__("probe", calls["probe"] + 1) or "0.10.0",
            update_restarter=lambda: calls.__setitem__("restart", calls["restart"] + 1) or (True, ""),
            on_update_started=lambda: calls.__setitem__("started", calls["started"] + 1),
            current_version="0.9.3",
        )
        assert calls == {"probe": 0, "restart": 0, "started": 0}
        assert stop.wait_calls == []
        assert state[active_key] is True


def test_auto_update_worker_stages_on_open_with_progress_and_does_not_restart():
    state = bot._empty_update_state()
    stop = _FakeStopEvent()
    release = _release()
    calls = {"probe": 0, "check": 0, "apply": [], "restart": 0, "started": 0}
    progress_seen = []

    def probe():
        calls["probe"] += 1
        return "0.10.0"

    def checker():
        calls["check"] += 1
        return bot.check_for_update("0.9.3", release=release)

    def applier(item, progress_callback=None):
        calls["apply"].append(item)
        if progress_callback:
            progress_callback("downloading", 50, 200)
            with bot.UPDATE_STATE_LOCK:
                progress_seen.append((state["progress_phase"], state["progress_percent"], state["message"]))
            progress_callback("staging", 160, 200)
            with bot.UPDATE_STATE_LOCK:
                progress_seen.append((state["progress_phase"], state["progress_percent"], state["message"]))
        return True, ""

    def restarter():
        calls["restart"] += 1
        return True, ""

    def started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        {"auto_update": True},
        state,
        stop,
        probe=probe,
        update_checker=checker,
        update_applier=applier,
        update_restarter=restarter,
        on_update_started=started,
        current_version="0.9.3",
    )
    assert calls == {"probe": 1, "check": 1, "apply": [release], "restart": 0, "started": 0}
    assert progress_seen == [
        ("downloading", 25, "Downloading TurboSparx v0.10.0... 25%"),
        ("staging", 80, "Staging TurboSparx v0.10.0... 80%"),
    ]
    assert stop.wait_calls == []
    assert state["ready"] is True
    assert state["applying"] is False
    assert state["restarting"] is False
    assert state["available"] is False
    assert state["checked"] is True
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "ready"
    assert state["message"] == "TurboSparx v0.10.0 is ready. Restart to install."
    assert state["error"] == ""
    assert state["progress_phase"] == ""
    assert state["progress_percent"] == 100


def test_auto_update_worker_reports_update_that_arrives_while_open_without_staging():
    state = bot._empty_update_state()
    stop = _FakeStopEvent(waits_until_stop=2)
    calls = {"probe": 0, "apply": 0, "restart": 0, "started": 0}

    def probe():
        calls["probe"] += 1
        return "0.9.3" if calls["probe"] == 1 else "0.10.0"

    def applier(_release):
        calls["apply"] += 1
        return True, ""

    def restarter():
        calls["restart"] += 1
        return True, ""

    def started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        {"auto_update": True},
        state,
        stop,
        probe=probe,
        update_applier=applier,
        update_restarter=restarter,
        on_update_started=started,
        current_version="0.9.3",
    )
    assert calls == {"probe": 2, "apply": 0, "restart": 0, "started": 0}
    assert stop.wait_calls == [1800.0, 1800.0]
    assert state["ready"] is False
    assert state["applying"] is False
    assert state["restarting"] is False
    assert state["available"] is True
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "available"
    assert "v0.10.0 is available" in state["message"]
    assert state["error"] == ""


def test_auto_update_worker_leaves_staged_update_manual_when_toggled_off_during_staging():
    state = bot._empty_update_state()
    store = {"auto_update": True}
    stop = _FakeStopEvent()
    calls = {"apply": [], "restart": 0, "started": 0}
    release = _release()

    def applier(item):
        calls["apply"].append(item)
        store["auto_update"] = False
        return True, ""

    def restarter():
        calls["restart"] += 1
        return True, ""

    def started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        store,
        state,
        stop,
        probe=lambda: "0.10.0",
        update_checker=lambda: bot.check_for_update("0.9.3", release=release),
        update_applier=applier,
        update_restarter=restarter,
        on_update_started=started,
        current_version="0.9.3",
    )
    assert calls == {"apply": [release], "restart": 0, "started": 0}
    assert stop.wait_calls == []
    assert state["ready"] is True
    assert state["restarting"] is False
    assert state["available"] is False
    assert state["status"] == "ready"
    assert state["message"] == "TurboSparx v0.10.0 is ready. Restart to install."
    assert state["error"] == ""


def test_auto_update_worker_turning_on_later_only_reports_available():
    state = bot._empty_update_state()
    store = {"auto_update": False}
    stop = _FakeStopEvent(waits_until_stop=2)
    release = _release()
    calls = {"probe": 0, "check": 0, "apply": [], "restart": 0, "started": 0}
    off_snapshot = {}

    def probe():
        calls["probe"] += 1
        if calls["probe"] == 2:
            # The first OFF tick only reported the update. Turning Automatic
            # updates on later must not silently stage an already-reported
            # release: only the first successful check after launch may
            # auto-download, and the yellow prompt asks the user to click.
            off_snapshot.update(state)
            off_snapshot["apply_calls"] = list(calls["apply"])
            off_snapshot["restart_calls"] = calls["restart"]
            off_snapshot["started_calls"] = calls["started"]
            store["auto_update"] = True
        return "0.10.0"

    def checker():
        calls["check"] += 1
        return bot.check_for_update("0.9.3", release=release)

    def applier(item):
        calls["apply"].append(item)
        return True, ""

    def restarter():
        calls["restart"] += 1
        return True, ""

    def started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        store,
        state,
        stop,
        probe=probe,
        update_checker=checker,
        update_applier=applier,
        update_restarter=restarter,
        on_update_started=started,
        current_version="0.9.3",
    )
    assert off_snapshot["available"] is True
    assert off_snapshot["checked"] is True
    assert off_snapshot["ready"] is False
    assert off_snapshot["status"] == "available"
    assert off_snapshot["apply_calls"] == []
    assert off_snapshot["restart_calls"] == 0
    assert off_snapshot["started_calls"] == 0
    assert calls == {"probe": 2, "check": 0, "apply": [], "restart": 0, "started": 0}
    assert stop.wait_calls == [1800.0, 1800.0]
    assert state["ready"] is False
    assert state["applying"] is False
    assert state["restarting"] is False
    assert state["available"] is True
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "available"
    assert "v0.10.0 is available" in state["message"]


def test_auto_update_worker_applier_failure_never_restarts_and_keeps_error():
    state = bot._empty_update_state()
    stop = _FakeStopEvent(waits_until_stop=2)
    calls = {"probe": 0, "check": 0, "apply": 0, "restart": 0, "started": 0}
    release = _release()

    def probe():
        calls["probe"] += 1
        return "0.10.0"

    def checker():
        calls["check"] += 1
        return bot.check_for_update("0.9.3", release=release)

    def applier(_item):
        calls["apply"] += 1
        return False, "download corrupted"

    def restarter():
        calls["restart"] += 1
        return True, ""

    def started():
        calls["started"] += 1

    bot._run_auto_update_worker(
        {"auto_update": True},
        state,
        stop,
        probe=probe,
        update_checker=checker,
        update_applier=applier,
        update_restarter=restarter,
        on_update_started=started,
        current_version="0.9.3",
    )
    assert calls == {"probe": 2, "check": 1, "apply": 1, "restart": 0, "started": 0}
    assert stop.wait_calls == [1800.0, 1800.0]
    assert state["ready"] is False
    assert state["applying"] is False
    assert state["restarting"] is False
    assert state["available"] is True
    assert state["latest_version"] == "0.10.0"
    assert state["status"] == "available"
    assert state["error"] == "download corrupted"
    assert state["progress_phase"] == ""
    assert state["progress_percent"] == 0
