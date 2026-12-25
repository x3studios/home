"""Feature tests for v0.9.7.4.

These tests are fully offline: they never launch a browser, call an AI
provider, touch a real Sparx session, invoke ``schtasks``, create real
shortcuts, or show real Windows notifications.
"""

from __future__ import annotations

import asyncio
import json
import threading
from pathlib import Path
from types import SimpleNamespace

import pricing
import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _reset_pricing_after_test():
    yield
    pricing.reset_pricing_to_fallback()


class _FakeResponse:
    def __init__(self, payload):
        self.payload = payload
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.closed = True
        return False

    def read(self, limit=-1):
        if limit is not None and limit >= 0:
            return self.payload[:limit]
        return self.payload


def test_pricing_manifest_matches_hardcoded_fallback_and_validation():
    manifest = json.loads((ROOT / "TurboSparx" / "app" / "pricing.json").read_text(encoding="utf-8"))
    assert manifest["version"] == 1
    assert manifest["models"] == pricing.MODEL_PRICING_PER_1M
    assert manifest["default"] == pricing.DEFAULT_PRICING_PER_1M

    parsed = pricing.parse_pricing_manifest({
        "models": {
            "good-model": {"input": 1, "output": 2},
            "bad-model": {"input": -1, "output": "x"},
        },
        "default": {"input": 0.5, "output": 1.5},
    })
    assert parsed == ({"good-model": {"input": 1.0, "output": 2.0}}, {"input": 0.5, "output": 1.5})

    assert pricing.parse_pricing_manifest({"models": {}}) is None
    assert pricing.parse_pricing_manifest("not a dict") is None
    assert pricing.apply_pricing_manifest({"models": {"m": {"input": "bad", "output": 1}}}) is False


def test_pricing_refresh_cache_overlay_fallback_and_async_disable(tmp_path, monkeypatch):
    updated = {
        "version": 1,
        "default": {"input": 0.5, "output": 2.0},
        "models": {"gemini-3.6-flash": {"input": 1.5, "output": 7.5}},
    }
    cache = tmp_path / "runtime" / "pricing_cache.json"
    calls = []

    def opener(url, timeout):
        calls.append((url, timeout))
        return _FakeResponse(json.dumps(updated).encode("utf-8"))

    now = 1_800_000_000.0
    ok, message = pricing.refresh_pricing_manifest(
        opener=opener, cache_path=cache, now=now, timeout=3
    )
    assert ok is True and message == "Pricing manifest refreshed."
    assert cache.exists()
    assert calls == [(pricing.PRICING_MANIFEST_URL, 3)]
    assert pricing.compute_call_cost_and_credits("gemini-3.6-flash", 1_000_000, 0)[0] == pytest.approx(1.5)
    assert pricing.compute_call_cost_and_credits("unknown-model", 1_000_000, 0)[0] == pytest.approx(0.5)

    # A fresh cache is reused without touching the network.
    def no_network(*args, **kwargs):
        raise AssertionError("fresh cache should not hit the network")

    ok, message = pricing.refresh_pricing_manifest(
        opener=no_network, cache_path=cache, now=now + 60
    )
    assert ok is True and message == "Pricing is already cached."
    assert pricing.get_model_pricing_table()["gemini-3.6-flash"] == {"input": 1.5, "output": 7.5}

    # Offline fallback is restored on reset, then the cache re-applies without network.
    pricing.reset_pricing_to_fallback()
    assert pricing.compute_call_cost_and_credits("gemini-3.6-flash", 1_000_000, 0)[0] == pytest.approx(0.75)
    loaded, _fresh = pricing.ensure_pricing_loaded(cache_path=cache)
    assert loaded is True
    assert pricing.compute_call_cost_and_credits("gemini-3.6-flash", 1_000_000, 0)[0] == pytest.approx(1.5)

    # A failed refresh never raises and keeps the active table.
    def offline(url, timeout):
        raise RuntimeError("offline")

    ok, message = pricing.refresh_pricing_manifest(
        opener=offline, cache_path=cache, now=now + pricing.PRICING_CACHE_TTL_SECONDS + 10, force=True
    )
    assert ok is False and "offline" in message
    assert pricing.compute_call_cost_and_credits("gemini-3.6-flash", 1_000_000, 0)[0] == pytest.approx(1.5)

    # Invalid and oversized manifests are rejected.
    bad_cache = tmp_path / "bad_cache.json"
    ok, message = pricing.refresh_pricing_manifest(
        opener=lambda url, timeout: _FakeResponse(b'{"models": {}}'),
        cache_path=bad_cache,
        now=now,
    )
    assert ok is False and "invalid" in message.lower()
    ok, message = pricing.refresh_pricing_manifest(
        opener=lambda url, timeout: _FakeResponse(b"x" * (pricing.MAX_PRICING_MANIFEST_BYTES + 10)),
        cache_path=bad_cache,
        now=now,
    )
    assert ok is False and "large" in message.lower()
    assert not bad_cache.exists()

    # Background sync can be disabled, and otherwise runs off-thread.
    monkeypatch.setenv("TURBOSPARX_DISABLE_PRICING_SYNC", "1")
    assert pricing.sync_pricing_async(cache_path=bad_cache, opener=no_network) is None

    monkeypatch.delenv("TURBOSPARX_DISABLE_PRICING_SYNC", raising=False)
    async_calls = []
    done = threading.Event()

    def async_opener(url, timeout):
        async_calls.append(url)
        done.set()
        return _FakeResponse(json.dumps(updated).encode("utf-8"))

    thread = pricing.sync_pricing_async(cache_path=tmp_path / "async_cache.json", opener=async_opener)
    assert thread is not None
    thread.join(5)
    assert not thread.is_alive()
    assert async_calls == [pricing.PRICING_MANIFEST_URL]
    assert (tmp_path / "async_cache.json").exists()


