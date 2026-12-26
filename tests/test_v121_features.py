"""Offline tests for v1.2.9: full-screen, every-edge landing-page confetti."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

VIEWPORTS = [
    (320, 480),
    (360, 800),
    (390, 844),
    (430, 932),
    (768, 1024),
    (1024, 768),
    (1280, 800),
    (1366, 768),
    (1440, 900),
    (1920, 1080),
    (2560, 1080),
    (3440, 1440),
    (3840, 2160),
    (2560, 600),
    (800, 300),
]
SEEDS = (1, 2, 3)
BIN_COLS = 8
BIN_ROWS = 5


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _confetti_source() -> str:
    html = _read("index.html")
    start = html.rindex("/*", 0, html.index("1b. RELEASE CONFETTI"))
    end = html.rindex("/*", 0, html.index("2. COUNTDOWN", start))
    return html[start:end]


RUNNER = r"""
const fs = require('fs');
const vm = require('vm');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

const NORMAL_EPILOGUE = `
  const __cols = __binCols, __rows = __binRows, __bins = __cols * __rows;
  const __up = new Array(__bins).fill(0);
  const __down = new Array(__bins).fill(0);
  let __elapsed = 0, __maxVisible = 0;
  let __minX = Infinity, __maxX = -Infinity, __minY = Infinity, __maxY = -Infinity;
  startConfetti();
  const __plan = JSON.parse(JSON.stringify(confettiPending));
  const __dt = 1000 / 60;
  let __t = 0;
  while (confettiRunning && __t < 20000) {
    __t += __dt;
    confettiFrame(__t);
    for (let i = 0; i < confettiPieces.length; i++) {
      const p = confettiPieces[i];
      if (p.x >= 0 && p.x <= confettiW && p.y >= 0 && p.y <= confettiH) {
        const c = Math.max(0, Math.min(__cols - 1, Math.floor(p.x / confettiW * __cols)));
        const r = Math.max(0, Math.min(__rows - 1, Math.floor(p.y / confettiH * __rows)));
        const bin = r * __cols + c;
        if (p.vy < 0) __up[bin]++; else __down[bin]++;
        if (p.x < __minX) __minX = p.x;
        if (p.x > __maxX) __maxX = p.x;
        if (p.y < __minY) __minY = p.y;
        if (p.y > __maxY) __maxY = p.y;
      }
    }
    if (confettiPieces.length > __maxVisible) __maxVisible = confettiPieces.length;
  }
  globalThis.__result = {
    mode: 'normal',
    finished: !confettiRunning,
    elapsedMs: __t,
    maxVisiblePieces: __maxVisible,
    up: __up,
    down: __down,
    minX: __minX, maxX: __maxX, minY: __minY, maxY: __maxY,
    plan: __plan,
    w: confettiW, h: confettiH,
  };
`;

const REDUCED_EPILOGUE = `
  startConfetti();
  const __runningAfterStart = confettiRunning;
  const __pendingAfterStart = confettiPending.length;
  const __piecesAfterStart = confettiPieces.length;
  const __rocketsAfterStart = confettiRockets.length;
  const __flashesAfterStart = confettiFlashes.length;
  const __displayAfterStart = confettiCanvas.style.display;
  const __drawOpsAfterStart = __ctx.__drawOps;
  const __timeoutCount = __timeouts.length;
  const __timeoutMs = __timeouts.length ? __timeouts[0].ms : 0;
  for (let i = 0; i < __timeouts.length; i++) __timeouts[i].fn();
  globalThis.__result = {
    mode: 'reduced',
    runningAfterStart: __runningAfterStart,
    pendingAfterStart: __pendingAfterStart,
    piecesAfterStart: __piecesAfterStart,
    rocketsAfterStart: __rocketsAfterStart,
    flashesAfterStart: __flashesAfterStart,
    displayAfterStart: __displayAfterStart,
    drawOpsAfterStart: __drawOpsAfterStart,
    timeoutCount: __timeoutCount,
    timeoutMs: __timeoutMs,
    runningAfterTimeout: confettiRunning,
    displayAfterTimeout: confettiCanvas.style.display,
    clearedAfterTimeout: confettiPieces.length + confettiPending.length + confettiRockets.length + confettiFlashes.length,
  };
`;

