#!/usr/bin/env python3
"""
TurboSparx Study Assistant - Desktop Launcher and Sparx study workflow
- Dashboard, Usage and Settings pages with existing OKLCH and monochrome themes.
- Gemini, OpenAI and DeepSeek provider keys, model discovery and drag-ordered fallback.
- Smart Save text/vision routing, local response cache and provider-reported token tracking.
- Configurable question HUD layouts, targeted capture, and info tooltips.
- Playwright desktop window, Alt+H pause/resume, Ctrl+O stop.
- Processes the latest homework dropdown in order; supports revision questions, times tables,
  flashcard reveal, interactive questions and Bookwork Checks.
Local runtime and cache files remain inside the TurboSparx folder.
"""

import os
import re
import hmac
import time
import json
import base64
import asyncio
import hashlib
import getpass
import platform
import shutil
import warnings
import datetime
import tempfile
import threading
import traceback
import subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

warnings.filterwarnings("ignore", category=SyntaxWarning)
print("  [*] Loading TurboSparx modules...", flush=True)

ROOT_DIR    = Path(os.environ.get("SPARX_ROOT") or Path(__file__).parent).resolve()
RUNTIME_DIR = ROOT_DIR / "runtime"
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(RUNTIME_DIR / "browsers"))

try:
    import keyboard
except ImportError:
    keyboard = None

from google import genai
from google.genai import types
from playwright.async_api import async_playwright


def _new_gemini_client(api_key):
    """Create the SDK client with a bounded network timeout."""
    try:
        return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=25000))
    except (TypeError, AttributeError):
        # Compatibility fallback for older google-genai releases.
        return genai.Client(api_key=api_key)


API_KEY_FILE     = ROOT_DIR / "apikey.txt"
API_KEY_ENC_FILE = ROOT_DIR / "apikey.enc"
USAGE_FILE       = ROOT_DIR / "usage.json"
BOOKWORK_FILE    = ROOT_DIR / "bookwork_codes.txt"
SESSION_FILE     = ROOT_DIR / "session.json"
PROFILES_FILE    = ROOT_DIR / "profiles.json"
ICON_FILE        = ROOT_DIR / "image.png"
ICON_ASSET_DIR   = ROOT_DIR / "icons"
AI_CONFIG_FILE   = ROOT_DIR / "ai_config.json"
RESPONSE_CACHE_FILE = ROOT_DIR / "response_cache.json"
RECENT_ACTIVITY_FILE = ROOT_DIR / "recent_activity.json"
STARTUP_STATUS_FILE = RUNTIME_DIR / "startup_status.txt"
LIVE_LOG_LOCK = threading.Lock()
LIVE_SESSION_LOGS = []
LIVE_LOG_SEQUENCE = 0


def add_live_log(message, level="info", latency_ms=None):
    """Add a short, timestamped event to the current session console buffer."""
    global LIVE_LOG_SEQUENCE
    with LIVE_LOG_LOCK:
        LIVE_LOG_SEQUENCE += 1
        entry = {
            "id": LIVE_LOG_SEQUENCE,
            "time": datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "message": str(message)[:1800],
            "level": str(level or "info"),
        }
        if latency_ms is not None:
            try:
                entry["latency_ms"] = round(float(latency_ms), 1)
            except Exception:
                pass
        LIVE_SESSION_LOGS.append(entry)
        del LIVE_SESSION_LOGS[:-250]
        return dict(entry)


def load_recent_activity():
    try:
        data = json.loads(RECENT_ACTIVITY_FILE.read_text(encoding="utf-8"))
        return data[-12:] if isinstance(data, list) else []
    except Exception:
        return []


def save_recent_activity_entry(entry):
    items = load_recent_activity()
    items.append(entry)
    RECENT_ACTIVITY_FILE.write_text(json.dumps(items[-12:], indent=2), encoding="utf-8")

SPARX_URL     = "https://maths.sparx-learning.com/"
DAILY_LIMIT   = 1500
PAGE_ZOOM     = 0.8

HIGHEST_FREE_MODELS = ("gemini-3.8-flash", "gemini-3.6-flash", "gemini-2.5-flash-lite")
FREE_GEMINI_MODEL_IDS = frozenset(x.lower() for x in HIGHEST_FREE_MODELS)

def model_access_tier(provider, model_id):
    """Return free only for Gemini models explicitly listed as free-tier eligible.

    Provider model-list endpoints do not publish billing-tier metadata. OpenAI and
    DeepSeek API inference is usage-billed; unknown Gemini models are conservatively
    labelled paid rather than incorrectly advertising them as free.
    """
    provider = str(provider or "").lower().strip()
    model_id = str(model_id or "").lower().strip().removeprefix("models/")
    if provider == "gemini" and model_id in FREE_GEMINI_MODEL_IDS:
        return "free"
    return "paid"


def _model_version_number(model_id):
    match = re.search(r"(\d+(?:\.\d+)?)", str(model_id or ""))
    try:
        return float(match.group(1)) if match else 0.0
    except Exception:
        return 0.0


def model_priority_key(item):
    """Deterministic automatic fallback priority.

    Free models come first, then vision-capable models, then the known best
    free Gemini order (3.8 Flash, 3.6 Flash, 2.5 Flash Lite), then newer model
    versions, and finally the model id for a stable tie-break. This replaces
    manual drag ordering so every saved/reloaded queue is already normalized.
    """
    provider = str(item.get("provider", "")).lower().strip()
    model = str(item.get("model", "")).strip()
    lower = model.lower()
    tier = item.get("tier") or model_access_tier(provider, model)
    vision = bool(item.get("vision"))
    tier_rank = 0 if tier == "free" else 1
    vision_rank = 0 if vision else 1
    if lower in FREE_GEMINI_MODEL_IDS:
        known_rank = HIGHEST_FREE_MODELS.index(lower)
        version_rank = 0.0
    else:
        known_rank = len(HIGHEST_FREE_MODELS)
        version_rank = -_model_version_number(lower)
    return (tier_rank, vision_rank, known_rank, version_rank, lower, provider)


def sort_model_entries(entries):
    return sorted([dict(item) for item in entries if isinstance(item, dict)], key=model_priority_key)


MODEL_PRICING_PER_1M = {
    "gemini-2.5-flash-lite": {"input": 0.10, "output": 0.40},
    "gemini-3.6-flash":     {"input": 0.75, "output": 3.75},
    "gemini-3.8-flash":     {"input": 0.75, "output": 3.75},
    "gemini-4-argon":       {"input": 2.00, "output": 10.00},
}

VALID_THEMES = (
    "opencode-dark", "dark", "light", "bw-ascii", "bw-ascii-inverted", "cyber-mint", "pitch",
)

THEME_MODAL_PALETTES = {
    "bw-ascii": {
        "bg": "oklch(0.985 0 0)", "text": "oklch(0.16 0 0)", "muted": "oklch(0.48 0 0)",
        "surface": "oklch(0.94 0 0)", "border": "oklch(0.16 0 0 / 0.12)",
        "btnBg": "oklch(0.16 0 0)", "btnText": "oklch(0.985 0 0)", "accent": "oklch(0.28 0 0)",
    },
    "bw-ascii-inverted": {
        "bg": "oklch(0.15 0 0)", "text": "oklch(0.96 0 0)", "muted": "oklch(0.68 0 0)",
        "surface": "oklch(0.22 0 0)", "border": "oklch(0.96 0 0 / 0.12)",
        "btnBg": "oklch(0.96 0 0)", "btnText": "oklch(0.15 0 0)", "accent": "oklch(0.86 0 0)",
    },
    "bw-graphite": {
        "bg": "oklch(0.965 0 0)", "text": "oklch(0.18 0 0)", "muted": "oklch(0.46 0 0)",
        "surface": "oklch(0.92 0 0)", "border": "oklch(0.18 0 0 / 0.11)",
        "btnBg": "oklch(0.18 0 0)", "btnText": "oklch(0.97 0 0)", "accent": "oklch(0.32 0 0)",
    },
    "bw-graphite-inverted": {
        "bg": "oklch(0.17 0 0)", "text": "oklch(0.95 0 0)", "muted": "oklch(0.66 0 0)",
        "surface": "oklch(0.23 0 0)", "border": "oklch(0.95 0 0 / 0.12)",
        "btnBg": "oklch(0.95 0 0)", "btnText": "oklch(0.16 0 0)", "accent": "oklch(0.82 0 0)",
    },
    "bw-grainy-gradient": {
        "bg": "oklch(0.97 0 0)", "text": "oklch(0.17 0 0)", "muted": "oklch(0.47 0 0)",
        "surface": "oklch(0.925 0 0)", "border": "oklch(0.17 0 0 / 0.10)",
        "btnBg": "oklch(0.17 0 0)", "btnText": "oklch(0.97 0 0)", "accent": "oklch(0.30 0 0)",
    },
    "bw-grainy-gradient-inverted": {
        "bg": "oklch(0.16 0 0)", "text": "oklch(0.95 0 0)", "muted": "oklch(0.67 0 0)",
        "surface": "oklch(0.22 0 0)", "border": "oklch(0.95 0 0 / 0.12)",
        "btnBg": "oklch(0.95 0 0)", "btnText": "oklch(0.16 0 0)", "accent": "oklch(0.84 0 0)",
    },
    "bw-contours": {
        "bg": "oklch(0.985 0 0)", "text": "oklch(0.15 0 0)", "muted": "oklch(0.46 0 0)",
        "surface": "oklch(0.935 0 0)", "border": "oklch(0.15 0 0 / 0.11)",
        "btnBg": "oklch(0.15 0 0)", "btnText": "oklch(0.985 0 0)", "accent": "oklch(0.26 0 0)",
    },
    "bw-contours-inverted": {
        "bg": "oklch(0.145 0 0)", "text": "oklch(0.96 0 0)", "muted": "oklch(0.68 0 0)",
        "surface": "oklch(0.215 0 0)", "border": "oklch(0.96 0 0 / 0.12)",
        "btnBg": "oklch(0.96 0 0)", "btnText": "oklch(0.145 0 0)", "accent": "oklch(0.85 0 0)",
    },
    "bw-square-grid": {
        "bg": "oklch(0.985 0 0)", "text": "oklch(0.15 0 0)", "muted": "oklch(0.46 0 0)",
        "surface": "oklch(0.94 0 0)", "border": "oklch(0.15 0 0 / 0.11)",
        "btnBg": "oklch(0.15 0 0)", "btnText": "oklch(0.985 0 0)", "accent": "oklch(0.26 0 0)",
    },
    "bw-square-grid-inverted": {
        "bg": "oklch(0.145 0 0)", "text": "oklch(0.96 0 0)", "muted": "oklch(0.68 0 0)",
        "surface": "oklch(0.215 0 0)", "border": "oklch(0.96 0 0 / 0.12)",
        "btnBg": "oklch(0.96 0 0)", "btnText": "oklch(0.145 0 0)", "accent": "oklch(0.86 0 0)",
    },
    "mini-dots": {
        "bg": "oklch(0.99 0.004 265)", "text": "oklch(0.20 0.025 272)", "muted": "oklch(0.55 0.03 272)",
        "surface": "oklch(0.965 0.008 265)", "border": "oklch(0.20 0.025 272 / 0.09)",
        "btnBg": "oklch(0.20 0.025 272)", "btnText": "oklch(0.99 0 0)", "accent": "oklch(0.77 0.16 168)",
    },
    "mini-dots-inverted": {
        "bg": "oklch(0.19 0.02 272)", "text": "oklch(0.96 0.008 270)", "muted": "oklch(0.67 0.03 272)",
        "surface": "oklch(0.25 0.025 272)", "border": "oklch(0.98 0 0 / 0.09)",
        "btnBg": "oklch(0.98 0 0)", "btnText": "oklch(0.20 0.025 272)", "accent": "oklch(0.77 0.16 168)",
    },
    "light": {
        "bg": "oklch(0.995 0.003 265)", "text": "oklch(0.20 0.025 272)", "muted": "oklch(0.55 0.03 272)",
        "surface": "oklch(0.965 0.008 265)", "border": "oklch(0.20 0.025 272 / 0.08)",
        "btnBg": "oklch(0.20 0.025 272)", "btnText": "oklch(0.99 0 0)", "accent": "oklch(0.77 0.16 168)",
    },
    "dark": {
        "bg": "oklch(0.19 0.02 272)", "text": "oklch(0.96 0.008 270)", "muted": "oklch(0.67 0.03 272)",
        "surface": "oklch(0.25 0.025 272)", "border": "oklch(0.98 0 0 / 0.08)",
        "btnBg": "oklch(0.98 0 0)", "btnText": "oklch(0.20 0.025 272)", "accent": "oklch(0.77 0.16 168)",
    },
    "midnight-indigo": {
        "bg": "oklch(0.20 0.045 268)", "text": "oklch(0.95 0.02 268)", "muted": "oklch(0.69 0.055 268)",
        "surface": "oklch(0.26 0.055 268)", "border": "oklch(0.69 0.15 272 / 0.18)",
        "btnBg": "oklch(0.62 0.21 275)", "btnText": "oklch(0.99 0 0)", "accent": "oklch(0.79 0.14 180)",
    },
    "nordic-frost": {
        "bg": "oklch(0.99 0.006 245)", "text": "oklch(0.25 0.05 248)", "muted": "oklch(0.55 0.04 248)",
        "surface": "oklch(0.95 0.015 245)", "border": "oklch(0.35 0.08 250 / 0.11)",
        "btnBg": "oklch(0.35 0.085 250)", "btnText": "oklch(0.99 0 0)", "accent": "oklch(0.70 0.14 182)",
    },
    "matcha-cream": {
        "bg": "oklch(0.99 0.008 130)", "text": "oklch(0.26 0.045 148)", "muted": "oklch(0.55 0.03 148)",
        "surface": "oklch(0.955 0.014 130)", "border": "oklch(0.30 0.055 150 / 0.11)",
        "btnBg": "oklch(0.33 0.065 150)", "btnText": "oklch(0.99 0 0)", "accent": "oklch(0.72 0.18 148)",
    },
    "cyber-mint": {
        "bg": "oklch(0.19 0.028 185)", "text": "oklch(0.96 0.025 178)", "muted": "oklch(0.68 0.045 178)",
        "surface": "oklch(0.25 0.034 185)", "border": "oklch(0.78 0.15 168 / 0.18)",
        "btnBg": "oklch(0.78 0.16 168)", "btnText": "oklch(0.16 0.03 175)", "accent": "oklch(0.78 0.16 168)",
    },
    "pitch": {
        "bg": "oklch(0.105 0 0)", "text": "oklch(0.96 0 0)", "muted": "oklch(0.66 0 0)",
        "surface": "oklch(0.17 0 0)", "border": "oklch(0.96 0 0 / 0.12)",
        "btnBg": "oklch(0.96 0 0)", "btnText": "oklch(0.105 0 0)", "accent": "oklch(0.86 0 0)",
    },
    "opencode-dark": {
        "bg": "#0b0b0d", "text": "#f4f4f5", "muted": "#a1a1aa",
        "surface": "#101013", "border": "#2e2e34",
        "btnBg": "#fafafa", "btnText": "#09090b", "accent": "#4ade80",
    },
    "rose-quartz": {
        "bg": "oklch(0.99 0.008 350)", "text": "oklch(0.25 0.045 338)", "muted": "oklch(0.56 0.04 338)",
        "surface": "oklch(0.95 0.018 350)", "border": "oklch(0.32 0.06 335 / 0.10)",
        "btnBg": "oklch(0.30 0.068 335)", "btnText": "oklch(0.99 0 0)", "accent": "oklch(0.70 0.15 162)",
    },
    "sunset-ember": {
        "bg": "oklch(0.22 0.025 15)", "text": "oklch(0.96 0.015 48)", "muted": "oklch(0.67 0.03 25)",
        "surface": "oklch(0.28 0.03 15)", "border": "oklch(0.74 0.16 48 / 0.18)",
        "btnBg": "oklch(0.74 0.17 45)", "btnText": "oklch(0.16 0.03 30)", "accent": "oklch(0.84 0.16 84)",
    },
}


def normalize_theme(theme_val, fallback="opencode-dark"):
    t = str(theme_val or "").strip().lower()
    if t in VALID_THEMES:
        return t
    return fallback if fallback in VALID_THEMES else "opencode-dark"


def get_windows_dpi_scale():
    """Return the primary Windows monitor DPI scale factor (e.g. 1.0, 1.25, 1.5)."""
    if os.name == "nt":
        try:
            import ctypes
            scale = ctypes.windll.shcore.GetScaleFactorForDevice(0)
            if scale and 50 <= scale <= 400:
                return scale / 100.0
        except Exception:
            pass
    return 1.0


def get_windows_work_area():
    """Return Windows work area (left, top, width, height) excluding the taskbar."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class RECT(ctypes.Structure):
                _fields_ = [
                    ("left", wintypes.LONG),
                    ("top", wintypes.LONG),
                    ("right", wintypes.LONG),
                    ("bottom", wintypes.LONG),
                ]

            rect = RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                w = max(800, rect.right - rect.left)
                h = max(600, rect.bottom - rect.top)
                return rect.left, rect.top, w, h
        except Exception:
            pass
    return 0, 0, 1920, 1040


def apply_window_icon_by_title(title_substr, icon_path):
    """Apply image.png as the native Windows titlebar and taskbar icon for matching windows."""
    if os.name != "nt" or not icon_path or not Path(icon_path).exists():
        return
    try:
        import ctypes
        from ctypes import wintypes

        png_bytes = Path(icon_path).read_bytes()
        if not png_bytes:
            return

        user32 = ctypes.windll.user32
        user32.CreateIconFromResourceEx.argtypes = [
            ctypes.c_char_p, wintypes.DWORD, wintypes.BOOL,
            wintypes.DWORD, ctypes.c_int, ctypes.c_int, wintypes.UINT
        ]
        user32.CreateIconFromResourceEx.restype = wintypes.HANDLE

        hicon_small = user32.CreateIconFromResourceEx(png_bytes, len(png_bytes), True, 0x00030000, 32, 32, 0)
        hicon_big   = user32.CreateIconFromResourceEx(png_bytes, len(png_bytes), True, 0x00030000, 64, 64, 0)
        if not hicon_small and not hicon_big:
            return

        EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def callback(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if title_substr.lower() in buf.value.lower():
                WM_SETICON = 0x0080
                if hicon_small:
                    user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)
                if hicon_big:
                    user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
            return True

        user32.EnumWindows(EnumWindowsProc(callback), 0)
    except Exception:
        pass


def get_target_device_scale_factor():
    """
    Compute Chromium --force-device-scale-factor so the browser always starts at
    true 80% zoom relative to the user's screen, letting the entire Sparx page fit.
    """
    os_scale = get_windows_dpi_scale()
    return round(max(0.5, min(2.0, os_scale * PAGE_ZOOM)), 2)


# ── SECURE LOCAL API KEY STORAGE (DPAPI / LOCAL ENCRYPTION) ──────────────
def _local_machine_secret():
    seed = f"TurboSparx::{platform.node()}::{getpass.getuser()}::{ROOT_DIR}".encode("utf-8")
    return hashlib.sha256(seed).digest()


def _xor_stream_crypt(raw_bytes, nonce_bytes):
    key = _local_machine_secret()
    out = bytearray(len(raw_bytes))
    counter = 0
    pos = 0
    while pos < len(raw_bytes):
        block = hmac.new(key, nonce_bytes + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        take = min(len(block), len(raw_bytes) - pos)
        for i in range(take):
            out[pos + i] = raw_bytes[pos + i] ^ block[i]
        pos += take
        counter += 1
    return bytes(out)


def _dpapi_protect(raw_bytes):
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

        buf = (ctypes.c_byte * len(raw_bytes)).from_buffer_copy(raw_bytes)
        in_blob = DATA_BLOB(len(raw_bytes), buf)
        out_blob = DATA_BLOB()
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        if crypt32.CryptProtectData(ctypes.byref(in_blob), "TurboSparxAPIKey", None, None, None, 0x01, ctypes.byref(out_blob)):
            try:
                return ctypes.string_at(out_blob.pbData, out_blob.cbData)
            finally:
                kernel32.LocalFree(out_blob.pbData)
    except Exception:
        pass
    return None


def _dpapi_unprotect(enc_bytes):
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

        buf = (ctypes.c_byte * len(enc_bytes)).from_buffer_copy(enc_bytes)
        in_blob = DATA_BLOB(len(enc_bytes), buf)
        out_blob = DATA_BLOB()
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        if crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0x01, ctypes.byref(out_blob)):
            try:
                return ctypes.string_at(out_blob.pbData, out_blob.cbData)
            finally:
                kernel32.LocalFree(out_blob.pbData)
    except Exception:
        pass
    return None


def _encrypt_secret_local(plain_str):
    raw = plain_str.encode("utf-8")
    dp = _dpapi_protect(raw)
    if dp is not None:
        return {"scheme": "dpapi", "blob": base64.b64encode(dp).decode("ascii")}
    nonce = os.urandom(16)
    enc = _xor_stream_crypt(raw, nonce)
    tag = hmac.new(_local_machine_secret(), nonce + enc, hashlib.sha256).hexdigest()
    return {
        "scheme": "local-hmac",
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "blob": base64.b64encode(enc).decode("ascii"),
        "tag": tag,
    }


def _decrypt_secret_local(payload):
    if not isinstance(payload, dict):
        return ""
    scheme = payload.get("scheme")
    if scheme == "dpapi" and payload.get("blob"):
        raw = _dpapi_unprotect(base64.b64decode(payload["blob"]))
        return raw.decode("utf-8").strip() if raw else ""
    if scheme == "local-hmac" and payload.get("blob") and payload.get("nonce"):
        nonce = base64.b64decode(payload["nonce"])
        enc = base64.b64decode(payload["blob"])
        expected_tag = hmac.new(_local_machine_secret(), nonce + enc, hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected_tag, str(payload.get("tag", ""))):
            return _xor_stream_crypt(enc, nonce).decode("utf-8").strip()
    return ""


def mask_api_key(key_val):
    k = str(key_val or "").strip()
    if not k:
        return ""
    if len(k) <= 10:
        return "*" * len(k)
    return f"{k[:6]}••••••{k[-4:]}"


def get_api_key_storage_info():
    key = load_api_key()
    scheme = "none"
    if API_KEY_ENC_FILE.exists():
        try:
            d = json.loads(API_KEY_ENC_FILE.read_text(encoding="utf-8"))
            scheme = d.get("scheme", "local")
        except Exception:
            scheme = "local"
    elif key and API_KEY_FILE.exists():
        scheme = "plaintext-file"
    elif key and os.environ.get("GEMINI_API_KEY"):
        scheme = "env"
    return {
        "has_key": bool(key),
        "masked": mask_api_key(key),
        "storage": (
            "Windows DPAPI Encrypted (apikey.enc)" if scheme == "dpapi"
            else "Local Encrypted (apikey.enc)" if scheme == "local-hmac"
            else "Environment Variable" if scheme == "env"
            else "Local File (apikey.txt)" if scheme == "plaintext-file"
            else "Not Configured"
        ),
    }


def load_api_key():
    """Load API key from encrypted apikey.enc, falling back to apikey.txt or GEMINI_API_KEY."""
    if API_KEY_ENC_FILE.exists():
        try:
            payload = json.loads(API_KEY_ENC_FILE.read_text(encoding="utf-8"))
            dec = _decrypt_secret_local(payload)
            if dec:
                return dec
        except Exception:
            pass
    if API_KEY_FILE.exists():
        for line in API_KEY_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and line != "PASTE_YOUR_GEMINI_API_KEY_HERE":
                return line
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    return ""


AI_PROVIDERS = {
    "gemini": {"label": "Google Gemini", "base_url": "", "vision_default": True},
    "openai": {"label": "OpenAI API", "base_url": "https://api.openai.com/v1", "vision_default": False},
    "deepseek": {"label": "DeepSeek", "base_url": "https://api.deepseek.com", "vision_default": False},
}


def load_ai_config():
    """Load provider credentials and model priority. API keys are decrypted only in memory."""
    raw = {}
    if AI_CONFIG_FILE.exists():
        try:
            loaded = json.loads(AI_CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                raw = loaded
        except Exception:
            raw = {}

    providers = {}
    src_providers = raw.get("providers", {}) if isinstance(raw.get("providers"), dict) else {}
    for provider in AI_PROVIDERS:
        item = src_providers.get(provider, {}) if isinstance(src_providers.get(provider), dict) else {}
        key = _decrypt_secret_local(item.get("key_enc", {})) if item.get("key_enc") else ""
        if provider == "gemini" and not key:
            key = load_api_key()
        providers[provider] = {"key": key, "models": item.get("models", []) if isinstance(item.get("models"), list) else []}

    # The model catalogue is sourced exclusively from each provider's verified
    # /models response. Drop stale or manually-entered entries that the provider
    # did not return, so the UI cannot show models the selected API key cannot use.
    available_models = set()
    for provider, item in providers.items():
        for model_info in item.get("models", []):
            if isinstance(model_info, dict) and model_info.get("id"):
                available_models.add((provider, str(model_info["id"]).strip()))

    order = raw.get("model_order", [])
    clean_order = []
    seen_order = set()
    if isinstance(order, list):
        for item in order:
            if not isinstance(item, dict):
                continue
            provider = str(item.get("provider", "")).lower().strip()
            model = str(item.get("model", "")).strip()
            identity = (provider, model)
            if provider in AI_PROVIDERS and model and identity in available_models and identity not in seen_order:
                seen_order.add(identity)
                clean_order.append({
                    "provider": provider,
                    "model": model,
                    "name": str(item.get("name") or model),
                    "vision": bool(item.get("vision", provider == "gemini")),
                    "tier": model_access_tier(provider, model),
                })

    return {
        "providers": providers,
        "model_order": sort_model_entries(clean_order),
        "smart_save": bool(raw.get("smart_save", True)),
        "layout": str(raw.get("layout", "corner")) if raw.get("layout") in ("top-wide", "side", "corner", "island") else "corner",
    }


def save_ai_config(config):
    """Persist provider keys using the app's existing machine-local encryption helper."""
    current = load_ai_config()
    incoming = config if isinstance(config, dict) else {}
    prov_in = incoming.get("providers", {}) if isinstance(incoming.get("providers"), dict) else {}
    stored = {"providers": {}, "model_order": [], "smart_save": bool(incoming.get("smart_save", current["smart_save"])),
              "layout": incoming.get("layout", current["layout"])}
    for provider in AI_PROVIDERS:
        existing_key = current["providers"].get(provider, {}).get("key", "")
        item = prov_in.get(provider, {}) if isinstance(prov_in.get(provider), dict) else {}
        key = str(item.get("key", existing_key) or "").strip()
        enc = _encrypt_secret_local(key) if key else {}
        models = item.get("models", current["providers"].get(provider, {}).get("models", []))
        clean_models = []
        for model in models if isinstance(models, list) else []:
            if isinstance(model, dict) and model.get("id"):
                clean_models.append({
                    "id": str(model["id"]),
                    "name": str(model.get("name") or model["id"]),
                    "vision": bool(model.get("vision", provider == "gemini")),
                    "tier": model_access_tier(provider, model["id"]),
                })
        stored["providers"][provider] = {"key_enc": enc, "models": clean_models}

    order = incoming.get("model_order", current.get("model_order", []))
    available = {(pr, m["id"]) for pr, pi in stored["providers"].items() for m in pi["models"]}
    for item in order if isinstance(order, list) else []:
        if not isinstance(item, dict):
            continue
        provider = str(item.get("provider", "")).lower().strip()
        model = str(item.get("model", "")).strip()
        if provider in AI_PROVIDERS and model and (provider, model) in available:
            stored["model_order"].append({
                "provider": provider, "model": model,
                "name": str(item.get("name") or model),
                "vision": bool(item.get("vision", provider == "gemini")),
                "tier": model_access_tier(provider, model),
            })
    if stored["layout"] not in ("top-wide", "side", "corner", "island"):
        stored["layout"] = "corner"
    stored["model_order"] = sort_model_entries(stored["model_order"])
    AI_CONFIG_FILE.write_text(json.dumps(stored, indent=2), encoding="utf-8")
    try:
        os.chmod(AI_CONFIG_FILE, 0o600)
    except Exception:
        pass
    return load_ai_config()


def public_ai_config(config=None):
    config = config or load_ai_config()
    public_providers = {}
    for provider, item in config["providers"].items():
        key = item.get("key", "")
        public_providers[provider] = {
            "label": AI_PROVIDERS[provider]["label"],
            "has_key": bool(key),
            "masked": mask_api_key(key),
            "models": item.get("models", []),
        }
    return {"providers": public_providers, "model_order": config.get("model_order", []),
            "smart_save": config.get("smart_save", True), "layout": config.get("layout", "corner")}


def _provider_http_json(provider, api_key, path, method="GET", payload=None):
    base = AI_PROVIDERS[provider]["base_url"].rstrip("/")
    url = base + path
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "TurboSparx-Study-Assistant/4.0",
    })
    try:
        with urlopen(req, timeout=25) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", errors="replace")[:900]
        except Exception:
            detail = ""
        raise RuntimeError(f"HTTP {exc.code} {exc.reason}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Provider connection failed: {getattr(exc, 'reason', exc)}") from exc


def discover_provider_models(provider, api_key):
    """Return models exposed to this API key. API model listing does not disclose billing tier."""
    provider = str(provider or "").lower().strip()
    api_key = str(api_key or "").strip()
    if provider not in AI_PROVIDERS:
        raise ValueError("Choose Gemini, OpenAI, or DeepSeek.")
    if not api_key:
        raise ValueError(f"Enter a {AI_PROVIDERS[provider]['label']} API key first.")

    discovered = []
    if provider == "gemini":
        client = _new_gemini_client(api_key)
        for item in client.models.list():
            name = str(getattr(item, "name", "") or "").replace("models/", "")
            if not name:
                continue
            supported = getattr(item, "supported_actions", None) or getattr(item, "supported_generation_methods", None)
            if isinstance(supported, str):
                supported_items = [supported]
            else:
                try:
                    supported_items = list(supported or [])
                except TypeError:
                    supported_items = []
            supported_names = {str(value).replace("_", "").lower() for value in supported_items}
            # Only keep models which explicitly advertise text generation.
            if not any("generatecontent" in value for value in supported_names):
                continue
            lower = name.lower()
            if any(x in lower for x in ("embedding", "tts", "aqa", "imagen", "veo", "robotics")):
                continue
            discovered.append({"id": name, "name": name, "vision": True,
                               "tier": model_access_tier(provider, name)})
    else:
        data = _provider_http_json(provider, api_key, "/models")
        for item in data.get("data", []):
            model = str(item.get("id", "")).strip()
            low = model.lower()
            if not model or any(x in low for x in ("embed", "embedding", "moderation", "whisper", "tts", "audio", "realtime", "dall-e", "image-gen", "transcribe", "speech")):
                continue
            if provider == "deepseek":
                # DeepSeek's /models endpoint exposes exact modality metadata. Use it rather
                # than maintaining a stale list of model IDs.
                modalities = item.get("input_modalities", []) or []
                if isinstance(modalities, str):
                    modalities = [modalities]
                vision = any(str(x).lower() == "image" for x in modalities)
                name = str(item.get("name") or model)
            else:
                # OpenAI's /models list provides IDs, not modality metadata. The
                # current language-model families that accept images are marked here.
                if not low.startswith(("gpt-", "chatgpt-", "ft:gpt-", "o1", "o3", "o4")):
                    continue
                if any(x in low for x in ("-audio", "-realtime", "-transcribe", "-tts", "-image")):
                    continue
                vision = any(x in low for x in ("gpt-6", "gpt-5", "gpt-4o", "gpt-4.1", "o1", "o3", "o4"))
                name = model
            discovered.append({"id": model, "name": name, "vision": vision,
                               "tier": model_access_tier(provider, model)})

    # Keep deterministic, unique, readable results.
    seen = set()
    unique = []
    for item in sorted(discovered, key=lambda x: x["id"].lower()):
        if item["id"] not in seen:
            seen.add(item["id"])
            unique.append(item)
    if not unique:
        raise RuntimeError("The key was accepted, but no supported chat models were returned by this provider.")
    return unique


def _load_response_cache():
    try:
        data = json.loads(RESPONSE_CACHE_FILE.read_text(encoding="utf-8")) if RESPONSE_CACHE_FILE.exists() else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_response_cache(cache):
    # Bound disk growth; keep the most recent 1,000 question responses.
    if len(cache) > 1000:
        cache = dict(list(cache.items())[-1000:])
    tmp = RESPONSE_CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    tmp.replace(RESPONSE_CACHE_FILE)


def ensure_api_key_file():
    if not API_KEY_FILE.exists() and not API_KEY_ENC_FILE.exists():
        API_KEY_FILE.write_text(
            "# Paste your Gemini API key below, or configure it securely in Settings -> API & Usage:\n"
            "PASTE_YOUR_GEMINI_API_KEY_HERE\n",
            encoding="utf-8",
        )


def save_api_key(api_key):
    val = (api_key or "").strip()
    if val:
        enc_payload = _encrypt_secret_local(val)
        API_KEY_ENC_FILE.write_text(json.dumps(enc_payload, indent=2), encoding="utf-8")
        try:
            if os.name == "nt":
                import ctypes
                ctypes.windll.kernel32.SetFileAttributesW(str(API_KEY_ENC_FILE), 0x02)
            else:
                os.chmod(API_KEY_ENC_FILE, 0o600)
        except Exception:
            pass
        API_KEY_FILE.write_text(
            "# API key is encrypted and stored locally in apikey.enc.\n"
            "# You can manage or clear your key in TurboSparx Settings -> API & Usage.\n",
            encoding="utf-8",
        )
    else:
        if API_KEY_ENC_FILE.exists():
            try:
                API_KEY_ENC_FILE.unlink()
            except Exception:
                pass
        API_KEY_FILE.write_text(
            "# Paste your Gemini API key below, or configure it securely in Settings -> API & Usage:\n"
            "PASTE_YOUR_GEMINI_API_KEY_HERE\n",
            encoding="utf-8",
        )


# ── TOKEN / CREDIT USAGE & CAP TRACKING ───────────────────────────────────
def _default_usage_bucket():
    return {
        "prompt_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "credits": 0.0,
        "cost_usd": 0.0,
        "api_calls": 0,
        "crop_samples": 0,
        "crop_saved_pct_sum": 0.0,
        "cache_hits": 0,
        "cache_saved_tokens": 0,
    }


def _normalize_usage_bucket(raw):
    b = _default_usage_bucket()
    if isinstance(raw, dict):
        for k in ("prompt_tokens", "output_tokens", "total_tokens", "api_calls", "crop_samples", "cache_hits", "cache_saved_tokens"):
            try:
                b[k] = max(0, int(raw.get(k, 0) or 0))
            except Exception:
                b[k] = 0
        for k in ("credits", "cost_usd", "crop_saved_pct_sum"):
            try:
                b[k] = max(0.0, float(raw.get(k, 0.0) or 0.0))
            except Exception:
                b[k] = 0.0
        if raw.get("updated_at"):
            b["updated_at"] = str(raw["updated_at"])
    return b


def load_usage_store():
    store = {
        "token_cap": 0,
        "spending_cap_usd": 0.0,
        "cap_action": "pause",
        "last_session": _default_usage_bucket(),
        "lifetime": _default_usage_bucket(),
        "history": [],
    }
    if USAGE_FILE.exists():
        try:
            data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                store["token_cap"] = max(0, int(data.get("token_cap", 0) or 0))
                store["spending_cap_usd"] = max(0.0, float(data.get("spending_cap_usd", 0.0) or 0.0))
                act = str(data.get("cap_action", "pause")).strip().lower()
                store["cap_action"] = act if act in ("pause", "stop") else "pause"
                store["last_session"] = _normalize_usage_bucket(data.get("last_session"))
                store["lifetime"] = _normalize_usage_bucket(data.get("lifetime"))
                hist = data.get("history", [])
                if isinstance(hist, list):
                    store["history"] = [x for x in hist[-45:] if isinstance(x, dict) and x.get("date")]
        except Exception:
            pass
    return store


def save_usage_store(store):
    USAGE_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")


def reset_usage_store(scope="session"):
    store = load_usage_store()
    store["last_session"] = _default_usage_bucket()
    if scope == "all":
        store["lifetime"] = _default_usage_bucket()
        store["history"] = []
    save_usage_store(store)
    return store


def compute_call_cost_and_credits(model_name, prompt_tokens, output_tokens):
    rates = MODEL_PRICING_PER_1M.get(model_name, {"input": 0.25, "output": 1.00})
    cost_usd = (prompt_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000.0
    credits = (prompt_tokens + output_tokens) / 1000.0
    return round(cost_usd, 6), round(credits, 3)


BROWSER_SUPPORT_IDS = ("brave", "chrome", "firefox", "edge")
DEFAULT_BROWSER_SUPPORT = ["edge"]


def normalise_browser_support(value):
    if not isinstance(value, (list, tuple, set)):
        return list(DEFAULT_BROWSER_SUPPORT)
    selected = []
    for item in value:
        browser_id = str(item or "").lower().strip()
        if browser_id in BROWSER_SUPPORT_IDS and browser_id not in selected:
            selected.append(browser_id)
    return selected


APP_ROOT_DIR = (Path(os.environ["SPARX_ROOT"]) if os.environ.get("SPARX_ROOT") else Path(__file__).resolve().parent.parent).resolve()


def load_profiles_store():
    default = {"theme": "opencode-dark", "active_profile": "", "profiles": {}, "preferred_browser": "auto",
               "browser_support": list(DEFAULT_BROWSER_SUPPORT), "accent_color": "", "onboarding_complete": False}
    if PROFILES_FILE.exists():
        try:
            data = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default["theme"] = normalize_theme(data.get("theme"), "opencode-dark")
                default["active_profile"] = str(data.get("active_profile", ""))
                browser = str(data.get("preferred_browser", "auto")).lower().strip()
                default["preferred_browser"] = browser if browser in ("auto", "brave", "edge", "chrome", "firefox", "chromium") else "auto"
                if "browser_support" in data:
                    default["browser_support"] = normalise_browser_support(data.get("browser_support"))
                elif default["preferred_browser"] in BROWSER_SUPPORT_IDS:
                    default["browser_support"] = normalise_browser_support(
                        [default["preferred_browser"]] + list(DEFAULT_BROWSER_SUPPORT)
                    )
                accent = str(data.get("accent_color", "")).strip()
                default["accent_color"] = accent if re.fullmatch(r"#[0-9a-fA-F]{6}", accent) else ""
                profs = data.get("profiles", {})
                if isinstance(profs, dict):
                    default["profiles"] = profs
                if "onboarding_complete" in data:
                    default["onboarding_complete"] = bool(data.get("onboarding_complete"))
                else:
                    # Existing installs that already hold profiles keep their workspace
                    # as-is; a fresh install (no profiles.json) starts the setup wizard.
                    default["onboarding_complete"] = bool(default["profiles"])
        except Exception:
            pass
    return default


def save_profiles_store(store):
    PROFILES_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")


def _normalize_session_entry(entry):
    if isinstance(entry, dict):
        try:
            solved = max(0, int(entry.get("questions_solved", 0) or 0))
        except Exception:
            solved = 0
        out = {"questions_solved": solved}
        if entry.get("last_updated"):
            out["last_updated"] = str(entry["last_updated"])
        return out
    return {"questions_solved": 0}


def load_session_store():
    store = {"default": {"questions_solved": 0}, "profiles": {}}
    if SESSION_FILE.exists():
        try:
            data = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if isinstance(data.get("default"), dict):
                    store["default"] = _normalize_session_entry(data["default"])
                elif "questions_solved" in data:
                    store["default"] = _normalize_session_entry(data)

                profs = data.get("profiles")
                if isinstance(profs, dict):
                    for k, v in profs.items():
                        key = str(k).strip()
                        if key and isinstance(v, dict):
                            store["profiles"][key] = _normalize_session_entry(v)
        except Exception:
            pass
    return store


def save_session_store(store):
    SESSION_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")


def get_profile_session(session_store, profile_name=""):
    pname = str(profile_name or "").strip()
    if pname:
        return session_store.get("profiles", {}).get(pname, {"questions_solved": 0})
    return session_store.get("default", {"questions_solved": 0})


def update_profile_session(profile_name, questions_solved):
    store = load_session_store()
    entry = {
        "questions_solved": max(0, int(questions_solved or 0)),
        "last_updated": datetime.datetime.now().isoformat(),
    }
    pname = str(profile_name or "").strip()
    if pname:
        store["profiles"][pname] = entry
    else:
        store["default"] = entry
    save_session_store(store)
    return store


def delete_profile_session(profile_name):
    pname = str(profile_name or "").strip()
    if not pname:
        return load_session_store()
    store = load_session_store()
    if pname in store.get("profiles", {}):
        del store["profiles"][pname]
        save_session_store(store)
    return store


def find_browser_paths():
    """Find installed desktop browsers by known Windows paths and PATH entries."""
    local = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
    pf = Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))
    pf86 = Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))

    def registry_executable(executable_name):
        if os.name != "nt":
            return None
        try:
            import winreg
            subkey = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{executable_name}"
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                for view in (getattr(winreg, "KEY_WOW64_64KEY", 0), getattr(winreg, "KEY_WOW64_32KEY", 0)):
                    try:
                        with winreg.OpenKey(hive, subkey, 0, winreg.KEY_READ | view) as key:
                            value, _ = winreg.QueryValueEx(key, None)
                            if value and Path(value).is_file():
                                return str(Path(value))
                    except OSError:
                        continue
        except Exception:
            pass
        return None

    def first_existing(candidates, path_names=(), registry_name=None):
        for candidate in candidates:
            try:
                if candidate and Path(candidate).is_file():
                    return str(Path(candidate))
            except (OSError, TypeError, ValueError):
                continue
        if registry_name:
            registry_path = registry_executable(registry_name)
            if registry_path:
                return registry_path
        for command in path_names:
            found = shutil.which(command)
            if found and Path(found).is_file():
                return str(Path(found))
        return None

    return {
        "brave": first_existing([
            os.environ.get("BRAVE_PATH"),
            local / "BraveSoftware/Brave-Browser/Application/brave.exe",
            pf / "BraveSoftware/Brave-Browser/Application/brave.exe",
            pf86 / "BraveSoftware/Brave-Browser/Application/brave.exe",
        ], ("brave", "brave.exe"), "brave.exe"),
        "edge": first_existing([
            pf86 / "Microsoft/Edge/Application/msedge.exe",
            pf / "Microsoft/Edge/Application/msedge.exe",
            local / "Microsoft/Edge/Application/msedge.exe",
        ], ("msedge", "msedge.exe"), "msedge.exe"),
        "chrome": first_existing([
            local / "Google/Chrome/Application/chrome.exe",
            pf / "Google/Chrome/Application/chrome.exe",
            pf86 / "Google/Chrome/Application/chrome.exe",
        ], ("chrome", "chrome.exe"), "chrome.exe"),
        "firefox": first_existing([
            pf / "Mozilla Firefox/firefox.exe", pf86 / "Mozilla Firefox/firefox.exe",
            local / "Programs/Mozilla Firefox/firefox.exe",
        ], ("firefox", "firefox.exe"), "firefox.exe"),
    }


def playwright_engine_installed(engine):
    """Check the app-managed Playwright engine cache without triggering a download."""
    browser_root = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or (RUNTIME_DIR / "browsers"))
    engine = str(engine or "").lower().strip()
    if engine not in ("chromium", "firefox"):
        return False
    try:
        for folder in browser_root.glob(engine + "-*"):
            if not folder.is_dir():
                continue
            if (folder / "INSTALLATION_COMPLETE").is_file():
                return True
            executable_name = "firefox.exe" if engine == "firefox" else "chrome.exe"
            try:
                if next(folder.rglob(executable_name), None) is not None:
                    return True
            except OSError:
                continue
        return False
    except OSError:
        return False


def resolve_browser(preference="auto", browser_support=None):
    """Choose an enabled installed browser; use app-managed Chromium as the final fallback."""
    preference = str(preference or "auto").lower().strip()
    supported = normalise_browser_support(browser_support)
    paths = find_browser_paths()

    def available(browser_id):
        if browser_id == "brave":
            return bool(paths.get("brave"))
        if browser_id == "chrome":
            return bool(paths.get("chrome"))
        if browser_id == "edge":
            return bool(paths.get("edge"))
        if browser_id == "firefox":
            # Playwright's Firefox runtime is patched; stock Mozilla Firefox is not compatible.
            return playwright_engine_installed("firefox")
        if browser_id == "chromium":
            return playwright_engine_installed("chromium")
        return False

    # Honour the preferred choice when it is enabled and its executable/engine exists.
    if preference == "chromium" and available("chromium"):
        return "chromium", None
    if preference in supported and available(preference):
        # Chrome and Edge are launched through Playwright's supported channel API.
        # Brave is launched by its detected native executable path.
        return preference, paths.get(preference) if preference == "brave" else None

    # If the preferred browser is unavailable, try the other enabled installations.
    for browser_id in ("brave", "edge", "chrome"):
        if browser_id in supported and available(browser_id):
            return browser_id, paths.get(browser_id) if browser_id == "brave" else None
    if "firefox" in supported and available("firefox"):
        return "firefox", None

    # Chromium is installed automatically by run.bat and is always the final fallback.
    if available("chromium"):
        return "chromium", None

    # Preserve an actionable result for startup diagnostics if no engine was installed.
    return "chromium", None


def browser_playwright_channel(browser_id, browser_path=None):
    """Use Playwright's supported branded channel for Chrome and Edge."""
    return {"chrome": "chrome", "edge": "msedge"}.get(str(browser_id or "").lower())


def find_brave():
    # Backwards-compatible alias used by older configuration files.
    return find_browser_paths().get("brave")


async def maximize_page_window(ctx, page):
    """Maximize the browser window up to the Windows taskbar (not fullscreen)."""
    try:
        cdp = await ctx.new_cdp_session(page)
        win = await cdp.send("Browser.getWindowForTarget")
        await cdp.send("Browser.setWindowBounds", {
            "windowId": win["windowId"],
            "bounds": {"windowState": "maximized"},
        })
    except Exception:
        if os.name == "nt":
            try:
                import ctypes
                from ctypes import wintypes
                user32 = ctypes.windll.user32
                enum_cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
                def _enum(hwnd, _):
                    if not user32.IsWindowVisible(hwnd):
                        return True
                    buf = ctypes.create_unicode_buffer(512)
                    user32.GetWindowTextW(hwnd, buf, 512)
                    title = buf.value.lower()
                    if "turbosparx" in title or "sparx maths" in title or "sparx" in title:
                        user32.ShowWindow(hwnd, 3)
                    return True
                user32.EnumWindows(enum_cb_type(_enum), 0)
            except Exception:
                pass


# ── LAUNCHER APP HTML (OKLCH PALETTES + B&W DYNAMIC TEXTURES + USAGE TRACKER + SKELETONS) ─
LAUNCHER_HTML = """<!DOCTYPE html>
<html lang="en" data-theme="opencode-dark">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="color-scheme" content="dark" />
<title>TurboSparx - Study Workspace</title>
<link id="app-favicon" rel="icon" type="image/svg+xml" href="/icons/sparkles.svg" />
<style>
  :root, [data-theme="light"] {
    --bg: oklch(0.968 0.008 265);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.985 0.006 265), oklch(0.952 0.014 250));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.003 265 / 0.94); --card-border: oklch(0.20 0.02 272 / 0.07);
    --shadow: 0 22px 54px oklch(0.22 0.04 268 / 0.08); --shadow-sm: 0 8px 24px oklch(0.22 0.04 268 / 0.06);
    --text: oklch(0.20 0.025 272); --muted: oklch(0.55 0.03 272);
    --surface: oklch(0.96 0.008 265); --surface-hover: oklch(0.93 0.012 265);
    --pill-bg: oklch(0.20 0.025 272); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.945 0.012 265); --pill-soft-text: oklch(0.20 0.025 272);
    --coral: oklch(0.68 0.20 22); --indigo: oklch(0.62 0.21 275); --mint: oklch(0.77 0.16 168);
    --amber: oklch(0.78 0.16 75);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.68 0.20 22), oklch(0.62 0.21 275), oklch(0.77 0.16 168));
    --danger-bg: oklch(0.68 0.20 22 / 0.11); --danger-text: oklch(0.56 0.20 22);
    --skel-base: oklch(0.92 0.008 265); --skel-hi: oklch(0.98 0.004 265);
  }

  /* ── B&W DYNAMIC TEXTURES (LIGHT + INVERTED DARK) ── */
  [data-theme="bw-ascii"] {
    --bg: oklch(0.975 0 0);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.99 0 0), oklch(0.945 0 0));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.992 0 0 / 0.88); --card-border: oklch(0.15 0 0 / 0.12);
    --shadow: 0 22px 54px oklch(0.10 0 0 / 0.08); --shadow-sm: 0 8px 22px oklch(0.10 0 0 / 0.06);
    --text: oklch(0.14 0 0); --muted: oklch(0.45 0 0);
    --surface: oklch(0.945 0 0); --surface-hover: oklch(0.905 0 0);
    --pill-bg: oklch(0.14 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.935 0 0); --pill-soft-text: oklch(0.14 0 0);
    --coral: oklch(0.28 0 0); --indigo: oklch(0.18 0 0); --mint: oklch(0.40 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.14 0 0), oklch(0.45 0 0), oklch(0.22 0 0));
    --danger-bg: oklch(0.14 0 0 / 0.09); --danger-text: oklch(0.22 0 0);
    --skel-base: oklch(0.90 0 0); --skel-hi: oklch(0.97 0 0);
  }
  [data-theme="bw-ascii-inverted"] {
    --bg: oklch(0.11 0 0);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.09 0 0), oklch(0.15 0 0));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.16 0 0 / 0.88); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.60); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.45);
    --text: oklch(0.965 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.22 0 0); --surface-hover: oklch(0.27 0 0);
    --pill-bg: oklch(0.965 0 0); --pill-text: oklch(0.12 0 0);
    --pill-soft-bg: oklch(0.23 0 0); --pill-soft-text: oklch(0.965 0 0);
    --coral: oklch(0.84 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.75 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.96 0 0), oklch(0.65 0 0), oklch(0.90 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.12); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.22 0 0); --skel-hi: oklch(0.31 0 0);
  }

  [data-theme="bw-graphite"] {
    --bg: oklch(0.948 0 0);
    --bg-grad: radial-gradient(circle at 20% 20% in oklch, oklch(0.98 0 0), oklch(0.915 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23g)' opacity='0.14'/%3E%3Ccircle cx='18' cy='24' r='1.1' fill='%23111' opacity='0.28'/%3E%3Ccircle cx='62' cy='48' r='0.9' fill='%23111' opacity='0.22'/%3E%3Ccircle cx='115' cy='18' r='1.3' fill='%23111' opacity='0.24'/%3E%3Ccircle cx='142' cy='92' r='1' fill='%23111' opacity='0.3'/%3E%3Ccircle cx='40' cy='118' r='1.2' fill='%23111' opacity='0.25'/%3E%3Ccircle cx='96' cy='135' r='0.9' fill='%23111' opacity='0.28'/%3E%3C/svg%3E");
    --bg-size: 160px 160px; --bg-anim: ts-bg-drift 32s linear infinite;
    --card: oklch(0.99 0 0 / 0.90); --card-border: oklch(0.18 0 0 / 0.11);
    --shadow: 0 22px 54px oklch(0.15 0 0 / 0.09); --shadow-sm: 0 8px 22px oklch(0.15 0 0 / 0.06);
    --text: oklch(0.17 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.935 0 0); --surface-hover: oklch(0.895 0 0);
    --pill-bg: oklch(0.18 0 0); --pill-text: oklch(0.98 0 0);
    --pill-soft-bg: oklch(0.925 0 0); --pill-soft-text: oklch(0.17 0 0);
    --coral: oklch(0.34 0 0); --indigo: oklch(0.20 0 0); --mint: oklch(0.46 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.20 0 0), oklch(0.48 0 0));
    --danger-bg: oklch(0.18 0 0 / 0.09); --danger-text: oklch(0.22 0 0);
    --skel-base: oklch(0.89 0 0); --skel-hi: oklch(0.96 0 0);
  }
  [data-theme="bw-graphite-inverted"] {
    --bg: oklch(0.145 0 0);
    --bg-grad: radial-gradient(circle at 80% 20% in oklch, oklch(0.20 0 0), oklch(0.11 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23g)' opacity='0.17'/%3E%3Ccircle cx='18' cy='24' r='1.1' fill='%23fff' opacity='0.26'/%3E%3Ccircle cx='62' cy='48' r='0.9' fill='%23fff' opacity='0.20'/%3E%3Ccircle cx='115' cy='18' r='1.3' fill='%23fff' opacity='0.24'/%3E%3Ccircle cx='142' cy='92' r='1' fill='%23fff' opacity='0.28'/%3E%3Ccircle cx='40' cy='118' r='1.2' fill='%23fff' opacity='0.22'/%3E%3Ccircle cx='96' cy='135' r='0.9' fill='%23fff' opacity='0.26'/%3E%3C/svg%3E");
    --bg-size: 160px 160px; --bg-anim: ts-bg-drift 32s linear infinite;
    --card: oklch(0.185 0 0 / 0.90); --card-border: oklch(0.95 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.55); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.40);
    --text: oklch(0.955 0 0); --muted: oklch(0.67 0 0);
    --surface: oklch(0.235 0 0); --surface-hover: oklch(0.285 0 0);
    --pill-bg: oklch(0.955 0 0); --pill-text: oklch(0.14 0 0);
    --pill-soft-bg: oklch(0.245 0 0); --pill-soft-text: oklch(0.955 0 0);
    --coral: oklch(0.80 0 0); --indigo: oklch(0.94 0 0); --mint: oklch(0.72 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.95 0 0), oklch(0.62 0 0));
    --danger-bg: oklch(0.95 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.24 0 0); --skel-hi: oklch(0.33 0 0);
  }

  [data-theme="bw-grainy-gradient"] {
    --bg: oklch(0.94 0 0);
    --bg-grad: radial-gradient(120% 90% at 12% 10% in oklch, oklch(0.995 0 0) 0%, oklch(0.86 0 0) 52%, oklch(0.955 0 0) 100%);
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='0.18'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 20s steps(10) infinite;
    --card: oklch(0.99 0 0 / 0.86); --card-border: oklch(0.15 0 0 / 0.10);
    --shadow: 0 22px 54px oklch(0.14 0 0 / 0.09); --shadow-sm: 0 8px 22px oklch(0.14 0 0 / 0.06);
    --text: oklch(0.16 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.93 0 0); --surface-hover: oklch(0.89 0 0);
    --pill-bg: oklch(0.16 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.92 0 0); --pill-soft-text: oklch(0.16 0 0);
    --coral: oklch(0.32 0 0); --indigo: oklch(0.18 0 0); --mint: oklch(0.44 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.16 0 0), oklch(0.50 0 0), oklch(0.22 0 0));
    --danger-bg: oklch(0.16 0 0 / 0.10); --danger-text: oklch(0.22 0 0);
    --skel-base: oklch(0.89 0 0); --skel-hi: oklch(0.96 0 0);
  }
  [data-theme="bw-grainy-gradient-inverted"] {
    --bg: oklch(0.12 0 0);
    --bg-grad: radial-gradient(120% 90% at 88% 12% in oklch, oklch(0.28 0 0) 0%, oklch(0.11 0 0) 54%, oklch(0.19 0 0) 100%);
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='0.20'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 20s steps(10) infinite;
    --card: oklch(0.175 0 0 / 0.86); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.23 0 0); --surface-hover: oklch(0.28 0 0);
    --pill-bg: oklch(0.96 0 0); --pill-text: oklch(0.13 0 0);
    --pill-soft-bg: oklch(0.24 0 0); --pill-soft-text: oklch(0.96 0 0);
    --coral: oklch(0.82 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.74 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.95 0 0), oklch(0.60 0 0), oklch(0.88 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.23 0 0); --skel-hi: oklch(0.32 0 0);
  }

  [data-theme="bw-contours"] {
    --bg: oklch(0.98 0 0);
    --bg-grad: linear-gradient(160deg in oklch, oklch(0.995 0 0), oklch(0.955 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180' fill='none'%3E%3Cpath d='M-20 45 C 35 15, 75 75, 130 40 C 160 22, 185 35, 200 45' stroke='%23161616' stroke-opacity='0.14' stroke-width='1.2'/%3E%3Cpath d='M-20 85 C 30 55, 85 115, 140 78 C 170 58, 190 72, 200 85' stroke='%23161616' stroke-opacity='0.11' stroke-width='1.1'/%3E%3Cpath d='M-20 128 C 28 96, 82 152, 145 118 C 172 103, 188 115, 200 128' stroke='%23161616' stroke-opacity='0.14' stroke-width='1.2'/%3E%3Cpath d='M-20 168 C 40 140, 90 186, 150 156 C 174 144, 190 155, 200 168' stroke='%23161616' stroke-opacity='0.09' stroke-width='1'/%3E%3Cellipse cx='58' cy='58' rx='26' ry='15' stroke='%23161616' stroke-opacity='0.13' stroke-width='1.1'/%3E%3Cellipse cx='138' cy='138' rx='22' ry='12' stroke='%23161616' stroke-opacity='0.12' stroke-width='1.1'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 28s linear infinite;
    --card: oklch(0.995 0 0 / 0.90); --card-border: oklch(0.15 0 0 / 0.11);
    --shadow: 0 22px 54px oklch(0.14 0 0 / 0.08); --shadow-sm: 0 8px 22px oklch(0.14 0 0 / 0.05);
    --text: oklch(0.15 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.94 0 0); --surface-hover: oklch(0.90 0 0);
    --pill-bg: oklch(0.15 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.93 0 0); --pill-soft-text: oklch(0.15 0 0);
    --coral: oklch(0.30 0 0); --indigo: oklch(0.16 0 0); --mint: oklch(0.42 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.15 0 0), oklch(0.45 0 0));
    --danger-bg: oklch(0.15 0 0 / 0.09); --danger-text: oklch(0.20 0 0);
    --skel-base: oklch(0.90 0 0); --skel-hi: oklch(0.97 0 0);
  }
  [data-theme="bw-contours-inverted"] {
    --bg: oklch(0.125 0 0);
    --bg-grad: linear-gradient(160deg in oklch, oklch(0.105 0 0), oklch(0.165 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180' fill='none'%3E%3Cpath d='M-20 45 C 35 15, 75 75, 130 40 C 160 22, 185 35, 200 45' stroke='%23ffffff' stroke-opacity='0.16' stroke-width='1.2'/%3E%3Cpath d='M-20 85 C 30 55, 85 115, 140 78 C 170 58, 190 72, 200 85' stroke='%23ffffff' stroke-opacity='0.12' stroke-width='1.1'/%3E%3Cpath d='M-20 128 C 28 96, 82 152, 145 118 C 172 103, 188 115, 200 128' stroke='%23ffffff' stroke-opacity='0.16' stroke-width='1.2'/%3E%3Cpath d='M-20 168 C 40 140, 90 186, 150 156 C 174 144, 190 155, 200 168' stroke='%23ffffff' stroke-opacity='0.10' stroke-width='1'/%3E%3Cellipse cx='58' cy='58' rx='26' ry='15' stroke='%23ffffff' stroke-opacity='0.14' stroke-width='1.1'/%3E%3Cellipse cx='138' cy='138' rx='22' ry='12' stroke='%23ffffff' stroke-opacity='0.13' stroke-width='1.1'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 28s linear infinite;
    --card: oklch(0.17 0 0 / 0.90); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.225 0 0); --surface-hover: oklch(0.275 0 0);
    --pill-bg: oklch(0.96 0 0); --pill-text: oklch(0.13 0 0);
    --pill-soft-bg: oklch(0.235 0 0); --pill-soft-text: oklch(0.96 0 0);
    --coral: oklch(0.84 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.76 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.96 0 0), oklch(0.64 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.23 0 0); --skel-hi: oklch(0.32 0 0);
  }

  [data-theme="bw-square-grid"] {
    --bg: oklch(0.98 0 0);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.992 0 0), oklch(0.952 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20'%3E%3Crect x='2' y='2' width='2.5' height='2.5' fill='%23111111' fill-opacity='0.22'/%3E%3C/svg%3E");
    --bg-size: 20px 20px; --bg-anim: ts-bg-drift 36s linear infinite;
    --card: oklch(0.995 0 0 / 0.91); --card-border: oklch(0.15 0 0 / 0.11);
    --shadow: 0 22px 54px oklch(0.14 0 0 / 0.08); --shadow-sm: 0 8px 22px oklch(0.14 0 0 / 0.05);
    --text: oklch(0.15 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.94 0 0); --surface-hover: oklch(0.90 0 0);
    --pill-bg: oklch(0.15 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.93 0 0); --pill-soft-text: oklch(0.15 0 0);
    --coral: oklch(0.30 0 0); --indigo: oklch(0.16 0 0); --mint: oklch(0.42 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.15 0 0), oklch(0.48 0 0));
    --danger-bg: oklch(0.15 0 0 / 0.09); --danger-text: oklch(0.20 0 0);
    --skel-base: oklch(0.90 0 0); --skel-hi: oklch(0.97 0 0);
  }
  [data-theme="bw-square-grid-inverted"] {
    --bg: oklch(0.125 0 0);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.105 0 0), oklch(0.16 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20'%3E%3Crect x='2' y='2' width='2.5' height='2.5' fill='%23ffffff' fill-opacity='0.22'/%3E%3C/svg%3E");
    --bg-size: 20px 20px; --bg-anim: ts-bg-drift 36s linear infinite;
    --card: oklch(0.17 0 0 / 0.91); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.225 0 0); --surface-hover: oklch(0.275 0 0);
    --pill-bg: oklch(0.96 0 0); --pill-text: oklch(0.13 0 0);
    --pill-soft-bg: oklch(0.235 0 0); --pill-soft-text: oklch(0.96 0 0);
    --coral: oklch(0.84 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.76 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.96 0 0), oklch(0.64 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.23 0 0); --skel-hi: oklch(0.32 0 0);
  }

  /* ── OKLCH COLOR & MINIMAL PALETTES ── */
  [data-theme="mini-dots"] {
    --bg: oklch(0.968 0.008 265);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.985 0.006 265), oklch(0.955 0.012 250));
    --bg-pattern: radial-gradient(oklch(0.20 0.025 272 / 0.10) 1.25px, transparent 1.25px);
    --bg-size: 18px 18px; --bg-anim: none;
  }
  [data-theme="mini-dots-inverted"] {
    --bg: oklch(0.14 0.018 272);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.13 0.02 272), oklch(0.18 0.025 268));
    --bg-pattern: radial-gradient(oklch(0.98 0 0 / 0.11) 1.25px, transparent 1.25px);
    --bg-size: 18px 18px; --bg-anim: none;
    --card: oklch(0.19 0.02 272 / 0.94); --card-border: oklch(0.98 0 0 / 0.08);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.48); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.36);
    --text: oklch(0.965 0.006 270); --muted: oklch(0.68 0.028 272);
    --surface: oklch(0.24 0.024 272); --surface-hover: oklch(0.29 0.028 272);
    --pill-bg: oklch(0.98 0 0); --pill-text: oklch(0.18 0.02 272);
    --pill-soft-bg: oklch(0.25 0.025 272); --pill-soft-text: oklch(0.965 0.006 270);
    --danger-bg: oklch(0.68 0.20 22 / 0.16); --danger-text: oklch(0.75 0.17 22);
    --skel-base: oklch(0.24 0.02 272); --skel-hi: oklch(0.32 0.025 272);
  }
  [data-theme="dark"] {
    --bg: oklch(0.14 0.018 272);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.13 0.02 272), oklch(0.17 0.025 268));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.19 0.02 272 / 0.94); --card-border: oklch(0.98 0 0 / 0.08);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.48); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.36);
    --text: oklch(0.965 0.006 270); --muted: oklch(0.68 0.028 272);
    --surface: oklch(0.24 0.024 272); --surface-hover: oklch(0.29 0.028 272);
    --pill-bg: oklch(0.98 0 0); --pill-text: oklch(0.18 0.02 272);
    --pill-soft-bg: oklch(0.25 0.025 272); --pill-soft-text: oklch(0.965 0.006 270);
    --danger-bg: oklch(0.68 0.20 22 / 0.16); --danger-text: oklch(0.75 0.17 22);
    --skel-base: oklch(0.24 0.02 272); --skel-hi: oklch(0.32 0.025 272);
  }
  [data-theme="midnight-indigo"] {
    --bg: oklch(0.15 0.045 268);
    --bg-grad: radial-gradient(circle at 20% 10% in oklch, oklch(0.23 0.08 272), oklch(0.13 0.04 266));
    --bg-pattern: radial-gradient(oklch(0.70 0.16 272 / 0.16) 1.2px, transparent 1.2px);
    --bg-size: 20px 20px; --bg-anim: none;
    --card: oklch(0.20 0.045 268 / 0.93); --card-border: oklch(0.70 0.15 272 / 0.14);
    --shadow: 0 24px 60px oklch(0.08 0.03 268 / 0.60); --shadow-sm: 0 10px 28px oklch(0.08 0.03 268 / 0.42);
    --text: oklch(0.955 0.02 268); --muted: oklch(0.69 0.055 268);
    --surface: oklch(0.255 0.055 268); --surface-hover: oklch(0.305 0.065 268);
    --pill-bg: oklch(0.62 0.21 275); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.27 0.055 268); --pill-soft-text: oklch(0.955 0.02 268);
    --coral: oklch(0.70 0.19 12); --indigo: oklch(0.69 0.18 275); --mint: oklch(0.79 0.14 180);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.69 0.18 275), oklch(0.79 0.14 180));
    --danger-bg: oklch(0.70 0.19 12 / 0.15); --danger-text: oklch(0.78 0.15 12);
    --skel-base: oklch(0.25 0.05 268); --skel-hi: oklch(0.34 0.07 268);
  }
  [data-theme="nordic-frost"] {
    --bg: oklch(0.95 0.015 245);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.975 0.010 245), oklch(0.925 0.025 235));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.004 245 / 0.94); --card-border: oklch(0.35 0.08 250 / 0.09);
    --text: oklch(0.24 0.05 248); --muted: oklch(0.54 0.04 248);
    --surface: oklch(0.95 0.014 245); --surface-hover: oklch(0.91 0.020 245);
    --pill-bg: oklch(0.35 0.085 250); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.93 0.018 245); --pill-soft-text: oklch(0.24 0.05 248);
    --coral: oklch(0.65 0.21 15); --indigo: oklch(0.62 0.18 255); --mint: oklch(0.70 0.14 182);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.62 0.18 255), oklch(0.70 0.14 182));
    --skel-base: oklch(0.91 0.015 245); --skel-hi: oklch(0.97 0.008 245);
  }
  [data-theme="matcha-cream"] {
    --bg: oklch(0.96 0.014 130);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.98 0.010 125), oklch(0.935 0.022 140));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.006 130 / 0.94); --card-border: oklch(0.30 0.055 150 / 0.09);
    --text: oklch(0.25 0.045 148); --muted: oklch(0.54 0.03 148);
    --surface: oklch(0.95 0.014 130); --surface-hover: oklch(0.915 0.018 135);
    --pill-bg: oklch(0.33 0.065 150); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.93 0.018 135); --pill-soft-text: oklch(0.25 0.045 148);
    --coral: oklch(0.70 0.18 14); --indigo: oklch(0.68 0.16 158); --mint: oklch(0.72 0.18 148);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.68 0.16 158), oklch(0.72 0.18 148));
    --skel-base: oklch(0.91 0.015 135); --skel-hi: oklch(0.97 0.008 130);
  }
  [data-theme="pitch"] {
    --bg: oklch(0.105 0 0); --bg-grad: linear-gradient(135deg, oklch(0.105 0 0), oklch(0.14 0 0));
    --bg-pattern:none; --card: oklch(0.17 0 0 / .78); --card-border: oklch(.96 0 0 / .12);
    --text:oklch(.96 0 0); --muted:oklch(.66 0 0); --surface:oklch(.15 0 0); --surface-hover:oklch(.23 0 0);
    --pill-bg:oklch(.96 0 0); --pill-text:oklch(.1 0 0); --pill-soft-bg:oklch(.24 0 0); --pill-soft-text:oklch(.96 0 0);
    --indigo:oklch(.86 0 0); --mint:oklch(.86 0 0);
  }
  [data-theme="cyber-mint"] {
    --bg: oklch(0.14 0.025 185);
    --bg-grad: radial-gradient(circle at 80% 15% in oklch, oklch(0.21 0.05 178), oklch(0.12 0.022 188));
    --bg-pattern: radial-gradient(oklch(0.78 0.16 168 / 0.14) 1.2px, transparent 1.2px);
    --bg-size: 20px 20px; --bg-anim: none;
    --card: oklch(0.19 0.028 185 / 0.93); --card-border: oklch(0.78 0.15 168 / 0.15);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0.025 178); --muted: oklch(0.68 0.045 178);
    --surface: oklch(0.24 0.032 185); --surface-hover: oklch(0.29 0.038 185);
    --pill-bg: oklch(0.78 0.16 168); --pill-text: oklch(0.16 0.03 175);
    --pill-soft-bg: oklch(0.25 0.034 185); --pill-soft-text: oklch(0.96 0.025 178);
    --coral: oklch(0.68 0.20 22); --indigo: oklch(0.78 0.13 205); --mint: oklch(0.78 0.16 168);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.78 0.16 168), oklch(0.78 0.13 205));
    --danger-bg: oklch(0.68 0.20 22 / 0.16); --danger-text: oklch(0.76 0.16 22);
    --skel-base: oklch(0.24 0.03 185); --skel-hi: oklch(0.32 0.04 180);
  }
  [data-theme="rose-quartz"] {
    --bg: oklch(0.96 0.014 350);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.98 0.010 350), oklch(0.935 0.022 338));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.006 350 / 0.94); --card-border: oklch(0.32 0.06 335 / 0.09);
    --text: oklch(0.25 0.045 338); --muted: oklch(0.55 0.04 338);
    --surface: oklch(0.95 0.016 350); --surface-hover: oklch(0.91 0.022 342);
    --pill-bg: oklch(0.30 0.068 335); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.93 0.02 345); --pill-soft-text: oklch(0.25 0.045 338);
    --coral: oklch(0.65 0.21 15); --indigo: oklch(0.64 0.22 308); --mint: oklch(0.70 0.15 162);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.65 0.21 15), oklch(0.64 0.22 308));
    --skel-base: oklch(0.91 0.016 345); --skel-hi: oklch(0.97 0.008 350);
  }
  [data-theme="sunset-ember"] {
    --bg: oklch(0.16 0.022 15);
    --bg-grad: radial-gradient(circle at 18% 12% in oklch, oklch(0.25 0.065 35), oklch(0.14 0.02 15));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.21 0.025 15 / 0.93); --card-border: oklch(0.74 0.16 48 / 0.15);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.54); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.40);
    --text: oklch(0.96 0.015 48); --muted: oklch(0.67 0.03 25);
    --surface: oklch(0.265 0.028 15); --surface-hover: oklch(0.315 0.034 15);
    --pill-bg: oklch(0.74 0.17 45); --pill-text: oklch(0.16 0.03 30);
    --pill-soft-bg: oklch(0.275 0.03 15); --pill-soft-text: oklch(0.96 0.015 48);
    --coral: oklch(0.68 0.21 16); --indigo: oklch(0.74 0.17 45); --mint: oklch(0.84 0.16 84);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.68 0.21 16), oklch(0.74 0.17 45), oklch(0.84 0.16 84));
    --danger-bg: oklch(0.68 0.21 16 / 0.16); --danger-text: oklch(0.76 0.17 16);
    --skel-base: oklch(0.26 0.025 15); --skel-hi: oklch(0.35 0.04 28);
  }

  @keyframes ts-bg-drift {
    0% { background-position: 0 0, 0 0; }
    100% { background-position: 180px 180px, 0 0; }
  }
  @keyframes ts-shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
  }
  @keyframes ts-spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
  @keyframes ts-pulse-bar {
    0%, 100% { transform: scaleY(0.35); opacity: 0.55; }
    50% { transform: scaleY(1); opacity: 1; }
  }

  * { box-sizing:border-box; margin:0; padding:0; }
  body {
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;
    background-color: var(--bg);
    background-image: var(--bg-pattern), var(--bg-grad);
    background-size: var(--bg-size), 100% 100%;
    background-attachment: fixed;
    animation: var(--bg-anim);
    color:var(--text); min-height:100vh;
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    padding:28px; transition:background-color .25s,color .25s;
    position:relative; overflow-x:hidden;
  }
  #bg-ascii-canvas {
    position:fixed; inset:0; width:100vw; height:100vh;
    pointer-events:none; z-index:0; opacity:0; transition:opacity .3s ease;
  }
  #bg-ascii-canvas.active { opacity:1; }

  .shell { width:100%; max-width:1100px; display:flex; flex-direction:column; gap:20px; position:relative; z-index:1; }
  .topbar { background:var(--card); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); border:1px solid var(--card-border); border-radius:22px; box-shadow:var(--shadow-sm); padding:14px 22px; display:flex; align-items:center; justify-content:space-between; gap:16px; }
  .brand { display:flex; align-items:center; gap:12px; }
  .brand-icon { width:38px; height:38px; border-radius:10px; object-fit:contain; background:transparent; box-shadow:none; flex-shrink:0; }
  .brand-title { font-size:17px; font-weight:700; letter-spacing:-.3px; }
  .brand-sub { font-size:12px; color:var(--muted); margin-top:1px; }
  .topbar-right { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
  .dot-cluster { display:flex; align-items:center; gap:6px; padding:6px 12px; border-radius:999px; background:var(--surface); font-size:11.5px; font-weight:600; color:var(--muted); }
  .dot { width:9px; height:9px; border-radius:50%; display:inline-block; flex-shrink:0; }
  .theme-pill { border:none; background:var(--pill-bg); color:var(--pill-text); padding:9px 16px; border-radius:999px; font-size:12.5px; font-weight:600; cursor:pointer; display:flex; align-items:center; gap:7px; transition:transform .15s,opacity .15s; }
  .theme-pill:hover { opacity:.9; transform:translateY(-1px); }
  .grid { display:grid; grid-template-columns:330px 1fr; gap:22px; align-items:stretch; }
  .card { background:var(--card); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); border:1px solid var(--card-border); border-radius:26px; box-shadow:var(--shadow); padding:24px; display:flex; flex-direction:column; }
  .card-head { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; }
  .card-title { font-size:16px; font-weight:700; letter-spacing:-.2px; }
  .btn-pill { border:none; border-radius:999px; padding:8px 15px; font-size:12px; font-weight:600; cursor:pointer; transition:transform .12s,opacity .15s,background .15s; }
  .btn-pill:hover { transform:translateY(-1px); }
  .btn-dark { background:var(--pill-bg); color:var(--pill-text); }
  .btn-soft { background:var(--pill-soft-bg); color:var(--pill-soft-text); }
  .btn-danger { background:var(--danger-bg); color:var(--danger-text); }
  .search-wrap { position:relative; margin-bottom:14px; }
  .search-input { width:100%; background:var(--surface); border:1px solid transparent; border-radius:14px; padding:11px 14px; color:var(--text); font-size:13px; outline:none; transition:border-color .15s; }
  .search-input:focus { border-color:var(--indigo); }
  .profile-list { display:flex; flex-direction:column; gap:8px; flex:1; overflow-y:auto; max-height:420px; padding-right:2px; }
  .profile-item { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:11px 13px; border-radius:16px; background:var(--surface); border:1.5px solid transparent; cursor:pointer; transition:background .15s,border-color .15s,transform .12s; }
  .profile-item:hover { background:var(--surface-hover); }
  .profile-item.active { border-color:var(--indigo); background:var(--card); box-shadow:var(--shadow-sm); }
  .profile-left { display:flex; align-items:center; gap:11px; min-width:0; }
  .avatar { width:34px; height:34px; border-radius:50%; background:var(--pill-bg); color:var(--pill-text); font-size:13px; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
  .profile-meta { min-width:0; }
  .profile-name { font-size:13.5px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .profile-sub { font-size:11.5px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; margin-top:2px; }
  .del-mini { border:none; background:transparent; color:var(--muted); width:28px; height:28px; border-radius:999px; font-size:14px; cursor:pointer; display:flex; align-items:center; justify-content:center; flex-shrink:0; transition:background .15s,color .15s; }
  .del-mini:hover { background:var(--danger-bg); color:var(--danger-text); }
  .empty-profiles { text-align:center; color:var(--muted); font-size:12.5px; padding:40px 14px; line-height:1.5; }
  .form-grid { display:grid; grid-template-columns:1fr 1fr; gap:14px 16px; }
  .field { display:flex; flex-direction:column; gap:6px; }
  .label { font-size:12px; font-weight:600; color:var(--muted); }
  .input-wrap { position:relative; display:flex; align-items:center; }
  .input { width:100%; background:var(--surface); border:1.5px solid transparent; border-radius:14px; padding:11px 14px; color:var(--text); font-size:13.5px; outline:none; transition:border-color .15s,background .15s; }
  .input:focus { border-color:var(--indigo); background:var(--card); }
  .eye-btn { position:absolute; right:10px; border:none; background:transparent; color:var(--muted); font-size:11.5px; font-weight:600; cursor:pointer; padding:4px 8px; border-radius:8px; }
  .eye-btn:hover { background:var(--surface-hover); color:var(--text); }
  .key-status-box { width:100%; background:var(--surface); border:1.5px solid transparent; border-radius:14px; padding:10px 14px; display:flex; align-items:center; justify-content:space-between; gap:10px; cursor:pointer; transition:border-color .15s,background .15s; }
  .key-status-box:hover { border-color:var(--indigo); background:var(--surface-hover); }
  .key-status-left { display:flex; align-items:center; gap:8px; font-size:13px; font-weight:600; color:var(--text); min-width:0; }
  .key-status-action { font-size:11.5px; font-weight:600; color:var(--indigo); flex-shrink:0; }
  .sub-grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-top:16px; }
  .styles-box { background:var(--surface); border-radius:20px; padding:15px 16px; }
  .styles-head { font-size:13px; font-weight:700; margin-bottom:10px; }
  .model-list { display:flex; flex-direction:column; gap:8px; max-height:260px; overflow-y:auto; padding:2px 5px 2px 0; scrollbar-width:thin; }
  .model-filter-row { display:flex; gap:5px; margin:0 0 9px; }
  .model-filter { border:1px solid var(--card-border); background:transparent; color:var(--muted); padding:5px 10px; border-radius:999px; font-size:10px; font-weight:650; cursor:pointer; }
  .model-filter.active { background:var(--surface-hover); color:var(--text); border-color:var(--muted); }
  .model-tier { display:block; margin-top:2px; color:var(--muted); opacity:.78; font-size:9px; font-weight:550; letter-spacing:.15px; }
  .model-opt { cursor:grab; }
  .model-opt.dragging { opacity:.45; }
  .model-opt.drag-over { outline:2px dashed var(--indigo); }
  .model-order-num { font-size:10px; color:var(--muted); font-weight:700; min-width:18px; }
  .info-tip { position:relative; display:inline-flex; align-items:center; justify-content:center; width:15px; height:15px; border:1px solid var(--muted); border-radius:50%; padding:0; margin-left:5px; background:transparent; color:var(--muted); font:700 10px/1 Arial,sans-serif; cursor:help; vertical-align:middle; }
  .info-tip::after { content:attr(data-tip); position:absolute; left:50%; bottom:calc(100% + 8px); transform:translateX(-50%); width:max-content; max-width:260px; white-space:normal; padding:8px 10px; border-radius:9px; background:var(--text); color:var(--bg); font:500 11px/1.4 system-ui,sans-serif; box-shadow:var(--shadow-sm); opacity:0; visibility:hidden; pointer-events:none; z-index:1300; }
  .info-tip:hover::after,.info-tip:focus-visible::after { opacity:1; visibility:visible; }
  .provider-row { display:grid; grid-template-columns:1fr 1.2fr auto; gap:8px; align-items:end; }
  .model-note { font-size:11px; line-height:1.45; color:var(--muted); }
  .toggle-input-row { display:flex; align-items:center; justify-content:space-between; gap:12px; border:1px solid var(--card-border); border-radius:13px; background:var(--surface); padding:10px 12px; }
  .toggle-input-row input { accent-color:var(--indigo); width:16px; height:16px; }
  .usage-page { display:none; flex-direction:column; gap:16px; }
  .usage-page.active { display:flex; }
  .usage-chart { display:flex; align-items:flex-end; gap:9px; height:170px; padding:15px 8px 0; border-bottom:1px solid var(--card-border); }
  .usage-chart-col { flex:1; min-width:0; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; height:100%; gap:6px; }
  .usage-chart-bar { width:min(34px,70%); min-height:2px; border-radius:8px 8px 2px 2px; background:linear-gradient(180deg,var(--indigo),var(--mint)); }
  .usage-chart-label { font-size:9px; color:var(--muted); white-space:nowrap; }
  .nav-btn { border:1px solid var(--card-border); background:var(--surface); color:var(--text); padding:8px 12px; border-radius:999px; font-size:11px; font-weight:650; cursor:pointer; }
  .nav-btn.active { background:var(--pill-bg); color:var(--pill-text); }
  .model-opt { display:flex; align-items:center; justify-content:space-between; padding:8px 10px; border-radius:12px; cursor:pointer; border:1.5px solid transparent; transition:background .15s,border-color .15s; }
  .model-opt:hover { background:var(--surface-hover); }
  .model-opt.selected { background:var(--card); border-color:var(--indigo); box-shadow:var(--shadow-sm); }
  .model-left { display:flex; align-items:center; gap:10px; }
  .ring { width:18px; height:18px; border-radius:50%; border:2.5px solid var(--text); display:flex; align-items:center; justify-content:center; }
  .ring-dot { width:9px; height:9px; border-radius:50%; }
  .model-name { font-size:12.5px; font-weight:600; }
  .model-tag { font-size:10.5px; color:var(--muted); }
  .session-box { background:var(--surface); border-radius:20px; padding:15px 16px; display:flex; flex-direction:column; justify-content:space-between; gap:12px; }
  .toggle-row { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:10px 12px; border-radius:14px; background:var(--card); cursor:pointer; }
  .switch { width:38px; height:22px; border-radius:999px; background:var(--surface-hover); position:relative; transition:background .2s; flex-shrink:0; }
  .switch.on { background:var(--mint); }
  .switch::after { content:""; position:absolute; width:16px; height:16px; border-radius:50%; background:#fff; top:3px; left:3px; transition:transform .2s; box-shadow:0 2px 5px rgba(0,0,0,.2); }
  .switch.on::after { transform:translateX(16px); }
  .footer-bar { margin-top:20px; padding-top:16px; border-top:1px solid var(--card-border); display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
  .footer-actions { display:flex; align-items:center; gap:8px; }
  .btn-launch { border:none; border-radius:999px; padding:12px 26px; background:var(--pill-bg); color:var(--pill-text); font-size:13.5px; font-weight:700; cursor:pointer; box-shadow:var(--shadow-sm); transition:transform .15s,opacity .15s; }
  .btn-launch:hover { transform:translateY(-1px); opacity:.93; }
  .toast { font-size:12px; font-weight:600; color:var(--indigo); min-height:18px; }
  .toast.err { color:var(--danger-text); }

  /* ── SKELETON LOADERS ── */
  .skel {
    background: linear-gradient(90deg in oklch, var(--skel-base) 25%, var(--skel-hi) 50%, var(--skel-base) 75%);
    background-size: 200% 100%;
    animation: ts-shimmer 1.35s ease-in-out infinite;
    border-radius: 10px;
  }
  .skel-profile { height:56px; border-radius:16px; padding:11px 13px; display:flex; align-items:center; gap:11px; background:var(--surface); }
  .skel-avatar { width:34px; height:34px; border-radius:50%; flex-shrink:0; }
  .skel-col { flex:1; display:flex; flex-direction:column; gap:6px; }
  .skel-line { height:11px; border-radius:6px; }

  /* ── SETTINGS PAGE + TABS ── */
  .settings-page { display:none; width:100%; max-width:1100px; flex-direction:column; gap:16px; }
  .settings-page.active { display:flex; }
  .settings-card { width:100%; max-width:100%; max-height:none; overflow:visible; padding:24px; display:flex; flex-direction:column; gap:16px; }
  .modal-head { display:flex; align-items:center; justify-content:space-between; gap:12px; }
  .close-btn { border:none; background:var(--surface); color:var(--muted); width:32px; height:32px; border-radius:999px; font-size:18px; line-height:1; cursor:pointer; display:flex; align-items:center; justify-content:center; transition:background .15s,color .15s; }
  .close-btn:hover { background:var(--surface-hover); color:var(--text); }

  .tab-bar { display:inline-flex; gap:6px; padding:4px; border-radius:999px; background:var(--surface); align-self:flex-start; }
  .tab-btn { border:none; background:transparent; color:var(--muted); padding:7px 15px; border-radius:999px; font-size:12px; font-weight:600; cursor:pointer; transition:background .15s,color .15s,box-shadow .15s; }
  .tab-btn.active { background:var(--pill-bg); color:var(--pill-text); box-shadow:var(--shadow-sm); }
  .tab-pane { display:none; flex-direction:column; gap:15px; }
  .tab-pane.active { display:flex; }

  .sec-badge { display:inline-flex; align-items:center; gap:6px; font-size:11px; font-weight:600; padding:4px 10px; border-radius:999px; background:var(--surface); color:var(--text); }
  .cap-presets { display:flex; flex-wrap:wrap; gap:6px; margin-top:4px; }
  .chip-btn { border:none; background:var(--surface); color:var(--muted); padding:4px 10px; border-radius:999px; font-size:11px; font-weight:600; cursor:pointer; transition:background .15s,color .15s; }
  .chip-btn:hover { background:var(--surface-hover); color:var(--text); }

  .usage-panel { background:var(--surface); border-radius:18px; padding:14px 16px; display:flex; flex-direction:column; gap:12px; }
  .usage-grid { display:grid; grid-template-columns:repeat(4, 1fr); gap:8px; }
  .usage-stat { background:var(--card); border:1px solid var(--card-border); border-radius:13px; padding:10px 11px; }
  .usage-lbl { font-size:10px; font-weight:600; color:var(--muted); text-transform:uppercase; letter-spacing:.5px; }
  .usage-val { font-size:15px; font-weight:700; margin-top:3px; font-variant-numeric:tabular-nums; }
  .usage-sub { font-size:10.5px; color:var(--muted); margin-top:2px; }
  .cap-bar-track { width:100%; height:8px; border-radius:999px; background:var(--card); overflow:hidden; border:1px solid var(--card-border); }
  .cap-bar-fill { height:100%; width:0%; border-radius:999px; background:linear-gradient(90deg in oklch, var(--mint), var(--indigo), var(--coral)); transition:width .35s ease; }

  /* ── THEME BUTTONS WITH REAL THEME PREVIEW BACKGROUNDS ── */
  .theme-group-title { font-size:11px; font-weight:700; color:var(--muted); text-transform:uppercase; letter-spacing:.6px; margin-bottom:8px; }
  .theme-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
  .theme-card {
    position:relative; overflow:hidden;
    border:2px solid var(--card-border);
    border-radius:16px; padding:14px 13px; min-height:76px;
    cursor:pointer; display:flex; flex-direction:column; justify-content:space-between; gap:8px; text-align:left;
    transition:transform .14s,border-color .15s,box-shadow .15s;
  }
  .theme-card:hover { transform:translateY(-2px); box-shadow:var(--shadow-sm); }
  .theme-card.active { border-color:var(--indigo); box-shadow:0 0 0 2px var(--indigo), var(--shadow-sm); }
  .theme-card-top { display:flex; align-items:center; justify-content:space-between; width:100%; gap:8px; position:relative; z-index:1; }
  .theme-swatch-dots { display:inline-flex; align-items:center; gap:4px; padding:3px 7px; border-radius:999px; backdrop-filter:blur(6px); }
  .sw-dot { width:7px; height:7px; border-radius:50%; display:inline-block; }
  .theme-badge { font-size:9.5px; font-weight:700; padding:3px 7px; border-radius:999px; text-transform:uppercase; letter-spacing:.45px; backdrop-filter:blur(6px); }
  .theme-card-name { font-size:12.5px; font-weight:700; position:relative; z-index:1; padding:3px 8px; border-radius:8px; align-self:flex-start; backdrop-filter:blur(6px); }
  .modal-footer { display:flex; align-items:center; justify-content:space-between; gap:12px; padding-top:10px; border-top:1px solid var(--card-border); }
  .hint-small { font-size:11.5px; color:var(--muted); line-height:1.45; }

  /* ── INTERRUPTIBLE AI LAUNCH ANIMATION OVERLAY ── */
  .ai-launch-backdrop {
    position:fixed; inset:0; background:oklch(0.12 0.02 268 / 0.56);
    backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px);
    display:none; align-items:center; justify-content:center; padding:24px; z-index:1200;
  }
  .ai-launch-backdrop.open { display:flex; }
  .ai-launch-card {
    width:100%; max-width:380px; background:var(--card); border:1px solid var(--card-border);
    border-radius:26px; box-shadow:var(--shadow); padding:28px 24px;
    display:flex; flex-direction:column; align-items:center; gap:16px; text-align:center;
  }
  .ai-orb-wrap { position:relative; width:64px; height:64px; display:flex; align-items:center; justify-content:center; }
  .ai-orb-ring {
    position:absolute; inset:0; border-radius:50%;
    background:conic-gradient(from 0deg in oklch, var(--coral), var(--indigo), var(--mint), var(--coral));
    -webkit-mask:radial-gradient(farthest-side, transparent calc(100% - 5px), #000 calc(100% - 4px));
    mask:radial-gradient(farthest-side, transparent calc(100% - 5px), #000 calc(100% - 4px));
    animation:ts-spin 1.1s linear infinite;
  }
  .ai-wave { display:flex; align-items:center; gap:4px; height:24px; }
  .ai-wave span { width:4px; height:20px; border-radius:99px; background:var(--text); animation:ts-pulse-bar 0.9s ease-in-out infinite; }
  .ai-wave span:nth-child(2) { animation-delay:0.15s; }
  .ai-wave span:nth-child(3) { animation-delay:0.30s; }
  .ai-wave span:nth-child(4) { animation-delay:0.45s; }

  @media (max-width:860px) {
    .grid,.sub-grid,.form-grid { grid-template-columns:1fr; }
    .usage-grid { grid-template-columns:1fr 1fr; }
  }


  /* ── TURBOSPARX WORKSPACE REDESIGN ──────────────────────────────── */
  /* Theme bridge: redesigned workspace uses the active preset tokens. */
  :root, [data-theme] {
    --ui-bg: var(--bg); --ui-panel: var(--card); --ui-panel-soft: var(--surface);
    --ui-border: var(--card-border); --ui-border-strong: var(--muted);
    --ui-text: var(--text); --ui-muted: var(--muted); --ui-accent: var(--indigo);
    --ui-accent-hover: color-mix(in oklch, var(--indigo) 82%, var(--text));
    --ui-accent-soft: var(--pill-soft-bg); --ui-danger: var(--danger-text);
    --ui-danger-soft: var(--danger-bg); --ui-success: var(--mint); --ui-shadow: var(--shadow-sm);
  }

  html, body { width:100%; min-width:0; min-height:100%; }
  body {
    display:block;
    padding:0;
    margin:0;
    overflow:hidden;
    color:var(--text);
    background:var(--bg-grad, var(--bg)) !important;
    background-image:var(--bg-pattern, none), var(--bg-grad, var(--bg)) !important;
    background-size:var(--bg-size, auto);
    animation:var(--bg-anim, none);
    font-family:Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    -webkit-font-smoothing:antialiased;
    text-rendering:optimizeLegibility;
  }
  #bg-ascii-canvas { display:block; }
  .app-shell {
    width:100%;
    max-width:1600px;
    min-height:100vh;
    height:100vh;
    margin:0 auto;
    display:grid;
    grid-template-columns:236px minmax(0, 1fr);
    background:var(--ui-bg);
    position:relative;
    z-index:1;
    overflow:hidden;
  }
  .sidebar {
    min-width:0;
    height:100vh;
    padding:25px 15px 17px;
    display:flex;
    flex-direction:column;
    gap:0;
    background:#fff;
    border-right:1px solid var(--ui-border);
  }
  .sidebar-brand {
    display:flex;
    align-items:center;
    gap:11px;
    padding:2px 10px 30px;
  }
  .brand-icon {
    width:34px;
    height:34px;
    border-radius:9px;
    object-fit:contain;
    flex:none;
  }
  .sidebar-brand-copy { min-width:0; }
  .brand-title { color:#20252c; font-size:15px; font-weight:730; letter-spacing:-.45px; line-height:1.2; }
  .brand-sub { margin-top:4px; color:#8a929d; font-size:9px; font-weight:700; letter-spacing:1.15px; }
  .sidebar-section-label {
    padding:0 12px 9px;
    color:#9aa1aa;
    font-size:9.5px;
    font-weight:700;
    letter-spacing:1.05px;
    text-transform:uppercase;
  }
  .sidebar-nav { display:flex; flex-direction:column; gap:4px; }
  .nav-btn {
    width:100%;
    min-height:41px;
    display:flex;
    align-items:center;
    gap:11px;
    padding:0 12px;
    border:1px solid transparent;
    border-radius:8px;
    background:transparent;
    color:#626c78;
    font-size:12.5px;
    font-weight:570;
    text-align:left;
    cursor:pointer;
    transition:background .14s ease, color .14s ease, border-color .14s ease;
  }
  .nav-btn svg {
    width:16px;
    height:16px;
    flex:none;
    fill:none;
    stroke:currentColor;
    stroke-width:1.7;
    stroke-linecap:round;
    stroke-linejoin:round;
  }
  .nav-btn:hover { background:#f6f7f9; color:#29323d; }
  .nav-btn.active {
    color:#334e66;
    background:#edf2f6;
    border-color:#e7edf2;
    font-weight:650;
  }
  .sidebar-spacer { flex:1; }
  .sidebar-status {
    display:flex;
    align-items:center;
    gap:9px;
    margin:0 8px 13px;
    padding:11px 10px;
    border-top:1px solid var(--ui-border);
    color:#7c8691;
    font-size:10.5px;
  }
  .sidebar-status .dot { width:7px; height:7px; background:#68a184 !important; }
  .sidebar-settings { margin-top:2px; }
  .sidebar-foot { margin:14px 11px 0; color:#a1a8b1; font-size:9.5px; letter-spacing:.15px; }
  .sidebar-foot span { padding:0 4px; color:#c0c5cc; }

  .main-content {
    min-width:0;
    height:100vh;
    overflow:auto;
    padding:34px clamp(24px, 4vw, 56px) 46px;
    scrollbar-width:thin;
    scrollbar-color:#cdd3db transparent;
  }
  .page-header {
    max-width:1220px;
    margin:0 auto 29px;
    min-height:68px;
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:22px;
  }
  .page-heading-group { min-width:0; }
  .page-eyebrow { margin-bottom:5px; color:#8a939e; font-size:9px; font-weight:700; letter-spacing:1.45px; }
  #page-heading { color:#20252c; font-size:26px; font-weight:690; line-height:1.14; letter-spacing:-.95px; }
  #page-description { margin-top:7px; color:#77818d; font-size:12px; line-height:1.5; }
  .page-header-actions { display:flex; align-items:center; gap:10px; flex:none; }
  .header-metric {
    display:flex;
    align-items:center;
    gap:9px;
    min-width:106px;
    padding:8px 12px;
    border:1px solid var(--ui-border);
    border-radius:8px;
    background:#fff;
    color:var(--ui-text);
  }
  .header-metric .dot { width:7px; height:7px; background:#65a184 !important; }
  .header-metric strong { display:block; font-size:11.5px; font-weight:680; font-variant-numeric:tabular-nums; }
  .header-metric small { display:block; margin-top:2px; color:#929aa4; font-size:8px; font-weight:700; letter-spacing:.75px; }
  .page-content { width:100%; max-width:1220px; margin:0 auto; }
  .dashboard-page { display:none; }
  .dashboard-page.active { display:block; }

  .grid {
    display:grid;
    grid-template-columns:minmax(220px, .72fr) minmax(0, 1.9fr);
    align-items:start;
    gap:17px;
  }
  .card {
    min-width:0;
    padding:21px;
    display:flex;
    flex-direction:column;
    background:#fff;
    border:1px solid var(--ui-border);
    border-radius:11px;
    box-shadow:none;
    backdrop-filter:none;
    -webkit-backdrop-filter:none;
  }
  .card-head { margin-bottom:19px; gap:12px; }
  .card-title { color:#252b33; font-size:14px; font-weight:680; letter-spacing:-.25px; }
  .btn-pill {
    min-height:32px;
    padding:7px 12px;
    border-radius:7px;
    font-size:11.5px;
    font-weight:630;
    box-shadow:none;
    transition:background .14s ease, color .14s ease, border-color .14s ease;
  }
  .btn-pill:hover { transform:none; }
  .btn-dark { background:#354f66; color:#fff; }
  .btn-dark:hover { background:#2a4156; }
  .btn-soft { background:#f0f3f6; color:#43596d; border:1px solid #e7ebef; }
  .btn-soft:hover { background:#e8edf1; }
  .btn-danger { background:#fbf0f0; color:#a04d4d; border:1px solid #f5e5e5; }
  .search-wrap { margin-bottom:12px; }
  .search-input, .input {
    min-height:39px;
    padding:9px 11px;
    border:1px solid #e3e7ec;
    border-radius:7px;
    background:#fff;
    color:#252b33;
    font-size:12px;
    box-shadow:none;
  }
  .search-input:focus, .input:focus { background:#fff; border-color:#8ca0b2; outline:3px solid rgba(69,98,124,.08); }
  .profile-list { gap:5px; max-height:475px; }
  .profile-item {
    padding:10px 10px;
    border:1px solid transparent;
    border-radius:7px;
    background:transparent;
    transition:background .12s ease, border-color .12s ease;
  }
  .profile-item:hover { background:#f7f8fa; }
  .profile-item.active { background:#f1f4f7; border-color:#e3e9ee; box-shadow:none; }
  .avatar { width:31px; height:31px; border-radius:7px; background:#eaf0f4; color:#4b6479; font-size:11px; }
  .profile-name { font-size:12px; font-weight:650; color:#303740; }
  .profile-sub { font-size:10.5px; color:#929aa4; }
  .empty-profiles { padding:30px 10px; font-size:11.5px; }
  .form-grid { gap:15px 14px; }
  .field { gap:7px; }
  .label { color:#68727e; font-size:10.5px; font-weight:650; }
  .input-wrap { width:100%; }
  .eye-btn { right:8px; color:#6f7985; font-size:10.5px; }
  .key-status-box { padding:10px 11px; border:1px solid #e5e9ee; border-radius:7px; background:#f8f9fb; }
  .key-status-box:hover { border-color:#b9c5cf; background:#f3f6f8; }
  .key-status-left { font-size:11.5px; }
  .key-status-action { color:#4f687d; font-size:10.5px; }
  .sub-grid { grid-template-columns:minmax(0,1.12fr) minmax(0,.88fr); gap:12px; margin-top:16px; }
  .styles-box, .session-box {
    min-width:0;
    padding:14px;
    border:1px solid #e7eaee;
    border-radius:8px;
    background:#fafbfc;
  }
  .session-box { display:flex; flex-direction:column; justify-content:space-between; gap:13px; }
  .styles-head { color:#414b56; font-size:11.5px; font-weight:680; }
  .model-list { gap:4px; max-height:230px; }
  .model-filter { padding:4px 9px; font-size:9px; }
  .model-tier { font-size:8.5px; }
  .model-opt { padding:8px 9px; border:1px solid transparent; border-radius:6px; }
  .model-opt:hover { background:#f0f3f6; }
  .model-opt.selected { background:#edf2f6; border-color:#e1e8ee; box-shadow:none; }
  .model-name { color:#333b44; font-size:11px; font-weight:630; }
  .model-tag { color:#8a949f; font-size:9px; }
  .model-note { color:#838d98; font-size:10.5px; line-height:1.55; }
  .toggle-row { padding:10px 9px; border:1px solid #e7eaee; border-radius:7px; background:#fff; }
  .switch { width:30px; height:17px; border-radius:99px; background:#d6dbe1; box-shadow:none; }
  .switch::after { width:13px; height:13px; top:2px; left:2px; }
  .switch.on { background:#557b69; }
  .switch.on::after { transform:translateX(13px); }
  .footer-bar {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:12px;
    margin-top:18px;
    padding-top:15px;
    border-top:1px solid #edf0f2;
  }
  .footer-actions { display:flex; align-items:center; flex-wrap:wrap; gap:7px; }
  .btn-launch {
    min-height:38px;
    padding:9px 17px;
    border:0;
    border-radius:7px;
    background:#354f66;
    color:#fff;
    font-size:11.5px;
    font-weight:670;
    box-shadow:none;
  }
  .btn-launch:hover { background:#2a4156; transform:none; box-shadow:none; }
  .toast { font-size:10.5px; }

  .usage-page { display:none; flex-direction:column; gap:15px; }
  .usage-page.active { display:flex; }
  .usage-page > .card { padding:20px 21px; }
  .usage-page .card-head { margin-bottom:15px; }
  .usage-grid { grid-template-columns:repeat(4, minmax(0,1fr)); gap:10px; }
  .usage-stat { min-width:0; padding:13px 14px; border:1px solid #e8ebef; border-radius:8px; background:#fafbfc; }
  .usage-lbl { color:#818b96; font-size:9px; letter-spacing:.8px; }
  .usage-val { color:#252c34; font-size:20px; font-weight:680; letter-spacing:-.5px; }
  .usage-sub { color:#8b949e; font-size:10px; }
  .usage-chart { height:205px; padding:15px 12px 0; border-bottom:1px solid #e9edf0; }
  .usage-chart-bar { width:min(38px,70%); border-radius:4px 4px 1px 1px; background:#68859c; }
  .usage-chart-label { color:#87919d; font-size:9px; }

  .settings-page { display:none; width:100%; max-width:none; flex-direction:column; gap:15px; }
  .settings-page.active { display:flex; }
  .settings-card { max-width:none; padding:22px; gap:17px; }
  .modal-head { padding-bottom:5px; }
  .close-btn { width:30px; height:30px; border-radius:7px; background:#f1f3f5; color:#717b86; font-size:17px; }
  .tab-bar { gap:3px; padding:3px; border-radius:7px; background:#f2f4f6; }
  .tab-btn { padding:8px 13px; border-radius:5px; font-size:11px; }
  .tab-btn.active { background:#fff; color:#364f64; box-shadow:0 1px 2px rgba(20,30,40,.08); }
  .provider-row { grid-template-columns:minmax(0,1fr) minmax(0,1.25fr) auto; gap:12px; }
  .toggle-input-row { padding:12px 13px; border:1px solid #e7eaee; border-radius:8px; background:#fafbfc; }
  .usage-panel { padding:15px; border:1px solid #e8ebef; border-radius:8px; background:#f8f9fb; }
  .usage-panel .usage-stat { background:#fff; }
  .sec-badge { border-radius:5px; background:#eef3f0; color:#557b69; }
  .cap-presets { gap:5px; }
  .chip-btn { border:1px solid #e5e9ed; border-radius:5px; background:#f8f9fb; color:#687483; }
  .chip-btn:hover { background:#edf1f4; color:#394e61; }
  .modal-footer { padding-top:13px; border-top:1px solid #e9edf0; }
  .theme-grid { grid-template-columns:repeat(3, minmax(0,1fr)); gap:8px; }
  .theme-card { border-width:1px; border-radius:8px; box-shadow:none; }
  .theme-card:hover { transform:none; box-shadow:none; }
  .theme-card.active { box-shadow:inset 0 0 0 1px var(--ui-accent); }
  .info-tip { width:14px; height:14px; margin-left:4px; border-color:#a4adb7; color:#7f8994; font-size:9px; }
  .info-tip::after { border:1px solid rgba(0,0,0,.07); border-radius:6px; background:#26323d; color:#fff; box-shadow:0 6px 18px rgba(25,36,48,.14); }

  .ai-launch-card { max-width:340px; padding:25px; border:1px solid var(--ui-border); border-radius:12px; box-shadow:0 14px 44px rgba(20,28,38,.16); }
  .ai-orb-ring { background:conic-gradient(from 0deg, #55738c, #91a4b1, #55738c); }
  .ai-wave span { background:#58758c; }

  @media (max-width:1050px) {
    .app-shell { grid-template-columns:210px minmax(0,1fr); }
    .main-content { padding:27px 24px 36px; }
    .grid { grid-template-columns:minmax(190px,.68fr) minmax(0,1.7fr); gap:13px; }
    .card { padding:17px; }
  }
  @media (max-width:820px) {
    body { overflow:auto; }
    .app-shell { height:auto; min-height:100vh; display:block; overflow:visible; }
    .sidebar { position:sticky; top:0; z-index:30; width:100%; height:auto; min-height:0; padding:10px 13px; display:flex; flex-direction:row; align-items:center; gap:10px; border-right:0; border-bottom:1px solid var(--ui-border); }
    .sidebar-brand { padding:0 6px 0 0; gap:8px; }
    .brand-icon { width:30px; height:30px; }
    .brand-sub, .sidebar-section-label, .sidebar-status, .sidebar-foot, .sidebar-spacer { display:none; }
    .sidebar-nav { flex-direction:row; flex:1; justify-content:flex-start; }
    .nav-btn { width:auto; min-height:34px; padding:0 10px; font-size:11px; }
    .sidebar-settings { margin:0 0 0 auto; }
    .main-content { height:auto; min-height:calc(100vh - 54px); overflow:visible; padding:24px 16px 32px; }
    .page-header { margin-bottom:20px; align-items:flex-start; }
    .grid { grid-template-columns:1fr; }
    .profile-list { max-height:230px; }
  }
  @media (max-width:560px) {
    .main-content { padding:20px 12px 28px; }
    .page-header { flex-direction:column; gap:13px; }
    .page-header-actions { width:100%; justify-content:space-between; }
    #page-heading { font-size:23px; }
    .grid, .sub-grid, .form-grid { grid-template-columns:1fr; }
    .provider-row { grid-template-columns:1fr; }
    .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
    .theme-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
    .footer-bar { align-items:stretch; flex-direction:column; }
    .btn-launch { width:100%; }
    .sidebar { gap:7px; }
    .brand-title { font-size:13px; }
    .nav-btn { gap:6px; padding:0 8px; }
    .nav-btn svg { width:14px; height:14px; }
  }


  /* Full theme coverage for the flat workspace (light, dark and textured presets). */
  .app-shell { background:var(--bg-grad, var(--bg)) !important; background-image:var(--bg-pattern, none), var(--bg-grad, var(--bg)) !important; background-size:var(--bg-size, auto); }
  .sidebar, .card, .header-metric, .toggle-row, .usage-panel .usage-stat {
    background:var(--card) !important; color:var(--text) !important; border-color:var(--card-border) !important;
  }
  .main-content { color:var(--text); scrollbar-color:var(--muted) transparent; }
  .brand-title, #page-heading, .card-title, .profile-name, .model-name, .usage-val, .styles-head { color:var(--text) !important; }
  .brand-sub, .sidebar-section-label, .sidebar-foot, .page-eyebrow, #page-description,
  .header-metric small, .profile-sub, .label, .model-tag, .model-note,
  .usage-lbl, .usage-sub, .usage-chart-label { color:var(--muted) !important; }
  .nav-btn { color:var(--muted); }
  .nav-btn:hover, .profile-item:hover, .model-opt:hover { background:var(--surface-hover) !important; color:var(--text) !important; }
  .nav-btn.active, .profile-item.active, .model-opt.selected, .tab-btn.active {
    background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; border-color:var(--card-border) !important;
  }
  .styles-box, .session-box, .usage-stat, .usage-panel, .key-status-box, .toggle-input-row,
  .chip-btn, .tab-bar, .close-btn { background:var(--surface) !important; color:var(--text); border-color:var(--card-border) !important; }
  .input, .search-input, select, textarea, .provider-row input {
    background:var(--card) !important; color:var(--text) !important; border-color:var(--card-border) !important;
  }
  .input::placeholder, .search-input::placeholder, textarea::placeholder { color:var(--muted) !important; opacity:.8; }
  .btn-dark, .btn-launch { background:var(--pill-bg) !important; color:var(--pill-text) !important; }
  .btn-dark:hover, .btn-launch:hover { filter:brightness(.94); }
  .btn-soft, .chip-btn { background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; }
  .btn-danger { background:var(--danger-bg) !important; color:var(--danger-text) !important; }
  .footer-bar, .modal-footer, .usage-chart { border-color:var(--card-border) !important; }
  .usage-chart-bar { background:var(--indigo) !important; }
  .avatar { background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; }
  .switch.on { background:var(--mint) !important; }
  .theme-card { color:var(--text); }
  .info-tip::after { background:var(--text); color:var(--bg); }
  .page-content, .page-header { color:var(--text); }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms !important; animation-iteration-count:1 !important; scroll-behavior:auto !important; } }


  /* Workspace layout: fill the browser work area (not F11 fullscreen) and let the theme show through. */
  html, body { width:100%; min-width:0; height:100%; min-height:100%; margin:0; }
  body { overflow:hidden; }
  .app-shell { width:100vw !important; max-width:none !important; height:100vh !important; min-height:100vh !important;
    grid-template-columns:clamp(205px,17vw,250px) minmax(0,1fr) !important; gap:0 !important;
    background:var(--bg-grad,var(--bg)) !important; background-image:var(--bg-pattern,none),var(--bg-grad,var(--bg)) !important; }
  .sidebar { background:color-mix(in srgb,var(--card) 58%,transparent) !important;
    backdrop-filter:blur(26px) saturate(140%) !important; -webkit-backdrop-filter:blur(26px) saturate(140%) !important;
    border-right:1px solid color-mix(in srgb,var(--card-border) 72%,transparent) !important; }
  .main-content { width:100%; min-width:0; max-width:none !important; padding:clamp(22px,3vw,42px) clamp(20px,3.2vw,52px) 36px !important;
    background:transparent !important; }
  .page-content,.page-header,.dashboard-page,.usage-page,.settings-page,.profiles-page { width:100% !important; max-width:none !important; }
  .card,.settings-card,.styles-box,.session-box,.usage-panel,.usage-stat,.toggle-row,.toggle-input-row,.key-status-box,.header-metric {
    background:color-mix(in srgb,var(--card) 58%,transparent) !important;
    backdrop-filter:blur(24px) saturate(142%) !important; -webkit-backdrop-filter:blur(24px) saturate(142%) !important;
    border-color:color-mix(in srgb,var(--card-border) 76%,transparent) !important;
    box-shadow:0 14px 42px rgba(0,0,0,.09) !important; }
  .input,.search-input,select,textarea,.provider-row input { background:color-mix(in srgb,var(--surface) 72%,transparent) !important;
    backdrop-filter:blur(12px) !important; -webkit-backdrop-filter:blur(12px) !important; }
  .grid { grid-template-columns:minmax(0,1fr) !important; }
  .sub-grid { grid-template-columns:minmax(0,1.4fr) minmax(240px,.8fr) !important; gap:14px !important; }
  .styles-box { padding:16px !important; border-radius:16px !important; }
  .styles-head { font-size:13px !important; font-weight:700 !important; }
  .model-filter-row { display:flex !important; width:max-content; gap:3px !important; padding:4px !important; margin:8px 0 12px !important;
    border-radius:999px !important; background:color-mix(in srgb,var(--surface) 75%,transparent) !important; }
  .model-filter { min-width:58px; padding:7px 13px !important; border:0 !important; border-radius:999px !important;
    font-size:10px !important; font-weight:700 !important; background:transparent !important; }
  .model-filter.active { background:var(--pill-bg) !important; color:var(--pill-text) !important; }
  .model-list { display:grid !important; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:8px !important;
    max-height:320px !important; padding:2px 4px 4px 0 !important; }
  .model-opt { min-height:58px; padding:10px 12px !important; border-radius:13px !important;
    border:1px solid color-mix(in srgb,var(--card-border) 80%,transparent) !important;
    background:color-mix(in srgb,var(--card) 65%,transparent) !important; cursor:grab; }
  .model-opt:hover { background:var(--surface-hover) !important; transform:translateY(-1px); }
  .model-opt.selected { border-color:var(--indigo) !important; background:var(--pill-soft-bg) !important;
    box-shadow:inset 3px 0 0 var(--indigo) !important; }
  .model-left { gap:10px !important; }
  .model-order-num { min-width:16px; font-size:10px !important; opacity:.7; }
  .model-name { font-size:12px !important; font-weight:700 !important; }
  .model-tag { font-size:10px !important; }
  .model-tier { display:inline-flex !important; padding:2px 7px; margin-top:4px; border-radius:999px;
    background:color-mix(in srgb,var(--surface-hover) 82%,transparent); font-size:9px !important; }
  .browser-support-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin-top:9px; }
  .browser-support-option { display:flex; align-items:center; gap:8px; min-width:0; padding:10px 11px; border:1px solid var(--card-border);
    border-radius:11px; background:color-mix(in srgb,var(--card) 62%,transparent); color:var(--text); font-size:11px; cursor:pointer; }
  .browser-support-option input { accent-color:var(--indigo); width:15px; height:15px; flex:0 0 auto; }
  .browser-support-option span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .profiles-page { display:none; flex-direction:column; gap:15px; }
  @media (max-width:820px) { .browser-support-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
  .profiles-page.active { display:flex; }
  #recent-activity-wrap { margin:0 0 14px; min-width:0; }
  .activity-row { display:flex; gap:8px; overflow-x:auto; padding:2px 1px 8px; scrollbar-width:thin; }
  .activity-card { flex:0 0 auto; min-width:max-content; max-width:none; text-align:left; padding:9px 12px; border-radius:11px;
    border:1px solid var(--card-border); background:color-mix(in srgb,var(--card) 54%,transparent); color:var(--text);
    backdrop-filter:blur(18px); cursor:pointer; transition:transform .16s,border-color .16s; white-space:nowrap; }
  .activity-card:hover { transform:translateY(-2px); border-color:var(--indigo); }
  .activity-card span { display:block; color:var(--text); font-size:10.5px; white-space:nowrap; }
  .activity-empty { color:var(--muted); font-size:11px; padding:9px 2px; }
  .activity-modal { display:none; position:fixed; inset:0; z-index:9999; align-items:center; justify-content:center; padding:20px;
    background:rgba(0,0,0,.42); backdrop-filter:blur(12px); }
  .activity-modal.open { display:flex; }
  .activity-dialog { width:min(680px,94vw); max-height:80vh; overflow:auto; padding:22px; border-radius:18px;
    background:var(--card); color:var(--text); border:1px solid var(--card-border); box-shadow:0 24px 90px rgba(0,0,0,.25); }
  .activity-detail-list { font:11px/1.6 ui-monospace,Consolas,monospace; color:var(--muted); white-space:pre-wrap; }
  #secret-accent-modal { display:none; position:fixed; inset:0; z-index:10001; align-items:center; justify-content:center;
    padding:20px; background:rgba(0,0,0,.45); backdrop-filter:blur(12px); }
  #secret-accent-modal.open { display:flex; }
  .secret-dialog { width:min(440px,94vw); padding:20px; border-radius:18px; background:var(--card); color:var(--text);
    border:1px solid var(--card-border); box-shadow:0 24px 90px rgba(0,0,0,.32); }
  .hsv-sv { position:relative; height:170px; border-radius:12px; cursor:crosshair; touch-action:none;
    background:linear-gradient(to top,#000,transparent),linear-gradient(to right,#fff,red); overflow:hidden; }
  .hsv-cursor { position:absolute; width:14px; height:14px; border:2px solid white; border-radius:50%; box-shadow:0 1px 5px #000; transform:translate(-50%,-50%); pointer-events:none; }
  .secret-input-row { display:flex; gap:8px; align-items:center; margin-top:10px; }
  .secret-input-row input { min-width:0; flex:1; }
  .secret-actions { display:flex; justify-content:space-between; gap:8px; margin-top:14px; }
  [data-theme="pitch"] { --bg:oklch(0.105 0 0); --bg-grad:linear-gradient(135deg,oklch(0.105 0 0),oklch(0.14 0 0));
    --bg-pattern:none; --card:oklch(0.17 0 0 / .78); --card-border:oklch(.96 0 0 / .12); --text:oklch(.96 0 0);
    --muted:oklch(.66 0 0); --surface:oklch(.15 0 0); --surface-hover:oklch(.23 0 0);
    --pill-bg:oklch(.96 0 0); --pill-text:oklch(.1 0 0); --pill-soft-bg:oklch(.24 0 0); --pill-soft-text:oklch(.96 0 0);
    --indigo:oklch(.86 0 0); --mint:oklch(.86 0 0); --ui-accent:oklch(.86 0 0); }
  @media (max-width:820px) { body{overflow:auto;} .app-shell{display:block;height:auto;min-height:100vh;} .sidebar{position:sticky;top:0;z-index:30;}
    .main-content{height:auto;min-height:calc(100vh - 55px);overflow:visible;} .sub-grid{grid-template-columns:1fr !important;} }
  @media (max-width:560px) { .main-content{padding:18px 12px 28px !important;} .activity-card{min-width:max-content;} .model-list{grid-template-columns:1fr;} }



  /* TurboSparx Studio redesign — calmer hierarchy, less card clutter, one clear action. */
  :root {
    --ts-radius-xl:22px;
    --ts-radius-lg:16px;
    --ts-radius-md:12px;
    --ts-line:color-mix(in srgb,var(--card-border) 78%,transparent);
    --ts-panel:color-mix(in srgb,var(--card) 76%,transparent);
    --ts-panel-strong:color-mix(in srgb,var(--card) 92%,transparent);
    --ts-shadow:0 18px 55px rgba(0,0,0,.10);
  }
  html,body { height:100%; }
  body { background:var(--bg-grad,var(--bg)) !important; }
  .app-shell {
    grid-template-columns:238px minmax(0,1fr) !important;
    background:transparent !important;
  }
  .sidebar {
    padding:26px 17px 19px !important;
    background:color-mix(in srgb,var(--card) 58%,transparent) !important;
    border-right:1px solid var(--ts-line) !important;
    backdrop-filter:blur(30px) saturate(150%) !important;
    -webkit-backdrop-filter:blur(30px) saturate(150%) !important;
  }
  .sidebar-brand { padding:3px 10px 34px !important; gap:12px !important; }
  .brand-icon { width:39px !important; height:39px !important; border-radius:12px !important; }
  .brand-title { font-size:16px !important; letter-spacing:-.55px !important; }
  .brand-sub { font-size:9px !important; letter-spacing:1.35px !important; }
  .sidebar-section-label { padding:0 12px 11px !important; font-size:9px !important; letter-spacing:1.2px !important; }
  .sidebar-nav { gap:6px !important; }
  .nav-btn {
    min-height:44px !important; padding:0 13px !important; gap:12px !important;
    border-radius:11px !important; font-size:12.5px !important; font-weight:600 !important;
    transition:background .16s ease,color .16s ease,transform .16s ease !important;
  }
  .nav-btn svg { width:17px !important; height:17px !important; }
  .nav-btn:hover { transform:translateX(2px); }
  .nav-btn.active { background:color-mix(in srgb,var(--surface-hover) 88%,var(--indigo)); box-shadow:none !important; }
  .sidebar-status { margin:0 5px 14px !important; padding:13px 10px !important; font-size:10.5px !important; }
  .sidebar-foot { margin:15px 10px 0 !important; }
  .main-content {
    padding:34px clamp(22px,3.6vw,58px) 44px !important;
    scrollbar-width:thin;
  }
  .page-header {
    max-width:1280px !important; min-height:76px !important; margin:0 auto 27px !important;
    padding:0 0 21px !important; border-bottom:1px solid var(--ts-line);
  }
  .page-eyebrow { font-size:9px !important; letter-spacing:1.55px !important; margin-bottom:8px !important; }
  #page-heading { font-size:29px !important; line-height:1.08 !important; letter-spacing:-1.1px !important; }
  #page-description { font-size:12.5px !important; margin-top:8px !important; }
  .header-metric {
    min-width:120px !important; padding:10px 14px !important; border-radius:13px !important;
    background:var(--ts-panel) !important; box-shadow:none !important;
  }
  .page-content,.page-header { max-width:1280px !important; }
  #recent-activity-wrap { margin-bottom:22px !important; }
  #recent-activity-wrap .card-head { margin:0 0 10px !important; padding:0 2px !important; }
  .activity-row { gap:9px !important; padding:1px 1px 9px !important; }
  .activity-card { min-height:55px; padding:10px 14px !important; border-radius:13px !important; box-shadow:none !important; }
  .activity-card span { font-size:11px !important; }
  .grid { grid-template-columns:minmax(0,1fr) !important; gap:16px !important; }
  .grid > .card {
    padding:25px clamp(18px,2.3vw,30px) 20px !important;
    border:1px solid var(--ts-line) !important; border-radius:var(--ts-radius-xl) !important;
    background:var(--ts-panel) !important; box-shadow:var(--ts-shadow) !important;
  }
  .card-head { margin-bottom:21px !important; }
  .card-title { font-size:15px !important; letter-spacing:-.35px !important; }
  .form-grid { grid-template-columns:repeat(3,minmax(0,1fr)) !important; gap:17px 16px !important; }
  .field { gap:8px !important; min-width:0; }
  .label { font-size:10.5px !important; letter-spacing:.1px; }
  .input,.search-input,select,textarea,.provider-row input {
    min-height:42px !important; border-radius:11px !important; padding:10px 12px !important;
    border:1px solid var(--ts-line) !important; box-shadow:none !important;
    transition:border-color .15s ease,background .15s ease,box-shadow .15s ease !important;
  }
  .input:focus,.search-input:focus,select:focus,textarea:focus {
    border-color:var(--indigo) !important; outline:none !important;
    box-shadow:0 0 0 3px color-mix(in srgb,var(--indigo) 16%,transparent) !important;
  }
  .key-status-box { min-height:42px; padding:10px 12px !important; border-radius:11px !important; box-shadow:none !important; }
  .sub-grid {
    grid-template-columns:minmax(0,1.2fr) minmax(260px,.8fr) !important;
    gap:13px !important; margin-top:19px !important;
  }
  .styles-box,.session-box {
    min-width:0; padding:17px !important; border:1px solid var(--ts-line) !important;
    border-radius:var(--ts-radius-lg) !important; background:color-mix(in srgb,var(--surface) 60%,transparent) !important;
    box-shadow:none !important;
  }
  .styles-head { font-size:13px !important; font-weight:720 !important; }
  .dashboard-ai-top { display:flex; align-items:flex-start; justify-content:space-between; gap:12px; }
  .dashboard-ai-provider { margin-top:5px; font-size:12px; color:var(--muted); }
  .status-chip { display:inline-flex; flex:none; padding:5px 9px; border-radius:999px; font-size:9px; font-weight:700; letter-spacing:.2px; }
  .status-chip.status-on { background:color-mix(in srgb,var(--mint) 18%,transparent); color:var(--mint); }
  .status-chip.status-off { background:color-mix(in srgb,var(--muted) 13%,transparent); color:var(--muted); }
  .dashboard-ai-model-label { margin-top:20px; font-size:9px; font-weight:750; letter-spacing:1px; color:var(--muted); }
  .dashboard-ai-model { margin-top:5px; min-height:22px; font-size:13px; font-weight:650; color:var(--text); overflow-wrap:anywhere; }
  .dashboard-ai-models { display:flex; flex-wrap:wrap; gap:6px; margin-top:11px; min-height:24px; }
  .dashboard-ai-chip { display:inline-flex; align-items:center; max-width:100%; padding:4px 9px; border:1px solid var(--ts-line); border-radius:8px; background:color-mix(in srgb,var(--surface) 55%,transparent); color:var(--muted); font-size:10px; font-weight:600; line-height:1.3; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .dashboard-ai-chip.is-first { color:var(--text); border-color:color-mix(in srgb,var(--indigo) 45%,var(--ts-line)); background:color-mix(in srgb,var(--indigo) 10%,var(--surface)); }
  .dashboard-ai-chip.is-more { background:transparent; border-style:dashed; }
  .dashboard-ai-manage { margin-top:15px; padding:0; border:0; background:transparent; color:var(--indigo); font-size:11px; font-weight:700; cursor:pointer; }
  .dashboard-ai-manage span { margin-left:6px; transition:transform .15s; display:inline-block; }
  .dashboard-ai-manage:hover span { transform:translateX(3px); }
  .toggle-row { padding:12px 11px !important; border-radius:11px !important; }
  .footer-bar {
    margin-top:22px !important; padding-top:17px !important;
    border-top:1px solid var(--ts-line) !important;
  }
  .btn-pill,.btn-launch { min-height:40px !important; border-radius:11px !important; padding:10px 15px !important; font-size:11.5px !important; }
  .btn-launch { min-width:178px; box-shadow:0 7px 18px color-mix(in srgb,var(--indigo) 22%,transparent) !important; }
  .btn-launch:hover { transform:translateY(-1px) !important; }


  /* Studio polish: clearer hierarchy, fewer nested boxes, restrained model controls. */
  .page-content { width:100%; }
  .dashboard-page #recent-activity-wrap { padding:0 1px; }
  .dashboard-page .card-head { align-items:center; }
  .dashboard-page .grid > .card { overflow:hidden; }
  .dashboard-page .grid > .card > .card-head { padding-bottom:15px; border-bottom:1px solid var(--ts-line); }
  .dashboard-page .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:18px 20px !important; }
  .dashboard-page .form-grid .field:nth-child(5) { grid-column:1 / 2; }
  .dashboard-page .form-grid .field:nth-child(6) { grid-column:2 / 3; }
  .dashboard-ai-card { position:relative; overflow:hidden; }
  .dashboard-ai-card:after { content:""; position:absolute; width:150px; height:150px; right:-72px; bottom:-90px; border-radius:50%; background:color-mix(in srgb,var(--indigo) 13%,transparent); pointer-events:none; }
  .session-box { gap:12px !important; }
  .field .label { margin-bottom:1px; }
  .info-tip { width:15px !important; height:15px !important; margin-left:3px !important; font-size:9px !important; }
  .settings-card .field { max-width:100%; }
  .settings-card .provider-row { padding:15px; border:1px solid var(--ts-line); border-radius:15px; background:color-mix(in srgb,var(--surface) 50%,transparent); }
  .settings-card .provider-row .field { margin:0; }
  .model-manager-panel { border-radius:15px !important; }
  .model-manager-panel .styles-head { font-size:13px !important; }
  .model-manager-panel .model-note { line-height:1.45; }
  .model-opt { cursor:pointer !important; }
  .model-opt:focus-visible { outline:2px solid var(--indigo); outline-offset:2px; }
  .model-opt .model-order-num:last-child { opacity:.35; }
  .model-list:empty:after { content:"No supported chat models loaded."; padding:14px 4px; color:var(--muted); font-size:11px; }
  .browser-support-grid { gap:8px !important; }
  .browser-support-option { min-height:43px !important; padding:10px 12px !important; }
  .footer-bar { gap:14px !important; }
  .toast { min-width:0; }
  .settings-card .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  .settings-card .model-manager-foot { line-height:1.45; }
  @media (max-width:900px) {
    .dashboard-page .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:620px) {
    .dashboard-page .form-grid,.settings-card .form-grid { grid-template-columns:1fr !important; }
    .dashboard-page .form-grid .field:nth-child(5),.dashboard-page .form-grid .field:nth-child(6) { grid-column:auto; }
    .settings-card .provider-row { padding:12px; }
  }

  /* Settings are grouped into a clean single-provider model workspace. */
  .settings-page { gap:17px !important; }
  .settings-card {
    width:100% !important; padding:clamp(18px,2.4vw,30px) !important;
    border:1px solid var(--ts-line) !important; border-radius:var(--ts-radius-xl) !important;
    background:var(--ts-panel) !important; box-shadow:var(--ts-shadow) !important;
  }
  .modal-head { padding-bottom:12px !important; border-bottom:1px solid var(--ts-line); }
  .modal-head .card-title { font-size:19px !important; }
  .tab-bar { width:max-content; max-width:100%; padding:4px !important; gap:4px !important; border-radius:12px !important; }
  .tab-btn { min-height:36px; padding:8px 14px !important; border-radius:9px !important; font-size:11px !important; }
  #tab-pane-api.active { display:flex; flex-direction:column; gap:19px; }
  #tab-pane-api > .field:first-child { max-width:800px; }
  .provider-row { grid-template-columns:minmax(180px,.85fr) minmax(220px,1fr) auto !important; align-items:end; gap:13px !important; }
  .model-manager-panel {
    display:flex; flex-direction:column; gap:12px; min-width:0;
    padding:18px; border:1px solid var(--ts-line); border-radius:16px;
    background:color-mix(in srgb,var(--surface) 52%,transparent);
  }
  .model-manager-heading { display:flex; align-items:center; justify-content:space-between; gap:16px; }
  .model-search { width:min(260px,42%); min-height:36px !important; }
  .model-manager-controls { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
  .model-filter-row { width:max-content !important; gap:4px !important; padding:4px !important; margin:0 !important; border-radius:10px !important; background:var(--surface) !important; }
  .model-filter { min-width:58px; padding:7px 12px !important; border:0 !important; border-radius:8px !important; background:transparent !important; color:var(--muted) !important; font-size:10px !important; font-weight:700 !important; }
  .model-filter.active { background:var(--pill-bg) !important; color:var(--pill-text) !important; }
  .model-manager-hint,.model-manager-foot { color:var(--muted); font-size:10px; }
  .model-list {
    display:flex !important; flex-direction:column !important; gap:6px !important;
    max-height:300px !important; overflow:auto; padding:1px 3px 1px 0 !important;
  }
  .model-opt {
    min-height:53px !important; padding:9px 12px !important; border-radius:11px !important;
    display:flex; align-items:center; border:1px solid var(--ts-line) !important;
    background:var(--ts-panel-strong) !important; cursor:grab;
  }
  .model-opt:hover { transform:none !important; background:var(--surface-hover) !important; }
  .model-opt.selected { border-color:var(--indigo) !important; box-shadow:inset 3px 0 0 var(--indigo) !important; }
  .model-name { font-size:12px !important; }
  .model-tag { font-size:10px !important; }
  .model-tier { display:inline-flex !important; width:max-content; padding:2px 7px !important; margin-top:4px !important;
    border-radius:999px !important; background:var(--surface-hover) !important; color:var(--muted) !important; font-size:9px !important; }
  .model-empty { padding:15px 3px; }
  .browser-support-option { border-radius:11px !important; }
  .usage-page > .card,.profiles-page > .card { border:1px solid var(--ts-line) !important; border-radius:var(--ts-radius-xl) !important; background:var(--ts-panel) !important; box-shadow:var(--ts-shadow) !important; }
  .usage-stat { border-radius:13px !important; }
  .profile-item { border-radius:11px !important; }
  .activity-card { background:var(--ts-panel) !important; }
  .modal-footer { border-color:var(--ts-line) !important; }

  @media (max-width:1100px) {
    .app-shell { grid-template-columns:215px minmax(0,1fr) !important; }
    .main-content { padding:27px 23px 34px !important; }
    .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:820px) {
    .app-shell { display:block !important; height:auto !important; min-height:100vh !important; overflow:visible !important; }
    .sidebar { position:sticky !important; top:0 !important; height:auto !important; min-height:0 !important; width:100% !important;
      flex-direction:row !important; align-items:center !important; padding:10px 13px !important; gap:10px !important; z-index:50; }
    .sidebar-brand { padding:0 7px 0 0 !important; }
    .sidebar-brand-copy { display:none; }
    .brand-icon { width:32px !important; height:32px !important; }
    .sidebar-section-label,.sidebar-status,.sidebar-foot,.sidebar-spacer { display:none !important; }
    .sidebar-nav { flex-direction:row !important; flex:1; }
    .nav-btn { width:auto !important; min-height:36px !important; padding:0 10px !important; font-size:11px !important; }
    .nav-btn:hover { transform:none; }
    .sidebar-settings { margin:0 0 0 auto !important; }
    .main-content { height:auto !important; min-height:calc(100vh - 54px); overflow:visible !important; padding:24px 16px 32px !important; }
    .page-header { margin-bottom:20px !important; }
    .grid { grid-template-columns:1fr !important; }
    .sub-grid { grid-template-columns:1fr 1fr !important; }
  }
  @media (max-width:620px) {
    .main-content { padding:19px 12px 27px !important; }
    .page-header { flex-direction:column; align-items:flex-start; gap:12px; }
    #page-heading { font-size:25px !important; }
    .form-grid,.sub-grid,.provider-row { grid-template-columns:1fr !important; }
    .model-manager-heading { align-items:stretch; flex-direction:column; }
    .model-search { width:100%; }
    .model-manager-controls { align-items:flex-start; flex-direction:column; }
    .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
    .footer-bar { align-items:stretch; flex-direction:column; }
    .footer-actions { width:100%; }
    .btn-launch { width:100%; }
    .nav-btn { gap:6px !important; padding:0 8px !important; }
    .nav-btn svg { width:14px !important; height:14px !important; }
    .browser-support-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }

  /* ── OPENCODE DARK (default) ────────────────────────────────────── */
  [data-theme="opencode-dark"] {
    --bg: #161616;
    --bg-grad: linear-gradient(160deg, #1c1c1c 0%, #161616 44%, #0f0f0f 100%);
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: #1c1c1c; --card-border: #ffffff14;
    --shadow: 0 24px 60px rgba(0,0,0,.55); --shadow-sm: 0 10px 28px rgba(0,0,0,.40);
    --text: #ededed; --muted: #8a8a8a;
    --surface: #1f1f1f; --surface-hover: #242424;
    --pill-bg: #637ef8; --pill-text: #ffffff;
    --pill-soft-bg: #242424; --pill-soft-text: #ededed;
    --coral: #f17471; --indigo: #637ef8; --mint: #6bd586; --amber: #f2cf76;
    --info: #7698fd; --success: #6bd586; --warning: #f2cf76; --error: #f17471;
    --accent-grad: linear-gradient(135deg, #637ef8, #7698fd);
    --danger-bg: rgba(241,116,113,.14); --danger-text: #f17471;
    --skel-base: #1f1f1f; --skel-hi: #2a2a2a;
    --ts-line: #ffffff14;
    --ts-panel: color-mix(in srgb, #242424 78%, transparent);
    --ts-panel-strong: color-mix(in srgb, #242424 92%, transparent);
    --ts-shadow: 0 22px 60px rgba(0,0,0,.42);
  }
  [data-theme="opencode-dark"] { color-scheme: dark; }
  [data-theme="opencode-dark"] body { background-color:#161616; }
  [data-theme="opencode-dark"] ::selection { background:rgba(99,126,248,.35); color:#ffffff; }
  [data-theme="opencode-dark"] .sidebar {
    background:color-mix(in srgb, #0f0f0f 82%, transparent) !important;
    border-right-color:#ffffff14 !important;
  }
  [data-theme="opencode-dark"] .nav-btn.active { box-shadow:none !important; background:color-mix(in srgb,var(--surface-hover) 88%,var(--indigo)) !important; color:var(--text) !important; }
  [data-theme="opencode-dark"] .activity-modal { background:rgba(0,0,0,.62); }
  [data-theme="opencode-dark"] .ai-launch-backdrop { background:rgba(10,10,10,.66); }
  [data-theme="opencode-dark"] .btn-launch:hover { filter:brightness(1.08); }
  [data-theme="opencode-dark"] .sec-badge { background:#242424; color:#ededed; border:1px solid #ffffff14; }

  /* Profiles workspace: one calm card, accent-tinted rows, inline selected summary. */
  .profiles-card { width:100%; }
  .profile-create-panel {
    display:flex; flex-direction:column; gap:14px; margin:4px 0 16px; padding:16px;
    border:1px solid color-mix(in srgb,#d6a8ff 38%,var(--ts-line)); border-radius:10px;
    background:color-mix(in srgb,#d6a8ff 5%,var(--surface));
  }
  .profile-create-panel[hidden] { display:none !important; }
  .profile-create-head,.profile-create-footer { display:flex; align-items:center; justify-content:space-between; gap:12px; }
  .profile-create-head .card-title { font-size:14px; font-weight:680; }
  .profile-create-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px 16px; }
  .profile-create-grid .field { min-width:0; }
  .required-mark,.optional-mark { margin-left:5px; font-size:9px; font-weight:600; letter-spacing:.15px; color:var(--muted); text-transform:none; }
  .required-mark { color:#d6a8ff; }
  .profile-create-footer { padding-top:11px; border-top:1px solid var(--ts-line); }
  .profile-create-message { min-height:16px; }
  .profile-selected-actions { display:flex; align-items:center; gap:8px; }
  .profile-current-field { display:flex; align-items:center; gap:7px; min-width:0; }
  .profile-current-field .input { min-width:0; flex:1; }
  .profile-current-field #btn-dashboard-manage-profiles { flex:none; }
  #f-profile-name[readonly] { cursor:default; opacity:.88; }
  .profile-list { display:flex !important; flex-direction:column !important; gap:7px !important; max-height:none !important; overflow:visible !important; padding:0 !important; }
  .profile-item {
    --pa-bg:#c9d4f8; --pa-fg:#28345f;
    display:grid !important; grid-template-columns:38px minmax(0,1fr) auto; align-items:center !important;
    gap:12px !important; width:100%; padding:11px 13px !important; margin:0;
    border:1px solid var(--ts-line) !important; border-radius:10px !important;
    background:color-mix(in srgb,var(--surface) 48%,transparent) !important;
    color:var(--text) !important; text-align:left; cursor:pointer;
    transform:none !important; transition:background .15s ease,border-color .15s ease !important;
  }
  .profile-item:hover { background:color-mix(in srgb,var(--pa-bg) 12%,var(--surface-hover)) !important; border-color:color-mix(in srgb,var(--pa-bg) 48%,var(--ts-line)) !important; transform:none !important; }
  .profile-item.active {
    background:color-mix(in srgb,var(--pa-bg) 17%,var(--card)) !important;
    border-color:color-mix(in srgb,var(--pa-bg) 72%,var(--ts-line)) !important;
    box-shadow:none !important;
  }
  .profile-item .avatar {
    display:flex !important; align-items:center; justify-content:center;
    width:38px !important; height:38px !important; border-radius:9px !important;
    background:var(--pa-bg) !important; color:var(--pa-fg) !important;
    font-size:12px !important; font-weight:750 !important; letter-spacing:.2px;
  }
  .profile-item.active .avatar { background:var(--pa-bg) !important; color:var(--pa-fg) !important; }
  .profile-copy { display:flex !important; flex-direction:column !important; align-items:flex-start; gap:2px; min-width:0; text-align:left; }
  .profile-name { display:block; max-width:100%; font-size:13px !important; font-weight:650 !important; line-height:1.3; color:var(--text) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .profile-sub { display:block; max-width:100%; margin:0 !important; font-size:11px !important; line-height:1.35; color:var(--muted) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .profile-side { display:flex; align-items:center; gap:9px; flex-shrink:0; }
  .profile-solved { display:inline-flex; flex-direction:column; align-items:flex-end; line-height:1.15; }
  .profile-solved strong { font-size:13px; font-weight:700; color:var(--text); font-variant-numeric:tabular-nums; }
  .profile-solved small { font-size:8.5px; font-weight:700; letter-spacing:.55px; text-transform:uppercase; color:var(--muted); }
  .profile-active-badge { display:none; align-items:center; padding:3px 8px; border-radius:7px; background:var(--pa-bg); color:var(--pa-fg); font-size:9px; font-weight:750; letter-spacing:.25px; }
  .profile-item.active .profile-active-badge { display:inline-flex; }
  .profile-selected-strip {
    --pa-bg:#c9d4f8; --pa-fg:#28345f;
    display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap;
    margin-top:16px; padding:12px 14px; border:1px solid color-mix(in srgb,var(--pa-bg) 42%,var(--ts-line));
    border-radius:10px; background:color-mix(in srgb,var(--pa-bg) 10%,var(--surface));
  }
  .profile-selected-main { display:flex; align-items:center; gap:12px; min-width:0; }
  .profile-selected-avatar {
    display:flex; align-items:center; justify-content:center; flex:0 0 38px; width:38px; height:38px;
    border-radius:9px; background:var(--pa-bg); color:var(--pa-fg); font-size:12px; font-weight:750; letter-spacing:.2px;
  }
  .profile-selected-copy { min-width:0; }
  .profile-selected-title { font-size:13px; font-weight:680; color:var(--text); line-height:1.3; }
  .profile-selected-meta { margin-top:2px; font-size:11px; color:var(--muted); line-height:1.35; overflow-wrap:anywhere; }

  /* Clean model manager: compact, aligned rows with clear badges and drag ordering. */
  .model-manager-panel { gap:14px !important; }
  .model-manager-heading { align-items:flex-start !important; }
  .model-manager-controls { min-height:34px; }
  .model-manager-hint { font-size:10px; color:var(--muted); white-space:nowrap; }
  .model-list { display:flex !important; flex-direction:column !important; grid-template-columns:none !important; gap:6px !important; max-height:360px !important; overflow-y:auto !important; padding:1px 4px 1px 0 !important; }
  .model-opt, .model-manager-panel .model-opt {
    display:flex !important; align-items:center !important; justify-content:flex-start !important;
    gap:11px !important; width:100%; min-height:50px !important; padding:9px 12px !important;
    border:1px solid var(--ts-line) !important; border-radius:10px !important;
    background:color-mix(in srgb,var(--card) 72%,transparent) !important;
    color:var(--text) !important; cursor:pointer; transform:none !important; text-align:left;
    transition:background .15s ease,border-color .15s ease !important;
  }
  .model-opt:hover { background:var(--surface-hover) !important; border-color:color-mix(in srgb,var(--indigo) 28%,var(--ts-line)) !important; transform:none !important; }
  .model-opt.selected {
    background:color-mix(in srgb,var(--indigo) 10%,var(--card)) !important;
    border-color:color-mix(in srgb,var(--indigo) 62%,var(--ts-line)) !important;
    box-shadow:none !important;
  }
  .model-opt .model-order-num {
    display:inline-flex !important; align-items:center; justify-content:center; flex:0 0 26px !important;
    width:26px; height:26px; min-width:26px !important; margin:0 !important; border-radius:7px;
    background:var(--surface); color:var(--muted); opacity:1 !important;
    font:700 10px/1 ui-monospace,SFMono-Regular,Consolas,monospace !important;
  }
  .model-opt.selected .model-order-num { background:color-mix(in srgb,var(--indigo) 16%,var(--surface)); color:var(--text); }
  .model-opt .model-copy { display:flex; flex-direction:column; align-items:flex-start; gap:4px; flex:1; min-width:0; }
  .model-opt .model-name { display:block; max-width:100%; margin:0 !important; font-size:12.5px !important; font-weight:650 !important; line-height:1.25; color:var(--text) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .model-meta { display:flex; align-items:center; gap:5px; flex-wrap:wrap; }
  .model-opt .model-tag { display:inline-flex; align-items:center; padding:2px 7px; border-radius:6px; background:var(--surface); color:var(--muted) !important; font-size:9px !important; font-weight:650; line-height:1.35; }
  .model-opt .model-tag.tag-vision { color:color-mix(in srgb,var(--mint) 80%,var(--text)) !important; background:color-mix(in srgb,var(--mint) 12%,var(--surface)); }
  .model-opt .model-tier { display:inline-flex !important; align-items:center; width:auto !important; margin:0 !important; padding:2px 7px !important; border-radius:6px !important; font-size:9px !important; font-weight:700 !important; line-height:1.35 !important; }
  .model-opt .model-tier.tier-free { color:#6bd586 !important; background:rgba(107,213,134,.13) !important; }
  .model-opt .model-tier.tier-paid { color:#f2cf76 !important; background:rgba(242,207,118,.13) !important; }
  .model-selected-badge { display:none; align-items:center; padding:3px 8px; border-radius:6px; background:color-mix(in srgb,var(--indigo) 17%,transparent); color:var(--indigo); font-size:9px; font-weight:700; letter-spacing:.25px; white-space:nowrap; }
  .model-opt.selected .model-selected-badge { display:inline-flex; }
  .model-note.model-empty { display:flex !important; align-items:center; justify-content:center; width:100%; min-height:78px; padding:16px !important; border:1px dashed var(--ts-line); border-radius:10px; background:color-mix(in srgb,var(--surface) 35%,transparent); text-align:center; line-height:1.5; }

  @media (max-width:560px) {
    .profile-item { grid-template-columns:36px minmax(0,1fr); }
    .profile-side { display:none; }
    .profile-create-grid { grid-template-columns:1fr; }
    .profile-create-head,.profile-create-footer { align-items:flex-start; }
    .profile-selected-actions { width:100%; justify-content:flex-end; }
    .profile-selected-strip { align-items:flex-start; }
    .profile-current-field { align-items:stretch; }
    .profile-current-field #btn-dashboard-manage-profiles { padding-left:9px !important; padding-right:9px !important; }
    .model-selected-badge { display:none !important; }
  }

  /* Squarer corner system and calm sidebar active state. */
  :root { --ts-radius-xl:14px; --ts-radius-lg:10px; --ts-radius-md:8px; }
  .nav-btn.active { box-shadow:none !important; }
  .nav-btn { border-radius:8px !important; border-color:transparent !important; }
  .nav-btn.active { border-color:transparent !important; outline:none !important; }
  .sidebar { box-shadow:none !important; }
  .modal-head .card-title { letter-spacing:-.35px !important; }
  .settings-card .provider-row, .model-manager-panel, .styles-box, .session-box, .usage-panel, .toggle-input-row, .key-status-box { border-radius:10px !important; }
  .input, .search-input, select, textarea, .provider-row input, .btn-pill, .btn-launch, .chip-btn, .close-btn, .browser-support-option, .tab-bar, .model-filter-row, .header-metric, .toggle-row, .activity-card, .usage-stat, .dashboard-ai-chip { border-radius:8px !important; }
  .tab-btn, .model-filter { border-radius:6px !important; }
  .status-chip, .sec-badge { border-radius:6px !important; }
  .model-opt { cursor:pointer !important; }

  /* Downloaded Lucide SVGs are served locally and tinted per function, not one global accent. */
  .icon-mask {
    display:inline-block; flex:none; width:15px; height:15px;
    background-color:var(--icon-color,#9caaff);
    -webkit-mask-image:var(--icon-mask); mask-image:var(--icon-mask);
    -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat;
    -webkit-mask-position:center; mask-position:center;
    -webkit-mask-size:contain; mask-size:contain;
  }
  .icon-dashboard { --icon-mask:url('/icons/layout-dashboard.svg'); --icon-color:#a6b4ff; }
  .icon-profiles { --icon-mask:url('/icons/users-round.svg'); --icon-color:#d6a8ff; }
  .icon-usage { --icon-mask:url('/icons/chart-no-axes-column-increasing.svg'); --icon-color:#83d6b0; }
  .icon-settings { --icon-mask:url('/icons/settings-2.svg'); --icon-color:#f0c77b; }
  .icon-brand { --icon-mask:url('/icons/sparkles.svg'); --icon-color:#c5a6ff; }
  .icon-activity { --icon-mask:url('/icons/layers-2.svg'); --icon-color:#83d6d1; }
  .icon-signin { --icon-mask:url('/icons/shield-check.svg'); --icon-color:#86c9ed; }
  .icon-ai { --icon-mask:url('/icons/wand-sparkles.svg'); --icon-color:#d4a0ff; }
  .icon-session { --icon-mask:url('/icons/timer.svg'); --icon-color:#8ec9ff; }
  .icon-profile-title { --icon-mask:url('/icons/users-round.svg'); --icon-color:#d6a8ff; }
  .icon-new-profile { --icon-mask:url('/icons/folder-plus.svg'); --icon-color:#87d9bc; }
  .icon-edit-profile { --icon-mask:url('/icons/external-link.svg'); --icon-color:#83c9e8; }
  .icon-usage-title { --icon-mask:url('/icons/chart-no-axes-column-increasing.svg'); --icon-color:#83d6b0; }
  .icon-models { --icon-mask:url('/icons/bot.svg'); --icon-color:#a6b4ff; }
  .icon-key { --icon-mask:url('/icons/key-round.svg'); --icon-color:#d4a0ff; }
  .icon-launch { --icon-mask:url('/icons/play.svg'); --icon-color:#a4f0bf; }
  .icon-bookwork { --icon-mask:url('/icons/book-open-check.svg'); --icon-color:#f0c77b; }
  .icon-search { --icon-mask:url('/icons/search.svg'); --icon-color:#93a6ff; }
  .icon-confirm { --icon-mask:url('/icons/circle-check.svg'); --icon-color:#83d6b0; }
  .icon-warning { --icon-mask:url('/icons/triangle.svg'); --icon-color:#f0c77b; }
  .nav-btn { --nav-accent:#a6b4ff; }
  .nav-dashboard { --nav-accent:#a6b4ff; }
  .nav-profiles { --nav-accent:#d6a8ff; }
  .nav-usage { --nav-accent:#83d6b0; }
  .nav-settings { --nav-accent:#f0c77b; }
  .nav-btn.active { background:color-mix(in srgb,var(--nav-accent) 15%,var(--surface)) !important; color:var(--text) !important; }
  .nav-btn:hover { background:color-mix(in srgb,var(--nav-accent) 8%,var(--surface-hover)) !important; }
  .nav-btn .nav-icon { width:17px !important; height:17px !important; opacity:.9; }
  .nav-btn.active .nav-icon { opacity:1; }
  .brand-icon { display:block; object-fit:contain; width:36px !important; height:36px !important; border-radius:8px !important; background:transparent; }
  .brand-icon.icon-mask { background-color:var(--icon-color,#c5a6ff); }
  .section-icon { width:15px; height:15px; margin-right:7px; vertical-align:-2px; }
  .button-icon { width:14px; height:14px; margin-right:7px; }
  .card-title { display:flex; align-items:center; }
  .styles-head { display:flex; align-items:center; }
  .toggle-title { display:flex; align-items:center; font-size:12.5px; font-weight:600; }
  .search-wrap:before {
    content:""; position:absolute; z-index:1; left:13px; top:50%; transform:translateY(-50%);
    width:14px; height:14px; background:#93a6ff; pointer-events:none;
    -webkit-mask:url('/icons/search.svg') center/contain no-repeat; mask:url('/icons/search.svg') center/contain no-repeat;
  }
  .search-wrap .search-input { padding-left:36px !important; }
  .status-chip.status-on:before {
    content:""; width:12px; height:12px; margin-right:5px; background:#83d6b0;
    -webkit-mask:url('/icons/circle-check.svg') center/contain no-repeat; mask:url('/icons/circle-check.svg') center/contain no-repeat;
  }
  #btn-new-profile-page, #btn-open-dashboard-profile, .btn-launch { display:inline-flex !important; align-items:center; justify-content:center; }
  .launch-arrow { margin-left:2px; }

  .input-wrap.has-actions > .input { padding-right:118px !important; }
  .input-wrap.has-actions > #f-password { padding-right:70px !important; }
  .input-wrap.has-actions { position:relative; display:flex; align-items:center; width:100%; }
  .input-actions {
    position:absolute; right:6px; top:50%; transform:translateY(-50%);
    display:flex; align-items:center; gap:2px; padding:2px; border-radius:7px;
    background:color-mix(in srgb,var(--surface) 92%,transparent); border:1px solid var(--ts-line);
  }
  .input-action-btn {
    border:0; background:transparent; color:var(--muted); font-size:10.5px; font-weight:650;
    padding:5px 8px; border-radius:5px; cursor:pointer; line-height:1.2; white-space:nowrap;
  }
  .input-action-btn:hover { background:var(--surface-hover); color:var(--text); }
  .input-action-btn.input-action-danger:hover { color:var(--danger-text,#f17471); }
  .input-action-divider { width:1px; height:14px; background:var(--ts-line); }
  .btn-pill:disabled, .btn-launch:disabled { opacity:.46 !important; cursor:not-allowed !important; filter:saturate(.55); box-shadow:none !important; transform:none !important; }
  @media (max-width:820px) {
    .sidebar { border-right:0 !important; border-bottom:1px solid var(--ts-line) !important; }
  }

  /* Buttons: consistent alignment, readable labels and clearly disabled states. */
  .btn-pill, .btn-launch, .btn-soft, .btn-dark, .btn-danger {
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    gap:7px !important; line-height:1.15 !important; white-space:nowrap; text-align:center;
    vertical-align:middle;
  }
  .btn-pill .button-icon, .btn-launch .button-icon { margin-right:0 !important; }
  .btn-pill { min-height:42px !important; }
  .btn-dark, .btn-launch { border:1px solid transparent !important; }
  .btn-soft { border:1px solid var(--ts-line, var(--card-border)) !important; }
  .btn-danger { border:1px solid color-mix(in srgb,var(--danger-text, #f17471) 30%,var(--ts-line, transparent)) !important; }
  .btn-pill:disabled, .btn-launch:disabled, .btn-pill[disabled], .btn-launch[disabled] {
    opacity:.4 !important; cursor:not-allowed !important; filter:grayscale(.55) saturate(.35) !important;
    box-shadow:none !important; transform:none !important; pointer-events:none;
  }
  .btn-pill:not(:disabled):hover, .btn-launch:not(:disabled):hover { transform:translateY(-1px); }
  .footer-actions { align-items:center !important; gap:10px !important; flex-wrap:wrap; }
  .profile-create-footer { align-items:center !important; gap:12px !important; }
  .profile-selected-actions { align-items:center !important; gap:9px !important; }
  .btn-launch .launch-arrow { margin-left:1px; }

  /* Inline form validation. */
  .input.invalid, select.invalid, textarea.invalid {
    border-color:var(--error, #f17471) !important;
    box-shadow:0 0 0 3px color-mix(in srgb,var(--error, #f17471) 14%,transparent) !important;
  }
  .field-error { min-height:13px; margin-top:-2px; font-size:10px; line-height:1.3; color:var(--error, #f17471); }
  .validation-hint { flex:1 1 180px; min-width:0; font-size:11px; line-height:1.4; color:var(--muted); text-align:right; }
  .validation-hint.is-error { color:var(--error, #f17471); }
  .validation-hint.is-ready { color:var(--success, #6bd586); }

  /* Active profile lives in its own section, separate from the switchable list. */
  .profile-active-card {
    margin:2px 0 18px; padding:14px;
    border:1px solid color-mix(in srgb,var(--indigo) 32%,var(--ts-line));
    border-radius:14px; background:color-mix(in srgb,var(--indigo) 6%,var(--surface));
  }
  .profile-active-head { display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:10px; }
  .profile-active-kicker { display:inline-flex; align-items:center; gap:6px; font-size:9.5px; font-weight:750; letter-spacing:1px; text-transform:uppercase; color:var(--muted); }
  .profile-active-kicker .icon-mask { width:13px; height:13px; --icon-color:var(--indigo); }
  .profile-active-card .profile-selected-strip { margin-top:0 !important; border-color:var(--ts-line); background:color-mix(in srgb,var(--surface) 62%,transparent); }
  .profile-active-card.is-empty .profile-selected-strip { border-style:dashed; }
  .profile-selected-avatar .icon-mask { width:17px; height:17px; --icon-color:var(--muted); }
  .profile-list-head { display:flex; align-items:center; justify-content:space-between; gap:10px; margin:2px 2px 9px; font-size:10px; font-weight:750; letter-spacing:.7px; text-transform:uppercase; color:var(--muted); }
  .profile-current-avatar {
    display:inline-flex; align-items:center; justify-content:center; flex:0 0 38px; width:38px; height:38px;
    border-radius:9px; background:var(--surface); color:var(--muted); font-size:11px; font-weight:750; letter-spacing:.2px;
    border:1px solid var(--ts-line);
  }
  .profile-current-avatar .icon-mask { width:17px; height:17px; --icon-color:var(--muted); }
  .profile-current-avatar.has-initials { background:var(--pa-bg); color:var(--pa-fg); border-color:transparent; }
  .profile-current-avatar.has-initials .icon-mask { display:none; }
  .dashboard-page .profile-current-field .input { min-width:0; }
  .profile-list .profile-item .profile-active-badge { display:inline-flex; background:var(--pill-soft-bg,var(--surface)); color:var(--muted); }

    /* =====================================================================
     TURBOSPARX X3 CARBON - calm workspace theme
     Near-black surfaces, fine borders, sharp corners and quiet typography.
     ===================================================================== */
  :root {
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI Variable", "Segoe UI", system-ui, sans-serif;
    --mono: "Cascadia Mono", "SF Mono", "Consolas", ui-monospace, monospace;
    --x3-bg: #070708;
    --x3-surface: #0b0b0d;
    --x3-elevated: #101013;
    --x3-hover: #141418;
    --x3-border: #1e1e22;
    --x3-border-soft: #18181c;
    --x3-border-strong: #2e2e34;
    --x3-text: #f4f4f5;
    --x3-secondary: #a1a1aa;
    --x3-muted: #71717a;
    --x3-green: #4ade80;
    --x3-cyan: #22d3ee;
    --x3-blue: #60a5fa;
    --x3-red: #f87171;
  }
  html[data-theme] {
    --bg:#070708 !important; --bg-grad:none !important; --bg-pattern:none !important; --bg-size:auto !important; --bg-anim:none !important;
    --surface:#0e0e11 !important; --surface-hover:#141418 !important; --card:#0b0b0d !important; --card-border:#1e1e22 !important;
    --shadow:none !important; --shadow-sm:none !important;
    --text:#f4f4f5 !important; --muted:#a1a1aa !important;
    --pill-bg:#fafafa !important; --pill-text:#09090b !important;
    --pill-soft-bg:#101013 !important; --pill-soft-text:#f4f4f5 !important;
    --coral:#f87171 !important; --indigo:#60a5fa !important; --mint:#4ade80 !important; --amber:#22d3ee !important;
    --info:#60a5fa !important; --success:#4ade80 !important; --warning:#22d3ee !important; --error:#f87171 !important;
    --accent-grad:linear-gradient(135deg,#22d3ee,#60a5fa) !important;
    --danger-bg:rgba(248,113,113,.07) !important; --danger-text:#f87171 !important;
    --skel-base:#101013 !important; --skel-hi:#18181d !important;
    --ts-line:#1e1e22 !important; --ts-panel:#0b0b0d !important; --ts-panel-strong:#101013 !important;
    --ts-shadow:none !important; --ts-radius-xl:0px !important; --ts-radius-lg:0px !important; --ts-radius-md:0px !important;
    --ui-accent:#22d3ee !important;
    color-scheme: dark !important;
  }
  html[data-theme], html[data-theme] body {
    background:#070708 !important; color:#f4f4f5 !important;
    font-family:var(--sans) !important; -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale;
  }
  html[data-theme] body {
    background-image:radial-gradient(1000px 420px at 72% -12%, rgba(96,165,250,.055), transparent 72%) !important;
    background-repeat:no-repeat !important;
  }
  html[data-theme] ::selection { background:rgba(34,211,238,.28) !important; color:#ffffff !important; }
  html[data-theme] #bg-ascii-canvas { opacity:0 !important; }
  html[data-theme] [hidden], html[data-theme] .btn-pill[hidden], html[data-theme] .btn-launch[hidden], html[data-theme] .setup-link[hidden] { display:none !important; }
  html[data-theme] .info-tip { display:none !important; }
  html[data-theme] .icon-mask { width:16px; height:16px; }

  /* Shell + sidebar */
  html[data-theme] .app-shell {
    grid-template-columns:220px minmax(0,1fr) !important;
    background:transparent !important; background-image:none !important;
  }
  html[data-theme] .sidebar {
    background:#09090b !important; border-right:1px solid #1a1a1e !important;
    border-bottom:0 !important; box-shadow:none !important;
    backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    padding:22px 14px 18px !important; gap:0 !important;
  }
  html[data-theme] .sidebar-brand { padding:2px 10px 28px !important; gap:11px !important; align-items:center !important; }
  html[data-theme] .brand-icon { width:30px !important; height:30px !important; border-radius:4px !important; background:transparent !important; }
  html[data-theme] .brand-title { font-family:var(--sans) !important; font-size:15px !important; font-weight:600 !important; letter-spacing:-.02em !important; color:#f4f4f5 !important; }
  html[data-theme] .brand-sub { font-family:var(--sans) !important; font-size:11px !important; font-weight:400 !important; letter-spacing:0 !important; color:#71717a !important; margin-top:2px !important; }
  html[data-theme] .sidebar-nav { gap:2px !important; }
  html[data-theme] .nav-btn {
    min-height:38px !important; padding:0 12px !important; gap:11px !important;
    background:transparent !important; border:1px solid transparent !important; border-radius:0 !important;
    color:#a1a1aa !important; font-family:var(--sans) !important; font-size:13px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important; box-shadow:none !important; transform:none !important;
  }
  html[data-theme] .nav-btn:hover { background:#101013 !important; color:#f4f4f5 !important; transform:none !important; border-color:transparent !important; }
  html[data-theme] .nav-btn.active {
    background:#101013 !important; color:#f4f4f5 !important; border-color:#1e1e22 !important;
    box-shadow:inset 2px 0 0 #22d3ee !important;
  }
  html[data-theme] .nav-btn .nav-icon { width:16px !important; height:16px !important; opacity:1 !important; }
  html[data-theme] .nav-dashboard { --nav-accent:#60a5fa; }
  html[data-theme] .nav-profiles { --nav-accent:#22d3ee; }
  html[data-theme] .nav-usage { --nav-accent:#4ade80; }
  html[data-theme] .nav-settings { --nav-accent:#a1a1aa; }
  html[data-theme] .sidebar-status {
    margin:0 0 8px !important; padding:8px 12px !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important;
    color:#71717a !important; display:flex !important; align-items:center !important; gap:8px !important;
  }
  html[data-theme] .sidebar-status .dot { width:6px !important; height:6px !important; flex:0 0 6px !important; background:#4ade80 !important; }
  html[data-theme] .sidebar-foot { display:none !important; }
  html[data-theme] .sidebar-settings { margin-top:0 !important; }

  /* Main + page header */
  html[data-theme] .main-content {
    padding:34px clamp(24px,3vw,44px) 44px !important; background:transparent !important;
    scrollbar-color:#2e2e34 transparent !important;
  }
  html[data-theme] .page-content, html[data-theme] .page-header { max-width:1180px !important; }
  html[data-theme] .page-header {
    max-width:1180px !important; margin:0 auto 24px !important; padding:0 0 18px !important; min-height:0 !important;
    border-bottom:1px solid #1e1e22 !important; align-items:flex-end !important; gap:20px !important;
  }
  html[data-theme] .page-eyebrow { display:none !important; }
  html[data-theme] #page-heading {
    font-family:var(--sans) !important; font-size:clamp(28px,3vw,34px) !important; font-weight:600 !important;
    line-height:1.1 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important;
  }
  html[data-theme] #page-description { font-size:13.5px !important; line-height:1.55 !important; color:#a1a1aa !important; margin-top:7px !important; max-width:68ch; }
  html[data-theme] .page-header-actions { flex:none; }
  html[data-theme] .header-metric {
    min-width:0 !important; padding:0 !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; box-shadow:none !important; backdrop-filter:none !important;
    display:flex !important; align-items:center !important; gap:8px !important; white-space:nowrap;
  }
  html[data-theme] .header-metric .dot { width:6px !important; height:6px !important; background:#4ade80 !important; flex:0 0 6px !important; }
  html[data-theme] .header-metric strong { display:inline !important; font-family:var(--mono) !important; font-size:12px !important; font-weight:500 !important; color:#f4f4f5 !important; letter-spacing:0 !important; }
  html[data-theme] .header-metric small { display:inline !important; margin:0 !important; font-family:var(--sans) !important; font-size:11.5px !important; font-weight:400 !important; letter-spacing:0 !important; color:#71717a !important; }

  /* Cards */
  html[data-theme] .card, html[data-theme] .grid > .card, html[data-theme] .settings-card,
  html[data-theme] .usage-page > .card, html[data-theme] .profiles-page > .card {
    background:#0b0b0d !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    padding:24px !important;
  }
  html[data-theme] .card-head {
    padding:0 0 16px !important; margin:0 0 20px !important; border-bottom:1px solid #1a1a1e !important;
    align-items:flex-start !important; gap:14px !important;
  }
  html[data-theme] .card-title, html[data-theme] .styles-head {
    font-family:var(--sans) !important; font-size:16px !important; font-weight:600 !important;
    letter-spacing:-.015em !important; color:#f4f4f5 !important; gap:8px !important; display:flex !important; align-items:center !important;
  }
  html[data-theme] .styles-head { font-size:13.5px !important; }
  html[data-theme] .card-sub { font-size:12.5px !important; line-height:1.5 !important; color:#71717a !important; margin-top:4px !important; }
  html[data-theme] .model-note { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#71717a !important; letter-spacing:0 !important; text-transform:none !important; }
  html[data-theme] .section-icon { width:15px !important; height:15px !important; margin-right:0 !important; }
  html[data-theme] .icon-dashboard, html[data-theme] .nav-dashboard .nav-icon { --icon-color:#60a5fa !important; }
  html[data-theme] .icon-profiles, html[data-theme] .nav-profiles .nav-icon, html[data-theme] .icon-profile-title { --icon-color:#22d3ee !important; }
  html[data-theme] .icon-usage, html[data-theme] .nav-usage .nav-icon { --icon-color:#4ade80 !important; }
  html[data-theme] .icon-settings, html[data-theme] .nav-settings .nav-icon { --icon-color:#a1a1aa !important; }
  html[data-theme] .icon-brand { --icon-color:#f4f4f5 !important; }
  html[data-theme] .icon-launch { --icon-color:#09090b !important; }
  html[data-theme] .icon-new-profile { --icon-color:#09090b !important; }

  /* Form fields */
  html[data-theme] .label, html[data-theme] .field .label, html[data-theme] .field > label.label {
    font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important;
    display:flex !important; align-items:center !important; gap:8px !important; line-height:1.3 !important;
  }
  html[data-theme] .field { gap:8px !important; }
  html[data-theme] .input, html[data-theme] .search-input, html[data-theme] select, html[data-theme] textarea, html[data-theme] .provider-row input {
    background:#0e0e11 !important; color:#f4f4f5 !important; border:1px solid #26262c !important; border-radius:0 !important;
    min-height:42px !important; padding:10px 12px !important; font-family:var(--sans) !important; font-size:13px !important;
    box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important; outline:none !important;
    transition:border-color .15s ease, box-shadow .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .input:hover, html[data-theme] .search-input:hover, html[data-theme] select:hover, html[data-theme] textarea:hover { border-color:#34343c !important; }
  html[data-theme] input[type="number"] { font-family:var(--mono) !important; }
  html[data-theme] .input:focus, html[data-theme] .search-input:focus, html[data-theme] select:focus, html[data-theme] textarea:focus {
    border-color:#60a5fa !important; outline:none !important; box-shadow:0 0 0 3px rgba(96,165,250,.16) !important; background:#101013 !important;
  }
  html[data-theme] .input::placeholder, html[data-theme] .search-input::placeholder, html[data-theme] textarea::placeholder { color:#5b5b66 !important; opacity:1 !important; }
  html[data-theme] .search-wrap { position:relative; margin-bottom:10px !important; }
  html[data-theme] .search-wrap .search-input { padding-left:36px !important; }
  html[data-theme] .model-search { padding-left:12px !important; min-height:34px !important; height:34px !important; width:210px; font-size:12.5px !important; }
  html[data-theme] input[type="search"]::-webkit-search-cancel-button { -webkit-appearance:none; }
  html[data-theme] input[type="checkbox"], html[data-theme] input[type="radio"] { accent-color:#22d3ee !important; width:16px; height:16px; }
  html[data-theme] input[type="range"] { accent-color:#22d3ee !important; }
  html[data-theme] .browser-support-option input { accent-color:#4ade80 !important; }
  html[data-theme] .input.invalid, html[data-theme] select.invalid, html[data-theme] textarea.invalid {
    border-color:#f87171 !important; box-shadow:0 0 0 3px rgba(248,113,113,.12) !important;
  }
  html[data-theme] .field-error { font-family:var(--sans) !important; font-size:12px !important; color:#f87171 !important; letter-spacing:0 !important; line-height:1.4; }
  html[data-theme] .field-error:empty { display:none !important; }
  html[data-theme] .input-wrap { position:relative; }
  html[data-theme] .input-wrap.has-actions .input { padding-right:132px !important; }
  html[data-theme] .input-actions {
    position:absolute !important; top:50% !important; right:5px !important; transform:translateY(-50%) !important;
    display:flex !important; align-items:center !important; gap:4px !important; background:transparent !important;
    border:0 !important; border-radius:0 !important; padding:0 !important;
  }
  html[data-theme] .input-action-btn {
    min-height:30px !important; padding:0 10px !important; border:1px solid #2e2e34 !important; background:#17171b !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#d4d4d8 !important; border-radius:0 !important;
  }
  html[data-theme] .input-action-btn:hover { background:#1e1e24 !important; border-color:#3f3f48 !important; color:#f4f4f5 !important; }
  html[data-theme] .input-action-danger { color:#f87171 !important; }
  html[data-theme] .input-action-danger:hover { color:#fca5a5 !important; border-color:rgba(248,113,113,.5) !important; }
  html[data-theme] .input-action-divider { display:none !important; }
  html[data-theme] .search-wrap:before { left:13px !important; background:#71717a !important; }
  html[data-theme] .hint-small { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#71717a !important; letter-spacing:0 !important; }
  html[data-theme] .validation-hint { font-family:var(--sans) !important; font-size:12px !important; letter-spacing:0 !important; color:#71717a !important; }
  html[data-theme] .validation-hint.is-error { color:#f87171 !important; }
  html[data-theme] .validation-hint.is-ready { color:#4ade80 !important; }

  /* Buttons */
  html[data-theme] .btn-pill, html[data-theme] .btn-launch {
    min-height:38px !important; padding:9px 16px !important; border-radius:0 !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    display:inline-flex !important; align-items:center !important; justify-content:center !important; gap:8px !important;
    box-shadow:none !important; filter:none !important; transform:none !important; white-space:nowrap; line-height:1.15 !important;
    transition:background-color .15s ease, border-color .15s ease, color .15s ease !important;
  }
  html[data-theme] .btn-launch { min-width:168px !important; min-height:42px !important; }
  html[data-theme] .btn-pill .button-icon, html[data-theme] .btn-launch .button-icon { margin-right:0 !important; width:14px !important; height:14px !important; }
  html[data-theme] .btn-dark, html[data-theme] .btn-launch { background:#fafafa !important; color:#09090b !important; border:1px solid #fafafa !important; font-weight:600 !important; }
  html[data-theme] .btn-dark:hover, html[data-theme] .btn-launch:hover { background:#e4e4e7 !important; border-color:#e4e4e7 !important; color:#09090b !important; filter:none !important; transform:none !important; }
  html[data-theme] .btn-dark .icon-mask, html[data-theme] .btn-launch .icon-mask { --icon-color:#09090b !important; }
  html[data-theme] .btn-soft { background:#101013 !important; color:#f4f4f5 !important; border:1px solid #2e2e34 !important; }
  html[data-theme] .btn-soft:hover { background:#17171c !important; border-color:#43434d !important; color:#f4f4f5 !important; }
  html[data-theme] .btn-soft .icon-mask { --icon-color:#22d3ee !important; }
  html[data-theme] .btn-danger { background:rgba(248,113,113,.05) !important; color:#f87171 !important; border:1px solid rgba(248,113,113,.32) !important; }
  html[data-theme] .btn-danger:hover { background:rgba(248,113,113,.11) !important; border-color:rgba(248,113,113,.6) !important; color:#fca5a5 !important; }
  html[data-theme] .btn-pill:disabled, html[data-theme] .btn-launch:disabled, html[data-theme] .btn-pill[disabled], html[data-theme] .btn-launch[disabled] {
    background:#0e0e11 !important; border-color:#1f1f24 !important; color:#5f5f69 !important;
    opacity:1 !important; filter:none !important; box-shadow:none !important; cursor:not-allowed !important; pointer-events:auto !important;
  }
  html[data-theme] .btn-pill:disabled .icon-mask, html[data-theme] .btn-launch:disabled .icon-mask { --icon-color:#5f5f69 !important; }
  html[data-theme] .btn-pill:focus-visible, html[data-theme] .btn-launch:focus-visible, html[data-theme] .nav-btn:focus-visible,
  html[data-theme] .profile-item:focus-visible, html[data-theme] .tab-btn:focus-visible, html[data-theme] .model-opt:focus-visible,
  html[data-theme] .activity-card:focus-visible, html[data-theme] .chip-btn:focus-visible, html[data-theme] .close-btn:focus-visible,
  html[data-theme] .setup-layout-btn:focus-visible, html[data-theme] .setup-provider-btn:focus-visible {
    outline:2px solid #22d3ee !important; outline-offset:2px !important;
  }
  html[data-theme] .chip-btn {
    min-height:28px !important; padding:4px 10px !important; border-radius:0 !important;
    background:#0e0e11 !important; color:#a1a1aa !important; border:1px solid #26262c !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
  }
  html[data-theme] .chip-btn:hover { background:#17171c !important; border-color:#34343c !important; color:#f4f4f5 !important; }
  html[data-theme] .toast { font-family:var(--sans) !important; font-size:12px !important; color:#4ade80 !important; }
  html[data-theme] .toast.err { color:#f87171 !important; }
  html[data-theme] .cap-presets { display:flex !important; flex-wrap:wrap !important; gap:6px !important; margin-top:2px !important; }

  /* Dashboard */
  html[data-theme] #recent-activity-wrap { margin:0 0 22px !important; padding:0 !important; }
  html[data-theme] #recent-activity-wrap .card-head { padding:0 !important; margin:0 0 10px !important; border-bottom:0 !important; }
  html[data-theme] #recent-activity-wrap .card-title { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important; }
  html[data-theme] .activity-row { display:flex !important; gap:8px !important; overflow-x:auto !important; padding:0 0 4px !important; }
  html[data-theme] .activity-card {
    flex:0 0 auto !important; border-radius:0 !important; border:1px solid #1e1e22 !important; background:#0b0b0d !important;
    color:#a1a1aa !important; padding:8px 12px !important; box-shadow:none !important; backdrop-filter:none !important; min-width:max-content !important;
  }
  html[data-theme] .activity-card:hover { transform:none !important; border-color:#34343c !important; background:#111114 !important; }
  html[data-theme] .activity-card span { font-family:var(--sans) !important; font-size:11.5px !important; color:#a1a1aa !important; }
  html[data-theme] .activity-empty { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; padding:2px 0 !important; }
  html[data-theme] .dashboard-page .form-grid, html[data-theme] .settings-card .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:18px 20px !important; }
  html[data-theme] .dashboard-page .form-grid .field:nth-child(n) { grid-column:auto !important; }
  html[data-theme] .dashboard-page .form-grid .field.span-2 { grid-column:1 / -1 !important; }
  html[data-theme] .profile-current-field { display:flex !important; align-items:center !important; gap:8px !important; min-width:0; }
  html[data-theme] .profile-current-field .input { flex:1 1 auto !important; min-width:0 !important; }
  html[data-theme] .profile-current-field .btn-pill { flex:0 0 auto !important; min-height:42px !important; }
  html[data-theme] .profile-selected-avatar, html[data-theme] .profile-current-avatar {
    width:38px !important; height:38px !important; flex:0 0 38px !important; border-radius:0 !important; display:inline-flex !important;
    align-items:center !important; justify-content:center !important; gap:0 !important; overflow:hidden;
    font-family:var(--mono) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:.02em !important;
  }
  html[data-theme] .profile-current-avatar.has-initials > .icon-mask { display:none !important; }
  html[data-theme] .profile-current-avatar:not(.has-initials) > #f-profile-avatar-text { display:none !important; }
  html[data-theme] .key-status-box {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; width:100%;
    background:#0e0e11 !important; border:1px solid #26262c !important; border-radius:0 !important;
    min-height:42px !important; padding:9px 12px !important; box-shadow:none !important; cursor:pointer !important; text-align:left !important;
    transition:background-color .15s ease, border-color .15s ease !important;
  }
  html[data-theme] .key-status-box:hover { border-color:#3f3f48 !important; background:#141418 !important; }
  html[data-theme] .key-status-left { display:inline-flex !important; align-items:center !important; gap:9px !important; min-width:0; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .key-status-left .dot { width:7px !important; height:7px !important; flex:0 0 7px !important; }
  html[data-theme] .key-status-action { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important; color:#60a5fa !important; white-space:nowrap; }
  html[data-theme] .sub-grid {
    grid-template-columns:minmax(0,1.15fr) minmax(250px,.85fr) !important; gap:0 !important;
    margin-top:22px !important; border-top:1px solid #1a1a1e !important; padding-top:20px !important;
  }
  html[data-theme] .styles-box, html[data-theme] .session-box {
    background:transparent !important; border:0 !important; border-radius:0 !important;
    padding:0 !important; box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
  }
  html[data-theme] .dashboard-ai-card { padding-right:26px !important; border-right:1px solid #1a1a1e !important; }
  html[data-theme] .session-box { padding-left:26px !important; }
  html[data-theme] .dashboard-ai-card:after { display:none !important; }
  html[data-theme] .dashboard-ai-top { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; }
  html[data-theme] .dashboard-ai-provider { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; margin-top:3px !important; }
  html[data-theme] .status-chip {
    font-family:var(--sans) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; border-radius:0 !important; padding:3px 8px !important; border:1px solid #26262c !important; white-space:nowrap;
  }
  html[data-theme] .status-chip.status-on { background:rgba(74,222,128,.07) !important; border-color:rgba(74,222,128,.3) !important; color:#4ade80 !important; }
  html[data-theme] .status-chip.status-off { background:#0e0e11 !important; border-color:#26262c !important; color:#71717a !important; }
  html[data-theme] .status-chip.status-on:before { display:none !important; }
  html[data-theme] .dashboard-ai-model { font-size:15px !important; font-weight:500 !important; line-height:1.4 !important; color:#f4f4f5 !important; margin-top:14px !important; }
  html[data-theme] #dashboard-ai-models { display:none !important; }
  html[data-theme] .dashboard-ai-chip {
    border-radius:0 !important; border:1px solid #1e1e22 !important; background:#101013 !important;
    color:#8b8b95 !important; font-family:var(--sans) !important; font-size:11px !important; font-weight:400 !important; padding:3px 8px !important;
  }
  html[data-theme] .dashboard-ai-chip.is-first { color:#dbeafe !important; border-color:rgba(96,165,250,.36) !important; background:rgba(96,165,250,.08) !important; }
  html[data-theme] .dashboard-ai-chip.is-more { background:transparent !important; border-color:transparent !important; padding-left:2px !important; }
  html[data-theme] .dashboard-ai-manage {
    display:inline-flex !important; align-items:center !important; gap:6px !important; background:transparent !important; border:0 !important;
    padding:0 !important; font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#60a5fa !important; margin-top:16px !important; cursor:pointer !important;
  }
  html[data-theme] .dashboard-ai-manage:hover { color:#93c5fd !important; }
  html[data-theme] .session-box .styles-head { margin-bottom:4px !important; }
  html[data-theme] .toggle-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:16px !important;
    background:transparent !important; border:0 !important; border-bottom:1px solid #1a1a1e !important; border-radius:0 !important;
    padding:11px 0 !important; min-height:54px !important; box-shadow:none !important;
  }
  html[data-theme] .toggle-row:last-child { border-bottom:0 !important; }
  html[data-theme] .toggle-title { display:inline-flex !important; align-items:center !important; gap:7px !important; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] #resume-sub, html[data-theme] #bookwork-sub { font-family:var(--sans) !important; font-size:11.5px !important; color:#71717a !important; margin-top:2px !important; letter-spacing:0 !important; }
  html[data-theme] .switch {
    width:38px !important; height:22px !important; flex:0 0 38px !important; border-radius:0 !important;
    background:#121216 !important; border:1px solid #34343c !important; position:relative !important; cursor:pointer !important;
    transition:background-color .15s ease, border-color .15s ease !important;
  }
  html[data-theme] .switch::after {
    content:"" !important; position:absolute !important; width:14px !important; height:14px !important; border-radius:0 !important;
    top:3px !important; left:3px !important; background:#71717a !important; box-shadow:none !important; transform:none !important;
    transition:transform .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .switch.on { background:rgba(74,222,128,.12) !important; border-color:#4ade80 !important; }
  html[data-theme] .switch.on::after { transform:translateX(16px) !important; background:#4ade80 !important; }
  html[data-theme] .footer-bar {
    margin-top:22px !important; padding-top:18px !important; border-top:1px solid #1a1a1e !important;
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important;
  }
  html[data-theme] .footer-actions { display:flex !important; align-items:center !important; gap:10px !important; min-width:0; flex-wrap:wrap; }
  html[data-theme] .validation-hint { flex:1 1 120px !important; text-align:right !important; }
  html[data-theme] .validation-hint:empty { display:none !important; }

  /* Profiles */
  html[data-theme] .profiles-page > .card, html[data-theme] .profiles-card { padding:24px !important; }
  html[data-theme] .profile-create-panel {
    background:#0e0e11 !important; border:1px solid #2a2a31 !important; border-radius:0 !important; padding:18px !important; margin-bottom:20px !important;
  }
  html[data-theme] .profile-create-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; margin-bottom:16px !important; }
  html[data-theme] .profile-create-head .card-title { font-size:14.5px !important; }
  html[data-theme] .profile-create-grid { display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:14px 16px !important; }
  html[data-theme] .profile-create-footer { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; border-top:1px solid #1a1a1e !important; padding-top:14px !important; margin-top:16px !important; }
  html[data-theme] .profile-active-card {
    background:#0e0e11 !important; border:1px solid #1e1e22 !important; border-left:2px solid #22d3ee !important;
    border-radius:0 !important; padding:15px 18px !important; margin:0 0 22px !important;
  }
  html[data-theme] .profile-active-head { display:flex !important; align-items:center !important; justify-content:space-between !important; margin:0 0 10px !important; }
  html[data-theme] .profile-active-kicker { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important; }
  html[data-theme] .profile-active-card .profile-selected-strip {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important;
    background:transparent !important; border:0 !important; border-radius:0 !important; padding:0 !important;
  }
  html[data-theme] .profile-selected-main { display:flex !important; align-items:center !important; gap:12px !important; min-width:0; flex:1 1 280px; }
  html[data-theme] .profile-selected-copy { min-width:0; }
  html[data-theme] .profile-active-card.is-empty .profile-selected-avatar { background:#101013 !important; color:#22d3ee !important; border:1px solid #26262c !important; }
  html[data-theme] .profile-active-card.is-empty .profile-selected-avatar .icon-mask { width:16px !important; height:16px !important; --icon-color:#22d3ee !important; }
  html[data-theme] .profile-selected-title { font-size:15px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .profile-selected-meta { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; margin-top:3px !important; }
  html[data-theme] .profile-selected-actions { display:flex !important; align-items:center !important; gap:8px !important; flex-wrap:wrap; }
  html[data-theme] .profile-selected-actions .btn-pill { min-height:36px !important; padding:7px 13px !important; font-size:12px !important; }
  html[data-theme] .profile-list-head {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:10px !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#a1a1aa !important; margin:0 0 10px !important;
  }
  html[data-theme] .profile-list-head .model-note { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; }
  html[data-theme] .profile-list { display:flex !important; flex-direction:column !important; gap:8px !important; }
  html[data-theme] .profile-item {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; width:100%;
    background:#0b0b0d !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    padding:12px 14px !important; box-shadow:none !important; cursor:pointer !important; text-align:left !important;
  }
  html[data-theme] .profile-item:hover { background:#111114 !important; border-color:#34343c !important; transform:none !important; }
  html[data-theme] .profile-item.active { background:#101013 !important; border-color:#2e2e34 !important; box-shadow:none !important; }
  html[data-theme] .profile-item .avatar {
    width:36px !important; height:36px !important; flex:0 0 36px !important; border-radius:0 !important;
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    font-family:var(--mono) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:.02em !important;
  }
  html[data-theme] .profile-copy { flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:2px; }
  html[data-theme] .profile-name { font-size:13.5px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .profile-sub { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; margin-top:0 !important; }
  html[data-theme] .profile-side { display:flex !important; align-items:center !important; gap:10px !important; flex:0 0 auto !important; }
  html[data-theme] .profile-solved { display:none !important; }
  html[data-theme] .profile-list .profile-item .profile-active-badge {
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    background:transparent !important; color:#a1a1aa !important; border:1px solid #2e2e34 !important; border-radius:0 !important;
    padding:5px 11px !important; font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important;
  }
  html[data-theme] .profile-item:hover .profile-active-badge { color:#f4f4f5 !important; border-color:#4a4a55 !important; }
  html[data-theme] .empty-profiles {
    font-family:var(--sans) !important; font-size:12.5px !important; line-height:1.5 !important; color:#71717a !important;
    border:1px dashed #1e1e22 !important; padding:24px 16px !important; text-align:center !important;
  }

  /* Usage */
  html[data-theme] .usage-page { gap:18px !important; }
  html[data-theme] .usage-page > .card { padding:22px 24px !important; }
  html[data-theme] .usage-stats-card { padding:22px 24px !important; }
  html[data-theme] .usage-grid {
    display:grid !important; grid-template-columns:repeat(4,minmax(0,1fr)) !important; gap:0 !important;
    border:0 !important; background:transparent !important;
  }
  html[data-theme] .usage-stat {
    background:transparent !important; border:0 !important; border-right:1px solid #1a1a1e !important; border-radius:0 !important;
    padding:2px 22px !important; box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    display:flex !important; flex-direction:column !important; min-width:0 !important;
  }
  html[data-theme] .usage-stat:first-child { padding-left:0 !important; }
  html[data-theme] .usage-stat:last-child { border-right:0 !important; padding-right:0 !important; }
  html[data-theme] .usage-lbl { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important; }
  html[data-theme] .usage-val { font-family:var(--mono) !important; font-size:clamp(22px,2.2vw,30px) !important; font-weight:500 !important; line-height:1.05 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important; margin-top:10px !important; }
  html[data-theme] .usage-sub { font-family:var(--sans) !important; font-size:11.5px !important; color:#71717a !important; margin-top:6px !important; }
  html[data-theme] .usage-chart {
    display:flex !important; align-items:flex-end !important; gap:14px !important; height:168px !important;
    border-bottom:1px solid #1a1a1e !important; padding:10px 4px 0 !important;
  }
  html[data-theme] .usage-chart-bar { background:#60a5fa !important; border-radius:0 !important; width:min(26px,64%) !important; }
  html[data-theme] .usage-chart-label { font-family:var(--mono) !important; font-size:9.5px !important; color:#71717a !important; }
  html[data-theme] .usage-empty { align-self:center !important; margin:0 auto !important; font-size:12px !important; color:#71717a !important; }
  html[data-theme] .provider-status-list { display:flex !important; flex-direction:column !important; gap:0 !important; border:0 !important; background:transparent !important; padding:0 !important; }
  html[data-theme] .provider-status-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; padding:11px 0 !important; border-bottom:1px solid #1a1a1e !important; }
  html[data-theme] .provider-status-row:last-child { border-bottom:0 !important; }
  html[data-theme] .provider-status-name { display:inline-flex !important; align-items:center !important; gap:9px !important; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .provider-status-name i { width:7px !important; height:7px !important; display:inline-block !important; background:#4ade80 !important; }
  html[data-theme] .provider-status-row.is-off .provider-status-name i { background:#3f3f46 !important; }
  html[data-theme] .provider-status-meta { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; }
  html[data-theme] .provider-status-empty { font-family:var(--sans) !important; font-size:12.5px !important; color:#71717a !important; padding:2px 0 !important; border:0 !important; background:transparent !important; }

  /* Settings */
  html[data-theme] .settings-page { max-width:1180px !important; gap:0 !important; }
  html[data-theme] .settings-card { padding:24px 26px 22px !important; gap:0 !important; }
  html[data-theme] .modal-head { border-bottom:1px solid #1a1a1e !important; padding:0 0 16px !important; align-items:flex-start !important; }
  html[data-theme] .modal-head .card-title { font-size:19px !important; }
  html[data-theme] .close-btn {
    width:32px !important; height:32px !important; border:1px solid #26262c !important; border-radius:0 !important;
    background:#0e0e11 !important; color:#a1a1aa !important; display:inline-flex !important;
    align-items:center !important; justify-content:center !important; font-size:18px !important; line-height:1 !important; flex:0 0 32px !important;
  }
  html[data-theme] .close-btn:hover { border-color:#3f3f48 !important; background:#17171c !important; color:#f4f4f5 !important; }
  html[data-theme] .tab-bar {
    width:100% !important; max-width:none !important; display:flex !important; gap:26px !important; padding:0 !important;
    background:transparent !important; border:0 !important; border-bottom:1px solid #1a1a1e !important; border-radius:0 !important; align-self:stretch !important;
  }
  html[data-theme] .tab-btn {
    position:relative !important; min-height:44px !important; padding:12px 2px !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; color:#71717a !important; box-shadow:none !important;
    font-family:var(--sans) !important; font-size:13px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important;
  }
  html[data-theme] .tab-btn:hover { background:transparent !important; color:#a1a1aa !important; }
  html[data-theme] .tab-btn.active { background:transparent !important; color:#f4f4f5 !important; box-shadow:none !important; }
  html[data-theme] .tab-btn.active::after { content:""; position:absolute; left:0; right:0; bottom:-1px; height:2px; background:#22d3ee; }
  html[data-theme] .tab-pane.active { display:flex !important; flex-direction:column !important; gap:0 !important; }
  html[data-theme] .settings-section {
    display:flex !important; flex-direction:column !important; gap:14px !important;
    padding:22px 0 !important; border-bottom:1px solid #1a1a1e !important;
  }
  html[data-theme] .settings-section:last-child { border-bottom:0 !important; padding-bottom:2px !important; }
  html[data-theme] .section-heading { display:flex !important; flex-direction:column !important; gap:3px !important; }
  html[data-theme] .section-title { font-size:14.5px !important; font-weight:600 !important; letter-spacing:-.01em !important; color:#f4f4f5 !important; }
  html[data-theme] .section-desc { font-size:12px !important; line-height:1.55 !important; color:#71717a !important; max-width:72ch; }
  html[data-theme] .provider-grid { display:grid !important; grid-template-columns:220px minmax(0,1fr) !important; gap:16px !important; align-items:start !important; }
  html[data-theme] .provider-grid .input-wrap.has-actions .input { padding-right:128px !important; }
  html[data-theme] .verify-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .verify-row .hint-small { flex:1 1 220px; }
  html[data-theme] .sec-badge {
    display:inline-flex !important; align-items:center !important; background:#101013 !important; color:#8b8b95 !important;
    border:1px solid #26262c !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important;
    font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; padding:2px 7px !important; white-space:nowrap;
  }
  html[data-theme] .model-manager-panel {
    background:#0e0e11 !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    padding:16px !important; gap:12px !important; display:flex !important; flex-direction:column !important;
  }
  html[data-theme] .model-manager-heading { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important; }
  html[data-theme] .model-manager-controls { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .model-manager-hint { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#71717a !important; }
  html[data-theme] .model-filter-row {
    display:flex !important; width:max-content !important; gap:4px !important; padding:0 !important; margin:0 !important;
    background:transparent !important; border:0 !important; border-radius:0 !important;
  }
  html[data-theme] .model-filter {
    min-width:0 !important; min-height:28px !important; padding:4px 12px !important; border:1px solid transparent !important; border-radius:0 !important;
    background:transparent !important; color:#8b8b95 !important; font-family:var(--sans) !important;
    font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; cursor:pointer !important;
  }
  html[data-theme] .model-filter:hover { color:#f4f4f5 !important; background:#141418 !important; }
  html[data-theme] .model-filter.active { background:#1b1b20 !important; border-color:#34343c !important; color:#f4f4f5 !important; }
  html[data-theme] .model-list {
    display:flex !important; flex-direction:column !important; gap:5px !important; max-height:236px !important;
    overflow-y:auto !important; padding:1px 4px 1px 0 !important; grid-template-columns:none !important;
  }
  html[data-theme] .model-opt, html[data-theme] .model-manager-panel .model-opt {
    display:flex !important; align-items:center !important; gap:11px !important;
    background:#0b0b0d !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    min-height:48px !important; padding:8px 12px !important; cursor:pointer !important; text-align:left !important; flex:0 0 auto !important;
  }
  html[data-theme] .model-opt:hover { background:#131317 !important; border-color:#34343c !important; transform:none !important; }
  html[data-theme] .model-opt.selected { background:rgba(96,165,250,.07) !important; border-color:rgba(96,165,250,.5) !important; box-shadow:inset 2px 0 0 #60a5fa !important; }
  html[data-theme] .model-opt .model-order-num { background:transparent !important; color:#71717a !important; border-radius:0 !important; font-family:var(--mono) !important; font-size:10px !important; min-width:18px !important; }
  html[data-theme] .model-copy { flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:4px; }
  html[data-theme] .model-opt .model-name { font-size:12.5px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .model-opt .model-meta { display:flex !important; align-items:center !important; gap:5px !important; margin:0 !important; }
  html[data-theme] .model-opt .model-tag { background:#101013 !important; border:1px solid #1e1e22 !important; color:#8b8b95 !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; padding:1px 6px !important; margin:0 !important; }
  html[data-theme] .model-opt .model-tag.tag-vision { color:#4ade80 !important; background:rgba(74,222,128,.06) !important; border-color:rgba(74,222,128,.22) !important; }
  html[data-theme] .model-opt .model-tier { border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; padding:1px 6px !important; margin:0 !important; border:1px solid transparent !important; background:transparent !important; }
  html[data-theme] .model-opt .model-tier.tier-free { color:#4ade80 !important; background:rgba(74,222,128,.06) !important; border-color:rgba(74,222,128,.22) !important; }
  html[data-theme] .model-opt .model-tier.tier-paid { color:#22d3ee !important; background:rgba(34,211,238,.06) !important; border-color:rgba(34,211,238,.2) !important; }
  html[data-theme] .model-selected-badge { background:rgba(96,165,250,.1) !important; color:#60a5fa !important; border:1px solid rgba(96,165,250,.3) !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; text-transform:none !important; padding:2px 7px !important; font-weight:500 !important; }
  html[data-theme] .model-opt:not(.selected) .model-selected-badge { display:none !important; }
  html[data-theme] .model-note.model-empty { background:transparent !important; border:1px dashed #26262c !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:12px !important; padding:14px !important; text-align:center; }
  html[data-theme] .cap-action-field { max-width:340px; }
  html[data-theme] .usage-panel {
    background:#0e0e11 !important; border:1px solid #1e1e22 !important; border-radius:0 !important; padding:18px !important;
    display:flex !important; flex-direction:column !important; gap:16px !important;
  }
  html[data-theme] .usage-panel-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .usage-panel-title { font-size:13.5px !important; font-weight:600 !important; color:#f4f4f5 !important; }
  html[data-theme] .usage-panel-sub { font-size:11.5px !important; color:#71717a !important; margin-top:3px !important; }
  html[data-theme] .usage-panel-actions { display:flex !important; gap:6px !important; flex-wrap:wrap !important; }
  html[data-theme] .usage-panel-actions .btn-pill { min-height:30px !important; padding:5px 11px !important; font-size:11.5px !important; }
  html[data-theme] .usage-panel .usage-grid { grid-template-columns:repeat(4,minmax(0,1fr)) !important; }
  html[data-theme] .usage-panel .usage-stat { padding:0 18px !important; border-right:1px solid #1e1e22 !important; }
  html[data-theme] .usage-panel .usage-stat:first-child { padding-left:0 !important; }
  html[data-theme] .usage-panel .usage-stat:last-child { padding-right:0 !important; border-right:0 !important; }
  html[data-theme] .usage-panel .usage-val { font-size:20px !important; margin-top:8px !important; }
  html[data-theme] .usage-panel .usage-lbl { font-size:11.5px !important; color:#8b8b95 !important; }
  html[data-theme] .cap-progress { display:flex !important; flex-direction:column !important; gap:6px !important; }
  html[data-theme] .cap-progress-labels { display:flex !important; justify-content:space-between !important; gap:12px !important; font-size:11.5px !important; color:#71717a !important; }
  html[data-theme] .cap-bar-track { width:100% !important; height:4px !important; border-radius:0 !important; background:#1e1e22 !important; overflow:hidden !important; border:0 !important; }
  html[data-theme] .cap-bar-fill { height:100% !important; width:0%; border-radius:0 !important; background:#60a5fa !important; transition:width .35s ease !important; }
  html[data-theme] .browser-support-grid { display:flex !important; flex-wrap:wrap !important; gap:8px !important; margin-top:0 !important; }
  html[data-theme] .browser-support-option {
    display:inline-flex !important; align-items:center !important; gap:8px !important; min-width:0 !important;
    padding:10px 12px !important; border:1px solid #26262c !important; border-radius:0 !important; background:#0e0e11 !important;
    color:#d4d4d8 !important; font-size:12.5px !important; cursor:pointer !important;
  }
  html[data-theme] .browser-support-option:hover { border-color:#3f3f48 !important; background:#141418 !important; }
  html[data-theme] .browser-support-option input { accent-color:#4ade80 !important; margin:0 !important; }
  html[data-theme] .browser-support-option span { overflow:visible !important; text-overflow:clip !important; white-space:nowrap !important; }
  html[data-theme] .toggle-input-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:18px !important;
    background:transparent !important; border:0 !important; border-radius:0 !important; padding:0 !important; align-self:end !important;
  }
  html[data-theme] .toggle-input-row b { display:block !important; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; margin-bottom:3px !important; }
  html[data-theme] .toggle-input-row .model-note { margin:0 !important; max-width:46ch; }
  html[data-theme] .toggle-input-row > input[type="checkbox"] { width:18px !important; height:18px !important; flex:0 0 18px !important; }
  html[data-theme] .modal-footer {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important;
    padding-top:18px !important; margin-top:0 !important; border-top:1px solid #1a1a1e !important;
  }
  html[data-theme] .modal-footer-actions { display:flex !important; gap:8px !important; margin-left:auto !important; }
  html[data-theme] #settings-toast { flex:1 1 120px; }

  /* Appearance tab */
  html[data-theme] .x3-appearance { display:flex !important; flex-direction:column !important; gap:14px !important; padding:26px 0 6px !important; }
  html[data-theme] .x3-kicker { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; }
  html[data-theme] .x3-appearance-title { font-size:28px !important; font-weight:600 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important; margin-top:0 !important; }
  html[data-theme] .x3-appearance-desc { font-size:13.5px !important; line-height:1.65 !important; color:#a1a1aa !important; max-width:62ch; margin:0 !important; }
  html[data-theme] .x3-palette { display:flex !important; gap:6px !important; margin-top:2px !important; }
  html[data-theme] .x3-palette i { width:30px !important; height:6px !important; display:block !important; border:1px solid rgba(255,255,255,.08) !important; }
  html[data-theme] .x3-appearance-note { font-size:12.5px !important; line-height:1.6 !important; color:#71717a !important; margin:2px 0 0 !important; max-width:64ch; }
  html[data-theme] .x3-appearance-note b { color:#a1a1aa !important; font-weight:500 !important; }

  /* Storage & reset tab */
  html[data-theme] .storage-panel { display:flex !important; flex-direction:column !important; gap:18px !important; padding:24px 0 4px !important; }
  html[data-theme] .storage-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important; }
  html[data-theme] .storage-label { font-size:12px !important; font-weight:500 !important; color:#71717a !important; letter-spacing:0 !important; text-transform:none !important; }
  html[data-theme] .storage-total { font-family:var(--sans) !important; font-size:13.5px !important; color:#a1a1aa !important; letter-spacing:0 !important; text-transform:none !important; margin-top:5px !important; }
  html[data-theme] .storage-total b { font-family:var(--sans) !important; font-size:30px !important; font-weight:600 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important; margin-right:4px !important; text-transform:none !important; }
  html[data-theme] .storage-sub { font-size:12px !important; color:#71717a !important; margin-top:4px !important; }
  html[data-theme] .storage-details { border:1px solid #1e1e22 !important; background:#0e0e11 !important; }
  html[data-theme] .storage-details summary {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important;
    padding:12px 14px !important; cursor:pointer !important; list-style:none !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; color:#a1a1aa !important; user-select:none;
  }
  html[data-theme] .storage-details summary::-webkit-details-marker { display:none !important; }
  html[data-theme] .storage-details summary::after { content:"+"; font-family:var(--mono) !important; font-size:15px !important; color:#71717a !important; line-height:1; }
  html[data-theme] .storage-details[open] summary::after { content:"−"; }
  html[data-theme] .storage-details summary:hover { color:#f4f4f5 !important; }
  html[data-theme] .storage-details-body { display:flex !important; flex-direction:column !important; gap:7px !important; padding:12px 14px 14px !important; border-top:1px solid #1a1a1e !important; }
  html[data-theme] .storage-section-label { font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; margin:4px 0 0 !important; }
  html[data-theme] .storage-list { display:flex !important; flex-direction:column !important; border:0 !important; background:transparent !important; }
  html[data-theme] .storage-item {
    display:grid !important; grid-template-columns:minmax(0,1fr) auto !important; gap:12px !important; align-items:center !important;
    padding:7px 0 !important; border-bottom:1px solid #17171b !important; background:transparent !important;
  }
  html[data-theme] .storage-item:last-child { border-bottom:0 !important; }
  html[data-theme] .storage-item.is-kept { background:transparent !important; }
  html[data-theme] .storage-item-label { font-size:12.5px !important; font-weight:400 !important; color:#e4e4e7 !important; display:block !important; }
  html[data-theme] .storage-item-detail { font-size:11.5px !important; color:#71717a !important; line-height:1.45 !important; margin-top:1px !important; }
  html[data-theme] .storage-item-size { font-family:var(--mono) !important; font-size:11.5px !important; color:#a1a1aa !important; text-align:right !important; white-space:nowrap !important; }
  html[data-theme] .storage-item.is-kept .storage-item-size { color:#71717a !important; }
  html[data-theme] .storage-tag { display:none !important; }
  html[data-theme] .maint-section-label { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; margin:4px 0 -6px !important; }
  html[data-theme] .maint-card {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:22px !important; flex-wrap:wrap !important;
    padding:16px 0 !important; border:0 !important; border-top:1px solid #1a1a1e !important; background:transparent !important;
  }
  html[data-theme] .maint-card.is-danger { border-top-color:rgba(248,113,113,.22) !important; background:transparent !important; }
  html[data-theme] .maint-copy { flex:1 1 320px !important; min-width:0 !important; }
  html[data-theme] .maint-title { font-size:13.5px !important; font-weight:600 !important; color:#f4f4f5 !important; display:block !important; }
  html[data-theme] .maint-title i { display:none !important; }
  html[data-theme] .maint-card.is-danger .maint-title { color:#fca5a5 !important; }
  html[data-theme] .maint-desc { font-size:12px !important; line-height:1.55 !important; color:#71717a !important; margin-top:3px !important; max-width:68ch !important; }
  html[data-theme] .maint-card .btn-pill { border-radius:0 !important; padding:8px 14px !important; font-size:12.5px !important; min-height:36px !important; margin:0 !important; white-space:nowrap !important; }
  html[data-theme] .btn-pill.btn-danger-outline { background:transparent !important; color:#f87171 !important; border:1px solid rgba(248,113,113,.4) !important; }
  html[data-theme] .btn-pill.btn-danger-outline:hover { background:rgba(248,113,113,.07) !important; border-color:#f87171 !important; color:#fca5a5 !important; }
  html[data-theme] .btn-pill.btn-solid-danger { background:#f87171 !important; color:#1a0808 !important; border:1px solid #f87171 !important; font-weight:600 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:hover { background:#fca5a5 !important; border-color:#fca5a5 !important; color:#1a0808 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:disabled { opacity:.38 !important; cursor:not-allowed !important; }

  /* Activity, colour lab and launch overlays */
  html[data-theme] .activity-modal, html[data-theme] .ai-launch-backdrop, html[data-theme] #secret-accent-modal {
    background:rgba(4,4,6,.76) !important; backdrop-filter:blur(6px) !important; -webkit-backdrop-filter:blur(6px) !important;
  }
  html[data-theme] .activity-dialog, html[data-theme] .secret-dialog, html[data-theme] .ai-launch-dialog {
    background:#0b0b0d !important; color:#f4f4f5 !important; border:1px solid #2e2e34 !important; border-radius:0 !important;
    box-shadow:0 28px 90px rgba(0,0,0,.7) !important; padding:22px !important;
  }
  html[data-theme] .activity-detail-list { font-family:var(--mono) !important; font-size:11px !important; line-height:1.65 !important; color:#a1a1aa !important; }
  html[data-theme] .ai-launch-card {
    background:#0b0b0d !important; color:#f4f4f5 !important; border:1px solid #2e2e34 !important;
    border-radius:0 !important; box-shadow:0 28px 90px rgba(0,0,0,.7) !important; padding:24px !important;
  }
  html[data-theme] .ai-launch-skeleton { width:100%; display:flex; flex-direction:column; gap:7px; }
  html[data-theme] .hsv-sv { border-radius:0 !important; }
  html[data-theme] .secret-actions { align-items:center !important; gap:8px !important; }
  html[data-theme] .secret-action-group { display:flex; gap:8px; }

  /* Scrollbars */
  html[data-theme] * { scrollbar-width:thin; scrollbar-color:#2e2e34 transparent; }
  html[data-theme] ::-webkit-scrollbar { width:10px; height:10px; }
  html[data-theme] ::-webkit-scrollbar-track { background:transparent; }
  html[data-theme] ::-webkit-scrollbar-thumb { background:#242429; border:2px solid #070708; }
  html[data-theme] ::-webkit-scrollbar-thumb:hover { background:#34343c; }

  /* Setup wizard (fixed 624 x 388 frame, same as the installer splash) */
  html[data-theme] .setup-backdrop, html[data-theme] .maint-backdrop {
    position:fixed; inset:0; z-index:2147483646; display:none; align-items:center; justify-content:center; padding:16px;
    background:rgba(4,4,6,.86); backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px);
  }
  html[data-theme] .setup-backdrop.open, html[data-theme] .maint-backdrop.open { display:flex; }
  html[data-theme] .setup-window {
    position:relative; width:624px; height:388px; max-width:100%; max-height:100%; flex:0 0 auto;
    display:flex; flex-direction:column; box-sizing:border-box; overflow:hidden; border-radius:0; text-align:left;
    background-color:#070708; background-image:radial-gradient(560px 220px at 76% -18%, rgba(96,165,250,.07), transparent 72%); background-repeat:no-repeat;
    border:1px solid #26262c; box-shadow:0 34px 90px rgba(0,0,0,.82);
    color:#f4f4f5; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  }
  html[data-theme] .setup-window *, html[data-theme] .maint-dialog * { box-sizing:border-box; }
  html[data-theme] .setup-head {
    display:flex; align-items:center; justify-content:space-between; gap:12px; padding:11px 20px 10px;
    border-bottom:1px solid #17171b; background:transparent; flex:0 0 auto;
  }
  html[data-theme] .setup-brand { display:flex; align-items:center; gap:10px; min-width:0; }
  html[data-theme] .setup-brand-tile {
    width:28px; height:28px; flex:0 0 28px; border:1px solid #2a2a31; background:#101013;
    display:inline-flex; align-items:center; justify-content:center;
  }
  html[data-theme] .setup-brand-tile .icon-mask { width:14px; height:14px; --icon-color:#22d3ee; }
  html[data-theme] .setup-kicker {
    font-family:var(--sans) !important; font-size:10.5px !important; font-weight:400 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#71717a !important; line-height:1.2; margin:0;
  }
  html[data-theme] .setup-brand-name { font-size:13.5px; font-weight:600; letter-spacing:-.01em; margin-top:1px; color:#f4f4f5; }
  html[data-theme] .setup-step-count { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#71717a !important; white-space:nowrap; }
  html[data-theme] .setup-step-count b { color:#d4d4d8; font-weight:500; }
  html[data-theme] .setup-pips {
    display:flex; align-items:center; gap:4px; height:18px; padding:0 20px; border-bottom:1px solid #17171b;
    background:transparent; flex:0 0 auto; overflow:hidden;
  }
  html[data-theme] .setup-pip {
    flex:1 1 0; display:flex; align-items:center; gap:0; padding:0; min-width:0; border:0; background:transparent; box-shadow:none; cursor:default;
    font-size:0 !important; line-height:0 !important; color:transparent !important; letter-spacing:0 !important; text-transform:none !important; overflow:hidden;
  }
  html[data-theme] .setup-pip i { width:100%; height:3px; flex:1 1 auto; background:#222227; display:block; }
  html[data-theme] .setup-pip.done i { background:#4ade80; }
  html[data-theme] .setup-pip.active i { background:#22d3ee; box-shadow:none; }
  html[data-theme] .setup-body { flex:1 1 auto; min-height:0; overflow-y:auto; padding:12px 20px 8px; }
  html[data-theme] .setup-body::-webkit-scrollbar { width:6px; }
  html[data-theme] .setup-body::-webkit-scrollbar-thumb { background:#26262b; border:0; }
  html[data-theme] .setup-step { display:none; flex-direction:column; gap:10px; }
  html[data-theme] .setup-step.active { display:flex; }
  html[data-theme] .setup-title { margin:0; font-size:20px; font-weight:600; letter-spacing:-.03em; line-height:1.15; color:#f4f4f5; }
  html[data-theme] .setup-lede { margin:0; font-size:12px; line-height:1.5; color:#a1a1aa; }
  html[data-theme] .setup-tiles { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; }
  html[data-theme] .setup-tile { border:1px solid #1e1e22; background:#0b0b0d; padding:10px 11px; display:flex; flex-direction:column; gap:3px; min-width:0; }
  html[data-theme] .setup-tile-k { display:none !important; }
  html[data-theme] .setup-tile-t { font-size:12.5px; font-weight:600; color:#f4f4f5; }
  html[data-theme] .setup-tile-d { font-size:11px; line-height:1.45; color:#71717a; }
  html[data-theme] .setup-privacy { margin:2px 0 0; font-size:11px; line-height:1.5; color:#71717a; }
  html[data-theme] .setup-note { margin:0; font-size:11px; line-height:1.5; color:#71717a; }
  html[data-theme] .setup-stack { display:flex; flex-direction:column; gap:10px; min-width:0; }
  html[data-theme] .setup-cols { display:grid; grid-template-columns:minmax(0,1.06fr) minmax(0,.94fr); gap:14px; align-items:start; }
  html[data-theme] .setup-field { display:flex; flex-direction:column; gap:5px; min-width:0; }
  html[data-theme] .setup-field-label, html[data-theme] .setup-field > label {
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#a1a1aa !important; margin:0;
  }
  html[data-theme] .setup-window select.setup-select, html[data-theme] .setup-window input.setup-input {
    width:100%; height:34px; padding:0 10px; background:#0e0e11 !important; color:#f4f4f5 !important; border:1px solid #26262c !important;
    border-radius:0 !important; font-size:12.5px !important; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif !important;
    outline:none; box-shadow:none !important; margin:0; transition:border-color .15s ease, box-shadow .15s ease;
  }
  html[data-theme] .setup-window input.setup-input::placeholder { color:#5b5b66 !important; }
  html[data-theme] .setup-window select.setup-select:focus, html[data-theme] .setup-window input.setup-input:focus { border-color:#60a5fa !important; box-shadow:0 0 0 3px rgba(96,165,250,.16) !important; }
  html[data-theme] .setup-layout-grid { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
  html[data-theme] .setup-layout-btn {
    display:flex; align-items:center; gap:7px; padding:7px 9px; min-height:34px; background:#0e0e11 !important;
    border:1px solid #26262c !important; color:#a1a1aa !important; font-size:12px !important; font-weight:500 !important;
    cursor:pointer; text-align:left; border-radius:0 !important; box-shadow:none !important; margin:0;
    transition:border-color .15s ease, background-color .15s ease, color .15s ease;
  }
  html[data-theme] .setup-layout-btn:hover { border-color:#3f3f48 !important; color:#f4f4f5 !important; }
  html[data-theme] .setup-layout-btn.active { border-color:#22d3ee !important; color:#f4f4f5 !important; background:#0c1719 !important; }
  html[data-theme] .setup-layout-glyph { width:22px; height:15px; flex:0 0 22px; border:1px solid #34343c; position:relative; background:#070708; }
  html[data-theme] .setup-layout-btn.active .setup-layout-glyph { border-color:#22d3ee; }
  html[data-theme] .setup-layout-glyph::after { content:""; position:absolute; background:currentColor; }
  html[data-theme] .setup-layout-btn[data-layout="top-wide"] .setup-layout-glyph::after { left:1px; right:1px; top:1px; height:4px; }
  html[data-theme] .setup-layout-btn[data-layout="side"] .setup-layout-glyph::after { right:1px; top:1px; bottom:1px; width:6px; }
  html[data-theme] .setup-layout-btn[data-layout="corner"] .setup-layout-glyph::after { right:1px; bottom:1px; width:7px; height:5px; }
  html[data-theme] .setup-layout-btn[data-layout="island"] .setup-layout-glyph::after { left:50%; bottom:1px; width:10px; height:5px; transform:translateX(-50%); }
  html[data-theme] .setup-hud-preview {
    display:flex; flex-direction:column; min-height:154px; padding:10px; border:1px solid #1e1e22; background:#050506;
  }
  html[data-theme] .setup-hud-card { width:192px; padding:8px 9px; border:1px solid #2e2e34; background:#0b0b0d; color:#f4f4f5; display:flex; flex-direction:column; gap:5px; margin-left:auto; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-card { width:100%; }
  html[data-theme] .setup-hud-preview[data-layout="side"] .setup-hud-card { width:172px; margin-left:auto; }
  html[data-theme] .setup-hud-preview[data-layout="corner"] .setup-hud-card { width:192px; margin-left:auto; margin-top:auto; }
  html[data-theme] .setup-hud-preview[data-layout="island"] .setup-hud-card { width:182px; margin:0 auto; }
  html[data-theme] .setup-hud-top { display:flex; align-items:center; gap:6px; }
  html[data-theme] .setup-hud-dot { width:7px; height:7px; flex:0 0 7px; background:#4ade80; }
  html[data-theme] .setup-hud-title { font-family:var(--mono) !important; font-size:8px !important; letter-spacing:.08em; text-transform:uppercase; color:#f4f4f5; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  html[data-theme] .setup-hud-sub { font-family:var(--mono) !important; font-size:8px !important; color:#a1a1aa; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  html[data-theme] .setup-hud-bar { height:4px; background:#1e1e22; overflow:hidden; }
  html[data-theme] .setup-hud-bar span { display:block; width:62%; height:100%; background:#60a5fa; }
  html[data-theme] .setup-hud-actions { display:flex; gap:5px; }
  html[data-theme] .setup-hud-btn { flex:1 1 0; text-align:center; padding:3px 4px; font-family:var(--mono) !important; font-size:7.5px !important; letter-spacing:.06em; text-transform:uppercase; border:1px solid; }
  html[data-theme] .setup-hud-caption { margin-top:auto; padding-top:7px; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; color:#71717a; text-transform:none; }
  html[data-theme] .setup-provider-tabs { display:flex; gap:4px; border:0; border-bottom:1px solid #1a1a1e; background:transparent; }
  html[data-theme] .setup-provider-btn {
    flex:1 1 0; display:flex; align-items:center; justify-content:center; gap:6px; padding:8px 6px 7px;
    border:0; border-bottom:2px solid transparent; background:transparent !important; color:#8b8b95 !important;
    font-size:12px !important; font-weight:500 !important; cursor:pointer; border-radius:0 !important; box-shadow:none !important; margin:0 0 -1px; white-space:nowrap;
  }
  html[data-theme] .setup-provider-btn:hover { color:#f4f4f5 !important; }
  html[data-theme] .setup-provider-btn.active { background:transparent !important; color:#f4f4f5 !important; border-bottom-color:#22d3ee !important; box-shadow:none !important; }
  html[data-theme] .setup-provider-btn small { font-family:var(--sans) !important; font-size:10px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#4ade80; }
  html[data-theme] .setup-tutorial {
    border:1px solid #1e1e22; background:#0b0b0d; padding:9px 11px; display:flex; flex-direction:column; gap:6px; min-width:0;
  }
  html[data-theme] .setup-tutorial-head { display:flex; align-items:baseline; justify-content:space-between; gap:3px 8px; flex-wrap:wrap; }
  html[data-theme] .setup-tutorial-title, html[data-theme] #setup-tutorial-kicker {
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:600 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#f4f4f5 !important; line-height:1.3 !important; margin:0 !important;
  }
  html[data-theme] .setup-ext { flex:0 0 auto; font-family:var(--mono) !important; font-size:10px !important; letter-spacing:0 !important; color:#60a5fa !important; text-decoration:none; white-space:nowrap; }
  html[data-theme] .setup-ext:hover { color:#93c5fd !important; text-decoration:underline; }
  html[data-theme] .setup-tutorial ol { margin:0; padding:0 0 0 16px; display:flex; flex-direction:column; gap:4px; }
  html[data-theme] .setup-tutorial li { font-size:11.5px; line-height:1.4; color:#d4d4d8; }
  html[data-theme] .setup-tutorial li::marker { font-family:var(--mono); font-size:9.5px; color:#22d3ee; }
  html[data-theme] .setup-tutorial-note { font-size:10.5px; line-height:1.45; color:#71717a; border-top:1px solid #1a1a1e; padding-top:7px; }
  html[data-theme] .setup-key-row { display:flex; gap:0; }
  html[data-theme] .setup-key-row input.setup-input { flex:1 1 auto; min-width:0; border-right:0 !important; }
  html[data-theme] .setup-eye {
    flex:0 0 auto; height:34px; padding:0 11px; border:1px solid #26262c !important; background:#141418 !important; color:#d4d4d8 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important;
    cursor:pointer; border-radius:0 !important; box-shadow:none !important; margin:0;
  }
  html[data-theme] .setup-eye:hover { color:#f4f4f5 !important; border-color:#3f3f48 !important; }
  html[data-theme] .setup-status { font-size:11.5px; line-height:1.45; color:#71717a; min-height:32px; }
  html[data-theme] .setup-status.ok { color:#4ade80; }
  html[data-theme] .setup-status.err { color:#f87171; }
  html[data-theme] .setup-status.pending { color:#22d3ee; }
  html[data-theme] .setup-saved-note { font-size:11px; line-height:1.45; color:#a1a1aa; }
  html[data-theme] .setup-saved-note b { color:#4ade80; font-weight:500; }
  html[data-theme] .setup-support-grid { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
  html[data-theme] .setup-support {
    display:flex; align-items:center; gap:8px; padding:7px 9px; border:1px solid #26262c; background:#0e0e11;
    font-size:11.5px; color:#d4d4d8; cursor:pointer; min-height:34px;
  }
  html[data-theme] .setup-support:hover { border-color:#3f3f48; }
  html[data-theme] .setup-support input { margin:0; accent-color:#4ade80; }
  html[data-theme] .setup-summary { border:1px solid #1e1e22; background:#0b0b0d; }
  html[data-theme] .setup-summary-row { display:grid; grid-template-columns:92px minmax(0,1fr); gap:10px; padding:9px 12px; border-bottom:1px solid #1a1a1e; align-items:baseline; }
  html[data-theme] .setup-summary-row:last-child { border-bottom:0; }
  html[data-theme] .setup-summary-k { font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; }
  html[data-theme] .setup-summary-v { font-size:12px; color:#f4f4f5; line-height:1.4; }
  html[data-theme] .setup-summary-v small { display:block; font-size:11px; color:#71717a; margin-top:1px; }
  html[data-theme] .setup-foot { display:flex; align-items:center; gap:10px; padding:10px 20px 12px; border-top:1px solid #17171b; background:transparent; flex:0 0 auto; }
  html[data-theme] .setup-link {
    border:0; background:transparent !important; padding:4px 0; box-shadow:none !important; border-radius:0 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#71717a !important; cursor:pointer; white-space:nowrap; margin:0;
  }
  html[data-theme] .setup-link:hover { color:#f4f4f5 !important; }
  html[data-theme] .setup-foot-note { flex:1 1 auto; min-width:0; font-family:var(--sans) !important; font-size:11px !important; letter-spacing:0 !important; color:#71717a; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  html[data-theme] .setup-foot-actions { display:flex; gap:8px; margin-left:auto; }
  html[data-theme] .setup-foot .btn-pill { min-height:34px !important; padding:8px 16px !important; font-size:12px !important; border-radius:0 !important; margin:0 !important; }

  /* Maintenance confirmation dialog */
  html[data-theme] .maint-dialog {
    width:100%; max-width:460px; background:#0b0b0d; background-image:none; border:1px solid #2e2e34; border-radius:0;
    box-shadow:0 28px 90px rgba(0,0,0,.75); color:#f4f4f5; padding:24px; display:flex; flex-direction:column; gap:12px; text-align:left;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  }
  html[data-theme] .maint-dialog .setup-title { font-size:20px; }
  html[data-theme] .maint-dialog-desc { font-size:13px; line-height:1.6; color:#a1a1aa; margin:0; }
  html[data-theme] .maint-dialog-list { margin:0; padding:12px 14px; list-style:none; border:1px solid #1e1e22; background:#0e0e11; display:flex; flex-direction:column; gap:7px; }
  html[data-theme] .maint-dialog-list li { font-size:12.5px; line-height:1.45; color:#d4d4d8; display:flex; gap:9px; align-items:baseline; }
  html[data-theme] .maint-dialog-list li::before { content:""; width:5px; height:5px; flex:0 0 5px; background:#f87171; transform:translateY(-1px); }
  html[data-theme] .maint-dialog-list li.keep::before { background:#4ade80; }
  html[data-theme] .maint-confirm-wrap { display:flex; flex-direction:column; gap:6px; }
  html[data-theme] .maint-dialog input.setup-input {
    width:100%; height:38px; padding:0 11px; margin:0; background:#0e0e11 !important; color:#f4f4f5 !important;
    border:1px solid #26262c !important; border-radius:0 !important; font-family:var(--mono) !important; font-size:12.5px !important;
    letter-spacing:.06em; outline:none; box-shadow:none !important;
  }
  html[data-theme] .maint-dialog input.setup-input:focus { border-color:#f87171 !important; box-shadow:0 0 0 3px rgba(248,113,113,.14) !important; }
  html[data-theme] .maint-dialog input.setup-input::placeholder { color:#4a4a54 !important; }
  html[data-theme] .maint-error { min-height:0; font-family:var(--sans) !important; font-size:12px !important; color:#f87171; letter-spacing:0 !important; }
  html[data-theme] .maint-error:empty { display:none !important; }
  html[data-theme] .maint-actions { display:flex; justify-content:flex-end; gap:8px; }
  html[data-theme] .maint-actions .btn-pill { min-height:38px !important; border-radius:0 !important; padding:8px 16px !important; font-size:12.5px !important; margin:0 !important; }
  html[data-theme] .maint-closing { display:flex; flex-direction:column; gap:10px; padding:4px 0 2px; }
  html[data-theme] .maint-closing-head { display:flex; align-items:center; gap:10px; }
  html[data-theme] .maint-closing-title { font-size:13px; font-weight:500; color:#22d3ee; }
  html[data-theme] .maint-spinner { width:16px; height:16px; border:2px solid #1e1e22; border-top-color:#22d3ee; border-radius:50%; animation:maint-spin .8s linear infinite; flex:0 0 16px; }
  @keyframes maint-spin { to { transform:rotate(360deg); } }

  /* Responsive */
  @media (max-width:980px) {
    html[data-theme] .app-shell { grid-template-columns:200px minmax(0,1fr) !important; }
    html[data-theme] .provider-grid { grid-template-columns:1fr !important; }
    html[data-theme] .sub-grid { grid-template-columns:1fr !important; gap:20px !important; }
    html[data-theme] .dashboard-ai-card { padding-right:0 !important; border-right:0 !important; padding-bottom:20px !important; border-bottom:1px solid #1a1a1e !important; }
    html[data-theme] .session-box { padding-left:0 !important; }
    html[data-theme] .x3-swatch-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:820px) {
    html[data-theme] .app-shell { grid-template-columns:1fr !important; height:auto !important; min-height:100vh !important; }
    html[data-theme] body { overflow:auto !important; }
    html[data-theme] .sidebar { position:sticky; top:0; z-index:30; height:auto !important; flex-direction:row !important; align-items:center !important; flex-wrap:wrap !important; gap:6px !important; padding:10px 12px !important; border-right:0 !important; border-bottom:1px solid #1e1e22 !important; }
    html[data-theme] .sidebar-brand { padding:0 10px 0 0 !important; }
    html[data-theme] .brand-sub { display:none !important; }
    html[data-theme] .sidebar-nav { flex-direction:row !important; gap:4px !important; flex-wrap:wrap; }
    html[data-theme] .sidebar-spacer { display:none !important; }
    html[data-theme] .sidebar-status { display:none !important; }
    html[data-theme] .nav-btn { min-height:34px !important; padding:0 10px !important; font-size:12px !important; }
    html[data-theme] .nav-btn.active { box-shadow:inset 0 -2px 0 #22d3ee !important; }
    html[data-theme] .main-content { height:auto !important; min-height:calc(100vh - 55px) !important; overflow:visible !important; padding:22px 16px 32px !important; }
    html[data-theme] .sidebar-settings { margin-left:auto !important; }
  }
  @media (max-width:680px) {
    html[data-theme] .dashboard-page .form-grid, html[data-theme] .settings-card .form-grid, html[data-theme] .profile-create-grid { grid-template-columns:1fr !important; }
    html[data-theme] .usage-grid, html[data-theme] .usage-panel .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; row-gap:18px !important; }
    html[data-theme] .usage-stat, html[data-theme] .usage-panel .usage-stat { border-right:0 !important; padding:0 16px !important; }
    html[data-theme] .usage-stat:nth-child(odd), html[data-theme] .usage-panel .usage-stat:nth-child(odd) { padding-left:0 !important; }
    html[data-theme] .usage-stat:nth-child(even), html[data-theme] .usage-panel .usage-stat:nth-child(even) { border-left:1px solid #1a1a1e !important; }
    html[data-theme] .browser-support-grid { display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
    html[data-theme] .page-header { flex-direction:column !important; align-items:flex-start !important; gap:12px !important; }
    html[data-theme] .footer-bar { align-items:stretch !important; flex-direction:column !important; }
    html[data-theme] .footer-actions { width:100%; }
    html[data-theme] .validation-hint { text-align:left !important; flex-basis:auto !important; }
    html[data-theme] .btn-launch { width:100%; }
    html[data-theme] .profile-current-field { flex-wrap:wrap !important; }
    html[data-theme] .profile-current-field .input { flex-basis:calc(100% - 100px) !important; }
    html[data-theme] .tab-bar { gap:18px !important; overflow-x:auto; }
    html[data-theme] .tab-btn { white-space:nowrap; font-size:12.5px !important; }
    html[data-theme] .setup-cols { grid-template-columns:1fr !important; }
    html[data-theme] .maint-card .btn-pill { width:100%; }
  }
  @media (max-height:440px) {
    html[data-theme] .setup-window { height:388px; }
  }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms !important; transition-duration:.01ms !important; } }
</style>
</head>
<body>
  <canvas id="bg-ascii-canvas"></canvas>

  <div class="app-shell">
    <aside class="sidebar" aria-label="Primary navigation">
      <div class="sidebar-brand">
        <img id="brand-img" class="brand-icon" alt="TurboSparx" style="display:none;" onload="this.style.display='block';document.getElementById('brand-icon-fallback').style.display='none';var f=document.getElementById('app-favicon');if(f)f.href='/image.png';" onerror="this.style.display='none';document.getElementById('brand-icon-fallback').style.display='block';" />
        <span id="brand-icon-fallback" class="brand-icon icon-mask icon-brand" aria-hidden="true"></span>
        <div class="sidebar-brand-copy">
          <div class="brand-title">TurboSparx</div>
          <div class="brand-sub">Study workspace</div>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Workspace">
        <button id="btn-dashboard" class="nav-btn nav-dashboard active" type="button">
          <span class="icon-mask nav-icon icon-dashboard" aria-hidden="true"></span>
          <span>Dashboard</span>
        </button>
        <button id="btn-profiles-page" class="nav-btn nav-profiles" type="button">
          <span class="icon-mask nav-icon icon-profiles" aria-hidden="true"></span>
          <span>Profiles</span>
        </button>
        <button id="btn-usage-page" class="nav-btn nav-usage" type="button">
          <span class="icon-mask nav-icon icon-usage" aria-hidden="true"></span>
          <span>Usage</span>
        </button>
      </nav>

      <div class="sidebar-spacer"></div>
      <div class="sidebar-status">
        <span class="dot"></span>
        <span>Saved on this PC</span>
      </div>
      <button id="btn-settings" class="nav-btn nav-settings sidebar-settings" type="button">
        <span class="icon-mask nav-icon icon-settings" aria-hidden="true"></span>
        <span>Settings</span>
      </button>
    </aside>

    <main class="main-content">
      <header class="page-header">
        <div class="page-heading-group">
          <div class="page-eyebrow" hidden></div>
          <h1 id="page-heading">Dashboard</h1>
          <p id="page-description">Manage profiles, connect a model and start a study session.</p>
        </div>
        <div class="page-header-actions">
          <div id="top-credits-pill" class="header-metric" title="Credits used this session">
            <span class="dot"></span>
            <strong id="top-credits-text">0.0 cr</strong>
            <small>this session</small>
          </div>
        </div>
      </header>

      <div class="page-content">
        <section id="dashboard-page" class="dashboard-page active">
          <div id="recent-activity-wrap">
            <div class="card-head">
              <div class="card-title">Recent sessions</div>
            </div>
            <div id="recent-activity-row" class="activity-row"><div class="activity-empty">Your recent sessions will appear here.</div></div>
          </div>

          <div class="card session-card">
            <div class="card-head">
              <div>
                <div class="card-title">Session setup</div>
                <div class="card-sub">Choose a profile and check your Sparx details before you start.</div>
              </div>
            </div>

            <div class="form-grid">
              <div class="field span-2">
                <label class="label" for="f-profile-name">Active profile</label>
                <div class="profile-current-field">
                  <span id="f-profile-avatar" class="profile-current-avatar" aria-hidden="true"><span class="icon-mask icon-profile-title"></span><span id="f-profile-avatar-text"></span></span>
                  <input id="f-profile-name" class="input" type="text" placeholder="No active profile" readonly aria-readonly="true" />
                  <button id="btn-dashboard-manage-profiles" class="btn-pill btn-soft" type="button">Manage profiles</button>
                </div>
              </div>

              <div class="field">
                <label class="label" for="f-school">School</label>
                <input id="f-school" class="input" type="text" placeholder="e.g. Tauheedul Islam Boys" autocomplete="organization" />
                <div class="field-error" id="err-school"></div>
              </div>

              <div class="field">
                <label class="label" for="f-username">Sparx username</label>
                <input id="f-username" class="input" type="text" placeholder="Username" autocomplete="username" />
                <div class="field-error" id="err-username"></div>
              </div>

              <div class="field">
                <label class="label" for="f-password">Sparx password</label>
                <div class="input-wrap has-actions">
                  <input id="f-password" class="input" type="password" placeholder="Password" autocomplete="current-password" />
                  <div class="input-actions">
                    <button id="btn-toggle-pass" class="input-action-btn" type="button">Show</button>
                  </div>
                </div>
                <div class="field-error" id="err-password"></div>
              </div>

              <div class="field">
                <label class="label" for="f-delay">Answer delay (seconds)</label>
                <input id="f-delay" class="input" type="number" min="0" max="60" step="1" value="2" />
                <div class="field-error" id="err-delay"></div>
              </div>

              <div class="field span-2">
                <span class="label">AI provider</span>
                <button id="btn-open-key-settings" class="key-status-box" type="button">
                  <span class="key-status-left">
                    <span id="key-dot" class="dot" style="background: var(--coral);"></span>
                    <span id="key-status-text"><span class="skel skel-line" style="display:inline-block; width:96px; vertical-align:middle;"></span></span>
                  </span>
                  <span class="key-status-action">Change</span>
                </button>
              </div>
            </div>

            <div class="sub-grid">
              <div class="styles-box dashboard-ai-card">
                <div class="dashboard-ai-top">
                  <div>
                    <div class="styles-head">AI assistant</div>
                    <div id="dashboard-ai-provider" class="dashboard-ai-provider">Not connected</div>
                  </div>
                  <span id="dashboard-ai-status" class="status-chip status-off">Setup needed</span>
                </div>
                <div id="dashboard-ai-model" class="dashboard-ai-model">Add an API key in Settings to choose a model.</div>
                <div id="dashboard-ai-models" class="dashboard-ai-models" aria-label="Fallback order preview"></div>
                <button id="btn-open-model-settings" class="dashboard-ai-manage" type="button">AI settings <span aria-hidden="true">&rarr;</span></button>
              </div>

              <div class="session-box">
                <div class="styles-head">Session options</div>
                <div id="resume-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Resume previous</div>
                    <div id="resume-sub">0 solved</div>
                  </div>
                  <div id="resume-switch" class="switch"></div>
                </div>
                <div id="bookwork-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Track bookwork codes</div>
                    <div id="bookwork-sub">Save answers and download a text file</div>
                  </div>
                  <div id="bookwork-switch" class="switch on"></div>
                </div>
              </div>
            </div>

            <div class="footer-bar">
              <div class="footer-actions">
                <button id="btn-save-profile" class="btn-pill btn-soft" type="button" disabled>Save changes</button>
                <button id="btn-manage-profiles" class="btn-pill btn-dark" type="button" hidden>Profiles</button>
                <span id="toast" class="toast"></span>
              </div>
              <span id="dashboard-validation-hint" class="validation-hint" role="status"></span>
              <button id="btn-launch" class="btn-launch" type="button" disabled><span class="icon-mask button-icon icon-launch" aria-hidden="true"></span><span>Start session</span><span class="launch-arrow" aria-hidden="true">&rarr;</span></button>
            </div>
          </div>
        </section>

        <section id="profiles-page" class="profiles-page">
          <div class="card profiles-card">
            <div class="card-head">
              <div>
                <div class="card-title">Saved profiles</div>
                <div class="card-sub">The active profile is used on the dashboard. Select another to switch.</div>
              </div>
              <button id="btn-new-profile-page" class="btn-pill btn-dark" type="button">New profile</button>
            </div>

            <div id="profile-create-panel" class="profile-create-panel" hidden>
              <div class="profile-create-head">
                <div>
                  <div id="profile-create-title" class="card-title">Create your first profile</div>
                  <div id="profile-create-hint" class="card-sub">All fields are required. You can edit these details later.</div>
                </div>
                <button id="btn-cancel-profile-create" class="btn-pill btn-soft" type="button">Cancel</button>
              </div>
              <div class="profile-create-grid">
                <div class="field"><label class="label" for="new-profile-name">Profile name</label><input id="new-profile-name" class="input" type="text" maxlength="64" placeholder="e.g. School account" autocomplete="off" required /><div class="field-error" id="err-new-profile-name"></div></div>
                <div class="field"><label class="label" for="new-profile-school">School name</label><input id="new-profile-school" class="input" type="text" placeholder="School or organisation" autocomplete="organization" required /><div class="field-error" id="err-new-profile-school"></div></div>
                <div class="field"><label class="label" for="new-profile-username">Sparx username</label><input id="new-profile-username" class="input" type="text" placeholder="Username" autocomplete="username" required /><div class="field-error" id="err-new-profile-username"></div></div>
                <div class="field"><label class="label" for="new-profile-password">Sparx password</label><input id="new-profile-password" class="input" type="password" placeholder="Password" autocomplete="new-password" required /><div class="field-error" id="err-new-profile-password"></div></div>
              </div>
              <div class="profile-create-footer"><span id="profile-create-message" class="toast"></span><button id="btn-create-profile" class="btn-pill btn-dark" type="button" disabled>Create profile</button></div>
            </div>

            <div id="profile-active-section" class="profile-active-card is-empty">
              <div class="profile-active-head">
                <span class="profile-active-kicker">Active profile</span>
              </div>
              <div id="profile-selected-strip" class="profile-selected-strip">
                <div class="profile-selected-main">
                  <span id="profile-page-avatar" class="profile-selected-avatar" aria-hidden="true"><span class="icon-mask icon-profile-title"></span></span>
                  <div class="profile-selected-copy">
                    <div id="profile-page-summary" class="profile-selected-title">No active profile</div>
                    <div id="profile-page-meta" class="profile-selected-meta">Create a profile or choose one from the list below.</div>
                  </div>
                </div>
                <div class="profile-selected-actions">
                  <button id="btn-delete-profile-page" class="btn-pill btn-danger" type="button" disabled>Delete</button>
                  <button id="btn-open-dashboard-profile" class="btn-pill btn-soft" type="button" disabled>Open on dashboard</button>
                </div>
              </div>
            </div>

            <div id="profile-other-section">
              <div class="profile-list-head"><span>Other profiles</span><span id="profile-other-count" class="model-note"></span></div>
              <div id="profile-search-wrap" class="search-wrap"><input id="profile-search-page" class="search-input" type="text" placeholder="Search profiles..." /></div>
              <div id="profile-list-page" class="profile-list"></div>
            </div>
          </div>
        </section>

        <div id="usage-page" class="usage-page">
          <div class="card usage-stats-card">
            <div class="usage-grid">
              <div class="usage-stat"><div class="usage-lbl">Tokens used</div><div id="page-u-tokens" class="usage-val">0</div><div id="page-u-inout" class="usage-sub">0 input / 0 output</div></div>
              <div class="usage-stat"><div class="usage-lbl">API requests</div><div id="page-u-calls" class="usage-val">0</div><div class="usage-sub">Sent to your provider</div></div>
              <div class="usage-stat"><div class="usage-lbl">Cache hits</div><div id="page-u-cache" class="usage-val">0</div><div class="usage-sub">Answers reused locally</div></div>
              <div class="usage-stat"><div class="usage-lbl">Tokens saved</div><div id="page-u-saved" class="usage-val">0</div><div class="usage-sub">Estimated from cache</div></div>
            </div>
          </div>
          <div class="card">
            <div class="card-head"><div class="card-title">Daily token usage</div></div>
            <div id="usage-chart" class="usage-chart"><div class="usage-empty">Usage history will appear after your first request.</div></div>
          </div>
          <div class="card">
            <div class="card-head">
              <div><div class="card-title">AI providers</div><div class="card-sub">Providers with a saved API key.</div></div>
              <button id="btn-open-settings-from-usage" class="btn-pill btn-soft" type="button">Manage</button>
            </div>
            <div id="usage-provider-list" class="provider-status-list"><div class="provider-status-empty">No AI provider connected yet.</div></div>
          </div>
        </div>

        <!-- Settings Page -->
        <div id="settings-page" class="settings-page" aria-labelledby="settings-title">
          <div class="card settings-card">
            <div class="modal-head">
              <div>
                <div id="settings-title" class="card-title">Settings</div>
                <div class="card-sub">AI provider, usage limits, browser and app storage.</div>
              </div>
              <button id="btn-close-settings" class="close-btn" type="button" aria-label="Return to dashboard">&times;</button>
            </div>

            <div class="tab-bar" role="tablist">
              <button id="tab-btn-api" class="tab-btn active" type="button" data-tab="api" role="tab">AI &amp; Usage</button>
              <button id="tab-btn-themes" class="tab-btn" type="button" data-tab="themes" role="tab">Appearance</button>
              <button id="tab-btn-storage" class="tab-btn" type="button" data-tab="storage" role="tab">Storage &amp; Reset</button>
            </div>

            <!-- TAB 1: AI & USAGE -->
            <div id="tab-pane-api" class="tab-pane active">
              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">AI provider</div>
                  <div class="section-desc">Choose a provider and connect its API key. Keys are stored locally in encrypted form.</div>
                </div>
                <div class="provider-grid">
                  <div class="field">
                    <label class="label" for="f-provider">Provider</label>
                    <select id="f-provider" class="input"><option value="gemini">Google Gemini</option><option value="openai">OpenAI API</option><option value="deepseek">DeepSeek</option></select>
                  </div>
                  <div class="field">
                    <label class="label" for="f-apikey">API key <span id="key-storage-badge" class="sec-badge">Stored securely</span></label>
                    <div class="input-wrap has-actions">
                      <input id="f-apikey" class="input" type="password" placeholder="Paste your provider API key..." />
                      <div class="input-actions">
                        <button id="btn-toggle-key" class="input-action-btn" type="button">Show</button>
                        <button id="btn-clear-key" class="input-action-btn input-action-danger" type="button">Clear</button>
                      </div>
                    </div>
                    <div id="key-masked-hint" class="hint-small">This is separate from a ChatGPT or Gemini app subscription.</div>
                  </div>
                </div>
                <div class="verify-row">
                  <div id="provider-key-status" class="hint-small">No provider checked yet.</div>
                  <button id="btn-discover-models" class="btn-pill btn-soft" type="button">Verify &amp; load models</button>
                </div>

                <section class="model-manager-panel" aria-label="Available AI models">
                  <div class="model-manager-heading">
                    <div>
                      <div class="styles-head">Available models</div>
                      <div id="model-provider-caption" class="model-note">Verify a key to load this provider's models.</div>
                    </div>
                    <input id="model-search" class="search-input model-search" type="search" placeholder="Search models..." aria-label="Search available models" />
                  </div>
                  <div class="model-manager-controls">
                    <div class="model-filter-row" role="group" aria-label="Filter models by access tier">
                      <button class="model-filter active" type="button" data-model-tier-filter="all" aria-pressed="true">All</button>
                      <button class="model-filter" type="button" data-model-tier-filter="free" aria-pressed="false">Free</button>
                      <button class="model-filter" type="button" data-model-tier-filter="paid" aria-pressed="false">Paid</button>
                    </div>
                    <span class="model-manager-hint">Sorted automatically: free, vision, newest</span>
                  </div>
                  <div class="model-list" id="model-list">
                    <div class="model-note model-empty">Connect a provider key to see its models.</div>
                  </div>
                </section>
              </section>

              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Usage limits</div>
                  <div class="section-desc">Optional limits for each study session. Set a cap to 0 to turn it off.</div>
                </div>
                <div class="form-grid">
                  <div class="field">
                    <label class="label" for="f-token-cap">Token cap per session</label>
                    <input id="f-token-cap" class="input" type="number" min="0" step="10000" placeholder="e.g. 500000" />
                    <div class="cap-presets">
                      <button class="chip-btn" type="button" data-tok="0">Unlimited</button>
                      <button class="chip-btn" type="button" data-tok="100000">100k</button>
                      <button class="chip-btn" type="button" data-tok="500000">500k</button>
                      <button class="chip-btn" type="button" data-tok="1000000">1M</button>
                    </div>
                  </div>
                  <div class="field">
                    <label class="label" for="f-spend-cap">Spending cap (USD)</label>
                    <input id="f-spend-cap" class="input" type="number" min="0" step="0.05" placeholder="e.g. 1.00" />
                    <div class="cap-presets">
                      <button class="chip-btn" type="button" data-usd="0">Off</button>
                      <button class="chip-btn" type="button" data-usd="0.25">$0.25</button>
                      <button class="chip-btn" type="button" data-usd="1.00">$1.00</button>
                      <button class="chip-btn" type="button" data-usd="5.00">$5.00</button>
                    </div>
                  </div>
                </div>
                <div class="field cap-action-field">
                  <label class="label" for="f-cap-action">When a cap is reached</label>
                  <select id="f-cap-action" class="input">
                    <option value="pause">Pause the session</option>
                    <option value="stop">Stop the session</option>
                  </select>
                </div>

                <div class="usage-panel">
                  <div class="usage-panel-head">
                    <div>
                      <div class="usage-panel-title">Session usage</div>
                      <div class="usage-panel-sub">1 credit = 1,000 tokens reported by your provider.</div>
                    </div>
                    <div class="usage-panel-actions">
                      <button id="btn-reset-session-usage" class="btn-pill btn-soft" type="button">Reset session</button>
                      <button id="btn-reset-all-usage" class="btn-pill btn-danger" type="button">Reset all</button>
                    </div>
                  </div>
                  <div class="usage-grid">
                    <div class="usage-stat">
                      <div class="usage-lbl">Credits used</div>
                      <div id="u-credits" class="usage-val">0.00 cr</div>
                      <div id="u-calls" class="usage-sub">0 API calls</div>
                    </div>
                    <div class="usage-stat">
                      <div class="usage-lbl">Total tokens</div>
                      <div id="u-tokens" class="usage-val">0</div>
                      <div id="u-inout" class="usage-sub">0 in / 0 out</div>
                    </div>
                    <div class="usage-stat">
                      <div class="usage-lbl">Est. spend</div>
                      <div id="u-cost" class="usage-val">$0.0000</div>
                      <div id="u-lifetime" class="usage-sub">Lifetime: $0.0000</div>
                    </div>
                    <div class="usage-stat">
                      <div class="usage-lbl">Crop savings</div>
                      <div id="u-crop" class="usage-val">--</div>
                      <div class="usage-sub">Pixels trimmed</div>
                    </div>
                  </div>
                  <div class="cap-progress">
                    <div class="cap-progress-labels">
                      <span id="u-cap-label">No cap configured</span>
                      <span id="u-cap-pct">0%</span>
                    </div>
                    <div class="cap-bar-track"><div id="u-cap-fill" class="cap-bar-fill"></div></div>
                  </div>
                </div>
              </section>

              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Browser</div>
                  <div class="section-desc">The browser Sparx opens in. Microsoft Edge works out of the box.</div>
                </div>
                <div class="form-grid">
                  <div class="field">
                    <label class="label" for="f-browser">Preferred browser</label>
                    <select id="f-browser" class="input">
                      <option value="auto">Automatic (recommended)</option><option value="brave">Brave</option><option value="edge">Microsoft Edge</option>
                      <option value="chrome">Google Chrome</option><option value="firefox">Mozilla Firefox</option><option value="chromium">Playwright Chromium</option>
                    </select>
                    <div class="hint-small">Automatic uses the first usable browser you enable below.</div>
                  </div>
                  <div class="field">
                    <label class="label">Browser support</label>
                    <div class="browser-support-grid">
                      <label class="browser-support-option"><input id="support-edge" type="checkbox" checked /><span>Microsoft Edge</span></label>
                      <label class="browser-support-option"><input id="support-chrome" type="checkbox" /><span>Google Chrome</span></label>
                      <label class="browser-support-option"><input id="support-firefox" type="checkbox" /><span>Firefox</span></label>
                      <label class="browser-support-option"><input id="support-brave" type="checkbox" /><span>Brave</span></label>
                    </div>
                    <div class="hint-small">Only tick another browser if you want TurboSparx to download and use it.</div>
                  </div>
                </div>
              </section>

              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Question HUD</div>
                  <div class="section-desc">The small progress panel shown on screen while a session is running.</div>
                </div>
                <div class="form-grid">
                  <div class="field">
                    <label class="label" for="f-layout">Position</label>
                    <select id="f-layout" class="input"><option value="top-wide">Top - Long</option><option value="side">Side panel</option><option value="corner">Corner</option><option value="island">Floating island</option></select>
                    <div class="hint-small">Applies when the next session starts.</div>
                  </div>
                  <div class="toggle-input-row">
                    <div>
                      <b>Smart Save</b>
                      <div class="model-note">Uses the fastest suitable text model for written questions and a vision model when an image is detected.</div>
                    </div>
                    <input id="f-smart-save" type="checkbox" checked />
                  </div>
                </div>
              </section>
            </div>

            <!-- TAB 2: APPEARANCE -->
            <div id="tab-pane-themes" class="tab-pane">
              <div class="x3-appearance">
                <div class="x3-kicker">App workspace</div>
                <div class="x3-appearance-title">X3 Carbon</div>
                <p class="x3-appearance-desc">A calm dark workspace built for focus: near-black surfaces, fine borders and restrained colour for what matters.</p>
                <div class="x3-palette" aria-hidden="true">
                  <i style="background:#070708;"></i><i style="background:#1e1e22;"></i><i style="background:#22d3ee;"></i><i style="background:#60a5fa;"></i><i style="background:#4ade80;"></i><i style="background:#f87171;"></i>
                </div>
                <p class="x3-appearance-note">The workspace theme is always X3 Carbon. To change the question HUD style or position, open <b>AI &amp; Usage</b> in this tab bar.</p>
              </div>
            </div>

            <!-- TAB 3: STORAGE & RESET -->
            <div id="tab-pane-storage" class="tab-pane">
              <div class="storage-panel">
                <div class="storage-head">
                  <div>
                    <div class="storage-label">Downloads &amp; cache</div>
                    <div class="storage-total"><b id="storage-total-size">--</b> can be freed</div>
                    <div class="storage-sub">TurboSparx downloads, browser data and cached AI answers.</div>
                  </div>
                  <button id="btn-refresh-storage" class="btn-pill btn-soft" type="button">Recalculate</button>
                </div>

                <details class="storage-details">
                  <summary>See what gets removed and kept</summary>
                  <div class="storage-details-body">
                    <div class="storage-section-label">Removed by Clear downloads &amp; cache</div>
                    <div id="storage-list" class="storage-list"><div class="model-note">Calculating sizes...</div></div>
                    <div class="storage-section-label">Kept safe</div>
                    <div id="storage-kept-list" class="storage-list"></div>
                  </div>
                </details>

                <div class="maint-section-label">Maintenance</div>
                <div class="maint-card">
                  <div class="maint-copy">
                    <div class="maint-title">Clear downloads &amp; cache</div>
                    <div class="maint-desc">Frees space by removing downloads, browser data and cached answers. TurboSparx restarts and downloads fresh copies. Profiles, keys and usage history stay.</div>
                  </div>
                  <button id="btn-clear-cache" class="btn-pill btn-danger-outline" type="button">Clear &amp; re-download</button>
                </div>
                <div class="maint-card">
                  <div class="maint-copy">
                    <div class="maint-title">Setup wizard</div>
                    <div class="maint-desc">Walk through appearance, AI provider and browser choice again. Your profiles, keys and history stay.</div>
                  </div>
                  <button id="btn-rerun-wizard" class="btn-pill btn-soft" type="button">Run setup again</button>
                </div>
                <div class="maint-card is-danger">
                  <div class="maint-copy">
                    <div class="maint-title">Uninstall TurboSparx</div>
                    <div class="maint-desc">Closes TurboSparx and permanently deletes the whole app folder, including profiles, API keys, history and downloads. This cannot be undone.</div>
                  </div>
                  <button id="btn-uninstall-app" class="btn-pill btn-solid-danger" type="button">Uninstall</button>
                </div>
              </div>
            </div>

            <div class="modal-footer">
              <span id="settings-toast" class="toast"></span>
              <div class="modal-footer-actions">
                <button id="btn-cancel-settings" class="btn-pill btn-soft" type="button">Close</button>
                <button id="btn-save-settings" class="btn-pill btn-dark" type="button">Save changes</button>
              </div>
            </div>
          </div>
        </div>
      </div><!-- /.page-content -->
    </main>
  </div><!-- /.app-shell -->

  <!-- Interruptible AI Launch Animation Overlay -->
  <div id="launch-ai-overlay" class="ai-launch-backdrop" role="dialog" aria-modal="true">
    <div class="ai-launch-card">
      <div class="ai-orb-wrap">
        <div class="ai-orb-ring"></div>
        <div class="ai-wave"><span></span><span></span><span></span><span></span></div>
      </div>
      <div>
        <div style="font-size:16px; font-weight:600;">Starting your session...</div>
        <div style="font-size:12.5px; color:var(--muted); margin-top:4px;">Preparing the browser and AI assistant</div>
      </div>
      <div class="ai-launch-skeleton">
        <div class="skel skel-line" style="width:88%; margin:0 auto;"></div>
        <div class="skel skel-line" style="width:66%; margin:0 auto; height:9px;"></div>
      </div>
      <button id="btn-cancel-launch" class="btn-pill btn-danger" type="button">Cancel</button>
    </div>
  </div>

  <div id="activity-modal" class="activity-modal" role="dialog" aria-modal="true" aria-labelledby="activity-modal-title">
    <div class="activity-dialog">
      <div class="card-head">
        <div><div id="activity-modal-title" class="card-title">Study session</div><div id="activity-modal-sub" class="card-sub"></div></div>
        <button id="activity-modal-close" class="close-btn" type="button" aria-label="Close session details">&times;</button>
      </div>
      <pre id="activity-modal-detail" class="activity-detail-list"></pre>
    </div>
  </div>

  <div id="secret-accent-modal" role="dialog" aria-modal="true" aria-labelledby="secret-accent-title">
    <div class="secret-dialog">
      <div class="card-head">
        <div><div id="secret-accent-title" class="card-title">Hidden colour lab</div><div class="card-sub">Choose a custom accent colour.</div></div>
        <button id="secret-close" class="close-btn" type="button" aria-label="Close colour lab">&times;</button>
      </div>
      <div id="hsv-sv" class="hsv-sv"><div id="hsv-cursor" class="hsv-cursor" style="left:100%;top:0;"></div></div>
      <label class="label" for="hsv-hue" style="display:block;margin-top:12px;">Hue</label>
      <input id="hsv-hue" type="range" min="0" max="360" value="0" style="width:100%;" />
      <div class="secret-input-row"><input id="secret-hex" class="input" value="#ffffff" aria-label="Hex colour" placeholder="#RRGGBB" /><input id="secret-rgb" class="input" value="rgb(255, 255, 255)" aria-label="RGB colour" placeholder="RGB" /></div>
      <div class="secret-actions"><button id="secret-reset" class="btn-pill btn-soft" type="button">Reset</button><div class="secret-action-group"><button id="secret-rainbow" class="btn-pill btn-soft" type="button">Rainbow</button><button id="secret-apply" class="btn-pill btn-dark" type="button">Apply</button></div></div>
    </div>
  </div>

  <!-- First-time setup wizard: same 624 x 388 frame as the installer splash -->
  <div id="setup-wizard" class="setup-backdrop" role="dialog" aria-modal="true" aria-labelledby="setup-wizard-title">
    <div class="setup-window" id="setup-window">
      <div class="setup-head">
        <div class="setup-brand">
          <span class="setup-brand-tile" aria-hidden="true"><span class="icon-mask icon-brand"></span></span>
          <div>
            <div class="setup-kicker">Quick setup</div>
            <div class="setup-brand-name" id="setup-wizard-title">TurboSparx</div>
          </div>
        </div>
        <div class="setup-step-count">Step <b id="setup-step-now">1</b> of <span id="setup-step-total">5</span></div>
      </div>
      <div class="setup-pips" id="setup-pips" aria-hidden="true"></div>
      <div class="setup-body" id="setup-body">

        <section class="setup-step active" data-setup-step="welcome">
          <h2 class="setup-title">Welcome to TurboSparx</h2>
          <p class="setup-lede">Set up your study workspace in about a minute. Skip anything you like and change it later in Settings.</p>
          <div class="setup-tiles">
            <div class="setup-tile"><div class="setup-tile-k">01</div><div class="setup-tile-t">HUD style</div><div class="setup-tile-d">Choose how the question panel looks and where it sits.</div></div>
            <div class="setup-tile"><div class="setup-tile-k">02</div><div class="setup-tile-t">AI provider</div><div class="setup-tile-d">Connect a key for Google Gemini, OpenAI or DeepSeek.</div></div>
            <div class="setup-tile"><div class="setup-tile-k">03</div><div class="setup-tile-t">Browser</div><div class="setup-tile-d">Edge works out of the box. Add another if you prefer.</div></div>
          </div>
          <p class="setup-privacy">Everything stays on this PC. API keys are stored locally in encrypted form.</p>
        </section>

        <section class="setup-step" data-setup-step="theme">
          <h2 class="setup-title">Appearance</h2>
          <p class="setup-lede">Choose how the question HUD looks during a study session.</p>
          <div class="setup-cols">
            <div class="setup-stack">
              <div class="setup-field">
                <label for="setup-theme">HUD style</label>
                <select id="setup-theme" class="setup-select">
                  <option value="opencode-dark">X3 Carbon (recommended)</option>
                  <option value="pitch">Pitch</option>
                  <option value="dark">OKLCH Dark</option>
                  <option value="light">OKLCH Light</option>
                  <option value="bw-ascii">Dynamic ASCII</option>
                  <option value="bw-ascii-inverted">Dynamic ASCII Inverted</option>
                  <option value="cyber-mint">Cyber Mint</option>
                </select>
              </div>
              <div class="setup-field">
                <div class="setup-field-label">Position</div>
                <div class="setup-layout-grid" id="setup-layout-grid" role="group" aria-label="Question HUD position">
                  <button class="setup-layout-btn" type="button" data-layout="top-wide"><span class="setup-layout-glyph"></span>Top - Long</button>
                  <button class="setup-layout-btn" type="button" data-layout="side"><span class="setup-layout-glyph"></span>Side panel</button>
                  <button class="setup-layout-btn" type="button" data-layout="corner"><span class="setup-layout-glyph"></span>Corner</button>
                  <button class="setup-layout-btn" type="button" data-layout="island"><span class="setup-layout-glyph"></span>Floating island</button>
                </div>
              </div>
            </div>
            <div class="setup-hud-preview" id="setup-hud-preview" data-layout="corner" aria-label="Question HUD preview">
              <div class="setup-hud-card" id="setup-hud-card">
                <div class="setup-hud-top"><span class="setup-hud-dot" id="setup-hud-dot"></span><span class="setup-hud-title" id="setup-hud-title">Solving question 3</span></div>
                <div class="setup-hud-sub" id="setup-hud-sub">gemini-3.8-flash · 42 tokens</div>
                <div class="setup-hud-bar"><span id="setup-hud-bar-fill"></span></div>
                <div class="setup-hud-actions">
                  <span class="setup-hud-btn" id="setup-hud-pause">Pause</span>
                  <span class="setup-hud-btn" id="setup-hud-stop">Stop</span>
                </div>
              </div>
              <div class="setup-hud-caption">Live preview</div>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="provider">
          <div class="setup-provider-tabs" role="tablist" aria-label="AI provider">
            <button class="setup-provider-btn active" type="button" data-setup-provider="gemini">Google Gemini <small>Recommended</small></button>
            <button class="setup-provider-btn" type="button" data-setup-provider="openai">OpenAI API</button>
            <button class="setup-provider-btn" type="button" data-setup-provider="deepseek">DeepSeek</button>
          </div>
          <div class="setup-cols">
            <div class="setup-tutorial">
              <div class="setup-tutorial-head">
                <span class="setup-tutorial-title" id="setup-tutorial-kicker">How to get a Gemini key</span>
                <a class="setup-ext" id="setup-tutorial-link" href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">aistudio.google.com/apikey</a>
              </div>
              <ol id="setup-tutorial-steps"></ol>
              <div class="setup-tutorial-note" id="setup-tutorial-note"></div>
            </div>
            <div class="setup-field">
              <label for="setup-apikey" id="setup-key-label">API key</label>
              <div class="setup-key-row">
                <input id="setup-apikey" class="setup-input" type="password" placeholder="Paste your API key..." autocomplete="off" spellcheck="false" />
                <button id="setup-key-toggle" class="setup-eye" type="button">Show</button>
              </div>
              <div id="setup-key-status" class="setup-status">Keys are stored locally in encrypted form on this Windows account.</div>
              <div id="setup-key-saved" class="setup-saved-note"></div>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="browser">
          <h2 class="setup-title">Browser</h2>
          <p class="setup-lede">Sparx opens in a browser window that TurboSparx controls.</p>
          <div class="setup-cols">
            <div class="setup-field">
              <label for="setup-browser">Preferred browser</label>
              <select id="setup-browser" class="setup-select">
                <option value="auto">Automatic (recommended)</option>
                <option value="edge">Microsoft Edge</option>
                <option value="chrome">Google Chrome</option>
                <option value="firefox">Mozilla Firefox</option>
                <option value="brave">Brave</option>
                <option value="chromium">Playwright Chromium</option>
              </select>
              <p class="setup-note">Automatic uses the first usable browser you enable. Edge is already installed on most Windows PCs.</p>
            </div>
            <div class="setup-field">
              <div class="setup-field-label">Enabled browsers</div>
              <div class="setup-support-grid">
                <label class="setup-support"><input id="setup-support-edge" type="checkbox" checked /><span>Microsoft Edge</span></label>
                <label class="setup-support"><input id="setup-support-chrome" type="checkbox" /><span>Google Chrome</span></label>
                <label class="setup-support"><input id="setup-support-firefox" type="checkbox" /><span>Mozilla Firefox</span></label>
                <label class="setup-support"><input id="setup-support-brave" type="checkbox" /><span>Brave</span></label>
              </div>
              <p class="setup-note">Extra browsers download the next time setup runs.</p>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="done">
          <h2 class="setup-title">You're all set</h2>
          <p class="setup-lede">Review your choices, then finish and create your first Sparx profile.</p>
          <div class="setup-summary" id="setup-summary"></div>
          <p class="setup-note">You can change any of this later in Settings.</p>
        </section>
      </div>
      <div class="setup-foot">
        <button id="setup-skip" class="setup-link" type="button">Skip setup</button>
        <span id="setup-foot-note" class="setup-foot-note"></span>
        <div class="setup-foot-actions">
          <button id="setup-back" class="btn-pill btn-soft" type="button">Back</button>
          <button id="setup-next" class="btn-pill btn-dark" type="button">Get started</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Maintenance confirmation dialog (Clear downloads & cache / Uninstall) -->
  <div id="maint-modal" class="maint-backdrop" role="dialog" aria-modal="true" aria-labelledby="maint-title">
    <div class="maint-dialog">
      <div class="setup-kicker" id="maint-kicker">Confirm action</div>
      <h2 class="setup-title" id="maint-title"></h2>
      <p class="maint-dialog-desc" id="maint-desc"></p>
      <ul class="maint-dialog-list" id="maint-list"></ul>
      <div class="maint-confirm-wrap" id="maint-confirm-wrap" hidden>
        <label class="setup-field-label" for="maint-confirm-input">Type UNINSTALL to confirm</label>
        <input id="maint-confirm-input" class="setup-input" type="text" autocomplete="off" spellcheck="false" placeholder="UNINSTALL" />
      </div>
      <div id="maint-error" class="maint-error"></div>
      <div class="maint-actions" id="maint-actions-row">
        <button id="maint-cancel" class="btn-pill btn-soft" type="button">Cancel</button>
        <button id="maint-confirm" class="btn-pill btn-solid-danger" type="button">Confirm</button>
      </div>
      <div class="maint-closing" id="maint-closing" hidden>
        <div class="maint-closing-head"><span class="maint-spinner" aria-hidden="true"></span><span class="maint-closing-title" id="maint-closing-kicker">Please wait</span></div>
        <p class="maint-dialog-desc" id="maint-closing-desc"></p>
      </div>
    </div>
  </div>

<script>
  const ASCII_LIGHT_SVG    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='90' height='56'%3E%3Crect width='90' height='56' fill='%23f7f7f7'/%3E%3Ctext x='4' y='15' font-family='monospace' font-size='11' fill='%23181818' fill-opacity='0.34'%3E.%20:%20+%20*%20#%20%25%20@%3C/text%3E%3Ctext x='6' y='32' font-family='monospace' font-size='11' fill='%23181818' fill-opacity='0.26'%3E/%20-%20%3D%20:%20.%20+%20*%3C/text%3E%3Ctext x='2' y='49' font-family='monospace' font-size='11' fill='%23181818' fill-opacity='0.32'%3E%23%20*%20.%20%5C%20:%20%25%20+%3C/text%3E%3C/svg%3E")`;
  const ASCII_DARK_SVG     = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='90' height='56'%3E%3Crect width='90' height='56' fill='%23141414'/%3E%3Ctext x='4' y='15' font-family='monospace' font-size='11' fill='%23f5f5f5' fill-opacity='0.36'%3E.%20:%20+%20*%20#%20%25%20@%3C/text%3E%3Ctext x='6' y='32' font-family='monospace' font-size='11' fill='%23f5f5f5' fill-opacity='0.26'%3E/%20-%20%3D%20:%20.%20+%20*%3C/text%3E%3Ctext x='2' y='49' font-family='monospace' font-size='11' fill='%23f5f5f5' fill-opacity='0.34'%3E%23%20*%20.%20%5C%20:%20%25%20+%3C/text%3E%3C/svg%3E")`;
  const GRAPHITE_LIGHT_SVG = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.18'/%3E%3Ccircle cx='18' cy='22' r='1.3' fill='%23111' opacity='0.35'/%3E%3Ccircle cx='58' cy='46' r='1.0' fill='%23111' opacity='0.28'/%3E%3Ccircle cx='95' cy='25' r='1.4' fill='%23111' opacity='0.32'/%3E%3Ccircle cx='38' cy='92' r='1.2' fill='%23111' opacity='0.30'/%3E%3Ccircle cx='88' cy='88' r='1.1' fill='%23111' opacity='0.35'/%3E%3C/svg%3E")`;
  const GRAPHITE_DARK_SVG  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.22'/%3E%3Ccircle cx='18' cy='22' r='1.3' fill='%23fff' opacity='0.34'/%3E%3Ccircle cx='58' cy='46' r='1.0' fill='%23fff' opacity='0.26'/%3E%3Ccircle cx='95' cy='25' r='1.4' fill='%23fff' opacity='0.30'/%3E%3Ccircle cx='38' cy='92' r='1.2' fill='%23fff' opacity='0.28'/%3E%3Ccircle cx='88' cy='88' r='1.1' fill='%23fff' opacity='0.34'/%3E%3C/svg%3E")`;
  const GRAIN_SVG          = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23n)' opacity='0.24'/%3E%3C/svg%3E")`;
  const CONTOUR_LIGHT_SVG  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23111' stroke-opacity='0.24' stroke-width='1.2'/%3E%3Cpath d='M-10 52 C 25 32, 68 72, 112 45 C 132 34, 145 43, 155 52' stroke='%23111' stroke-opacity='0.20' stroke-width='1.1'/%3E%3Cpath d='M-10 78 C 28 60, 70 92, 115 70 C 134 62, 145 70, 155 78' stroke='%23111' stroke-opacity='0.24' stroke-width='1.2'/%3E%3Cellipse cx='44' cy='32' rx='18' ry='10' stroke='%23111' stroke-opacity='0.22' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const CONTOUR_DARK_SVG   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23fff' stroke-opacity='0.25' stroke-width='1.2'/%3E%3Cpath d='M-10 52 C 25 32, 68 72, 112 45 C 132 34, 145 43, 155 52' stroke='%23fff' stroke-opacity='0.20' stroke-width='1.1'/%3E%3Cpath d='M-10 78 C 28 60, 70 92, 115 70 C 134 62, 145 70, 155 78' stroke='%23fff' stroke-opacity='0.25' stroke-width='1.2'/%3E%3Cellipse cx='44' cy='32' rx='18' ry='10' stroke='%23fff' stroke-opacity='0.22' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const SQGRID_LIGHT_SVG   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.4' height='2.4' fill='%23111' fill-opacity='0.28'/%3E%3C/svg%3E")`;
  const SQGRID_DARK_SVG    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.4' height='2.4' fill='%23fff' fill-opacity='0.28'/%3E%3C/svg%3E")`;

  const THEME_PRESETS = [
    {
      id: 'bw-ascii', group: 'bw', name: 'Dynamic ASCII', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.975 0 0)', bgImg: ASCII_LIGHT_SVG, bgSize: '90px 56px',
      text: 'oklch(0.14 0 0)', pillBg: 'oklch(0.99 0 0 / 0.80)',
      dots: ['oklch(0.14 0 0)', 'oklch(0.45 0 0)', 'oklch(0.70 0 0)']
    },
    {
      id: 'bw-ascii-inverted', group: 'bw', name: 'Dynamic ASCII Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.11 0 0)', bgImg: ASCII_DARK_SVG, bgSize: '90px 56px',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.82)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.68 0 0)', 'oklch(0.42 0 0)']
    },
    {
      id: 'bw-graphite', group: 'bw', name: 'Speckled Graphite', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.94 0 0)', bgImg: GRAPHITE_LIGHT_SVG + ', linear-gradient(135deg in oklch, oklch(0.97 0 0), oklch(0.90 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.16 0 0)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.18 0 0)', 'oklch(0.42 0 0)', 'oklch(0.68 0 0)']
    },
    {
      id: 'bw-graphite-inverted', group: 'bw', name: 'Speckled Graphite Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.145 0 0)', bgImg: GRAPHITE_DARK_SVG + ', linear-gradient(135deg in oklch, oklch(0.18 0 0), oklch(0.11 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.80)',
      dots: ['oklch(0.95 0 0)', 'oklch(0.66 0 0)', 'oklch(0.38 0 0)']
    },
    {
      id: 'bw-grainy-gradient', group: 'bw', name: 'Grainy Gradients', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.93 0 0)', bgImg: GRAIN_SVG + ', radial-gradient(120% 100% at 15% 15% in oklch, oklch(0.99 0 0), oklch(0.82 0 0), oklch(0.95 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.16 0 0)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.16 0 0)', 'oklch(0.46 0 0)', 'oklch(0.75 0 0)']
    },
    {
      id: 'bw-grainy-gradient-inverted', group: 'bw', name: 'Grainy Gradients Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.13 0 0)', bgImg: GRAIN_SVG + ', radial-gradient(120% 100% at 85% 15% in oklch, oklch(0.32 0 0), oklch(0.10 0 0), oklch(0.20 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.80)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.64 0 0)', 'oklch(0.35 0 0)']
    },
    {
      id: 'bw-contours', group: 'bw', name: 'Contour Lines', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.98 0 0)', bgImg: CONTOUR_LIGHT_SVG, bgSize: '140px 90px',
      text: 'oklch(0.15 0 0)', pillBg: 'oklch(0.99 0 0 / 0.82)',
      dots: ['oklch(0.15 0 0)', 'oklch(0.45 0 0)', 'oklch(0.72 0 0)']
    },
    {
      id: 'bw-contours-inverted', group: 'bw', name: 'Contour Lines Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.125 0 0)', bgImg: CONTOUR_DARK_SVG, bgSize: '140px 90px',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.82)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.65 0 0)', 'oklch(0.38 0 0)']
    },
    {
      id: 'bw-square-grid', group: 'bw', name: 'Square Dot Grids', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.98 0 0)', bgImg: SQGRID_LIGHT_SVG, bgSize: '14px 14px',
      text: 'oklch(0.15 0 0)', pillBg: 'oklch(0.99 0 0 / 0.82)',
      dots: ['oklch(0.15 0 0)', 'oklch(0.45 0 0)', 'oklch(0.72 0 0)']
    },
    {
      id: 'bw-square-grid-inverted', group: 'bw', name: 'Square Dot Grids Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.125 0 0)', bgImg: SQGRID_DARK_SVG, bgSize: '14px 14px',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.82)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.65 0 0)', 'oklch(0.38 0 0)']
    },
    {
      id: 'mini-dots', group: 'color', name: 'Mini Dots', mode: 'Light', isDark: false,
      bg: 'oklch(0.968 0.008 265)', bgImg: 'radial-gradient(oklch(0.20 0.025 272 / 0.14) 1.25px, transparent 1.25px)', bgSize: '12px 12px',
      text: 'oklch(0.20 0.025 272)', pillBg: 'oklch(0.99 0 0 / 0.82)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'mini-dots-inverted', group: 'color', name: 'Mini Dots Inverted', mode: 'Dark', isDark: true,
      bg: 'oklch(0.14 0.018 272)', bgImg: 'radial-gradient(oklch(0.98 0 0 / 0.15) 1.25px, transparent 1.25px)', bgSize: '12px 12px',
      text: 'oklch(0.96 0.006 270)', pillBg: 'oklch(0.18 0.02 272 / 0.84)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'light', group: 'color', name: 'OKLCH Light', mode: 'Light', isDark: false,
      bg: 'oklch(0.985 0.006 265)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 265), oklch(0.945 0.016 250))', bgSize: '100% 100%',
      text: 'oklch(0.20 0.025 272)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'dark', group: 'color', name: 'OKLCH Dark', mode: 'Dark', isDark: true,
      bg: 'oklch(0.15 0.02 272)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.13 0.02 272), oklch(0.20 0.03 268))', bgSize: '100% 100%',
      text: 'oklch(0.96 0.006 270)', pillBg: 'oklch(0.18 0.02 272 / 0.80)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'midnight-indigo', group: 'color', name: 'Midnight Indigo', mode: 'Dark', isDark: true,
      bg: 'oklch(0.15 0.045 268)', bgImg: 'radial-gradient(oklch(0.70 0.16 272 / 0.18) 1.2px, transparent 1.2px), linear-gradient(135deg in oklch, oklch(0.23 0.08 272), oklch(0.13 0.04 266))', bgSize: '14px 14px, 100% 100%',
      text: 'oklch(0.955 0.02 268)', pillBg: 'oklch(0.16 0.04 268 / 0.80)',
      dots: ['oklch(0.70 0.19 12)', 'oklch(0.69 0.18 275)', 'oklch(0.79 0.14 180)']
    },
    {
      id: 'nordic-frost', group: 'color', name: 'Nordic Frost', mode: 'Light', isDark: false,
      bg: 'oklch(0.95 0.015 245)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.98 0.01 245), oklch(0.91 0.03 235))', bgSize: '100% 100%',
      text: 'oklch(0.24 0.05 248)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.65 0.21 15)', 'oklch(0.62 0.18 255)', 'oklch(0.70 0.14 182)']
    },
    {
      id: 'matcha-cream', group: 'color', name: 'Matcha Cream', mode: 'Light', isDark: false,
      bg: 'oklch(0.96 0.014 130)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.98 0.01 125), oklch(0.92 0.028 140))', bgSize: '100% 100%',
      text: 'oklch(0.25 0.045 148)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.70 0.18 14)', 'oklch(0.68 0.16 158)', 'oklch(0.72 0.18 148)']
    },
    {
      id: 'cyber-mint', group: 'color', name: 'Cyber Mint', mode: 'Dark', isDark: true,
      bg: 'oklch(0.14 0.025 185)', bgImg: 'radial-gradient(oklch(0.78 0.16 168 / 0.18) 1.2px, transparent 1.2px), linear-gradient(135deg in oklch, oklch(0.20 0.045 178), oklch(0.12 0.022 188))', bgSize: '14px 14px, 100% 100%',
      text: 'oklch(0.96 0.025 178)', pillBg: 'oklch(0.14 0.025 185 / 0.80)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.78 0.13 205)', 'oklch(0.78 0.16 168)']
    },
    {
      id: 'rose-quartz', group: 'color', name: 'Rose Quartz', mode: 'Light', isDark: false,
      bg: 'oklch(0.96 0.014 350)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.985 0.01 350), oklch(0.925 0.028 338))', bgSize: '100% 100%',
      text: 'oklch(0.25 0.045 338)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.65 0.21 15)', 'oklch(0.64 0.22 308)', 'oklch(0.70 0.15 162)']
    },
    {
      id: 'sunset-ember', group: 'color', name: 'Sunset Ember', mode: 'Dark', isDark: true,
      bg: 'oklch(0.16 0.022 15)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.26 0.07 35), oklch(0.14 0.02 15))', bgSize: '100% 100%',
      text: 'oklch(0.96 0.015 48)', pillBg: 'oklch(0.16 0.022 15 / 0.80)',
      dots: ['oklch(0.68 0.21 16)', 'oklch(0.74 0.17 45)', 'oklch(0.84 0.16 84)']
    }
  ];
  const ALLOWED_THEME_IDS = new Set(['dark','light','bw-ascii','bw-ascii-inverted','cyber-mint','opencode-dark']);
  const retainedThemes = THEME_PRESETS.filter(theme => ALLOWED_THEME_IDS.has(theme.id));
  retainedThemes.push({ id:'pitch', group:'color', name:'Pitch', mode:'Dark · Flat', isDark:true,
    bg:'oklch(0.105 0 0)', bgImg:'none', bgSize:'100% 100%', text:'oklch(0.96 0 0)', pillBg:'oklch(0.17 0 0 / .9)',
    dots:['oklch(.96 0 0)','oklch(.65 0 0)','oklch(.30 0 0)'] });
  retainedThemes.push({ id:'opencode-dark', group:'color', name:'OpenCode Dark', mode:'Dark', isDark:true,
    bg:'#161616', bgImg:'linear-gradient(160deg, #1e1e1e 0%, #161616 46%, #0f0f0f 100%)', bgSize:'100% 100%',
    text:'#ededed', pillBg:'#1c1c1cd9', dots:['#637ef8','#7698fd','#6bd586'] });
  THEME_PRESETS.splice(0, THEME_PRESETS.length, ...retainedThemes);

  let state = {
    theme: 'opencode-dark',
    active_profile: '',
    profiles: {},
    firstRunProfileRequired: false,
    onboardingComplete: true,
    sessions: { default: { questions_solved: 0 }, profiles: {} },
    selectedModel: '',
    modelTierFilter: 'all',
    modelSearch: '',
    preferredBrowser: 'auto',
    browserSupport: ['edge'],
    recentActivity: [],
    aiConfig: { providers: {}, model_order: [], smart_save: true, layout: 'corner' },
    resume: false,
    trackBookwork: true,
    savedApiKey: '',
    keyInfo: { has_key: false, masked: '', storage: 'Not Configured' },
    usage: {
      token_cap: 0,
      spending_cap_usd: 0,
      cap_action: 'pause',
      last_session: { prompt_tokens: 0, output_tokens: 0, total_tokens: 0, credits: 0, cost_usd: 0, api_calls: 0, crop_samples: 0, crop_saved_pct_sum: 0 },
      lifetime: { prompt_tokens: 0, output_tokens: 0, total_tokens: 0, credits: 0, cost_usd: 0, api_calls: 0 }
    },
    launchCancelled: false
  };

  const asciiEngine = (() => {
    const canvas = document.getElementById('bg-ascii-canvas');
    const ctx = canvas ? canvas.getContext('2d') : null;
    const glyphs = [' ', '.', '·', ':', '-', '+', '*', '%', '#', '@', '/'];
    let rafId = null;
    let running = false;
    let inverted = false;
    let lastDraw = 0;

    function resize() {
      if (!canvas) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function draw(ts) {
      if (!running || !ctx || !canvas) return;
      rafId = requestAnimationFrame(draw);
      if (ts - lastDraw < 65) return;
      lastDraw = ts;

      const w = window.innerWidth;
      const h = window.innerHeight;
      ctx.clearRect(0, 0, w, h);

      const cellW = 16;
      const cellH = 20;
      const cols = Math.ceil(w / cellW) + 1;
      const rows = Math.ceil(h / cellH) + 1;
      const t = ts * 0.00055;

      ctx.font = '12px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
      ctx.textBaseline = 'top';

      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const v = (
            Math.sin(c * 0.16 + t * 1.3) +
            Math.cos(r * 0.21 - t * 0.9) +
            Math.sin((c + r) * 0.11 + t * 0.7)
          ) * 0.333;
          const norm = (v + 1) * 0.5;
          if (norm < 0.28) continue;
          const idx = Math.min(glyphs.length - 1, Math.floor(norm * glyphs.length));
          const ch = glyphs[idx];
          if (ch === ' ') continue;
          const alpha = (0.06 + norm * 0.18).toFixed(3);
          ctx.fillStyle = inverted ? `rgba(255,255,255,${alpha})` : `rgba(18,18,18,${alpha})`;
          ctx.fillText(ch, c * cellW, r * cellH);
        }
      }
    }

    window.addEventListener('resize', () => { if (running) resize(); });

    return {
      start(isInverted) {
        inverted = Boolean(isInverted);
        if (!canvas || !ctx) return;
        canvas.classList.add('active');
        if (!running) {
          running = true;
          resize();
          rafId = requestAnimationFrame(draw);
        }
      },
      stop() {
        running = false;
        if (rafId) cancelAnimationFrame(rafId);
        rafId = null;
        if (canvas) canvas.classList.remove('active');
      }
    };
  })();

  function cleanBrandLogo(img) {
    if (!img || img.dataset.bgCleaned === '1') return;
    img.dataset.bgCleaned = '1';
    try {
      const w = img.naturalWidth, h = img.naturalHeight;
      if (!w || !h) return;
      const canvas = document.createElement('canvas');
      canvas.width = w; canvas.height = h;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0);
      const imgData = ctx.getImageData(0, 0, w, h);
      const data = imgData.data;
      const samplePts = [
        [1, 1], [w - 2, 1], [1, h - 2], [w - 2, h - 2],
        [Math.floor(w * 0.18), Math.floor(h * 0.18)],
        [Math.floor(w * 0.82), Math.floor(h * 0.18)],
        [Math.floor(w * 0.18), Math.floor(h * 0.82)],
        [Math.floor(w * 0.82), Math.floor(h * 0.82)]
      ];
      const darkSamples = [];
      for (const [px, py] of samplePts) {
        const idx = (py * w + px) * 4;
        const r = data[idx], g = data[idx + 1], b = data[idx + 2], a = data[idx + 3];
        const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
        if (a >= 200 && mx < 75 && (mx - mn) < 35) darkSamples.push([r, g, b]);
      }
      if (darkSamples.length < 2) return;
      const bgR = darkSamples.reduce((s, p) => s + p[0], 0) / darkSamples.length;
      const bgG = darkSamples.reduce((s, p) => s + p[1], 0) / darkSamples.length;
      const bgB = darkSamples.reduce((s, p) => s + p[2], 0) / darkSamples.length;
      for (let i = 0; i < data.length; i += 4) {
        const a = data[i + 3];
        if (a === 0) continue;
        const r = data[i], g = data[i + 1], b = data[i + 2];
        const dist = Math.hypot(r - bgR, g - bgG, b - bgB);
        const sat = Math.max(r, g, b) - Math.min(r, g, b);
        if (dist < 44 && sat < 38) {
          const t = Math.max(0, Math.min(1, (dist - 16) / 28));
          data[i + 3] = Math.round(a * t);
        }
      }
      ctx.putImageData(imgData, 0, 0);
      img.src = canvas.toDataURL('image/png');
    } catch (e) {}
  }

  (function bindBrandImgCleaner() {
    const brandImg = document.getElementById('brand-img');
    if (brandImg) {
      if (brandImg.complete && brandImg.naturalWidth > 0) cleanBrandLogo(brandImg);
      else brandImg.addEventListener('load', () => cleanBrandLogo(brandImg));
    }
  })();

  function setToast(msg, isErr) {
    const el = document.getElementById('toast');
    el.innerText = msg || '';
    el.className = 'toast' + (isErr ? ' err' : '');
  }

  function setSettingsToast(msg, isErr) {
    const el = document.getElementById('settings-toast');
    el.innerText = msg || '';
    el.className = 'toast' + (isErr ? ' err' : '');
  }

  function refreshApiKeyBadge() {
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasKey = Object.values(providers).some(p => p && p.has_key) || Boolean((state.savedApiKey || '').trim());
    const names = Object.entries(providers).filter(([k,v]) => v && v.has_key).map(([k]) => k.toUpperCase());
    document.getElementById('key-dot').style.background = hasKey ? 'var(--mint)' : 'var(--coral)';
    document.getElementById('key-status-text').innerText = hasKey ? ('Connected: ' + names.join(', ')) : 'No provider configured';
    const badge = document.getElementById('key-storage-badge');
    if (badge) badge.innerText = hasKey ? 'Encrypted locally' : 'Not configured';
    const hint = document.getElementById('key-masked-hint');
    if (hint) hint.innerText = hasKey ? 'Provider keys are stored encrypted on this computer.' : 'Add a provider key and use Verify & load to fetch available models.';
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const detail = providers[provider];
    const status = document.getElementById('provider-key-status');
    if (status) status.innerText = detail && detail.has_key ? ('Connected · ' + (detail.models || []).length + ' models available') : 'No saved key for this provider.';
    refreshDashboardAiSummary();
  }

  function refreshDashboardAiSummary() {
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const labels = { gemini:'Google Gemini', openai:'OpenAI API', deepseek:'DeepSeek API' };
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const info = providers[provider] || {};
    const providerModels = sortModelEntries(((state.aiConfig && state.aiConfig.model_order) || []).filter(item => item.provider === provider));
    const firstModel = providerModels[0];
    const providerEl = document.getElementById('dashboard-ai-provider');
    const modelEl = document.getElementById('dashboard-ai-model');
    const modelsEl = document.getElementById('dashboard-ai-models');
    const statusEl = document.getElementById('dashboard-ai-status');
    if (providerEl) providerEl.textContent = labels[provider] || provider;
    if (modelEl) modelEl.textContent = firstModel ? (firstModel.name || firstModel.model) : (info.has_key ? 'No compatible chat models loaded yet.' : 'Add an API key and verify it in Settings.');
    if (modelsEl) {
      modelsEl.innerHTML = '';
      providerModels.slice(0, 3).forEach((entry, index) => {
        const chip = document.createElement('span');
        chip.className = 'dashboard-ai-chip' + (index === 0 ? ' is-first' : '');
        chip.textContent = entry.name || entry.model;
        modelsEl.appendChild(chip);
      });
      if (providerModels.length > 3) {
        const more = document.createElement('span');
        more.className = 'dashboard-ai-chip is-more';
        more.textContent = '+' + (providerModels.length - 3) + ' more';
        modelsEl.appendChild(more);
      }
    }
    if (statusEl) {
      statusEl.textContent = info.has_key ? (providerModels.length ? (providerModels.length + ' model' + (providerModels.length === 1 ? '' : 's')) : 'No compatible models') : 'Setup needed';
      statusEl.classList.toggle('status-on', Boolean(info.has_key && providerModels.length));
      statusEl.classList.toggle('status-off', !(info.has_key && providerModels.length));
    }
    refreshDashboardValidation();
  }

  function refreshUsageUI() {
    const u = state.usage || {};
    const ls = u.last_session || {};
    const lt = u.lifetime || {};
    const credits = Number(ls.credits || 0);
    const totalTok = Number(ls.total_tokens || 0);
    const inTok = Number(ls.prompt_tokens || 0);
    const outTok = Number(ls.output_tokens || 0);
    const costUsd = Number(ls.cost_usd || 0);
    const calls = Number(ls.api_calls || 0);
    const ltCost = Number(lt.cost_usd || 0);
    const cropSamples = Number(ls.crop_samples || 0);
    const cropSavedAvg = cropSamples > 0 ? Math.round(Number(ls.crop_saved_pct_sum || 0) / cropSamples) : 0;

    document.getElementById('top-credits-text').innerText = credits.toFixed(1) + ' cr';
    document.getElementById('u-credits').innerText = credits.toFixed(2) + ' cr';
    document.getElementById('u-calls').innerText = calls + ' API call' + (calls === 1 ? '' : 's');
    document.getElementById('u-tokens').innerText = totalTok.toLocaleString();
    document.getElementById('u-inout').innerText = inTok.toLocaleString() + ' in / ' + outTok.toLocaleString() + ' out';
    document.getElementById('u-cost').innerText = '$' + costUsd.toFixed(4);
    document.getElementById('u-lifetime').innerText = 'Lifetime: $' + ltCost.toFixed(4);
    document.getElementById('u-crop').innerText = cropSamples > 0 ? ('~' + cropSavedAvg + '%') : '--';
    renderUsagePage();

    const tokCap = Number(u.token_cap || 0);
    const usdCap = Number(u.spending_cap_usd || 0);
    let pct = 0;
    const capParts = [];
    if (tokCap > 0) {
      pct = Math.max(pct, Math.min(100, (totalTok / tokCap) * 100));
      capParts.push(`${totalTok.toLocaleString()} / ${tokCap.toLocaleString()} tok`);
    }
    if (usdCap > 0) {
      pct = Math.max(pct, Math.min(100, (costUsd / usdCap) * 100));
      capParts.push(`$${costUsd.toFixed(4)} / $${usdCap.toFixed(2)}`);
    }
    document.getElementById('u-cap-label').innerText = capParts.length ? capParts.join(' • ') : 'No cap configured (unlimited)';
    document.getElementById('u-cap-pct').innerText = Math.round(pct) + '%';
    document.getElementById('u-cap-fill').style.width = Math.min(100, Math.max(0, pct)).toFixed(1) + '%';
  }

  function makeThemeButton(p) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'theme-card' + (state.theme === p.id ? ' active' : '');
    btn.setAttribute('data-theme-id', p.id);

    btn.style.backgroundColor = p.bg;
    if (p.bgImg) btn.style.backgroundImage = p.bgImg;
    if (p.bgSize) btn.style.backgroundSize = p.bgSize;
    btn.style.color = p.text;

    const top = document.createElement('span');
    top.className = 'theme-card-top';

    const swatch = document.createElement('span');
    swatch.className = 'theme-swatch-dots';
    swatch.style.background = p.pillBg;
    p.dots.forEach(col => {
      const d = document.createElement('span');
      d.className = 'sw-dot';
      d.style.background = col;
      swatch.appendChild(d);
    });

    const badge = document.createElement('span');
    badge.className = 'theme-badge';
    badge.style.background = p.pillBg;
    badge.style.color = p.text;
    badge.innerText = p.mode;

    top.appendChild(swatch);
    top.appendChild(badge);

    const nameEl = document.createElement('span');
    nameEl.className = 'theme-card-name';
    nameEl.style.background = p.pillBg;
    nameEl.style.color = p.text;
    nameEl.innerText = p.name;

    btn.appendChild(top);
    btn.appendChild(nameEl);
    btn.addEventListener('click', () => setThemeFromSettings(p.id));
    return btn;
  }

  function renderThemeGrid() {
    const bwGrid = document.getElementById('theme-grid-bw');
    const colGrid = document.getElementById('theme-grid-color');
    if (bwGrid) bwGrid.innerHTML = '';
    if (colGrid) colGrid.innerHTML = '';
    THEME_PRESETS.forEach(p => {
      const btn = makeThemeButton(p);
      if (p.group === 'bw' && bwGrid) bwGrid.appendChild(btn);
      else if (colGrid) colGrid.appendChild(btn);
    });
  }

  function applyTheme(theme) {
    const valid = THEME_PRESETS.some(p => p.id === theme);
    state.theme = valid ? theme : 'opencode-dark';
    document.documentElement.setAttribute('data-theme', state.theme);
    document.querySelectorAll('.theme-card').forEach(el => {
      el.classList.toggle('active', el.getAttribute('data-theme-id') === state.theme);
    });
    if (state.theme === 'bw-ascii') asciiEngine.start(false);
    else if (state.theme === 'bw-ascii-inverted') asciiEngine.start(true);
    else asciiEngine.stop();
    if (state.theme === 'bw-ascii-inverted') applySavedAccent();
    else stopRainbowAccent();
  }

  function switchSettingsTab(tabName) {
    const tabs = ['api', 'themes', 'storage'];
    const active = tabs.includes(tabName) ? tabName : 'api';
    tabs.forEach(name => {
      const btn = document.getElementById('tab-btn-' + name);
      const pane = document.getElementById('tab-pane-' + name);
      if (btn) btn.classList.toggle('active', name === active);
      if (pane) pane.classList.toggle('active', name === active);
    });
    if (active === 'storage') loadStorageInfo();
    const saveBtn = document.getElementById('btn-save-settings');
    if (saveBtn) saveBtn.hidden = active !== 'api';
  }

  function openSettingsModal(msg, isErr, tabName) {
    const selectedProvider = state.selectedModel.includes(':') ? state.selectedModel.split(':')[0] : '';
    const providerSelect = document.getElementById('f-provider');
    if (selectedProvider && providerSelect && Array.from(providerSelect.options).some(option => option.value === selectedProvider)) {
      providerSelect.value = selectedProvider;
    }
    const activeProvider = providerSelect.value || 'gemini';
    const providerInfo = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[activeProvider]) || {};
    document.getElementById('f-apikey').value = '';
    const modelSearch = document.getElementById('model-search'); if (modelSearch) modelSearch.value = '';
    state.modelSearch = '';
    document.getElementById('f-apikey').placeholder = providerInfo.has_key ? 'Enter a new key to replace the saved key' : 'Paste your provider API key...';
    renderModelOrder();
    refreshApiKeyBadge();
    document.getElementById('f-smart-save').checked = !state.aiConfig || state.aiConfig.smart_save !== false;
    document.getElementById('f-layout').value = (state.aiConfig && state.aiConfig.layout) || 'corner';
    document.getElementById('f-browser').value = state.preferredBrowser || 'auto';
    const enabledBrowsers = new Set(state.browserSupport || ['edge']);
    ['brave','chrome','firefox','edge'].forEach(id => {
      const checkbox = document.getElementById('support-' + id);
      if (checkbox) checkbox.checked = enabledBrowsers.has(id);
    });
    const u = state.usage || {};
    document.getElementById('f-token-cap').value = u.token_cap || 0;
    document.getElementById('f-spend-cap').value = u.spending_cap_usd || 0;
    document.getElementById('f-cap-action').value = u.cap_action || 'pause';
    refreshUsageUI();
    switchSettingsTab(tabName || 'api');
    showPage('settings');
    setSettingsToast(msg || '', isErr);
  }

  function closeSettingsModal() {
    showPage('dashboard');
    setSettingsToast('');
  }

  function selectModel(model) {
    state.selectedModel = model || state.selectedModel || '';
    const chosenProvider = state.selectedModel.includes(':') ? state.selectedModel.split(':')[0] : '';
    const providerSelect = document.getElementById('f-provider');
    if (chosenProvider && providerSelect && providerSelect.value !== chosenProvider
        && Array.from(providerSelect.options).some(option => option.value === chosenProvider)) {
      providerSelect.value = chosenProvider;
      refreshApiKeyBadge();
    }
    document.querySelectorAll('.model-opt').forEach(el => {
      el.classList.toggle('selected', el.getAttribute('data-model') === state.selectedModel);
    });
  }

  const MODEL_FREE_ORDER = ['gemini-3.8-flash', 'gemini-3.6-flash', 'gemini-2.5-flash-lite'];
  function modelTier(entry) {
    if (entry.tier) return entry.tier;
    const lower = String(entry.model || '').toLowerCase();
    return (entry.provider === 'gemini' && MODEL_FREE_ORDER.includes(lower)) ? 'free' : 'paid';
  }
  function modelPriorityKey(entry) {
    const lower = String(entry.model || '').toLowerCase();
    const known = MODEL_FREE_ORDER.indexOf(lower);
    const match = lower.match(/\\d+(?:\\.\\d+)?/);
    const version = match ? parseFloat(match[0]) : 0;
    return [
      modelTier(entry) === 'free' ? 0 : 1,
      entry.vision ? 0 : 1,
      known >= 0 ? known : MODEL_FREE_ORDER.length,
      known >= 0 ? 0 : -version,
      lower,
      String(entry.provider || '')
    ];
  }
  function compareModelPriority(a, b) {
    const ka = modelPriorityKey(a), kb = modelPriorityKey(b);
    for (let i = 0; i < ka.length; i++) {
      if (ka[i] < kb[i]) return -1;
      if (ka[i] > kb[i]) return 1;
    }
    return 0;
  }
  function sortModelEntries(entries) {
    return (entries || []).slice().sort(compareModelPriority);
  }

  function renderModelOrder() {
    const list = document.getElementById('model-list');
    if (!list) return;
    list.innerHTML = '';
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const providerLabels = {gemini:'Google Gemini', openai:'OpenAI', deepseek:'DeepSeek'};
    const providerCaption = document.getElementById('model-provider-caption');
    const providerEntries = sortModelEntries(order.filter(entry => entry.provider === provider));
    if (providerCaption) {
      providerCaption.textContent = 'Showing ' + (providerLabels[provider] || provider) + ' models only'
        + (providerEntries.length ? ' · ' + providerEntries.length + ' ranked automatically' : ' · none loaded');
    }
    const tierFilter = state.modelTierFilter || 'all';
    const searchText = (document.getElementById('model-search')?.value || '').trim().toLowerCase();
    state.modelSearch = searchText;
    document.querySelectorAll('[data-model-tier-filter]').forEach(button => {
      button.classList.toggle('active', button.dataset.modelTierFilter === tierFilter);
      button.setAttribute('aria-pressed', button.dataset.modelTierFilter === tierFilter ? 'true' : 'false');
    });
    const visibleEntries = providerEntries.filter(entry => {
      const tier = modelTier(entry);
      const searchMatch = !searchText || (String(entry.name || '') + ' ' + String(entry.model || '')).toLowerCase().includes(searchText);
      return (tierFilter === 'all' || tier === tierFilter) && searchMatch;
    });
    if (!providerEntries.length) {
      list.innerHTML = '<div class="model-note model-empty">No ' + provider.toUpperCase() + ' models loaded. Add its API key, then choose <b>Verify &amp; load</b>.</div>';
      refreshDashboardAiSummary();
      return;
    }
    if (!visibleEntries.length) {
      const reason = searchText ? 'No models match that search.' : ('No ' + (tierFilter === 'all' ? '' : tierFilter + ' ') + 'models for ' + provider.toUpperCase() + '. Choose another filter.');
      list.innerHTML = '<div class="model-note model-empty">' + reason + '</div>';
      refreshDashboardAiSummary();
      return;
    }
    visibleEntries.forEach((entry, providerRankIndex) => {
      const tier = modelTier(entry);
      const row = document.createElement('button');
      row.type = 'button';
      row.className = 'model-opt';
      row.dataset.model = entry.provider + ':' + entry.model;
      row.title = 'Click to use this model. Priority is sorted automatically.';
      row.innerHTML = `<span class="model-order-num"></span><div class="model-copy"><div class="model-name"></div><div class="model-meta"><span class="model-tag"></span><span class="model-tier"></span></div></div><span class="model-selected-badge">In use</span>`;
      row.querySelector('.model-order-num').textContent = String(providerRankIndex + 1).padStart(2, '0');
      row.querySelector('.model-name').textContent = entry.name || entry.model;
      const tagEl = row.querySelector('.model-tag');
      tagEl.textContent = entry.vision ? 'Vision' : 'Text only';
      if (entry.vision) tagEl.classList.add('tag-vision');
      const tierEl = row.querySelector('.model-tier');
      tierEl.textContent = tier === 'free' ? 'Free' : 'Paid';
      tierEl.classList.add(tier === 'free' ? 'tier-free' : 'tier-paid');
      row.addEventListener('click', () => {
        state.selectedModel = entry.provider + ':' + entry.model;
        list.querySelectorAll('.model-opt').forEach(el => el.classList.toggle('selected', el.dataset.model === state.selectedModel));
      });
      list.appendChild(row);
    });
    const selectedStillAvailable = providerEntries.some(entry => (entry.provider + ':' + entry.model) === state.selectedModel);
    if (!selectedStillAvailable && providerEntries.length) state.selectedModel = providerEntries[0].provider + ':' + providerEntries[0].model;
    list.querySelectorAll('.model-opt').forEach(el => el.classList.toggle('selected', el.dataset.model === state.selectedModel));
    refreshDashboardAiSummary();
  }

  async function renderProviderStatus() {
    const el = document.getElementById('usage-provider-list');
    if (!el) return;
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const labels = { gemini: 'Google Gemini', openai: 'OpenAI', deepseek: 'DeepSeek' };
    const connected = Object.entries(providers).filter(([, p]) => p && p.has_key);
    if (!connected.length) {
      el.innerHTML = '<div class="provider-status-empty">No AI provider connected yet. Add a key in Settings to get started.</div>';
      return;
    }
    el.innerHTML = '';
    connected.forEach(([key, p]) => {
      const row = document.createElement('div');
      row.className = 'provider-status-row';
      const name = document.createElement('span');
      name.className = 'provider-status-name';
      const dot = document.createElement('i');
      name.appendChild(dot);
      name.appendChild(document.createTextNode(labels[key] || p.label || key));
      const meta = document.createElement('span');
      meta.className = 'provider-status-meta';
      const count = (p.models || []).length;
      meta.textContent = 'Connected' + (count ? ' · ' + count + (count === 1 ? ' model' : ' models') : '');
      row.append(name, meta);
      el.appendChild(row);
    });
  }

  function renderUsagePage() {
    const u = state.usage || {}, ls = u.last_session || {};
    const set = (id, value) => { const el=document.getElementById(id); if(el) el.innerText=value; };
    set('page-u-tokens', Number(ls.total_tokens||0).toLocaleString());
    set('page-u-inout', Number(ls.prompt_tokens||0).toLocaleString()+' input / '+Number(ls.output_tokens||0).toLocaleString()+' output');
    set('page-u-calls', Number(ls.api_calls||0).toLocaleString());
    set('page-u-cache', Number(ls.cache_hits||0).toLocaleString());
    set('page-u-saved', Number(ls.cache_saved_tokens||0).toLocaleString());
    const chart=document.getElementById('usage-chart');
    if(chart){
      const hist=(u.history||[]).slice(-7); const max=Math.max(1,...hist.map(x=>Number(x.tokens||0)));
      chart.innerHTML='';
      if(!hist.length){chart.innerHTML='<div class="model-note">Usage history will appear after your first API request.</div>';}
      hist.forEach(item=>{
        const col=document.createElement('div'); col.className='usage-chart-col';
        const bar=document.createElement('div'); bar.className='usage-chart-bar';
        const amount=Number(item.tokens||0); bar.style.height=Math.max(2,(amount/max)*125)+'px'; bar.title=amount.toLocaleString()+' tokens';
        const lbl=document.createElement('div'); lbl.className='usage-chart-label'; lbl.textContent=(item.date||'').slice(5);
        col.appendChild(bar); col.appendChild(lbl); chart.appendChild(col);
      });
    }
    renderProviderStatus();
  }

  function showPage(page) {
    if (page === 'dashboard' && (!state.active_profile || !state.profiles[state.active_profile])) {
      const firstProfile = Object.keys(state.profiles || {})[0];
      if (firstProfile) loadFormFromProfile(firstProfile);
      else {
        page = 'profiles';
        state.firstRunProfileRequired = true;
      }
    }
    const usage = page === 'usage';
    const settings = page === 'settings';
    const profiles = page === 'profiles';
    const dashboard = !usage && !settings && !profiles;
    document.getElementById('dashboard-page').classList.toggle('active', dashboard);
    document.getElementById('profiles-page').classList.toggle('active', profiles);
    document.getElementById('usage-page').classList.toggle('active', usage);
    document.getElementById('settings-page').classList.toggle('active', settings);
    document.getElementById('btn-dashboard').classList.toggle('active', dashboard);
    document.getElementById('btn-profiles-page').classList.toggle('active', profiles);
    document.getElementById('btn-usage-page').classList.toggle('active', usage);
    document.getElementById('btn-settings').classList.toggle('active', settings);
    const heading = document.getElementById('page-heading');
    const description = document.getElementById('page-description');
    if (heading) heading.textContent = settings ? 'Settings' : usage ? 'Usage' : profiles ? 'Profiles' : 'Dashboard';
    if (description) description.textContent = settings ? 'Manage providers, browser preference and appearance.' : usage ? 'A clear view of API activity, cache savings and provider status.' : profiles ? (state.firstRunProfileRequired ? 'Create your first profile to unlock your study dashboard.' : 'Create, select and manage your saved study profiles.') : 'Your study workspace and session controls.';
    const eyebrow = document.querySelector('.page-eyebrow');
    if (eyebrow) eyebrow.textContent = settings ? 'PREFERENCES' : usage ? 'ACTIVITY' : profiles ? 'SAVED PROFILES' : 'YOUR WORKSPACE';
    if (usage) renderUsagePage();
    if (profiles) renderProfilesPage();
  }

  function setResumeToggle(enabled) {
    state.resume = Boolean(enabled);
    document.getElementById('resume-switch').classList.toggle('on', state.resume);
  }

  function getSolvedForProfile(name) {
    const trimmed = (name || '').trim();
    const profSessions = (state.sessions && state.sessions.profiles) || {};
    if (trimmed) {
      const entry = profSessions[trimmed];
      return (entry && entry.questions_solved) ? entry.questions_solved : 0;
    }
    const def = (state.sessions && state.sessions.default) || {};
    return def.questions_solved || 0;
  }

  function refreshResumeSub(name) {
    const solved = getSolvedForProfile(name);
    document.getElementById('resume-sub').innerText = solved + ' solved previously';
  }

  function setBookworkToggle(enabled) {
    state.trackBookwork = (enabled !== false);
    document.getElementById('bookwork-switch').classList.toggle('on', state.trackBookwork);
    document.getElementById('bookwork-sub').innerText = state.trackBookwork
      ? 'Save answers & download .txt'
      : 'Off: solve checks from the live question';
  }

  function refreshDashboardValidation() {
    const name = state.active_profile;
    const profile = name && state.profiles ? state.profiles[name] : null;
    const fieldDefs = [
      { id:'f-school', err:'err-school', msg:'School name is required.' },
      { id:'f-username', err:'err-username', msg:'Sparx username is required.' },
      { id:'f-password', err:'err-password', msg:'Sparx password is required.' }
    ];
    let formValid = Boolean(profile);
    fieldDefs.forEach(field => {
      const input = document.getElementById(field.id);
      const errEl = document.getElementById(field.err);
      if (!input || !errEl) return;
      let msg = '';
      if (profile && !input.value.trim()) msg = field.msg;
      if (msg) formValid = false;
      errEl.textContent = msg;
      input.classList.toggle('invalid', Boolean(msg));
      input.setAttribute('aria-invalid', msg ? 'true' : 'false');
    });
    const delayInput = document.getElementById('f-delay');
    const delayErr = document.getElementById('err-delay');
    let delayMsg = '';
    if (profile && delayInput) {
      const raw = delayInput.value.trim();
      const val = Number(raw);
      if (raw === '' || !Number.isInteger(val) || val < 0 || val > 60) {
        delayMsg = 'Enter a whole number from 0 to 60.';
        formValid = false;
      }
      if (delayErr) delayErr.textContent = delayMsg;
      delayInput.classList.toggle('invalid', Boolean(delayMsg));
      delayInput.setAttribute('aria-invalid', delayMsg ? 'true' : 'false');
    } else if (delayErr) {
      delayErr.textContent = '';
      if (delayInput) { delayInput.classList.remove('invalid'); delayInput.setAttribute('aria-invalid', 'false'); }
    }
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasProviderKey = Object.values(providers).some(p => p && p.has_key);
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const aiReady = hasProviderKey && order.length > 0 && Boolean(state.selectedModel);
    const saveBtn = document.getElementById('btn-save-profile');
    const launchBtn = document.getElementById('btn-launch');
    const hint = document.getElementById('dashboard-validation-hint');
    if (saveBtn) saveBtn.disabled = !formValid;
    if (launchBtn) launchBtn.disabled = !(formValid && aiReady);
    if (hint) {
      if (!profile) {
        hint.textContent = 'Create or select a profile on the Profiles page to continue.';
        hint.className = 'validation-hint is-error';
      } else if (!formValid) {
        hint.textContent = 'Complete the highlighted fields to enable Save and Start Session.';
        hint.className = 'validation-hint is-error';
      } else if (!aiReady) {
        hint.textContent = 'Add a provider API key and load a model in Settings to start a session.';
        hint.className = 'validation-hint is-error';
      } else {
        hint.textContent = 'Ready to start a session.';
        hint.className = 'validation-hint is-ready';
      }
    }
    return formValid;
  }

  function loadFormFromProfile(name) {
    const p = state.profiles[name];
    if (!p) return;
    state.active_profile = name;
    document.getElementById('f-profile-name').value = name;
    document.getElementById('f-school').value = p.school || '';
    document.getElementById('f-username').value = p.username || '';
    document.getElementById('f-password').value = p.password || '';
    document.getElementById('f-delay').value = (p.delay_sec !== undefined ? p.delay_sec : 2);
    selectModel(p.model || ((state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || ''));
    renderModelOrder();
    setResumeToggle(Boolean(p.resume));
    refreshResumeSub(name);
    setBookworkToggle(p.track_bookwork !== undefined ? Boolean(p.track_bookwork) : true);
    renderProfiles();
    refreshDashboardValidation();
  }

  function clearForm() {
    state.active_profile = '';
    document.getElementById('f-profile-name').value = '';
    document.getElementById('f-school').value = '';
    document.getElementById('f-username').value = '';
    document.getElementById('f-password').value = '';
    document.getElementById('f-delay').value = 2;
    selectModel((state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || '');
    renderModelOrder();
    setResumeToggle(false);
    refreshResumeSub('');
    setBookworkToggle(true);
    renderProfiles();
    refreshDashboardValidation();
  }

  function profileInitials(name) {
    const parts = String(name || '').trim().split(/\\s+/).filter(Boolean);
    if (!parts.length) return 'P';
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }

  // Deterministic X3 accent per profile name: same profile always keeps the same colour.
  const PROFILE_ACCENTS = [
    ['#0c1a1e', '#22d3ee'], ['#0c1726', '#60a5fa'], ['#0c1c13', '#4ade80'],
    ['#1c1212', '#f87171'], ['#14142a', '#818cf8'], ['#1c1710', '#fbbf24'],
    ['#10181a', '#2dd4bf'], ['#17131d', '#c084fc'], ['#1a1410', '#fb923c'],
    ['#111318', '#a1a1aa']
  ];
  function profileAccent(name) {
    const text = String(name || '');
    let hash = 2166136261;
    for (let i = 0; i < text.length; i++) {
      hash ^= text.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    const pair = PROFILE_ACCENTS[(hash >>> 0) % PROFILE_ACCENTS.length];
    return { bg: pair[0], fg: pair[1] };
  }
  function applyProfileAccent(el, name) {
    const accent = profileAccent(name);
    el.style.setProperty('--pa-bg', accent.bg);
    el.style.setProperty('--pa-fg', accent.fg);
  }

  function updateDashboardProfileAvatar(name) {
    const avatar = document.getElementById('f-profile-avatar');
    const text = document.getElementById('f-profile-avatar-text');
    if (!avatar || !text) return;
    const profile = name && state.profiles ? state.profiles[name] : null;
    if (!profile) {
      avatar.classList.remove('has-initials');
      avatar.style.removeProperty('--pa-bg');
      avatar.style.removeProperty('--pa-fg');
      text.textContent = '';
      return;
    }
    avatar.classList.add('has-initials');
    applyProfileAccent(avatar, name);
    text.textContent = profileInitials(name);
  }

  function renderSelectedProfileSummary() {
    const summary = document.getElementById('profile-page-summary');
    const meta = document.getElementById('profile-page-meta');
    const avatar = document.getElementById('profile-page-avatar');
    const strip = document.getElementById('profile-selected-strip');
    const section = document.getElementById('profile-active-section');
    if (!summary || !meta || !avatar || !strip) return;
    const name = state.active_profile;
    const profile = name && state.profiles ? state.profiles[name] : null;
    updateDashboardProfileAvatar(profile ? name : '');
    if (!profile) {
      if (section) section.classList.add('is-empty');
      summary.textContent = 'No active profile';
      meta.textContent = 'Create a profile or choose one from the list below to make it active.';
      avatar.innerHTML = '<span class="icon-mask icon-profile-title"></span>';
      strip.style.removeProperty('--pa-bg');
      strip.style.removeProperty('--pa-fg');
      return;
    }
    if (section) section.classList.remove('is-empty');
    const solved = getSolvedForProfile(name);
    applyProfileAccent(strip, name);
    avatar.textContent = profileInitials(name);
    summary.textContent = name;
    meta.textContent = (profile.school || 'No school set') + ' · ' + (profile.username || 'No username saved') + ' · ' + solved + ' solved';
  }

  function renderProfilesPage() {
    const list = document.getElementById('profile-list-page');
    if (!list) return;
    list.innerHTML = '';
    const allNames = Object.keys(state.profiles || {});
    const activeName = (state.active_profile && state.profiles && state.profiles[state.active_profile]) ? state.active_profile : '';
    const names = allNames.filter(n => n !== activeName);
    const q = (document.getElementById('profile-search-page')?.value || '').trim().toLowerCase();
    const filtered = names.filter(n => n.toLowerCase().includes(q));
    const countEl = document.getElementById('profile-other-count');
    if (countEl) countEl.textContent = names.length ? (names.length + (names.length === 1 ? ' profile' : ' profiles')) : '';
    const otherSection = document.getElementById('profile-other-section');
    const searchWrap = document.getElementById('profile-search-wrap');
    if (otherSection) otherSection.hidden = names.length === 0;
    if (searchWrap) searchWrap.hidden = names.length < 2;
    if (!filtered.length) {
      let emptyText;
      if (allNames.length === 0) emptyText = 'No saved profiles yet. Create your first profile above to unlock the dashboard.';
      else if (!names.length) emptyText = 'No other saved profiles. Create a new profile to switch between accounts.';
      else emptyText = 'No other profiles match that search.';
      list.innerHTML = '<div class="empty-profiles">' + emptyText + '</div>';
    } else filtered.forEach(name => {
      const item = document.createElement('button');
      item.type = 'button'; item.className = 'profile-item';
      item.setAttribute('aria-label', 'Switch to profile ' + name);
      applyProfileAccent(item, name);
      item.innerHTML = '<span class="avatar" aria-hidden="true"></span><span class="profile-copy"><span class="profile-name"></span><span class="profile-sub"></span></span><span class="profile-side"><span class="profile-active-badge">Switch</span><span class="profile-solved"><strong></strong><small>Solved</small></span></span>';
      const profile = state.profiles[name] || {};
      item.querySelector('.avatar').textContent = profileInitials(name);
      item.querySelector('.profile-name').textContent = name;
      item.querySelector('.profile-sub').textContent = [profile.school || 'No school set', profile.username || 'No username'].join(' · ');
      item.querySelector('.profile-solved strong').textContent = String(getSolvedForProfile(name));
      item.addEventListener('click', () => {
        loadFormFromProfile(name);
        setToast('Switched to "' + name + '"');
      });
      list.appendChild(item);
    });
    renderSelectedProfileSummary();
    const activeExists = Boolean(activeName);
    const deleteButton = document.getElementById('btn-delete-profile-page');
    const configureButton = document.getElementById('btn-open-dashboard-profile');
    if (deleteButton) deleteButton.disabled = !activeExists;
    if (configureButton) configureButton.disabled = !activeExists;
    refreshDashboardValidation();
  }

  const CREATE_PROFILE_FIELDS = [
    { id:'new-profile-name', err:'err-new-profile-name', msg:'Enter a profile name.' },
    { id:'new-profile-school', err:'err-new-profile-school', msg:'Enter your school name.' },
    { id:'new-profile-username', err:'err-new-profile-username', msg:'Enter your Sparx username.' },
    { id:'new-profile-password', err:'err-new-profile-password', msg:'Enter your Sparx password.' }
  ];

  function getCreateProfileErrors() {
    const errors = {};
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const value = input ? input.value.trim() : '';
      if (!value) errors[field.id] = field.msg;
    });
    const nameInput = document.getElementById('new-profile-name');
    const name = nameInput ? nameInput.value.trim() : '';
    if (name && Object.keys(state.profiles || {}).some(item => item.toLowerCase() === name.toLowerCase())) {
      errors['new-profile-name'] = 'A profile with that name already exists.';
    }
    return errors;
  }

  function refreshCreateValidation(showAll = false) {
    const errors = getCreateProfileErrors();
    const touched = state.createTouched || {};
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const errEl = document.getElementById(field.err);
      if (!input || !errEl) return;
      const visible = Boolean(errors[field.id]) && (showAll || touched[field.id]);
      errEl.textContent = visible ? errors[field.id] : '';
      input.classList.toggle('invalid', visible);
      input.setAttribute('aria-invalid', visible ? 'true' : 'false');
    });
    const button = document.getElementById('btn-create-profile');
    if (button) button.disabled = Boolean(state.createProfileBusy) || Object.keys(errors).length > 0;
    return errors;
  }

  function openProfileCreate(firstRun = false) {
    const panel = document.getElementById('profile-create-panel');
    if (!panel) return;
    state.firstRunProfileRequired = Boolean(firstRun || !Object.keys(state.profiles || {}).length);
    state.createTouched = {};
    state.createProfileBusy = false;
    panel.hidden = false;
    document.getElementById('profile-create-title').innerHTML = state.firstRunProfileRequired
      ? '<span class="icon-mask section-icon icon-new-profile" aria-hidden="true"></span>Create your first profile'
      : '<span class="icon-mask section-icon icon-new-profile" aria-hidden="true"></span>Create a profile';
    document.getElementById('profile-create-hint').textContent = state.firstRunProfileRequired
      ? 'All fields are required. Create a profile, then configure the rest of your study session on the dashboard.'
      : 'All fields are required. Create a separate saved study profile; session options can be changed on the dashboard.';
    document.getElementById('btn-cancel-profile-create').hidden = state.firstRunProfileRequired;
    document.getElementById('btn-create-profile').innerHTML = '<span class="icon-mask button-icon icon-new-profile" aria-hidden="true"></span>' + (state.firstRunProfileRequired ? 'Create profile &amp; continue' : 'Create profile');
    document.getElementById('profile-create-message').textContent = '';
    document.getElementById('profile-create-message').className = 'toast';
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      if (input) { input.value = ''; input.classList.remove('invalid'); input.setAttribute('aria-invalid', 'false'); }
      const errEl = document.getElementById(field.err);
      if (errEl) errEl.textContent = '';
    });
    document.getElementById('new-profile-password').type = 'password';
    document.getElementById('btn-create-profile').disabled = true;
    document.getElementById('new-profile-name').focus();
  }

  function closeProfileCreate() {
    if (state.firstRunProfileRequired && !Object.keys(state.profiles || {}).length) return;
    document.getElementById('profile-create-panel').hidden = true;
    document.getElementById('profile-create-message').textContent = '';
  }

  async function createProfileFromPage() {
    const message = document.getElementById('profile-create-message');
    state.createTouched = {};
    CREATE_PROFILE_FIELDS.forEach(field => { state.createTouched[field.id] = true; });
    const errors = refreshCreateValidation(true);
    const firstInvalidId = Object.keys(errors)[0];
    if (firstInvalidId) {
      message.textContent = 'Complete all required fields to create the profile.';
      message.className = 'toast err';
      const input = document.getElementById(firstInvalidId);
      if (input) input.focus();
      return;
    }
    const name = document.getElementById('new-profile-name').value.trim();
    const firstRun = state.firstRunProfileRequired;
    const firstModel = (state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || '';
    const payload = {
      profile_name:name,
      school:document.getElementById('new-profile-school').value.trim(),
      username:document.getElementById('new-profile-username').value.trim(),
      password:document.getElementById('new-profile-password').value,
      delay_sec:2,
      model:state.selectedModel || firstModel,
      resume:false,
      track_bookwork:state.trackBookwork
    };
    state.createProfileBusy = true;
    refreshCreateValidation(true);
    message.textContent = 'Saving profile locally...';
    message.className = 'toast';
    try {
      const res = await fetch('/api/save_profile', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not create profile.');
      state.profiles = data.profiles || state.profiles;
      if (data.sessions) state.sessions = data.sessions;
      state.active_profile = name;
      state.firstRunProfileRequired = false;
      state.createProfileBusy = false;
      state.createTouched = {};
      loadFormFromProfile(name);
      document.getElementById('profile-create-panel').hidden = true;
      document.getElementById('new-profile-password').value = '';
      setToast('Created profile "' + name + '"');
      if (firstRun) showPage('dashboard');
      else { showPage('profiles'); renderProfilesPage(); }
    } catch (error) {
      message.textContent = error.message || 'Could not create profile.';
      message.className = 'toast err';
    } finally {
      state.createProfileBusy = false;
      refreshCreateValidation(true);
    }
  }

  function relativeAge(value) {
    const ms = Date.now() - new Date(value).getTime();
    if (!Number.isFinite(ms)) return 'recently';
    const mins = Math.max(0, Math.floor(ms / 60000));
    if (mins < 1) return 'just now';
    if (mins < 60) return mins + 'm ago';
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return hrs + 'h ago';
    return Math.floor(hrs / 24) + 'd ago';
  }

  function formatDuration(totalSeconds) {
    const sec = Math.max(0, Math.floor(Number(totalSeconds || 0)));
    return `${Math.floor(sec/60)}m ${String(sec%60).padStart(2,'0')}s`;
  }

  function renderRecentActivity() {
    const row = document.getElementById('recent-activity-row');
    if (!row) return;
    row.innerHTML = '';
    const items = (state.recentActivity || []).slice().reverse();
    if (!items.length) { row.innerHTML = '<div class="activity-empty">No completed sessions yet.</div>'; return; }
    items.forEach(item => {
      const card = document.createElement('button'); card.type = 'button'; card.className = 'activity-card';
      const detail = document.createElement('span');
      const modelLabel = String(item.model || 'model unknown').split(':').slice(-1)[0];
      detail.textContent = `${item.profile || 'Default profile'}  •  ${item.solved || 0} solved  •  ${formatDuration(item.duration_sec)}  •  ${modelLabel}  •  ${relativeAge(item.created_at)}`;
      card.append(detail);
      card.addEventListener('click', () => openActivityDetails(item));
      row.appendChild(card);
    });
  }

  function openActivityDetails(item) {
    const title = document.getElementById('activity-modal-title');
    const sub = document.getElementById('activity-modal-sub');
    const detail = document.getElementById('activity-modal-detail');
    title.textContent = item.profile || 'Study session';
    const detailModel = String(item.model || 'Unknown model').split(':').slice(-1)[0];
    sub.textContent = `${item.solved || 0} solved · ${formatDuration(item.duration_sec)} · ${detailModel} · ${relativeAge(item.created_at)}`;
    const lines = [];
    lines.push('BOOKWORK / SESSION LOG');
    (item.bookwork || []).forEach(x => lines.push(`${x.code} = ${x.answer}`));
    if (!(item.bookwork || []).length) lines.push('No bookwork entries recorded for this session.');
    lines.push('', 'SESSION EVENTS');
    (item.logs || []).slice(-80).forEach(x => lines.push(`[${x.time || '--:--:--'}] ${x.message || ''}${x.latency_ms != null ? ` · ${x.latency_ms} ms` : ''}`));
    detail.textContent = lines.join('\\n');
    document.getElementById('activity-modal').classList.add('open');
  }

  function renderProfiles() {
    // Backwards-compatible call sites now refresh the dedicated Profiles page.
    renderProfilesPage();
  }

  async function deleteProfileByName(name) {
    if (!name || !state.profiles[name]) return;
    const res = await fetch('/api/delete_profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name })
    });
    const data = await res.json();
    state.profiles = data.profiles || {};
    if (data.sessions) state.sessions = data.sessions;
    if (state.active_profile === name) {
      const next = Object.keys(state.profiles)[0];
      if (next) loadFormFromProfile(next);
      else {
        clearForm();
        state.firstRunProfileRequired = true;
        showPage('profiles');
        openProfileCreate(true);
      }
    } else {
      renderProfiles();
      refreshResumeSub(state.active_profile);
    }
    renderProfilesPage();
    setToast('Deleted "' + name + '"');
  }

  function gatherPayload() {
    const keyVal = (state.savedApiKey || '').trim();
    return {
      profile_name: state.active_profile || '',
      school: document.getElementById('f-school').value.trim(),
      username: document.getElementById('f-username').value.trim(),
      password: document.getElementById('f-password').value,
      api_key: keyVal,
      delay_sec: Math.max(0, parseInt(document.getElementById('f-delay').value || '2', 10) || 0),
      model: state.selectedModel,
      model_order: state.aiConfig.model_order,
      smart_save: state.aiConfig.smart_save,
      layout: state.aiConfig.layout,
      resume: state.resume,
      track_bookwork: state.trackBookwork,
      theme: state.theme
    };
  }

  document.getElementById('btn-settings').addEventListener('click', () => openSettingsModal());
  document.getElementById('btn-open-key-settings').addEventListener('click', () => {
    openSettingsModal('', false, 'api');
    setTimeout(() => document.getElementById('f-apikey').focus(), 40);
  });
  document.getElementById('btn-close-settings').addEventListener('click', closeSettingsModal);
  document.getElementById('btn-cancel-settings').addEventListener('click', closeSettingsModal);
  document.getElementById('tab-btn-api').addEventListener('click', () => switchSettingsTab('api'));
  document.getElementById('tab-btn-themes').addEventListener('click', () => switchSettingsTab('themes'));

  document.querySelectorAll('.chip-btn[data-tok]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('f-token-cap').value = btn.getAttribute('data-tok');
    });
  });
  document.querySelectorAll('.chip-btn[data-usd]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('f-spend-cap').value = btn.getAttribute('data-usd');
    });
  });

  document.getElementById('btn-clear-key').addEventListener('click', async () => {
    const provider = document.getElementById('f-provider').value || 'gemini';
    const res = await fetch('/api/save_ai_config', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({provider,clear_key:true}) });
    const data = await res.json();
    if (data.ok) { state.aiConfig = data.ai_config || state.aiConfig; document.getElementById('f-apikey').value='';
      refreshApiKeyBadge(); renderModelOrder(); setSettingsToast(provider.toUpperCase() + ' key cleared'); }
    else setSettingsToast(data.error || 'Could not clear key', true);
  });

  document.getElementById('btn-reset-session-usage').addEventListener('click', async () => {
    const res = await fetch('/api/reset_usage', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'session' })
    });
    const data = await res.json();
    if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
    setSettingsToast('Session usage reset');
  });

  document.getElementById('btn-reset-all-usage').addEventListener('click', async () => {
    const res = await fetch('/api/reset_usage', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'all' })
    });
    const data = await res.json();
    if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
    setSettingsToast('All usage statistics reset');
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (document.getElementById('launch-ai-overlay').classList.contains('open')) {
        cancelLaunchAnimation();
      } else {
        closeSettingsModal();
      }
    }
  });

  async function setThemeFromSettings(next) {
    applyTheme(next);
    await fetch('/api/save_theme', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ theme: state.theme })
    });
  }

  document.getElementById('btn-save-settings').addEventListener('click', async () => {
    const tokenCap = Math.max(0, parseInt(document.getElementById('f-token-cap').value || '0', 10) || 0);
    const spendCap = Math.max(0, parseFloat(document.getElementById('f-spend-cap').value || '0') || 0);
    const capAction = document.getElementById('f-cap-action').value || 'pause';
    state.preferredBrowser = document.getElementById('f-browser').value || 'auto';
    const browserSupport = ['brave','chrome','firefox','edge'].filter(id => {
      const el = document.getElementById('support-' + id);
      return Boolean(el && el.checked);
    });
    if (['brave','chrome','firefox','edge'].includes(state.preferredBrowser) && !browserSupport.includes(state.preferredBrowser)) {
      browserSupport.push(state.preferredBrowser);
      document.getElementById('support-' + state.preferredBrowser).checked = true;
    }
    if (!browserSupport.length) {
      state.preferredBrowser = 'chromium';
      document.getElementById('f-browser').value = 'chromium';
    }
    state.browserSupport = browserSupport;
    const provider = document.getElementById('f-provider').value || 'gemini';
    const typedKey = document.getElementById('f-apikey').value.trim();
    const aiRes = await fetch('/api/save_ai_config', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({ provider, api_key:typedKey, model_order:state.aiConfig.model_order,
        smart_save:document.getElementById('f-smart-save').checked, layout:document.getElementById('f-layout').value }) });
    const aiData = await aiRes.json();
    if (!aiData.ok) { setSettingsToast(aiData.error || 'Could not save provider settings', true); return; }
    if (aiData.ai_config) state.aiConfig = aiData.ai_config;
    const res = await fetch('/api/save_settings', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({ theme:state.theme, token_cap:tokenCap, spending_cap_usd:spendCap, cap_action:capAction,
        preferred_browser:state.preferredBrowser, browser_support:state.browserSupport }) });
    const data = await res.json();
    if (data.ok) {
      if (data.usage) state.usage = data.usage;
      renderModelOrder(); refreshApiKeyBadge(); refreshUsageUI();
      setSettingsToast('Settings saved'); setToast('Settings saved');
      document.getElementById('f-apikey').value = '';
    } else setSettingsToast(data.error || 'Could not save settings', true);
  });

  document.getElementById('btn-discover-models').addEventListener('click', async () => {
    const provider = document.getElementById('f-provider').value || 'gemini';
    const api_key = document.getElementById('f-apikey').value.trim();
    const btn = document.getElementById('btn-discover-models');
    btn.disabled = true; btn.innerText = 'Checking...';
    try {
      const res = await fetch('/api/discover_models', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({provider,api_key}) });
      const data = await res.json();
      if (!data.ok) { setSettingsToast(data.error || 'Could not load models', true); }
      else {
        state.aiConfig = data.ai_config || state.aiConfig;
        document.getElementById('f-apikey').value = '';
        renderModelOrder(); refreshApiKeyBadge();
        setSettingsToast(`Loaded ${data.models.length} models for ${provider}. Drag to set priority.`);
      }
    } catch (e) { setSettingsToast('Could not reach the provider. Check your connection and key.', true); }
    finally { btn.disabled = false; btn.innerText = 'Verify & load'; }
  });
  document.getElementById('model-search').addEventListener('input', () => renderModelOrder());
  document.getElementById('btn-open-model-settings').addEventListener('click', () => openSettingsModal());
  document.getElementById('f-provider').addEventListener('change', () => {
    const provider = document.getElementById('f-provider').value;
    const info = (state.aiConfig.providers || {})[provider] || {};
    document.getElementById('f-apikey').value = '';
    const modelSearch = document.getElementById('model-search'); if (modelSearch) modelSearch.value = '';
    state.modelSearch = '';
    document.getElementById('f-apikey').placeholder = info.has_key ? 'Enter a new key to replace the saved key' : 'Paste your provider API key...';
    refreshApiKeyBadge();
    renderModelOrder();
  });
  document.querySelectorAll('[data-model-tier-filter]').forEach(button => {
    button.addEventListener('click', () => {
      state.modelTierFilter = button.dataset.modelTierFilter || 'all';
      renderModelOrder();
    });
  });
  document.getElementById('btn-dashboard').addEventListener('click', () => showPage('dashboard'));
  document.getElementById('btn-profiles-page').addEventListener('click', () => showPage('profiles'));
  document.getElementById('btn-usage-page').addEventListener('click', () => showPage('usage'));
  document.getElementById('btn-open-settings-from-usage').addEventListener('click', () => openSettingsModal());
  document.getElementById('btn-dashboard-manage-profiles').addEventListener('click', () => showPage('profiles'));
  document.getElementById('btn-manage-profiles').addEventListener('click', () => showPage('profiles'));

  document.getElementById('profile-search-page').addEventListener('input', renderProfilesPage);
  document.getElementById('btn-new-profile-page').addEventListener('click', () => openProfileCreate(false));
  document.getElementById('btn-create-profile').addEventListener('click', createProfileFromPage);
  CREATE_PROFILE_FIELDS.forEach(field => {
    const input = document.getElementById(field.id);
    if (!input) return;
    input.addEventListener('input', () => refreshCreateValidation());
    input.addEventListener('blur', () => {
      if (!state.createTouched) state.createTouched = {};
      state.createTouched[field.id] = true;
      refreshCreateValidation();
    });
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter') {
        e.preventDefault();
        if (!document.getElementById('btn-create-profile').disabled) createProfileFromPage();
        else refreshCreateValidation(true);
      }
    });
  });
  ['f-school', 'f-username', 'f-password', 'f-delay'].forEach(id => {
    const input = document.getElementById(id);
    if (input) input.addEventListener('input', () => refreshDashboardValidation());
  });
  document.getElementById('f-layout').addEventListener('change', async () => {
    const layout = document.getElementById('f-layout').value || 'corner';
    if (state.aiConfig) state.aiConfig.layout = layout;
    const provider = document.getElementById('f-provider').value || 'gemini';
    try {
      const res = await fetch('/api/save_ai_config', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ provider, model_order: state.aiConfig.model_order, smart_save: document.getElementById('f-smart-save').checked, layout })
      });
      const data = await res.json();
      if (data.ok) {
        if (data.ai_config) state.aiConfig = data.ai_config;
        setSettingsToast('HUD layout updated to "' + document.getElementById('f-layout').selectedOptions[0].textContent + '". Applies to the next session.');
      } else setSettingsToast(data.error || 'Could not save HUD layout', true);
    } catch (error) {
      setSettingsToast('Could not save HUD layout', true);
    }
  });
  document.getElementById('btn-cancel-profile-create').addEventListener('click', closeProfileCreate);
  document.getElementById('btn-open-dashboard-profile').addEventListener('click', () => showPage('dashboard'));
  document.getElementById('btn-delete-profile-page').addEventListener('click', async () => {
    const name = state.active_profile;
    if (!name || !state.profiles[name]) return;
    if (!window.confirm('Delete profile "' + name + '" and its saved session count?')) return;
    await deleteProfileByName(name);
  });
  document.getElementById('activity-modal-close').addEventListener('click', () => document.getElementById('activity-modal').classList.remove('open'));
  document.getElementById('activity-modal').addEventListener('click', e => { if (e.target.id === 'activity-modal') e.currentTarget.classList.remove('open'); });


  document.getElementById('resume-row').addEventListener('click', () => setResumeToggle(!state.resume));
  document.getElementById('bookwork-row').addEventListener('click', () => setBookworkToggle(!state.trackBookwork));

  document.getElementById('btn-toggle-pass').addEventListener('click', () => {
    const inp = document.getElementById('f-password');
    const btn = document.getElementById('btn-toggle-pass');
    inp.type = inp.type === 'password' ? 'text' : 'password';
    btn.innerText = inp.type === 'password' ? 'Show' : 'Hide';
  });

  document.getElementById('btn-toggle-key').addEventListener('click', () => {
    const inp = document.getElementById('f-apikey');
    const btn = document.getElementById('btn-toggle-key');
    inp.type = inp.type === 'password' ? 'text' : 'password';
    btn.innerText = inp.type === 'password' ? 'Show' : 'Hide';
  });

  document.getElementById('btn-save-profile').addEventListener('click', async () => {
    const name = state.active_profile;
    if (!name || !state.profiles[name]) {
      setToast('Create or select a profile on the Profiles page first.', true);
      showPage('profiles');
      if (!Object.keys(state.profiles || {}).length) openProfileCreate(true);
      return;
    }
    if (!refreshDashboardValidation()) {
      setToast('Complete all required fields before saving.', true);
      return;
    }
    const payload = gatherPayload();
    payload.profile_name = name;
    const button = document.getElementById('btn-save-profile');
    button.disabled = true;
    try {
      const res = await fetch('/api/save_profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not save profile changes.');
      state.profiles = data.profiles || state.profiles;
      if (data.sessions) state.sessions = data.sessions;
      refreshResumeSub(name);
      renderProfilesPage();
      setToast('Saved changes to "' + name + '"');
    } catch (error) {
      setToast(error.message || 'Could not save profile changes.', true);
    } finally {
      refreshDashboardValidation();
    }
  });

  function cancelLaunchAnimation() {
    state.launchCancelled = true;
    document.getElementById('launch-ai-overlay').classList.remove('open');
    setToast('Launch interrupted');
  }
  document.getElementById('btn-cancel-launch').addEventListener('click', cancelLaunchAnimation);

  document.getElementById('btn-launch').addEventListener('click', async () => {
    if (!state.active_profile || !state.profiles[state.active_profile]) {
      setToast('Create or select a profile before starting a session.', true);
      showPage('profiles');
      if (!Object.keys(state.profiles || {}).length) openProfileCreate(true);
      return;
    }
    const payload = gatherPayload();
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasProviderKey = Object.values(providers).some(p => p && p.has_key);
    if (!hasProviderKey || !payload.model_order.length || !state.selectedModel) {
      openSettingsModal('Add a provider key and load at least one model first', true, 'api');
      setTimeout(() => document.getElementById('f-apikey').focus(), 40);
      return;
    }
    state.launchCancelled = false;
    document.getElementById('launch-ai-overlay').classList.add('open');
    await new Promise(r => setTimeout(r, 420));
    if (state.launchCancelled) return;

    const res = await fetch('/api/launch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!data.ok) {
      document.getElementById('launch-ai-overlay').classList.remove('open');
      setToast(data.error || 'Could not launch', true);
    }
  });

  // ---------- First-time setup wizard (624 x 388) ----------
  const SETUP_STEPS = ['welcome', 'theme', 'provider', 'browser', 'done'];
  const SETUP_PIP_LABELS = ['Welcome', 'Appearance', 'Provider', 'Browser', 'Finish'];
  const SETUP_LAYOUT_LABELS = { 'top-wide': 'Top - Long', 'side': 'Side panel', 'corner': 'Corner', 'island': 'Floating island' };
  const SETUP_FOOT_NOTES = {
    welcome: 'Takes about a minute',
    theme: 'You can change this later in Settings',
    provider: 'Leave blank to skip for now',
    browser: 'You can change this later in Settings',
    done: ''
  };
  const SETUP_PROVIDERS = {
    gemini: {
      name: 'Google Gemini', short: 'Gemini', kicker: 'How to get a Gemini key',
      url: 'https://aistudio.google.com/apikey', urlLabel: 'aistudio.google.com/apikey',
      steps: [
        'Open Google AI Studio and sign in with your Google account.',
        'Click "Create API key" - the free tier is enough to start.',
        'Copy the key, paste it on the right, then press "Verify & continue".'
      ],
      note: 'Gemini is recommended because it has a free tier and understands image questions. Keys start with "AIza".'
    },
    openai: {
      name: 'OpenAI API', short: 'OpenAI', kicker: 'How to get an OpenAI API key',
      url: 'https://platform.openai.com/api-keys', urlLabel: 'platform.openai.com/api-keys',
      steps: [
        'Open the OpenAI Platform and sign in to your account.',
        'Go to API keys and click "Create new secret key" - it starts with sk-.',
        'Copy the key here and make sure the platform has billing credit.'
      ],
      note: 'A ChatGPT Plus or Pro subscription does not include API access. The API is billed separately on the OpenAI platform.'
    },
    deepseek: {
      name: 'DeepSeek', short: 'DeepSeek', kicker: 'How to get a DeepSeek API key',
      url: 'https://platform.deepseek.com/api_keys', urlLabel: 'platform.deepseek.com/api_keys',
      steps: [
        'Open the DeepSeek Platform and sign in to your account.',
        'Open "API keys" and click "Create new API key".',
        'Copy the key here and top up a small balance on DeepSeek first.'
      ],
      note: 'DeepSeek is text-focused and very cheap. Questions that contain images still need a vision-capable provider such as Gemini or OpenAI.'
    }
  };
  const SETUP_HUD_THEMES = {
    'opencode-dark': { name: 'X3 Carbon', bg: '#0b0b0d', border: '#2e2e34', text: '#f4f4f5', muted: '#a1a1aa', dot: '#4ade80', accent: '#60a5fa', track: '#1e1e22', pauseBg: 'rgba(34,211,238,.08)', pauseBorder: 'rgba(34,211,238,.4)', pauseText: '#22d3ee', stopBg: 'rgba(248,113,113,.08)', stopBorder: 'rgba(248,113,113,.4)', stopText: '#f87171' },
    'pitch': { name: 'Pitch', bg: '#0a0a0a', border: 'rgba(255,255,255,.18)', text: '#f5f5f5', muted: '#a3a3a3', dot: '#f5f5f5', accent: '#e5e5e5', track: 'rgba(255,255,255,.14)', pauseBg: 'rgba(255,255,255,.10)', pauseBorder: 'rgba(255,255,255,.28)', pauseText: '#f5f5f5', stopBg: '#f5f5f5', stopBorder: '#f5f5f5', stopText: '#0a0a0a' },
    'dark': { name: 'OKLCH Dark', bg: '#23243a', border: 'rgba(255,255,255,.14)', text: '#f0f0fa', muted: '#a9abc4', dot: '#6fe3c8', accent: '#8f86ff', track: 'rgba(255,255,255,.12)', pauseBg: 'rgba(120,110,255,.18)', pauseBorder: 'rgba(120,110,255,.4)', pauseText: '#b7b0ff', stopBg: 'rgba(255,110,110,.16)', stopBorder: 'rgba(255,110,110,.4)', stopText: '#ff9a9a' },
    'light': { name: 'OKLCH Light', bg: '#f7f7fb', border: 'rgba(30,30,60,.16)', text: '#1f2038', muted: '#62647d', dot: '#0f9f8a', accent: '#5b55d6', track: 'rgba(30,30,60,.12)', pauseBg: 'rgba(90,80,220,.10)', pauseBorder: 'rgba(90,80,220,.3)', pauseText: '#3f3ab0', stopBg: 'rgba(220,70,70,.10)', stopBorder: 'rgba(220,70,70,.3)', stopText: '#b83a3a' },
    'bw-ascii': { name: 'Dynamic ASCII', bg: '#f8f8f8', border: 'rgba(20,20,20,.18)', text: '#1a1a1a', muted: '#555555', dot: '#1a1a1a', accent: '#3a3a3a', track: 'rgba(20,20,20,.12)', pauseBg: 'rgba(20,20,20,.08)', pauseBorder: 'rgba(20,20,20,.25)', pauseText: '#1a1a1a', stopBg: '#1a1a1a', stopBorder: '#1a1a1a', stopText: '#ffffff' },
    'bw-ascii-inverted': { name: 'Dynamic ASCII Inverted', bg: '#171717', border: 'rgba(255,255,255,.2)', text: '#f5f5f5', muted: '#aaaaaa', dot: '#f5f5f5', accent: '#d4d4d4', track: 'rgba(255,255,255,.14)', pauseBg: 'rgba(255,255,255,.10)', pauseBorder: 'rgba(255,255,255,.28)', pauseText: '#f5f5f5', stopBg: '#f5f5f5', stopBorder: '#f5f5f5', stopText: '#111111' },
    'cyber-mint': { name: 'Cyber Mint', bg: '#12262a', border: 'rgba(120,240,200,.24)', text: '#e6fff8', muted: '#9cc9c0', dot: '#6ff0c8', accent: '#6fd8e8', track: 'rgba(120,240,210,.14)', pauseBg: 'rgba(110,215,235,.14)', pauseBorder: 'rgba(110,215,235,.4)', pauseText: '#9fe8f5', stopBg: 'rgba(255,120,110,.15)', stopBorder: 'rgba(255,120,110,.4)', stopText: '#ff9f96' }
  };
  const setupState = { step: 0, provider: 'gemini', theme: 'opencode-dark', layout: 'corner', providerStatus: {}, busy: false };

  function setupRenderPips() {
    const pips = document.getElementById('setup-pips');
    if (!pips) return;
    pips.innerHTML = SETUP_PIP_LABELS.map(label => '<span class="setup-pip"><i></i>' + label + '</span>').join('');
  }
  function setupNextLabel() {
    const key = SETUP_STEPS[setupState.step];
    if (key === 'welcome') return 'Get started';
    if (key === 'provider') {
      const inp = document.getElementById('setup-apikey');
      return inp && inp.value.trim() ? 'Verify & continue' : 'Continue';
    }
    if (key === 'done') return 'Finish setup';
    return 'Continue';
  }
  function setupSetBusy(busy) {
    setupState.busy = Boolean(busy);
    ['setup-next', 'setup-back', 'setup-skip'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.disabled = Boolean(busy);
    });
  }
  function setupRenderLayoutButtons() {
    document.querySelectorAll('.setup-layout-btn').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-layout') === setupState.layout);
    });
  }
  function setupRenderHudPreview() {
    const t = SETUP_HUD_THEMES[setupState.theme] || SETUP_HUD_THEMES['opencode-dark'];
    const card = document.getElementById('setup-hud-card');
    const preview = document.getElementById('setup-hud-preview');
    if (!card || !preview) return;
    preview.setAttribute('data-layout', setupState.layout || 'corner');
    card.style.background = t.bg; card.style.borderColor = t.border; card.style.color = t.text;
    document.getElementById('setup-hud-dot').style.background = t.dot;
    document.getElementById('setup-hud-title').style.color = t.text;
    document.getElementById('setup-hud-sub').style.color = t.muted;
    const bar = document.getElementById('setup-hud-bar-fill');
    bar.style.background = t.accent; bar.parentElement.style.background = t.track;
    const pause = document.getElementById('setup-hud-pause');
    pause.style.background = t.pauseBg; pause.style.borderColor = t.pauseBorder; pause.style.color = t.pauseText;
    const stop = document.getElementById('setup-hud-stop');
    stop.style.background = t.stopBg; stop.style.borderColor = t.stopBorder; stop.style.color = t.stopText;
  }
  function setupRefreshProviderSaved() {
    const provider = setupState.provider;
    const info = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
    const note = document.getElementById('setup-key-saved');
    if (!note) return;
    if (info.has_key) {
      const count = (info.models || []).length;
      note.innerHTML = '<b>Saved</b> ' + (info.masked || '') + (count ? ' - ' + count + ' model' + (count === 1 ? '' : 's') + ' loaded' : '') + '. Leave the field blank to keep this key.';
    } else {
      note.textContent = 'No key saved for ' + SETUP_PROVIDERS[provider].name + ' yet.';
    }
  }
  function setupSelectProvider(provider) {
    if (!SETUP_PROVIDERS[provider]) provider = 'gemini';
    setupState.provider = provider;
    document.querySelectorAll('.setup-provider-btn').forEach(btn => {
      const active = btn.getAttribute('data-setup-provider') === provider;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    const info = SETUP_PROVIDERS[provider];
    document.getElementById('setup-tutorial-kicker').textContent = info.kicker;
    const link = document.getElementById('setup-tutorial-link');
    link.textContent = info.urlLabel; link.href = info.url;
    document.getElementById('setup-tutorial-steps').innerHTML = info.steps.map(s => '<li>' + s + '</li>').join('');
    document.getElementById('setup-tutorial-note').textContent = info.note;
    document.getElementById('setup-key-label').textContent = info.name + ' API key';
    document.getElementById('setup-apikey').placeholder = 'Paste your ' + info.short + ' API key...';
    setupRefreshProviderSaved();
    if (!setupState.providerStatus[provider]) {
      const status = document.getElementById('setup-key-status');
      if (status) { status.className = 'setup-status'; status.textContent = 'Keys are stored locally in encrypted form on this Windows account.'; }
    }
    if (SETUP_STEPS[setupState.step] === 'provider') setupRenderChrome();
  }
  function setupRenderChrome() {
    const step = setupState.step;
    const key = SETUP_STEPS[step];
    document.querySelectorAll('#setup-pips .setup-pip').forEach((pip, idx) => {
      pip.classList.toggle('active', idx === step);
      pip.classList.toggle('done', idx < step);
    });
    const now = document.getElementById('setup-step-now'); if (now) now.textContent = String(step + 1);
    const total = document.getElementById('setup-step-total'); if (total) total.textContent = String(SETUP_STEPS.length);
    const back = document.getElementById('setup-back'); if (back) back.hidden = step === 0;
    const skip = document.getElementById('setup-skip'); if (skip) skip.hidden = key === 'done';
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    const note = document.getElementById('setup-foot-note'); if (note) note.textContent = SETUP_FOOT_NOTES[key] || '';
  }
  function setupRenderSummary() {
    const wrap = document.getElementById('setup-summary');
    if (!wrap) return;
    const themeSel = document.getElementById('setup-theme');
    const themeLabel = themeSel && themeSel.selectedOptions.length ? themeSel.selectedOptions[0].textContent : 'X3 Carbon';
    const layoutLabel = SETUP_LAYOUT_LABELS[setupState.layout] || 'Corner';
    const provider = setupState.provider;
    const info = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
    const models = (info.models || []).length;
    let provLine = SETUP_PROVIDERS[provider].name;
    let provSub = 'No key added yet - you can add one later in Settings';
    if (info.has_key) {
      provLine = SETUP_PROVIDERS[provider].name + ' connected';
      provSub = models ? (models + ' model' + (models === 1 ? '' : 's') + ' loaded, priority ranked automatically') : 'API key saved';
    }
    const browserSel = document.getElementById('setup-browser');
    const preferred = browserSel && browserSel.selectedOptions.length ? browserSel.selectedOptions[0].textContent : 'Automatic';
    const enabled = ['edge', 'chrome', 'firefox', 'brave'].filter(id => {
      const el = document.getElementById('setup-support-' + id); return el && el.checked;
    }).map(id => ({ edge: 'Edge', chrome: 'Chrome', firefox: 'Firefox', brave: 'Brave' }[id]));
    const browserSub = enabled.length ? ('Enabled: ' + enabled.join(', ')) : 'No extra browser enabled - Chromium backup will be downloaded';
    wrap.innerHTML =
      '<div class="setup-summary-row"><div class="setup-summary-k">Appearance</div><div class="setup-summary-v">' + themeLabel + ' HUD - ' + layoutLabel + '<small>Workspace stays X3 Carbon</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">AI provider</div><div class="setup-summary-v">' + provLine + '<small>' + provSub + '</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">Browser</div><div class="setup-summary-v">' + preferred + '<small>' + browserSub + '</small></div></div>';
  }
  function setupGo(step) {
    const max = SETUP_STEPS.length - 1;
    setupState.step = Math.max(0, Math.min(max, Number(step) || 0));
    const key = SETUP_STEPS[setupState.step];
    document.querySelectorAll('.setup-step').forEach(el => el.classList.toggle('active', el.getAttribute('data-setup-step') === key));
    if (key === 'theme') {
      setupState.theme = document.getElementById('setup-theme').value || 'opencode-dark';
      applyTheme(setupState.theme);
      setupRenderLayoutButtons();
      setupRenderHudPreview();
    }
    if (key === 'provider') setupRefreshProviderSaved();
    if (key === 'done') setupRenderSummary();
    setupRenderChrome();
    const body = document.getElementById('setup-body'); if (body) body.scrollTop = 0;
    if (key === 'provider') { setTimeout(() => { try { document.getElementById('setup-apikey').focus({ preventScroll: true }); } catch (e) {} }, 50); }
  }
  function setupOpen() {
    setupState.step = 0;
    setupState.providerStatus = {};
    setupState.busy = false;
    const savedProvider = Object.keys(state.aiConfig.providers || {}).find(name => state.aiConfig.providers[name] && state.aiConfig.providers[name].has_key);
    setupState.provider = savedProvider || 'gemini';
    setupState.theme = SETUP_HUD_THEMES[state.theme] ? state.theme : 'opencode-dark';
    setupState.layout = (state.aiConfig && SETUP_LAYOUT_LABELS[state.aiConfig.layout]) ? state.aiConfig.layout : 'corner';
    document.getElementById('setup-theme').value = setupState.theme;
    const keyInput = document.getElementById('setup-apikey');
    keyInput.value = ''; keyInput.type = 'password';
    document.getElementById('setup-key-toggle').textContent = 'Show';
    document.getElementById('setup-browser').value = state.preferredBrowser || 'auto';
    const enabled = new Set(Array.isArray(state.browserSupport) && state.browserSupport.length ? state.browserSupport : ['edge']);
    ['edge', 'chrome', 'firefox', 'brave'].forEach(id => {
      const el = document.getElementById('setup-support-' + id); if (el) el.checked = enabled.has(id);
    });
    setupRenderPips();
    setupRenderLayoutButtons();
    setupRenderHudPreview();
    setupSelectProvider(setupState.provider);
    setupSetBusy(false);
    setupGo(0);
    document.getElementById('setup-wizard').classList.add('open');
  }
  async function setupVerifyKey(advance) {
    const provider = setupState.provider;
    const keyEl = document.getElementById('setup-apikey');
    const key = (keyEl.value || '').trim();
    if (!key) { if (advance) setupGo(setupState.step + 1); return; }
    const status = document.getElementById('setup-key-status');
    setupSetBusy(true);
    status.className = 'setup-status pending';
    status.textContent = 'Checking the key with ' + SETUP_PROVIDERS[provider].name + '...';
    try {
      const res = await fetch('/api/discover_models', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, api_key: key })
      });
      const data = await res.json();
      if (data && data.ok) {
        if (data.ai_config) state.aiConfig = data.ai_config;
        const info = (state.aiConfig.providers || {})[provider] || {};
        const count = Array.isArray(data.models) ? data.models.length : ((info.models || []).length);
        setupState.providerStatus[provider] = { ok: true, count };
        keyEl.value = '';
        keyEl.type = 'password';
        document.getElementById('setup-key-toggle').textContent = 'Show';
        status.className = 'setup-status ok';
        status.textContent = 'Connected - ' + count + ' model' + (count === 1 ? '' : 's') + ' loaded. Priority is ranked automatically.';
        refreshApiKeyBadge(); renderModelOrder();
        setupSetBusy(false);
        setupRefreshProviderSaved();
        if (advance) setupGo(setupState.step + 1);
        return;
      }
      setupState.providerStatus[provider] = { ok: false, error: (data && data.error) || 'Could not verify this key.' };
      status.className = 'setup-status err';
      status.textContent = setupState.providerStatus[provider].error;
    } catch (e) {
      status.className = 'setup-status err';
      status.textContent = 'Could not reach the provider. Check your connection, then try again or leave the key blank.';
    }
    const note = document.getElementById('setup-foot-note');
    if (note) note.textContent = 'Fix the key, or clear the field to continue without one';
    setupSetBusy(false);
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
  }
  async function setupNext() {
    if (setupState.busy) return;
    const key = SETUP_STEPS[setupState.step];
    if (key === 'provider') {
      const typed = (document.getElementById('setup-apikey').value || '').trim();
      if (typed) { await setupVerifyKey(true); return; }
      setupGo(setupState.step + 1); return;
    }
    if (key === 'theme') {
      setupState.theme = document.getElementById('setup-theme').value || 'opencode-dark';
      if (!SETUP_HUD_THEMES[setupState.theme]) setupState.theme = 'opencode-dark';
    }
    if (key === 'done') { await setupComplete(false); return; }
    setupGo(setupState.step + 1);
  }
  async function setupComplete(skipped) {
    const theme = skipped ? (state.theme || 'opencode-dark') : (document.getElementById('setup-theme').value || 'opencode-dark');
    const provider = setupState.provider || 'gemini';
    const layout = setupState.layout || 'corner';
    const preferred = document.getElementById('setup-browser').value || 'auto';
    let support = ['brave', 'chrome', 'firefox', 'edge'].filter(id => {
      const el = document.getElementById('setup-support-' + id); return el && el.checked;
    });
    if (['brave', 'chrome', 'firefox', 'edge'].includes(preferred) && !support.includes(preferred)) support.push(preferred);
    if (!support.length) { support = []; }
    state.theme = theme;
    state.preferredBrowser = support.length ? preferred : 'chromium';
    state.browserSupport = support;
    if (!state.aiConfig) state.aiConfig = { providers: {}, model_order: [], smart_save: true, layout: 'corner' };
    if (!skipped) state.aiConfig.layout = layout;
    applyTheme(state.theme);
    if (!skipped) {
      const jobs = [
        fetch('/api/save_ai_config', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ provider, model_order: state.aiConfig.model_order || [], smart_save: state.aiConfig.smart_save !== false, layout })
        }).catch(() => null),
        fetch('/api/save_settings', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ theme: state.theme, preferred_browser: state.preferredBrowser, browser_support: state.browserSupport })
        }).catch(() => null)
      ];
      await Promise.all(jobs);
    }
    try {
      await fetch('/api/onboarding/complete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    } catch (e) {}
    state.onboardingComplete = true;
    document.getElementById('setup-wizard').classList.remove('open');
    document.body.classList.remove('onboarding-open');
    refreshApiKeyBadge(); renderModelOrder(); refreshUsageUI();
    if (skipped) setToast('Setup skipped - finish it any time in Settings');
    else setToast('Setup complete');
    enterWorkspace();
  }
  async function setupSkip() {
    if (setupState.busy) return;
    setupSetBusy(true);
    await setupComplete(true);
  }
  function enterWorkspace() {
    if (state.active_profile && state.profiles[state.active_profile]) {
      loadFormFromProfile(state.active_profile);
      showPage('dashboard');
    } else {
      const first = Object.keys(state.profiles || {})[0];
      if (first) {
        loadFormFromProfile(first);
        showPage('dashboard');
      } else {
        clearForm();
        showPage('profiles');
        openProfileCreate(true);
      }
    }
  }
  document.getElementById('setup-next').addEventListener('click', setupNext);
  document.getElementById('setup-back').addEventListener('click', () => { if (!setupState.busy) setupGo(setupState.step - 1); });
  document.getElementById('setup-skip').addEventListener('click', setupSkip);
  document.querySelectorAll('.setup-provider-btn').forEach(btn => {
    btn.addEventListener('click', () => setupSelectProvider(btn.getAttribute('data-setup-provider')));
  });
  document.querySelectorAll('.setup-layout-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      setupState.layout = btn.getAttribute('data-layout') || 'corner';
      setupRenderLayoutButtons(); setupRenderHudPreview();
    });
  });
  document.getElementById('setup-theme').addEventListener('change', (e) => {
    setupState.theme = e.target.value || 'opencode-dark';
    applyTheme(setupState.theme);
    setupRenderHudPreview();
  });
  document.getElementById('setup-apikey').addEventListener('input', () => {
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    const status = document.getElementById('setup-key-status');
    if (status && status.classList.contains('err')) {
      status.className = 'setup-status'; status.textContent = 'Keys are stored locally in encrypted form on this Windows account.';
    }
    const note = document.getElementById('setup-foot-note'); if (note) note.textContent = SETUP_FOOT_NOTES.provider || '';
  });
  document.getElementById('setup-apikey').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); setupNext(); }
  });
  document.getElementById('setup-key-toggle').addEventListener('click', () => {
    const inp = document.getElementById('setup-apikey'); const btn = document.getElementById('setup-key-toggle');
    inp.type = inp.type === 'password' ? 'text' : 'password';
    btn.textContent = inp.type === 'password' ? 'Show' : 'Hide';
  });
  document.getElementById('setup-wizard').addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    const t = e.target;
    if (!t || ['BUTTON', 'A', 'INPUT', 'SELECT'].includes(t.tagName)) return;
    e.preventDefault(); setupNext();
  });

  // ---------- Settings: Storage tab & maintenance confirmation ----------
  const MAINT_ACTIONS = {
    'clear-cache': {
      kicker: 'Clear downloads & cache',
      title: 'Remove downloads and cache?',
      desc: 'TurboSparx closes, removes the items below, then reopens and downloads fresh copies. This can take a few minutes.',
      confirmLabel: 'Clear & re-download',
      items: [
        ['remove', 'Downloaded runtime, packages and browser engines'],
        ['remove', 'Browser session data, cached answers and setup logs'],
        ['keep', 'Profiles, API keys and settings'],
        ['keep', 'Usage history and preferences']
      ],
      requireText: '',
      closingKicker: 'Clearing downloads & cache',
      closingDesc: 'TurboSparx is closing and removing the downloaded files. Setup reopens automatically and downloads fresh copies. Keep this PC on while it finishes.'
    },
    'uninstall': {
      kicker: 'Uninstall',
      title: 'Uninstall TurboSparx?',
      desc: 'This permanently deletes the whole TurboSparx folder from this PC, including everything listed below. This cannot be undone.',
      confirmLabel: 'Uninstall TurboSparx',
      items: [
        ['remove', 'The TurboSparx app, runtime and downloads'],
        ['remove', 'Profiles, API keys, history and cached answers']
      ],
      requireText: 'UNINSTALL',
      closingKicker: 'Uninstalling TurboSparx',
      closingDesc: 'TurboSparx is closing and deleting its folder. The window closes when removal finishes.'
    }
  };
  let maintState = { kind: 'clear-cache', confirmLabel: 'Confirm', running: false };

  function formatStorageBytes(bytes) {
    let n = Number(bytes) || 0;
    if (n < 1024) return Math.round(n) + ' B';
    const units = ['KB', 'MB', 'GB', 'TB'];
    let i = -1;
    do { n /= 1024; i += 1; } while (n >= 1024 && i < units.length - 1);
    return (n >= 100 ? n.toFixed(0) : n.toFixed(1)) + ' ' + units[i];
  }
  function storageItemHtml(item) {
    return '<div class="storage-item' + (item.kept ? ' is-kept' : '') + '">' +
      '<div><div class="storage-item-label">' + item.label + '</div><div class="storage-item-detail">' + item.detail + '</div></div>' +
      '<div class="storage-item-size">' + formatStorageBytes(item.size) + '</div></div>';
  }
  async function loadStorageInfo() {
    const list = document.getElementById('storage-list');
    const kept = document.getElementById('storage-kept-list');
    const total = document.getElementById('storage-total-size');
    if (list) list.innerHTML = '<div class="model-note" style="padding:12px;">Calculating sizes...</div>';
    if (kept) kept.innerHTML = '';
    if (total) total.textContent = '--';
    try {
      const res = await fetch('/api/storage');
      const data = await res.json();
      if (!data || !data.ok || !Array.isArray(data.items)) throw new Error('Storage information is unavailable.');
      const removable = data.items.filter(item => !item.kept);
      const keptItems = data.items.filter(item => item.kept);
      if (total) total.textContent = formatStorageBytes(data.removable_total || 0);
      if (list) list.innerHTML = removable.length ? removable.map(storageItemHtml).join('') : '<div class="model-note" style="padding:12px;">Nothing to clear.</div>';
      if (kept) kept.innerHTML = keptItems.length ? keptItems.map(storageItemHtml).join('') : '<div class="model-note" style="padding:12px;">No saved data yet.</div>';
    } catch (e) {
      if (list) list.innerHTML = '<div class="model-note" style="padding:12px;">Storage details are unavailable right now.</div>';
    }
  }
  function openMaintenanceModal(kind) {
    const cfg = MAINT_ACTIONS[kind];
    if (!cfg) return;
    maintState = { kind, confirmLabel: cfg.confirmLabel, running: false };
    document.getElementById('maint-kicker').textContent = cfg.kicker;
    document.getElementById('maint-title').textContent = cfg.title;
    document.getElementById('maint-desc').textContent = cfg.desc;
    document.getElementById('maint-list').hidden = false;
    document.getElementById('maint-list').innerHTML = cfg.items.map(item => '<li class="' + (item[0] === 'keep' ? 'keep' : 'remove') + '">' + item[1] + '</li>').join('');
    const wrap = document.getElementById('maint-confirm-wrap');
    const input = document.getElementById('maint-confirm-input');
    wrap.hidden = !cfg.requireText;
    input.value = '';
    input.setAttribute('placeholder', cfg.requireText || '');
    document.getElementById('maint-error').textContent = '';
    const btn = document.getElementById('maint-confirm');
    btn.textContent = cfg.confirmLabel;
    btn.disabled = Boolean(cfg.requireText);
    document.getElementById('maint-actions-row').hidden = false;
    document.getElementById('maint-closing').hidden = true;
    document.getElementById('maint-modal').classList.add('open');
    setTimeout(() => { try { if (cfg.requireText) input.focus(); else btn.focus(); } catch (e) {} }, 40);
  }
  function closeMaintenanceModal() {
    if (maintState.running) return;
    document.getElementById('maint-modal').classList.remove('open');
  }
  async function runMaintenanceAction() {
    if (maintState.running) return;
    const cfg = MAINT_ACTIONS[maintState.kind];
    const input = document.getElementById('maint-confirm-input');
    if (cfg.requireText && (input.value || '').trim().toUpperCase() !== cfg.requireText) return;
    const btn = document.getElementById('maint-confirm');
    maintState.running = true;
    btn.disabled = true;
    btn.textContent = 'Working...';
    document.getElementById('maint-error').textContent = '';
    try {
      const res = await fetch(maintState.kind === 'uninstall' ? '/api/uninstall' : '/api/clear_cache', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirm: true })
      });
      const data = await res.json();
      if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'The action could not be started.');
      document.getElementById('maint-actions-row').hidden = true;
      document.getElementById('maint-confirm-wrap').hidden = true;
      document.getElementById('maint-desc').textContent = '';
      document.getElementById('maint-list').innerHTML = '';
      document.getElementById('maint-list').hidden = true;
      document.getElementById('maint-error').textContent = '';
      document.getElementById('maint-closing-kicker').textContent = cfg.closingKicker;
      document.getElementById('maint-closing-desc').textContent = cfg.closingDesc;
      document.getElementById('maint-closing').hidden = false;
      document.getElementById('maint-title').textContent = maintState.kind === 'uninstall' ? 'Uninstalling TurboSparx' : 'Clearing downloads & cache';
    } catch (e) {
      maintState.running = false;
      btn.disabled = false;
      btn.textContent = cfg.confirmLabel;
      document.getElementById('maint-error').textContent = (e && e.message) ? e.message : 'Could not start this action.';
    }
  }
  document.getElementById('tab-btn-storage').addEventListener('click', () => switchSettingsTab('storage'));
  document.getElementById('btn-refresh-storage').addEventListener('click', loadStorageInfo);
  document.getElementById('btn-clear-cache').addEventListener('click', () => openMaintenanceModal('clear-cache'));
  document.getElementById('btn-rerun-wizard').addEventListener('click', () => {
    document.getElementById('maint-modal').classList.remove('open');
    ['activity-modal', 'secret-accent-modal', 'launch-ai-overlay'].forEach(id => {
      const el = document.getElementById(id); if (el) el.classList.remove('open');
    });
    document.body.classList.add('onboarding-open');
    setupOpen();
  });
  document.getElementById('btn-uninstall-app').addEventListener('click', () => openMaintenanceModal('uninstall'));
  document.getElementById('maint-cancel').addEventListener('click', closeMaintenanceModal);
  document.getElementById('maint-confirm').addEventListener('click', runMaintenanceAction);
  document.getElementById('maint-confirm-input').addEventListener('input', (e) => {
    const cfg = MAINT_ACTIONS[maintState.kind];
    const btn = document.getElementById('maint-confirm');
    if (btn) btn.disabled = Boolean(cfg && cfg.requireText) && (e.target.value || '').trim().toUpperCase() !== ((cfg && cfg.requireText) || '');
  });
  document.getElementById('maint-confirm-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); if (!document.getElementById('maint-confirm').disabled) runMaintenanceAction(); }
  });
  document.getElementById('maint-modal').addEventListener('click', (e) => { if (e.target.id === 'maint-modal') closeMaintenanceModal(); });

  async function init() {
    const res = await fetch('/api/state');
    const data = await res.json();
    if (data.has_app_image) document.getElementById('brand-img').src = '/image.png';
    state.profiles = data.profiles || {};
    state.active_profile = data.active_profile || '';
    state.firstRunProfileRequired = !Object.keys(state.profiles).length;
    state.onboardingComplete = data.onboarding_complete !== false;
    state.recentActivity = data.recent_activity || [];
    state.preferredBrowser = data.preferred_browser || 'auto';
    state.browserSupport = Array.isArray(data.browser_support) ? data.browser_support : ['edge'];
    state.sessions = data.sessions || { default: { questions_solved: 0 }, profiles: {} };
    renderRecentActivity();
    renderProfilesPage();
    state.active_profile = data.active_profile || '';
    state.savedApiKey = data.api_key || '';
    state.aiConfig = data.ai_config || state.aiConfig;
    const availableProvider = (state.aiConfig.model_order && state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider)
      || Object.keys(state.aiConfig.providers || {}).find(name => state.aiConfig.providers[name] && state.aiConfig.providers[name].has_key)
      || 'gemini';
    document.getElementById('f-provider').value = availableProvider;
    if (data.key_info) state.keyInfo = data.key_info;
    if (data.usage) state.usage = data.usage;
    setBookworkToggle(data.track_bookwork !== undefined ? Boolean(data.track_bookwork) : true);
    renderThemeGrid();
    applyTheme(data.theme || 'opencode-dark');
    refreshApiKeyBadge();
    renderModelOrder();
    refreshUsageUI();

    document.getElementById('f-apikey').value = '';

    if (!state.onboardingComplete) {
      // Fresh install: run the first-time setup wizard before the profile form opens.
      document.body.classList.add('onboarding-open');
      setupOpen();
      return;
    }
    enterWorkspace();
  }


  // Secret accent controls: available only while Dynamic ASCII Inverted is equipped.
  let secretHue = 0, secretSat = 1, secretVal = 1, secretRainbowTimer = null;
  let zCount = 0, zLast = 0;
  function hsvToHex(h,s,v) {
    const c=v*s, x=c*(1-Math.abs((h/60)%2-1)), m=v-c; let a=[0,0,0];
    if(h<60)a=[c,x,0]; else if(h<120)a=[x,c,0]; else if(h<180)a=[0,c,x]; else if(h<240)a=[0,x,c]; else if(h<300)a=[x,0,c]; else a=[c,0,x];
    return '#'+a.map(n=>Math.round((n+m)*255).toString(16).padStart(2,'0')).join('');
  }
  function hexRgb(hex) { const h=hex.replace('#',''); const n=parseInt(h,16); return [(n>>16)&255,(n>>8)&255,n&255]; }
  function rgbHsv(r,g,b) { r/=255;g/=255;b/=255; const mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn; let h=0;
    if(d){if(mx===r)h=60*(((g-b)/d)%6);else if(mx===g)h=60*((b-r)/d+2);else h=60*((r-g)/d+4);} if(h<0)h+=360; return [h,mx===0?0:d/mx,mx]; }
  function applyAccent(hex) {
    if(!/^#[0-9a-f]{6}$/i.test(hex)) return;
    stopRainbowAccent(); document.documentElement.style.setProperty('--indigo', hex);
    document.documentElement.style.setProperty('--mint', hex); document.documentElement.style.setProperty('--ui-accent',hex);
    localStorage.setItem('turbosparx_secret_accent',hex);
    fetch('/api/save_accent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({accent_color:hex})}).catch(()=>{});
    document.getElementById('secret-hex')?.setAttribute('value',hex);
  }
  function applySavedAccent() { const c=localStorage.getItem('turbosparx_secret_accent'); if(c) { document.documentElement.style.setProperty('--indigo',c);document.documentElement.style.setProperty('--mint',c);document.documentElement.style.setProperty('--ui-accent',c);fetch('/api/save_accent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({accent_color:c})}).catch(()=>{}); } }
  function stopRainbowAccent() { if(secretRainbowTimer){clearInterval(secretRainbowTimer);secretRainbowTimer=null;} document.documentElement.classList.remove('ts-rainbow-accent'); }
  function startRainbowAccent() { stopRainbowAccent(); let h=0; secretRainbowTimer=setInterval(()=>{h=(h+1.4)%360;const c=hsvToHex(h,0.72,1);document.documentElement.style.setProperty('--indigo',c);document.documentElement.style.setProperty('--mint',c);document.documentElement.style.setProperty('--ui-accent',c);},35); }
  function updateHsvPicker() {
    const panel=document.getElementById('hsv-sv'); if(panel) panel.style.background=`linear-gradient(to top,#000,transparent),linear-gradient(to right,#fff,hsl(${secretHue} 100% 50%))`;
    const cur=document.getElementById('hsv-cursor'); if(cur){cur.style.left=(secretSat*100)+'%';cur.style.top=((1-secretVal)*100)+'%';}
    const hex=hsvToHex(secretHue,secretSat,secretVal); const rgb=hexRgb(hex);
    document.getElementById('secret-hex').value=hex; document.getElementById('secret-rgb').value=`rgb(${rgb.join(', ')})`;
  }
  function openSecretAccent() { updateHsvPicker();document.getElementById('secret-accent-modal').classList.add('open'); }
  document.addEventListener('keydown', e => {
    if (state.theme !== 'bw-ascii-inverted' || e.ctrlKey || e.altKey || e.metaKey) { zCount=0; return; }
    if (e.key.toLowerCase() !== 'z') { if(Date.now()-zLast>850)zCount=0; return; }
    const now=Date.now(); zCount=(now-zLast<850)?zCount+1:1; zLast=now;
    if(zCount>=3){zCount=0;openSecretAccent();}
  });
  document.getElementById('secret-close').addEventListener('click',()=>document.getElementById('secret-accent-modal').classList.remove('open'));
  document.getElementById('secret-accent-modal').addEventListener('click',e=>{if(e.target.id==='secret-accent-modal')e.currentTarget.classList.remove('open');});
  document.getElementById('hsv-hue').addEventListener('input',e=>{secretHue=Number(e.target.value);updateHsvPicker();});
  const hsvPanel=document.getElementById('hsv-sv'); let hsvDown=false;
  function updateSvFromPointer(e){const r=hsvPanel.getBoundingClientRect();secretSat=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));secretVal=1-Math.max(0,Math.min(1,(e.clientY-r.top)/r.height));updateHsvPicker();}
  hsvPanel.addEventListener('pointerdown',e=>{hsvDown=true;hsvPanel.setPointerCapture(e.pointerId);updateSvFromPointer(e);});
  hsvPanel.addEventListener('pointermove',e=>{if(hsvDown)updateSvFromPointer(e);});
  hsvPanel.addEventListener('pointerup',()=>hsvDown=false); hsvPanel.addEventListener('pointercancel',()=>hsvDown=false);
  document.getElementById('secret-hex').addEventListener('change',e=>{const v=e.target.value.trim();if(/^#[0-9a-f]{6}$/i.test(v)){[secretHue,secretSat,secretVal]=rgbHsv(...hexRgb(v));document.getElementById('hsv-hue').value=secretHue;updateHsvPicker();}});
  document.getElementById('secret-rgb').addEventListener('change',e=>{const m=e.target.value.match(/^(?:rgb\\()?\\s*(\\d{1,3})\\s*,\\s*(\\d{1,3})\\s*,\\s*(\\d{1,3})\\s*\\)?$/i);if(m){const a=m.slice(1).map(Number);if(a.every(x=>x<=255)){[secretHue,secretSat,secretVal]=rgbHsv(...a);document.getElementById('hsv-hue').value=secretHue;updateHsvPicker();}}});
  document.getElementById('secret-apply').addEventListener('click',()=>{applyAccent(document.getElementById('secret-hex').value.trim());document.getElementById('secret-accent-modal').classList.remove('open');});
  document.getElementById('secret-rainbow').addEventListener('click',()=>{startRainbowAccent();document.getElementById('secret-accent-modal').classList.remove('open');});
  document.getElementById('secret-reset').addEventListener('click',()=>{stopRainbowAccent();localStorage.removeItem('turbosparx_secret_accent');document.documentElement.style.removeProperty('--indigo');document.documentElement.style.removeProperty('--mint');document.documentElement.style.removeProperty('--ui-accent');fetch('/api/save_accent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({accent_color:''})}).catch(()=>{});});

  document.querySelectorAll('[data-tip]').forEach(el => { el.setAttribute('aria-label', el.getAttribute('data-tip')); el.setAttribute('title', el.getAttribute('data-tip')); });
  init();
</script>
</body>
</html>
"""


def _path_size_bytes(path):
    """Best-effort recursive byte size for a file or folder."""
    try:
        path = Path(path)
        if path.is_file():
            return path.stat().st_size
        if path.is_dir():
            total = 0
            for base, _dirs, files in os.walk(path):
                for file_name in files:
                    try:
                        total += os.path.getsize(os.path.join(base, file_name))
                    except OSError:
                        pass
            return total
    except OSError:
        pass
    return 0


def get_storage_report():
    """Describe what the 'Clear downloads & cache' action removes and what it keeps."""
    runtime = RUNTIME_DIR
    items = []

    def add_item(key, label, detail, size, exists, kept=False):
        items.append({"key": key, "label": label, "detail": detail, "size": int(size or 0),
                      "exists": bool(exists), "kept": bool(kept)})

    runtime_specs = [
        ("python", "Python runtime", "Private Python downloaded during setup", runtime / "python"),
        ("venv", "Python packages", "Playwright, Google GenAI & keyboard packages", runtime / "venv"),
        ("browsers", "Browser engines", "Browsers downloaded for Chrome, Edge, Firefox & Chromium support", runtime / "browsers"),
    ]
    for key, label, detail, path in runtime_specs:
        add_item(key, label, detail, _path_size_bytes(path), path.exists())

    profile_dirs = [p for p in runtime.glob("app_profile_*") if p.is_dir()] if runtime.is_dir() else []
    add_item("browser_profile", "Browser session data", "Workspace browser profile & its local site data",
             sum(_path_size_bytes(p) for p in profile_dirs), bool(profile_dirs))

    other_runtime = 0
    other_exists = False
    if runtime.is_dir():
        for child in runtime.iterdir():
            try:
                if child.is_file():
                    other_runtime += child.stat().st_size
                    other_exists = True
                elif child.is_dir() and child.name not in ("python", "venv", "browsers") and not child.name.startswith("app_profile_"):
                    size = _path_size_bytes(child)
                    other_runtime += size
                    other_exists = other_exists or child.exists()
            except OSError:
                pass
    add_item("runtime_misc", "Setup logs & temp files", "Setup status, logs and leftover installers", other_runtime, other_exists)

    add_item("response_cache", "AI response cache", "Previously solved questions cached on this PC",
             _path_size_bytes(RESPONSE_CACHE_FILE), RESPONSE_CACHE_FILE.exists())

    kept_specs = [
        ("profiles", "Profiles & Sparx logins", "profiles.json, session.json, bookwork_codes.txt",
         [PROFILES_FILE, SESSION_FILE, BOOKWORK_FILE]),
        ("keys", "API keys & provider settings", "ai_config.json, apikey.enc, apikey.txt",
         [AI_CONFIG_FILE, API_KEY_ENC_FILE, API_KEY_FILE]),
        ("stats", "Usage & activity history", "usage.json, recent_activity.json",
         [USAGE_FILE, RECENT_ACTIVITY_FILE]),
    ]
    for key, label, detail, paths in kept_specs:
        size = sum(_path_size_bytes(p) for p in paths)
        exists = any(p.exists() for p in paths)
        add_item(key, label, detail, size, exists, kept=True)

    removable_total = sum(item["size"] for item in items if not item["kept"])
    kept_total = sum(item["size"] for item in items if item["kept"])
    return {"ok": True, "items": items, "removable_total": removable_total, "kept_total": kept_total,
            "root": str(APP_ROOT_DIR)}


_POST_EXIT_MAINTENANCE_SCRIPT = r"""param(
    [Parameter(Mandatory=$true)][ValidateSet('clear-cache','uninstall')][string]$Action,
    [Parameter(Mandatory=$true)][int]$WaitPid,
    [Parameter(Mandatory=$true)][string]$Root
)
$ErrorActionPreference = 'SilentlyContinue'
$logFile = Join-Path $env:TEMP 'turbosparx_maintenance.log'
$Root = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
$rootPrefix = $Root + '\'
function Write-MaintLog([string]$message) {
    try { Add-Content -LiteralPath $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message) -Encoding UTF8 } catch {}
}
function Wait-TurboSparxExit {
    $deadline = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $deadline) {
        if (-not (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue)) { return }
        Start-Sleep -Milliseconds 250
    }
    Write-MaintLog ("TurboSparx process {0} did not exit in time; stopping it." -f $WaitPid)
    try { Stop-Process -Id $WaitPid -Force -ErrorAction SilentlyContinue } catch { }
    Start-Sleep -Milliseconds 800
}
function Stop-RootProcesses {
    # Close anything still tied to this install: the command window that
    # launched it, a leftover Playwright driver, or a browser using the
    # workspace profile. Only processes whose path/command line names the
    # install folder are touched, and this helper never targets itself.
    for ($round = 0; $round -lt 5; $round++) {
        $found = $false
        try {
            $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
                if (-not $_ -or $_.ProcessId -eq $PID) { return $false }
                if ($_.Name -match '^(explorer|winlogon|csrss|wininit|services|lsass|smss|System|Idle|dwm|sihost|taskhostw|fontdrvhost)\.exe$') { return $false }
                $exe = [string]$_.ExecutablePath
                $cmd = [string]$_.CommandLine
                if ($exe -and $exe.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
                if ($cmd -and $cmd.IndexOf($Root, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -and $cmd.IndexOf('turbosparx_maintenance', [System.StringComparison]::OrdinalIgnoreCase) -lt 0) { return $true }
                return $false
            }
            foreach ($proc in @($procs)) {
                $found = $true
                try {
                    Write-MaintLog ("Stopping leftover process {0} ({1})." -f $proc.Name, $proc.ProcessId)
                    # Kill the whole child tree (worker cmd -> python -> browser
                    # or Playwright driver) so no grandchild keeps the folder open.
                    & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.ProcessId /T /F 2>$null | Out-Null
                    if (Get-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue) {
                        Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
                    }
                } catch { }
            }
        } catch { }
        Start-Sleep -Milliseconds 450
        if (-not $found) { return }
    }
}
function Clear-TreeAttributes([string]$target) {
    try {
        if (Test-Path -LiteralPath $target -PathType Leaf) {
            $item = Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
            if ($item) { $item.Attributes = 'Normal' }
            return
        }
        Get-ChildItem -LiteralPath $target -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
            try { $_.Attributes = 'Normal' } catch { }
        }
    } catch { }
}
function Remove-TreeWithRetry([string]$target) {
    if (-not (Test-Path -LiteralPath $target)) { return $true }
    for ($i = 0; $i -lt 90; $i++) {
        try {
            Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction Stop
            if (-not (Test-Path -LiteralPath $target)) { return $true }
        } catch { }
        if (($i % 6) -eq 0) {
            Stop-RootProcesses
            Clear-TreeAttributes $target
        }
        if (($i % 10) -eq 9) {
            # A second removal engine sometimes succeeds where the provider
            # still has a stale directory handle open.
            & $env:ComSpec /d /c ('rmdir /s /q "' + $target + '" >nul 2>&1') | Out-Null
            if (-not (Test-Path -LiteralPath $target)) { return $true }
        }
        Start-Sleep -Milliseconds 500
    }
    return (-not (Test-Path -LiteralPath $target))
}

Wait-TurboSparxExit
# The worker command window can outlive Python by a moment. Give it a beat,
# then close anything still holding the install folder before deleting.
Start-Sleep -Milliseconds 900
Stop-RootProcesses
Write-MaintLog ("action={0} pid={1} root={2}" -f $Action, $WaitPid, $Root)

if ($Action -eq 'clear-cache') {
    $runtime = Join-Path $Root 'runtime'
    $cacheFile = Join-Path $Root 'response_cache.json'
    $okCache = Remove-TreeWithRetry $cacheFile
    $okRuntime = Remove-TreeWithRetry $runtime
    Write-MaintLog ("clear-cache runtimeRemoved={0} cacheRemoved={1}" -f $okRuntime, $okCache)
    $launcher = Join-Path $Root 'run.bat'
    if ($okRuntime -and $okCache -and (Test-Path -LiteralPath $launcher)) {
        Start-Sleep -Milliseconds 500
        try {
            Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /c call "' + $launcher + '"') -WorkingDirectory $env:TEMP -WindowStyle Hidden
            Write-MaintLog 'Reloaded run.bat'
        } catch { Write-MaintLog ("Failed to reload run.bat: " + $_.Exception.Message) }
    } elseif (-not $okRuntime -or -not $okCache) {
        Write-MaintLog 'Clear-cache incomplete: some downloaded files could not be removed, so run.bat was not restarted.'
    } else {
        Write-MaintLog 'Clear-cache skipped relaunch: run.bat was not found.'
    }
} elseif ($Action -eq 'uninstall') {
    $marker = Join-Path $Root 'app\turbosparx_bot.py'
    $launcher = Join-Path $Root 'run.bat'
    if ($Root.Length -lt 8 -or $Root -match '^[A-Za-z]:\\?$' -or (-not (Test-Path -LiteralPath $marker)) -or (-not (Test-Path -LiteralPath $launcher))) {
        Write-MaintLog 'Uninstall refused: folder guard did not match.'
    } else {
        $ok = Remove-TreeWithRetry $Root
        if (-not $ok) {
            Stop-RootProcesses
            $ok = Remove-TreeWithRetry $Root
        }
        Write-MaintLog ("uninstall removed={0}" -f $ok)
    }
}
try { Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue } catch {}
"""


def schedule_post_exit_action(action):
    """Start a detached helper that waits for this process to exit, then clears
    downloads/cache (and relaunches setup) or deletes the whole app folder."""
    action = str(action or "").strip().lower()
    if action not in ("clear-cache", "uninstall"):
        return False, "Unknown maintenance action."
    root = APP_ROOT_DIR
    if not (root / "run.bat").is_file() or not (root / "app" / "turbosparx_bot.py").is_file():
        return False, "TurboSparx could not verify its install folder. This action is only available from a complete install."
    if len(str(root)) < 8 or root == Path(root.anchor):
        return False, "Refusing to modify a drive root."
    try:
        temp_dir = Path(os.environ.get("TEMP") or tempfile.gettempdir())
        helper = temp_dir / f"turbosparx_maintenance_{action}_{os.getpid()}.ps1"
        helper.write_text(_POST_EXIT_MAINTENANCE_SCRIPT, encoding="utf-8-sig")
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        # Run from TEMP, never from the install folder: otherwise the helper's
        # own working directory can keep the folder locked during uninstall.
        subprocess.Popen(
            ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
             "-File", str(helper), "-Action", action, "-WaitPid", str(os.getpid()), "-Root", str(root)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            cwd=str(temp_dir), creationflags=flags, close_fds=True,
        )
    except Exception as exc:
        return False, f"Could not start the maintenance helper: {exc}"
    return True, ""


async def launch_app_screen():
    """Open the full-window desktop Launcher App and return the chosen session config (or None if closed)."""
    ensure_api_key_file()
    store = load_profiles_store()
    session_store = load_session_store()
    usage_store = load_usage_store()
    preferred_browser = store.get("preferred_browser", "auto")
    browser_id, browser_path = resolve_browser(preferred_browser, store.get("browser_support", DEFAULT_BROWSER_SUPPORT))

    result = {"cfg": None}
    launch_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    class AppHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def _send_json(self, obj, code=200):
            raw = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == "/" or self.path.startswith("/?"):
                raw = LAUNCHER_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            elif self.path == "/image.png":
                if ICON_FILE.exists():
                    raw = ICON_FILE.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                else:
                    self.send_response(404)
                    self.end_headers()
            elif self.path.startswith("/icons/"):
                icon_name = self.path.split("?", 1)[0].rsplit("/", 1)[-1]
                if re.fullmatch(r"[a-z0-9-]+\.svg", icon_name):
                    icon_path = ICON_ASSET_DIR / icon_name
                    if icon_path.is_file():
                        raw = icon_path.read_bytes()
                        self.send_response(200)
                        self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                        self.send_header("X-Content-Type-Options", "nosniff")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                    else:
                        self.send_response(404)
                        self.end_headers()
                else:
                    self.send_response(404)
                    self.end_headers()
            elif self.path == "/api/state": 
                self._send_json({
                    "theme": normalize_theme(store.get("theme"), "opencode-dark"),
                    "has_app_image": ICON_FILE.is_file(),
                    "active_profile": store.get("active_profile", ""),
                    "profiles": store.get("profiles", {}),
                    "api_key": "",
                    "key_info": get_api_key_storage_info(),
                    "ai_config": public_ai_config(),
                    "usage": load_usage_store(),
                    "track_bookwork": store.get("track_bookwork", True),
                    "sessions": session_store,
                    "session": get_profile_session(session_store, store.get("active_profile", "")),
                    "preferred_browser": store.get("preferred_browser", "auto"),
                    "browser_support": normalise_browser_support(store.get("browser_support", DEFAULT_BROWSER_SUPPORT)),
                    "recent_activity": load_recent_activity(),
                    "onboarding_complete": bool(store.get("onboarding_complete", False)),
                })
            elif self.path == "/api/usage":
                self._send_json({"ok": True, "usage": load_usage_store()})
            elif self.path == "/api/storage":
                self._send_json(get_storage_report())
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(body.decode("utf-8"))
            except Exception:
                data = {}

            if self.path == "/api/discover_models":
                provider = str(data.get("provider", "")).lower().strip()
                key = str(data.get("api_key", "")).strip()
                current_ai = load_ai_config()
                if not key:
                    key = current_ai["providers"].get(provider, {}).get("key", "")
                try:
                    models = discover_provider_models(provider, key)
                    current_ai["providers"][provider] = {"key": key, "models": models}
                    model_ids = {m["id"] for m in models}
                    old_order = [x for x in current_ai.get("model_order", [])
                                 if x.get("provider") != provider or x.get("model") in model_ids]
                    known = {(x.get("provider"), x.get("model")) for x in old_order}
                    for m in models:
                        if (provider, m["id"]) not in known:
                            old_order.append({"provider":provider,"model":m["id"],"name":m["name"],"vision":m["vision"],
                                              "tier":model_access_tier(provider, m["id"])})
                    current_ai["model_order"] = old_order
                    current_ai = save_ai_config(current_ai)
                    self._send_json({"ok":True,"models":models,"ai_config":public_ai_config(current_ai)})
                except Exception as e:
                    self._send_json({"ok":False,"error":f"{AI_PROVIDERS.get(provider,{}).get('label','Provider')} check failed: {str(e)[:350]}"}, 400)

            elif self.path == "/api/save_ai_config":
                current_ai = load_ai_config()
                provider = str(data.get("provider", "")).lower().strip()
                if provider in AI_PROVIDERS:
                    existing = current_ai["providers"].get(provider, {})
                    key = "" if data.get("clear_key") else (str(data.get("api_key", "")).strip() or existing.get("key", ""))
                    models = [] if data.get("clear_key") else existing.get("models", [])
                    current_ai["providers"][provider] = {"key":key,"models":models}
                    if data.get("clear_key"):
                        current_ai["model_order"] = [m for m in current_ai.get("model_order", []) if m.get("provider") != provider]
                if isinstance(data.get("model_order"), list):
                    current_ai["model_order"] = data["model_order"]
                if "smart_save" in data:
                    current_ai["smart_save"] = bool(data.get("smart_save"))
                if "layout" in data:
                    current_ai["layout"] = str(data.get("layout"))
                saved = save_ai_config(current_ai)
                self._send_json({"ok":True,"ai_config":public_ai_config(saved)})

            elif self.path == "/api/save_theme":
                t = str(data.get("theme", "")).strip().lower()
                if t in VALID_THEMES:
                    store["theme"] = t
                    save_profiles_store(store)
                self._send_json({"ok": True, "theme": store.get("theme", "opencode-dark")})

            elif self.path == "/api/save_accent":
                accent = str(data.get("accent_color", "")).strip()
                store["accent_color"] = accent if re.fullmatch(r"#[0-9a-fA-F]{6}", accent) else ""
                save_profiles_store(store)
                self._send_json({"ok": True, "accent_color": store.get("accent_color", "")})

            elif self.path == "/api/save_settings":
                t = str(data.get("theme", "")).strip().lower()
                if t in VALID_THEMES:
                    store["theme"] = t
                    save_profiles_store(store)
                if "api_key" in data:
                    save_api_key(str(data.get("api_key", "")))
                u = load_usage_store()
                if "token_cap" in data:
                    try:
                        u["token_cap"] = max(0, int(data.get("token_cap") or 0))
                    except Exception:
                        pass
                if "spending_cap_usd" in data:
                    try:
                        u["spending_cap_usd"] = max(0.0, float(data.get("spending_cap_usd") or 0.0))
                    except Exception:
                        pass
                if "cap_action" in data:
                    act = str(data.get("cap_action", "pause")).strip().lower()
                    u["cap_action"] = act if act in ("pause", "stop") else "pause"
                if "browser_support" in data:
                    store["browser_support"] = normalise_browser_support(data.get("browser_support"))
                if "preferred_browser" in data:
                    choice = str(data.get("preferred_browser", "auto")).lower().strip()
                    store["preferred_browser"] = choice if choice in ("auto", "brave", "edge", "chrome", "firefox", "chromium") else "auto"
                    if choice in BROWSER_SUPPORT_IDS and choice not in store.get("browser_support", []):
                        store.setdefault("browser_support", []).append(choice)
                save_profiles_store(store)
                save_usage_store(u)
                usage_store.clear()
                usage_store.update(u)
                self._send_json({
                    "ok": True,
                    "theme": store.get("theme", "opencode-dark"),
                    "key_info": get_api_key_storage_info(),
                    "usage": u,
                    "preferred_browser": store.get("preferred_browser", "auto"),
                    "browser_support": normalise_browser_support(store.get("browser_support", DEFAULT_BROWSER_SUPPORT)),
                })

            elif self.path == "/api/reset_usage":
                scope = str(data.get("scope", "session")).strip().lower()
                u = reset_usage_store("all" if scope == "all" else "session")
                usage_store.clear()
                usage_store.update(u)
                self._send_json({"ok": True, "usage": u})

            elif self.path == "/api/onboarding/complete":
                store["onboarding_complete"] = True
                save_profiles_store(store)
                self._send_json({"ok": True, "onboarding_complete": True})

            elif self.path in ("/api/clear_cache", "/api/uninstall"):
                action = "uninstall" if self.path == "/api/uninstall" else "clear-cache"
                ok, err = schedule_post_exit_action(action)
                if not ok:
                    self._send_json({"ok": False, "error": err}, 400)
                else:
                    self._send_json({"ok": True, "action": action, "closing": True})
                    try:
                        self.wfile.flush()
                    except Exception:
                        pass

                    def _close_after_flush():
                        loop.call_soon_threadsafe(launch_event.set)

                    threading.Timer(0.9, _close_after_flush).start()

            elif self.path == "/api/save_profile":
                name = str(data.get("profile_name", "")).strip()
                missing_fields = []
                if not name: missing_fields.append("profile name")
                if not str(data.get("school", "")).strip(): missing_fields.append("school name")
                if not str(data.get("username", "")).strip(): missing_fields.append("Sparx username")
                if not str(data.get("password", "")): missing_fields.append("Sparx password")
                if missing_fields:
                    self._send_json({"ok": False, "error": "Required: " + ", ".join(missing_fields) + "."}, 400)
                    return
                if name:
                    store["profiles"][name] = {
                        "school": str(data.get("school", "")).strip(),
                        "username": str(data.get("username", "")).strip(),
                        "password": str(data.get("password", "")),
                        "delay_sec": int(data.get("delay_sec", 2)),
                        "model": str(data.get("model", "gemini-3.5-flash-lite")),
                        "track_bookwork": bool(data.get("track_bookwork", True)),
                        "resume": bool(data.get("resume", False)),
                    }
                    store["track_bookwork"] = bool(data.get("track_bookwork", True))
                    store["active_profile"] = name
                    save_profiles_store(store)
                self._send_json({"ok": True, "profiles": store["profiles"], "sessions": session_store})

            elif self.path == "/api/delete_profile":
                name = str(data.get("name", "")).strip()
                if name in store["profiles"]:
                    del store["profiles"][name]
                    if store.get("active_profile") == name:
                        store["active_profile"] = ""
                    save_profiles_store(store)
                updated_sessions = delete_profile_session(name)
                session_store.clear()
                session_store.update(updated_sessions)
                self._send_json({"ok": True, "profiles": store["profiles"], "sessions": session_store})

            elif self.path == "/api/launch":
                ai_config = load_ai_config()
                model_order = ai_config.get("model_order", [])
                has_any_key = any(v.get("key") for v in ai_config.get("providers", {}).values())
                if not has_any_key or not model_order:
                    self._send_json({"ok": False, "error": "Add a provider API key and load available models in Settings first."}, 400)
                    return
                api_key = ai_config["providers"].get("gemini", {}).get("key", "")
                selected_browser_id, selected_browser_path = resolve_browser(
                    store.get("preferred_browser", "auto"), store.get("browser_support", DEFAULT_BROWSER_SUPPORT))
                pname = str(data.get("profile_name", "")).strip()
                if not pname or pname not in store.get("profiles", {}):
                    self._send_json({"ok": False, "error": "Create or select a saved profile before starting a session."}, 400)
                    return
                launch_missing = []
                if not str(data.get("school", "")).strip(): launch_missing.append("school name")
                if not str(data.get("username", "")).strip(): launch_missing.append("Sparx username")
                if not str(data.get("password", "")): launch_missing.append("Sparx password")
                if launch_missing:
                    self._send_json({"ok": False, "error": "Complete the profile before launching: " + ", ".join(launch_missing) + "."}, 400)
                    return
                resume = bool(data.get("resume"))
                # Session settings may update an existing profile, but launching can
                # never create a new profile implicitly from the dashboard payload.
                store["profiles"][pname] = {
                    "school": str(data.get("school", "")).strip(),
                    "username": str(data.get("username", "")).strip(),
                    "password": str(data.get("password", "")),
                    "delay_sec": int(data.get("delay_sec", 2)),
                    "model": str(data.get("model", "gemini-3.5-flash-lite")),
                    "track_bookwork": bool(data.get("track_bookwork", True)),
                    "resume": resume,
                }
                store["active_profile"] = pname
                req_t = str(data.get("theme", "")).strip().lower()
                theme = req_t if req_t in VALID_THEMES else normalize_theme(store.get("theme"), "opencode-dark")
                track_bw = bool(data.get("track_bookwork", True))
                store["track_bookwork"] = track_bw
                store["theme"] = theme
                save_profiles_store(store)

                u_now = load_usage_store()
                profile_session = get_profile_session(session_store, pname)
                result["cfg"] = {
                    "api_key":        api_key,
                    "ai_config":      ai_config,
                    "model_order":    model_order,
                    "smart_save":     ai_config.get("smart_save", True),
                    "layout":         ai_config.get("layout", "corner"),
                    "profile_name":   pname,
                    "username":       str(data.get("username", "")).strip(),
                    "password":       str(data.get("password", "")),
                    "school":         str(data.get("school", "")).strip(),
                    "delay_sec":      int(data.get("delay_sec", 2)),
                    "model":          (model_order[0]["provider"] + ":" + model_order[0]["model"]),
                    "resume":         resume,
                    "track_bookwork": track_bw,
                    "saved_data":     profile_session if resume else {},
                    "brave_path":     find_brave(),
                    "browser_id":     selected_browser_id,
                    "browser_path":   selected_browser_path,
                    "theme":          theme,
                    "usage_cfg":      u_now,
                }
                self._send_json({"ok": True})
                loop.call_soon_threadsafe(launch_event.set)
            else:
                self.send_response(404)
                self.end_headers()

    class DesktopHTTPServer(ThreadingHTTPServer):
        # Browser requests must never keep the Python process alive after the
        # dashboard window has closed. The server thread itself is daemonised
        # below; daemon request threads prevent a lingering keep-alive socket
        # from holding the install directory open during shutdown.
        daemon_threads = True
        block_on_close = False
        allow_reuse_address = True

    server = DesktopHTTPServer(("127.0.0.1", 0), AppHandler)
    port = server.server_address[1]
    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    app_url = f"http://127.0.0.1:{port}/"
    app_profile_dir = RUNTIME_DIR / f"app_profile_{browser_id}"
    app_profile_dir.mkdir(parents=True, exist_ok=True)
    _, _, work_w, work_h = get_windows_work_area()
    os_scale = get_windows_dpi_scale()
    dip_w = max(900, int(work_w / os_scale))
    dip_h = max(650, int(work_h / os_scale))

    app_args = [
        f"--app={app_url}",
        "--start-maximized",
        "--window-position=0,0",
        f"--window-size={dip_w},{dip_h}",
    ]
    ctx = None
    fallback_browser = None

    try:
        async with async_playwright() as pw:
            browser_type = pw.firefox if browser_id == "firefox" else pw.chromium
            if browser_id == "firefox":
                launch_kw = {"headless": False, "no_viewport": True, "args": ["--new-window"]}
                if browser_path:
                    launch_kw["executable_path"] = browser_path
                ctx = await browser_type.launch_persistent_context(str(app_profile_dir), **launch_kw)
                page = ctx.pages[0] if ctx.pages else await ctx.new_page()
                await page.goto(app_url, wait_until="domcontentloaded", timeout=30000)
                fallback_browser = None
            else:
                launch_kw = {
                    "headless": False, "no_viewport": True, "chromium_sandbox": True,
                    "ignore_default_args": ["--no-sandbox"], "args": app_args,
                }
                channel = browser_playwright_channel(browser_id, browser_path)
                if channel:
                    launch_kw["channel"] = channel
                attempts = []
                if browser_path:
                    attempts.append({"executable_path": browser_path, **launch_kw})
                attempts.append(launch_kw)
                no_sandbox = {k:v for k,v in launch_kw.items() if k not in ("chromium_sandbox", "ignore_default_args")}
                if browser_path:
                    attempts.append({"executable_path": browser_path, **no_sandbox})
                attempts.append(no_sandbox)
                ctx = None
                fallback_browser = None
                launch_errors = []
                for opts in attempts:
                    try:
                        ctx = await pw.chromium.launch_persistent_context(str(app_profile_dir), **opts)
                        break
                    except Exception as exc:
                        launch_errors.append(str(exc))
                if ctx is None:
                    normal_args = ["--start-maximized", "--window-position=0,0", f"--window-size={dip_w},{dip_h}"]
                    fallback_options = {"headless": False, "args": normal_args}
                    if browser_path:
                        fallback_options["executable_path"] = browser_path
                    if channel:
                        fallback_options["channel"] = channel
                    fallbacks = [fallback_options]
                    for opts in fallbacks:
                        try:
                            fallback_browser = await pw.chromium.launch(**opts)
                            ctx = await fallback_browser.new_context(no_viewport=True, accept_downloads=True)
                            break
                        except Exception as exc:
                            launch_errors.append(str(exc))
                            if fallback_browser is not None:
                                try: await fallback_browser.close()
                                except Exception: pass
                                fallback_browser = None
                if ctx is None:
                    detail = " | ".join(x.strip().replace("\n", " ") for x in launch_errors[-3:] if x.strip())
                    raise RuntimeError("Could not open the TurboSparx window. " + (detail or "Browser startup failed."))
                page = ctx.pages[0] if ctx.pages else await ctx.new_page()
                await page.goto(app_url, wait_until="domcontentloaded", timeout=30000)

            try:
                await page.wait_for_load_state("load", timeout=3000)
            except Exception:
                pass
            await page.bring_to_front()
            try:
                STARTUP_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
                STARTUP_STATUS_FILE.write_text("READY", encoding="utf-8")
            except Exception:
                pass
            await maximize_page_window(ctx, page)
            await page.wait_for_timeout(300)
            apply_window_icon_by_title("TurboSparx", ICON_FILE)

            closed_event = asyncio.Event()
            page.on("close", lambda *_: loop.call_soon_threadsafe(closed_event.set))
            ctx.on("close", lambda *_: loop.call_soon_threadsafe(closed_event.set))
            wait_tasks = [asyncio.create_task(launch_event.wait()), asyncio.create_task(closed_event.wait())]
            done, pending = await asyncio.wait(wait_tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in pending:
                task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
            if ctx is not None:
                try:
                    await asyncio.wait_for(ctx.close(), timeout=10)
                except asyncio.TimeoutError:
                    print("[Shutdown] Dashboard browser context did not close within 10 seconds.")
                except Exception as close_error:
                    print(f"[Shutdown] Dashboard context close note: {close_error}")
            if fallback_browser is not None:
                try:
                    await asyncio.wait_for(fallback_browser.close(), timeout=10)
                except asyncio.TimeoutError:
                    print("[Shutdown] Fallback dashboard browser did not close within 10 seconds.")
                except Exception as close_error:
                    print(f"[Shutdown] Fallback browser close note: {close_error}")
    finally:
        # shutdown() waits for serve_forever() to leave its loop. Run it off the
        # event-loop thread and bound the wait so a stuck HTTP handler cannot
        # keep TurboSparx open after the dashboard is closed.
        try:
            shutdown_thread = threading.Thread(target=server.shutdown, name="TurboSparxServerShutdown", daemon=True)
            shutdown_thread.start()
            shutdown_deadline = time.monotonic() + 6.0
            while shutdown_thread.is_alive() and time.monotonic() < shutdown_deadline:
                await asyncio.sleep(0.1)
            if shutdown_thread.is_alive():
                print("[Shutdown] Dashboard HTTP server did not stop within 6 seconds; its thread is daemonised.")
        except Exception as shutdown_error:
            print(f"[Shutdown] Dashboard HTTP server shutdown note: {shutdown_error}")
        try:
            server.server_close()
        except Exception as close_error:
            print(f"[Shutdown] Dashboard HTTP server close note: {close_error}")
        try:
            join_deadline = time.monotonic() + 2.0
            while srv_thread.is_alive() and time.monotonic() < join_deadline:
                await asyncio.sleep(0.1)
        except Exception:
            pass

    return result["cfg"]


# ── MINIMALIST FLOATING HUD (OKLCH + B&W DYNAMIC TEXTURES + AI ANIMATIONS + SKELETONS) ──
HUD_SCRIPT = """
(function() {
  const GRAPHITE_L = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.14'/%3E%3Ccircle cx='20' cy='25' r='1.1' fill='%23111' opacity='0.26'/%3E%3Ccircle cx='85' cy='68' r='1.1' fill='%23111' opacity='0.26'/%3E%3C/svg%3E")`;
  const GRAPHITE_D = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.18'/%3E%3Ccircle cx='20' cy='25' r='1.1' fill='%23fff' opacity='0.26'/%3E%3Ccircle cx='85' cy='68' r='1.1' fill='%23fff' opacity='0.26'/%3E%3C/svg%3E")`;
  const CONTOUR_L  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23111' stroke-opacity='0.14' stroke-width='1.1'/%3E%3Cpath d='M-10 62 C 25 42, 68 82, 112 55 C 132 44, 145 53, 155 62' stroke='%23111' stroke-opacity='0.12' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const CONTOUR_D  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23fff' stroke-opacity='0.16' stroke-width='1.1'/%3E%3Cpath d='M-10 62 C 25 42, 68 82, 112 55 C 132 44, 145 53, 155 62' stroke='%23fff' stroke-opacity='0.13' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const SQGRID_L   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.2' height='2.2' fill='%23111' fill-opacity='0.18'/%3E%3C/svg%3E")`;
  const SQGRID_D   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.2' height='2.2' fill='%23fff' fill-opacity='0.20'/%3E%3C/svg%3E")`;
  const ASCII_L    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='88' height='52'%3E%3Ctext x='4' y='15' font-family='monospace' font-size='10' fill='%23111' fill-opacity='0.18'%3E. : + * # % @%3C/text%3E%3Ctext x='6' y='34' font-family='monospace' font-size='10' fill='%23111' fill-opacity='0.15'%3E/ - = : . + *%3C/text%3E%3C/svg%3E")`;
  const ASCII_D    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='88' height='52'%3E%3Ctext x='4' y='15' font-family='monospace' font-size='10' fill='%23fff' fill-opacity='0.20'%3E. : + * # % @%3C/text%3E%3Ctext x='6' y='34' font-family='monospace' font-size='10' fill='%23fff' fill-opacity='0.16'%3E/ - = : . + *%3C/text%3E%3C/svg%3E")`;

  const THEMES = {
    'bw-ascii': {
      isDark: false, pair: 'bw-ascii-inverted',
      bg: 'oklch(0.985 0 0 / 0.95)', bgImage: ASCII_L, bgSize: '88px 52px',
      border: 'oklch(0.15 0 0 / 0.14)', shadow: '0 18px 45px oklch(0.10 0 0 / 0.14)',
      text: 'oklch(0.14 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.54 0 0)',
      tileBg: 'oklch(0.94 0 0 / 0.9)', tileBorder: 'oklch(0.15 0 0 / 0.08)',
      divider: 'oklch(0.15 0 0 / 0.09)',
      toggleBg: 'oklch(0.14 0 0)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.14 0 0 / 0.08)', pauseBorder: 'oklch(0.14 0 0 / 0.18)', pauseText: 'oklch(0.16 0 0)',
      stopBg: 'oklch(0.14 0 0)', stopBorder: 'oklch(0.14 0 0)', stopText: 'oklch(0.98 0 0)',
      dot: 'oklch(0.16 0 0)', accent: 'oklch(0.25 0 0)'
    },
    'pitch': {
      isDark: true, pair: 'pitch', bg: 'oklch(0.105 0 0 / .96)', bgImage: 'none', bgSize: '100% 100%',
      border: 'oklch(0.96 0 0 / 0.12)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)', text: 'oklch(0.96 0 0)',
      muted: 'oklch(0.66 0 0)', subtle: 'oklch(0.56 0 0)', tileBg: 'oklch(0.17 0 0 / .9)',
      tileBorder: 'oklch(0.96 0 0 / 0.10)', divider: 'oklch(0.96 0 0 / 0.10)', toggleBg: 'oklch(0.96 0 0)',
      toggleText: 'oklch(0.105 0 0)', pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)',
      pauseText: 'oklch(0.95 0 0)', stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)',
      stopText: 'oklch(0.12 0 0)', dot: 'oklch(0.94 0 0)', accent: 'oklch(0.86 0 0)'
    },
    'bw-ascii-inverted': {
      isDark: true, pair: 'bw-ascii',
      bg: 'oklch(0.13 0 0 / 0.95)', bgImage: ASCII_D, bgSize: '88px 52px',
      border: 'oklch(0.96 0 0 / 0.15)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.9)', tileBorder: 'oklch(0.96 0 0 / 0.10)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.12 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.82 0 0)'
    },
    'bw-graphite': {
      isDark: false, pair: 'bw-graphite-inverted',
      bg: 'oklch(0.96 0 0 / 0.95)', bgImage: GRAPHITE_L, bgSize: '120px 120px',
      border: 'oklch(0.16 0 0 / 0.13)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.14)',
      text: 'oklch(0.16 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.92 0 0 / 0.88)', tileBorder: 'oklch(0.16 0 0 / 0.08)',
      divider: 'oklch(0.16 0 0 / 0.09)',
      toggleBg: 'oklch(0.16 0 0)', toggleText: 'oklch(0.98 0 0)',
      pauseBg: 'oklch(0.16 0 0 / 0.08)', pauseBorder: 'oklch(0.16 0 0 / 0.18)', pauseText: 'oklch(0.16 0 0)',
      stopBg: 'oklch(0.16 0 0)', stopBorder: 'oklch(0.16 0 0)', stopText: 'oklch(0.98 0 0)',
      dot: 'oklch(0.20 0 0)', accent: 'oklch(0.35 0 0)'
    },
    'bw-graphite-inverted': {
      isDark: true, pair: 'bw-graphite',
      bg: 'oklch(0.15 0 0 / 0.95)', bgImage: GRAPHITE_D, bgSize: '120px 120px',
      border: 'oklch(0.95 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.95 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.22 0 0 / 0.88)', tileBorder: 'oklch(0.95 0 0 / 0.09)',
      divider: 'oklch(0.95 0 0 / 0.10)',
      toggleBg: 'oklch(0.95 0 0)', toggleText: 'oklch(0.14 0 0)',
      pauseBg: 'oklch(0.95 0 0 / 0.10)', pauseBorder: 'oklch(0.95 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.95 0 0)', stopBorder: 'oklch(0.95 0 0)', stopText: 'oklch(0.14 0 0)',
      dot: 'oklch(0.92 0 0)', accent: 'oklch(0.76 0 0)'
    },
    'bw-grainy-gradient': {
      isDark: false, pair: 'bw-grainy-gradient-inverted',
      bg: 'oklch(0.95 0 0 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.99 0 0 / 0.9), oklch(0.88 0 0 / 0.9))', bgSize: '100% 100%',
      border: 'oklch(0.16 0 0 / 0.12)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.14)',
      text: 'oklch(0.16 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.93 0 0 / 0.86)', tileBorder: 'oklch(0.16 0 0 / 0.08)',
      divider: 'oklch(0.16 0 0 / 0.09)',
      toggleBg: 'oklch(0.16 0 0)', toggleText: 'oklch(0.98 0 0)',
      pauseBg: 'oklch(0.16 0 0 / 0.08)', pauseBorder: 'oklch(0.16 0 0 / 0.18)', pauseText: 'oklch(0.16 0 0)',
      stopBg: 'oklch(0.16 0 0)', stopBorder: 'oklch(0.16 0 0)', stopText: 'oklch(0.98 0 0)',
      dot: 'oklch(0.20 0 0)', accent: 'oklch(0.35 0 0)'
    },
    'bw-grainy-gradient-inverted': {
      isDark: true, pair: 'bw-grainy-gradient',
      bg: 'oklch(0.14 0 0 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.24 0 0 / 0.92), oklch(0.11 0 0 / 0.95))', bgSize: '100% 100%',
      border: 'oklch(0.95 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.21 0 0 / 0.88)', tileBorder: 'oklch(0.95 0 0 / 0.09)',
      divider: 'oklch(0.95 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.13 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.78 0 0)'
    },
    'bw-contours': {
      isDark: false, pair: 'bw-contours-inverted',
      bg: 'oklch(0.985 0 0 / 0.96)', bgImage: CONTOUR_L, bgSize: '140px 90px',
      border: 'oklch(0.15 0 0 / 0.13)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.13)',
      text: 'oklch(0.15 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.94 0 0 / 0.90)', tileBorder: 'oklch(0.15 0 0 / 0.08)',
      divider: 'oklch(0.15 0 0 / 0.09)',
      toggleBg: 'oklch(0.15 0 0)', toggleText: 'oklch(0.985 0 0)',
      pauseBg: 'oklch(0.15 0 0 / 0.08)', pauseBorder: 'oklch(0.15 0 0 / 0.18)', pauseText: 'oklch(0.15 0 0)',
      stopBg: 'oklch(0.15 0 0)', stopBorder: 'oklch(0.15 0 0)', stopText: 'oklch(0.985 0 0)',
      dot: 'oklch(0.18 0 0)', accent: 'oklch(0.32 0 0)'
    },
    'bw-contours-inverted': {
      isDark: true, pair: 'bw-contours',
      bg: 'oklch(0.135 0 0 / 0.96)', bgImage: CONTOUR_D, bgSize: '140px 90px',
      border: 'oklch(0.96 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.90)', tileBorder: 'oklch(0.96 0 0 / 0.09)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.13 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.80 0 0)'
    },
    'bw-square-grid': {
      isDark: false, pair: 'bw-square-grid-inverted',
      bg: 'oklch(0.985 0 0 / 0.96)', bgImage: SQGRID_L, bgSize: '14px 14px',
      border: 'oklch(0.15 0 0 / 0.13)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.13)',
      text: 'oklch(0.15 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.94 0 0 / 0.90)', tileBorder: 'oklch(0.15 0 0 / 0.08)',
      divider: 'oklch(0.15 0 0 / 0.09)',
      toggleBg: 'oklch(0.15 0 0)', toggleText: 'oklch(0.985 0 0)',
      pauseBg: 'oklch(0.15 0 0 / 0.08)', pauseBorder: 'oklch(0.15 0 0 / 0.18)', pauseText: 'oklch(0.15 0 0)',
      stopBg: 'oklch(0.15 0 0)', stopBorder: 'oklch(0.15 0 0)', stopText: 'oklch(0.985 0 0)',
      dot: 'oklch(0.18 0 0)', accent: 'oklch(0.32 0 0)'
    },
    'bw-square-grid-inverted': {
      isDark: true, pair: 'bw-square-grid',
      bg: 'oklch(0.135 0 0 / 0.96)', bgImage: SQGRID_D, bgSize: '14px 14px',
      border: 'oklch(0.96 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.90)', tileBorder: 'oklch(0.96 0 0 / 0.09)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.13 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.80 0 0)'
    },
    'mini-dots': {
      isDark: false, pair: 'mini-dots-inverted',
      bg: 'oklch(0.99 0.005 265 / 0.96)',
      bgImage: 'radial-gradient(oklch(0.20 0.025 272 / 0.10) 1px, transparent 1px)',
      bgSize: '14px 14px',
      border: 'oklch(0.20 0.025 272 / 0.08)', shadow: '0 18px 45px oklch(0.20 0.03 268 / 0.13)',
      text: 'oklch(0.20 0.025 272)', muted: 'oklch(0.54 0.03 272)', subtle: 'oklch(0.62 0.03 272)',
      tileBg: 'oklch(0.955 0.008 265)', tileBorder: 'oklch(0.20 0.025 272 / 0.05)',
      divider: 'oklch(0.20 0.025 272 / 0.07)',
      toggleBg: 'oklch(0.20 0.025 272)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.11)', pauseBorder: 'oklch(0.62 0.21 275 / 0.25)', pauseText: 'oklch(0.50 0.20 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.11)', stopBorder: 'oklch(0.68 0.20 22 / 0.25)', stopText: 'oklch(0.56 0.20 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.62 0.21 275)'
    },
    'mini-dots-inverted': {
      isDark: true, pair: 'mini-dots',
      bg: 'oklch(0.18 0.02 272 / 0.95)',
      bgImage: 'radial-gradient(oklch(0.98 0 0 / 0.10) 1px, transparent 1px)',
      bgSize: '14px 14px',
      border: 'oklch(0.98 0 0 / 0.09)', shadow: '0 18px 45px oklch(0 0 0 / 0.52)',
      text: 'oklch(0.96 0.006 270)', muted: 'oklch(0.68 0.03 272)', subtle: 'oklch(0.56 0.03 272)',
      tileBg: 'oklch(0.23 0.024 272)', tileBorder: 'oklch(0.98 0 0 / 0.07)',
      divider: 'oklch(0.98 0 0 / 0.08)',
      toggleBg: 'oklch(0.98 0 0)', toggleText: 'oklch(0.18 0.02 272)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.18)', pauseBorder: 'oklch(0.62 0.21 275 / 0.32)', pauseText: 'oklch(0.80 0.14 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.16)', stopBorder: 'oklch(0.68 0.20 22 / 0.30)', stopText: 'oklch(0.76 0.16 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.77 0.16 168)'
    },
    light: {
      isDark: false, pair: 'dark',
      bg: 'oklch(0.99 0.005 265 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 265), oklch(0.96 0.012 250))', bgSize: '100% 100%',
      border: 'oklch(0.20 0.025 272 / 0.08)', shadow: '0 18px 45px oklch(0.20 0.03 268 / 0.12)',
      text: 'oklch(0.20 0.025 272)', muted: 'oklch(0.54 0.03 272)', subtle: 'oklch(0.62 0.03 272)',
      tileBg: 'oklch(0.955 0.008 265)', tileBorder: 'oklch(0.20 0.025 272 / 0.05)',
      divider: 'oklch(0.20 0.025 272 / 0.07)',
      toggleBg: 'oklch(0.20 0.025 272)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.11)', pauseBorder: 'oklch(0.62 0.21 275 / 0.25)', pauseText: 'oklch(0.50 0.20 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.11)', stopBorder: 'oklch(0.68 0.20 22 / 0.25)', stopText: 'oklch(0.56 0.20 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.62 0.21 275)'
    },
    dark: {
      isDark: true, pair: 'light',
      bg: 'oklch(0.18 0.02 272 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.16 0.02 272), oklch(0.21 0.028 268))', bgSize: '100% 100%',
      border: 'oklch(0.98 0 0 / 0.09)', shadow: '0 18px 45px oklch(0 0 0 / 0.52)',
      text: 'oklch(0.96 0.006 270)', muted: 'oklch(0.68 0.03 272)', subtle: 'oklch(0.56 0.03 272)',
      tileBg: 'oklch(0.23 0.024 272)', tileBorder: 'oklch(0.98 0 0 / 0.07)',
      divider: 'oklch(0.98 0 0 / 0.08)',
      toggleBg: 'oklch(0.98 0 0)', toggleText: 'oklch(0.18 0.02 272)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.18)', pauseBorder: 'oklch(0.62 0.21 275 / 0.32)', pauseText: 'oklch(0.80 0.14 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.16)', stopBorder: 'oklch(0.68 0.20 22 / 0.30)', stopText: 'oklch(0.76 0.16 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.77 0.16 168)'
    },
    'midnight-indigo': {
      isDark: true, pair: 'nordic-frost',
      bg: 'oklch(0.19 0.045 268 / 0.95)',
      bgImage: 'radial-gradient(oklch(0.70 0.16 272 / 0.14) 1px, transparent 1px), linear-gradient(135deg in oklch, oklch(0.22 0.06 272), oklch(0.15 0.04 266))',
      bgSize: '14px 14px, 100% 100%',
      border: 'oklch(0.70 0.15 272 / 0.18)', shadow: '0 18px 45px oklch(0.08 0.03 268 / 0.56)',
      text: 'oklch(0.955 0.02 268)', muted: 'oklch(0.69 0.055 268)', subtle: 'oklch(0.56 0.05 268)',
      tileBg: 'oklch(0.24 0.05 268)', tileBorder: 'oklch(0.70 0.15 272 / 0.12)',
      divider: 'oklch(0.70 0.15 272 / 0.12)',
      toggleBg: 'oklch(0.62 0.21 275)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.79 0.14 180 / 0.14)', pauseBorder: 'oklch(0.79 0.14 180 / 0.28)', pauseText: 'oklch(0.84 0.12 180)',
      stopBg: 'oklch(0.70 0.19 12 / 0.16)', stopBorder: 'oklch(0.70 0.19 12 / 0.28)', stopText: 'oklch(0.80 0.14 12)',
      dot: 'oklch(0.79 0.14 180)', accent: 'oklch(0.69 0.18 275)'
    },
    'nordic-frost': {
      isDark: false, pair: 'midnight-indigo',
      bg: 'oklch(0.99 0.005 245 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 245), oklch(0.945 0.02 238))', bgSize: '100% 100%',
      border: 'oklch(0.35 0.08 250 / 0.12)', shadow: '0 18px 45px oklch(0.25 0.05 248 / 0.13)',
      text: 'oklch(0.24 0.05 248)', muted: 'oklch(0.54 0.04 248)', subtle: 'oklch(0.62 0.04 248)',
      tileBg: 'oklch(0.95 0.014 245)', tileBorder: 'oklch(0.35 0.08 250 / 0.07)',
      divider: 'oklch(0.35 0.08 250 / 0.09)',
      toggleBg: 'oklch(0.35 0.085 250)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.62 0.18 255 / 0.12)', pauseBorder: 'oklch(0.62 0.18 255 / 0.25)', pauseText: 'oklch(0.45 0.15 255)',
      stopBg: 'oklch(0.65 0.21 15 / 0.11)', stopBorder: 'oklch(0.65 0.21 15 / 0.24)', stopText: 'oklch(0.54 0.20 15)',
      dot: 'oklch(0.70 0.14 182)', accent: 'oklch(0.62 0.18 255)'
    },
    'matcha-cream': {
      isDark: false, pair: 'cyber-mint',
      bg: 'oklch(0.99 0.006 130 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.005 125), oklch(0.95 0.018 138))', bgSize: '100% 100%',
      border: 'oklch(0.30 0.055 150 / 0.11)', shadow: '0 18px 45px oklch(0.25 0.04 148 / 0.11)',
      text: 'oklch(0.25 0.045 148)', muted: 'oklch(0.54 0.03 148)', subtle: 'oklch(0.62 0.03 148)',
      tileBg: 'oklch(0.95 0.014 130)', tileBorder: 'oklch(0.30 0.055 150 / 0.06)',
      divider: 'oklch(0.30 0.055 150 / 0.08)',
      toggleBg: 'oklch(0.33 0.065 150)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.68 0.16 158 / 0.14)', pauseBorder: 'oklch(0.68 0.16 158 / 0.28)', pauseText: 'oklch(0.42 0.12 152)',
      stopBg: 'oklch(0.70 0.18 14 / 0.12)', stopBorder: 'oklch(0.70 0.18 14 / 0.25)', stopText: 'oklch(0.54 0.18 14)',
      dot: 'oklch(0.72 0.18 148)', accent: 'oklch(0.68 0.16 158)'
    },
    'cyber-mint': {
      isDark: true, pair: 'matcha-cream',
      bg: 'oklch(0.18 0.028 185 / 0.95)',
      bgImage: 'radial-gradient(oklch(0.78 0.16 168 / 0.12) 1px, transparent 1px), linear-gradient(135deg in oklch, oklch(0.20 0.04 178), oklch(0.14 0.025 188))',
      bgSize: '14px 14px, 100% 100%',
      border: 'oklch(0.78 0.15 168 / 0.16)', shadow: '0 18px 45px oklch(0 0 0 / 0.56)',
      text: 'oklch(0.96 0.025 178)', muted: 'oklch(0.68 0.045 178)', subtle: 'oklch(0.56 0.04 178)',
      tileBg: 'oklch(0.23 0.032 185)', tileBorder: 'oklch(0.78 0.15 168 / 0.12)',
      divider: 'oklch(0.78 0.15 168 / 0.12)',
      toggleBg: 'oklch(0.78 0.16 168)', toggleText: 'oklch(0.16 0.03 175)',
      pauseBg: 'oklch(0.78 0.13 205 / 0.15)', pauseBorder: 'oklch(0.78 0.13 205 / 0.28)', pauseText: 'oklch(0.84 0.11 205)',
      stopBg: 'oklch(0.68 0.20 22 / 0.16)', stopBorder: 'oklch(0.68 0.20 22 / 0.28)', stopText: 'oklch(0.78 0.16 22)',
      dot: 'oklch(0.78 0.16 168)', accent: 'oklch(0.78 0.16 168)'
    },
    'rose-quartz': {
      isDark: false, pair: 'sunset-ember',
      bg: 'oklch(0.99 0.006 350 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 350), oklch(0.95 0.02 338))', bgSize: '100% 100%',
      border: 'oklch(0.32 0.06 335 / 0.10)', shadow: '0 18px 45px oklch(0.28 0.04 338 / 0.12)',
      text: 'oklch(0.25 0.045 338)', muted: 'oklch(0.55 0.04 338)', subtle: 'oklch(0.64 0.04 338)',
      tileBg: 'oklch(0.95 0.016 350)', tileBorder: 'oklch(0.32 0.06 335 / 0.06)',
      divider: 'oklch(0.32 0.06 335 / 0.08)',
      toggleBg: 'oklch(0.30 0.068 335)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.64 0.22 308 / 0.12)', pauseBorder: 'oklch(0.64 0.22 308 / 0.24)', pauseText: 'oklch(0.48 0.19 308)',
      stopBg: 'oklch(0.65 0.21 15 / 0.12)', stopBorder: 'oklch(0.65 0.21 15 / 0.24)', stopText: 'oklch(0.54 0.20 15)',
      dot: 'oklch(0.70 0.15 162)', accent: 'oklch(0.64 0.22 308)'
    },
    'sunset-ember': {
      isDark: true, pair: 'rose-quartz',
      bg: 'oklch(0.20 0.025 15 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.24 0.05 30), oklch(0.16 0.022 15))', bgSize: '100% 100%',
      border: 'oklch(0.74 0.16 48 / 0.16)', shadow: '0 18px 45px oklch(0 0 0 / 0.54)',
      text: 'oklch(0.96 0.015 48)', muted: 'oklch(0.67 0.03 25)', subtle: 'oklch(0.55 0.03 25)',
      tileBg: 'oklch(0.25 0.028 15)', tileBorder: 'oklch(0.74 0.16 48 / 0.11)',
      divider: 'oklch(0.74 0.16 48 / 0.12)',
      toggleBg: 'oklch(0.74 0.17 45)', toggleText: 'oklch(0.16 0.03 30)',
      pauseBg: 'oklch(0.84 0.16 84 / 0.14)', pauseBorder: 'oklch(0.84 0.16 84 / 0.28)', pauseText: 'oklch(0.86 0.14 84)',
      stopBg: 'oklch(0.68 0.21 16 / 0.16)', stopBorder: 'oklch(0.68 0.21 16 / 0.28)', stopText: 'oklch(0.78 0.17 16)',
      dot: 'oklch(0.84 0.16 84)', accent: 'oklch(0.74 0.17 45)'
    },
    'opencode-dark': {
      isDark: true, pair: 'light',
      bg: 'rgba(11,11,13,0.97)', bgImage: 'radial-gradient(rgba(244,244,245,0.045) 1px, transparent 1px)', bgSize: '18px 18px',
      border: '#2e2e34', shadow: '0 22px 60px rgba(0,0,0,0.62)',
      text: '#f4f4f5', muted: '#a1a1aa', subtle: '#71717a',
      tileBg: '#101013', tileBorder: '#1e1e22',
      divider: '#1e1e22',
      toggleBg: '#fafafa', toggleText: '#09090b',
      pauseBg: 'rgba(34,211,238,0.08)', pauseBorder: 'rgba(34,211,238,0.36)', pauseText: '#22d3ee',
      stopBg: 'rgba(248,113,113,0.08)', stopBorder: 'rgba(248,113,113,0.36)', stopText: '#f87171',
      dot: '#4ade80', accent: '#60a5fa'
    }
  };

  function ensureStyles() {
    if (document.getElementById('ts-hud-styles')) return;
    const style = document.createElement('style');
    style.id = 'ts-hud-styles';
    style.textContent = `
      @keyframes ts-hud-shimmer {
        0% { background-position: 200% 0; }
        100% { background-position: -200% 0; }
      }
      @keyframes ts-hud-wave {
        0%, 100% { transform: scaleY(0.35); opacity: 0.45; }
        50% { transform: scaleY(1); opacity: 1; }
      }
      @keyframes ts-scan-sweep {
        0% { transform: translateY(0%); opacity: 0.25; }
        50% { transform: translateY(100%); opacity: 0.85; }
        100% { transform: translateY(0%); opacity: 0.25; }
      }
      @keyframes ts-orb-pulse {
        0%, 100% { transform: scale(0.95); opacity: 0.75; }
        50% { transform: scale(1.12); opacity: 1; }
      }
      .ts-wave-bars { display:none; align-items:center; gap:2.5px; height:12px; }
      .ts-wave-bars.active { display:inline-flex; }
      .ts-wave-bars span { width:2.5px; height:10px; border-radius:9px; background:currentColor; animation:ts-hud-wave 0.85s ease-in-out infinite; }
      .ts-wave-bars span:nth-child(2) { animation-delay:0.14s; }
      .ts-wave-bars span:nth-child(3) { animation-delay:0.28s; }
      .ts-skel-bar {
        height: 6px; border-radius: 99px;
        background: linear-gradient(90deg, rgba(128,128,128,0.16) 25%, rgba(128,128,128,0.38) 50%, rgba(128,128,128,0.16) 75%);
        background-size: 200% 100%;
        animation: ts-hud-shimmer 1.2s ease-in-out infinite;
      }
      #turbosparx-hud { box-sizing:border-box; display:flex; flex-direction:column; max-width:calc(100vw - 20px); max-height:calc(100vh - 20px); overflow:auto; border-radius:0 !important; }
      #turbosparx-hud[data-layout="top-wide"] {
        display:grid !important; grid-template-columns:minmax(112px,.72fr) minmax(130px,1fr) minmax(245px,1.45fr);
        align-items:center; column-gap:15px; row-gap:5px; padding:12px 16px !important; border-radius:0 !important;
      }
      #turbosparx-hud[data-layout="top-wide"] #ts-drag-header {
        grid-column:1; grid-row:1; margin:0 !important; padding:0 !important; border:0 !important;
      }
      #turbosparx-hud[data-layout="top-wide"] #ts-action { grid-column:2; grid-row:1; min-width:0; margin:0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-stat-grid { grid-column:3; grid-row:1; margin:0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-skel-wrap,
      #turbosparx-hud[data-layout="top-wide"] #ts-cap-row { grid-column:2 / 4; margin:2px 0 0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-footer {
        grid-column:1 / -1; margin-top:5px; padding-top:9px; border-top:1px solid #1e1e22;
      }
      #turbosparx-hud[data-layout="side"] { width:278px !important; max-height:calc(100vh - 28px); padding:15px !important; border-radius:0 !important; }
      #turbosparx-hud[data-layout="side"] #ts-stat-grid { grid-template-columns:1fr 1fr !important; }
      #turbosparx-hud[data-layout="side"] #ts-tile-3 { grid-column:1 / -1; }
      #turbosparx-hud[data-layout="island"] { width:min(380px, calc(100vw - 30px)) !important; border-radius:0 !important; padding:16px 18px !important; }
      #turbosparx-hud[data-layout="island"] #ts-drag-header { padding-bottom:11px !important; }
      #turbosparx-hud[data-layout="island"] #ts-stat-grid { grid-template-columns:1fr 1fr 1.25fr !important; }
      #turbosparx-hud[data-layout="corner"] { width:306px !important; border-radius:0 !important; padding:14px 16px !important; }

      /* X3 HUD styling — sharp corners, mono labels, hairline details */
      #turbosparx-hud { -webkit-backdrop-filter:blur(10px) !important; backdrop-filter:blur(10px) !important; }
      #turbosparx-hud #ts-drag-header > div:first-child {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:11px !important; font-weight:600 !important; letter-spacing:.1em !important;
        text-transform:uppercase; gap:9px !important;
      }
      #turbosparx-hud #ts-status-dot { width:7px !important; height:7px !important; border-radius:0 !important; }
      #turbosparx-hud #ts-btn-interrupt, #turbosparx-hud #ts-btn-theme,
      #turbosparx-hud #ts-btn-pause, #turbosparx-hud #ts-btn-terminate {
        border-radius:0 !important; font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:9.5px !important; font-weight:500 !important; letter-spacing:.08em !important; text-transform:uppercase !important;
        padding:5px 10px !important; min-height:26px; line-height:1 !important; display:inline-flex; align-items:center; justify-content:center;
        box-shadow:none !important; transition:filter .15s ease, background-color .15s ease;
      }
      #turbosparx-hud #ts-btn-interrupt { border:1px solid rgba(248,113,113,.38) !important; background:rgba(248,113,113,.08) !important; color:#f87171 !important; }
      #turbosparx-hud #ts-action {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:10px !important; font-weight:400 !important; letter-spacing:.02em !important;
      }
      #turbosparx-hud #ts-stat-grid { gap:6px !important; margin-bottom:10px; }
      #turbosparx-hud #ts-tile-1, #turbosparx-hud #ts-tile-2, #turbosparx-hud #ts-tile-3 { border-radius:0 !important; padding:8px 10px !important; }
      #turbosparx-hud #ts-lbl-1, #turbosparx-hud #ts-lbl-2, #turbosparx-hud #ts-lbl-3 {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:8.5px !important; font-weight:500 !important; letter-spacing:.12em !important; margin-bottom:4px !important;
      }
      #turbosparx-hud #ts-solved, #turbosparx-hud #ts-code, #turbosparx-hud #ts-credits {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:16px !important; font-weight:500 !important; letter-spacing:-.03em;
      }
      #turbosparx-hud #ts-credits { font-size:14px !important; }
      #turbosparx-hud #ts-footer { gap:10px !important; }
      #turbosparx-hud #ts-hint { font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; font-size:9px !important; letter-spacing:.02em; }
      #turbosparx-hud #ts-cap-row > div:first-child { font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; letter-spacing:.04em; }
      #turbosparx-hud #ts-cap-row > div:last-child { border-radius:0 !important; background:#1e1e22 !important; }
      #turbosparx-hud #ts-cap-fill { border-radius:0 !important; background:linear-gradient(90deg,#22d3ee,#60a5fa) !important; }
      #turbosparx-hud .ts-skel-bar { border-radius:0 !important; }
      #turbosparx-hud .ts-wave-bars span { border-radius:0 !important; }
      @media (max-width:680px) {
        #turbosparx-hud[data-layout="top-wide"] { grid-template-columns:1fr; row-gap:8px; }
        #turbosparx-hud[data-layout="top-wide"] #ts-drag-header,
        #turbosparx-hud[data-layout="top-wide"] #ts-action,
        #turbosparx-hud[data-layout="top-wide"] #ts-stat-grid,
        #turbosparx-hud[data-layout="top-wide"] #ts-skel-wrap,
        #turbosparx-hud[data-layout="top-wide"] #ts-cap-row,
        #turbosparx-hud[data-layout="top-wide"] #ts-footer { grid-column:1; grid-row:auto; }
      }
    `;
    (document.head || document.documentElement).appendChild(style);
  }

  function getSavedTheme() {
    if (window.__turbosparx_theme && THEMES[window.__turbosparx_theme]) {
      return window.__turbosparx_theme;
    }
    try {
      const ls = localStorage.getItem('turbosparx_theme');
      if (ls && THEMES[ls]) return ls;
    } catch (e) {}
    return 'opencode-dark';
  }

  function applyTheme(mode) {
    const hud = document.getElementById('turbosparx-hud');
    if (!hud) return;
    const key = THEMES[mode] ? mode : 'opencode-dark';
    const t = THEMES[key];
    window.__turbosparx_theme = key;
    try { localStorage.setItem('turbosparx_theme', key); } catch (e) {}

    hud.style.backgroundColor = t.bg;
    hud.style.backgroundImage = t.bgImage || 'none';
    hud.style.backgroundSize = t.bgSize || 'auto';
    hud.style.border = '1px solid ' + t.border;
    hud.style.boxShadow = t.shadow;
    hud.style.color = t.text;

    const header = document.getElementById('ts-drag-header');
    if (header) header.style.borderBottom = '1px solid ' + t.divider;

    const dot = document.getElementById('ts-status-dot');
    if (dot && !window.__turbosparx_paused) dot.style.background = t.dot;

    const action = document.getElementById('ts-action');
    if (action) action.style.color = t.muted;

    ['ts-tile-1', 'ts-tile-2', 'ts-tile-3'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.style.background = t.tileBg;
        el.style.border = '1px solid ' + t.tileBorder;
      }
    });

    ['ts-lbl-1', 'ts-lbl-2', 'ts-lbl-3', 'ts-hint'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.style.color = t.subtle;
    });

    const toggle = document.getElementById('ts-btn-theme');
    if (toggle) {
      toggle.style.background = t.toggleBg;
      toggle.style.color = t.toggleText;
      toggle.innerText = t.isDark ? 'Light' : 'Dark';
    }

    const pauseBtn = document.getElementById('ts-btn-pause');
    if (pauseBtn) {
      pauseBtn.style.background = t.pauseBg;
      pauseBtn.style.border = '1px solid ' + t.pauseBorder;
      pauseBtn.style.color = t.pauseText;
    }

    const stopBtn = document.getElementById('ts-btn-terminate');
    if (stopBtn) {
      stopBtn.style.background = t.stopBg;
      stopBtn.style.border = '1px solid ' + t.stopBorder;
      stopBtn.style.color = t.stopText;
    }
  }

  function clearScanOverlay() {
    const ov = document.getElementById('ts-ai-scan-overlay');
    if (ov) ov.remove();
  }

  function setAiState(stateName, labelText, cropBox) {
    const wave = document.getElementById('ts-ai-wave');
    const skel = document.getElementById('ts-skel-wrap');
    const intBtn = document.getElementById('ts-btn-interrupt');
    const dot = document.getElementById('ts-status-dot');
    const pauseBtn = document.getElementById('ts-btn-pause');
    const curTheme = THEMES[window.__turbosparx_theme] || THEMES['opencode-dark'];

    if (labelText) {
      const act = document.getElementById('ts-action');
      if (act) act.innerText = labelText;
    }

    if (stateName === 'thinking') {
      window.__turbosparx_ai_anim_active = true;
      if (wave) wave.classList.add('active');
      if (skel) skel.style.display = 'flex';
      if (intBtn) intBtn.style.display = 'inline-flex';
      if (dot) {
        dot.style.background = curTheme.accent;
        dot.style.animation = 'ts-orb-pulse 0.9s ease-in-out infinite';
      }
      clearScanOverlay();
      if (cropBox && cropBox.width > 40 && cropBox.height > 40) {
        const ov = document.createElement('div');
        ov.id = 'ts-ai-scan-overlay';
        ov.style.cssText = `position:fixed;left:${cropBox.x}px;top:${cropBox.y}px;width:${cropBox.width}px;height:${cropBox.height}px;border-radius:0;pointer-events:none;z-index:2147483645;border:1px solid #22d3ee;box-shadow:0 0 0 1px rgba(34,211,238,0.22), 0 18px 50px rgba(0,0,0,0.45);overflow:hidden;transition:opacity 0.2s ease;`;
        const beam = document.createElement('div');
        beam.style.cssText = 'position:absolute;left:0;right:0;top:0;height:28%;background:linear-gradient(180deg, transparent, rgba(34,211,238,0.16), transparent);animation:ts-scan-sweep 1.8s ease-in-out infinite;';
        const tag = document.createElement('div');
        tag.style.cssText = 'position:absolute;top:8px;left:8px;padding:4px 8px;border-radius:0;background:rgba(11,11,13,0.94);color:#f4f4f5;border:1px solid #2e2e34;font-size:9px;font-weight:500;font-family:"Cascadia Mono","SF Mono",Consolas,ui-monospace,monospace;letter-spacing:0.08em;text-transform:uppercase;';
        tag.innerText = 'AI Targeted Crop';
        ov.appendChild(beam);
        ov.appendChild(tag);
        document.body.appendChild(ov);
      }
    } else if (stateName === 'skeleton') {
      if (wave) wave.classList.remove('active');
      if (skel) skel.style.display = 'flex';
      if (intBtn) intBtn.style.display = 'none';
      clearScanOverlay();
    } else if (stateName === 'paused') {
      window.__turbosparx_ai_anim_active = false;
      if (wave) wave.classList.remove('active');
      if (skel) skel.style.display = 'none';
      if (intBtn) intBtn.style.display = 'none';
      if (dot) {
        dot.style.background = 'oklch(0.78 0.16 75)';
        dot.style.animation = 'ts-orb-pulse 1.3s ease-in-out infinite';
      }
      if (pauseBtn) pauseBtn.innerText = 'Resume';
      clearScanOverlay();
    } else {
      window.__turbosparx_ai_anim_active = false;
      if (wave) wave.classList.remove('active');
      if (skel) skel.style.display = 'none';
      if (intBtn) intBtn.style.display = 'none';
      if (dot) {
        dot.style.background = curTheme.dot;
        dot.style.animation = 'none';
      }
      if (pauseBtn) pauseBtn.innerText = window.__turbosparx_paused ? 'Resume' : 'Pause';
      clearScanOverlay();
    }
  }

  function cancelAiAnimation() {
    window.__turbosparx_ai_interrupted = true;
    setAiState('idle', 'AI interrupted');
  }

  window.__turbosparx_apply_theme = applyTheme;
  window.__turbosparx_set_ai_state = setAiState;
  window.__turbosparx_cancel_ai_anim = cancelAiAnimation;

  function mountHud() {
    if (!document.body || document.getElementById('turbosparx-hud')) return;
    ensureStyles();

    const hud = document.createElement('div');
    hud.id = 'turbosparx-hud';
    hud.style.position = 'fixed';
    hud.style.bottom = '20px';
    hud.style.right = '20px';
    hud.style.width = '306px';
    hud.style.backdropFilter = 'blur(14px)';
    hud.style.WebkitBackdropFilter = 'blur(14px)';
    hud.style.borderRadius = '20px';
    hud.style.fontFamily = '-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, system-ui, sans-serif';
    hud.style.fontSize = '12px';
    hud.style.zIndex = '2147483647';
    hud.style.padding = '14px 16px';
    hud.style.userSelect = 'none';
    hud.style.transition = 'background 0.2s ease, border-color 0.2s ease, color 0.2s ease';

    hud.innerHTML = `
      <div id="ts-drag-header" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; padding-bottom:9px; cursor:move;">
        <div style="display:flex; align-items:center; gap:8px; font-weight:700; font-size:13px; letter-spacing:-0.2px;">
          <span id="ts-status-dot" style="width:8px; height:8px; border-radius:50%; display:inline-block;"></span>
          <span>TurboSparx</span>
          <span id="ts-ai-wave" class="ts-wave-bars"><span></span><span></span><span></span></span>
        </div>
        <div style="display:flex; align-items:center; gap:6px;">
          <button id="ts-btn-interrupt" style="display:none; border:none; padding:4px 8px; border-radius:999px; font-size:10px; font-weight:700; cursor:pointer; background:oklch(0.68 0.20 22 / 0.18); color:oklch(0.62 0.20 22);">
            Interrupt
          </button>
          <button id="ts-btn-theme" style="border:none; padding:4px 10px; border-radius:999px; font-size:10.5px; font-weight:600; cursor:pointer;">
            Dark
          </button>
        </div>
      </div>

      <div id="ts-action" style="font-size:11.5px; font-weight:500; margin-bottom:8px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
        Ready
      </div>

      <div id="ts-skel-wrap" style="display:none; flex-direction:column; gap:5px; margin-bottom:9px;">
        <div class="ts-skel-bar" style="width:86%;"></div>
        <div class="ts-skel-bar" style="width:58%; height:5px;"></div>
      </div>

      <div id="ts-stat-grid" style="display:grid; grid-template-columns:1fr 1fr 1.25fr; gap:7px; margin-bottom:10px;">
        <div id="ts-tile-1" style="padding:7px 9px; border-radius:12px;">
          <div id="ts-lbl-1" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Solved</div>
          <div id="ts-solved" style="font-size:14px; font-weight:700; font-variant-numeric:tabular-nums;">0</div>
        </div>
        <div id="ts-tile-2" style="padding:7px 9px; border-radius:12px;">
          <div id="ts-lbl-2" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Code</div>
          <div id="ts-code" style="font-size:14px; font-weight:700; font-variant-numeric:tabular-nums;">--</div>
        </div>
        <div id="ts-tile-3" style="padding:7px 9px; border-radius:12px;">
          <div id="ts-lbl-3" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Credits</div>
          <div id="ts-credits" style="font-size:13.5px; font-weight:700; font-variant-numeric:tabular-nums;">0.0 cr</div>
        </div>
      </div>

      <div id="ts-cap-row" style="display:none; margin-bottom:9px;">
        <div style="display:flex; justify-content:space-between; font-size:9.5px; opacity:0.75; margin-bottom:3px;">
          <span id="ts-tokens-lbl">0 tok</span>
          <span id="ts-cap-lbl">Cap 0%</span>
        </div>
        <div style="height:4px; border-radius:99px; background:rgba(128,128,128,0.18); overflow:hidden;">
          <div id="ts-cap-fill" style="height:100%; width:0%; border-radius:99px; background:linear-gradient(90deg in oklch, oklch(0.77 0.16 168), oklch(0.62 0.21 275), oklch(0.68 0.20 22)); transition:width 0.3s ease;"></div>
        </div>
      </div>

      <div id="ts-footer" style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <span id="ts-hint" style="font-size:10px;">Alt+H pause &bull; Ctrl+O stop</span>
        <div style="display:flex; gap:6px;">
          <button id="ts-btn-pause" style="padding:5px 10px; border-radius:999px; font-size:10.5px; font-weight:600; cursor:pointer;">
            Pause
          </button>
          <button id="ts-btn-terminate" style="padding:5px 11px; border-radius:999px; font-size:10.5px; font-weight:600; cursor:pointer;">
            Stop
          </button>
        </div>
      </div>
    `;

    const allowedLayouts = ['top-wide', 'side', 'corner', 'island'];
    function applyLayout(requested) {
      const key = String(requested || 'corner').toLowerCase();
      const layout = allowedLayouts.includes(key) ? key : 'corner';
      window.__turbosparx_layout = layout;
      hud.dataset.layout = layout;
      hud.dataset.layoutApplied = '1';
      hud.style.position = 'fixed';
      hud.style.left = 'auto'; hud.style.right = 'auto'; hud.style.top = 'auto'; hud.style.bottom = 'auto';
      hud.style.transform = 'none';
      hud.style.width = '306px';
      hud.style.maxHeight = 'calc(100vh - 20px)';
      if (layout === 'top-wide') {
        hud.style.top='12px'; hud.style.left='50%'; hud.style.right='auto'; hud.style.bottom='auto';
        hud.style.transform='translateX(-50%)'; hud.style.width='min(920px, calc(100vw - 28px))'; hud.style.maxHeight='calc(100vh - 24px)';
      } else if (layout === 'side') {
        hud.style.top='50%'; hud.style.right='14px'; hud.style.bottom='auto'; hud.style.left='auto';
        hud.style.transform='translateY(-50%)'; hud.style.width='278px'; hud.style.maxHeight='calc(100vh - 28px)';
      } else if (layout === 'island') {
        hud.style.bottom='20px'; hud.style.left='50%'; hud.style.right='auto'; hud.style.top='auto';
        hud.style.transform='translateX(-50%)'; hud.style.width='min(380px, calc(100vw - 30px))';
      } else {
        hud.style.bottom='20px'; hud.style.right='20px'; hud.style.left='auto'; hud.style.top='auto'; hud.style.width='306px';
      }
      hud.style.display = layout === 'top-wide' ? 'grid' : 'flex';
      return layout;
    }
    window.__turbosparx_apply_layout = applyLayout;
    document.body.appendChild(hud);
    applyLayout(window.__turbosparx_layout || 'corner');
    const consolePanel = document.createElement('div');
    consolePanel.id = 'ts-live-console';
    consolePanel.style.cssText = 'display:none;position:fixed;right:18px;top:18px;bottom:18px;width:min(520px,calc(100vw - 36px));z-index:2147483647;background:rgba(12,14,18,.94);color:#e9eef5;border:1px solid rgba(255,255,255,.16);border-radius:16px;box-shadow:0 20px 70px rgba(0,0,0,.45);backdrop-filter:blur(22px);font:11px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace;overflow:hidden;';
    consolePanel.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;padding:13px 15px;border-bottom:1px solid rgba(255,255,255,.12);font:600 13px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"><span>Live Console <small style="opacity:.55;font-weight:400;">Ctrl+Y</small></span><button id="ts-console-close" style="border:0;background:transparent;color:#fff;font-size:20px;cursor:pointer;">&times;</button></div><div id="ts-console-entries" style="height:calc(100% - 48px);overflow:auto;padding:12px 14px;"><div style="color:#93a1b2;">Waiting for session events…</div></div>';
    document.body.appendChild(consolePanel);
    const consoleEntries = consolePanel.querySelector('#ts-console-entries');
    window.__tsPushLiveLog = function(entry) {
      if (!entry || !consoleEntries) return;
      if (consoleEntries.children.length === 1 && consoleEntries.textContent.includes('Waiting for session events')) consoleEntries.innerHTML = '';
      const row = document.createElement('div'); row.style.cssText = 'display:grid;grid-template-columns:76px minmax(0,1fr) auto;gap:9px;padding:5px 0;border-bottom:1px solid rgba(255,255,255,.055);';
      const time = document.createElement('span'); time.style.color='#8b9bad'; time.textContent=entry.time || '';
      const msg = document.createElement('span'); msg.style.overflowWrap='anywhere'; msg.textContent=entry.message || '';
      if (entry.level === 'error') msg.style.color='#ff8e8e'; else if (entry.level === 'warning') msg.style.color='#ffd18b'; else if (entry.level === 'success') msg.style.color='#9de4bd';
      const latency = document.createElement('span'); latency.style.color='#9ba9b8'; latency.textContent=entry.latency_ms != null ? Math.round(entry.latency_ms)+' ms' : '';
      row.append(time,msg,latency); consoleEntries.appendChild(row); consoleEntries.scrollTop=consoleEntries.scrollHeight;
      while(consoleEntries.children.length>240) consoleEntries.firstChild.remove();
    };
    function toggleConsole(force) { consolePanel.style.display = force === undefined ? (consolePanel.style.display==='none'?'block':'none') : (force?'block':'none'); }
    window.__tsToggleLiveConsole = toggleConsole;
    consolePanel.querySelector('#ts-console-close').addEventListener('click',()=>toggleConsole(false));
    applyTheme(getSavedTheme());

    function triggerTerminate() {
      window.__turbosparx_terminated = true;
      cancelAiAnimation();
      hud.style.opacity = '0.55';
      const act = document.getElementById('ts-action');
      if (act) act.innerText = 'Stopping...';
    }

    function togglePauseFromUi(source) {
      if (source === 'key' && (Date.now() - (window.__ts_last_py_pause_ts || 0) < 450)) {
        return;
      }
      window.__turbosparx_pause_toggle_req = (window.__turbosparx_pause_toggle_req || 0) + 1;
      window.__turbosparx_paused = !window.__turbosparx_paused;
      if (window.__turbosparx_paused) {
        setAiState('paused', 'Paused (Alt+H to resume)');
      } else {
        setAiState('idle', 'Resuming...');
      }
    }

    document.getElementById('ts-btn-theme').addEventListener('mousedown', (e) => e.stopPropagation());
    document.getElementById('ts-btn-theme').addEventListener('click', (e) => {
      e.stopPropagation();
      const cur = THEMES[window.__turbosparx_theme] ? window.__turbosparx_theme : 'opencode-dark';
      const next = (THEMES[cur] && THEMES[cur].pair) ? THEMES[cur].pair : (THEMES[cur].isDark ? 'opencode-dark' : 'light');
      window.__turbosparx_theme_manual = true;
      applyTheme(next);
    });

    document.getElementById('ts-btn-interrupt').addEventListener('click', (e) => {
      e.stopPropagation();
      cancelAiAnimation();
    });

    document.getElementById('ts-btn-pause').addEventListener('click', (e) => {
      e.stopPropagation();
      togglePauseFromUi('btn');
    });

    document.getElementById('ts-btn-terminate').addEventListener('click', (e) => {
      e.stopPropagation();
      triggerTerminate();
    });

    if (!window.__turbosparx_key_bound) {
      window.__turbosparx_key_bound = true;
      window.addEventListener('keydown', function(e) {
        if (e.ctrlKey && (e.key === 'o' || e.key === 'O')) {
          e.preventDefault();
          triggerTerminate();
        } else if (e.altKey && (e.key === 'h' || e.key === 'H')) {
          e.preventDefault();
          togglePauseFromUi('key');
        } else if (e.ctrlKey && (e.key === 'y' || e.key === 'Y')) {
          e.preventDefault(); if (window.__tsToggleLiveConsole) window.__tsToggleLiveConsole();
        } else if (e.key === 'Escape' && window.__turbosparx_ai_anim_active) {
          cancelAiAnimation();
        }
      });
    }

    const header = document.getElementById('ts-drag-header');
    let isDown = false, offset = [0, 0];
    header.addEventListener('mousedown', function(e) {
      if (e.target && (e.target.id === 'ts-btn-theme' || e.target.id === 'ts-btn-interrupt')) return;
      const rect = hud.getBoundingClientRect();
      isDown = true;
      offset = [rect.left - e.clientX, rect.top - e.clientY];
      hud.style.transform = 'none';
      hud.style.left = rect.left + 'px';
      hud.style.top = rect.top + 'px';
      hud.style.right = 'auto';
      hud.style.bottom = 'auto';
    });
    document.addEventListener('mouseup', () => { isDown = false; });
    document.addEventListener('mousemove', function(e) {
      if (isDown) {
        hud.style.left = (e.clientX + offset[0]) + 'px';
        hud.style.top  = (e.clientY + offset[1]) + 'px';
        hud.style.right = 'auto';
        hud.style.bottom = 'auto';
      }
    });
  }

  if (document.body) mountHud();
  else document.addEventListener('DOMContentLoaded', mountHud);
})();
"""


class SparxBot:
    def __init__(self, cfg):
        self.cfg                 = cfg
        self.profile_name        = str(cfg.get("profile_name", "")).strip()
        self.track_bookwork      = bool(cfg.get("track_bookwork", True))
        self.bookwork            = self._load_bookwork() if self.track_bookwork else {}
        self.session_bookwork    = {}
        self.solved              = 0
        self.session_solved      = 0
        self.terminate_requested = False
        self.current_code        = "--"
        self.hud_theme           = normalize_theme(cfg.get("theme"), "opencode-dark")
        self.ai_config           = cfg.get("ai_config") or load_ai_config()
        self.model_order         = cfg.get("model_order") or self.ai_config.get("model_order", [])
        self.smart_save          = bool(cfg.get("smart_save", self.ai_config.get("smart_save", True)))
        requested_layout         = str(cfg.get("layout", self.ai_config.get("layout", "corner"))).lower().strip()
        self.display_layout      = requested_layout if requested_layout in ("top-wide", "side", "corner", "island") else "corner"
        self.base_model          = cfg.get("model") or (self.model_order[0]["provider"] + ":" + self.model_order[0]["model"] if self.model_order else "")
        self.model_name          = self.base_model

        # Latest homework locking & strict in-order tracking
        self.target_hwk_key      = None
        self.target_hwk_bounds   = None
        self.latest_hwk_done     = False

        # Wrong-question & anti-infinite-loop tracking
        self.failed_first_pass   = set()
        self.permanently_skipped = set()
        self.last_wrong_answer   = {}
        self.bookwork_rejected   = set()
        self.question_attempts   = {}
        self.transient_retries   = {}
        self._last_ai_transient_fail = False
        self.skipped_tasks       = set()
        self.task_visits         = {}
        self.current_hwk_key     = "latest_hwk"
        self.current_task_key    = None

        if cfg["resume"] and cfg.get("saved_data"):
            ss = cfg["saved_data"]
            self.solved = ss.get("questions_solved", 0)
            prof_lbl = f" for '{self.profile_name}'" if self.profile_name else ""
            print(f"  [+] Resumed previous state{prof_lbl}: {self.solved} questions solved.")

        self.provider_keys = {k: v.get("key", "") for k, v in self.ai_config.get("providers", {}).items()}
        if not self.model_order:
            raise RuntimeError("No AI models configured. Open Settings, add a provider key, and load models.")
        self.client = _new_gemini_client(self.provider_keys.get("gemini")) if self.provider_keys.get("gemini") else None
        self.response_cache = _load_response_cache()
        self._last_ai_cache_hit = False

        # Pause (Alt+H), interruptible AI, and token/credit usage cap tracking
        self.paused               = False
        self._last_hotkey_ts      = 0.0
        self._last_ui_pause_req   = 0
        self._ai_interrupt_flag   = False
        self._cap_triggered       = False

        self.usage_store          = load_usage_store()
        self.token_cap            = int(self.usage_store.get("token_cap", 0) or 0)
        self.spending_cap_usd     = float(self.usage_store.get("spending_cap_usd", 0.0) or 0.0)
        self.cap_action           = str(self.usage_store.get("cap_action", "pause"))
        self.session_usage        = _default_usage_bucket()
        self.session_started_at   = time.time()
        self.session_start_solved = self.solved
        self.live_log_cursor      = 0
        global LIVE_LOG_SEQUENCE
        with LIVE_LOG_LOCK:
            LIVE_SESSION_LOGS.clear()
            LIVE_LOG_SEQUENCE = 0
        add_live_log(f"Session started · {self.profile_name or 'Default profile'}", "success")

    def _load_bookwork(self):
        codes = {}
        if BOOKWORK_FILE.exists():
            for line in BOOKWORK_FILE.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if " = " in line and not line.startswith("#"):
                    k, v = line.split(" = ", 1)
                    codes[k.strip().upper()] = v.strip()
        return codes

    def _clean_bookwork_answer(self, raw_val):
        """Keep ONLY the final answer (no working out, steps, or explanations)."""
        if not raw_val:
            return ""
        txt = str(raw_val).strip()
        if not txt or txt.lower() == "interactive":
            return ""
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip() and not re.match(r"^UNIT\s*:", ln.strip(), re.I)]
        if not lines:
            return ""
        ans_line = lines[-1]
        for ln in reversed(lines):
            if re.match(r"^ANSWER\s*:", ln, re.I):
                ans_line = re.sub(r"^ANSWER\s*:\s*", "", ln, flags=re.I).strip()
                break
        else:
            ans_line = re.sub(r"^(?:ANSWER|Final\s+answer)\s*:\s*", "", ans_line, flags=re.I).strip()

        if "->" in ans_line or "=>" in ans_line or "\u21d2" in ans_line:
            ans_line = re.split(r"(?:->|=>|\u21d2)", ans_line)[-1].strip()
        if ans_line.count("=") > 1:
            ans_line = ans_line.split("=")[-1].strip()

        ans_line = re.sub(r"\s+", " ", ans_line).strip()
        if not ans_line or ans_line.lower() == "interactive":
            return ""
        return ans_line

    def _save_bookwork(self, code, answer):
        if not self.track_bookwork:
            return
        if not code or code == "--" or not answer:
            return
        code = code.strip().upper()
        if not re.match(r"^[0-9]+[A-Z]$", code):
            return
        clean = self._clean_bookwork_answer(answer)
        if not clean:
            return
        self.bookwork[code] = clean
        self.session_bookwork[code] = clean
        lines = [
            "# TurboSparx Bookwork Codes",
            f"# Last updated: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
            "",
        ]
        for k in sorted(self.bookwork):
            lines.append(f"{k} = {self.bookwork[k]}")
        BOOKWORK_FILE.write_text("\n".join(lines), encoding="utf-8")
        print(f"  [Bookwork Saved] {code} = {clean}")

    def _format_session_bookwork_txt(self):
        lines = [
            "# TurboSparx Session Bookwork Codes",
            f"# Date: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
            "",
        ]
        for k, v in self.session_bookwork.items():
            lines.append(f"{k} = {v}")
        return "\n".join(lines) + "\n"

    def _save_session(self):
        update_profile_session(self.profile_name, self.solved)

    async def _flush_live_logs(self, page):
        with LIVE_LOG_LOCK:
            pending = [dict(x) for x in LIVE_SESSION_LOGS if int(x.get("id", 0)) > self.live_log_cursor]
        if not pending:
            return
        self.live_log_cursor = max(int(x.get("id", 0)) for x in pending)
        try:
            await page.evaluate("entries => entries.forEach(entry => window.__tsPushLiveLog && window.__tsPushLiveLog(entry))", pending)
        except Exception:
            pass

    async def _live_log(self, page, message, level="info", latency_ms=None):
        add_live_log(message, level, latency_ms)
        await self._flush_live_logs(page)

    def _record_recent_activity(self):
        solved = max(0, int(self.session_solved or 0))
        if solved <= 0:
            return
        with LIVE_LOG_LOCK:
            logs = [dict(x) for x in LIVE_SESSION_LOGS[-180:]]
        entry = {
            "id": str(int(time.time() * 1000)),
            "profile": self.profile_name or "Default profile",
            "solved": solved,
            "duration_sec": max(0, int(time.time() - self.session_started_at)),
            "model": self.model_name or self.base_model or "Unknown model",
            "created_at": datetime.datetime.now().astimezone().isoformat(),
            "bookwork": [{"code":k,"answer":v} for k,v in self.session_bookwork.items()],
            "logs": logs,
        }
        try:
            save_recent_activity_entry(entry)
        except Exception as exc:
            print(f"  [!] Could not save recent activity: {exc}")

    async def _set_hud_visible(self, page, visible):
        try:
            display = "block" if visible else "none"
            await page.evaluate(
                f"(() => {{ const h = document.getElementById('turbosparx-hud'); if (h) h.style.display = '{display}'; const ov = document.getElementById('ts-ai-scan-overlay'); if (ov) ov.style.display = '{display}'; }})();"
            )
        except Exception:
            pass

    def _compute_cap_pct(self):
        pct = 0.0
        if self.token_cap > 0:
            pct = max(pct, min(100.0, (self.session_usage["total_tokens"] / self.token_cap) * 100.0))
        if self.spending_cap_usd > 0:
            pct = max(pct, min(100.0, (self.session_usage["cost_usd"] / self.spending_cap_usd) * 100.0))
        return round(pct, 1)

    async def _sync_hud_controls(self, page):
        try:
            flags = await page.evaluate("""
            (() => ({
              terminated: Boolean(window.__turbosparx_terminated),
              pauseReq: Number(window.__turbosparx_pause_toggle_req || 0),
              uiPaused: Boolean(window.__turbosparx_paused),
              aiInterrupted: Boolean(window.__turbosparx_ai_interrupted)
            }))();
            """)
            if flags.get("terminated") and not self.terminate_requested:
                print("\n[Stop] HUD Stop / Ctrl+O triggered.")
                self.terminate_requested = True
            if flags.get("aiInterrupted"):
                self._ai_interrupt_flag = True
                await page.evaluate("window.__turbosparx_ai_interrupted = false;")
            req = int(flags.get("pauseReq", 0) or 0)
            if req != self._last_ui_pause_req:
                self._last_ui_pause_req = req
                if (time.monotonic() - self._last_hotkey_ts) > 0.45:
                    self.paused = bool(flags.get("uiPaused"))
                    print(f"\n[{'Paused' if self.paused else 'Resumed'}] Toggled via HUD / Alt+H.")
        except Exception:
            pass

    async def _set_ai_state(self, page, state_name, label="", crop_box=None):
        try:
            await page.evaluate(
                "([st, lbl, box]) => { if (window.__turbosparx_set_ai_state) window.__turbosparx_set_ai_state(st, lbl, box); }",
                [state_name, label, crop_box],
            )
        except Exception:
            pass

    async def _wait_if_paused(self, page):
        await self._sync_hud_controls(page)
        if not self.paused or self.terminate_requested:
            return
        await self._set_ai_state(page, "paused", "Paused (Alt+H to resume)")
        while self.paused and not self.terminate_requested:
            await asyncio.sleep(0.15)
            await self._sync_hud_controls(page)
            try:
                await page.evaluate(
                    "([ts, p]) => { window.__ts_last_py_pause_ts = ts; window.__turbosparx_paused = p; }",
                    [int(self._last_hotkey_ts * 1000) if self._last_hotkey_ts else 0, self.paused],
                )
            except Exception:
                pass
        if not self.terminate_requested:
            await self._set_ai_state(page, "idle", "Resumed")

    async def _sleep_interruptible(self, page, total_ms):
        elapsed = 0
        while elapsed < total_ms and not self.terminate_requested:
            await self._wait_if_paused(page)
            if self.terminate_requested:
                break
            chunk = min(150, total_ms - elapsed)
            await page.wait_for_timeout(chunk)
            elapsed += chunk

    def _record_usage(self, model_name, prompt_tokens, output_tokens, crop_saved_pct=0):
        prompt_tokens = max(0, int(prompt_tokens or 0))
        output_tokens = max(0, int(output_tokens or 0))
        total_tokens = prompt_tokens + output_tokens
        cost_usd, credits = compute_call_cost_and_credits(model_name, prompt_tokens, output_tokens)

        for bucket in (self.session_usage, self.usage_store["lifetime"]):
            bucket["prompt_tokens"] += prompt_tokens
            bucket["output_tokens"] += output_tokens
            bucket["total_tokens"] += total_tokens
            bucket["credits"] = round(bucket["credits"] + credits, 3)
            bucket["cost_usd"] = round(bucket["cost_usd"] + cost_usd, 6)
            bucket["api_calls"] += 1
            if crop_saved_pct > 0:
                bucket["crop_samples"] += 1
                bucket["crop_saved_pct_sum"] = round(bucket["crop_saved_pct_sum"] + float(crop_saved_pct), 2)

        self.session_usage["updated_at"] = datetime.datetime.now().isoformat()
        self.usage_store["last_session"] = dict(self.session_usage)
        self._record_daily_usage(total_tokens)
        save_usage_store(self.usage_store)

    def _record_cache_hit(self, cached_entry):
        """Track local cache reuse separately from provider-billed tokens."""
        saved = max(0, int(cached_entry.get("prompt_tokens", 0) or 0) + int(cached_entry.get("output_tokens", 0) or 0))
        for bucket in (self.session_usage, self.usage_store["lifetime"]):
            bucket["cache_hits"] = int(bucket.get("cache_hits", 0)) + 1
            bucket["cache_saved_tokens"] = int(bucket.get("cache_saved_tokens", 0)) + saved
        self.session_usage["updated_at"] = datetime.datetime.now().isoformat()
        self.usage_store["last_session"] = dict(self.session_usage)
        today = datetime.date.today().isoformat()
        history = self.usage_store.setdefault("history", [])
        item = next((x for x in history if x.get("date") == today), None)
        if item is None:
            item = {"date": today, "tokens": 0, "calls": 0, "cache_hits": 0}
            history.append(item)
        item["cache_hits"] = int(item.get("cache_hits", 0)) + 1
        self.usage_store["history"] = history[-45:]
        save_usage_store(self.usage_store)

    def _record_daily_usage(self, tokens):
        today = datetime.date.today().isoformat()
        history = self.usage_store.setdefault("history", [])
        item = next((x for x in history if x.get("date") == today), None)
        if item is None:
            item = {"date": today, "tokens": 0, "calls": 0, "cache_hits": 0}
            history.append(item)
        item["tokens"] = int(item.get("tokens", 0)) + int(tokens)
        item["calls"] = int(item.get("calls", 0)) + 1
        self.usage_store["history"] = history[-45:]

    async def _check_usage_cap(self, page):
        if self._cap_triggered:
            return False
        hit_tok = self.token_cap > 0 and self.session_usage["total_tokens"] >= self.token_cap
        hit_usd = self.spending_cap_usd > 0 and self.session_usage["cost_usd"] >= self.spending_cap_usd
        if not (hit_tok or hit_usd):
            return False

        self._cap_triggered = True
        reason = "Token cap" if hit_tok else "Spending cap"
        if self.cap_action == "stop":
            print(f"\n[Cap] {reason} reached! Stopping session cleanly.")
            await self._update_hud(page, f"{reason} reached -> stopping...")
            self.terminate_requested = True
            return True
        else:
            print(f"\n[Cap] {reason} reached! Pausing bot (press Alt+H to continue).")
            self.paused = True
            await self._set_ai_state(page, "paused", f"{reason} reached! Paused (Alt+H)")
            return True

    async def _update_hud(self, page, action=""):
        if action:
            print(f"  [Action] {action}")

        try:
            if self.hud_theme in VALID_THEMES:
                await page.evaluate(
                    f"(() => {{ if (!window.__turbosparx_theme_manual) window.__turbosparx_theme = {json.dumps(self.hud_theme)}; }})();"
                )
            await page.evaluate(
                f"(() => {{ window.__turbosparx_layout = {json.dumps(self.display_layout)}; }})();"
            )
            await page.evaluate(HUD_SCRIPT)
            await page.evaluate(
                """(layout) => {
                  const h = document.getElementById('turbosparx-hud');
                  if (h && h.dataset.layout !== layout && window.__turbosparx_apply_layout) {
                    window.__turbosparx_apply_layout(layout);
                    window.__turbosparx_layout = layout;
                  }
                }""",
                self.display_layout,
            )
            if self.hud_theme in VALID_THEMES:
                await page.evaluate(
                    f"(() => {{ if (!window.__turbosparx_theme_manual && window.__turbosparx_apply_theme && window.__turbosparx_theme !== {json.dumps(self.hud_theme)}) window.__turbosparx_apply_theme({json.dumps(self.hud_theme)}); }})();"
                )
            theme_now = await page.evaluate("() => window.__turbosparx_theme || null")
            if theme_now in VALID_THEMES:
                self.hud_theme = theme_now

            await self._sync_hud_controls(page)

            has_cap = (self.token_cap > 0 or self.spending_cap_usd > 0)
            cap_pct = self._compute_cap_pct()
            credits_str = f"{self.session_usage['credits']:.1f} cr"
            tokens_lbl = f"{self.session_usage['total_tokens']:,} tok (${self.session_usage['cost_usd']:.4f})"
            cap_lbl = f"Cap {cap_pct:.0f}%"

            await page.evaluate("""
            ([hasAction, actTxt, solved, code, creditsStr, tokensLbl, hasCap, capPct, capLbl, isPaused]) => {
              const a = document.getElementById('ts-action');
              const s = document.getElementById('ts-solved');
              const c = document.getElementById('ts-code');
              const cr = document.getElementById('ts-credits');
              const capRow = document.getElementById('ts-cap-row');
              const tokEl = document.getElementById('ts-tokens-lbl');
              const capEl = document.getElementById('ts-cap-lbl');
              const fillEl = document.getElementById('ts-cap-fill');
              const pBtn = document.getElementById('ts-btn-pause');
              window.__turbosparx_paused = Boolean(isPaused);
              if (a && hasAction) a.innerText = actTxt;
              if (s) s.innerText = solved;
              if (c) c.innerText = code;
              if (cr) cr.innerText = creditsStr;
              if (capRow) capRow.style.display = (hasCap || tokEl) ? 'block' : 'none';
              if (tokEl) tokEl.innerText = tokensLbl;
              if (capEl) capEl.innerText = hasCap ? capLbl : 'No cap';
              if (fillEl) fillEl.style.width = (hasCap ? Math.min(100, capPct) : 0) + '%';
              if (pBtn) pBtn.innerText = isPaused ? 'Resume' : 'Pause';
            }
            """, [
                bool(action),
                action,
                self.solved,
                self.current_code,
                credits_str,
                tokens_lbl,
                has_cap,
                cap_pct,
                cap_lbl,
                self.paused,
            ])
        except Exception:
            pass

    async def _is_button_enabled(self, locator):
        """Return True only if a visible button/control is genuinely enabled and clickable."""
        try:
            if not await locator.is_visible(timeout=250):
                return False
            return await locator.evaluate("""
            (el) => {
              if (!el) return false;
              if (el.disabled || el.hasAttribute('disabled')) return false;
              if (el.getAttribute('aria-disabled') === 'true') return false;
              const cls = (el.className || '').toString().toLowerCase();
              if (cls.includes('disabled')) return false;
              const s = window.getComputedStyle(el);
              if (s.pointerEvents === 'none' || s.cursor === 'not-allowed') return false;
              if (parseFloat(s.opacity) < 0.45) return false;
              return true;
            }
            """)
        except Exception:
            return False

    async def _safe_click(self, locator, allow_force=True):
        """Reliably click an element once using Playwright (moves real mouse cursor)."""
        try:
            await locator.scroll_into_view_if_needed(timeout=2000)
            await locator.click(timeout=4000)
            return True
        except Exception:
            if allow_force:
                try:
                    await locator.click(force=True, timeout=3000)
                    return True
                except Exception:
                    try:
                        await locator.evaluate("el => el.click()")
                        return True
                    except Exception:
                        return False
            return False

    async def _click_continue_if_present(self, page):
        """Click an enabled 'Continue' button on post-answer (right or wrong) or transition screens."""
        try:
            url_low = page.url.lower()
            body_low = (await page.inner_text("body")).lower()
            if "/student/homework" in url_low or "homework due" in body_low:
                return False
            cont_btn = page.locator("button:visible, a:visible, [role='button']:visible").filter(
                has_text=re.compile(r"^\s*continue\s*$", re.I)
            ).first
            if await cont_btn.is_visible(timeout=250) and await self._is_button_enabled(cont_btn):
                await self._update_hud(page, "Clicking Continue...")
                await self._safe_click(cont_btn)
                await page.wait_for_timeout(1000)
                return True
        except Exception:
            pass
        return False

    async def _click_marked_target(self, page, position=None):
        """Click the element marked with data-ts-click='1' via Playwright locator."""
        loc = page.locator("[data-ts-click='1']").first
        ok = False
        try:
            await loc.scroll_into_view_if_needed(timeout=1500)
            if position:
                await loc.click(position=position, timeout=3000)
            else:
                await loc.click(timeout=3000)
            ok = True
        except Exception:
            ok = await self._safe_click(loc)
        try:
            await page.evaluate("document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));")
        except Exception:
            pass
        return ok

    # ── REAL MOUSE MOVEMENT HELPERS (0..1000 NORMALIZED COORDS) ──────
    async def _norm_to_vp(self, page, nx, ny, clip=None):
        vp = await page.evaluate("() => ({ w: window.innerWidth || 1280, h: window.innerHeight || 720 })")
        nx_c = max(0.0, min(1000.0, float(nx)))
        ny_c = max(0.0, min(1000.0, float(ny)))
        if clip and clip.get("width", 0) > 20 and clip.get("height", 0) > 20:
            raw_x = float(clip["x"]) + (nx_c / 1000.0) * float(clip["width"])
            raw_y = float(clip["y"]) + (ny_c / 1000.0) * float(clip["height"])
        else:
            raw_x = (nx_c / 1000.0) * vp["w"]
            raw_y = (ny_c / 1000.0) * vp["h"]
        x = max(1.0, min(vp["w"] - 2.0, raw_x))
        y = max(1.0, min(vp["h"] - 2.0, raw_y))
        return x, y

    async def _is_forbidden_nav_point(self, page, x, y):
        """Prevent mouse actions from clicking Back / Homework / Submit / Reset / Summary / Logout."""
        try:
            return await page.evaluate("""
            ([x, y]) => {
              const el = document.elementFromPoint(x, y);
              if (!el) return false;
              if (el.closest('#turbosparx-hud')) return true;
              const ctrl = el.closest('a, button, [role="button"]');
              if (!ctrl) return false;
              const txt = (ctrl.innerText || ctrl.getAttribute('aria-label') || '')
                .replace(/[<>\u2039\u203A\u2190\u2192\\s]+/g, ' ').trim().toLowerCase();
              if (
                txt === 'back' || txt.startsWith('back to ') ||
                txt === 'homework' || txt === 'submit' || txt === 'submit answer' ||
                txt === 'summary' || txt === 'view summary' ||
                txt === 'logout' || txt === 'sign out' ||
                txt === 'video support' || txt === 'reset' || txt === 'clear'
              ) {
                return true;
              }
              return false;
            }
            """, [x, y])
        except Exception:
            return False

    async def _mouse_move(self, page, nx, ny, steps=14, clip=None):
        x, y = await self._norm_to_vp(page, nx, ny, clip=clip)
        await page.mouse.move(x, y, steps=steps)
        return x, y

    async def _mouse_click(self, page, nx, ny, clicks=1, clip=None):
        x, y = await self._norm_to_vp(page, nx, ny, clip=clip)
        if await self._is_forbidden_nav_point(page, x, y):
            return x, y
        await page.mouse.move(x, y, steps=12)
        await page.wait_for_timeout(60)
        if clicks >= 2:
            await page.mouse.dblclick(x, y)
        else:
            await page.mouse.click(x, y)
        await page.wait_for_timeout(150)
        return x, y

    async def _mouse_drag(self, page, nx1, ny1, nx2, ny2, clip=None):
        x1, y1 = await self._norm_to_vp(page, nx1, ny1, clip=clip)
        x2, y2 = await self._norm_to_vp(page, nx2, ny2, clip=clip)
        if await self._is_forbidden_nav_point(page, x1, y1):
            return
        dist_total = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5

        before_state = await page.evaluate("""
        ([x1, y1, x2, y2]) => {
          function findDropSlot(el) {
            if (!el) return null;
            const byAttr = el.closest(
              '[class*="slot" i], [class*="drop" i], [class*="blank" i], [class*="gap" i], [class*="target" i], [data-rbd-droppable-id], [data-droppable-id]'
            );
            if (byAttr) return byAttr;
            let cur = el;
            for (let i = 0; i < 4 && cur && cur !== document.body; i++) {
              const s = window.getComputedStyle(cur);
              if (
                s.borderTopStyle === 'dashed' || s.borderBottomStyle === 'dashed' ||
                s.borderLeftStyle === 'dashed' || s.borderRightStyle === 'dashed' ||
                s.borderTopStyle === 'dotted'
              ) {
                return cur;
              }
              cur = cur.parentElement;
            }
            return el;
          }
          document.querySelectorAll('[data-ts-drag-src], [data-ts-drag-dst]').forEach(e => {
            e.removeAttribute('data-ts-drag-src');
            e.removeAttribute('data-ts-drag-dst');
          });

          const srcRaw = document.elementFromPoint(x1, y1);
          let dragEl = srcRaw ? srcRaw.closest('[draggable="true"], [data-rbd-draggable-id], [aria-roledescription="sortable"]') : null;
          if (!dragEl && srcRaw) {
            let cur = srcRaw;
            for (let i = 0; i < 4 && cur && cur !== document.body; i++) {
              const s = window.getComputedStyle(cur);
              if (
                s.cursor === 'grab' || s.cursor === 'grabbing' || s.cursor === 'move' ||
                cur.tagName === 'BUTTON' || cur.getAttribute('role') === 'button' ||
                cur.getAttribute('tabindex') === '0'
              ) {
                dragEl = cur;
                break;
              }
              cur = cur.parentElement;
            }
            if (!dragEl) dragEl = srcRaw;
          }
          if (dragEl) dragEl.setAttribute('data-ts-drag-src', '1');

          const dstRaw = document.elementFromPoint(x2, y2);
          const dstSlot = findDropSlot(dstRaw);
          if (dstSlot) dstSlot.setAttribute('data-ts-drag-dst', '1');

          const sr = dragEl ? dragEl.getBoundingClientRect() : null;
          const submit = Array.from(document.querySelectorAll('button')).find(b => /submit|check answer/i.test(b.innerText || ''));
          return {
            hasSrc: Boolean(dragEl),
            html5Draggable: Boolean(dragEl && (dragEl.getAttribute('draggable') === 'true' || dragEl.closest('[draggable="true"]'))),
            srcTag: dragEl ? dragEl.tagName.toLowerCase() : '',
            srcX: sr ? sr.left : 0,
            srcY: sr ? sr.top : 0,
            srcText: dragEl ? (dragEl.innerText || '').trim() : '',
            dstTag: dstSlot ? dstSlot.tagName.toLowerCase() : '',
            dstText: dstSlot ? (dstSlot.innerText || '').trim() : '',
            dstHtmlLen: dstSlot ? (dstSlot.innerHTML || '').length : 0,
            dstChildCount: dstSlot ? dstSlot.childElementCount : 0,
            submitDisabled: submit ? Boolean(submit.disabled || submit.getAttribute('aria-disabled') === 'true' || submit.hasAttribute('disabled')) : null
          };
        }
        """, [x1, y1, x2, y2])

        # Smooth real mouse movement: hover -> down -> nudge past activation threshold -> glide -> hold -> up
        await page.mouse.move(x1, y1, steps=15)
        await page.wait_for_timeout(70)
        await page.mouse.down()
        await page.wait_for_timeout(80)

        if dist_total >= 12:
            nudge_dist = min(14.0, dist_total * 0.25)
            nx_nudge = x1 + ((x2 - x1) / dist_total) * nudge_dist
            ny_nudge = y1 + ((y2 - y1) / dist_total) * nudge_dist
            await page.mouse.move(nx_nudge, ny_nudge, steps=5)
            await page.wait_for_timeout(55)

        steps_main = max(20, min(48, int(dist_total / 10)))
        await page.mouse.move(x2, y2, steps=steps_main)
        await page.mouse.move(x2, y2)
        await page.wait_for_timeout(120)
        await page.mouse.up()
        await page.wait_for_timeout(240)

        changed = await page.evaluate("""
        ([prev, x2, y2]) => {
          const src = document.querySelector('[data-ts-drag-src="1"]');
          const dst = document.querySelector('[data-ts-drag-dst="1"]') || document.elementFromPoint(x2, y2);
          const submit = Array.from(document.querySelectorAll('button')).find(b => /submit|check answer/i.test(b.innerText || ''));
          const submitDisabledNow = submit ? Boolean(submit.disabled || submit.getAttribute('aria-disabled') === 'true' || submit.hasAttribute('disabled')) : null;
          if (submitDisabledNow !== prev.submitDisabled) return true;

          if (!src || !src.isConnected) return true;
          const sr = src.getBoundingClientRect();
          if (sr.width === 0 || sr.height === 0) return true;
          if (Math.hypot(sr.left - prev.srcX, sr.top - prev.srcY) > 6) return true;
          if ((src.innerText || '').trim() !== prev.srcText) return true;

          if (dst) {
            if ((dst.innerText || '').trim() !== prev.dstText) return true;
            if (dst.childElementCount !== prev.dstChildCount) return true;
            if (Math.abs((dst.innerHTML || '').length - prev.dstHtmlLen) > 4) return true;
          }
          return false;
        }
        """, [before_state, x2, y2])

        # Fallback 1: HTML5 DragEvent sequence if draggable="true" was intercepted by native OS drag
        if not changed and before_state and before_state.get("html5Draggable"):
            try:
                await page.evaluate("""
                ([x1, y1, x2, y2]) => {
                  const rawSrc = document.querySelector('[data-ts-drag-src="1"]');
                  const src = rawSrc ? (rawSrc.closest('[draggable="true"]') || rawSrc) : null;
                  const tgt = document.querySelector('[data-ts-drag-dst="1"]') || document.elementFromPoint(x2, y2) || document.body;
                  if (!src) return;
                  const dt = new DataTransfer();
                  const optsSrc = { bubbles: true, cancelable: true, clientX: x1, clientY: y1, dataTransfer: dt };
                  const optsDst = { bubbles: true, cancelable: true, clientX: x2, clientY: y2, dataTransfer: dt };
                  src.dispatchEvent(new DragEvent('dragstart', optsSrc));
                  tgt.dispatchEvent(new DragEvent('dragenter', optsDst));
                  tgt.dispatchEvent(new DragEvent('dragover',  optsDst));
                  tgt.dispatchEvent(new DragEvent('drop',      optsDst));
                  src.dispatchEvent(new DragEvent('dragend',   optsDst));
                }
                """, [x1, y1, x2, y2])
                await page.wait_for_timeout(240)
                changed = await page.evaluate("""
                ([prev, x2, y2]) => {
                  const src = document.querySelector('[data-ts-drag-src="1"]');
                  const dst = document.querySelector('[data-ts-drag-dst="1"]') || document.elementFromPoint(x2, y2);
                  const submit = Array.from(document.querySelectorAll('button')).find(b => /submit|check answer/i.test(b.innerText || ''));
                  const submitDisabledNow = submit ? Boolean(submit.disabled || submit.getAttribute('aria-disabled') === 'true' || submit.hasAttribute('disabled')) : null;
                  if (submitDisabledNow !== prev.submitDisabled) return true;
                  if (!src || !src.isConnected) return true;
                  const sr = src.getBoundingClientRect();
                  if (sr.width === 0 || Math.hypot(sr.left - prev.srcX, sr.top - prev.srcY) > 6) return true;
                  if (dst && ((dst.innerText || '').trim() !== prev.dstText || dst.childElementCount !== prev.dstChildCount)) return true;
                  return false;
                }
                """, [before_state, x2, y2])
            except Exception:
                pass

        # Fallback 2: Click-card -> Click-slot for tap-to-place interactive widgets (never on canvas/svg)
        if not changed and before_state and before_state.get("srcTag") not in ("canvas", "svg") and before_state.get("dstTag") not in ("canvas", "svg"):
            try:
                await page.mouse.click(x1, y1)
                await page.wait_for_timeout(160)
                placed_on_first_click = await page.evaluate("""
                ([prev, x2, y2]) => {
                  const dst = document.querySelector('[data-ts-drag-dst="1"]') || document.elementFromPoint(x2, y2);
                  const submit = Array.from(document.querySelectorAll('button')).find(b => /submit|check answer/i.test(b.innerText || ''));
                  const submitDisabledNow = submit ? Boolean(submit.disabled || submit.getAttribute('aria-disabled') === 'true' || submit.hasAttribute('disabled')) : null;
                  if (submitDisabledNow !== prev.submitDisabled) return true;
                  if (dst && ((dst.innerText || '').trim() !== prev.dstText || dst.childElementCount !== prev.dstChildCount)) return true;
                  return false;
                }
                """, [before_state, x2, y2])
                if not placed_on_first_click and not await self._is_forbidden_nav_point(page, x2, y2):
                    await page.mouse.move(x2, y2, steps=10)
                    await page.mouse.click(x2, y2)
                    await page.wait_for_timeout(200)
            except Exception:
                pass

        try:
            await page.evaluate("""
            document.querySelectorAll('[data-ts-drag-src], [data-ts-drag-dst]').forEach(e => {
              e.removeAttribute('data-ts-drag-src');
              e.removeAttribute('data-ts-drag-dst');
            });
            """)
        except Exception:
            pass

    async def _dismiss_video_support(self, page):
        """Close Sparx's 'Video Support' popup cleanly if open."""
        try:
            body_low = (await page.inner_text("body")).lower()
            if "this support video may help" not in body_low:
                return False

            await self._update_hud(page, "Closing Video Support popup...")
            marked = await page.evaluate("""
            (() => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
              const els = Array.from(document.querySelectorAll('a, button, [role="button"], span, div, p'));
              const matches = [];
              for (const el of els) {
                if (el.closest('#turbosparx-hud') || !isVis(el)) continue;
                const t = (el.innerText || '').trim().toLowerCase();
                if (t === 'close') {
                  const r = el.getBoundingClientRect();
                  matches.push({ el, area: r.width * r.height });
                }
              }
              if (matches.length === 0) return false;
              matches.sort((a, b) => a.area - b.area);
              matches[0].el.setAttribute('data-ts-click', '1');
              return true;
            })();
            """)

            if marked:
                await self._click_marked_target(page)
                await page.wait_for_timeout(500)
                if "this support video may help" in (await page.inner_text("body")).lower():
                    await page.keyboard.press("Escape")
                    await page.wait_for_timeout(400)
            else:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(400)
            return True
        except Exception:
            return False

    async def _handle_cookies(self, page, wait_ms=0):
        """Dismiss Cookiebot / OneTrust / consent banners across main page and iframes."""
        if wait_ms > 0:
            try:
                await page.locator(
                    "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll, "
                    "#CybotCookiebotDialogBodyButtonAccept, "
                    "#onetrust-accept-btn-handler, "
                    "button:has-text('Allow all'), "
                    "button:has-text('Accept all')"
                ).first.wait_for(state="visible", timeout=wait_ms)
            except Exception:
                pass

        cookie_selectors = [
            "#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",
            "#CybotCookiebotDialogBodyButtonAccept",
            "#onetrust-accept-btn-handler",
            "button:has-text('Allow all cookies')",
            "button:has-text('Accept all cookies')",
            "button:has-text('Allow all')",
            "button:has-text('Accept all')",
            "a:has-text('Allow all')",
            "a:has-text('Accept all')",
            "[role='dialog'] button:has-text('Accept')",
            "[role='dialog'] button:has-text('Allow')",
        ]

        for frame in [page] + list(page.frames):
            for sel in cookie_selectors:
                try:
                    loc = frame.locator(sel).first
                    if await loc.is_visible(timeout=150):
                        await self._safe_click(loc)
                        await self._update_hud(page, "Accepted cookies banner.")
                        await page.wait_for_timeout(500)
                        return True
                except Exception:
                    pass

        for frame in [page] + list(page.frames):
            try:
                clicked = await frame.evaluate("""
                (() => {
                  function isVis(el) {
                    if (!el) return false;
                    const s = window.getComputedStyle(el);
                    if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                    const r = el.getBoundingClientRect();
                    return r.width > 0 && r.height > 0;
                  }
                  const ids = [
                    'CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
                    'CybotCookiebotDialogBodyButtonAccept',
                    'onetrust-accept-btn-handler'
                  ];
                  for (const id of ids) {
                    const el = document.getElementById(id);
                    if (el && isVis(el)) { el.click(); return true; }
                  }
                  const btns = Array.from(document.querySelectorAll('button, a, [role="button"]'));
                  for (const b of btns) {
                    if (b.closest('#turbosparx-hud') || !isVis(b)) continue;
                    const t = (b.innerText || b.textContent || '').replace(/\\s+/g, ' ').trim().toUpperCase();
                    if (
                      t === 'ALLOW ALL' ||
                      t === 'ACCEPT ALL' ||
                      t === 'ALLOW ALL COOKIES' ||
                      t === 'ACCEPT ALL COOKIES' ||
                      t === 'ACCEPT & CONTINUE'
                    ) {
                      b.click();
                      return true;
                    }
                  }
                  if (window.Cookiebot && typeof window.Cookiebot.submitCustomConsent === 'function') {
                    window.Cookiebot.submitCustomConsent(true, true, true);
                    return true;
                  }
                  return false;
                })();
                """)
                if clicked:
                    await self._update_hud(page, "Accepted cookies banner.")
                    await page.wait_for_timeout(500)
                    return True
            except Exception:
                pass
        return False

    async def _select_school(self, page):
        if not self.cfg["school"]:
            return

        school_name = self.cfg["school"].strip()
        await self._update_hud(page, f"Entering school: '{school_name}'...")
        await page.wait_for_timeout(800)
        await self._handle_cookies(page)

        school_input = None
        for sel in [
            "input[placeholder*='school' i]:visible",
            "input[aria-label*='school' i]:visible",
            "input[name*='school' i]:visible",
            "input[type='search']:visible",
            "input[type='text']:visible",
        ]:
            loc = page.locator(sel).first
            try:
                if await loc.is_visible(timeout=800):
                    school_input = loc
                    break
            except Exception:
                pass

        if not school_input:
            return

        await self._safe_click(school_input)
        await school_input.fill("")
        await school_input.press_sequentially(school_name, delay=35)

        options = page.locator(
            "[role='listbox'] [role='option']:visible, "
            "[role='option']:visible, "
            "[class*='MenuList'] > div:visible, "
            "ul[role='listbox'] li:visible"
        )
        try:
            await options.first.wait_for(state="visible", timeout=5000)
            count = await options.count()
            target_opt = options.first
            for i in range(min(count, 10)):
                txt = (await options.nth(i).inner_text()).strip().lower()
                if school_name.lower() in txt:
                    target_opt = options.nth(i)
                    break
            await self._safe_click(target_opt)
            await self._update_hud(page, "Selected school.")
        except Exception:
            await page.keyboard.press("Enter")

        await page.wait_for_timeout(700)

        continue_btn = page.locator(
            "button:has-text('Continue'):visible, "
            "button:has-text('Confirm'):visible, "
            "button:has-text('Next'):visible, "
            "button[type='submit']:visible"
        ).first
        try:
            if await continue_btn.is_visible(timeout=1200):
                await self._safe_click(continue_btn)
                await page.wait_for_timeout(1500)
        except Exception:
            pass

    async def _fill_and_verify(self, locator, value):
        """Fill an input reliably for React forms and verify the value stuck."""
        await self._safe_click(locator)
        await locator.fill("")
        await locator.press_sequentially(value, delay=25)
        try:
            if await locator.input_value() != value:
                await locator.fill(value)
        except Exception:
            pass

    async def _login(self, page):
        await self._update_hud(page, "Opening Sparx Maths...")
        await page.goto(SPARX_URL, wait_until="domcontentloaded", timeout=35000)
        await page.wait_for_timeout(1200)
        await self._handle_cookies(page, wait_ms=2500)

        body_now = (await page.inner_text("body")).lower()
        if "homework due" in body_now or "compulsory" in body_now:
            await self._update_hud(page, "Already logged in.")
            return

        login_btn = page.locator("a, button").filter(has_text=re.compile(r"^\s*log\s*in\s*$", re.I)).first
        try:
            if await login_btn.is_visible(timeout=1500):
                await self._safe_click(login_btn)
                await page.wait_for_timeout(1500)
        except Exception:
            pass

        await self._handle_cookies(page, wait_ms=1000)
        await self._select_school(page)
        await self._handle_cookies(page)

        user_input = page.locator(
            "input[placeholder*='sparxuser' i]:visible, "
            "input[name*='user' i]:visible, "
            "input[autocomplete='username']:visible, "
            "input[type='text']:visible"
        ).first
        pass_input = page.locator("input[type='password']:visible").first

        try:
            await user_input.wait_for(state="visible", timeout=5000)
        except Exception:
            pass

        if self.cfg["username"]:
            await self._update_hud(page, "Entering username...")
            try:
                if await user_input.is_visible(timeout=2000):
                    await self._fill_and_verify(user_input, self.cfg["username"])
            except Exception:
                pass

        if self.cfg["password"]:
            await self._update_hud(page, "Entering password...")
            try:
                if await pass_input.is_visible(timeout=3000):
                    await self._fill_and_verify(pass_input, self.cfg["password"])
            except Exception:
                pass

        await self._handle_cookies(page)
        await page.wait_for_timeout(300)

        if self.cfg["username"] and self.cfg["password"]:
            exact_login_btn = page.locator("button:visible").filter(
                has_text=re.compile(r"^\s*log\s*in\s*$", re.I)
            ).first
            try:
                if await exact_login_btn.is_visible(timeout=2000) and await exact_login_btn.is_enabled():
                    await self._update_hud(page, "Signing in with Sparx login...")
                    await self._safe_click(exact_login_btn)
                    await page.wait_for_timeout(3000)
                else:
                    await self._update_hud(page, "Waiting for login details / manual sign-in...")
            except Exception:
                pass

    async def _ensure_latest_homework_expanded(self, page):
        """
        Strictly select ONLY the topmost (latest) homework dropdown on the page.
        Tracks its vertical bounds (chosenTop, nextSectionTop) while ensuring inner
        elements of the chosen header never create a false boundary.
        Returns: 'open' | 'done' | 'none'
        """
        await self._handle_cookies(page)
        try:
            info = await page.evaluate("""
            (lockedKey) => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }

              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
              const candidates = Array.from(document.querySelectorAll('button, [role="button"], [aria-expanded], div, section, header'));
              const hwkHeaders = [];
              const otherSectionEls = [];

              for (const el of candidates) {
                if (el.closest('#turbosparx-hud') || !isVis(el)) continue;
                const t = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                const lower = t.toLowerCase();
                if (!t || t.length > 260) continue;
                if (/^task\\s+\\d+/.test(lower)) continue;

                const r = el.getBoundingClientRect();
                if (r.height > 130 || r.width < 180) continue;

                const isExtraSection = (
                  lower.includes('xp boost') ||
                  lower.includes('target') ||
                  lower.includes('older homework')
                );
                const isMainHwk = (lower.includes('homework') || lower.includes('compulsory')) &&
                                  (lower.includes('due') || /\\d+\\s*%/.test(t) || lower.includes('completed'));

                if (!isMainHwk && !isExtraSection) continue;

                if (isExtraSection) {
                  otherSectionEls.push({ el, top: r.top });
                  continue;
                }

                const isDone = lower.includes('completed') || /\\b100\\s*%/.test(lower);
                const m = t.match(/(\\d+)\\s*%/);
                const pct = isDone ? 100 : (m ? parseInt(m[1], 10) : 0);
                const key = lower.replace(/\\d+\\s*%/g, '').replace(/bookwork/g, '').trim().slice(0, 60);

                hwkHeaders.push({
                  el,
                  top: r.top,
                  bottom: r.bottom,
                  len: t.length,
                  pct,
                  isDone,
                  key,
                  isClickable: el.matches('button, [role="button"], [aria-expanded]'),
                  expanded: el.getAttribute('aria-expanded'),
                  text: t
                });
              }

              if (hwkHeaders.length === 0) return { status: 'none' };

              hwkHeaders.sort((a, b) => a.top - b.top || (b.isClickable - a.isClickable) || a.len - b.len);
              const groups = [];
              for (const h of hwkHeaders) {
                const last = groups[groups.length - 1];
                if (!last || Math.abs(h.top - last.top) > 55) {
                  groups.push(h);
                } else if (h.isClickable && !last.isClickable) {
                  groups[groups.length - 1] = h;
                }
              }

              let chosen = lockedKey ? groups.find(g => g.key === lockedKey) : null;
              if (!chosen) chosen = groups[0];

              let nextBoundary = 999999;
              for (const g of groups) {
                if (g === chosen) continue;
                if (chosen.el.contains(g.el) || g.el.contains(chosen.el)) continue;
                if (g.top > chosen.bottom + 20 && g.top < nextBoundary) {
                  nextBoundary = g.top;
                }
              }
              for (const s of otherSectionEls) {
                if (chosen.el.contains(s.el) || s.el.contains(chosen.el)) continue;
                if (s.top > chosen.bottom + 20 && s.top < nextBoundary) {
                  nextBoundary = s.top;
                }
              }

              if (chosen.isDone || chosen.pct >= 100) {
                return { status: 'done', text: chosen.text.slice(0, 50), pct: 100, key: chosen.key, top: chosen.top, nextTop: nextBoundary };
              }

              const visibleTasks = Array.from(document.querySelectorAll('button, a, [role="button"], div, span')).filter(el => {
                if (el.closest('#turbosparx-hud') || !isVis(el)) return false;
                if (chosen.el.contains(el) || el.contains(chosen.el)) return false;
                const r = el.getBoundingClientRect();
                if (r.top <= chosen.top + 15 || r.top >= nextBoundary - 5) return false;
                const txt = (el.innerText || '').replace(/[✓✔>\\u203A\\u2192\\s]+/g, ' ').trim().toLowerCase();
                if (!txt || txt.length > 90) return false;
                return /^task\\s+\\d+/.test(txt) || txt === 'continue' || txt === 'start' || txt === 'practice' || txt.includes('times tables') || txt.includes('flashcards');
              });

              if (visibleTasks.length > 0 || chosen.expanded === 'true') {
                return { status: 'already_open', text: chosen.text.slice(0, 50), pct: chosen.pct, key: chosen.key, top: chosen.top, nextTop: nextBoundary };
              }

              chosen.el.setAttribute('data-ts-click', '1');
              return {
                status: 'click',
                text: chosen.text.slice(0, 50),
                pct: chosen.pct,
                key: chosen.key,
                top: chosen.top,
                nextTop: nextBoundary
              };
            }
            """, self.target_hwk_key)

            if not info or info.get("status") == "none":
                return "none"

            if info.get("key"):
                self.target_hwk_key = info["key"]
                self.current_hwk_key = info["key"]

            if "top" in info and "nextTop" in info:
                self.target_hwk_bounds = (float(info["top"]), float(info["nextTop"]))

            if info.get("status") == "done":
                return "done"

            if info.get("status") == "click":
                await self._update_hud(page, f"Opening latest homework ({info.get('pct', 0)}%): {info.get('text', '')}...")
                loc = page.locator("[data-ts-click='1']").first
                try:
                    box = await loc.bounding_box()
                    if box:
                        await loc.click(position={"x": min(28, box["width"] * 0.2), "y": box["height"] / 2}, timeout=3000)
                    else:
                        await self._safe_click(loc)
                except Exception:
                    await self._safe_click(loc)
                await page.wait_for_timeout(1100)

                vis_count = await page.locator(
                    "button:has-text('Continue'):visible, button:has-text('Start'):visible, "
                    "a:has-text('Continue'):visible, a:has-text('Start'):visible, "
                    "button:has-text('Task'):visible, a:has-text('Task'):visible"
                ).count()
                if vis_count == 0:
                    await self._safe_click(loc)
                    await page.wait_for_timeout(1100)

                try:
                    await page.evaluate("document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));")
                except Exception:
                    pass
                return "open"

            return "open"
        except Exception:
            return "none"

    async def _open_next_task_in_order(self, page):
        """
        Click the next unfinished item inside ONLY the latest homework dropdown,
        strictly in top-to-bottom order (Task 1 -> Task 2 -> Task 3 -> ... -> Flashcards/TT inside dropdown).
        """
        await self._handle_cookies(page)
        try:
            body_now = (await page.inner_text("body")).lower()
            on_hwk_list = ("/student/homework" in page.url.lower()) or ("homework due" in body_now)
            if on_hwk_list and self.target_hwk_bounds:
                min_top = self.target_hwk_bounds[0] + 10
                max_top = self.target_hwk_bounds[1] - 4
            else:
                min_top, max_top = -1, 999999

            # Do not age out unfinished tasks after an arbitrary visit count.
            # A difficult question may require several complete solver passes.
            exhausted_tasks = list(self.skipped_tasks)

            picked = await page.evaluate("""
            ([minTop, maxTop, hwkKey, skippedTasks]) => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              const norm = s => (s || '').replace(/[>\\u203A\\u2192\\u2713\\u2714\\s]+/g, ' ').trim();
              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));

              const els = Array.from(document.querySelectorAll('button, a, [role="button"]'));
              const candidates = [];

              for (const el of els) {
                if (el.closest('#turbosparx-hud') || !isVis(el)) continue;
                const rect = el.getBoundingClientRect();
                if (rect.top <= minTop || rect.top >= maxTop) continue;
                if (rect.height > 125) continue;

                const btnText = norm(el.innerText).toLowerCase();
                if (!btnText) continue;

                const validBtn = (
                  ['continue', 'start', 'practice', 'start practice', 'resume', 'begin', 'play'].includes(btnText) ||
                  /\\btask\\s*\\d+\\b/.test(btnText) ||
                  btnText.includes('flashcards') ||
                  btnText.includes('times tables')
                );
                if (!validBtn) continue;

                let rowText = norm(el.innerText);
                let cur = el.parentElement;
                for (let j = 0; j < 5 && cur; j++) {
                  const r = cur.getBoundingClientRect();
                  if (r.height > 130) break;
                  const ct = norm(cur.innerText);
                  const matches = ct.toLowerCase().match(/\\btask\\s+\\d+\\b/g);
                  if (matches && matches.length > 1) break;
                  if (ct.length > 200) break;
                  rowText = ct;
                  cur = cur.parentElement;
                }

                const lowerRow = rowText.toLowerCase();
                if ((lowerRow.includes('homework due') || lowerRow.includes('compulsory')) && !/\\btask\\s*\\d+\\b/.test(lowerRow)) {
                  continue;
                }

                const mPct = lowerRow.match(/(\\d+)\\s*%/);
                const pct = mPct ? parseInt(mPct[1], 10) : 0;
                const isDoneBtn = /^(completed?|done|finished|review)$/.test(btnText.trim());
                const isDoneRow = (
                  pct >= 100 ||
                  /\\bcompleted\\b/.test(lowerRow) ||
                  (!mPct && /\\bcomplete\\b/.test(lowerRow) && !/\\b(start|continue|practice|resume)\\b/.test(lowerRow))
                );
                if (isDoneBtn || isDoneRow) continue;

                const mTask = lowerRow.match(/\\btask\\s*(\\d+)\\b/);
                const taskNum = mTask ? parseInt(mTask[1], 10) : 9999;
                const taskId = taskNum !== 9999
                  ? `${hwkKey}::task_${taskNum}`
                  : `${hwkKey}::${lowerRow.replace(/\\d+\\s*%/g, '').trim().slice(0, 30)}`;

                if (skippedTasks.includes(taskId)) continue;

                candidates.push({
                  el,
                  taskId,
                  pct,
                  taskNum,
                  top: rect.top,
                  label: (rowText || btnText).slice(0, 45)
                });
              }

              if (candidates.length === 0) return null;

              candidates.sort((a, b) => (a.taskNum - b.taskNum) || (a.top - b.top));
              const best = candidates[0];
              best.el.setAttribute('data-ts-click', '1');
              return { taskId: best.taskId, pct: best.pct, label: best.label };
            }
            """, [min_top, max_top, self.current_hwk_key, exhausted_tasks])

            if not picked:
                return False

            tid = picked["taskId"]
            self.current_task_key = tid
            self.task_visits[tid] = self.task_visits.get(tid, 0) + 1
            await self._update_hud(page, f"Opening ({picked['pct']}%): {picked['label']}...")
            await self._click_marked_target(page)
            await page.wait_for_timeout(1500)
            await self._dismiss_video_support(page)
            return True
        except Exception:
            return False

    async def _exit_task_to_list(self, page):
        """Safely leave the current task when only permanently skipped questions remain."""
        if self.current_task_key:
            self.skipped_tasks.add(self.current_task_key)
        try:
            body_txt = await page.inner_text("body")
            m = re.search(r"\bTask\s+(\d+)\b", body_txt, re.I)
            if m:
                self.skipped_tasks.add(f"{self.current_hwk_key}::task_{int(m.group(1))}")
        except Exception:
            pass
        if self.current_code and re.match(r"^\d+[A-Z]$", self.current_code):
            t_num = re.match(r"^(\d+)[A-Z]$", self.current_code).group(1)
            self.skipped_tasks.add(f"{self.current_hwk_key}::task_{t_num}")

        for sel in [
            "button:has-text('Back to task list'):visible",
            "a:has-text('Back to task list'):visible",
            "button:has-text('Back to tasks'):visible",
            "a:has-text('Back to tasks'):visible",
            "button:has-text('Back to homework'):visible",
            "a:has-text('Back to homework'):visible",
            "a:has-text('My Homework'):visible",
            "button:has-text('My Homework'):visible",
            "a:has-text('Homework'):visible",
            "button:has-text('Homework'):visible",
        ]:
            loc = page.locator(sel).first
            try:
                if await loc.is_visible(timeout=300):
                    await self._update_hud(page, "Leaving task (unsolved questions skipped)...")
                    await self._safe_click(loc)
                    await page.wait_for_timeout(1400)
                    return True
            except Exception:
                pass

        await self._update_hud(page, "Returning to homework list...")
        await page.goto("https://maths.sparx-learning.com/student/homework?pkg_type=homework", wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1400)
        return True

    async def _get_top_pills(self, page):
        """Inspect all top question pills and accurately separate green/completed vs wrong/pending."""
        try:
            return await page.evaluate("""
            (() => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              function parseRgb(str) {
                const m = (str || '').match(/rgba?\\(\\s*(\\d+)\\s*,\\s*(\\d+)\\s*,\\s*(\\d+)(?:\\s*,\\s*([\\d.]+))?\\s*\\)/i);
                if (!m) return null;
                const a = m[4] !== undefined ? parseFloat(m[4]) : 1;
                if (a < 0.2) return null;
                const r = parseInt(m[1], 10), g = parseInt(m[2], 10), b = parseInt(m[3], 10);
                return { r, g, b, lum: 0.299 * r + 0.587 * g + 0.114 * b };
              }
              function hasGreenSvgIcon(el) {
                const svgs = el.querySelectorAll('svg');
                for (const svg of svgs) {
                  const cs = window.getComputedStyle(svg);
                  const col = parseRgb(cs.color) || parseRgb(cs.fill) || parseRgb(cs.stroke);
                  if (col && col.g > col.r + 15 && col.g >= col.b) return true;
                  for (const child of svg.querySelectorAll('path, circle, polyline, polygon, rect')) {
                    const ccs = window.getComputedStyle(child);
                    const fc = parseRgb(ccs.fill) || parseRgb(ccs.stroke);
                    if (fc && fc.g > fc.r + 15 && fc.g >= fc.b) return true;
                  }
                }
                return false;
              }
              const list = [];
              const seen = new Set();
              const els = Array.from(document.querySelectorAll('a, button, [role="button"], [role="tab"]'));
              for (const p of els) {
                if (p.closest('#turbosparx-hud') || !isVis(p)) continue;
                const r = p.getBoundingClientRect();
                if (r.top > 180) continue;
                const raw = (p.innerText || '').replace(/\\s+/g, ' ').trim();
                const code = raw.replace(/[✓✔✕✖×]/g, '').trim().toUpperCase();
                if (!/^[0-9]+[A-Z]$/.test(code) || seen.has(code)) continue;
                seen.add(code);

                const cs = window.getComputedStyle(p);
                const bg = parseRgb(cs.backgroundColor);
                const bc = parseRgb(cs.borderColor);
                const clsLow = (p.className || '').toLowerCase();
                const ariaLow = (p.getAttribute('aria-label') || '').toLowerCase();

                const isGreenBg = Boolean(bg && bg.g > bg.r + 15 && bg.g >= bg.b);
                const isWrongBg = Boolean(
                  (bg && bg.r > bg.g + 15 && bg.r >= bg.b) ||
                  (bc && bc.r > bc.g + 20 && bc.r >= bc.b) ||
                  clsLow.includes('wrong') || clsLow.includes('incorrect') || clsLow.includes('error') ||
                  ariaLow.includes('incorrect') || ariaLow.includes('wrong')
                );
                const isGreenDone = !isWrongBg && (
                  isGreenBg ||
                  raw.includes('✓') ||
                  raw.includes('✔') ||
                  (ariaLow.includes('correct') && !ariaLow.includes('incorrect')) ||
                  (clsLow.includes('correct') && !clsLow.includes('incorrect')) ||
                  hasGreenSvgIcon(p)
                );

                const borderThickness = parseFloat(cs.borderBottomWidth || cs.borderTopWidth || '0');
                const isActive = (
                  p.getAttribute('aria-current') === 'true' ||
                  p.getAttribute('aria-current') === 'page' ||
                  p.getAttribute('aria-selected') === 'true' ||
                  p.getAttribute('aria-pressed') === 'true' ||
                  clsLow.includes('active') ||
                  clsLow.includes('selected') ||
                  clsLow.includes('current') ||
                  Boolean(bg && bg.lum < 135 && !isWrongBg && !isGreenBg) ||
                  Boolean(borderThickness >= 2 && bc && bc.lum < 140 && !isGreenDone && !isWrongBg)
                );

                list.push({ code, isGreenDone, isWrongBg, isActive });
              }
              return list;
            })();
            """)
        except Exception:
            return []

    async def _click_pill_by_code(self, page, target_code):
        """Click the exact top question pill for target_code using Playwright locator."""
        marked = await page.evaluate("""
        (target) => {
          function isVis(el) {
            if (!el) return false;
            const s = window.getComputedStyle(el);
            if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
            const r = el.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
          }
          document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
          const els = Array.from(document.querySelectorAll('a, button, [role="button"], [role="tab"]'));
          for (const p of els) {
            if (p.closest('#turbosparx-hud') || !isVis(p)) continue;
            if (p.getBoundingClientRect().top > 180) continue;
            const raw = (p.innerText || '').replace(/\\s+/g, ' ').trim();
            const code = raw.replace(/[✓✔✕✖×]/g, '').trim().toUpperCase();
            if (code === target) {
              p.setAttribute('data-ts-click', '1');
              return true;
            }
          }
          return false;
        }
        """, target_code)
        if marked:
            return await self._click_marked_target(page)
        return False

    async def _advance_or_retry_pills(self, page):
        """
        Navigate pills in order:
          1. Clear green/completed pills from failed/skipped sets.
          2. Open first non-green unanswered pill in order.
          3. Retry failed pills once with highest free model.
          4. Exit task if all remaining non-green pills are permanently skipped.
          5. Open Summary when all pills are completed.
        """
        try:
            pills = await self._get_top_pills(page)
            if not pills:
                return False

            for p in pills:
                if p["isGreenDone"]:
                    self.failed_first_pass.discard(p["code"])
                    self.permanently_skipped.discard(p["code"])

            for p in pills:
                c = p["code"]
                if not p["isGreenDone"] and not p["isActive"] and c not in self.failed_first_pass and c not in self.permanently_skipped:
                    self.current_code = c
                    await self._update_hud(page, f"Opening question {c}...")
                    if await self._click_pill_by_code(page, c):
                        await page.wait_for_timeout(1200)
                        await self._dismiss_video_support(page)
                        return True

            for p in pills:
                c = p["code"]
                if not p["isGreenDone"] and c in self.failed_first_pass and c not in self.permanently_skipped:
                    if p["isActive"]:
                        return False
                    self.current_code = c
                    await self._update_hud(page, f"Retrying {c} with highest free model...")
                    if await self._click_pill_by_code(page, c):
                        await page.wait_for_timeout(1200)
                        await self._dismiss_video_support(page)
                        return True

            task_codes = {p["code"] for p in pills}
            if task_codes & self.permanently_skipped:
                await self._exit_task_to_list(page)
                return True

            if all(p["isGreenDone"] for p in pills):
                summary_btn = page.locator("button:visible, a:visible, [role='button']:visible, [role='tab']:visible").filter(
                    has_text=re.compile(r"^\s*(?:view\s+)?summary\s*$", re.I)
                ).last
                if await summary_btn.is_visible(timeout=300):
                    await self._update_hud(page, "Task complete -> opening Summary...")
                    await self._safe_click(summary_btn)
                    await page.wait_for_timeout(1200)
                    return True
        except Exception:
            pass
        return False

    async def _detect_current_code(self, page):
        try:
            pills = await self._get_top_pills(page)
            for p in pills:
                if p["isActive"]:
                    self.current_code = p["code"]
                    return p["code"]

            m_item = re.search(r"/item/(\d+)", page.url)
            if m_item and pills:
                idx = int(m_item.group(1)) - 1
                if 0 <= idx < len(pills):
                    self.current_code = pills[idx]["code"]
                    return self.current_code

            code = await page.evaluate("""
            (() => {
              const m = (document.body.innerText || '').match(/Bookwork(?:\\s+code)?\\s*[:\\-]?\\s*([0-9]+[A-Z])/i);
              return m ? m[1].toUpperCase() : '';
            })();
            """)
            if code:
                self.current_code = code
                return code
        except Exception:
            pass
        return self.current_code or "--"

    async def _extract_visible_question_text(self, page):
        """Read the live Sparx question UI, retaining maths, choices and input context.

        The screenshot remains authoritative for diagrams and visual layout. This
        DOM snapshot adds semantic text (MathML/KaTeX, labels, options, tables,
        image descriptions, feedback and input order) so the model does not have
        to infer everything from pixels alone. It runs as one page.evaluate call.
        """
        try:
            data = await page.evaluate(r"""
            () => {
              const visible = el => {
                if (!el) return false;
                const st = getComputedStyle(el);
                const r = el.getBoundingClientRect();
                return st.display !== 'none' && st.visibility !== 'hidden' &&
                       Number(st.opacity || 1) > 0 && r.width > 0 && r.height > 0 &&
                       r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth;
              };
              const excluded = el => Boolean(el && el.closest('#turbosparx-hud,script,style,noscript,[aria-hidden="true"]'));
              const navSel = 'header,nav,[role="navigation"]';
              const norm = s => String(s || '').replace(/\u00a0/g, ' ').replace(/\u200b/g, '').replace(/[\t ]+/g, ' ').replace(/\n[ \t]+/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
              const squash = s => norm(s).toLowerCase().replace(/\s+/g, '');
              // Build readable text from a detached clone. The clone is briefly
              // attached off-screen so innerText yields real block breaks (tables,
              // option cards, paragraphs) instead of one run-together string.
              const renderReadable = (source, dropNavButtons) => {
                if (!source) return '';
                const host = document.createElement('div');
                host.setAttribute('aria-hidden', 'true');
                host.style.cssText = 'position:fixed;left:-100000px;top:0;width:1000px;opacity:0;pointer-events:none;';
                const clone = source.cloneNode(true);
                clone.querySelectorAll('script,style,noscript,#turbosparx-hud,[aria-hidden="true"]').forEach(e => e.remove());
                // Prefer exact TeX from KaTeX/MathML annotations; otherwise flatten
                // simple HTML fractions/stacks and keep sup/sub as ^ and _.
                clone.querySelectorAll('.katex,math').forEach(m => {
                  const tex = m.querySelector('annotation[encoding*="tex" i]');
                  const raw = tex ? norm(tex.textContent) : '';
                  if (raw) {
                    m.replaceWith(document.createTextNode(' ' + raw + ' '));
                    return;
                  }
                  const frac = m.querySelector('.mfrac');
                  if (frac) {
                    const parts = (frac.textContent || '').split(/\\s+/).map(x => x.trim()).filter(Boolean);
                    if (parts.length >= 2) frac.replaceWith(document.createTextNode('(' + parts[0] + ')/(' + parts[parts.length - 1] + ')'));
                  }
                });
                clone.querySelectorAll('.katex-mathml,annotation').forEach(e => e.remove());
                clone.querySelectorAll('sup,sub').forEach(n => {
                  const tag = n.tagName.toLowerCase();
                  const t = (n.textContent || '').trim();
                  if (!t) { n.remove(); return; }
                  const safe = t.length > 1 ? '(' + t + ')' : t;
                  n.replaceWith(document.createTextNode(tag === 'sup' ? '^' + safe : '_' + safe));
                });
                if (dropNavButtons) {
                  clone.querySelectorAll('header,nav,[role="navigation"],button,[role="button"]').forEach(b => {
                    if (b.matches('header,nav,[role="navigation"]')) { b.remove(); return; }
                    const t = norm(b.innerText || b.getAttribute('aria-label') || b.getAttribute('title'));
                    if (!t || navText.test(t)) b.remove();
                  });
                }
                host.appendChild(clone);
                document.body.appendChild(host);
                try {
                  return norm(clone.innerText || clone.textContent || '');
                } finally {
                  host.remove();
                }
              };
              const readText = (el) => renderReadable(el, false);
              const navText = /^(back|back to (?:task list|tasks|homework)|homework|my homework|submit(?: answer)?|check(?: answer)?|mark(?: answer)?|verify(?: answer)?|clear|reset|undo|redo|menu|summary|view summary|help|video support|hide keypad|show keypad|continue|next question|previous(?: question)?|skip|close|answer|question \d+ of \d+)$/i;

              // Pick the most informative visible question root instead of the first
              // matching test id (which may be a tiny toolbar or heading element).
              const rootSelectors = [
                '[data-testid*="question" i]', '[class*="question-content" i]', '[class*="question-container" i]',
                '[class*="question-panel" i]', '[class*="question-body" i]', 'main', '[role="main"]', 'article'
              ];
              let root = null, rootScore = -1;
              for (const sel of rootSelectors) {
                let considered = 0;
                for (const el of document.querySelectorAll(sel)) {
                  if (!visible(el) || excluded(el) || el.closest(navSel)) continue;
                  if (++considered > 10) break;
                  const t = readText(el);
                  if (t.length < 12) continue;
                  const r = el.getBoundingClientRect();
                  // Prefer text-rich, moderately sized containers; penalise page-size wrappers.
                  const areaPenalty = (r.width * r.height > innerWidth * innerHeight * 0.92) ? 600 : 0;
                  const score = Math.min(t.length, 2200) - areaPenalty - (el.querySelectorAll('input,select,textarea,button').length * 4);
                  if (score > rootScore) { rootScore = score; root = el; }
                }
                if (root && rootScore > 120) break;
              }
              if (!root) root = document.querySelector('main') || document.querySelector('[role="main"]') || document.body;
              if (!root) return {text:'', visual:false, source:'none'};

              const visualSelectors = 'svg,canvas,img,video,[class*="graph" i],[class*="diagram" i],[class*="chart" i],[class*="figure" i],[class*="image" i]';
              const visuals = [];
              for (const el of root.querySelectorAll(visualSelectors)) {
                if (!visible(el) || excluded(el) || el.closest(navSel + ',button,[role="button"],.katex,.MathJax,math')) continue;
                const r = el.getBoundingClientRect();
                if (r.width < 64 || r.height < 48) continue;
                const desc = [el.getAttribute('alt'), el.getAttribute('aria-label'), el.getAttribute('title'),
                              el.querySelector('title')?.textContent, el.querySelector('desc')?.textContent,
                              el.getAttribute('data-description'), el.getAttribute('data-caption')].map(norm).filter(Boolean).join('; ');
                const item = {kind: el.tagName.toLowerCase(), desc, w: Math.round(r.width), h: Math.round(r.height)};
                if (visuals.some(u => u.kind === item.kind && u.desc === item.desc && u.w === item.w && u.h === item.h)) continue;
                visuals.push(item);
                if (visuals.length >= 8) break;
              }
              const visual = visuals.length > 0;

              const lines = [];
              const seenLines = new Set();
              const add = (label, value) => {
                const v = norm(value);
                if (!v) return;
                const key = (label + ':' + v).toLowerCase();
                if (seenLines.has(key)) return;
                seenLines.add(key);
                lines.push(label ? `${label}: ${v}` : v);
              };
              // Readable question copy with UI chrome and mathml noise scrubbed out.
              const rawText = renderReadable(root, true);
              if (rawText) add('QUESTION', rawText.slice(0, 4200));
              const rawSquash = squash(rawText);

              // Equations: TeX / MathML forms not already present in the readable text.
              const mathSeen = new Set();
              for (const el of root.querySelectorAll('math,.katex,.MathJax,[data-latex],[data-math],annotation')) {
                if (!visible(el) || excluded(el) || el.closest(navSel)) continue;
                const candidates = [
                  el.getAttribute('data-latex'), el.getAttribute('data-math'),
                  el.querySelector('annotation[encoding*="tex" i]')?.textContent,
                  el.getAttribute('aria-label'), el.getAttribute('alt')
                ];
                const value = candidates.map(norm).find(x => x && x.length < 400);
                if (value && !mathSeen.has(value) && !rawSquash.includes(squash(value))) {
                  mathSeen.add(value);
                  add('MATH', value);
                }
                if (mathSeen.size >= 16) break;
              }

              // Tables and ARIA grids: compact row formatting.
              for (const table of root.querySelectorAll('table,[role="table"],[role="grid"]')) {
                if (!visible(table) || excluded(table)) continue;
                const rowEls = Array.from(table.querySelectorAll('tr,[role="row"]')).slice(0, 18);
                const rows = rowEls.map(tr =>
                  Array.from(tr.querySelectorAll('th,td,[role="cell"],[role="gridcell"],[role="columnheader"],[role="rowheader"]')).map(td => norm(td.innerText || td.textContent)).filter(Boolean).join(' | ')
                ).filter(Boolean);
                if (rows.length) add('TABLE', rows.join(' || ').slice(0, 1200));
                if (lines.length > 40) break;
              }

              // Concise descriptions only for genuine visual figures.
              for (const v of visuals) {
                add('VISUAL ' + v.kind.toUpperCase(), (v.desc || 'inspect screenshot') + ` [${v.w}x${v.h}]`);
              }

              // Answer controls in DOM order so multi-blank answers map accurately.
              const fields = [];
              const fieldSelector = 'input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]),textarea,[contenteditable="true"],select';
              for (const el of document.querySelectorAll(fieldSelector)) {
                if (!visible(el) || el.disabled || excluded(el) || el.closest(navSel)) continue;
                if (!root.contains(el) && el.closest('[class*="search" i],[role="search"],[class*="login" i]')) continue;
                const r = el.getBoundingClientRect();
                const label = el.labels ? Array.from(el.labels).map(x => norm(x.innerText)).filter(Boolean).join(' / ') : '';
                const aria = el.getAttribute('aria-label') || el.getAttribute('placeholder') || el.getAttribute('name') || '';
                const kind = (el.getAttribute('type') || el.tagName.toLowerCase()).toLowerCase();
                let details = `type=${kind}, at=${Math.round(r.left)},${Math.round(r.top)}`;
                if (el.getAttribute('inputmode')) details += `, inputmode=${el.getAttribute('inputmode')}`;
                if (el.readOnly) details += ', readonly';
                if (el.tagName.toLowerCase() === 'select') {
                  const opts = Array.from(el.options).map(o => norm(o.text)).filter(Boolean);
                  const cur = Array.from(el.selectedOptions || []).map(o => norm(o.text)).filter(Boolean).join('/');
                  details += ' options:' + opts.join('/');
                  if (cur) details += ' selected:' + cur;
                } else {
                  const curVal = norm(el.value || el.innerText || '');
                  if (curVal) details += ' value:' + curVal;
                }
                fields.push(`${el.tagName.toLowerCase()}${label || aria ? ' ' + (label || aria) : ''}(${details})`);
                if (fields.length >= 24) break;
              }
              if (fields.length) add('INPUTS', fields.join(' | ').slice(0, 1200));

              // Multiple-choice / option cards, including selected state.
              const choices = [];
              const choiceSelector = '[role="radio"],[role="checkbox"],[role="option"],[role="menuitemradio"],[role="menuitemcheckbox"],[class*="option" i],[class*="choice" i],label,button';
              for (const el of document.querySelectorAll(choiceSelector)) {
                if (!visible(el) || excluded(el) || el.closest(navSel + ',#turbosparx-hud') || el.closest('select')) continue;
                const tag = el.tagName.toLowerCase();
                const txt = norm(el.innerText || el.getAttribute('aria-label') || el.getAttribute('title'));
                if (!txt || txt.length > 160 || navText.test(txt) || /^\d+[A-Z]$/i.test(txt)) continue;
                const isCard = el.matches('[role="radio"],[role="checkbox"],[role="option"],[role="menuitemradio"],[role="menuitemcheckbox"],[class*="option" i],[class*="choice" i]');
                if (!isCard && tag !== 'button' && rawSquash.includes(squash(txt))) continue;
                if (tag === 'label' && el.querySelector('button,[role="radio"],[role="checkbox"],[role="option"]')) continue;
                const role = el.getAttribute('role') || tag;
                const r = el.getBoundingClientRect();
                if (r.top < 78 && r.height < 80) continue;
                const checked = Boolean(el.matches('input:checked,[aria-checked="true"],[aria-selected="true"],[data-selected="true"]') || el.querySelector('input:checked'));
                const key = txt.toLowerCase().replace(/\s+/g, '');
                if (!choices.some(x => x.key === key)) choices.push({key, value: `${role}${checked ? ' (selected)' : ''}: ${txt}`});
                if (choices.length >= 24) break;
              }
              if (choices.length) add('CHOICES', choices.map(x => x.value).join(' | ').slice(0, 1400));

              // Live feedback / validation / prompts shown by Sparx (e.g. Incorrect, Try again, hints).
              const feedback = [];
              const fbSelector = '[role="alert"],[aria-live],[class*="feedback" i],[class*="validation" i],[class*="error" i],[class*="hint" i],[class*="correct" i],[class*="incorrect" i],[data-testid*="feedback" i],[data-testid*="error" i]';
              for (const el of document.querySelectorAll(fbSelector)) {
                if (!visible(el) || excluded(el) || el.closest(navSel) || el.matches('input,textarea,select')) continue;
                const txt = norm(el.innerText || el.getAttribute('aria-label') || '');
                if (!txt || txt.length > 260 || rawSquash.includes(squash(txt))) continue;
                const key = txt.toLowerCase().replace(/\s+/g, '');
                if (feedback.some(x => x.key === key)) continue;
                feedback.push({key, value: txt});
                if (feedback.length >= 6) break;
              }
              if (feedback.length) add('FEEDBACK', feedback.map(x => x.value).join(' | ').slice(0, 700));

              // On-screen keypad presence tells the solver answers are tapped, not typed.
              const keypad = Array.from(document.querySelectorAll('button,[role="button"]')).some(el => {
                if (!visible(el) || excluded(el) || el.closest(navSel)) return false;
                const t = norm(el.innerText || el.getAttribute('aria-label') || '');
                return /^(?:enter|clear|del|delete|backspace|hide keypad|show keypad|[0-9.])$/i.test(t);
              });
              if (keypad) add('KEYPAD', 'on-screen keypad visible');

              let source = root.tagName.toLowerCase();
              if (root.className && typeof root.className === 'string') {
                const cls = root.className.split(/\s+/).filter(Boolean).slice(0, 2);
                if (cls.length) source += '.' + cls.join('.');
              }
              return {
                text: lines.join('\n').slice(0, 7000),
                visual: visual,
                source: source,
                hasKeypad: keypad,
                choiceCount: choices.length,
                fieldCount: fields.length
              };
            }
            """)
            return data if isinstance(data, dict) else {"text": "", "visual": True, "source": "unknown"}
        except Exception:
            try:
                text = (await page.locator("main").inner_text(timeout=700)).strip()[:12000]
                return {"text": text, "visual": True, "source": "main-fallback"}
            except Exception:
                return {"text": "", "visual": True, "source": "fallback"}

    def _ordered_models_for_request(self, model_sequence=None, has_visual=False):
        if model_sequence:
            queue=[]
            for item in model_sequence:
                if isinstance(item, dict): queue.append(dict(item))
                else: queue.append({"provider":"gemini","model":str(item),"name":str(item),"vision":True})
            if not self.provider_keys.get("gemini"):
                queue=[dict(x) for x in self.model_order]
        else:
            queue=[dict(x) for x in self.model_order]
        queue=[m for m in queue if m.get("provider") in AI_PROVIDERS and m.get("model")]
        if has_visual:
            queue=[m for m in queue if bool(m.get("vision"))]
        elif self.smart_save:
            # Text questions use the first ranked suitable model; avoid reasoning-only labels when a faster sibling exists.
            non_reasoner=[m for m in queue if "reasoner" not in str(m.get("model","")).lower()]
            if non_reasoner:
                queue=non_reasoner
            fast_terms=("flash","mini","lite","turbo","haiku","small","instant","nano","fast")
            fast=[m for m in queue if any(term in str(m.get("model","")).lower() for term in fast_terms)]
            if fast:
                queue=fast + [m for m in queue if m not in fast]
        return queue

    def _cache_key(self, screenshots, prompt, question_text=""):
        h=hashlib.sha256()
        h.update(str(prompt).encode("utf-8",errors="ignore"))
        h.update(b"\0")
        h.update(str(question_text).encode("utf-8",errors="ignore"))
        for img in screenshots or []:
            h.update(hashlib.sha256(img).digest())
        return h.hexdigest()

    def _call_provider_model_sync(self, model_entry, screenshots, prompt, question_text="", thinking_level="low"):
        provider=model_entry["provider"]
        model=model_entry["model"]
        key=self.provider_keys.get(provider,"")
        if not key:
            raise RuntimeError(f"No saved API key for {provider}.")
        if screenshots and not model_entry.get("vision",False):
            raise RuntimeError(f"{model} is not marked as vision-capable; visual questions skip this model.")

        text_content = (str(prompt or "") + ("\n\nQuestion text extracted from page:\n" + question_text if question_text else "")).strip()
        if provider == "gemini":
            client=self.client or _new_gemini_client(key)
            contents=[]
            if screenshots:
                contents.extend(types.Part.from_bytes(data=img,mime_type="image/png") for img in screenshots)
            contents.append(text_content)
            level=thinking_level if thinking_level in ("minimal","low","medium","high") else "low"
            try:
                config=types.GenerateContentConfig(max_output_tokens=8192,thinking_config=types.ThinkingConfig(thinking_level=level))
            except Exception:
                config=types.GenerateContentConfig(max_output_tokens=8192)
            response=client.models.generate_content(model=model,contents=contents,config=config)
            meta=getattr(response,"usage_metadata",None)
            p_tok=int(getattr(meta,"prompt_token_count",0) or 0) if meta else 0
            c_tok=int(getattr(meta,"candidates_token_count",0) or 0) if meta else 0
            t_tok=int(getattr(meta,"thoughts_token_count",0) or 0) if meta else 0
            return (response.text or "").strip(), {"model":provider+":"+model,"provider":provider,"prompt_tokens":p_tok,"output_tokens":c_tok+t_tok}

        import base64 as _b64
        if provider == "openai":
            # The current OpenAI model catalogue uses the Responses API for its
            # latest language models. Images are sent using input_image data URLs.
            content=[{"type":"input_text","text":text_content}]
            for img in screenshots or []:
                encoded=_b64.b64encode(img).decode("ascii")
                content.append({"type":"input_image","image_url":"data:image/png;base64,"+encoded})
            payload={"model":model,"input":[{"role":"user","content":content}],"max_output_tokens":8192}
            try:
                data=_provider_http_json(provider,key,"/responses",method="POST",payload=payload)
                message=str(data.get("output_text") or "").strip()
                if not message:
                    chunks=[]
                    for output in data.get("output",[]) or []:
                        for part in output.get("content",[]) or []:
                            if part.get("type") in ("output_text","text") and part.get("text"):
                                chunks.append(str(part["text"]))
                    message="\n".join(chunks).strip()
                usage=data.get("usage") or {}
                p_tok=int(usage.get("input_tokens",0) or 0)
                o_tok=int(usage.get("output_tokens",0) or 0)
            except RuntimeError as exc:
                # Older API-accessible models may not accept the Responses endpoint.
                # Use Chat Completions only for endpoint/model compatibility errors.
                err=str(exc).lower()
                if not any(code in err for code in ("http 400", "http 404", "http 405", "not supported", "unknown endpoint")):
                    raise
                chat_content=[{"type":"text","text":text_content}]
                for img in screenshots or []:
                    encoded=_b64.b64encode(img).decode("ascii")
                    chat_content.append({"type":"image_url","image_url":{"url":"data:image/png;base64,"+encoded}})
                chat_payload={"model":model,"messages":[{"role":"user","content":chat_content if screenshots else text_content}],
                              "max_tokens":8192,"stream":False}
                data=_provider_http_json(provider,key,"/chat/completions",method="POST",payload=chat_payload)
                choices=data.get("choices") or []
                if not choices:
                    raise RuntimeError("OpenAI Chat Completions returned an empty response.")
                message=(choices[0].get("message") or {}).get("content", "")
                if isinstance(message,list):
                    message="\n".join(str(x.get("text", "")) for x in message if isinstance(x,dict))
                usage=data.get("usage") or {}
                p_tok=int(usage.get("prompt_tokens",0) or 0)
                o_tok=int(usage.get("completion_tokens",0) or 0)
            if not str(message or "").strip():
                raise RuntimeError("OpenAI returned an empty response.")
            return str(message).strip(), {"model":provider+":"+model,"provider":provider,
                  "prompt_tokens":p_tok,"output_tokens":o_tok}

        # DeepSeek uses the OpenAI-compatible Chat Completions API. Models whose
        # /models metadata includes image input receive images as data URLs.
        content=[{"type":"text","text":text_content}]
        for img in screenshots or []:
            encoded=_b64.b64encode(img).decode("ascii")
            content.insert(0,{"type":"image_url","image_url":{"url":"data:image/png;base64,"+encoded}})
        payload={"model":model,"messages":[{"role":"user","content":content if screenshots else text_content}],"stream":False}
        data=_provider_http_json(provider,key,"/chat/completions",method="POST",payload=payload)
        choices=data.get("choices") or []
        if not choices:
            raise RuntimeError("Provider returned an empty response.")
        message=(choices[0].get("message") or {}).get("content","")
        if isinstance(message,list):
            message="\n".join(str(x.get("text", "")) for x in message if isinstance(x,dict))
        usage=data.get("usage") or {}
        return str(message or "").strip(), {"model":provider+":"+model,"provider":provider,
              "prompt_tokens":int(usage.get("prompt_tokens",0) or 0),"output_tokens":int(usage.get("completion_tokens",0) or 0)}

    def _ask_gemini_vision_sync(self, screenshots, prompt, thinking_level="low", model_sequence=None, question_text="", has_visual=True):
        """Multi-provider request with ordered fallback, local response caching, and usage extraction."""
        self._last_ai_transient_fail = False
        self._last_ai_cache_hit = False
        screenshots = [img for img in (screenshots or []) if img]
        cache_key = self._cache_key(screenshots if has_visual else [], prompt, question_text)
        cached = self.response_cache.get(cache_key)
        if isinstance(cached, dict) and cached.get("text"):
            self._last_ai_cache_hit = True
            return str(cached["text"]), {"cache_hit":True,"prompt_tokens":int(cached.get("prompt_tokens",0) or 0),
                                           "output_tokens":int(cached.get("output_tokens",0) or 0)}

        queue=self._ordered_models_for_request(model_sequence,has_visual=has_visual)
        if not queue:
            print("  [AI] No compatible model is configured for this question type.")
            return "", None

        errors=[]
        for model_entry in queue:
            if self.terminate_requested or self._ai_interrupt_flag:
                return "", None
            provider=model_entry["provider"]
            model=model_entry["model"]
            if not self.provider_keys.get(provider):
                errors.append(f"{provider}/{model}: no key")
                add_live_log(f"Skipped {provider}:{model} · no API key", "warning")
                continue
            for attempt in range(2):
                if self.terminate_requested or self._ai_interrupt_flag:
                    return "", None
                started = time.perf_counter()
                add_live_log(f"Sending to {provider}:{model}" + (f" · retry {attempt+1}" if attempt else ""), "request")
                try:
                    result, usage=self._call_provider_model_sync(model_entry,screenshots if (has_visual and model_entry.get("vision")) else [],prompt,question_text,thinking_level)
                    if result:
                        elapsed_ms = (time.perf_counter() - started) * 1000
                        add_live_log(f"Response received from {provider}:{model}", "success", elapsed_ms)
                        self.model_name=provider+":"+model
                        usage["model_entry"]={"provider":provider,"model":model}
                        self.response_cache[cache_key]={"text":result,"provider":provider,"model":model,
                            "prompt_tokens":usage.get("prompt_tokens",0),"output_tokens":usage.get("output_tokens",0),
                            "saved_at":datetime.datetime.now().isoformat()}
                        _save_response_cache(self.response_cache)
                        return result,usage
                    elapsed_ms = (time.perf_counter() - started) * 1000
                    errors.append(f"{provider}/{model}: empty response")
                    add_live_log(f"Empty response from {provider}:{model}", "warning", elapsed_ms)
                    break
                except Exception as e:
                    elapsed_ms = (time.perf_counter() - started) * 1000
                    err=str(e)
                    low=err.lower()
                    errors.append(f"{provider}/{model}: {err[:140]}")
                    add_live_log(f"{provider}:{model} failed · {err[:240]}", "error", elapsed_ms)
                    if len(queue) > 1:
                        add_live_log(f"Fallback triggered after {provider}:{model}", "warning")
                    tb = traceback.format_exc()
                    if tb and tb.strip() != "NoneType: None":
                        add_live_log("Traceback: " + tb[-1200:], "error")
                    if any(x in low for x in ("429","rate limit","quota","resource_exhausted","overloaded","503","502","500","temporarily unavailable")):
                        if attempt == 0 and any(x in low for x in ("503","502","500","temporarily unavailable")):
                            time.sleep(1.5)
                            continue
                        break
                    if any(x in low for x in ("401","403","invalid api key","unauthenticated","permission_denied")):
                        # A rejected provider key should not prevent fallback to the next configured provider.
                        break
                    if any(x in low for x in ("vision-capable","text-only","not marked as vision")):
                        break
                    break

        print("  [AI] All compatible models failed: " + " | ".join(errors[:5]))
        self._last_ai_transient_fail = any(any(x in e.lower() for x in ("429","quota","503","502","500","overloaded")) for e in errors)
        return "", None

    async def _ask_gemini_vision_async(
        self,
        page,
        screenshots,
        prompt,
        thinking_level="low",
        model_sequence=None,
        crop_box=None,
        crop_saved_pct=0,
        status_label="AI Thinking...",
        question_data=None,
    ):
        """Non-blocking interruptible Gemini Vision call with live HUD animation & credit tracking."""
        await self._wait_if_paused(page)
        if self.terminate_requested:
            return ""
        if await self._check_usage_cap(page):
            await self._wait_if_paused(page)
            if self.terminate_requested:
                return ""

        self._ai_interrupt_flag = False
        try:
            await page.evaluate("window.__turbosparx_ai_interrupted = false;")
        except Exception:
            pass

        if not (isinstance(question_data, dict) and "text" in question_data):
            question_data = await self._extract_visible_question_text(page)
        question_data = question_data if isinstance(question_data, dict) else {}
        question_text = str(question_data.get("text", ""))
        screenshots = [img for img in (screenshots or []) if img]
        # Text-only questions are answered from extracted text without sending any
        # image bytes. Screenshots are only attached when a visual is detected,
        # the text is too thin to read, or a visual fallback is explicitly forced.
        has_visual = bool(question_data.get("visual", False)) or bool(screenshots)
        # If the page has no visual content, text-only models may be used; screenshots are not sent to them.
        await self._set_ai_state(page, "thinking", status_label, crop_box=crop_box)
        # Do not use asyncio's default ThreadPoolExecutor here. asyncio.run()
        # waits for that shared executor during shutdown, even when this
        # coroutine has been cancelled. A slow API request could therefore
        # keep TurboSparx alive after its browser window closed. A daemon worker
        # plus bounded HTTP timeouts lets the app exit without waiting for it.
        worker_done = threading.Event()
        worker_result = {}

        def run_ai_request():
            try:
                worker_result["value"] = self._ask_gemini_vision_sync(
                    screenshots, prompt, thinking_level, model_sequence, question_text, has_visual
                )
            except BaseException as worker_error:
                worker_result["error"] = worker_error
            finally:
                worker_done.set()

        ai_worker = threading.Thread(
            target=run_ai_request,
            name="TurboSparxAIRequest",
            daemon=True,
        )
        ai_worker.start()

        result_text = ""
        usage_info = None
        try:
            while not worker_done.is_set():
                await asyncio.sleep(0.12)
                if self.terminate_requested or page.is_closed():
                    self.terminate_requested = True
                    self._ai_interrupt_flag = True
                    if not page.is_closed():
                        try:
                            await self._set_ai_state(page, "idle", "Stopped")
                        except Exception:
                            pass
                    return ""
                try:
                    await self._flush_live_logs(page)
                    await self._sync_hud_controls(page)
                except Exception:
                    if page.is_closed():
                        self.terminate_requested = True
                        self._ai_interrupt_flag = True
                        return ""
                if self._ai_interrupt_flag:
                    if not page.is_closed():
                        try:
                            await self._set_ai_state(page, "idle", "AI interrupted")
                        except Exception:
                            pass
                    return ""
                if self.paused:
                    await self._wait_if_paused(page)
                    if self.terminate_requested or page.is_closed():
                        self.terminate_requested = True
                        self._ai_interrupt_flag = True
                        return ""
                    if not page.is_closed():
                        await self._set_ai_state(page, "thinking", status_label, crop_box=crop_box)

            if "error" in worker_result:
                raise worker_result["error"]
            result_text, usage_info = worker_result.get("value", ("", None))
        finally:
            if not self.paused and not page.is_closed():
                try:
                    await self._set_ai_state(page, "idle")
                except Exception:
                    pass

        await self._flush_live_logs(page)
        if usage_info:
            if usage_info.get("cache_hit"):
                await self._live_log(page, "Reused cached answer · no API request", "success")
                self._record_cache_hit(usage_info)
                await self._update_hud(page, "Reused local cached response · no API request")
            else:
                model_label = usage_info.get("model", self.model_name)
                self._record_usage(model_label, usage_info.get("prompt_tokens",0), usage_info.get("output_tokens",0), crop_saved_pct=crop_saved_pct)
                await self._update_hud(page)
                if await self._check_usage_cap(page):
                    await self._wait_if_paused(page)

        return result_text

    # ── QUICK TIMES TABLES & FLASHCARDS HANDLERS ─────────────────────
    def _try_solve_quick_arithmetic(self, text):
        if not text:
            return None
        s = (
            text.replace("×", "*")
                .replace("✕", "*")
                .replace("∙", "*")
                .replace("÷", "/")
                .replace("−", "-")
                .replace("–", "-")
                .replace("□", "?")
                .replace("☐", "?")
                .replace("⬜", "?")
                .replace("___", "?")
                .replace("__", "?")
                .replace("_", "?")
        )
        raw_lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        candidates = list(raw_lines)
        for i in range(len(raw_lines)):
            for span in (2, 3, 4):
                if i + span <= len(raw_lines):
                    chunk = " ".join(raw_lines[i:i + span])
                    if len(chunk) <= 45:
                        candidates.append(chunk)

        for line in candidates:
            if len(line) > 50:
                continue
            m = re.fullmatch(r"(\d+)\s*([*+/-]|x)\s*(\d+)\s*(?:=\s*\??)?", line, re.I)
            if m:
                a, op, b = int(m.group(1)), m.group(2).lower(), int(m.group(3))
                if op in ("*", "x"):
                    return str(a * b)
                if op == "/" and b != 0 and a % b == 0:
                    return str(a // b)
                if op == "+":
                    return str(a + b)
                if op == "-":
                    return str(a - b)

            m = re.fullmatch(r"\??\s*([*+/-]|x)\s*(\d+)\s*=\s*(\d+)", line, re.I)
            if m:
                op, b, c = m.group(1).lower(), int(m.group(2)), int(m.group(3))
                if op in ("*", "x") and b != 0 and c % b == 0:
                    return str(c // b)
                if op == "/":
                    return str(c * b)
                if op == "+":
                    return str(c - b)
                if op == "-":
                    return str(c + b)

            m = re.fullmatch(r"(\d+)\s*([*+/-]|x)\s*\??\s*=\s*(\d+)", line, re.I)
            if m:
                a, op, c = int(m.group(1)), m.group(2).lower(), int(m.group(3))
                if op in ("*", "x") and a != 0 and c % a == 0:
                    return str(c // a)
                if op == "/" and c != 0 and a % c == 0:
                    return str(a // c)
                if op == "+":
                    return str(c - a)
                if op == "-":
                    return str(a - c)

            m = re.fullmatch(r"(\d+)\s*=\s*(\d+)\s*([*+/-]|x)\s*\??", line, re.I)
            if m:
                c, a, op = int(m.group(1)), int(m.group(2)), m.group(3).lower()
                if op in ("*", "x") and a != 0 and c % a == 0:
                    return str(c // a)
                if op == "/" and c != 0 and a % c == 0:
                    return str(a // c)
                if op == "+":
                    return str(c - a)
                if op == "-":
                    return str(a - c)

            m = re.fullmatch(r"(\d+)\s*=\s*\??\s*([*+/-]|x)\s*(\d+)", line, re.I)
            if m:
                c, op, b = int(m.group(1)), m.group(2).lower(), int(m.group(3))
                if op in ("*", "x") and b != 0 and c % b == 0:
                    return str(c // b)
                if op == "/":
                    return str(c * b)
                if op == "+":
                    return str(c - b)
                if op == "-":
                    return str(c + b)
        return None

    async def _get_quick_times_table_text(self, page):
        """Prefer the active question's visible content, not the entire page and keypad labels."""
        try:
            return await page.evaluate("""
            () => {
              const vis=e=>{if(!e)return false;const s=getComputedStyle(e),r=e.getBoundingClientRect();return s.display!=='none'&&s.visibility!=='hidden'&&r.width>0&&r.height>0;};
              const roots=[...document.querySelectorAll('main,[role="main"],article,[class*="question" i],[class*="problem" i]')].filter(vis);
              const root=roots.sort((a,b)=>a.getBoundingClientRect().width*a.getBoundingClientRect().height-b.getBoundingClientRect().width*b.getBoundingClientRect().height)[0]||document.body;
              const out=[];
              for(const el of root.querySelectorAll('p,span,div,label,math,mrow,button')){
                if(!vis(el)||el.closest('header,nav,[role="navigation"],#turbosparx-hud'))continue;
                if(el.matches('button')) continue;
                if(el.children.length>3) continue;
                const t=(el.innerText||el.textContent||'').replace(/\\s+/g,' ').trim();
                if(!t||t.length>100)continue;
                if(/[0-9].*[×x*÷+\\-].*[0-9?□_]/i.test(t)) out.push({t,area:el.getBoundingClientRect().width*el.getBoundingClientRect().height,top:el.getBoundingClientRect().top});
              }
              out.sort((a,b)=>a.area-b.area||a.top-b.top);
              const chosen=out.slice(0,12).map(x=>x.t);
              if(chosen.length) return [...new Set(chosen)].join('\n');
              return (root.innerText||'').slice(0,1000);
            }
            """)
        except Exception:
            return (await page.inner_text("body"))[:1000]

    async def _is_quick_times_table_screen(self, page, url_low, body_low):
        in_tt_mode = (
            "times table" in body_low
            or "timestable" in url_low
            or "times-table" in url_low
            or "100 club" in body_low
            or "tt club" in body_low
        )
        question_text = await self._get_quick_times_table_text(page)
        arithmetic = self._try_solve_quick_arithmetic(question_text)
        if in_tt_mode:
            if arithmetic or await self._has_onscreen_keypad(page):
                return True
        if "bookwork" not in body_low and arithmetic:
            pills = await self._get_top_pills(page)
            if not pills:
                has_inp = await page.locator("input:visible:not([type='hidden']):not([disabled])").count() > 0
                if has_inp or await self._has_onscreen_keypad(page):
                    return True
        return False

    async def _handle_quick_times_table(self, page):
        self.current_code = "TT"
        q_text = await self._get_quick_times_table_text(page)
        ans = self._try_solve_quick_arithmetic(q_text)
        if not ans:
            shot, clip, _, saved_pct = await self._capture_targeted_screenshot(page, include_inputs=True)
            raw = await self._ask_gemini_vision_async(
                page,
                [shot],
                "Solve this quick maths / times table question immediately.\n"
                "Output ONLY: ANSWER: <integer or exact number>",
                thinking_level="minimal",
                crop_box=clip,
                crop_saved_pct=saved_pct,
                status_label="Solving Times Table...",
            )
            if self.terminate_requested or self._ai_interrupt_flag:
                return
            ans = re.sub(r"[^\d.\-]", "", self._extract_answer(raw))

        if not ans:
            return

        await self._update_hud(page, f"Times Table -> {ans}")

        visible_input = page.locator(
            "input:visible:not([type='hidden']):not([disabled]), "
            "[contenteditable='true']:visible"
        ).first
        has_input = False
        try:
            has_input = await visible_input.is_visible(timeout=150)
        except Exception:
            pass

        if has_input:
            is_ro = await visible_input.evaluate(
                "el => Boolean(el.readOnly || el.getAttribute('aria-readonly') === 'true')"
            )
            if not is_ro:
                await visible_input.click(timeout=800)
                await visible_input.fill(ans)
            else:
                for ch in ans:
                    if not await self._click_keypad_key(page, ch):
                        await page.keyboard.type(ch, delay=15)
        elif await self._has_onscreen_keypad(page):
            for ch in ans:
                if not await self._click_keypad_key(page, ch):
                    await page.keyboard.type(ch, delay=15)
        else:
            await page.keyboard.type(ans, delay=15)

        await page.wait_for_timeout(180)

        # A read-only Sparx input is driven through the on-screen keypad.
        # For contenteditable controls, read text rather than input_value().
        entry_verified = False
        if has_input:
            try:
                current_val = await visible_input.evaluate(
                    "el => String(('value' in el ? el.value : (el.innerText || el.textContent || '')) || '').trim()"
                )
                entry_verified = current_val == ans
            except Exception:
                entry_verified = False
            if not entry_verified:
                try:
                    is_ro_now = await visible_input.evaluate(
                        "el => Boolean(el.readOnly || el.getAttribute('aria-readonly') === 'true')"
                    )
                except Exception:
                    is_ro_now = False
                # A readonly answer box is updated by keypad clicks; the browser may not
                # expose its value to Playwright, so treat a completed keypad sequence as entered.
                entry_verified = bool(is_ro_now and await self._has_onscreen_keypad(page))
        elif await self._has_onscreen_keypad(page):
            entry_verified = True
        else:
            entry_verified = True  # keyboard-entry path was used above

        submitted = False
        if entry_verified:
            tt_submit = page.locator("button:visible, [role='button']:visible").filter(
                has_text=re.compile(r"^\s*(?:submit(?:\s+answer)?|enter|ok|check(?:\s+answer)?)\s*$", re.I)
            ).first
            try:
                if await tt_submit.is_visible(timeout=180):
                    if await self._is_button_enabled(tt_submit):
                        submitted = await self._safe_click(tt_submit, allow_force=False)
                else:
                    await page.keyboard.press("Enter")
                    submitted = True
            except Exception:
                try:
                    await page.keyboard.press("Enter")
                    submitted = True
                except Exception:
                    submitted = False

        if submitted:
            await self._live_log(page, f"Submitted {self.current_code}", "success")
            await page.wait_for_timeout(700)
            self.solved += 1
            self.session_solved += 1
            self._save_session()

    async def _handle_flashcard(self, page):
        """Reveal each card, but leave the learner's confidence/rating choice to them."""
        reveal_btn = page.locator(
            "button:has-text('Show answer'):visible, [role='button']:has-text('Show answer'):visible, "
            "button:has-text('Reveal answer'):visible, [role='button']:has-text('Reveal answer'):visible, "
            "button:has-text('Reveal'):visible, button:has-text('Flip card'):visible, "
            "[role='button']:has-text('Flip card'):visible, button:has-text('See answer'):visible, "
            "button:has-text('Turn over'):visible"
        ).first
        try:
            if await reveal_btn.is_visible(timeout=220):
                self.current_code = "FC"
                await self._update_hud(page, "Flashcard · revealing answer")
                await self._safe_click(reveal_btn)
                await page.wait_for_timeout(450)
                await self._update_hud(page, "Answer shown · choose your own rating in Sparx to continue")
                return True
        except Exception:
            pass

        # Never choose a self-rating on the learner's behalf.
        rating_btn = page.locator(
            "button:has-text('I got it'):visible, button:has-text('Got it'):visible, "
            "button:has-text('I knew it'):visible, button:has-text('Know it'):visible, "
            "button:has-text('Need practice'):visible, button:has-text('Didn't know'):visible, "
            "button:has-text('Not sure'):visible"
        ).first
        try:
            if await rating_btn.is_visible(timeout=140):
                self.current_code = "FC"
                await self._update_hud(page, "Choose the flashcard rating yourself to continue")
                return False
        except Exception:
            pass

        return False

    async def _click_keypad_key(self, page, ch):
        aliases = {"/": ["/", "÷"], "*": ["*", "×"], "-": ["-", "−"]}
        targets = aliases.get(ch, [ch])

        marked = await page.evaluate("""
        (targets) => {
          function isVis(el) {
            if (!el) return false;
            const s = window.getComputedStyle(el);
            if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
            const r = el.getBoundingClientRect();
            return r.width > 0 && r.height > 0;
          }
          document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
          const btns = Array.from(document.querySelectorAll('button, [role="button"]'));
          for (const t of targets) {
            for (const b of btns) {
              if (b.closest('#turbosparx-hud') || !isVis(b)) continue;
              if ((b.innerText || '').trim() === t) {
                b.setAttribute('data-ts-click', '1');
                return true;
              }
            }
          }
          return false;
        }
        """, targets)
        if marked:
            return await self._click_marked_target(page)
        return False

    async def _has_onscreen_keypad(self, page):
        try:
            return await page.evaluate("""
            (() => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              const labels = new Set();
              for (const b of document.querySelectorAll('button, [role="button"]')) {
                if (b.closest('#turbosparx-hud') || !isVis(b)) continue;
                const t = (b.innerText || '').trim();
                if (t === '1' || t === '2' || t === '3' || t === '7' || t === '8' || t === '9') {
                  labels.add(t);
                }
              }
              return labels.size >= 4;
            })();
            """)
        except Exception:
            return False

    async def _type_via_keypad_or_keyboard(self, page, input_box, value):
        await self._safe_click(input_box)
        await page.wait_for_timeout(150)

        is_readonly = await input_box.evaluate(
            "el => Boolean(el.readOnly || el.getAttribute('aria-readonly') === 'true')"
        )
        if not is_readonly:
            await page.keyboard.press("Control+A")
            await page.keyboard.press("Backspace")
            await input_box.press_sequentially(value, delay=35)
            await page.wait_for_timeout(150)
            current_val = await input_box.evaluate("el => el.value !== undefined ? el.value : el.innerText")
            if current_val is not None and value.strip() in str(current_val):
                return True

        for ch in value:
            ok = await self._click_keypad_key(page, ch)
            if not ok:
                await page.keyboard.type(ch, delay=40)
            await page.wait_for_timeout(80)
        return True

    async def _type_at_coords(self, page, nx, ny, value, clip=None):
        """Click an input box at normalized coordinates (nx, ny) and enter text via keyboard or on-screen keypad."""
        x, y = await self._mouse_click(page, nx, ny, clicks=1, clip=clip)
        if await self._is_forbidden_nav_point(page, x, y):
            return
        is_ro = await page.evaluate("""
        ([x, y]) => {
          const el = document.elementFromPoint(x, y);
          const inp = el ? el.closest('input, textarea, [contenteditable="true"]') : null;
          if (!inp) return false;
          return Boolean(inp.readOnly || inp.getAttribute('aria-readonly') === 'true');
        }
        """, [x, y])

        if not is_ro:
            await page.keyboard.press("Control+A")
            await page.keyboard.press("Backspace")
            await page.keyboard.type(value, delay=35)
            await page.wait_for_timeout(120)
        else:
            for ch in value:
                if not await self._click_keypad_key(page, ch):
                    await page.keyboard.type(ch, delay=35)
                await page.wait_for_timeout(70)

    async def _click_choice_by_text(self, page, target_text):
        raw_parts = [p.strip() for p in re.split(r"\s*\|\s*", target_text or "") if p.strip()]
        if not raw_parts:
            return False

        clicked_any = False
        for part in raw_parts:
            norm_target = re.sub(r"\s+", " ", part).strip().lower()
            if not norm_target:
                continue
            marked = await page.evaluate("""
            (target) => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
              const norm = s => (s || '').replace(/[<>\u2039\u203A\u2190\u2192\\s]+/g, ' ').trim().toLowerCase();
              const navWords = new Set([
                'back', 'back to task list', 'back to tasks', 'back to homework',
                'submit', 'submit answer', 'answer', 'question', 'summary', 'view summary',
                'menu', 'next', 'continue', 'clear', 'reset', 'undo', 'redo',
                'close', 'help', 'video support', 'cancel', 'homework'
              ]);
              const els = Array.from(document.querySelectorAll('button, [role="button"], [role="radio"], [role="checkbox"], [role="option"], label'));
              for (const el of els) {
                if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el)) continue;
                const r = el.getBoundingClientRect();
                if (r.top < 115 || r.top > window.innerHeight - 85) continue;
                const t = norm(el.innerText);
                if (!t || navWords.has(t)) continue;
                if (t === target) {
                  el.setAttribute('data-ts-click', '1');
                  return true;
                }
              }
              if (target.length >= 4) {
                for (const el of els) {
                  if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el)) continue;
                  const r = el.getBoundingClientRect();
                  if (r.top < 115 || r.top > window.innerHeight - 85) continue;
                  const t = norm(el.innerText);
                  if (!t || navWords.has(t) || t.length >= 120) continue;
                  if (t.includes(target) || target.includes(t)) {
                    el.setAttribute('data-ts-click', '1');
                    return true;
                  }
                }
              }
              return false;
            }
            """, norm_target)
            if marked:
                if await self._click_marked_target(page):
                    clicked_any = True
                    await page.wait_for_timeout(180)
        return clicked_any

    async def _collect_interactive_dom_map(self, page, clip=None):
        try:
            return await page.evaluate("""
            (clipRect) => {
              const vw = window.innerWidth || 1280;
              const vh = window.innerHeight || 720;
              const cx0 = (clipRect && clipRect.width > 20) ? clipRect.x : 0;
              const cy0 = (clipRect && clipRect.height > 20) ? clipRect.y : 0;
              const cw  = (clipRect && clipRect.width > 20) ? clipRect.width : vw;
              const ch  = (clipRect && clipRect.height > 20) ? clipRect.height : vh;
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width >= 8 && r.height >= 8 && r.bottom > 0 && r.right > 0 && r.top < vh && r.left < vw;
              }
              const toNx = x => Math.max(0, Math.min(1000, Math.round(((x - cx0) / cw) * 1000)));
              const toNy = y => Math.max(0, Math.min(1000, Math.round(((y - cy0) / ch) * 1000)));

              const items = [];
              const seen = new Set();
              const selectors = [
                'input:not([type="hidden"])', 'textarea', '[contenteditable="true"]',
                'button', '[role="button"]', '[role="radio"]', '[role="checkbox"]',
                '[role="option"]', '[role="slider"]', '[draggable="true"]',
                '[data-rbd-draggable-id]', '[data-rbd-droppable-id]', '[data-droppable-id]',
                'select', 'canvas', 'svg', '[tabindex="0"]',
                '[class*="drag" i]', '[class*="drop" i]', '[class*="blank" i]', '[class*="gap" i]',
                '[class*="tile" i]', '[class*="card" i]', '[class*="slot" i]', '[class*="option" i]',
                '[class*="choice" i]', '[class*="token" i]', '[class*="chip" i]', '[class*="answer" i] div'
              ];

              const candidateSet = new Set(document.querySelectorAll(selectors.join(',')));

              // Also inspect workspace elements with dashed/dotted borders (drop slots) or grab/pointer cursors (cards)
              for (const el of document.querySelectorAll('div, span, li, label')) {
                if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el)) continue;
                const r = el.getBoundingClientRect();
                if (r.top < 115 || r.top > vh - 85) continue;
                if (r.width > 520 || r.height > 260) continue;
                const s = window.getComputedStyle(el);
                const hasDashed = (
                  s.borderTopStyle === 'dashed' || s.borderBottomStyle === 'dashed' ||
                  s.borderLeftStyle === 'dashed' || s.borderRightStyle === 'dashed' ||
                  s.borderTopStyle === 'dotted'
                );
                const isGrab = (s.cursor === 'grab' || s.cursor === 'grabbing' || s.cursor === 'move');
                const isSmallPointerTile = (
                  s.cursor === 'pointer' &&
                  r.width >= 28 && r.width <= 340 && r.height >= 24 && r.height <= 160 &&
                  el.childElementCount <= 4 &&
                  ((el.innerText || '').trim().length > 0 || el.querySelector('svg, img, math'))
                );
                if (hasDashed || isGrab || isSmallPointerTile) {
                  candidateSet.add(el);
                }
              }

              const els = Array.from(candidateSet);
              let hasDraggableOrCanvas = false;
              let hasDropSlots = false;
              let hasChoiceCards = false;
              let selectCount = 0;

              const navWords = new Set([
                'back', 'back to task list', 'back to tasks', 'back to homework',
                'submit answer', 'submit', 'menu', 'summary', 'view summary',
                'answer', 'question', 'reset', 'clear', 'undo', 'redo',
                'video support', 'help', 'hide keypad', 'show keypad', 'homework'
              ]);

              for (const el of els) {
                if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el)) continue;
                const tag = el.tagName.toLowerCase();
                const r = el.getBoundingClientRect();

                // Skip top header pills / bottom footer navigation bar
                if (r.top < 115 && tag !== 'svg' && tag !== 'canvas') continue;
                if (r.top > vh - 85 && tag !== 'svg' && tag !== 'canvas') continue;

                if (tag === 'svg' && (r.width < 110 || r.height < 70)) continue;
                if (tag !== 'canvas' && tag !== 'svg' && r.width > vw * 0.72 && r.height > vh * 0.45) continue;

                const s = window.getComputedStyle(el);
                const cls = (el.className || '').toString().toLowerCase();
                const textRaw = (el.innerText || el.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim();
                const textLow = textRaw.replace(/[<>\u2039\u203A\u2190\u2192\\s]+/g, ' ').trim().toLowerCase();

                if (navWords.has(textLow) && tag !== 'input') continue;

                // Skip wrapper trays that contain multiple child cards/inputs
                if ((tag === 'div' || tag === 'span') && el.querySelectorAll('button, input, [draggable="true"], [role="button"]').length >= 2) {
                  continue;
                }

                const isDashed = (
                  s.borderTopStyle === 'dashed' || s.borderBottomStyle === 'dashed' ||
                  s.borderLeftStyle === 'dashed' || s.borderRightStyle === 'dashed' ||
                  s.borderTopStyle === 'dotted'
                );
                const isDropSlot = (
                  isDashed ||
                  el.hasAttribute('data-rbd-droppable-id') ||
                  el.hasAttribute('data-droppable-id') ||
                  /\\b(slot|drop|blank|gap)\\b/.test(cls)
                ) && tag !== 'input' && r.width <= 420 && r.height <= 180;

                const isDrag = (
                  el.getAttribute('draggable') === 'true' ||
                  el.hasAttribute('data-rbd-draggable-id') ||
                  s.cursor === 'grab' || s.cursor === 'grabbing' || s.cursor === 'move' ||
                  cls.includes('drag') || cls.includes('tile') || cls.includes('card') || cls.includes('token') || cls.includes('chip')
                );
                const isSlider = el.getAttribute('role') === 'slider';

                if (isDropSlot) hasDropSlots = true;
                if (isDrag || isSlider || isDropSlot || tag === 'canvas' || (tag === 'svg' && r.width >= 140 && r.height >= 100)) {
                  hasDraggableOrCanvas = true;
                }
                if (tag === 'select') selectCount += 1;
                if ((tag === 'button' || el.getAttribute('role') === 'button' || s.cursor === 'pointer') && textRaw && textRaw.length < 40) {
                  hasChoiceCards = true;
                }

                const cx = toNx(r.left + r.width / 2);
                const cy = toNy(r.top + r.height / 2);
                const bucket = (tag === 'input' || isDropSlot) ? `${tag}:${Math.round(cx/10)}:${Math.round(cy/10)}` : `${tag}:${Math.round(cx/15)}:${Math.round(cy/15)}`;
                if (seen.has(bucket)) continue;
                seen.add(bucket);

                let text = textRaw;
                if (tag === 'input' || tag === 'textarea') {
                  text = 'INPUT value=' + JSON.stringify(el.value || '');
                } else if (tag === 'select') {
                  const opts = Array.from(el.options || []).map(o => o.text.trim()).slice(0, 12);
                  text = 'SELECT options=' + JSON.stringify(opts);
                } else if (isDropSlot && !text) {
                  text = '(empty drop slot)';
                } else if (text.length > 60) {
                  text = text.slice(0, 60) + '...';
                }

                const roleOut = isDropSlot ? 'drop_slot' : (el.getAttribute('role') || (isDrag ? 'draggable_card' : ''));
                items.push({
                  tag,
                  role: roleOut,
                  draggable: isDrag,
                  dropSlot: isDropSlot,
                  text,
                  center: [cx, cy],
                  box: [toNx(r.left), toNy(r.top), toNx(r.right), toNy(r.bottom)]
                });
                if (items.length >= 60) break;
              }
              return { items, hasDraggableOrCanvas, hasDropSlots, hasChoiceCards, selectCount };
            }
            """, clip)
        except Exception:
            return {"items": [], "hasDraggableOrCanvas": False, "hasDropSlots": False, "hasChoiceCards": False, "selectCount": 0}

    def _parse_json_response(self, raw_text):
        if not raw_text:
            return None
        cleaned = re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", raw_text.strip(), flags=re.I | re.M).strip()
        try:
            return json.loads(cleaned)
        except Exception:
            m = re.search(r"\{[\s\S]*\}", cleaned)
            if m:
                try:
                    return json.loads(m.group(0))
                except Exception:
                    pass
        return None

    async def _handle_select_dropdowns(self, page, question_shot, ui_shot, crop_box=None):
        selects = page.locator("select:visible")
        count = await selects.count()
        if count == 0:
            return False

        select_meta = []
        for i in range(count):
            opts = await selects.nth(i).evaluate("el => Array.from(el.options).map(o => o.text.trim())")
            select_meta.append({"index": i, "options": opts})

        prompt = (
            "Solve this Sparx Maths question. For every <select> dropdown listed below, choose the exact option text that completes the answer.\n"
            "The extracted page text is authoritative for the question; use the screenshot for any diagram or layout context. "
            "Every option must be copied exactly from that dropdown's options list — never invent an option.\n"
            f"Dropdowns on screen: {json.dumps(select_meta)}\n"
            'Return ONLY valid JSON: {"selections": [{"index": 0, "option": "<exact option text>"}], "summary": "<short summary>"}'
        )
        dropdown_images = [shot for shot in (question_shot, ui_shot) if shot]
        raw = await self._ask_gemini_vision_async(
            page, dropdown_images, prompt, thinking_level="low", crop_box=crop_box, status_label="Choosing dropdown..."
        )
        data = self._parse_json_response(raw)
        if not data or not isinstance(data.get("selections"), list):
            return False

        picked_vals = []
        for sel in data["selections"]:
            idx = int(sel.get("index", 0))
            opt = str(sel.get("option", "")).strip()
            if 0 <= idx < count and opt:
                try:
                    await selects.nth(idx).select_option(label=opt)
                    picked_vals.append(opt)
                except Exception:
                    try:
                        await selects.nth(idx).select_option(value=opt)
                        picked_vals.append(opt)
                    except Exception:
                        pass
        return " | ".join(picked_vals) if picked_vals else False

    async def _execute_mouse_actions(self, page, actions, clip=None):
        if not actions:
            return False

        def _xy(pt):
            if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                return float(pt[0]), float(pt[1])
            if isinstance(pt, dict) and "x" in pt and "y" in pt:
                return float(pt["x"]), float(pt["y"])
            return None

        await self._set_hud_visible(page, False)
        acted = False
        try:
            for act in actions[:24]:
                await self._wait_if_paused(page)
                if self.terminate_requested:
                    break
                atype = str(act.get("type", "")).lower().strip()

                if atype == "move":
                    pt = _xy(act.get("to") or act.get("at"))
                    if pt:
                        await self._mouse_move(page, pt[0], pt[1], clip=clip)
                        acted = True

                elif atype == "click":
                    pt = _xy(act.get("at") or act.get("to"))
                    if pt:
                        await self._mouse_click(page, pt[0], pt[1], clicks=1, clip=clip)
                        acted = True

                elif atype in ("dblclick", "double_click"):
                    pt = _xy(act.get("at") or act.get("to"))
                    if pt:
                        await self._mouse_click(page, pt[0], pt[1], clicks=2, clip=clip)
                        acted = True

                elif atype == "drag":
                    p1 = _xy(act.get("from"))
                    p2 = _xy(act.get("to"))
                    if p1 and p2:
                        await self._mouse_drag(page, p1[0], p1[1], p2[0], p2[1], clip=clip)
                        acted = True

                elif atype in ("type_at", "fill"):
                    pt = _xy(act.get("at") or act.get("to"))
                    txt = str(act.get("text", ""))
                    if pt and txt:
                        await self._type_at_coords(page, pt[0], pt[1], txt, clip=clip)
                        acted = True

                elif atype == "type":
                    txt = str(act.get("text", ""))
                    if txt:
                        await page.keyboard.type(txt, delay=35)
                        await page.wait_for_timeout(120)
                        acted = True

                elif atype == "select":
                    idx = int(act.get("index", 0))
                    opt = str(act.get("option", "")).strip()
                    sel_loc = page.locator("select:visible").nth(idx)
                    if opt:
                        try:
                            await sel_loc.select_option(label=opt)
                            acted = True
                        except Exception:
                            try:
                                await sel_loc.select_option(value=opt)
                                acted = True
                            except Exception:
                                pass

                elif atype == "scroll":
                    dx = float(act.get("dx", 0))
                    dy = float(act.get("dy", 200))
                    await page.mouse.wheel(dx, dy)
                    await page.wait_for_timeout(200)
                    acted = True
        finally:
            await self._set_hud_visible(page, True)

        return acted

    async def _solve_with_mouse(self, page, question_shot, pre_solved_ans, code_key, is_final_retry, extra_note=""):
        saved_summary = pre_solved_ans or "interactive"

        ui_shot, ui_clip, _, saved_pct = await self._capture_targeted_screenshot(page, include_inputs=True)
        dom_info = await self._collect_interactive_dom_map(page, clip=ui_clip)
        if dom_info.get("selectCount", 0) > 0:
            sel_res = await self._handle_select_dropdowns(page, question_shot, ui_shot, crop_box=ui_clip)
            if sel_res:
                saved_summary = sel_res
                ui_shot, ui_clip, _, saved_pct = await self._capture_targeted_screenshot(page, include_inputs=True)
                dom_info = await self._collect_interactive_dom_map(page, clip=ui_clip)

        prev_wrong = self.last_wrong_answer.get(code_key)
        retry_note = (
            f"\nNOTE: A previous attempt answered '{prev_wrong}' and was INCORRECT. Re-solve carefully."
            if prev_wrong else ""
        )
        hint_note = f"\nPreliminary solved answer: {pre_solved_ans}" if pre_solved_ans else ""
        extra_section = f"\n{extra_note}" if extra_note else ""

        for round_idx in range(4):
            await self._wait_if_paused(page)
            if self.terminate_requested:
                break

            if round_idx > 0:
                ui_shot, ui_clip, _, saved_pct = await self._capture_targeted_screenshot(page, include_inputs=True)
                dom_info = await self._collect_interactive_dom_map(page, clip=ui_clip)

            dom_lines = []
            for idx, it in enumerate(dom_info.get("items", [])):
                dom_lines.append(
                    f"[{idx}] {it['tag']} role={json.dumps(it['role'])} drag={it['draggable']} "
                    f"dropSlot={it.get('dropSlot', False)} text={json.dumps(it['text'])} "
                    f"center=(x={it['center'][0]}, y={it['center'][1]}) box={it['box']}"
                )
            dom_text = "\n".join(dom_lines) if dom_lines else "(none detected)"

            shots = [shot for shot in (question_shot, ui_shot) if shot]
            if not shots:
                shots = [ui_shot]
            prompt = (
                "You are an expert Sparx Maths interactive mouse-control solver.\n"
                "Look at the LAST screenshot (the cropped active question & interactive answer workspace) and produce the exact mouse actions "
                "needed to COMPLETE every remaining blank/slot/interaction:\n"
                "- Dragging unit/number/expression cards into dashed drop slots (dropSlot=true)\n"
                "- Clicking inside empty <input> boxes and typing values if any input is still empty\n"
                "- Dragging sliders, plotting points on a grid/graph, shading grid squares, rotating/moving shapes, "
                "matching pairs, ordering tiles, or clicking choice cards.\n"
                f"{hint_note}{retry_note}{extra_section}\n\n"
                "Coordinate system for the LAST screenshot:\n"
                "- [x, y] integers from 0 to 1000, where x=0 is LEFT edge of the LAST screenshot, x=1000 is RIGHT edge, "
                "y=0 is TOP edge, y=1000 is BOTTOM edge.\n"
                "- Use the DOM center coordinates below when targeting cards, drop slots, inputs, or buttons, and read visual [x, y] "
                "from the image when clicking/dragging on grids, graphs, number lines, sliders, or diagrams.\n"
                "- If the screenshot and DOM map disagree on a position, trust the DOM map for listed elements and the screenshot only for unlisted geometry/shape targets.\n"
                "- If an input box ALREADY contains the right number (shown as INPUT value=...), leave it alone and only complete what is missing (like dragging cm² or cm³ into an empty dashed drop slot).\n"
                "- Prefer the fewest high-confidence actions; never re-drag a tile that is already in its correct slot, and do not repeat an action from an earlier round.\n"
                "- Do NOT click 'Submit answer', 'Back', 'Clear', or 'Reset' in your actions (the bot submits after).\n\n"
                f"Detected interactive DOM elements:\n{dom_text}\n\n"
                "Return ONLY valid JSON with this exact schema:\n"
                "{\n"
                '  "answer_summary": "ONLY the final answer value(s) with NO working out or explanation",\n'
                '  "actions": [\n'
                '    {"type": "type_at", "at": [x, y], "text": "3242"},\n'
                '    {"type": "drag", "from": [x1, y1], "to": [x2, y2]},\n'
                '    {"type": "click", "at": [x, y]}\n'
                "  ],\n"
                '  "need_another_look": false\n'
                "}\n"
                'Supported action types: "move" (to), "click" (at), "dblclick" (at), "drag" (from, to), '
                '"type_at" (at, text), "type" (text), "select" (index, option), "scroll" (dx, dy).\n'
                'Set "need_another_look": true ONLY if you need to see the updated screen before doing further actions.'
            )

            lbl = f"Using mouse on {code_key} (step {round_idx + 1})..."
            if is_final_retry:
                raw = await self._ask_gemini_vision_async(
                    page,
                    shots,
                    prompt,
                    thinking_level="high",
                    model_sequence=None,
                    crop_box=ui_clip,
                    crop_saved_pct=saved_pct,
                    status_label=lbl,
                )
            else:
                raw = await self._ask_gemini_vision_async(
                    page,
                    shots,
                    prompt,
                    thinking_level="low",
                    crop_box=ui_clip,
                    crop_saved_pct=saved_pct,
                    status_label=lbl,
                )

            if self.terminate_requested or self._ai_interrupt_flag:
                break

            plan = self._parse_json_response(raw)
            if not plan:
                break

            if plan.get("answer_summary"):
                saved_summary = str(plan["answer_summary"]).strip()

            actions = plan.get("actions") or []
            if not actions:
                break

            await self._execute_mouse_actions(page, actions, clip=ui_clip)
            await self._sleep_interruptible(page, 400)

            if not plan.get("need_another_look"):
                break

        return saved_summary

    async def _click_back_to_question(self, page):
        """Return from the 'Enter number' / keypad sub-screen to the question view without exiting the task."""
        try:
            label = await page.evaluate("""
            (() => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
              const bodyLow = (document.body.innerText || '').toLowerCase();
              const onKeypadSubscreen = (
                bodyLow.includes('enter number') ||
                bodyLow.includes('hide keypad') ||
                bodyLow.includes('show keypad')
              );
              const els = Array.from(document.querySelectorAll('button, a, [role="button"]'));
              for (const el of els) {
                if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el)) continue;
                const r = el.getBoundingClientRect();
                const txt = (el.innerText || '').replace(/[<\\u2039\\u2190\\s]+/g, ' ').trim().toLowerCase();
                if (
                  txt === 'question' ||
                  txt === 'back to question' ||
                  txt === 'view question' ||
                  txt === 'show question' ||
                  txt === 'hide keypad' ||
                  (onKeypadSubscreen && txt === 'back' && r.top >= 90)
                ) {
                  el.setAttribute('data-ts-click', '1');
                  return txt;
                }
              }
              return '';
            })();
            """)
            if label:
                await self._update_hud(page, f"Clicking '{label}' to view question...")
                await self._click_marked_target(page)
                await page.wait_for_timeout(900)
                return True
        except Exception:
            pass
        return False

    async def _detect_question_crop_box(self, page, include_inputs=True):
        """Auto-detect bounding box of the active question container and its corresponding inputs."""
        try:
            box = await page.evaluate("""
            (includeInputs) => {
              const vw = window.innerWidth || 1280;
              const vh = window.innerHeight || 720;
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width >= 4 && r.height >= 4 && r.bottom > 0 && r.right > 0 && r.top < vh && r.left < vw;
              }
              const skipWords = new Set([
                'back', 'back to task list', 'back to tasks', 'back to homework',
                'submit', 'submit answer', 'summary', 'view summary',
                'video support', 'help', 'logout', 'sign out', 'homework', 'my homework'
              ]);

              let minX = vw, minY = vh, maxX = 0, maxY = 0;
              let count = 0;

              function addRect(r) {
                const l = Math.max(0, r.left), t = Math.max(0, r.top);
                const ri = Math.min(vw, r.right), bo = Math.min(vh, r.bottom);
                if (ri - l < 4 || bo - t < 4) return;
                minX = Math.min(minX, l);
                minY = Math.min(minY, t);
                maxX = Math.max(maxX, ri);
                maxY = Math.max(maxY, bo);
                count++;
              }

              // 1. Visual math/diagrams/media inside the main workspace
              const mediaEls = document.querySelectorAll('img, svg, canvas, table, .katex, .katex-display, math, [class*="question" i], [class*="prompt" i], [class*="stimulus" i]');
              for (const el of mediaEls) {
                if (el.closest('#turbosparx-hud, #ts-ai-scan-overlay, header, nav') || !isVis(el)) continue;
                const r = el.getBoundingClientRect();
                if (r.top < 72 && r.height < 60) continue;
                if (r.width > vw * 0.96 && r.height > vh * 0.90) continue;
                if (el.tagName.toLowerCase() === 'svg' && (r.width < 18 || r.height < 18)) continue;
                addRect(r);
              }

              // 2. Meaningful question text blocks inside main content area
              for (const el of document.querySelectorAll('p, h1, h2, h3, h4, li, span, div')) {
                if (el.closest('#turbosparx-hud, #ts-ai-scan-overlay, header, nav') || !isVis(el)) continue;
                if (el.childElementCount > 4) continue;
                const r = el.getBoundingClientRect();
                if (r.top < 78 || r.top > vh - 58) continue;
                if (r.width > vw * 0.94 && r.height > vh * 0.78) continue;
                const txt = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                const low = txt.toLowerCase();
                if (!txt || txt.length < 2 || skipWords.has(low)) continue;
                if (/^[0-9]+[A-Z]$/.test(txt) && r.top < 140) continue;
                addRect(r);
              }

              // 3. Corresponding inputs, keypads, choices, drop slots, sliders
              if (includeInputs) {
                const inputEls = document.querySelectorAll(
                  'input:not([type="hidden"]), textarea, [contenteditable="true"], select, ' +
                  '[draggable="true"], [role="slider"], [role="radio"], [role="checkbox"], [role="option"], ' +
                  '[class*="keypad" i], [class*="slot" i], [class*="drop" i], [class*="choice" i], [class*="option" i], button, [role="button"]'
                );
                for (const el of inputEls) {
                  if (el.closest('#turbosparx-hud, #ts-ai-scan-overlay, header, nav') || !isVis(el)) continue;
                  const r = el.getBoundingClientRect();
                  if (r.top < 80 || r.bottom > vh - 40) continue;
                  if (r.width > vw * 0.95 && r.height > vh * 0.85) continue;
                  const low = (el.innerText || '').replace(/\\s+/g, ' ').trim().toLowerCase();
                  if (skipWords.has(low)) continue;
                  addRect(r);
                }
              }

              if (count === 0) return null;

              const padX = 28;
              const padY = 24;
              const x = Math.max(0, Math.floor(minX - padX));
              const y = Math.max(0, Math.floor(minY - padY));
              const right = Math.min(vw, Math.ceil(maxX + padX));
              const bottom = Math.min(vh, Math.ceil(maxY + padY));
              const w = right - x;
              const h = bottom - y;
              if (w < 220 || h < 120) return null;

              return { x, y, width: w, height: h, vw, vh };
            }
            """, include_inputs)
            return box
        except Exception:
            return None

    async def _capture_targeted_screenshot(self, page, include_inputs=True, force_full=False):
        """
        Capture a targeted element-cropped PNG of just the active question & inputs,
        returning (png_bytes, clip_dict, is_cropped, saved_pct).
        """
        vp = await page.evaluate("() => ({ w: window.innerWidth || 1280, h: window.innerHeight || 720 })")
        full_clip = {"x": 0, "y": 0, "width": float(vp["w"]), "height": float(vp["h"])}

        clip_info = None if force_full else await self._detect_question_crop_box(page, include_inputs=include_inputs)
        await self._set_hud_visible(page, False)
        try:
            if clip_info and clip_info.get("width", 0) >= 220 and clip_info.get("height", 0) >= 120:
                clip = {
                    "x": float(clip_info["x"]),
                    "y": float(clip_info["y"]),
                    "width": float(clip_info["width"]),
                    "height": float(clip_info["height"]),
                }
                area_ratio = (clip["width"] * clip["height"]) / max(1.0, vp["w"] * vp["h"])
                saved_pct = max(0, min(95, round((1.0 - area_ratio) * 100)))
                if area_ratio < 0.90:
                    shot = await page.screenshot(clip=clip)
                    return shot, clip, True, saved_pct
            shot = await page.screenshot(full_page=False)
            return shot, full_clip, False, 0
        finally:
            await self._set_hud_visible(page, True)

    async def _take_clean_screenshot(self, page):
        shot, _, _, _ = await self._capture_targeted_screenshot(page, include_inputs=True, force_full=True)
        return shot

    def _extract_answer(self, answer_text):
        if not answer_text:
            return ""
        original = str(answer_text).strip()
        try:
            fenced = re.sub(r"^```(?:json|text)?\s*|\s*```$", "", original, flags=re.I | re.S).strip()
            if fenced.startswith("{") and fenced.rstrip().endswith("}"):
                obj = self._parse_json_response(fenced)
                if isinstance(obj, dict):
                    for key in ("answer", "final_answer", "final answer", "result", "value", "solution"):
                        candidate = obj.get(key)
                        if candidate not in (None, "", []):
                            cleaned = self._clean_extracted_answer(candidate)
                            if cleaned:
                                return cleaned
        except Exception:
            pass

        # Explicit labelled answers win; several labels usually mean several blanks.
        label_patterns = (
            r"^\s*ANSWER\s*[:=]\s*([^\n\r]+)",
            r"^\s*(?:FINAL\s+ANSWER|FINAL|RESULT|SOLUTION)\s*[:=]\s*([^\n\r]+)",
        )
        matches = []
        for pattern in label_patterns:
            matches = [m.strip() for m in re.findall(pattern, original, re.I | re.M) if m.strip()]
            if matches:
                break
        if not matches:
            # Inline labelled answers such as "**Answer:** 12", "The answer is 3.5"
            # or "x = 4. Answer: 4". Stop before a sentence break.
            inline = re.findall(
                r"\b(?:final\s+answer|answer|result|solution)\s*(?:is|=|:)\s*([^\n\r]+?)(?:\.(?:\s|$)|$)",
                original, re.I | re.M,
            )
            matches = [m.strip() for m in inline if m.strip()]
        if matches:
            cleaned = [self._clean_extracted_answer(m) for m in matches]
            cleaned = [m for m in cleaned if m]
            if not cleaned:
                return ""
            if len(cleaned) == 1:
                return cleaned[0]
            last = cleaned[-1]
            last_squash = re.sub(r"\s+", "", last).lower()
            if all(re.sub(r"\s+", "", m).lower() in last_squash for m in cleaned[:-1]):
                return last
            unique = []
            for m in cleaned:
                if m not in unique:
                    unique.append(m)
            return " | ".join(unique)

        # Fallback for concise unlabelled replies: \\boxed{...} or a short final line.
        boxed = self._extract_latex_boxed(original)
        if boxed:
            return self._clean_extracted_answer(boxed)
        lines = [ln.strip() for ln in original.splitlines() if ln.strip()]
        if not lines:
            return ""
        last_line = lines[-1]
        if len(original) <= 160 and len(lines) == 1:
            return self._clean_extracted_answer(last_line)
        if len(last_line) <= 120 and not re.match(r"^(?:step|explanation|note|therefore|so|thus|hence)\b", last_line, re.I):
            return self._clean_extracted_answer(re.sub(r"^(?:so|thus|therefore|hence)\s*,?\s*", "", last_line, flags=re.I))
        return ""

    def _extract_latex_boxed(self, text):
        """Return the last \\boxed{...} payload, supporting nested braces."""
        if not text:
            return ""
        payload = ""
        pos = 0
        while True:
            idx = text.find("\\boxed", pos)
            if idx < 0:
                break
            i = idx + len("\\boxed")
            while i < len(text) and text[i].isspace():
                i += 1
            if i >= len(text) or text[i] != "{":
                pos = idx + len("\\boxed")
                continue
            depth = 0
            j = i
            while j < len(text):
                ch = text[j]
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        payload = text[i + 1:j]
                        break
                j += 1
            pos = j + 1 if j < len(text) else len(text)
        return payload

    def _clean_extracted_answer(self, value):
        """Normalise markdown/LaTeX wrappers around a parsed model answer."""
        s = str(value or "").strip()
        s = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", s).strip()
        if "\\boxed" in s:
            payload = self._extract_latex_boxed(s)
            if payload:
                s = payload.strip()
        s = s.strip("*_` ").strip()
        s = re.sub(r"^\\\((.+)\\\)$", r"\1", s).strip()
        s = re.sub(r"^\\\[(.+)\\\]$", r"\1", s).strip()
        s = re.sub(r"^\$(.+)\$$", r"\1", s).strip()
        s = re.sub(r"\\text\s*\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\(?:left|right)\b", "", s)
        # Convert simple LaTeX fractions/mixed numbers to plain entry form.
        for _ in range(4):
            s = re.sub(
                r"(\d+)\s*\\(?:d|t)?frac\s*\{\s*(\d+)\s*\}\s*\{\s*(\d+)\s*\}",
                lambda m: f"{int(m.group(1)) * int(m.group(3)) + int(m.group(2))}/{m.group(3)}",
                s,
            )
            s = re.sub(r"\\(?:d|t)?frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"\1/\2", s)
        s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"sqrt(\1)", s)
        s = s.replace("\\,", " ").replace("\\;", " ").replace("\\!", "").strip()
        s = s.strip('"').strip()
        s = re.sub(r"\s*\|\s*", " | ", s)
        s = re.sub(r"[ \t]+", " ", s)
        return s.strip()

    def _extract_unit(self, answer_text):
        if not answer_text:
            return ""
        try:
            fenced = re.sub(r"^```(?:json|text)?\s*|\s*```$", "", str(answer_text).strip(), flags=re.I | re.S).strip()
            if fenced.startswith("{") and fenced.rstrip().endswith("}"):
                obj = self._parse_json_response(fenced)
                if isinstance(obj, dict) and isinstance(obj.get("unit"), str):
                    u = self._clean_extracted_answer(obj["unit"])
                    if u.lower() in ("", "none", "n/a", "not applicable", "-", "--"):
                        return ""
                    return u
        except Exception:
            pass
        matches = re.findall(r"^\s*UNITS?\s*[:=]\s*([^\n\r]+)", answer_text, re.I | re.M)
        if matches:
            u = self._clean_extracted_answer(matches[-1])
            if u.lower() in ("none", "n/a", "not applicable", "-", "--"):
                return ""
            return u
        return ""

    def _looks_like_missing_question(self, raw_text, extracted_ans):
        low = (raw_text or "").lower()
        phrases = (
            "no maths question",
            "no math question",
            "no question visible",
            "upload a screenshot",
            "include the question",
            "only the \"enter number\"",
            "only the answer",
            "cannot see the question",
        )
        if any(p in low for p in phrases):
            return True
        if len(extracted_ans) > 80:
            return True
        return False

    async def _solve_question_screen(self, page):
        await self._dismiss_video_support(page)
        await self._detect_current_code(page)
        code_key = self.current_code if self.current_code != "--" else page.url

        if code_key in self.permanently_skipped:
            await self._update_hud(page, f"{code_key} permanently skipped -> moving on...")
            if not await self._advance_or_retry_pills(page):
                await self._exit_task_to_list(page)
            return

        attempts = self.question_attempts.get(code_key, 0) + 1
        self.question_attempts[code_key] = attempts

        if attempts > 4:
            # Never mark a readable homework question as completed or discard it
            # just because one model sequence failed. Reset the local attempt
            # counter and retry with a fresh DOM/screenshot snapshot.
            self.question_attempts[code_key] = 0
            self.failed_first_pass.add(code_key)
            await self._update_hud(page, f"{code_key}: still working — refreshing the question and retrying...")
            await self._sleep_interruptible(page, 2200)
            return

        is_final_retry = attempts >= 3

        try_again = page.locator("button:has-text('Try again'):visible, button:has-text('Second chance'):visible").first
        try:
            if await try_again.is_visible(timeout=400):
                await self._update_hud(page, f"{code_key}: Clicking 'Try again'...")
                await self._safe_click(try_again)
                await page.wait_for_timeout(900)
                await self._dismiss_video_support(page)
        except Exception:
            pass

        answer_btn = page.locator("button:visible, [role='button']:visible, a:visible").filter(
            has_text=re.compile(r"^\s*answer\s*$", re.I)
        ).first

        # Only return from a keypad-only sub-screen; never leave an inline interactive question!
        try:
            if not await answer_btn.is_visible(timeout=350):
                body_pre = (await page.inner_text("body")).lower()
                if "enter number" in body_pre or "hide keypad" in body_pre:
                    await self._click_back_to_question(page)
        except Exception:
            pass

        await self._wait_if_paused(page)
        if self.terminate_requested:
            return
        await self._dismiss_video_support(page)
        await self._set_ai_state(page, "skeleton", f"Code {self.current_code} | Reading question...")
        read_started = time.perf_counter()
        await self._live_log(page, "Reading question from page text", "process")
        question_evidence = await self._extract_visible_question_text(page)
        extracted_text = str(question_evidence.get("text", "") or "").strip()
        has_visual_content = bool(question_evidence.get("visual", False))
        # Text-first: only capture/send a screenshot when the page contains a real
        # diagram/image/canvas or the extracted text is too thin to answer safely.
        needs_screenshot = has_visual_content or len(extracted_text) < 40
        question_shot, q_clip, is_cropped, saved_pct = None, None, False, 0
        question_images = []
        if needs_screenshot:
            await self._set_ai_state(page, "skeleton", f"Code {self.current_code} | Cropping visual question...")
            question_shot, q_clip, is_cropped, saved_pct = await self._capture_targeted_screenshot(page, include_inputs=True)
            question_images = [question_shot]
            await self._live_log(page, f"Visual question detected - crop ready (saved ~{saved_pct}% pixels)" if is_cropped else "Visual question detected - full viewport captured", "success", (time.perf_counter()-read_started)*1000)
            if is_cropped:
                print(f"  [Crop] Targeted question crop saved ~{saved_pct}% pixels.")
        else:
            await self._live_log(page, f"Question read as text ({len(extracted_text)} chars) - screenshot skipped", "success", (time.perf_counter()-read_started)*1000)

        prev_wrong = self.last_wrong_answer.get(code_key)
        retry_note = f"\nNOTE: A previous attempt answered '{prev_wrong}' and was marked INCORRECT. Re-solve carefully from scratch." if prev_wrong else ""

        evidence_mode = (
            "using BOTH the extracted page evidence and the screenshot(s).\n"
            "Treat the extracted text as authoritative for wording, numbers, equations, options, units and input order; use the screenshot to read diagrams, graphs, labels, shading, geometry and layout. "
            "If they appear to disagree, re-read the screenshot and the relevant extracted line before answering.\n"
            if question_images else
            "using ONLY the extracted page text below; this is a text-only question and no screenshot is attached.\n"
            "Read every QUESTION/MATH/TABLE/INPUTS/CHOICES line carefully before solving.\n"
        )
        prompt = (
            "You are an expert Sparx Maths solver. Answer the live question " + evidence_mode +
            "Extraction labels: QUESTION = readable question text, MATH = TeX/MathML equations, TABLE = table rows, VISUAL = diagram/image notes, "
            "INPUTS = answer boxes/keypads/dropdowns in DOM order, CHOICES = clickable option cards, FEEDBACK = live validation or hint messages. "
            "Solve the whole question, including every blank/part. Check the required form (simplest form, rounding, units, sign, fraction vs decimal) and verify the arithmetic. "
            f"{retry_note}\n"
            "Output ONLY 1 or 2 lines in this exact format (no explanation or working):\n"
            "ANSWER: <exact final value(s); if multiple blanks, separate with ' | ' in input order; "
            "if the answer truly needs on-screen dragging/plotting/clicking and no values can be entered, or no question is visible, output ANSWER: INTERACTIVE>\n"
            "UNIT: <required unit if a unit must be selected/dragged/typed like cm, cm^2, cm^3, m, m^2, kg, otherwise none>\n\n"
            "Rules:\n"
            "- NEVER include units like £, $, %, kg, g, m, cm, mm, km, ml, l, °, hours, mins inside the ANSWER: line.\n"
            "- If a fixed symbol like π or a unit is already printed next to an answer box on screen, do NOT repeat it inside that box.\n"
            "- Give fractions as a/b if the question asks for a fraction, otherwise the exact decimal/integer required.\n"
            "- Respect rounding instructions strictly (e.g. 1 d.p., 2 d.p., nearest 1p = 2 d.p., 3 s.f.).\n"
            "- Do not guess: re-check the key numbers from QUESTION/MATH/TABLE before finalising."
        )

        async def run_ai(shot_bytes, box_for_anim, pct_saved, qdata=None):
            images = []
            if shot_bytes:
                images = list(shot_bytes) if isinstance(shot_bytes, (list, tuple)) else [shot_bytes]
            images = [img for img in images if img]
            evidence = qdata if isinstance(qdata, dict) else question_evidence
            if images:
                evidence = dict(evidence)
                evidence["visual"] = True
            if is_final_retry:
                return await self._ask_gemini_vision_async(
                    page,
                    list(images),
                    prompt,
                    thinking_level="high",
                    model_sequence=None,
                    crop_box=box_for_anim,
                    crop_saved_pct=pct_saved,
                    status_label=f"Final try {code_key} (configured model priority)...",
                    question_data=evidence,
                )
            return await self._ask_gemini_vision_async(
                page,
                list(images),
                prompt,
                thinking_level="low",
                crop_box=box_for_anim,
                crop_saved_pct=pct_saved,
                status_label=f"Solving {code_key} ({self.base_model})...",
                question_data=evidence,
            )

        answer_text = await run_ai(question_images, q_clip, saved_pct)
        if self.terminate_requested:
            return
        if self._ai_interrupt_flag:
            self.question_attempts[code_key] = max(0, attempts - 1)
            await self._update_hud(page, f"Interrupted {code_key}; pausing or waiting...")
            return
        if not answer_text and self._last_ai_transient_fail:
            t_count = self.transient_retries.get(code_key, 0) + 1
            self.transient_retries[code_key] = t_count
            if t_count <= 4:
                self.question_attempts[code_key] = max(0, attempts - 1)
                await self._update_hud(page, f"AI provider temporarily unavailable on {code_key} -> retrying...")
                await self._sleep_interruptible(page, 1500)
                return

        parse_started = time.perf_counter()
        final_ans = self._extract_answer(answer_text)
        expected_unit = self._extract_unit(answer_text)
        await self._live_log(page, "Parsed answer" if final_ans else "Answer parser returned no final value", "success" if final_ans else "warning", (time.perf_counter()-parse_started)*1000)

        if self._looks_like_missing_question(answer_text, final_ans):
            went_back = await self._click_back_to_question(page)
            await self._dismiss_video_support(page)
            question_evidence = await self._extract_visible_question_text(page)
            # Fall back to a fresh visual capture when the text-first pass or a crop could not read the question.
            question_shot, q_clip, is_cropped, saved_pct = await self._capture_targeted_screenshot(
                page, include_inputs=True, force_full=(is_cropped and not went_back)
            )
            try:
                if is_cropped:
                    await self._set_hud_visible(page, False)
                    full_question_shot = await page.screenshot(full_page=False, animations="disabled")
                    await self._set_hud_visible(page, True)
                else:
                    full_question_shot = question_shot
            except Exception:
                try: await self._set_hud_visible(page, True)
                except Exception: pass
                full_question_shot = question_shot
            question_images = [full_question_shot, question_shot] if is_cropped else [question_shot]
            answer_text = await run_ai(question_images, q_clip, saved_pct)
            if self.terminate_requested or self._ai_interrupt_flag:
                return
            if not answer_text and self._last_ai_transient_fail:
                t_count = self.transient_retries.get(code_key, 0) + 1
                self.transient_retries[code_key] = t_count
                if t_count <= 4:
                    self.question_attempts[code_key] = max(0, attempts - 1)
                    await self._update_hud(page, f"AI provider temporarily unavailable on {code_key} -> retrying...")
                    await self._sleep_interruptible(page, 1500)
                    return
            final_ans = self._extract_answer(answer_text)
            expected_unit = self._extract_unit(answer_text)

        if self._looks_like_missing_question(answer_text, final_ans):
            final_ans = ""

        clean_ans = final_ans.replace("£", "").replace("$", "").strip()
        is_interactive_hint = clean_ans.upper() == "INTERACTIVE"

        has_answer_btn = False
        try:
            has_answer_btn = await answer_btn.is_visible(timeout=500)
        except Exception:
            pass

        if not clean_ans and not has_answer_btn:
            dom_probe = await self._collect_interactive_dom_map(page)
            if not dom_probe.get("items"):
                await self._update_hud(page, f"Could not read {code_key}; preparing a fresh question capture...")
                self.failed_first_pass.add(code_key)
                self.question_attempts[code_key] = min(self.question_attempts.get(code_key, 0), 3)
                await self._update_hud(page, f"{code_key}: no reliable question snapshot yet — retrying instead of guessing...")
                await self._sleep_interruptible(page, 1800)
                return

        if clean_ans and not is_interactive_hint:
            unit_lbl = f" ({expected_unit})" if expected_unit else ""
            await self._update_hud(page, f"Solved {code_key}: {clean_ans}{unit_lbl}")

        await self._dismiss_video_support(page)

        if has_answer_btn:
            try:
                await self._update_hud(page, f"Opening answer workspace for {code_key}...")
                await self._safe_click(answer_btn)
                await page.wait_for_timeout(900)
            except Exception:
                pass

        if self.cfg["delay_sec"] > 0:
            await self._sleep_interruptible(page, self.cfg["delay_sec"] * 1000)
        await self._wait_if_paused(page)
        if self.terminate_requested:
            return

        visible_inputs = page.locator(
            "input:visible:not([type='hidden']):not([disabled]), "
            "textarea:visible:not([disabled]), "
            "[contenteditable='true']:visible"
        )
        input_count = await visible_inputs.count()
        has_keypad_digits = await self._has_onscreen_keypad(page)
        dom_info = await self._collect_interactive_dom_map(page)

        if is_interactive_hint:
            clean_ans = ""

        stripped_unit_ans = re.sub(
            r"\s*(kg|g|mg|cm|mm|km|m|ml|l|%|hours?|hrs?|mins?|minutes?|secs?|seconds?|degrees?)(?:\s*[²³^23]+)?\s*$",
            "",
            clean_ans,
            flags=re.I,
        ).strip()

        saved_val = clean_ans

        if (input_count > 0 or has_keypad_digits) and not clean_ans:
            workspace_evidence = await self._extract_visible_question_text(page)
            ws_text = str(workspace_evidence.get("text", "") or "").strip()
            ws_images = []
            ws_clip, ws_saved_pct = q_clip, saved_pct
            if bool(workspace_evidence.get("visual", False)) or len(ws_text) < 40:
                ui_shot, ws_clip, _, ws_saved_pct = await self._capture_targeted_screenshot(page, include_inputs=True)
                full_ws_shot = None
                try:
                    await self._set_hud_visible(page, False)
                    full_ws_shot = await page.screenshot(full_page=False, animations="disabled")
                except Exception:
                    full_ws_shot = None
                finally:
                    try: await self._set_hud_visible(page, True)
                    except Exception: pass
                ws_images = [shot for shot in (full_ws_shot, ui_shot) if shot]
            re_raw = await run_ai(ws_images, ws_clip, ws_saved_pct, qdata=workspace_evidence)
            if self.terminate_requested:
                return
            if not re_raw and self._last_ai_transient_fail:
                t_count = self.transient_retries.get(code_key, 0) + 1
                self.transient_retries[code_key] = t_count
                if t_count <= 4:
                    self.question_attempts[code_key] = max(0, attempts - 1)
                    await self._update_hud(page, f"AI provider temporarily unavailable on {code_key} -> retrying...")
                    await page.wait_for_timeout(1500)
                    return
            clean_ans = self._extract_answer(re_raw).replace("£", "").replace("$", "").strip()
            if not expected_unit:
                expected_unit = self._extract_unit(re_raw)
            if clean_ans.upper() == "INTERACTIVE":
                clean_ans = ""
            stripped_unit_ans = re.sub(
                r"\s*(kg|g|mg|cm|mm|km|m|ml|l|%|hours?|hrs?|mins?|minutes?|secs?|seconds?|degrees?)(?:\s*[²³^23]+)?\s*$",
                "",
                clean_ans,
                flags=re.I,
            ).strip()

        # 1. Fill text/numeric input boxes or on-screen keypad
        if input_count > 0 and clean_ans:
            clean_num = stripped_unit_ans.replace("%", "").strip()
            parts = [p.strip() for p in clean_num.split("|")]
            for idx in range(min(input_count, len(parts))):
                await self._type_via_keypad_or_keyboard(page, visible_inputs.nth(idx), parts[idx])
            saved_val = clean_num
        elif has_keypad_digits and clean_ans:
            clean_num = stripped_unit_ans.replace("%", "").strip()
            for ch in clean_num:
                if ch == "|":
                    continue
                ok = await self._click_keypad_key(page, ch)
                if not ok:
                    await page.keyboard.type(ch, delay=40)
                await page.wait_for_timeout(90)
            saved_val = clean_num

        # 2. Also handle interactive elements (drag/drop slots, unit tiles, sliders, grids, dropdowns, choice cards)
        needs_interactive = (
            dom_info.get("hasDraggableOrCanvas")
            or dom_info.get("hasDropSlots")
            or dom_info.get("selectCount", 0) > 0
            or (input_count == 0 and not has_keypad_digits)
        )

        if needs_interactive and question_shot is None:
            # Interactive/mouse solving needs a screenshot even when the first solve was text-only.
            try:
                question_shot, _, _, _ = await self._capture_targeted_screenshot(page, include_inputs=True)
            except Exception:
                question_shot = None

        if needs_interactive:
            clicked_simple_choice = False
            if (
                input_count == 0
                and not has_keypad_digits
                and clean_ans
                and not dom_info.get("hasDraggableOrCanvas")
                and not dom_info.get("hasDropSlots")
                and dom_info.get("selectCount", 0) == 0
            ):
                clicked_simple_choice = await self._click_choice_by_text(page, clean_ans)
                saved_val = clean_ans

            if not clicked_simple_choice:
                hint_for_mouse = clean_ans
                if expected_unit:
                    hint_for_mouse = f"{clean_ans} | Unit: {expected_unit}" if clean_ans else f"Unit: {expected_unit}"
                mouse_summary = await self._solve_with_mouse(
                    page, question_shot, hint_for_mouse, code_key, is_final_retry
                )
                if self.terminate_requested:
                    return
                if not saved_val or input_count == 0:
                    saved_val = mouse_summary
                elif mouse_summary and mouse_summary != clean_ans and mouse_summary != "interactive":
                    saved_val = f"{saved_val} {mouse_summary}".strip()

        await page.wait_for_timeout(450)

        submit_btn = page.locator("button:visible, [role='button']:visible, a:visible").filter(
            has_text=re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|mark(?:\s+answer)?|verify(?:\s+answer)?|enter)\s*$", re.I)
        ).first

        # 3. Verify Submit is actually enabled before submitting; if still disabled, run mouse recovery
        for fix_try in range(2):
            if self.terminate_requested:
                break
            try:
                sub_vis = await submit_btn.is_visible(timeout=400)
            except Exception:
                sub_vis = False

            if not sub_vis or await self._is_button_enabled(submit_btn):
                break

            await self._update_hud(page, f"Submit still disabled on {code_key} -> completing interactive slots...")
            hint_for_mouse = f"{clean_ans} {expected_unit}".strip()
            fix_summary = await self._solve_with_mouse(
                page,
                question_shot,
                hint_for_mouse,
                code_key,
                is_final_retry,
                extra_note=(
                    "CRITICAL: The 'Submit answer' button is currently DISABLED because part of the answer is still missing "
                    "(e.g. an empty dashed drop slot, an unfilled input, an unclicked card/option, or an unmoved point/slider). "
                    "Inspect what is still empty or unplaced on the LAST screenshot and perform the exact mouse drag/click/type_at actions to finish it."
                ),
            )
            if fix_summary and fix_summary != "interactive":
                saved_val = fix_summary
            await page.wait_for_timeout(450)

        url_before = page.url
        submitted_ok = False
        submit_started = time.perf_counter()
        try:
            if await submit_btn.is_visible(timeout=1000):
                if await self._is_button_enabled(submit_btn):
                    await self._update_hud(page, "Submitting answer...")
                    submitted_ok = await self._safe_click(submit_btn, allow_force=False)
                else:
                    await self._update_hud(page, f"{code_key} is incomplete; retrying the interactive answer workspace...")
            elif input_count > 0 or has_keypad_digits:
                await page.keyboard.press("Enter")
                submitted_ok = True
        except Exception:
            if input_count > 0 or has_keypad_digits:
                await page.keyboard.press("Enter")
                submitted_ok = True

        if not submitted_ok:
            self.failed_first_pass.add(code_key)
            await self._update_hud(page, f"{code_key}: answer workspace incomplete — retrying this question")
            await self._sleep_interruptible(page, 1200)
            return

        submit_latency_ms = (time.perf_counter() - submit_started) * 1000
        await self._live_log(page, f"Submitted {code_key}", "request", submit_latency_ms)
        await page.wait_for_timeout(1800)

        was_video_popup = await self._dismiss_video_support(page)

        body_after = ""
        try:
            body_after = (await page.inner_text("body")).lower()
        except Exception:
            pass

        pills_after = await self._get_top_pills(page)
        pill_turned_green = any(p["code"] == code_key and p["isGreenDone"] for p in pills_after)
        still_active_not_green = any(p["code"] == code_key and p["isActive"] and not p["isGreenDone"] for p in pills_after)

        is_success_banner = any(
            k in body_after
            for k in ("correct!", "great work", "well done", "next question", "bookwork check", "view summary")
        )
        url_advanced = (page.url != url_before) and ("/student/homework" not in page.url.lower())

        still_on_same_question = False
        try:
            still_on_same_question = (
                await submit_btn.is_visible(timeout=200)
                or await try_again.is_visible(timeout=150)
                or await answer_btn.is_visible(timeout=150)
            )
        except Exception:
            pass

        got_wrong = (
            not is_success_banner
            and not pill_turned_green
            and not url_advanced
            and (
                was_video_popup
                or "incorrect" in body_after
                or "try again" in body_after
                or "not quite" in body_after
                or still_on_same_question
                or still_active_not_green
            )
        )

        # If Sparx shows a post-answer Continue button (right or wrong screen), click it
        clicked_continue = await self._click_continue_if_present(page)

        if got_wrong:
            self.last_wrong_answer[code_key] = saved_val
            self.failed_first_pass.add(code_key)
            await self._update_hud(page, f"{code_key} was marked incorrect — recalculating and queuing another attempt...")
            if not clicked_continue:
                await self._advance_or_retry_pills(page)
        else:
            if self.track_bookwork and self.current_code and self.current_code != "--" and saved_val:
                self._save_bookwork(self.current_code, saved_val)
            self.failed_first_pass.discard(code_key)
            self.permanently_skipped.discard(code_key)
            self.last_wrong_answer.pop(code_key, None)
            await self._live_log(page, f"Answer accepted for {code_key}", "success")
            self.solved += 1
            self.session_solved += 1
            self._save_session()
            await self._update_hud(page, f"Submitted {code_key}! ({self.solved} solved)")

    async def _get_bookwork_option_candidates(self, page):
        """Return visible clickable Bookwork Check option cards with KaTeX-cleaned text and centers."""
        try:
            return await page.evaluate("""
            (() => {
              const vw = window.innerWidth || 1280;
              const vh = window.innerHeight || 720;
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width >= 20 && r.height >= 20 && r.bottom > 0 && r.right > 0 && r.top < vh && r.left < vw;
              }
              function cleanCardText(el) {
                const clone = el.cloneNode(true);
                clone.querySelectorAll('.katex-mathml, annotation').forEach(n => n.remove());
                clone.querySelectorAll('.mfrac').forEach(frac => {
                  const raw = (frac.innerText || '').split(/\\n+/).map(s => s.trim()).filter(Boolean);
                  if (raw.length >= 2) {
                    frac.replaceWith(document.createTextNode(raw[0] + '/' + raw[raw.length - 1]));
                  }
                });
                let txt = (clone.innerText || clone.textContent || '').trim();
                txt = txt.replace(/\\u2212/g, '-').replace(/\\u00d7/g, '*').replace(/\\u00f7/g, '/');
                txt = txt.replace(/\\s+/g, ' ').trim();
                return txt;
              }

              const skipWords = new Set([
                'submit', 'submit answer', 'check', 'check answer', 'confirm',
                'continue', 'back', 'cancel', 'help', 'homework', 'my homework',
                'retry question', 'start question', 'got it', 'skip'
              ]);

              const rawEls = Array.from(document.querySelectorAll(
                'button, [role="button"], [role="radio"], [role="option"], label, [class*="option" i], [class*="choice" i], [class*="answer" i] div'
              ));
              const items = [];
              const seenBoxes = [];
              for (const el of rawEls) {
                if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el)) continue;
                const r = el.getBoundingClientRect();
                if (r.top < 110 || r.top > vh - 70) continue;
                if (r.width > vw * 0.78 || r.height > 200) continue;
                const s = window.getComputedStyle(el);
                const isClickable = (
                  el.matches('button, [role="button"], [role="radio"], [role="option"], label') ||
                  s.cursor === 'pointer'
                );
                if (!isClickable) continue;
                if (el.querySelector('button, [role="button"], [role="radio"]')) continue;

                const txt = cleanCardText(el);
                const low = txt.toLowerCase();
                if (!txt || skipWords.has(low)) continue;
                if (low.includes("didn't write") || low.includes('did not write') || low.includes('not sure')) continue;

                const cx = Math.round(((r.left + r.width / 2) / vw) * 1000);
                const cy = Math.round(((r.top + r.height / 2) / vh) * 1000);
                if (seenBoxes.some(b => Math.abs(b.cx - cx) < 25 && Math.abs(b.cy - cy) < 20)) continue;
                seenBoxes.push({ cx, cy });

                items.push({
                  text: txt,
                  center: [cx, cy]
                });
              }
              return items;
            })();
            """)
        except Exception:
            return []

    async def _click_bookwork_option(self, page, saved_answer):
        """Match saved_answer against visible Bookwork Check option cards (KaTeX-aware)."""
        if not saved_answer:
            return False

        def norm(s):
            s = (s or "").replace("\u2212", "-").replace("\u00d7", "*").replace("\u00f7", "/").replace("\u00a3", "").replace("$", "")
            return re.sub(r"\s+", "", s).strip().lower()

        candidates = await self._get_bookwork_option_candidates(page)
        if not candidates:
            return await self._click_choice_by_text(page, saved_answer)

        raw_parts = [p.strip() for p in re.split(r"\s*\|\s*", saved_answer) if p.strip()]
        targets = [saved_answer] + raw_parts
        no_unit = re.sub(
            r"\s*(kg|g|mg|cm|mm|km|m|ml|l|%|hours?|hrs?|mins?|minutes?|secs?|seconds?|degrees?)(?:\s*[\u00b2\u00b3^23]+)?\s*$",
            "", saved_answer, flags=re.I
        ).strip()
        if no_unit and no_unit != saved_answer:
            targets.append(no_unit)

        norm_targets = [norm(t) for t in targets if norm(t)]

        for c in candidates:
            cn = norm(c["text"])
            if cn in norm_targets:
                await self._mouse_click(page, c["center"][0], c["center"][1], clicks=1)
                return True

        for c in candidates:
            cn = norm(c["text"])
            if len(cn) < 2:
                continue
            for nt in norm_targets:
                if len(nt) >= 2 and (cn == nt or (len(nt) >= 3 and (cn in nt or nt in cn))):
                    await self._mouse_click(page, c["center"][0], c["center"][1], clicks=1)
                    return True

        return await self._click_choice_by_text(page, saved_answer)

    async def _click_bookwork_submit(self, page):
        """Find and click the Submit/Check button on a Bookwork Check screen."""
        submit_loc = page.locator(
            "button:visible, [role='button']:visible"
        ).filter(has_text=re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|confirm)\s*$", re.I)).first

        try:
            if await submit_loc.is_visible(timeout=800):
                for _ in range(4):
                    if await self._is_button_enabled(submit_loc):
                        await self._update_hud(page, "Submitting Bookwork Check...")
                        return await self._safe_click(submit_loc)
                    await page.wait_for_timeout(200)
        except Exception:
            pass
        return False

    async def _handle_bookwork_check(self, page):
        """Answer a Bookwork Check from saved verified work or the live question UI."""
        await self._update_hud(page, "Bookwork check detected — reading the actual question...")
        try:
            body = await page.inner_text("body")
        except Exception:
            body = ""

        submit_btn_probe = page.locator(
            "button:visible, [role='button']:visible"
        ).filter(has_text=re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|confirm)\s*$", re.I)).first
        after_btn = page.locator(
            "button:has-text('Continue'):visible, "
            "button:has-text('Start question'):visible, "
            "button:has-text('Retry question'):visible, "
            "button:has-text('Got it'):visible, a:has-text('Continue'):visible"
        ).first
        try:
            has_submit = await submit_btn_probe.is_visible(timeout=250)
        except Exception:
            has_submit = False
        if not has_submit:
            try:
                if await after_btn.is_visible(timeout=350):
                    await self._update_hud(page, "Continuing past the Bookwork Check introduction...")
                    await self._safe_click(after_btn)
                    await page.wait_for_timeout(1000)
                    return
            except Exception:
                pass

        match = re.search(r"bookwork(?:\s+code)?\s*[:\-]?\s*([0-9]+[A-Z])\b", body, re.I)
        if not match:
            match = re.search(r"\b([0-9]+[A-Z])\b", body)
        code = match.group(1).upper() if match else None
        saved_answer = self.bookwork.get(code) if (self.track_bookwork and code and code not in self.bookwork_rejected) else None
        matched = False
        answer_used = ""

        input_box = page.locator(
            "input:visible:not([type='hidden']):not([disabled]), textarea:visible:not([disabled]), [contenteditable='true']:visible"
        ).first

        # Reuse a previously verified answer for this exact bookwork code.
        if saved_answer:
            await self._update_hud(page, f"Bookwork {code}: using saved verified answer")
            try:
                if await input_box.is_visible(timeout=350):
                    matched = await self._type_via_keypad_or_keyboard(page, input_box, saved_answer)
            except Exception:
                pass
            if not matched:
                matched = await self._click_bookwork_option(page, saved_answer)
            if matched:
                answer_used = saved_answer

        # If no saved mapping exists (or it did not match the visible options),
        # solve the Bookwork Check itself from the live page and screenshot.
        if not matched:
            shot, bw_clip, was_cropped, bw_saved = await self._capture_targeted_screenshot(page, include_inputs=True)
            try:
                full_shot = await page.screenshot(full_page=False, animations="disabled") if was_cropped else shot
            except Exception:
                full_shot = shot
            bw_evidence = await self._extract_visible_question_text(page)
            bw_options = await self._get_bookwork_option_candidates(page)
            option_texts = [c["text"] for c in bw_options][:20]
            prompt = (
                "This is the live Sparx Maths Bookwork Check. Solve the mathematical question shown in the UI itself. "
                "The extracted page text and option list below are authoritative for wording, numbers, equations and options; "
                "use the screenshot to read diagrams, labels, layout and any visual detail.\n"
                f"Visible option cards: {json.dumps(option_texts)}\n"
                "Do not guess and do not choose a random option. If it is multiple choice, return the exact visible option text. "
                "If it needs a number or expression, return the exact value in simplest form and respect the stated rounding/units.\n"
                "Return ONLY these lines:\nANSWER: <final answer>\nOPTION: <exact option text, or none>\nUNIT: <unit required, or none>"
            )
            raw = await self._ask_gemini_vision_async(
                page,
                [full_shot, shot] if was_cropped else [shot],
                prompt,
                thinking_level="medium",
                crop_box=bw_clip,
                crop_saved_pct=bw_saved,
                status_label=f"Solving Bookwork {code or 'Check'}...",
                question_data=bw_evidence,
            )
            answer = self._extract_answer(raw).strip()
            option_match = re.search(r"^\s*OPTION\s*:\s*(.+)$", raw or "", re.I | re.M)
            option_text = self._clean_extracted_answer(option_match.group(1)) if option_match else ""
            if option_text.lower() in ("none", "n/a", "not applicable"):
                option_text = ""
            if answer and answer.upper() != "INTERACTIVE":
                # Prefer matching against the visible option cards, then plain choice text.
                if option_text:
                    matched = await self._click_bookwork_option(page, option_text)
                if not matched and option_text:
                    matched = await self._click_choice_by_text(page, option_text)
                if not matched:
                    matched = await self._click_bookwork_option(page, answer)
                if not matched:
                    matched = await self._click_choice_by_text(page, answer)
                if not matched:
                    try:
                        if await input_box.is_visible(timeout=350):
                            matched = await self._type_via_keypad_or_keyboard(page, input_box, answer)
                    except Exception:
                        pass
                if matched:
                    answer_used = option_text or answer

            # Last resort: ask the visual model to point at the exact option,
            # based on the same actual screenshot and DOM option list.
            if not matched:
                option_prompt = (
                    "Solve the visible Sparx Maths Bookwork Check. Identify which visible option is mathematically correct. "
                    "Use all labels and the screenshot; never guess. Return ONLY JSON: "
                    '{"click":[x,y],"answer":"short answer","confidence":"high|medium|low"}. '
                    "Coordinates are 0..1000 relative to the LAST screenshot."
                )
                raw_pos = await self._ask_gemini_vision_async(
                    page,
                    [full_shot, shot] if was_cropped else [shot],
                    option_prompt,
                    thinking_level="high",
                    crop_box=bw_clip,
                    crop_saved_pct=bw_saved,
                    status_label=f"Matching the solved Bookwork answer {code or ''}...",
                    question_data=bw_evidence,
                )
                pos_data = self._parse_json_response(raw_pos)
                confidence = str((pos_data or {}).get("confidence", "")).lower()
                click = (pos_data or {}).get("click")
                if confidence in ("high", "medium") and isinstance(click, (list, tuple)) and len(click) >= 2:
                    try:
                        matched = await self._mouse_click(page, click[0], click[1], clicks=1, clip=bw_clip)
                        answer_used = str((pos_data or {}).get("answer", "Bookwork option"))
                    except Exception:
                        matched = False

        if not matched:
            await self._update_hud(page, f"Bookwork {code or 'Check'}: no reliable answer identified — leaving it open to retry")
            await self._sleep_interruptible(page, 1800)
            return

        await page.wait_for_timeout(250)
        try:
            submitted = await self._click_bookwork_submit(page)
        except Exception:
            submitted = False
        if not submitted:
            await self._update_hud(page, "Bookwork answer selected; waiting for the submit control to become available")
            await page.wait_for_timeout(600)
            return

        await page.wait_for_timeout(1200)
        result_body = ""
        try: result_body = (await page.inner_text("body")).lower()
        except Exception: pass
        check_pills = await self._get_top_pills(page)
        code_is_green = any(p.get("code") == code and p.get("isGreenDone") for p in check_pills) if code else False
        accepted = code_is_green or any(marker in result_body for marker in ("correct!", "great work", "well done", "bookwork check complete"))
        if accepted and code and answer_used and self.track_bookwork:
            self.bookwork_rejected.discard(code)
            self._save_bookwork(code, answer_used)
        elif not accepted:
            if code:
                self.bookwork_rejected.add(code)
            await self._update_hud(page, f"Bookwork {code or 'Check'} was not confirmed correct; the attempted answer will not be reused")
        try:
            if await after_btn.is_visible(timeout=700) and accepted:
                await self._update_hud(page, "Bookwork check accepted — continuing...")
                await self._safe_click(after_btn)
                await page.wait_for_timeout(1000)
        except Exception:
            pass

    async def _click_my_homework_if_needed(self, page):
        """Click the 'My Homework' navigation button/link if we are not on the homework list or active task."""
        try:
            url_low = page.url.lower()
            if "/student/homework" in url_low:
                return False

            marked = await page.evaluate("""
            (() => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
              const norm = s => (s || '').replace(/\\s+/g, ' ').trim().toLowerCase();
              const els = Array.from(document.querySelectorAll('a, button, [role="button"], [role="link"]'));

              let exactMatch = null;
              let containsMatch = null;
              let hwMatch = null;

              for (const el of els) {
                if (el.closest('#turbosparx-hud') || !isVis(el)) continue;
                const t = norm(el.innerText || el.getAttribute('aria-label') || '');
                if (!t || t.length > 70) continue;
                if (t === 'my homework') {
                  exactMatch = el;
                  break;
                }
                if (t.includes('my homework') && !containsMatch) {
                  containsMatch = el;
                }
                if (t === 'homework' && !hwMatch) {
                  hwMatch = el;
                }
              }

              const target = exactMatch || containsMatch || hwMatch;
              if (!target) return '';
              target.setAttribute('data-ts-click', '1');
              return norm(target.innerText || 'my homework');
            })();
            """)

            if marked:
                await self._update_hud(page, f"Clicking '{marked}'...")
                await self._click_marked_target(page)
                await page.wait_for_timeout(1500)
                return True
        except Exception:
            pass
        return False

    async def _handle_end_of_homework_popup(self, page):
        """Click 'Next' and then 'Finish' on the end-of-homework celebration/image popup."""
        try:
            clicked_label = await page.evaluate("""
            (() => {
              function isVis(el) {
                if (!el) return false;
                const s = window.getComputedStyle(el);
                if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false;
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
              }
              function isEnabled(el) {
                if (el.disabled || el.hasAttribute('disabled')) return false;
                if (el.getAttribute('aria-disabled') === 'true') return false;
                const s = window.getComputedStyle(el);
                if (s.pointerEvents === 'none' || parseFloat(s.opacity) < 0.45) return false;
                return true;
              }
              document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));
              const norm = s => (s || '').replace(/[<>\u2039\u203a\u2190\u2192\u2713\u2714\\s]+/g, ' ').trim().toLowerCase();
              const els = Array.from(document.querySelectorAll('button, a, [role="button"]'));

              let nextEl = null;
              let finishEl = null;

              for (const el of els) {
                if (el.closest('#turbosparx-hud') || el.closest('header, nav') || !isVis(el) || !isEnabled(el)) continue;
                const t = norm(el.innerText || el.getAttribute('aria-label') || '');
                if (!t || t.length > 30) continue;
                const inModal = Boolean(el.closest('[role="dialog"], [aria-modal="true"], [class*="modal" i], [class*="dialog" i], [class*="overlay" i], [class*="popup" i]'));
                if (t === 'next') {
                  if (!nextEl || inModal) nextEl = el;
                } else if (t === 'finish') {
                  if (!finishEl || inModal) finishEl = el;
                }
              }

              const target = nextEl || finishEl;
              if (!target) return '';
              target.setAttribute('data-ts-click', '1');
              return norm(target.innerText || '');
            })();
            """)

            if clicked_label:
                await self._update_hud(page, f"End of homework -> clicking '{clicked_label}'...")
                await self._click_marked_target(page)
                await page.wait_for_timeout(1100)
                return True
        except Exception:
            pass
        return False

    async def _prompt_download_session_codes(self, ctx, page):
        """Show a popup asking if the user wants to download this session's bookwork codes as a .txt file."""
        if not self.track_bookwork or not self.session_bookwork:
            return

        txt_content = self._format_session_bookwork_txt()
        ts_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        fname = f"turbosparx_bookwork_codes_{ts_str}.txt"

        dl_dir = Path.home() / "Downloads"
        if not dl_dir.exists():
            dl_dir = ROOT_DIR
        dest_path = dl_dir / fname
        counter = 1
        while dest_path.exists():
            dest_path = dl_dir / f"turbosparx_bookwork_codes_{ts_str}_{counter}.txt"
            counter += 1

        try:
            if page.is_closed():
                page = ctx.pages[0] if ctx.pages else await ctx.new_page()
                await page.goto("about:blank")
        except Exception:
            return

        await self._set_hud_visible(page, False)

        loop = asyncio.get_running_loop()
        done_event = asyncio.Event()
        page.on("close", lambda *_: loop.call_soon_threadsafe(done_event.set))

        def do_save_file():
            dest_path.write_text(txt_content, encoding="utf-8")
            print(f"  [Bookwork Export] Saved session codes to {dest_path}")
            return str(dest_path)

        def do_close_popup():
            loop.call_soon_threadsafe(done_event.set)
            return True

        try:
            await page.expose_function("__ts_save_session_codes", do_save_file)
        except Exception:
            pass
        try:
            await page.expose_function("__ts_close_session_popup", do_close_popup)
        except Exception:
            pass

        title_text = "Homework Complete!" if self.latest_hwk_done else "Session Ended"
        preview_lines = "\n".join(f"{k} = {v}" for k, v in self.session_bookwork.items())
        theme_key = normalize_theme(self.hud_theme, "opencode-dark")
        pal = THEME_MODAL_PALETTES.get(theme_key, THEME_MODAL_PALETTES["opencode-dark"])

        try:
            await page.evaluate("""
            ([titleText, previewText, countNum, pal]) => {
              const old = document.getElementById('ts-dl-modal-backdrop');
              if (old) old.remove();

              const bg = pal.bg;
              const text = pal.text;
              const muted = pal.muted;
              const surface = pal.surface;
              const border = pal.border;
              const btnBg = pal.btnBg;
              const btnText = pal.btnText;
              const accent = pal.accent || '#4ade80';
              const mono = '"Cascadia Mono","SF Mono",Consolas,ui-monospace,monospace';

              const backdrop = document.createElement('div');
              backdrop.id = 'ts-dl-modal-backdrop';
              backdrop.style.cssText = 'position:fixed;inset:0;background:rgba(4,4,6,0.72);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:20px;z-index:2147483647;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;';

              const card = document.createElement('div');
              card.style.cssText = `width:100%;max-width:440px;background:${bg};color:${text};border:1px solid ${border};border-radius:0;box-shadow:0 28px 90px rgba(0,0,0,0.7);padding:24px;display:flex;flex-direction:column;gap:14px;`;

              const h = document.createElement('div');
              h.style.cssText = `font-size:20px;font-weight:600;letter-spacing:-0.03em;padding-bottom:12px;border-bottom:1px solid ${border};`;
              h.innerText = titleText;

              const q = document.createElement('div');
              q.style.cssText = `font-size:13px;color:${muted};line-height:1.55;`;
              q.innerText = `Would you like to download this session's codes? (${countNum} code${countNum === 1 ? '' : 's'} tracked)`;

              const pre = document.createElement('pre');
              pre.style.cssText = `margin:0;padding:12px 14px;border-radius:0;background:${surface};color:${text};border:1px solid ${border};font-family:${mono};font-size:11.5px;line-height:1.6;max-height:190px;overflow-y:auto;white-space:pre-wrap;`;
              pre.innerText = previewText;

              const status = document.createElement('div');
              status.style.cssText = `font-family:${mono};font-size:10px;font-weight:500;letter-spacing:.02em;color:${accent};min-height:16px;`;

              const row = document.createElement('div');
              row.style.cssText = 'display:flex;justify-content:flex-end;gap:8px;margin-top:4px;';

              const skipBtn = document.createElement('button');
              skipBtn.type = 'button';
              skipBtn.innerText = 'No Thanks';
              skipBtn.style.cssText = `border:1px solid ${border};border-radius:0;padding:10px 16px;background:${surface};color:${text};font-size:12.5px;font-weight:500;cursor:pointer;`;
              skipBtn.addEventListener('click', async () => {
                backdrop.remove();
                if (window.__ts_close_session_popup) await window.__ts_close_session_popup();
              });

              const dlBtn = document.createElement('button');
              dlBtn.type = 'button';
              dlBtn.innerText = 'Download .txt';
              dlBtn.style.cssText = `border:1px solid ${btnBg};border-radius:0;padding:10px 18px;background:${btnBg};color:${btnText};font-size:12.5px;font-weight:500;cursor:pointer;`;
              dlBtn.addEventListener('click', async () => {
                dlBtn.disabled = true;
                dlBtn.innerText = 'Saving...';
                try {
                  const savedPath = window.__ts_save_session_codes ? await window.__ts_save_session_codes() : '';
                  status.innerText = savedPath ? ('Saved to ' + savedPath) : 'Downloaded!';
                  dlBtn.innerText = 'Downloaded';
                  setTimeout(async () => {
                    backdrop.remove();
                    if (window.__ts_close_session_popup) await window.__ts_close_session_popup();
                  }, 1400);
                } catch (e) {
                  status.style.color = '#f87171';
                  status.innerText = 'Could not save file.';
                  dlBtn.disabled = false;
                  dlBtn.innerText = 'Download .txt';
                }
              });

              row.appendChild(skipBtn);
              row.appendChild(dlBtn);
              card.appendChild(h);
              card.appendChild(q);
              card.appendChild(pre);
              card.appendChild(status);
              card.appendChild(row);
              backdrop.appendChild(card);
              document.body.appendChild(backdrop);
            }
            """, [title_text, preview_lines, len(self.session_bookwork), pal])

            # The completion dialog can stay open for several minutes while a
            # student chooses whether to export their session codes. Closing the
            # browser must still stop TurboSparx immediately, rather than
            # leaving this coroutine waiting for the full 5-minute timeout.
            deadline = asyncio.get_running_loop().time() + 300.0
            while not done_event.is_set() and not page.is_closed() and not self.terminate_requested:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    break
                try:
                    await asyncio.wait_for(done_event.wait(), timeout=min(0.5, remaining))
                except asyncio.TimeoutError:
                    continue
        except Exception:
            pass

    async def _launch_browser(self, pw):
        target_dsf = get_target_device_scale_factor()
        _, _, work_w, work_h = get_windows_work_area()
        dip_w = max(900, int(work_w / target_dsf))
        dip_h = max(650, int(work_h / target_dsf))
        browser_id = self.cfg.get("browser_id", "chromium")
        browser_path = self.cfg.get("browser_path")
        print(f"  [i] Browser: {browser_id} · scale {target_dsf} · work area {work_w}x{work_h}.")
        add_live_log(f"Browser selected · {browser_id}", "success")
        if browser_id == "firefox":
            firefox_options = {"headless": False, "slow_mo": 50, "args": ["--new-window"]}
            if browser_path:
                firefox_options["executable_path"] = browser_path
            return await pw.firefox.launch(**firefox_options)
        args = ["--start-maximized", "--window-position=0,0", f"--window-size={dip_w},{dip_h}", f"--force-device-scale-factor={target_dsf}"]
        base = {"headless":False,"slow_mo":50,"args":args,"chromium_sandbox":True,"ignore_default_args":["--no-sandbox"]}
        channel = browser_playwright_channel(browser_id, browser_path)
        if channel:
            base["channel"] = channel
        attempts=[]
        if browser_path: attempts.append({"executable_path":browser_path,**base})
        attempts.append(base)
        no_sandbox={k:v for k,v in base.items() if k not in ("chromium_sandbox","ignore_default_args")}
        if browser_path: attempts.append({"executable_path":browser_path,**no_sandbox})
        attempts.append(no_sandbox)
        last_err=None
        for opts in attempts:
            try: return await pw.chromium.launch(**opts)
            except Exception as exc: last_err=exc
        raise last_err

    async def run(self):
        async with async_playwright() as pw:
            if keyboard:
                def on_global_terminate():
                    print("\n[Stop] Ctrl+O pressed! Stopping after current step...")
                    self.terminate_requested = True

                def on_global_pause():
                    now = time.monotonic()
                    if now - self._last_hotkey_ts < 0.4:
                        return
                    self._last_hotkey_ts = now
                    self.paused = not self.paused
                    print(f"\n[{'Paused' if self.paused else 'Resumed'}] Alt+H pressed.")

                try:
                    keyboard.add_hotkey("ctrl+o", on_global_terminate)
                    keyboard.add_hotkey("alt+h", on_global_pause)
                    print("  [i] Global Alt+H (pause) & Ctrl+O (stop) shortcuts activated.")
                except Exception as e:
                    print(f"  [!] Keyboard hook skipped: {e}")

            try:
                browser = await self._launch_browser(pw)
            except BaseException:
                # Hotkey hooks are global OS hooks. Always release them even if
                # the selected browser fails before the session try/finally.
                if keyboard:
                    try:
                        keyboard.unhook_all()
                    except Exception:
                        pass
                raise
            ctx = None
            page = None
            try:
                # Browser disconnection is also a stop request. The page close
                # event below covers normal window closure; disconnected covers
                # browser crashes and external force-close.
                try:
                    browser.on("disconnected", lambda *_: setattr(self, "terminate_requested", True))
                except Exception:
                    pass
                ctx = await browser.new_context(no_viewport=True, accept_downloads=True)
                init_config_script = (
                    f"window.__turbosparx_theme = {json.dumps(self.hud_theme)};\n"
                    f"window.__turbosparx_layout = {json.dumps(self.display_layout)};\n"
                ) + HUD_SCRIPT
                await ctx.add_init_script(init_config_script)
                page = await ctx.new_page()
                # Closing the browser window is an explicit stop request. The
                # loop checks this flag and skips follow-up UI on the closed page.
                page.on("close", lambda *_: setattr(self, "terminate_requested", True))
                await maximize_page_window(ctx, page)
                apply_window_icon_by_title("Sparx", ICON_FILE)

                await self._login(page)
                idle_cycles = 0
                done_checks = 0

                while not self.terminate_requested:
                    if self.session_solved >= DAILY_LIMIT:
                        await self._update_hud(page, f"Daily limit ({DAILY_LIMIT}) reached.")
                        break

                    try:
                        await self._wait_if_paused(page)
                        if self.terminate_requested:
                            break
                        await page.wait_for_timeout(300)
                        await self._handle_cookies(page)
                        await self._dismiss_video_support(page)
                        await self._update_hud(page)
                        await self._wait_if_paused(page)

                        if self.terminate_requested:
                            break

                        body = ""
                        try:
                            body = (await page.inner_text("body")).lower()
                        except Exception:
                            pass
                        url = page.url.lower()

                        # 0. Wait politely if still on login/SSO screen
                        if (
                            "select your school" in body
                            or "log in to sparx" in body
                            or "log in as a student" in body
                            or "use your sparx login" in body
                            or "login.microsoftonline.com" in url
                        ) and "homework" not in body:
                            idle_cycles = 0
                            done_checks = 0
                            await self._update_hud(page, "Waiting for login to complete...")
                            await page.wait_for_timeout(1500)
                            continue

                        # 1. Bookwork Check
                        if "bookwork check" in body:
                            idle_cycles = 0
                            done_checks = 0
                            await self._handle_bookwork_check(page)
                            continue

                        # 2. Rapid-fire Quick Times Tables (inside latest homework dropdown)
                        if await self._is_quick_times_table_screen(page, url, body):
                            idle_cycles = 0
                            done_checks = 0
                            await self._handle_quick_times_table(page)
                            continue

                        # 3. Flashcards (inside latest homework dropdown)
                        if await self._handle_flashcard(page):
                            idle_cycles = 0
                            done_checks = 0
                            continue

                        # 4. If on Summary page of a task with permanently skipped questions, mark task done
                        on_summary = (
                            ("/summary" in url)
                            or ("out of" in body and "correct" in body)
                            or (bool(re.search(r"\b\d+\s*%\s*correct\b", body)) and "back to task list" in body)
                        )
                        if on_summary and (self.permanently_skipped and self.current_task_key):
                            self.skipped_tasks.add(self.current_task_key)

                        # 5. Post-question / Task-complete transition buttons (including Continue on right/wrong screens)
                        transition_btn = page.locator(
                            "button:has-text('Next question'):visible, "
                            "a:has-text('Next question'):visible, "
                            "button:has-text('Back to task list'):visible, "
                            "a:has-text('Back to task list'):visible, "
                            "button:has-text('Back to tasks'):visible, "
                            "button:has-text('Back to homework'):visible, "
                            "button:has-text('View summary'):visible, "
                            "button:has-text('Finish'):visible"
                        ).first
                        try:
                            if await transition_btn.is_visible(timeout=250):
                                idle_cycles = 0
                                done_checks = 0
                                txt = (await transition_btn.inner_text()).strip()
                                await self._update_hud(page, f"Advancing ({txt})...")
                                await self._safe_click(transition_btn)
                                await page.wait_for_timeout(1000)
                                continue
                        except Exception:
                            pass

                        if await self._click_continue_if_present(page):
                            idle_cycles = 0
                            done_checks = 0
                            continue

                        # End-of-task green banner Summary button
                        if "correct!" in body or "great work" in body:
                            summary_action = page.locator(
                                "button:visible, a:visible, [role='button']:visible"
                            ).filter(has_text=re.compile(r"^\s*summary\s*$", re.I)).last
                            try:
                                if await summary_action.is_visible(timeout=250):
                                    idle_cycles = 0
                                    done_checks = 0
                                    await self._update_hud(page, "Task complete -> clicking Summary...")
                                    await self._safe_click(summary_action)
                                    await page.wait_for_timeout(1000)
                                    continue
                            except Exception:
                                pass

                        # 6. Active Question Screen
                        has_answer_btn = await page.locator("button:visible, [role='button']:visible, a:visible").filter(
                            has_text=re.compile(r"^\s*answer\s*$", re.I)
                        ).count() > 0
                        submit_controls = page.locator("button:visible, [role='button']:visible, a:visible").filter(
                            has_text=re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|mark(?:\s+answer)?|verify(?:\s+answer)?|enter)\s*$", re.I)
                        )
                        has_submit_btn = await submit_controls.count() > 0
                        revision_context = any(term in url or term in body for term in ("revision", "revise", "revision practice"))
                        revision_inputs = False
                        if revision_context:
                            try:
                                revision_inputs = (
                                    await page.locator("input:visible:not([type='hidden']):not([disabled]), textarea:visible:not([disabled]), [contenteditable='true']:visible").count() > 0
                                    or await self._has_onscreen_keypad(page)
                                )
                            except Exception:
                                revision_inputs = False
                        revision_form = revision_context and (has_submit_btn or has_answer_btn or revision_inputs)

                        if (has_answer_btn or has_submit_btn or revision_form) and "correct!" not in body:
                            await self._detect_current_code(page)
                            code_key = self.current_code if self.current_code != "--" else page.url
                            if code_key in self.permanently_skipped or self.current_code in self.permanently_skipped:
                                if not await self._advance_or_retry_pills(page):
                                    await self._exit_task_to_list(page)
                                continue
                            idle_cycles = 0
                            done_checks = 0
                            await self._solve_question_screen(page)
                            continue

                        # 6b. End-of-homework celebration/image popup (Next -> Finish)
                        if await self._handle_end_of_homework_popup(page):
                            idle_cycles = 0
                            done_checks = 0
                            continue

                        # 7. Question pill navigation / retry failed / Summary / exit skipped task
                        if await self._advance_or_retry_pills(page):
                            idle_cycles = 0
                            done_checks = 0
                            continue

                        # 8. Homework List Page -> ONLY latest homework dropdown, strictly in order
                        if "/student/homework" in url or "homework due" in body or "compulsory" in body:
                            idle_cycles = 0
                            hwk_state = await self._ensure_latest_homework_expanded(page)
                            if hwk_state == "done":
                                if await self._handle_end_of_homework_popup(page):
                                    done_checks = 0
                                    continue
                                done_checks += 1
                                if done_checks >= 2:
                                    await self._update_hud(page, "Latest homework complete!")
                                    self.latest_hwk_done = True
                                    await page.wait_for_timeout(1500)
                                    break
                                await page.wait_for_timeout(1000)
                                continue
                            await page.wait_for_timeout(500)
                            if await self._open_next_task_in_order(page):
                                done_checks = 0
                                continue
                            if hwk_state == "open":
                                if await self._handle_end_of_homework_popup(page):
                                    done_checks = 0
                                    continue
                                done_checks += 1
                                if done_checks >= 3:
                                    await self._update_hud(page, "Finished all tasks in latest homework!")
                                    self.latest_hwk_done = True
                                    await page.wait_for_timeout(1500)
                                    break
                                await page.wait_for_timeout(1200)
                                continue

                        # 8b. Click 'My Homework' button/link if needed to navigate to homework
                        if await self._click_my_homework_if_needed(page):
                            idle_cycles = 0
                            done_checks = 0
                            continue

                        # 9. Task Overview / Sub-task Picker (when already inside latest homework)
                        if await self._open_next_task_in_order(page):
                            idle_cycles = 0
                            done_checks = 0
                            continue

                        # 10. Intermediate Start / Continue / Next / Finish buttons
                        next_btn = page.locator(
                            "button:has-text('Start practice'):visible, "
                            "button:has-text('Start'):visible, "
                            "button:has-text('Ready'):visible, "
                            "button:has-text('Play'):visible, "
                            "button:has-text('Next'):visible, "
                            "button:has-text('Finish'):visible, "
                            "button:has-text('Continue'):visible"
                        ).first
                        try:
                            if await next_btn.is_visible(timeout=300):
                                idle_cycles = 0
                                done_checks = 0
                                await self._safe_click(next_btn)
                                await page.wait_for_timeout(900)
                                continue
                        except Exception:
                            pass

                        idle_cycles += 1
                        await page.wait_for_timeout(600)
                        if idle_cycles % 5 == 0:
                            print(f"  [Waiting] Current URL: {page.url}")

                    except KeyboardInterrupt:
                        print("\n[!] Exited on user command.")
                        self.terminate_requested = True
                        break
                    except Exception as e:
                        print(f"  [Loop Note] {e}")
                        add_live_log(f"Session error: {e}", "error")
                        tb = traceback.format_exc()
                        if tb and tb.strip() != "NoneType: None":
                            add_live_log("Traceback: " + tb[-1200:], "error")
                        await self._flush_live_logs(page)
                        await page.wait_for_timeout(1500)

                if not self.terminate_requested and not page.is_closed():
                    await self._prompt_download_session_codes(ctx, page)
            finally:
                # Persistence and logging must never prevent browser/process
                # cleanup. Each operation is isolated so a damaged profile or
                # disk write error cannot skip the shutdown path.
                try:
                    add_live_log(f"Session ended · {self.session_solved} solved", "success")
                except Exception:
                    pass
                try:
                    self._record_recent_activity()
                except Exception as save_error:
                    print(f"  [Shutdown] Recent activity could not be saved: {save_error}")
                try:
                    self._save_session()
                except Exception as save_error:
                    print(f"  [Shutdown] Session state could not be saved: {save_error}")
                if keyboard:
                    try:
                        keyboard.unhook_all()
                    except Exception:
                        pass
                print("\n  Closing browser cleanly...")
                # Close the session context first, then the browser. Both waits
                # are bounded so Playwright cleanup cannot hang app shutdown.
                if ctx is not None:
                    try:
                        await asyncio.wait_for(ctx.close(), timeout=6)
                    except asyncio.TimeoutError:
                        print("  [Shutdown] Browser context close timed out; continuing cleanup.")
                    except Exception as close_error:
                        print(f"  [Shutdown] Browser context close note: {close_error}")
                try:
                    await asyncio.wait_for(browser.close(), timeout=6)
                except asyncio.TimeoutError:
                    print("  [Shutdown] Browser close timed out; Playwright will release its driver.")
                except Exception as close_error:
                    print(f"  [Shutdown] Browser close note: {close_error}")


async def async_main():
    cfg = await launch_app_screen()
    if not cfg:
        print("  Launcher closed.")
        return
    bot = SparxBot(cfg)
    await bot.run()


def main():
    try:
        asyncio.run(async_main())
    finally:
        # Do not leave keyboard's global listener/hotkeys running after the
        # dashboard or study session exits.
        if keyboard:
            try:
                keyboard.unhook_all()
            except Exception:
                pass


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("\n[ERROR] TurboSparx failed to start:")
        traceback.print_exc()
        try:
            STARTUP_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
            STARTUP_STATUS_FILE.write_text("FAILED|TurboSparx could not start. Check runtime\\startup.log for details.", encoding="utf-8")
        except Exception:
            pass