def test_rollback_snapshot_pending_marker_and_restore_helpers(tmp_path):
    script = bot._POST_EXIT_UPDATE_SCRIPT
    for needle in (
        "function Backup-Payload",
        "function Restore-PayloadBackup",
        "Backup-Payload $Root",
        "Restore-PayloadBackup $Root",
        "update_pending.json",
        "backup = 'runtime/backup'",
    ):
        assert needle in script, needle

    marker = tmp_path / "runtime" / "update_pending.json"
    marker.parent.mkdir(parents=True)
    marker.write_text("{}", encoding="utf-8")
    assert bot.clear_update_pending_marker(path=marker) is True
    assert not marker.exists()
    assert bot.clear_update_pending_marker(path=marker) is True

    restore = (ROOT / "TurboSparx" / "launcher" / "restore_update_backup.ps1").read_text(encoding="utf-8")
    for needle in (
        "runtime",
        "backup",
        "update_pending.json",
        "Restored previous payload",
        "TURBOSPARX_FOLDER_SKIP=1",
    ):
        assert needle in restore, needle

    run_bat = (ROOT / "TurboSparx" / "run.bat").read_text(encoding="utf-8")
    assert 'if exist "%ROOT%runtime\\update_pending.json" if exist "%ROOT%launcher\\restore_update_backup.ps1" (' in run_bat
    assert 'restore_update_backup.ps1" -Root "%ROOT_NOSLASH%"' in run_bat

    bot_source = (ROOT / "TurboSparx" / "app" / "turbosparx_bot.py").read_text(encoding="utf-8")
    main_tail = bot_source[bot_source.index('if __name__ == "__main__":'):]
    assert "FAILED|" in main_tail and "sys.exit(1)" in main_tail
    assert "clear_update_pending_marker()" in bot_source