function runOne(spec) {
  const W = spec.w, H = spec.h;
  let rng = (spec.seed || 1) >>> 0;
  function nextRand() {
    rng = (Math.imul(rng, 1664525) + 1013904223) >>> 0;
    return rng;
  }
  const gradient = { addColorStop: function () {} };
  const ctxTarget = {
    __drawOps: 0,
    createRadialGradient: function () { return gradient; },
  };
  const ctx = new Proxy(ctxTarget, {
    get: function (target, prop) {
      if (prop in target) return target[prop];
      return function () { target.__drawOps++; };
    },
    set: function (target, prop, value) { target[prop] = value; return true; },
  });
  const canvas = {
    width: 0, height: 0, style: { display: 'none' },
    getContext: function () { return ctx; },
  };
  const timeouts = [];
  const windowObj = {
    devicePixelRatio: 1.5,
    innerWidth: W,
    innerHeight: H,
    crypto: {
      getRandomValues: function (buf) {
        for (let i = 0; i < buf.length; i++) buf[i] = nextRand();
        return buf;
      },
    },
    requestAnimationFrame: function () { return 1; },
    cancelAnimationFrame: function () {},
    setTimeout: function (fn, ms) { timeouts.push({ fn: fn, ms: ms }); return timeouts.length; },
    addEventListener: function () {},
    visualViewport: { addEventListener: function () {} },
    matchMedia: function (query) {
      return { matches: !!spec.reduced && /reduce/.test(query) };
    },
  };
  const documentObj = {
    documentElement: { clientWidth: W, clientHeight: H },
    getElementById: function (id) { return id === 'confetti-field' ? canvas : null; },
  };
  const sandbox = {
    window: windowObj,
    document: documentObj,
    performance: { now: function () { return 0; } },
    console: console,
    Date: Date,
    Math: Math,
    Uint32Array: Uint32Array,
    __ctx: ctx,
    __timeouts: timeouts,
    __binCols: payload.binCols,
    __binRows: payload.binRows,
  };
  vm.createContext(sandbox);
  const prelude = 'const prefersReducedMotion = ' + (spec.reduced ? 'true' : 'false') + ';\n';
  const epilogue = spec.reduced ? REDUCED_EPILOGUE : NORMAL_EPILOGUE;
  vm.runInContext(prelude + payload.source + '\n' + epilogue, sandbox, { timeout: 30000 });
  return sandbox.__result;
}

