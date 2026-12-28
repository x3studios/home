"""Offline feature tests for the v1.5.0 release."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import turbosparx_bot as bot

ROOT = Path(__file__).resolve().parents[1]
TURBOSPARX = ROOT / "TurboSparx"


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_v150_release_metadata_changelog_and_logo_assets():
    text = _read("TurboSparx/app/turbosparx_bot.py")
    assert text.count('APP_VERSION = "1.5.5"') == 1
    assert '"1.5.0": [' in text
    for phrase in (
        "check-again",
        "Retry with",
        "homework picker",
        "per-profile",
        "several schools",
        "currency picker",
        "Undo",
        "queue progress",
        "No internet",
        "winget and Scoop",
    ):
        start = text.index('"1.5.0": [')
        end = text.index('"1.4.7": [', start)
        assert phrase.lower() in text[start:end].lower(), phrase

    assert 'version = "1.5.5"' in _read("pyproject.toml")
    assert "TurboSparx [v1.5.5] - Quick Start" in _read("TurboSparx/README.txt")
    assert "TurboSparx [v1.5.5] - Windows package" in _read("TurboSparx/launcher/README.txt")
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "TurboSparx [v1.5.5] installer package" in manifest
    assert "v1.5.5 RELEASE DETAILS" in manifest
    assert "TurboSparx-Setup/1.5.5" in _read("TurboSparx/launcher/download_icons.ps1")

    # The new black rounded-square white bolt logo replaces the old artwork.
    png = (TURBOSPARX / "image.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png) > 1000
    bolt = _read("TurboSparx/icons/bolt.svg")
    assert "viewBox" in bolt and "#0b0b0d" in bolt.lower() and "#ffffff" in bolt.lower()
    assert "'bolt.svg'," in _read("TurboSparx/launcher/download_icons.ps1")
    index = _read("index.html")
    assert "rel=\"icon\" type=\"image/svg+xml\" href=\"data:image/svg+xml," in index
    assert "M168 42 L89 160 H137 L122 261 L214 129 H161 Z" in index
    ui = _read("TurboSparx/app/launcher_ui.py")
    assert "/icons/bolt-mask.svg" in ui
    assert "TURBOSPARX_BOLT_MASK_SVG" in text
    assert "TURBOSPARX_BOLT_ICON_SVG" in text


def test_v150_currency_helpers_and_validation():
    assert bot.normalise_currency(" gbp ") == "GBP"
    assert bot.normalise_currency("jpy") == "USD"
    assert bot.normalise_currency(None) == "USD"
    assert bot.parse_currency_rate("USD", 99) == 1.0
    assert bot.parse_currency_rate("GBP", "0.77") == pytest.approx(0.77)
    assert bot.parse_currency_rate("EUR", "") == pytest.approx(bot.default_currency_rate("EUR"))
    with pytest.raises(ValueError):
        bot.parse_currency_rate("GBP", "0")
    with pytest.raises(ValueError):
        bot.parse_currency_rate("EUR", "abc")
    assert bot.normalise_currency_rate("GBP", "0.8") == pytest.approx(0.8)
    assert bot.normalise_currency_rate("USD", 0.5) == 1.0


def test_v150_profile_schools_and_overrides_helpers():
    assert bot.normalise_profile_schools(["Beta", "alpha", "BETA", ""], "Alpha") == ["Alpha", "Beta"]
    assert bot.profile_school_list({"school": "One"}) == ["One"]
    assert bot.profile_school_list({"school": "One", "schools": ["One", "Two"]}) == ["One", "Two"]

    overrides = bot.normalise_profile_overrides({
        "provider": "OpenAI",
        "model_order": "[bad]",
        "delay_sec": "9",
        "hud_layout": "side-left",
        "browser": "Chrome",
        "study_mode": "on",
    }, strict=True)
    # model_order must be a list; scalar strings are ignored.
    assert overrides == {
        "provider": "openai",
        "delay_sec": 9,
        "hud_layout": "side-left",
        "browser": "chrome",
        "study_mode": True,
    }
    assert bot.normalise_profile_overrides({"provider": "junk", "delay_sec": ""}) == {}
    with pytest.raises(ValueError):
        bot.normalise_profile_overrides({"delay_sec": 999}, strict=True)

    order = [
        {"provider": "gemini", "model": "g1", "name": "G1", "vision": True, "tier": "free"},
        {"provider": "openai", "model": "o1", "name": "O1", "vision": False, "tier": "paid"},
    ]
    filtered = bot.apply_profile_model_overrides(order, {"provider": "openai"})
    assert [m["model"] for m in filtered] == ["o1"]
    custom = bot.apply_profile_model_overrides(order, {
        "provider": "openai",
        "model_order": [
            {"provider": "gemini", "model": "g2"},
            {"provider": "openai", "model": "o2"},
        ],
    })
    assert [m["model"] for m in custom] == ["o2", "g2"]
    assert [m["model"] for m in order] == ["g1", "o1"]


def test_v150_task_picker_helpers_and_discovery():
    picker = bot.normalise_task_picker([
        {"id": "flashcards", "label": "Flashcards", "enabled": False},
        {"id": "homework", "label": "Homework", "enabled": True},
    ])
    assert [item["id"] for item in picker[:2]] == ["flashcards", "homework"]
    assert picker[0]["enabled"] is False
    assert {item["id"] for item in picker} == {"homework", "revision", "times_tables", "flashcards"}
    assert "times table" in bot.task_picker_match({"id": "times_tables", "label": "Times tables"})
    assert bot.task_picker_match({"id": "x", "label": "TT Club"}) == ["tt club"]

    store = {}
    bot.task_picker_add_discovered(store, "TT Club")
    bot.task_picker_add_discovered(store, "tt club")
    labels = [item["label"] for item in store["task_picker"]]
    assert labels.count("TT Club") == 1
    assert labels[-1] == "TT Club"
    assert bot.normalise_task_picker(store["task_picker"]) == store["task_picker"]


def test_v150_retry_model_check_again_attempt_log_and_eta(monkeypatch):
    obj = object.__new__(bot.SparxBot)
    obj.model_order = [
        {"provider": "gemini", "model": "g1", "name": "G1", "vision": True, "tier": "free"},
        {"provider": "openai", "model": "o1", "name": "O1", "vision": False, "tier": "paid"},
    ]
    obj.provider_keys = {"gemini": "k", "openai": "k"}
    obj.ai_config = {"providers": {"gemini": {"models": [{"id": "g2", "name": "G2"}]}}}
    obj.model_name = "gemini:g1"
    obj.base_model = "gemini:g1"

    # Retry with picks a model for one question and leaves the saved order alone.
    obj._retry_model_requested = "gemini:g2"
    assert obj._consume_retry_model()["model"] == "g2"
    assert obj._retry_model_requested is None
    assert [m["model"] for m in obj.model_order] == ["g1", "o1"]
    # A History retry targets only the recorded question code.
    obj._retry_model_requested = "gemini:g2"
    obj._retry_model_code = "Q4"
    assert obj._consume_retry_model("Q1") is None
    assert obj._retry_model_requested == "gemini:g2"
    assert obj._consume_retry_model() is None
    assert obj._retry_model_requested == "gemini:g2"
    assert obj._consume_retry_model("q4")["model"] == "g2"
    assert obj._retry_model_code == ""
    obj._retry_model_requested = "auto"
    obj._retry_model_code = ""
    assert obj._consume_retry_model()["model"] == "o1"
    obj._retry_model_requested = "openai:missing"
    assert obj._consume_retry_model() is None
    monkeypatch.setattr(obj, "_ordered_models_for_request", lambda seq, has_visual=False: list(obj.model_order))
    sequence = obj._check_again_model_sequence("gemini:g1", False)
    assert [m["model"] for m in sequence] == ["o1", "g1"]
    assert [m["model"] for m in obj.model_order] == ["g1", "o1"]
    only = object.__new__(bot.SparxBot)
    only.model_order = [obj.model_order[0]]
    only.provider_keys = {"gemini": "k"}
    only.ai_config = {"providers": {}}
    monkeypatch.setattr(only, "_ordered_models_for_request", lambda seq, has_visual=False: list(only.model_order))
    repeat = only._check_again_model_sequence("gemini:g1", False)
    assert [m["model"] for m in repeat] == ["g1"]

    # Attempt logging keeps both the rejected and accepted tries for History.
    logged = object.__new__(bot.SparxBot)
    logged.attempt_log = []
    logged.model_name = "gemini:g1"
    logged.base_model = "gemini:g1"
    logged._current_question_text = "What is 2 + 2?"
    logged._log_attempt("Q1", "5", "rejected", pass_type="first", feedback="Not quite. Try again.")
    logged._log_attempt("Q1", "4", "accepted", pass_type="check_again", model="openai:o1")
    assert [a["result"] for a in logged.attempt_log] == ["rejected", "accepted"]
    assert logged.attempt_log[0]["feedback"].startswith("Not quite")
    assert logged.attempt_log[1]["model"] == "openai:o1"
    assert bot.SparxBot._extract_feedback_text("Not quite, the answer is wrong.") == "Not quite, the answer is wrong."
    assert bot.SparxBot._extract_feedback_text("") == ""

    # Queue ETA includes the rest of the current profile and later profiles.
    eta = object.__new__(bot.SparxBot)
    eta.queue_mode = True
    eta.queue_total = 4
    eta.queue_index = 1
    eta.queue_profile_names = ["A", "B", "C", "D"]
    eta.profile_name = "B"
    eta.session_started_at = bot.time.time()
    monkeypatch.setattr(bot, "load_recent_activity", lambda: [
        {"profile": name, "solved": 5, "duration_sec": 60} for name in ("A", "B", "C", "D")
    ])
    assert eta._queue_eta_seconds() == pytest.approx(180, abs=5)
    assert eta._format_eta_label(180) == "~3m left"
    assert eta._format_eta_label(30) == "~<1m left"
    assert eta._format_eta_label(3600) == "~1h left"


def test_v150_hud_and_launcher_ui_have_all_new_controls():
    hud = _read("TurboSparx/app/hud_script.py")
    for needle in (
        "ts-queue-card",
        "Profile ' + (qIndex + 1) + ' of ' + qTotal",
        "ts-queue-question",
        "ts-queue-eta",
        "ts-study-card",
        "__turbosparx_show_study_answer",
        "ts-retry-model",
        "ts-btn-retry",
        "Retry with&hellip;",
        "__turbosparx_retry_model_req",
        "currency_rate",
        "currencySymbol",
    ):
        assert needle in hud, needle

    ui = _read("TurboSparx/app/launcher_ui.py")
    for needle in (
        'id="offline-banner"',
        "No internet",
        "retryAfterReconnect",
        "window.addEventListener('online'",
        'id="undo-toast"',
        "bottom:24px",
        "left:50%",
        "Undo",
        "Ctrl+Z",
        "event.ctrlKey",
        "undo-toast-icon",
        "showUndoToast",
        "Schedule removed",
        'id="homework-picker-list"',
        "/api/save_task_picker",
        "saveHomeworkPicker",
        'id="new-profile-schools"',
        "new-profile-provider",
        "new-profile-model-order",
        "new-profile-delay-override",
        "new-profile-hud-layout",
        "new-profile-browser",
        "new-profile-study-mode",
        'id="dashboard-school-select"',
        'id="f-currency"',
        'id="f-currency-rate"',
        "currencyMeta",
        "formatMoney",
        'id="f-study-mode"',
        "/api/retry_question",
        "Retry with…",
        "Answer attempts",
        "Sparx feedback",
    ):
        assert needle in ui, needle


def test_v150_release_signing_and_package_manifests_are_wired():
    release = _read(".github/workflows/release.yml")
    for needle in (
        "sign_release.ps1",
        "WINDOWS_PFX_BASE64",
        "WINDOWS_PFX_PASSWORD",
        "Set-AuthenticodeSignature",
        "build_manifests.ps1",
        "TurboSparx-$TAG.sha256",
        "winget",
        "Scoop",
        "Get-FileHash",
        "${assets[@]}",
    ):
        signed = needle if needle == "Set-AuthenticodeSignature" else needle
        haystack = _read("scripts/sign_release.ps1") if signed == "Set-AuthenticodeSignature" else release
        assert signed in haystack, needle

    build_step = release[release.index("name: Build Windows release ZIP and portable EXE"):release.index("name: Write winget manifest and Scoop manifest")]
    assert "WINDOWS_PFX_BASE64" in build_step
    assert "WINDOWS_PFX_PASSWORD" in build_step
    assert "TurboSparx-$TAG-manifests.zip" in release
    signer = _read("scripts/sign_release.ps1")
    assert "WINDOWS_PFX_PASSWORD is required" in signer
    assert ".bat" not in signer.split("$extensions = @(")[1].split(")")[0]
    assert ".py" not in signer.split("$extensions = @(")[1].split(")")[0]
    assert "No signable files" in signer

    winget_version = _read("packaging/winget/x3studios.TurboSparx.yaml")
    winget_installer = _read("packaging/winget/x3studios.TurboSparx.installer.yaml")
    winget_locale = _read("packaging/winget/x3studios.TurboSparx.locale.en-GB.yaml")
    for content in (winget_version, winget_installer, winget_locale):
        assert "x3studios.TurboSparx" in content
        assert "__VERSION__" in content
        assert "PackageVersion: __VERSION__" in content
    assert "ManifestType: version" in winget_version
    assert "ManifestType: installer" in winget_installer
    assert "ManifestType: defaultLocale" in winget_locale
    assert "InstallerType: portable" in winget_installer
    assert "InstallerSha256: __EXE_SHA256__" in winget_installer
    assert "TurboSparx-__TAG__-01-windows.exe" in winget_installer
    assert "run.bat" not in winget_installer
    for content in (winget_version, winget_installer, winget_locale):
        assert "ManifestVersion: 1.28.0" in content
        assert "1.28.0.schema.json" in content

    scoop = json.loads(_read("packaging/scoop/turbosparx.json"))
    assert scoop["version"] == "__VERSION__"
    assert scoop["hash"] == "__SHA256__"
    assert scoop["url"] == "https://github.com/x3studios/home/releases/download/__TAG__/TurboSparx-__TAG__-02-windows.zip"
    assert "TurboSparx-v$version-02-windows.zip" in scoop["autoupdate"]["url"]
    assert scoop["bin"][0] == ["run.bat", "turbosparx"]

    assert (ROOT / "scripts/sign_release.ps1").is_file()
    assert (ROOT / "scripts/build_manifests.ps1").is_file()
    readme = _read("README.md")
    assert "WINDOWS_PFX_BASE64" in readme
    assert "winget install x3studios.TurboSparx" in readme
    assert "scoop install turbosparx" in readme
