import json

import pytest

import turbosparx_bot as bot


def test_password_migration_and_recovery(tmp_path, monkeypatch):
    path = tmp_path / "profiles.json"
    monkeypatch.setattr(bot, "PROFILES_FILE", path)
    password = "  example-secret  "
    path.write_text(json.dumps({"profiles": {"Alice": {"password": password}}}))
    state = bot.load_profiles_store()
    assert state["profiles"]["Alice"]["password"] == password
    assert password not in path.read_text()
    bot.save_profiles_store(state)
    assert password not in path.with_suffix(".json.bak").read_text()
    path.write_text("{")
    assert bot.load_profiles_store()["profiles"]["Alice"]["password"] == password
    assert json.loads(path.read_text())["profiles"]["Alice"]["password_enc"]


def test_invalid_profile_is_preserved(tmp_path, monkeypatch):
    path = tmp_path / "profiles.json"
    monkeypatch.setattr(bot, "PROFILES_FILE", path)
    path.write_text("{")
    with pytest.raises(RuntimeError):
        bot.load_profiles_store()
    assert path.read_text() == "{"


def test_atomic_failure_preserves_original(tmp_path, monkeypatch):
    path = tmp_path / "usage.json"
    path.write_text("{}")

    def fail(*args):
        raise OSError("disk error")

    monkeypatch.setattr(bot.os, "replace", fail)
    with pytest.raises(OSError):
        bot._atomic_json(path, {"new": 1})
    assert path.read_text() == "{}"
    assert list(tmp_path.iterdir()) == [path]


def test_corrupt_update_is_discarded(tmp_path, monkeypatch):
    def fake_download(url, target, **kwargs):
        target.write_bytes(b"corrupt")

    monkeypatch.setattr(bot, "_download_url", fake_download)
    release = {
        "asset_name": "TurboSparx-v1.7.1.zip",
        "asset_url": bot.GITHUB_DOWNLOAD_PREFIX + "v1.7.1/TurboSparx-v1.7.1.zip",
        "digest": "sha256:" + "0" * 64,
    }
    with pytest.raises(ValueError, match="checksum"):
        bot.download_update_zip(release, tmp_path)
    assert not list(tmp_path.iterdir())


def test_runtime_cache_rechecks_changed_and_missing_files(tmp_path):
    import runpy
    from pathlib import Path

    bootstrap = Path(__file__).resolve().parents[1] / "TurboSparx" / "launcher" / "unix" / "bootstrap.py"
    api = runpy.run_path(str(bootstrap))
    paths = [tmp_path / name for name in ("python", "stamp", "genai", "playwright", "browser")]
    for path in paths:
        path.write_bytes(b"test")
        path.chmod(0o755)
    cache = tmp_path / "cache.json"
    cache.write_text(json.dumps(api["runtime_signature"](paths)))
    valid = api["cached_runtime_valid"]
    assert valid(cache, paths[0])
    paths[-1].write_bytes(b"changed")
    assert not valid(cache, paths[0])
    paths[-1].unlink()
    assert not valid(cache, paths[0])
    cache.write_text("{")
    assert not valid(cache, paths[0])
