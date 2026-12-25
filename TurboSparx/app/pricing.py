"""Model pricing table, cached manifest sync and per-call cost estimates.

The hardcoded table below is the offline fallback that ships with the app.
At runtime TurboSparx can refresh a single small JSON manifest from the repo
(``TurboSparx/app/pricing.json``) and cache it under ``runtime`` so prices can
be corrected without shipping a whole new app release. Tests inject their own
opener and never touch the network.
"""

import datetime
import json
import os
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen

DEFAULT_PRICING_PER_1M = {"input": 0.25, "output": 1.00}

# USD per 1M tokens. Offline fallback; keep in sync with pricing.json.
MODEL_PRICING_PER_1M = {
    "gemini-2.5-flash-lite": {"input": 0.10, "output": 0.40},
    "gemini-3.6-flash": {"input": 0.75, "output": 3.75},
    "gemini-3.8-flash": {"input": 0.75, "output": 3.75},
    "gemini-4-argon": {"input": 2.00, "output": 10.00},
}

PRICING_MANIFEST_URL = (
    "https://raw.githubusercontent.com/x3studios/home/main/TurboSparx/app/pricing.json"
)
PRICING_CACHE_TTL_SECONDS = 6 * 60 * 60
MAX_PRICING_MANIFEST_BYTES = 128 * 1024
PRICING_LOCK = threading.Lock()


def _fallback_table():
    table = {name: dict(rates) for name, rates in MODEL_PRICING_PER_1M.items()}
    return table, dict(DEFAULT_PRICING_PER_1M)


_ACTIVE_TABLE, _ACTIVE_DEFAULT = _fallback_table()


def _valid_rate(value):
    try:
        rate = float(value)
    except (TypeError, ValueError):
        return None
    if rate != rate or rate < 0 or rate > 10_000:
        return None
    return rate


def _clean_rate_map(raw):
    if not isinstance(raw, dict):
        return None
    inp = _valid_rate(raw.get("input"))
    out = _valid_rate(raw.get("output"))
    if inp is None or out is None:
        return None
    return {"input": inp, "output": out}


def parse_pricing_manifest(data):
    """Validate manifest data and return ``(models, default)`` or ``None``.

    Accepted shape::

        {"version": 1, "models": {"model-id": {"input": 0.1, "output": 0.4}},
         "default": {"input": 0.25, "output": 1.0}}
    """
    if not isinstance(data, dict):
        return None
    raw_models = data.get("models")
    if not isinstance(raw_models, dict):
        return None
    models = {}
    for name, rates in raw_models.items():
        model = str(name or "").strip()
        clean = _clean_rate_map(rates)
        if not model or clean is None:
            continue
        models[model] = clean
    if not models:
        return None
    default = _clean_rate_map(data.get("default"))
    return models, default


def get_model_pricing_table():
    """Return the pricing table currently used for cost estimates."""
    with PRICING_LOCK:
        table = {name: dict(rates) for name, rates in _ACTIVE_TABLE.items()}
        table["__default__"] = dict(_ACTIVE_DEFAULT)
        return table


def apply_pricing_manifest(data):
    """Overlay validated manifest rates onto the hardcoded offline fallback."""
    parsed = parse_pricing_manifest(data)
    if parsed is None:
        return False
    models, default = parsed
    with PRICING_LOCK:
        table, base_default = _fallback_table()
        table.update(models)
        _ACTIVE_TABLE.clear()
        _ACTIVE_TABLE.update(table)
        _ACTIVE_DEFAULT.clear()
        _ACTIVE_DEFAULT.update(default or base_default)
    return True


def reset_pricing_to_fallback():
    """Forget runtime overrides and return to the hardcoded table."""
    with PRICING_LOCK:
        table, default = _fallback_table()
        _ACTIVE_TABLE.clear()
        _ACTIVE_TABLE.update(table)
        _ACTIVE_DEFAULT.clear()
        _ACTIVE_DEFAULT.update(default)


def default_pricing_cache_path(root=None):
    override = str(os.environ.get("TURBOSPARX_PRICING_CACHE", "") or "").strip()
    if override:
        return Path(override)
    base = Path(root) if root else Path(__file__).resolve().parent.parent
    return base / "runtime" / "pricing_cache.json"