def test_normalise_hotkeys_defaults_validation_and_duplicates():
    assert bot.DEFAULT_HOTKEYS == {
        "pause": "alt+h",
        "skip": "alt+s",
        "stop": "ctrl+o",
        "screenshot": "alt+r",
    }
    assert bot.normalise_hotkeys(None) == bot.DEFAULT_HOTKEYS
    assert bot.normalise_hotkeys({"pause": " Alt + P ", "skip": "not valid!", "stop": "CTRL+SHIFT+O", "screenshot": ""}) == {
        "pause": "alt+p",
        "skip": "alt+s",
        "stop": "ctrl+shift+o",
        "screenshot": "alt+r",
    }
    duplicates = bot.normalise_hotkeys({
        "pause": "alt+x", "skip": "alt+x", "stop": "alt+x", "screenshot": "alt+x",
    })
    assert duplicates == {
        "pause": "alt+x",
        "skip": "alt+s",
        "stop": "ctrl+o",
        "screenshot": "alt+r",
    }
    assert len(set(duplicates.values())) == 4


def test_normalise_schedules_validates_days_times_ids_and_defaults():
    schedules = bot.normalise_schedules([
        {"id": " morning ", "days": [3, 1, 1, "x", 9], "time": "7:05", "queue": False, "enabled": True},
        {"id": "MORNING", "days": [2], "time": "10:00"},
        {"id": "bad id", "days": [1], "time": "10:00"},
        {"id": "badtime", "days": [1], "time": "24:00"},
        {"id": "badtime2", "days": [1], "time": "12:60"},
        {"id": "nodays", "days": [], "time": "12:00"},
        {"id": "defaults", "days": [0], "time": "18:00"},
        "not a dict",
    ])
    assert schedules == [
        {"id": "morning", "days": [1, 3], "time": "07:05", "queue": False, "enabled": True},
        {"id": "defaults", "days": [0], "time": "18:00", "queue": True, "enabled": True},
    ]
    assert bot.normalise_schedules("not a list") == []


def test_sync_scheduled_tasks_uses_injected_runner_only(tmp_path):
    (tmp_path / "launcher").mkdir()
    script = tmp_path / "launcher" / "run_hidden.vbs"
    script.write_text("' stub", encoding="utf-8")
    batch = tmp_path / "run.bat"
    batch.write_text("@echo off", encoding="utf-8")

    calls = []

    def runner(args):
        calls.append(list(args))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    new_schedules = [
        {"id": "Morning", "days": [0, 2], "time": "7:05", "enabled": True},
        {"id": "Disabled", "days": [1], "time": "09:00", "enabled": False},
    ]
    old_schedules = [
        {"id": "Old", "days": [1], "time": "08:00"},
        {"id": "Morning", "days": [2], "time": "07:00"},
        {"id": "Disabled", "days": [1], "time": "09:00"},
    ]
    result = bot.sync_scheduled_tasks(new_schedules, old_schedules, tmp_path, runner=runner)
    assert result["ok"] is True
    assert "07:05 on SUN,TUE" in result["message"]
    assert calls == [
        ["schtasks", "/Delete", "/TN", "TurboSparx-Schedule-Old", "/F"],
        ["schtasks", "/Delete", "/TN", "TurboSparx-Schedule-Disabled", "/F"],
        [
            "schtasks", "/Create", "/TN", "TurboSparx-Schedule-Morning",
            "/TR", f'"wscript.exe" "{script}" "{batch}" --scheduled',
            "/SC", "WEEKLY", "/D", "SUN,TUE", "/ST", "07:05", "/F",
        ],
    ]

    def failing(args):
        calls.append(list(args))
        if "/Delete" in args:
            return SimpleNamespace(returncode=1, stdout="", stderr="ERROR: The system cannot find the file specified.")
        return SimpleNamespace(returncode=1, stdout="", stderr="Access is denied.")

    calls.clear()
    result = bot.sync_scheduled_tasks(
        [{"id": "A", "days": [1], "time": "10:00"}],
        [{"id": "B", "days": [1], "time": "10:00"}],
        tmp_path,
        runner=failing,
    )
    assert result == {"ok": False, "message": "Access is denied."}
    assert any(call[1] == "/Delete" for call in calls)
    assert any(call[1] == "/Create" for call in calls)

    empty_root = tmp_path / "empty"
    empty_root.mkdir()
    missing_calls = []
    result = bot.sync_scheduled_tasks(
        [{"id": "A", "days": [1], "time": "10:00"}],
        [],
        empty_root,
        runner=lambda args: missing_calls.append(args) or SimpleNamespace(returncode=0),
    )
    assert result["ok"] is False and "launcher files are missing" in result["message"]
    assert missing_calls == []

    def must_not_run(args):
        raise AssertionError("no tasks should be touched")

    assert bot.sync_scheduled_tasks([], [], tmp_path, runner=must_not_run) == {
        "ok": True,
        "message": "No enabled scheduled runs.",
    }