const results = {};
for (const spec of payload.specs) {
  results[spec.key] = runOne(spec);
}
fs.writeFileSync(process.argv[3], JSON.stringify(results));
"""


def test_v121_version_pins_and_docs():
    assert 'version = "1.3.2"' in _read("pyproject.toml")
    bot = _read("TurboSparx/app/turbosparx_bot.py")
    assert bot.count('APP_VERSION = "1.3.2"') == 1
    assert "TurboSparx-Setup/1.3.2" in _read("TurboSparx/launcher/download_icons.ps1")
    assert "TurboSparx-Setup/1.2.0" not in _read("TurboSparx/launcher/download_icons.ps1")

    for path in (
        "TurboSparx/README.txt",
        "TurboSparx/launcher/README.txt",
        "TurboSparx/launcher/INSTALLER_FILES.txt",
    ):
        text = _read(path)
        assert "TurboSparx [v1.3.2]" in text, path
        assert "TurboSparx [v1.2.0]" not in text, path
    manifest = _read("TurboSparx/launcher/INSTALLER_FILES.txt")
    assert "v1.3.2 APP BEHAVIOUR" in manifest

    github = _read("README.md")
    assert "v1.3.2" in github
    assert "confetti" in github.lower()


def test_package_readme_stays_short_ascii_and_mentions_v121_confetti():
    raw = (ROOT / "TurboSparx/README.txt").read_bytes()
    assert len(raw) < 3000
    assert len(raw.splitlines()) <= 60
    assert raw.count(b"\r\n") == raw.count(b"\n")
    text = raw.decode("ascii")
    assert "TurboSparx [v1.3.2] - Quick Start" in text
    for phrase in (
        "Landing confetti",
        "side cannons",
        "bottom fans",
        "fireworks",
    ):
        assert phrase in text, phrase
    # The v1.2.0 behaviour notes stay in the shipped Quick Start.
    for phrase in (
        "provider logos",
        "session history with per-session bookwork",
        "custom dark Time picker",
        "themed error screen",
    ):
        assert phrase in text, phrase


def test_confetti_simulation_covers_every_screen_region_and_edge():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is required for the offline confetti motion simulation")

    specs = []
    for w, h in VIEWPORTS:
        for seed in SEEDS:
            specs.append({"key": f"{w}x{h}:{seed}", "w": w, "h": h, "seed": seed, "reduced": False})
    for w, h in ((320, 480), (1280, 800)):
        specs.append({"key": f"reduced:{w}x{h}", "w": w, "h": h, "seed": 1, "reduced": True})

    with tempfile.TemporaryDirectory(prefix="ts_v121_confetti_") as tmp:
        tmpdir = Path(tmp)
        runner = tmpdir / "runner.js"
        payload = tmpdir / "payload.json"
        output = tmpdir / "out.json"
        runner.write_text(RUNNER, encoding="utf-8")
        payload.write_text(
            json.dumps(
                {
                    "source": _confetti_source(),
                    "specs": specs,
                    "binCols": BIN_COLS,
                    "binRows": BIN_ROWS,
                }
            ),
            encoding="utf-8",
        )
        result = subprocess.run(
            [node, str(runner), str(payload), str(output)],
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        results = json.loads(output.read_text(encoding="utf-8"))

    for spec in specs:
        if spec["reduced"]:
            continue
        key = spec["key"]
        w, h = spec["w"], spec["h"]
        compact = min(w, h) < 560
        r = results[key]

        # The whole show runs and finishes on its own without getting stuck.
        assert r["finished"] is True, key
        assert r["elapsedMs"] <= 9000, key
        assert r["maxVisiblePieces"] >= 80, key

        # Every cell of an 8x5 grid over the viewport sees pieces moving both
        # upward and downward, so confetti rises and falls everywhere on screen
        # (corners and edges included) at phone, desktop and ultrawide sizes.
        up, down = r["up"], r["down"]
        assert len(up) == BIN_COLS * BIN_ROWS and len(down) == BIN_COLS * BIN_ROWS, key
        missing_up = [i for i, v in enumerate(up) if v <= 0]
        missing_down = [i for i, v in enumerate(down) if v <= 0]
        assert not missing_up, f"{key} has no upward motion in bins {missing_up}"
        assert not missing_down, f"{key} has no downward motion in bins {missing_down}"

        # Pieces reach all four edges of the actual viewport.
        assert r["minX"] <= 2 and r["maxX"] >= w - 2, key
        assert r["minY"] <= 2 and r["maxY"] >= h - 2, key

        # Planned emitters cover the bottom edge, both sides and a full grid.
        plan = r["plan"]
        times = [e["at"] for e in plan]
        assert times == sorted(times), key
        fans = [e for e in plan if e["kind"] == "fan"]
        fireworks = [e for e in plan if e["kind"] == "firework"]
        bottom = [e for e in fans if e["y"] > h]
        left = [e for e in fans if e["x"] < 0]
        right = [e for e in fans if e["x"] > w]

        side_rows = 3 if compact else 4
        assert len(left) == side_rows and len(right) == side_rows, key
        assert len({round(e["y"], 3) for e in left}) == side_rows, key
        for side in (left, right):
            assert min(e["y"] for e in side) <= 0.3 * h, key
            assert max(e["y"] for e in side) >= 0.85 * h, key

        # Bottom cannons span the full width in evenly spread lanes plus
        # repeated full-width fountains.
        assert len(bottom) >= (17 if compact else 20), key
        assert min(e["x"] for e in bottom) <= 0.15 * w, key
        assert max(e["x"] for e in bottom) >= 0.85 * w, key
        assert all(e["driftLimit"] == pytest.approx(w * 0.62) for e in fans), key
        assert all(e["count"] >= 8 for e in fans), key

        # Fireworks burst once in every cell of a 2x2 (compact) or 3x2 grid
        # covering top and lower rows across the full width.
        cols = 2 if compact else 3
        rows = 2
        grid_fireworks = [event for event in fireworks if not event.get("random")]
        random_fireworks = [event for event in fireworks if event.get("random")]
        assert len(grid_fireworks) == cols * rows, key
        assert len(random_fireworks) >= 1, key
        assert all(0.07 * w <= event["x"] <= 0.93 * w for event in random_fireworks), key
        assert all(0.14 * h <= event["y"] <= 0.82 * h for event in random_fireworks), key
        cells = set()
        col_width = w / cols
        for event in grid_fireworks:
            col = min(cols - 1, int(event["x"] / col_width))
            row = 0 if event["y"] < 0.45 * h else 1
            cells.add((col, row))
            if row == 0:
                assert 0.13 * h - 1e-6 <= event["y"] <= 0.33 * h + 1e-6, key
            else:
                assert 0.54 * h - 1e-6 <= event["y"] <= 0.74 * h + 1e-6, key
        assert cells == {(c, r) for c in range(cols) for r in range(rows)}, key

    # Reduced motion keeps a calm still frame of the whole-screen show and
    # clears the overlay when its timeout finishes.
    for key in ("reduced:320x480", "reduced:1280x800"):
        r = results[key]
        assert r["mode"] == "reduced", key
        assert r["runningAfterStart"] is True, key
        assert r["pendingAfterStart"] == 0, key
        assert r["piecesAfterStart"] >= 20, key
        assert r["rocketsAfterStart"] == 0 and r["flashesAfterStart"] == 0, key
        assert r["displayAfterStart"] == "block", key
        assert r["drawOpsAfterStart"] >= r["piecesAfterStart"], key
        assert r["timeoutCount"] == 1 and r["timeoutMs"] == 3200, key
        assert r["runningAfterTimeout"] is False, key
        assert r["displayAfterTimeout"] == "none", key
        assert r["clearedAfterTimeout"] == 0, key