def load_cached_pricing(cache_path=None, now=None, ttl=PRICING_CACHE_TTL_SECONDS):
    """Apply a cached manifest if present. Returns ``(fresh, cache_dict_or_None)``."""
    path = Path(cache_path) if cache_path else default_pricing_cache_path()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return False, None
    if not isinstance(payload, dict):
        return False, None
    manifest = payload.get("manifest") if isinstance(payload.get("manifest"), dict) else payload
    if not apply_pricing_manifest(manifest):
        return False, None
    current = time.time() if now is None else float(now)
    try:
        fetched_at = float(payload.get("fetched_at", 0) or 0)
    except (TypeError, ValueError):
        fetched_at = 0.0
    fresh = (current - fetched_at) <= max(1.0, float(ttl)) and fetched_at > 0
    return fresh, payload


def _read_manifest_response(response):
    if hasattr(response, "__enter__"):
        with response as handle:
            raw = handle.read(MAX_PRICING_MANIFEST_BYTES + 1)
    elif hasattr(response, "read"):
        raw = response.read(MAX_PRICING_MANIFEST_BYTES + 1)
    else:
        raw = response
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    if not isinstance(raw, (bytes, bytearray)):
        raise ValueError("Pricing manifest response was not bytes.")
    if len(raw) > MAX_PRICING_MANIFEST_BYTES:
        raise ValueError("Pricing manifest is too large.")
    return json.loads(bytes(raw).decode("utf-8"))


def refresh_pricing_manifest(opener=None, cache_path=None, timeout=6, now=None, force=False,
                             url=PRICING_MANIFEST_URL, ttl=PRICING_CACHE_TTL_SECONDS):
    """Refresh and cache the pricing manifest. Never raises; returns ``(ok, message)``.

    A fresh cache is reused without any network call. Failures keep whichever
    table is already active (cached manifest or hardcoded fallback).
    """
    path = Path(cache_path) if cache_path else default_pricing_cache_path()
    current = time.time() if now is None else float(now)
    fresh, _existing = load_cached_pricing(path, now=current, ttl=ttl)
    if fresh and not force:
        return True, "Pricing is already cached."
    try:
        if opener is None:
            def opener(target, req_timeout):
                request = Request(target, headers={"User-Agent": "TurboSparx-pricing"})
                return urlopen(request, timeout=req_timeout)
        response = opener(url, timeout)
        manifest = _read_manifest_response(response)
        if not apply_pricing_manifest(manifest):
            raise ValueError("Pricing manifest was invalid.")
        payload = {
            "fetched_at": current,
            "source": url,
            "manifest": manifest,
        }
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            tmp.replace(path)
        except Exception:
            # A cache write failure must not discard fresh in-memory rates.
            pass
        return True, "Pricing manifest refreshed."
    except Exception as exc:
        return False, f"Pricing sync skipped: {exc}"


def ensure_pricing_loaded(cache_path=None):
    """Apply the cached manifest at startup (offline fallback stays active)."""
    fresh, payload = load_cached_pricing(cache_path)
    return bool(payload), fresh


def sync_pricing_async(cache_path=None, opener=None, timeout=6):
    """Fire-and-forget background refresh; returns the thread or ``None``."""
    disabled = str(os.environ.get("TURBOSPARX_DISABLE_PRICING_SYNC", "")).strip().lower()
    if disabled in ("1", "true", "yes", "on"):
        return None

    def _run():
        refresh_pricing_manifest(opener=opener, cache_path=cache_path, timeout=timeout)

    thread = threading.Thread(target=_run, name="TurboSparxPricingSync", daemon=True)
    thread.start()
    return thread


def compute_call_cost_and_credits(model_name, prompt_tokens, output_tokens, pricing_table=None):
    """Return (cost_usd, credits) for one provider call.

    Credits are a simple token proxy: 1 credit = 1,000 tokens reported by the provider.
    Unknown models fall back to the manifest/default rate.
    """
    if pricing_table is None:
        with PRICING_LOCK:
            rates = dict(_ACTIVE_TABLE.get(model_name, _ACTIVE_DEFAULT))
    else:
        rates = pricing_table.get(model_name, DEFAULT_PRICING_PER_1M)
    cost_usd = (prompt_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000.0
    credits = (prompt_tokens + output_tokens) / 1000.0
    return round(cost_usd, 6), round(credits, 3)


def manifest_payload():
    """Build the repo manifest body from the offline fallback table."""
    return {
        "version": 1,
        "updated_at": datetime.date.today().isoformat(),
        "default": dict(DEFAULT_PRICING_PER_1M),
        "models": {name: dict(rates) for name, rates in MODEL_PRICING_PER_1M.items()},
    }