def test_create_shortcut_uses_helper_without_real_side_effects(tmp_path, monkeypatch):
    launcher = tmp_path / "launcher"
    launcher.mkdir()
    script = launcher / "ensure_folder_name.ps1"
    script.write_text("# stub", encoding="utf-8")

    calls = []

    def fake_run(args, **kwargs):
        calls.append((list(args), kwargs))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr(bot.subprocess, "run", fake_run)

    ok, message = bot.create_shortcut("startmenu", " Study App ", tmp_path)
    assert ok is True and message == "Start Menu shortcut created."
    args, kwargs = calls[0]
    assert args[:6] == [
        "powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle",
    ]
    assert "-File" in args and str(script) in args
    index = args.index("-CreateShortcut")
    assert args[index:index + 4] == ["-CreateShortcut", "-ShortcutKind", "startmenu", "-ShortcutName"]
    assert args[-1] == "Study App"
    assert kwargs == {"capture_output": True, "text": True, "timeout": 45}

    ok, message = bot.create_shortcut("desktop", "", tmp_path)
    assert ok is True and message == "Desktop shortcut created."
    args2 = calls[1][0]
    assert args2[args2.index("-ShortcutKind") + 1] == "desktop"
    assert "-ShortcutName" not in args2

    monkeypatch.setattr(
        bot.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stdout="", stderr="Denied"),
    )
    assert bot.create_shortcut("desktop", "", tmp_path) == (False, "Denied")

    ok, message = bot.create_shortcut("desktop", "", tmp_path / "missing")
    assert ok is False and "missing" in message


def test_queue_progress_helpers_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")
    payload = bot.save_queue_progress(
        ["Alice", "Bob", "Alice", ""], 1, 1, updated_at="2026-12-25T10:00:00"
    )
    assert payload == {
        "queue": ["Alice", "Bob"],
        "next_index": 1,
        "total": 2,
        "completed": 1,
        "updated_at": "2026-12-25T10:00:00",
    }
    assert bot.load_profiles_store()["queue_progress"] == payload
    assert bot.normalise_queue_progress({
        "queue": ["A"], "next_index": 99, "completed": 99, "total": 4,
    }) == {
        "queue": ["A"], "next_index": 1, "total": 1, "completed": 1, "updated_at": "",
    }
    assert bot.normalise_queue_progress(None) == bot._empty_queue_progress()
    cleared = bot.clear_queue_progress()
    assert cleared == bot._empty_queue_progress()
    assert bot.load_profiles_store()["queue_progress"] == cleared


