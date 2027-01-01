"""Node harness tests for the standalone Android/iOS mobile bridge (v1.7.1)."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "packaging" / "mobile" / "turbosparx-mobile-bridge.js"

HARNESS = r"""
const fs = require('fs');
const vm = require('vm');

const bridgePath = process.argv[2];
const bridgeSource = fs.readFileSync(bridgePath, 'utf8');

function makeStorage(initial) {
  const map = Object.assign({}, initial || {});
  return {
    _map: map,
    getItem(key) { return Object.prototype.hasOwnProperty.call(map, key) ? map[key] : null; },
    setItem(key, value) { map[key] = String(value); },
    removeItem(key) { delete map[key]; },
    clear() { Object.keys(map).forEach(key => { delete map[key]; }); },
    key(index) { return Object.keys(map)[index] || null; },
    get length() { return Object.keys(map).length; }
  };
}

function boot(storage, nativeFetchImpl, platform) {
  const external = [];
  const opened = [];
  const sandbox = {
    localStorage: storage,
    fetch: nativeFetchImpl,
    location: { origin: 'null', href: 'file:///android_asset/www/index.html' },
    URL, Response, Headers, setTimeout, clearTimeout, console,
    TurboSparxMobile: {
      openExternal(url) { external.push(url); },
      getPlatform() { return platform || 'android'; }
    },
    open(url) { opened.push(url); return null; },
    alert() {},
    confirm() { return true; }
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  sandbox.__TS_MOBILE_BOOTSTRAP__ = {
    version: '1.7.1',
    app_name: 'TurboSparx v1.7.1',
    app_brand: 'TurboSparx',
    changelog_history: [
      { version: '1.7.1', title: "What's new in TurboSparx v1.7.1", notes: ['Standalone mobile apps.'] }
    ],
    auto_resume_queue: false
  };
  vm.createContext(sandbox);
  vm.runInContext(bridgeSource, sandbox, { filename: 'turbosparx-mobile-bridge.js' });
  return { sandbox, external, opened };
}

async function call(sandbox, path, method, body) {
  const init = { method: method || 'GET', headers: { 'Content-Type': 'application/json' } };
  if (body !== undefined) init.body = JSON.stringify(body);
  const res = await sandbox.fetch(path, init);
  let json = null;
  try { json = await res.json(); } catch (e) { json = null; }
  return { status: res.status, body: json };
}

const results = {};

(async () => {
  // 1. Standalone first boot, setup flow, state masking, launch and reload persistence.
  const offline = () => Promise.reject(new Error('offline'));
  const storage = makeStorage();
  const first = boot(storage, offline, 'android');
  const w = first.sandbox;
  results.flags = {
    bridge: w.__TS_MOBILE_BRIDGE__ === true,
    standalone: w.__TS_MOBILE_STANDALONE__ === true,
    bootstrapVersion: w.__TS_MOBILE_BOOTSTRAP__ && w.__TS_MOBILE_BOOTSTRAP__.version,
    pairingStatus: w.TurboSparxPairing.getStatus()
  };
  results.initial = await call(w, '/api/state');
  results.offlineUpdate = await call(w, '/api/check_update');
  const update = boot({}, async () => ({ok: true, json: async () => ({tag_name: 'v1.8.0'})}), 'android');
  results.checkUpdate = await call(update.sandbox, '/api/check_update');

  const discover = await call(w, '/api/discover_models', 'POST', {
    provider: 'gemini', api_key: 'AIza-secret-test-key-1234'
  });
  results.discover = {
    status: discover.status,
    ok: discover.body && discover.body.ok,
    models: discover.body && discover.body.models && discover.body.models.length,
    aiConfigKeyHidden: Boolean(discover.body && discover.body.ai_config
      && discover.body.ai_config.providers
      && discover.body.ai_config.providers.gemini
      && discover.body.ai_config.providers.gemini.has_key
      && !discover.body.ai_config.providers.gemini.key)
  };
  const modelEntries = ((discover.body && discover.body.ai_config && discover.body.ai_config.model_order) || [])
    .slice(0, 2);
  results.saveAi = await call(w, '/api/save_ai_config', 'POST', {
    provider: 'gemini', model_order: modelEntries, smart_save: true, layout: 'corner'
  });
  results.saveSettings = await call(w, '/api/save_settings', 'POST', {
    preferred_browser: 'auto', auto_update: true
  });
  results.saveProfile = await call(w, '/api/save_profile', 'POST', {
    profile_name: 'Phone Test', school: 'Test School', username: 'student', password: 'secret',
    login_mode: 'sparx', delay_sec: 2, model: 'gemini:gemini-2.5-flash', resume: false,
    track_bookwork: true
  });
  results.onboarding = await call(w, '/api/onboarding/complete', 'POST', {});
  results.stateAfterSetup = await call(w, '/api/state');

  // 2. Reload: a fresh bridge instance sharing localStorage keeps everything.
  const second = boot(storage, offline, 'android');
  results.afterReload = await call(second.sandbox, '/api/state');
  results.launch = await call(second.sandbox, '/api/launch', 'POST', {
    profile_name: 'Phone Test', model: 'gemini:gemini-2.5-flash'
  });
  results.externalAfterLaunch = second.external.slice();
  results.openHome = await call(second.sandbox, '/api/open_home', 'POST', {});
  results.externalAfterHome = second.external.slice();
  results.unknownRoute = await call(second.sandbox, '/api/not_a_real_endpoint');
  results.pairingCodeBlocked = await call(second.sandbox, '/api/pairing/code', 'POST', {});
  results.pairingInfo = await call(second.sandbox, '/api/pairing/info');

  // 3. Delete profile -> undo restores it; second undo fails.
  const deleted = await call(second.sandbox, '/api/delete_profile', 'POST', { name: 'Phone Test' });
  results.deleted = { status: deleted.status, undo: deleted.body && deleted.body.undo, profiles: deleted.body && Object.keys(deleted.body.profiles || {}) };
  const undoToken = deleted.body && deleted.body.undo && deleted.body.undo.token;
  results.undo = await call(second.sandbox, '/api/undo', 'POST', { token: undoToken });
  results.undoAgain = await call(second.sandbox, '/api/undo', 'POST', { token: undoToken });

  // 4. Usage reset -> undo restores the previous usage bucket.
  results.usageReset = await call(second.sandbox, '/api/reset_usage', 'POST', { scope: 'all' });

  // 5. Clear cache -> undo cancels the pending maintenance state.
  const clear1 = await call(second.sandbox, '/api/clear_cache', 'POST', {});
  results.clearCache = { status: clear1.status, undo: clear1.body && clear1.body.undo };
  const clearToken = clear1.body && clear1.body.undo && clear1.body.undo.token;
  results.clearUndo = await call(second.sandbox, '/api/undo', 'POST', { token: clearToken });
  results.clearAgain = await call(second.sandbox, '/api/clear_cache', 'POST', {});

  // 6. Pairing: failures never reject, success stores pairing and forwards with X-Pair-Token.
  const pairStorage = makeStorage();
  const calls = [];
  const pairedNativeFetch = (url, init) => {
    const headers = Object.assign({}, (init && init.headers) || {});
    calls.push({ url: String(url), method: (init && init.method) || 'GET', headers });
    if (String(url).endsWith('/api/pair')) {
      const body = JSON.parse(String((init && init.body) || '{}'));
      if (body.code === 'GOOD-CODE') {
        return Promise.resolve(new Response(JSON.stringify({
          ok: true, token: 'paired-token-abc', device_name: 'My Phone', server_name: 'Study PC'
        }), { status: 200, headers: { 'Content-Type': 'application/json' } }));
      }
      return Promise.resolve(new Response(JSON.stringify({ ok: false, error: 'Invalid or expired pairing code.' }),
        { status: 403, headers: { 'Content-Type': 'application/json' } }));
    }
    if (String(url).endsWith('/api/state')) {
      return Promise.resolve(new Response(JSON.stringify({
        ok: true, version: '1.7.1', profiles: { 'PC Profile': {} }, active_profile: 'PC Profile',
        onboarding_complete: true, pairing: { enabled: true }
      }), { status: 200, headers: { 'Content-Type': 'application/json' } }));
    }
    return Promise.resolve(new Response(JSON.stringify({ ok: true, echoed: true }),
      { status: 200, headers: { 'Content-Type': 'application/json' } }));
  };
  const paired = boot(pairStorage, pairedNativeFetch, 'ios');
  const pairing = paired.sandbox.TurboSparxPairing;
  results.pairInvalidUrl = await pairing.pair('not a url at all', 'GOOD-CODE', 'My Phone');
  results.pairBad = await pairing.pair('192.168.1.50:8765', 'BAD-CODE', 'My Phone');
  results.pairGood = await pairing.pair('192.168.1.50:8765/', 'GOOD-CODE', 'My Phone');
  results.pairedStatus = pairing.getStatus();
  results.storedPairingKeyWhilePaired = pairStorage.getItem('ts_mobile_pairing_v1');
  results.pairedState = await call(paired.sandbox, '/api/state');
  results.pairedSpoofedHeader = await call(paired.sandbox, '/api/save_settings', 'POST', {});
  const spoofCall = calls[calls.length - 1];
  const spoofed = await paired.sandbox.fetch('/api/state', {
    headers: { 'x-pair-token': 'attacker', 'X-Pair-Token': 'attacker', 'Content-Type': 'application/json' }
  });
  results.spoofedHeaders = { status: spoofed.status, lastHeaders: calls[calls.length - 1].headers };
  const externalCall = await paired.sandbox.fetch('https://example.com/elsewhere');
  results.nonApiPassthrough = { status: externalCall.status, lastUrl: calls[calls.length - 1].url,
    lastHeaders: calls[calls.length - 1].headers };
  results.forwardCalls = calls.filter(c => String(c.url).includes('/api/pair') || String(c.url).includes('/api/save_settings'))
    .map(c => ({ url: c.url, method: c.method, token: c.headers['X-Pair-Token'] || '', contentType: c.headers['Content-Type'] || '' }));
  results.unpair = pairing.unpair();
  results.afterUnpairState = await call(paired.sandbox, '/api/state');

  results.storedPairingKey = pairStorage.getItem('ts_mobile_pairing_v1');
  results.storeKeys = Object.keys(JSON.parse(storage.getItem('ts_mobile_store_v1') || '{}'));
  results.localStorageKeys = Object.keys(storage._map);

  process.stdout.write(JSON.stringify(results));
})().catch(err => {
  process.stderr.write(String(err && err.stack ? err.stack : err));
  process.exit(1);
});
"""


def _run_bridge_harness() -> dict:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the standalone mobile bridge harness")
    assert BRIDGE.is_file(), "packaging/mobile/turbosparx-mobile-bridge.js is missing"
    with tempfile.TemporaryDirectory(prefix="ts_v156_bridge_") as tmp:
        harness = Path(tmp) / "harness.js"
        harness.write_text(HARNESS, encoding="utf-8")
        completed = subprocess.run(
            [node, str(harness), str(BRIDGE)],
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    return json.loads(completed.stdout)


def test_v156_mobile_bridge_standalone_first_run_and_state_masking():
    results = _run_bridge_harness()
    flags = results["flags"]
    assert flags["bridge"] is True and flags["standalone"] is True
    assert flags["bootstrapVersion"] == "1.7.1"
    assert flags["pairingStatus"]["paired"] is False
    assert flags["pairingStatus"]["mode"] == "standalone"
    assert flags["pairingStatus"]["platform"] == "android"

    initial = results["initial"]
    assert initial["status"] == 200
    assert initial["body"]["version"] == "1.7.1"
    assert initial["body"]["onboarding_complete"] is False
    assert initial["body"]["api_key"] == ""
    assert len(initial["body"]["changelog_history"]) >= 1
    assert initial["body"]["pairing"]["enabled"] is False

    assert results["offlineUpdate"]["status"] == 503
    check = results["checkUpdate"]
    assert check["status"] == 200 and check["body"]["ok"] is True
    assert check["body"]["status"] == "mobile" and check["body"]["available"] is True

    assert results["discover"]["status"] == 200 and results["discover"]["ok"] is True
    assert results["discover"]["models"] >= 1
    assert results["discover"]["aiConfigKeyHidden"] is True
    for key in ("saveAi", "saveSettings", "saveProfile", "onboarding"):
        assert results[key]["status"] == 200, (key, results[key])
        assert results[key]["body"]["ok"] is True, (key, results[key])

    state = results["stateAfterSetup"]
    assert state["status"] == 200
    body = state["body"]
    assert body["onboarding_complete"] is True
    assert "Phone Test" in body["profiles"]
    assert body["active_profile"] == "Phone Test"
    assert body["api_key"] == ""
    assert "AIza-secret-test-key-1234" not in json.dumps(body)
    assert body["key_info"]["has_key"] is True
    assert "AIza-secret" not in json.dumps(body["key_info"])
    gemini = body["ai_config"]["providers"]["gemini"]
    assert gemini["has_key"] is True and "key" not in gemini
    assert "AIza-secret-test-key-1234" not in json.dumps(results)

    # Raw API key lives only in the local standalone store on the device.
    assert "ts_mobile_store_v1" in results["localStorageKeys"]
    assert "profiles" in results["storeKeys"] and "ai_config" in results["storeKeys"]


def test_v156_mobile_bridge_reload_launch_undo_and_pairing():
    results = _run_bridge_harness()
    reloaded = results["afterReload"]["body"]
    assert reloaded["onboarding_complete"] is True
    assert reloaded["active_profile"] == "Phone Test"
    assert "AIza-secret-test-key-1234" not in json.dumps(reloaded)

    launch = results["launch"]
    assert launch["status"] == 200 and launch["body"]["ok"] is True
    assert launch["body"]["launched"] is True and launch["body"]["mobile"] is True
    assert "https://www.sparx.co.uk/login" in results["externalAfterLaunch"]
    assert results["openHome"]["status"] == 200
    assert "https://x3studios.github.io/home/" in results["externalAfterHome"]

    assert results["unknownRoute"]["status"] == 404
    assert results["pairingCodeBlocked"]["status"] == 400
    assert "PC" in results["pairingCodeBlocked"]["body"]["error"]
    assert results["pairingInfo"]["status"] == 200 and results["pairingInfo"]["body"]["enabled"] is False

    deleted = results["deleted"]
    assert deleted["status"] == 200
    assert deleted["profiles"] == []
    assert deleted["undo"] and deleted["undo"]["token"]
    restored = results["undo"]
    assert restored["status"] == 200 and restored["body"]["ok"] is True
    assert "Phone Test" in restored["body"]["profiles"]
    assert restored["body"]["active_profile"] == "Phone Test"
    assert results["undoAgain"]["status"] == 400
    assert "Undo window" in results["undoAgain"]["body"]["error"]

    assert results["usageReset"]["status"] == 200 and results["usageReset"]["body"]["undo"]["token"]
    assert results["clearCache"]["status"] == 200 and results["clearCache"]["undo"]["token"]
    assert results["clearUndo"]["status"] == 200
    assert results["clearUndo"]["body"]["restored"] == "clear-cache"
    assert results["clearAgain"]["status"] == 200 and results["clearAgain"]["body"]["ok"] is True

    # Pairing validation: never throws; errors surface as {ok:false, error}.
    assert results["pairInvalidUrl"]["ok"] is False
    assert "PC address" in results["pairInvalidUrl"]["error"]
    assert results["pairBad"]["ok"] is False
    assert results["pairBad"]["error"] == "Invalid or expired pairing code."
    assert "status" not in results["pairBad"]

    assert results["pairGood"]["ok"] is True
    status = results["pairedStatus"]
    assert status["paired"] is True and status["mode"] == "paired"
    assert status["baseUrl"] == "http://192.168.1.50:8765"
    assert status["serverName"] == "Study PC"
    assert status["deviceName"] == "My Phone"
    assert status["platform"] == "ios"
    stored = json.loads(results["storedPairingKeyWhilePaired"])
    assert stored["token"] == "paired-token-abc"
    assert stored["baseUrl"] == "http://192.168.1.50:8765"

    # Paired mode forwards /api/* to the PC with the stored pair token (spoofed headers dropped).
    paired_state = results["pairedState"]
    assert paired_state["status"] == 200
    assert "PC Profile" in paired_state["body"]["profiles"]
    assert results["pairedSpoofedHeader"]["status"] == 200 and results["pairedSpoofedHeader"]["body"]["echoed"] is True
    assert results["spoofedHeaders"]["status"] == 200
    assert results["spoofedHeaders"]["lastHeaders"]["X-Pair-Token"] == "paired-token-abc"
    assert "x-pair-token" not in results["spoofedHeaders"]["lastHeaders"]
    assert results["nonApiPassthrough"]["lastUrl"] == "https://example.com/elsewhere"
    assert results["nonApiPassthrough"]["lastHeaders"].get("X-Pair-Token") is None

    forward = results["forwardCalls"]
    pair_calls = [c for c in forward if c["url"].endswith("/api/pair")]
    assert len(pair_calls) == 2
    assert all(c["token"] == "" for c in pair_calls)
    saves = [c for c in forward if c["url"].endswith("/api/save_settings")]
    assert saves == [{
        "url": "http://192.168.1.50:8765/api/save_settings",
        "method": "POST",
        "token": "paired-token-abc",
        "contentType": "application/json",
    }]

    assert results["unpair"]["ok"] is True
    assert results["unpair"]["status"]["paired"] is False
    assert results["unpair"]["status"]["platform"] == "ios"
    assert results["storedPairingKey"] is None
    # After unpairing, requests stay local (fresh standalone store, PC data no longer served).
    assert results["afterUnpairState"]["status"] == 200
    assert results["afterUnpairState"]["body"]["version"] == "1.7.1"
    assert "PC Profile" not in results["afterUnpairState"]["body"]["profiles"]