def test_run_queue_persists_progress_resumes_and_clears(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "PROFILES_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(bot, "keyboard", None)
    monkeypatch.setattr(bot, "add_live_log", lambda *args, **kwargs: None)
    bot.save_profiles_store({"profiles": {}, "queue": [], "queue_enabled": False})

    class FakeQueueBot:
        instances = []
        terminate_on = set()

        def __init__(self, cfg):
            self.cfg = cfg
            self.terminate_requested = False
            self.run_called = False
            FakeQueueBot.instances.append(self)

        async def run(self):
            self.run_called = True
            if self.cfg["profile_name"] in FakeQueueBot.terminate_on:
                self.terminate_requested = True

    monkeypatch.setattr(bot, "SparxBot", FakeQueueBot)
    queue = [
        {"profile_name": name, "school": "s", "username": "u", "password": "p"}
        for name in ("A", "B", "C")
    ]

    assert asyncio.run(bot._run_queue(queue)) is True
    assert [b.cfg["profile_name"] for b in FakeQueueBot.instances] == ["A", "B", "C"]
    assert [b.cfg["logout_after"] for b in FakeQueueBot.instances] == [True, True, False]
    assert all(b.cfg["queue_mode"] for b in FakeQueueBot.instances)
    assert all(b.run_called for b in FakeQueueBot.instances)
    assert bot.load_profiles_store()["queue_progress"] == bot._empty_queue_progress()

    FakeQueueBot.instances.clear()
    FakeQueueBot.terminate_on = {"B"}
    assert asyncio.run(bot._run_queue(queue)) is False
    assert [b.cfg["profile_name"] for b in FakeQueueBot.instances] == ["A", "B"]
    progress = bot.load_profiles_store()["queue_progress"]
    assert progress["queue"] == ["A", "B", "C"]
    assert progress["next_index"] == 1
    assert progress["completed"] == 1
    assert progress["total"] == 3

    FakeQueueBot.instances.clear()
    FakeQueueBot.terminate_on = set()
    assert asyncio.run(
        bot._run_queue(queue, total=3, start_index=progress["next_index"])
    ) is True
    assert [b.cfg["profile_name"] for b in FakeQueueBot.instances] == ["B", "C"]
    assert bot.load_profiles_store()["queue_progress"] == bot._empty_queue_progress()


def test_window_state_clamp_save_load_and_cdp_apply(tmp_path):
    area = (0, 0, 1920, 1040)
    assert bot.clamp_window_bounds(
        {"x": -200, "y": 900, "width": 200, "height": 100}, work_area=area, scale=1.0
    ) == {"x": 0, "y": 680, "width": 480, "height": 360}
    assert bot.clamp_window_bounds(
        {"x": 1700, "y": 100, "width": 800, "height": 600},
        work_area=(0, 0, 3840, 2080),
        scale=2.0,
    ) == {"x": 1120, "y": 100, "width": 800, "height": 600}
    assert bot.clamp_window_bounds({"x": 0, "y": 0, "width": 50, "height": 50}, work_area=area, scale=1.0) is None
    assert bot.clamp_window_bounds({"x": 0, "y": 0, "width": "bad", "height": 500}, work_area=area, scale=1.0) is None
    assert bot.clamp_window_bounds({"x": 0, "y": 0, "width": float("nan"), "height": 500}, work_area=area, scale=1.0) is None

    path = tmp_path / "runtime" / "window_state.json"
    saved = bot.save_window_state(
        {"x": 100, "y": 120, "width": 900, "height": 620},
        path=path,
        work_area=area,
        scale=1.0,
    )
    assert saved == {"x": 100, "y": 120, "width": 900, "height": 620}
    assert path.exists() and not path.with_suffix(".json.tmp").exists()
    assert bot.load_window_state(path=path, work_area=area, scale=1.0) == saved

    path.write_text("not json", encoding="utf-8")
    assert bot.load_window_state(path=path, work_area=area, scale=1.0) is None
    assert bot.save_window_state({"x": 0}, path=path, work_area=area, scale=1.0) is None

    class FakeCdp:
        def __init__(self):
            self.sent = []

        async def send(self, method, params=None):
            self.sent.append((method, params))
            if method == "Browser.getWindowForTarget":
                return {"windowId": 12}
            return {}

    class FakeCtx:
        def __init__(self, cdp):
            self.cdp = cdp

        async def new_cdp_session(self, page):
            return self.cdp

    cdp = FakeCdp()
    assert asyncio.run(bot.apply_saved_window_bounds(
        FakeCtx(cdp), object(), {"x": 10, "y": 20, "width": 900, "height": 600}
    )) is True
    assert cdp.sent == [
        ("Browser.getWindowForTarget", None),
        ("Browser.setWindowBounds", {"windowId": 12, "bounds": {"windowState": "normal"}}),
        ("Browser.setWindowBounds", {"windowId": 12, "bounds": {"left": 10, "top": 20, "width": 900, "height": 600}}),
    ]
    assert asyncio.run(bot.apply_saved_window_bounds(FakeCtx(cdp), object(), {"x": 0})) is False


def test_bookwork_export_entries_html_and_markdown(tmp_path, monkeypatch):
    bookwork = tmp_path / "bookwork_codes.txt"
    bookwork.write_text(
        "# saved codes\n\nABC123 = 42\nQ2 = <3 & 4>\nbroken line\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(bot, "BOOKWORK_FILE", bookwork)
    entries = bot._bookwork_export_entries()
    assert entries == [("ABC123", "42"), ("Q2", "<3 & 4>")]

    html_out = bot._bookwork_export_html(entries)
    assert "<!doctype html>" in html_out and "@media print" in html_out
    assert "ABC123" in html_out and "42" in html_out
    assert "&lt;3 &amp; 4&gt;" in html_out
    assert "<3 & 4>" not in html_out

    markdown = bot._bookwork_export_markdown([("A|B", "line1\nline2")])
    assert "| Code | Answer |" in markdown
    assert "| A\\|B | line1<br>line2 |" in markdown
    assert "2 saved codes" in bot._bookwork_export_html([("A", "1"), ("B", "2")])
    assert "1 saved code" in bot._bookwork_export_markdown([("A", "1")])
    assert "No saved bookwork codes yet." in bot._bookwork_export_html([])
    assert "No saved bookwork codes yet." in bot._bookwork_export_markdown([])

    monkeypatch.setattr(bot, "BOOKWORK_FILE", tmp_path / "missing.txt")
    assert bot._bookwork_export_entries() == []


def test_notify_scheduled_done_respects_env_and_uses_helper(tmp_path, monkeypatch):
    launcher = tmp_path / "launcher"
    launcher.mkdir()
    script = launcher / "notify_done.ps1"
    script.write_text("# stub", encoding="utf-8")
    monkeypatch.setattr(bot, "APP_ROOT_DIR", tmp_path)
    monkeypatch.delenv("TURBOSPARX_DISABLE_NOTIFY", raising=False)

    calls = []

    class FakePopen:
        def __init__(self, args, **kwargs):
            calls.append((list(args), kwargs))

    monkeypatch.setattr(bot.subprocess, "Popen", FakePopen)
    bot.notify_scheduled_done("x" * 300)
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args[0] == "powershell.exe"
    assert "-File" in args and str(script) in args
    assert args[args.index("-Title") + 1] == "TurboSparx"
    assert len(args[args.index("-Message") + 1]) == 220
    assert kwargs["stdout"] is bot.subprocess.DEVNULL
    assert kwargs["stderr"] is bot.subprocess.DEVNULL

    monkeypatch.setenv("TURBOSPARX_DISABLE_NOTIFY", "1")
    bot.notify_scheduled_done("disabled")
    assert len(calls) == 1

    monkeypatch.delenv("TURBOSPARX_DISABLE_NOTIFY", raising=False)
    script.unlink()
    bot.notify_scheduled_done("missing script")
    assert len(calls) == 1


def test_async_scheduled_main_ready_resume_notify_and_skip_branches(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    status_file = runtime / "startup_status.txt"
    pending = runtime / "update_pending.json"
    monkeypatch.setattr(bot, "STARTUP_STATUS_FILE", status_file)
    monkeypatch.setattr(bot, "UPDATE_PENDING_FILE", pending)

    profile = {"school": "Test School", "username": "user", "password": "pass", "delay_sec": 4}
    store = {
        "profiles": {"P1": dict(profile), "P2": dict(profile)},
        "queue": ["P1", "P2"],
        "queue_enabled": True,
        "preferred_browser": "edge",
        "queue_progress": {"queue": ["P1", "P2"], "next_index": 1, "completed": 1, "total": 2},
        "hotkeys": {"pause": "alt+h", "skip": "alt+s", "stop": "ctrl+o", "screenshot": "alt+r"},
    }
    ai_cfg = {
        "providers": {"gemini": {"key": "test-key"}},
        "model_order": [{"provider": "gemini", "model": "gemini-test"}],
    }
    monkeypatch.setattr(bot, "load_profiles_store", lambda: store)
    monkeypatch.setattr(bot, "load_ai_config", lambda: ai_cfg)
    monkeypatch.setattr(bot, "load_usage_store", lambda: {"tokens": 0})
    monkeypatch.setattr(bot, "load_session_store", lambda: {"default": {"questions_solved": 0}, "profiles": {}})
    monkeypatch.setattr(bot, "find_brave", lambda: "")
    monkeypatch.setattr(bot, "resolve_browser", lambda pref: ("edge", "C:/Edge/msedge.exe"))
    notes = []
    monkeypatch.setattr(bot, "notify_scheduled_done", lambda message="": notes.append(message))

    calls = []
    outcome = {"done": True}

    async def fake_run_queue(queue, *, total=None, start_index=0):
        calls.append({
            "names": [item["profile_name"] for item in queue],
            "total": total,
            "start_index": start_index,
            "first": queue[0],
        })
        return outcome["done"]

    monkeypatch.setattr(bot, "_run_queue", fake_run_queue)

    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.write_text("{}", encoding="utf-8")
    asyncio.run(bot.async_scheduled_main())
    assert status_file.read_text(encoding="utf-8") == "READY"
    assert not pending.exists()
    assert len(calls) == 1
    assert calls[0]["names"] == ["P1", "P2"]
    assert calls[0]["total"] == 2 and calls[0]["start_index"] == 1
    assert calls[0]["first"]["queue_mode"] is True
    assert calls[0]["first"]["queue_start_index"] == 1
    assert calls[0]["first"]["hotkeys"]["pause"] == "alt+h"
    assert calls[0]["first"]["school"] == "Test School"
    assert notes[-1] == "Scheduled queue finished: all 2 profile(s) completed."

    outcome["done"] = False
    asyncio.run(bot.async_scheduled_main())
    assert len(calls) == 2
    assert notes[-1] == "Scheduled queue stopped after 1/2 profile(s)."

    store["queue"] = []
    asyncio.run(bot.async_scheduled_main())
    assert len(calls) == 2
    assert "no saved queue is configured" in notes[-1]

    store["queue"] = ["P1", "P2"]
    ai_cfg["providers"]["gemini"]["key"] = ""
    asyncio.run(bot.async_scheduled_main())
    assert len(calls) == 2
    assert "add an AI provider key" in notes[-1]

    ai_cfg["providers"]["gemini"]["key"] = "test-key"
    store["profiles"]["P1"]["password"] = ""
    store["profiles"]["P2"]["password"] = ""
    asyncio.run(bot.async_scheduled_main())
    assert len(calls) == 2
    assert "complete the saved queue profiles" in notes[-1]


def test_async_main_routes_scheduled_runs_without_dashboard(monkeypatch):
    called = []

    async def fake_scheduled():
        called.append(True)

    async def fail_launcher():
        raise AssertionError("scheduled runs must not open the dashboard")

    monkeypatch.setattr(bot, "async_scheduled_main", fake_scheduled)
    monkeypatch.setattr(bot, "launch_app_screen", fail_launcher)
    monkeypatch.setenv("TURBOSPARX_SCHEDULED", "1")
    asyncio.run(bot.async_main())
    assert called == [True]


class _FakeLocator:
    def __init__(self, count=1, visible=True):
        self._count = count
        self.visible = visible
        self.timeouts = []

    @property
    def first(self):
        return self

    @property
    def last(self):
        return self

    async def count(self):
        return self._count

    async def is_visible(self, timeout=None):
        self.timeouts.append(timeout)
        return self.visible


class _LocatorPage:
    def __init__(self):
        self.role = {}
        self.label = {}
        self.text = {}
        self.role_calls = []

    def get_by_role(self, role, name=None, exact=False):
        self.role_calls.append((role, name, exact))
        return self.role.get((role, name), _FakeLocator(count=0, visible=False))

    def get_by_label(self, label):
        return self.label.get(label, _FakeLocator(count=0, visible=False))

    def get_by_text(self, text, exact=False):
        return self.text.get((text, exact), _FakeLocator(count=0, visible=False))


def test_locator_helpers_prefer_accessible_playwright_locators():
    obj = bot.SparxBot.__new__(bot.SparxBot)
    page = _LocatorPage()
    hidden_link = _FakeLocator(visible=False)
    button = _FakeLocator()
    page.role[("link", "Continue")] = hidden_link
    page.role[("button", "Continue")] = button
    assert asyncio.run(obj._role_control(page, ("link", "button"), "Continue", timeout=5)) is button
    assert page.role_calls == [("link", "Continue", False), ("button", "Continue", False)]
    assert hidden_link.timeouts == [5] and button.timeouts == [5]

    label_loc = _FakeLocator()
    page.label["Username"] = label_loc
    assert asyncio.run(obj._label_control(page, "Username", timeout=7)) is label_loc
    assert label_loc.timeouts == [7]
    page.label["Password"] = _FakeLocator(visible=False)
    assert asyncio.run(obj._label_control(page, "Password")) is None

    text_loc = _FakeLocator()
    page.text[("Log in", True)] = text_loc
    assert asyncio.run(obj._text_control(page, "Log in", exact=True)) is text_loc
    assert asyncio.run(obj._text_control(page, "Nope", exact=True)) is None

    fake_page = object()
    assert asyncio.run(obj._role_control(fake_page, "button", "x")) is None
    assert asyncio.run(obj._label_control(fake_page, "x")) is None
    assert asyncio.run(obj._text_control(fake_page, "x")) is None


class _FlagPage:
    def __init__(self, flags):
        self.flags = flags
        self.scripts = []

    async def evaluate(self, script, arg=None):
        self.scripts.append(script)
        if "terminated" in script:
            return dict(self.flags)
        return False


def test_hud_control_sync_and_hotkey_labels():
    obj = bot.SparxBot.__new__(bot.SparxBot)
    obj.hotkeys = bot.normalise_hotkeys({"pause": "alt+p", "skip": "alt+s", "stop": "ctrl+o", "screenshot": "alt+r"})
    assert obj._hotkey_label("pause") == "Alt+P"
    assert obj._hotkey_label("stop") == "Ctrl+O"
    assert obj._hotkey_label("screenshot") == "Alt+R"
    obj.terminate_requested = False
    obj.paused = False
    obj._last_hotkey_ts = 0.0
    obj._last_ui_pause_req = 0
    obj._last_ui_skip_req = 0
    obj._last_ui_recapture_req = 0
    obj.skip_question_requested = False
    obj.recapture_requested = False
    obj._ai_interrupt_flag = False

    page = _FlagPage({
        "terminated": True,
        "pauseReq": 1,
        "skipReq": 1,
        "recaptureReq": 1,
        "uiPaused": True,
        "aiInterrupted": True,
    })
    asyncio.run(obj._sync_hud_controls(page))
    assert obj.terminate_requested is True
    assert obj.paused is True
    assert obj.skip_question_requested is True
    assert obj.recapture_requested is True
    assert obj._ai_interrupt_flag is True
    assert any("window.__turbosparx_ai_interrupted = false;" in script for script in page.scripts)

    # Re-reporting the same button request counters must not re-trigger the actions.
    obj.skip_question_requested = False
    obj.recapture_requested = False
    page2 = _FlagPage({
        "terminated": False,
        "pauseReq": 1,
        "skipReq": 1,
        "recaptureReq": 1,
        "uiPaused": True,
        "aiInterrupted": False,
    })
    asyncio.run(obj._sync_hud_controls(page2))
    assert obj.skip_question_requested is False
    assert obj.recapture_requested is False
    assert obj.paused is True
