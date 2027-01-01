#!/usr/bin/env python3
"""
TurboSparx Study Assistant - Desktop Launcher and Sparx study workflow
- Dashboard, Usage and Settings pages with the monochrome ASCII inverted theme.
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
import sys
import math
import hmac
import time
import json
import copy
import base64
import asyncio
import hashlib
import getpass
import inspect
import platform
import plistlib
import shutil
import shlex
import socket
import warnings
import datetime
import tempfile
import secrets
import threading
import traceback
import subprocess
import zipfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urljoin, urlparse

warnings.filterwarnings("ignore", category=SyntaxWarning)
print("  [*] Loading TurboSparx modules...", flush=True)

ROOT_DIR    = Path(os.environ.get("SPARX_ROOT") or Path(__file__).parent).resolve()
RUNTIME_DIR = ROOT_DIR / "runtime"
IS_WINDOWS = os.name == "nt"
IS_MACOS = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")
IN_APP_UPDATES_SUPPORTED = os.name == "nt"
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(RUNTIME_DIR / "browsers"))

keyboard = None
_keyboard_import_attempted = False
genai = None
types = None


def _ensure_keyboard():
    """Import the global-hotkey package only when a study session starts."""
    global keyboard, _keyboard_import_attempted
    if not _keyboard_import_attempted:
        _keyboard_import_attempted = True
        try:
            import keyboard as keyboard_module
        except Exception:
            keyboard = None
        else:
            keyboard = keyboard_module
    return keyboard


def _ensure_genai_sdk():
    """Load the Gemini SDK only when a Gemini model is actually used."""
    global genai, types
    if genai is None or types is None:
        from google import genai as genai_module
        from google.genai import types as genai_types
        genai = genai_module
        types = genai_types
    return genai, types


from launcher_ui import LAUNCHER_HTML
from pricing import (
    MODEL_PRICING_PER_1M,
    compute_call_cost_and_credits,
    ensure_pricing_loaded,
)
from theme_data import SINGLE_THEME, THEME_MODAL_PALETTES, VALID_THEMES


APP_VERSION = "1.7.1"
GEMINI_PROVIDER_ICON_SVG = """<svg role="img" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-label="Google Gemini">
  <title>Google Gemini</title>
  <defs>
    <clipPath id="gemini-shape"><path d="M11.04 19.32Q12 21.51 12 24q0-2.49.93-4.68.96-2.19 2.58-3.81t3.81-2.55Q21.51 12 24 12q-2.49 0-4.68-.93a12.3 12.3 0 0 1-3.81-2.58 12.3 12.3 0 0 1-2.58-3.81Q12 2.49 12 0q0 2.49-.96 4.68-.93 2.19-2.55 3.81a12.3 12.3 0 0 1-3.81 2.58Q2.49 12 0 12q2.49 0 4.68.96 2.19.93 3.81 2.55t2.55 3.81"/></clipPath>
    <linearGradient id="gemini-top" x1="12" y1="0" x2="12" y2="12" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#EA4335"/><stop offset="1" stop-color="#AECBFA"/></linearGradient>
    <linearGradient id="gemini-right" x1="24" y1="12" x2="12" y2="12" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#4285F4"/><stop offset="1" stop-color="#AECBFA"/></linearGradient>
    <linearGradient id="gemini-bottom" x1="12" y1="24" x2="12" y2="12" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#34A853"/><stop offset="1" stop-color="#AECBFA"/></linearGradient>
    <linearGradient id="gemini-left" x1="0" y1="12" x2="12" y2="12" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#FBBC05"/><stop offset="1" stop-color="#AECBFA"/></linearGradient>
  </defs>
  <g clip-path="url(#gemini-shape)">
    <path d="M12 0 18 6 12 12 6 6Z" fill="url(#gemini-top)"/>
    <path d="M24 12 18 18 12 12 18 6Z" fill="url(#gemini-right)"/>
    <path d="M12 24 6 18 12 12 18 18Z" fill="url(#gemini-bottom)"/>
    <path d="M0 12 6 6 12 12 6 18Z" fill="url(#gemini-left)"/>
  </g>
</svg>"""
TURBOSPARX_BOLT_ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" width="512" height="512" role="img" aria-label="TurboSparx icon">
  <rect width="300" height="300" rx="40" fill="#0b0b0d"/>
  <path d="M168 42 L89 160 H137 L122 261 L214 129 H161 Z" fill="#ffffff" stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/>
</svg>"""
TURBOSPARX_BOLT_MASK_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300" role="img" aria-label="TurboSparx bolt mask">
  <path d="M168 42 L89 160 H137 L122 261 L214 129 H161 Z" fill="#ffffff" stroke="#ffffff" stroke-width="5" stroke-linejoin="round"/>
</svg>"""
APP_NAME = f"TurboSparx v{APP_VERSION}"
APP_BRAND = "TurboSparx"
GITHUB_REPO = "x3studios/home"
GITHUB_LATEST_RELEASE_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
GITHUB_RELEASES_LATEST_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
GITHUB_DOWNLOAD_PREFIX = f"https://github.com/{GITHUB_REPO}/releases/download/"
HOME_PAGE_URL = "https://x3studios.github.io/home/"
MAX_UPDATE_ZIP_BYTES = 256 * 1024 * 1024
MAX_UPDATE_UNCOMPRESSED_BYTES = 300 * 1024 * 1024
AUTO_UPDATE_INTERVAL_SECONDS = 1800
UPDATE_CHECK_COOLDOWN_SECONDS = 120
UPDATE_CHECK_RETRY_SECONDS = 15
UPDATE_STAGING_DIRNAME = "update_staging"
UPDATE_STAGED_ZIP_NAME = "pending-update.zip"
UPDATE_STAGED_META_NAME = "pending-update.json"
UPDATE_STATE_FILENAMES = frozenset({
    "profiles.json", "profiles.json.bak", "session.json", "usage.json", "bookwork_codes.txt",
    "ai_config.json", "apikey.enc", "apikey.txt", "recent_activity.json",
    "response_cache.json", "startup_status.txt", "window_state.json",
    "pricing_cache.json", "paired_devices.json",
})
UPDATE_STATE_LOCK = threading.Lock()


def _empty_update_state():
    return {
        "checking": False,
        "applying": False,
        "restarting": False,
        "ready": False,
        "checked": False,
        "available": False,
        "latest_version": "",
        "status": "",
        "message": "",
        "error": "",
        "progress_phase": "",
        "progress_percent": 0,
        "downloaded_bytes": 0,
        "total_bytes": 0,
    }


def _update_state_snapshot(update_state):
    source = update_state if isinstance(update_state, dict) else {}
    with UPDATE_STATE_LOCK:
        snapshot = _empty_update_state()
        snapshot.update({key: source.get(key, value) for key, value in snapshot.items()})
        snapshot["checking"] = bool(snapshot.get("checking"))
        snapshot["applying"] = bool(snapshot.get("applying"))
        snapshot["restarting"] = bool(snapshot.get("restarting"))
        snapshot["ready"] = bool(snapshot.get("ready"))
        snapshot["checked"] = bool(snapshot.get("checked"))
        snapshot["available"] = bool(snapshot.get("available"))
        snapshot["latest_version"] = str(snapshot.get("latest_version") or "")
        snapshot["status"] = str(snapshot.get("status") or "")
        snapshot["message"] = str(snapshot.get("message") or "")
        snapshot["error"] = str(snapshot.get("error") or "")
        snapshot["progress_phase"] = str(snapshot.get("progress_phase") or "")
        try:
            snapshot["progress_percent"] = max(0, min(100, int(snapshot.get("progress_percent") or 0)))
        except (TypeError, ValueError):
            snapshot["progress_percent"] = 0
        try:
            snapshot["downloaded_bytes"] = max(0, int(snapshot.get("downloaded_bytes") or 0))
        except (TypeError, ValueError):
            snapshot["downloaded_bytes"] = 0
        try:
            snapshot["total_bytes"] = max(0, int(snapshot.get("total_bytes") or 0))
        except (TypeError, ValueError):
            snapshot["total_bytes"] = 0
        return snapshot


def _update_progress_percent(done, total):
    try:
        done_value = max(0, int(done or 0))
        total_value = int(total or 0)
    except (TypeError, ValueError):
        return 0
    if total_value <= 0:
        return 0
    return max(0, min(100, int(done_value * 100 / total_value)))


def _reset_update_progress(update_state):
    if not isinstance(update_state, dict):
        return
    with UPDATE_STATE_LOCK:
        update_state["progress_phase"] = ""
        update_state["progress_percent"] = 0
        update_state["downloaded_bytes"] = 0
        update_state["total_bytes"] = 0


def _record_update_progress(update_state):
    """Build a progress callback for download/staging that updates ``update_state``."""
    def _progress(phase, done, total):
        if not isinstance(update_state, dict):
            return
        phase = str(phase or "")
        done_value = max(0, int(done or 0))
        total_value = max(0, int(total or 0))
        percent = _update_progress_percent(done_value, total_value)
        with UPDATE_STATE_LOCK:
            if not update_state.get("applying"):
                return
            update_state["progress_phase"] = phase
            update_state["progress_percent"] = percent
            update_state["downloaded_bytes"] = done_value
            update_state["total_bytes"] = total_value
            version = str(update_state.get("latest_version") or "")
            if phase == "staging":
                label = f"Staging TurboSparx v{version}" if version else "Staging update"
                update_state["message"] = f"{label}... {percent}%"
            else:
                label = f"Downloading TurboSparx v{version}" if version else "Downloading update"
                if total_value <= 0:
                    if done_value > 0:
                        update_state["message"] = f"{label}... {done_value / 1048576:.1f} MB"
                    else:
                        update_state["message"] = f"{label}..."
                elif done_value >= total_value:
                    update_state["message"] = f"Finishing {label.removeprefix('Downloading ')}..."
                else:
                    update_state["message"] = f"{label}... {percent}%"
    return _progress


def _apply_update_check_to_state(update_state, result):
    if not isinstance(update_state, dict):
        return
    if not isinstance(result, dict):
        result = {}
    with UPDATE_STATE_LOCK:
        if update_state.get("ready") or update_state.get("restarting"):
            return
        update_state["checked"] = True
        update_state["available"] = bool(result.get("available"))
        update_state["latest_version"] = str(result.get("latest_version") or "")
        update_state["status"] = str(result.get("status") or "")
        update_state["message"] = str(result.get("message") or "")
        update_state["error"] = "" if result.get("ok") else str(result.get("message") or "Could not check for updates.")


CHANGELOG_MARKER_NAME = "last_version.txt"
CHANGELOG_NOTES = {
    "1.7.1": [
        "Android and iOS can run supported single-answer tasks locally after sign-in.",
        "Windows portable EXE withheld pending investigation of a reported detection.",
        "Queues and advanced sessions still require pairing with Windows, macOS or Linux.",
    ],
    "1.7.0": [
        "The dashboard redraws only changed background tiles and starts loading state earlier.",
        "v1.7.0 improves profile storage on Windows, macOS, ChromeOS and Linux.",
        "Standalone Android and iOS now report storage and launch errors. Automatic sessions require desktop pairing.",
        "Retains the static Settings icon, Storage & Reset controls and shake notifications.",
    ],
    "1.6.3": [
        "The native Windows title bar is now disabled, so the in-app top bar is the only title bar and no extra Windows top bar appears above it.",
        "The minimize, maximize and close buttons now sit flush against the right edge of the app, with clear minimize, maximize and X icons.",
        "The top bar still blends with the app theme, with the update notice and Settings to the left of the window controls, and the update notice never goes offscreen.",
        "Kept the Save homework picker button in place, click messages as notifications, notifications stacking upwards, the Settings icon static, the Storage & Reset footer clean, standalone Android and iOS apps with pairing, shake error notifications and support for Windows, macOS, ChromeOS and Linux.",
        "Fixed bugs and glitches across Windows, macOS, ChromeOS, Linux, Android and iOS.",
        "Updated the application and installer release metadata to v1.6.3.",
    ],
    "1.6.2": [
        "The top bar now works as the window title bar: minimize, maximize and close sit on the right, with Settings on their left and the update notice on the left of Settings.",
        "The top bar blends with the app theme, and the update notice never goes offscreen on any window width.",
        "The Save homework picker button stays in place when clicked, every click message is a notification, and notifications stack upwards.",
        "Kept the Settings icon static, the Storage & Reset footer clean, standalone Android and iOS apps with pairing, shake error notifications and support for Windows, macOS, ChromeOS and Linux.",
        "Fixed bugs and glitches across Windows, macOS, ChromeOS, Linux, Android and iOS.",
        "Updated the application and installer release metadata to v1.6.2.",
    ],
    "1.6.1": [
        "The Save homework picker button now stays in one place when clicked, with no jumping or shifting.",
        "Every message that appears after a button click or action is now shown as a notification, including success and in-progress messages.",
        "Notifications now stack upwards so several messages are readable at the same time instead of replacing each other.",
        "The top bar now uses the app theme, sits above the content and blends with the rest of the app.",
        "Kept the Settings icon static, the Storage & Reset footer clean, standalone Android and iOS apps with pairing, shake error notifications and support for Windows, macOS, ChromeOS and Linux.",
        "Fixed bugs and glitches across Windows, macOS, ChromeOS, Linux, Android and iOS.",
        "Updated the application and installer release metadata to v1.6.1.",
    ],
    "1.6.0": [
        "Pairing with a phone or tablet over home Wi-Fi now lasts forever until you disconnect; paired devices are remembered across app restarts.",
        "Android and iOS can solve sessions paired to your PC, and the HUD has only one setting on mobile: a small compact HUD at the bottom of the screen that can be moved.",
        "The homework picker is not aggressive on unsaved changes, and the Save changes button and Save homework picker button are not moved.",
        "The scheduled runs footer now keeps the text \"Uses Windows Task Scheduler for every enabled run.\" visible on every platform.",
        "Safari is now supported as a browser choice on macOS and iOS.",
        "Kept the Settings icon static, the Storage & Reset footer without a Close button, and the standalone mobile apps with shake notifications and timer bars.",
        "Fixed bugs and glitches across Windows, macOS, ChromeOS, Linux, Android and iOS.",
        "Updated the application and installer release metadata to v1.6.0.",
    ],
    "1.5.6": [
        "Fixed the Settings icon hover glitch.",
        "Removed the Close button from the Storage & Reset footer.",
        "All error messages now appear as undo-style notifications with a shake, a close button and a right-to-left timer bar.",
        "The Android and iOS apps are now full standalone apps for phones and tablets.",
        "Added optional PC pairing by code over home Wi-Fi for Windows, macOS, ChromeOS and Linux, so the Android and iOS apps can connect to TurboSparx on your PC.",
        "Updated the application and installer release metadata to v1.5.6.",
    ],
    "1.5.5": [
        "TurboSparx now releases downloads for Windows (.exe and .zip), macOS, ChromeOS, Linux, Android (.apk) and iOS (.ipa).",
        "The macOS, ChromeOS and Linux packages include a Python bootstrap launcher that sets up the local runtime, packages and browser engine automatically.",
        "Browser discovery, the home page button, desktop shortcuts and scheduled runs now work on macOS and Linux too.",
        "The website shows all supported platforms and lists downloads in order: Windows EXE, Windows ZIP, macOS, ChromeOS, Linux, Android and iOS.",
        "Release files use numbered 01-07 prefixes so GitHub lists Windows EXE first, then Windows ZIP, macOS, ChromeOS, Linux, Android and iOS, with manifests and checksums at the bottom.",
        "Updated the application and installer release metadata to v1.5.5.",
    ],
    "1.5.4": [
        "The invisible button in the top-left corner now opens x3studios.github.io/home/ in your preferred browser, not in a window the size of the TurboSparx app.",
        "If your preferred browser is already open, the home page opens as a new tab in that browser.",
        "If your preferred browser is not open, TurboSparx starts a new full-size maximized window with its normal border and browser controls, not borderless.",
        "Updated the application and installer release metadata to v1.5.4.",
    ],
    "1.5.3": [
        "Clicking the TurboSparx logo in the top-left corner now opens x3studios.github.io/home in a new full-screen-sized browser window with its normal border and browser controls, at the zoom saved in your browser.",
        "The website header logo opens x3studios.github.io/home in the same kind of new window.",
        "Scheduled runs can no longer use the same day and time twice: TurboSparx blocks a duplicate before it is added and ignores duplicates in saved data.",
        "Cleaned up repeated UI test waits and shared schedule validation code.",
        "Updated the application and installer release metadata to v1.5.3.",
    ],
    "1.5.2": [
        "The Available models fade gradients now stop at the right edge of the model rows and stay out of the scrollbar area.",
        "The changelog now uses one version dropdown to view older release notes instead of a long row of version labels.",
        "The homework picker no longer shows unsaved changes when your ticks and order match the saved setup.",
        "The Homework picker saved message now shows in green text.",
        "Clicking the TurboSparx text or logo in the top-left corner opens x3studios.github.io/home.",
        "The Turbo Sparx brand on the website now links back to x3studios.github.io/home.",
        "Updated the application and installer release metadata to v1.5.2.",
    ],
    "1.5.1": [
        "The grey version label in Settings now opens the changelog, and the changelog lists older versions so you can click any version to read it.",
        "While a new update ZIP is downloading, the version label shows the download progress in yellow text.",
        "Unsaved homework picker changes now show red text.",
        "Removed the session credits label from the page header.",
        "Updated the application and installer release metadata to v1.5.1.",
    ],
    "1.5.0": [
        "Added a check-again pass: when Sparx rejects an answer, a second model or a repeat with the new feedback text runs, and History shows both tries.",
        "Added Retry with... in the HUD and History to try another model for one question without changing the saved fallback order.",
        "Replaced the app and website logo with the new black rounded-square lightning bolt icon.",
        "Added a homework picker so you can tick tasks such as homework, revision, times tables and flashcards and set their order.",
        "Added per-profile overrides for provider, model order, answer delay, HUD layout, browser and Study mode.",
        "Profiles can now save several schools and pick the right school for each run.",
        "Added a currency picker with USD, GBP and EUR and a manual rate, so costs show in your currency.",
        "Deleting a profile, removing a schedule, clearing cache and resetting usage now show a 5-second Undo toast at the bottom middle, with an Undo button and Ctrl+Z.",
        "The HUD now shows queue progress: profile 2 of 4, the current question and estimated time left.",
        "The dashboard now shows a No internet banner and keeps local pages working, then retries automatically when the connection returns.",
        "Windows releases can now be code-signed, and winget and Scoop manifests are included.",
        "Updated the application and installer release metadata to v1.5.0.",
    ],
    "1.4.7": [
        "Dropdown arrows now turn back down when you close a dropdown by clicking it again.",
        "Updated the application and installer release metadata to v1.4.7.",
    ],
    "1.4.6": [
        "Every dropdown arrow now uses a wider chevron that turns smoothly when the dropdown opens or closes.",
        "Updated the application and installer release metadata to v1.4.6.",
    ],
    "1.4.5": [
        "Removed the website Settings button, animation settings panel and background FPS options. The website background uses fixed defaults again.",
        "Slowed the website release confetti fall.",
        "Updated the application and installer release metadata to v1.4.5.",
    ],
    "1.4.4": [
        "Moved the empty usage history hint below the chart line, inside the usage history area.",
        "Updated the application and installer release metadata to v1.4.4.",
    ],
    "1.4.3": [
        "Custom background FPS now saves as soon as you click Apply, and Save Settings also keeps a typed custom FPS.",
        "The logo lockup now says just TurboSparx with no version number.",
        "The app window and tab title now read TurboSparx v1.4.3 without square brackets.",
        "Updated the application and installer release metadata to v1.4.3.",
    ],
    "1.4.2": [
        "Each saved profile can use Sparx username and password or Microsoft sign in. Password profiles never click Microsoft, and Microsoft profiles never type a Sparx password.",
        "When the study browser closes, TurboSparx reopens the dashboard right away. Normal single sessions return to the dashboard.",
        "Finished queue profiles sign out, reopen the dashboard with the queue handoff, and start the next queued profile. Closing the browser partway leaves the queue ready to resume.",
        "Updated the application and installer release metadata to v1.4.2.",
    ],
    "1.4.1": [
        "The API key eye button now sits next to the Clear button, and typed keys stay clear of it.",
        "Fixed saving the Gemini plan and clearing a saved Gemini key, including the legacy key file.",
        "Setup now checks every save before closing, shows an error if saving fails, and keeps Sparx passwords exactly as typed.",
        "Settings Save now reports save failures and refreshes the saved key state.",
        "Updated the application and installer release metadata to v1.4.1.",
    ],
    "1.4.0": [
        "Failed or offline update checks now use a short 15-second retry wait, while completed checks keep the 120-second cooldown.",
        "Added browser UI smoke checks for the grey version label, yellow download progress, Settings fields and model drag order.",
        "UI release checks now cover common Windows high-DPI, narrow-window and Android-like sizes.",
        "Fixed the Settings model hint so it wraps instead of widening and overflowing narrow windows.",
        "Updated the application and installer release metadata to v1.4.0.",
    ],
    "1.3.9": [
        "The top-right header always shows the current version in grey next to Settings, and switches to yellow download progress while an update downloads.",
        "Removed the small Checking GitHub for the latest stable release text shown after clicking Check for updates.",
        "Update checks use the redirect probe and a 120-second cooldown, so they do not use the GitHub API quota when already up to date.",
        "Updated the application and installer release metadata to v1.3.9.",
    ],
    "1.3.8": [
        "The AI fallback order now stays as you drag it and is kept after saving and reloading.",
        "Gemini now has a plan option: Free plan locks paid models, Paid plan lets you tick paid Gemini models.",
        "Update progress shows downloaded MB when the download size is unknown, and shows Finishing near the end.",
        "The update and uninstall release tests now wait for callbacks, so timing races no longer fail them.",
        "Updated the application and installer release metadata to v1.3.8.",
    ],
    "1.3.7": [
        "The top-right update notice is yellow while downloading and shows the download percentage.",
        "The Available models list fades at both the top and bottom edges as you scroll.",
        "Drag available models to change the AI fallback order.",
        "The Provider and API key boxes and labels now line up.",
        "Updated the application and installer release metadata to v1.3.7.",
    ],
    "1.3.6": [
        "Available models now fade at the bottom edge with a fainter gradient.",
        "On the Gemini free plan only free models can be checked; paid checkboxes are locked, and newly added provider models refresh automatically (new Gemini Flash models are detected as free).",
        "Animation frame rate buttons are square, the changing FPS label and Monitor Auto controls are removed, and React to mouse now spans the full row.",
        "The grey divider line in Settings below Save schedules is removed.",
        "Updated the application and installer release metadata to v1.3.6.",
    ],
    "1.3.5": [
        "Available models now fade under a black-to-transparent gradient at the top of the scrolling list.",
        "Updated the application and installer release metadata to v1.3.5.",
    ],
    "1.3.4": [
        "Available models now use a clean monospace name font and a checkbox per model so you can choose which models are available.",
        "Free models are detected automatically and shown in green; paid models are greyed out and stay off until you tick them.",
        "Background animation settings now offer Off, 5, 15, 24, 30 and 60 FPS, Monitor Auto (your display refresh rate), a custom 1-360 FPS field and a React to mouse checkbox.",
        "Off mode shows a different random non-blank still frame every time the app opens, with no refresh button.",
    ],
    "1.3.3": [
        "Updated the application and installer release metadata to v1.3.3.",
    ],
    "1.3.2": [
        "Restored smooth 60 FPS animation by default with display-synchronised rendering instead of the 5 FPS timer.",
        "Added saved background animation choices in Settings: 60 FPS, 30 FPS, 15 FPS and Off.",
        "Lower FPS modes use timer-based scheduling, while hidden and unfocused windows cancel all animation callbacks.",
    ],
    "1.3.1": [
        "Fixed the Gemini provider icon endpoint so the full-colour Google logo is actually returned to the app.",
        "Reduced idle work: update checks now wait 30 minutes between checks, dashboard polling backs off, and the ASCII background runs at 5 FPS only while visible.",
        "Faster startup: optional AI, keyboard, HUD and maintenance modules load only when needed; startup skips the redundant second Python dependency probe and extra page-load waits.",
        "The updater and local dashboard server stop when the window closes; no persistent TurboSparx background process is left running.",
    ],
    "1.3.0": [
        "Changelog, AI provider dropdowns and the setup error screen now use square corners and the same monochrome theme.",
        "Available models keep the v1.2.5 layout with normal thin outlines and no heavy selection stripe; the up-to-date label is grey and the saved-runs divider is gone.",
        "Google Gemini now uses the full-colour Google mark on the website and in the app, including existing installations.",
        "Lower idle CPU use: the ASCII background runs at 10 FPS and pauses when hidden, update status refreshes less often, and background pricing sync is disabled.",
        "The updater worker is stopped when the dashboard closes so TurboSparx does not keep doing background work.",
    ],
    "1.2.9": [
        "The AI providers card now uses each provider’s full-colour logo instead of a redundant status dot beside the name.",
    ],
    "1.2.8": [
        "The landing page Download Installer and View on GitHub buttons now stay greyed out and inactive until the release countdown finishes.",
        "The dynamic ASCII background was optimised and no longer lags while keeping the same drifting glyph movement.",
        "Provider logos now show their full-colour artwork for Google Gemini, OpenAI, DeepSeek and Claude, and stale monochrome icons refresh automatically on launch.",
        "Available model rows and their Vision, Free and Paid tags are now borderless soft-filled rows instead of outlined boxes.",
        "The scheduled runs footer now reads \"Uses Windows Task Scheduler for every enabled run.\"",
        "The header now shows a subtle gold \"Up to date · v1.2.8\" label left of Settings whenever no update is pending.",
    ],
    "1.2.7": [
        "Startup is now almost instant: TurboSparx opens without waiting for slow background checks.",
        "Updates are fully click-to-install. A new release found when TurboSparx opens downloads and stages automatically (with Auto updates on); TurboSparx never closes or restarts by itself.",
        "The yellow update prompt shows exact download and staging percentages, then asks for a second click to restart and install.",
        "Updates that arrive while TurboSparx is open appear as a yellow prompt you click to download, then click again to install.",
        "Removed the grey \"Up to date\" label from the header and from Check for updates.",
        "Smoother sidebar tab hover lighting with no flicker or jump.",
        "Refreshed provider logos for OpenAI, Gemini, DeepSeek and Claude.",
        "Removed the pointer glow from the background ASCII animation; glow is reserved for fireworks.",
        "Uninstall confirmation now shows red text with a red outline on a normal button background.",
        "Refined tab icon colours and removed the Gemini API key prefix hint from setup.",
        "This changelog now appears after each in-app update, never on a first install.",
    ],
}


def _empty_changelog_state():
    return {
        "show": False,
        "seen": True,
        "version": str(APP_VERSION or ""),
        "previous_version": "",
        "title": "",
        "notes": [],
    }


def _changelog_marker_file():
    return Path(RUNTIME_DIR) / CHANGELOG_MARKER_NAME


def _read_changelog_marker():
    try:
        return _changelog_marker_file().read_text(encoding="utf-8").strip()
    except Exception:
        return ""


def _write_changelog_marker(version=None):
    value = str(APP_VERSION if version is None else version).strip()
    if not value:
        return False
    try:
        path = _changelog_marker_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".txt.tmp")
        tmp.write_text(value + "\n", encoding="utf-8")
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def _changelog_snapshot(changelog_state):
    default = _empty_changelog_state()
    source = changelog_state if isinstance(changelog_state, dict) else {}
    show = bool(source.get("show", False))
    current = str(APP_VERSION or "")
    return {
        "show": show,
        "seen": bool(source.get("seen", not show)),
        "version": str(source.get("version") or current),
        "previous_version": str(source.get("previous_version") or "") if show else "",
        "title": str(source.get("title") or f"What's new in TurboSparx v{current}") if show else "",
        "notes": [str(note) for note in (source.get("notes") or []) if str(note).strip()] if show else [],
    }


def prepare_changelog_state():
    """Show the changelog only when the running version differs from the last
    version that was recorded, i.e. after an in-app update, never on a first
    install (where no previous version exists yet)."""
    current = str(APP_VERSION or "")
    previous = _read_changelog_marker()
    is_update = bool(previous) and bool(current) and previous != current
    if not previous and current:
        # First install: remember this version without showing the changelog.
        _write_changelog_marker(current)
    notes = list(CHANGELOG_NOTES.get(current, []) or [])
    if is_update and not notes:
        notes = ["Bug fixes and improvements."]
    return {
        "show": is_update,
        "seen": not is_update,
        "version": current,
        "previous_version": previous if is_update else "",
        "title": f"What's new in TurboSparx v{current}" if is_update else "",
        "notes": notes if is_update else [],
    }


def mark_changelog_seen(changelog_state):
    """Hide the changelog and persist the running version as last seen."""
    if isinstance(changelog_state, dict):
        changelog_state.update({
            "show": False,
            "seen": True,
            "previous_version": "",
            "title": "",
            "notes": [],
        })
    _write_changelog_marker(APP_VERSION)
    return _changelog_snapshot(changelog_state)


def _changelog_version_key(version):
    parts = []
    for part in str(version or "").split("."):
        try:
            parts.append(int(part))
        except (TypeError, ValueError):
            parts.append(0)
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts[:4])


def changelog_history():
    """Return every stored changelog, newest first, for the Settings viewer."""
    entries = []
    seen = set()
    for version, notes in CHANGELOG_NOTES.items():
        label = str(version or "").strip()
        if not label or label in seen:
            continue
        seen.add(label)
        entries.append({
            "version": label,
            "title": f"What's new in TurboSparx v{label}",
            "notes": [str(note) for note in (notes or []) if str(note).strip()],
        })
    current = str(APP_VERSION or "").strip()
    if current and current not in seen:
        entries.append({
            "version": current,
            "title": f"What's new in TurboSparx v{current}",
            "notes": ["Bug fixes and improvements."],
        })
    entries.sort(key=lambda item: _changelog_version_key(item["version"]), reverse=True)
    return entries


def _new_gemini_client(api_key):
    """Create the SDK client with a bounded network timeout."""
    _ensure_genai_sdk()
    try:
        return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=25000))
    except (TypeError, AttributeError):
        # Compatibility fallback for older google-genai releases.
        return genai.Client(api_key=api_key)


# ── Captured Sparx question payloads ─────────────────────────────────────
# Sparx delivers the live question layout as a JSON array
#   [{"layout": {...}, "input": {...}, "marks": 0}]
# embedded in gRPC-Web protobuf responses from Activities/GetActivity and
# Activities/ActivityAction. Live traffic uses POST for these RPCs; PUT request
# bodies are also inspected in case Sparx moves the layout to a request payload.
_SPARX_LAYOUT_ARRAY_RE = re.compile(r'\[\s*\{\s*"layout"\s*:')
_SPARX_LAYOUT_OBJECT_RE = re.compile(r'\{\s*"layout"\s*:')
_SPARX_QUESTION_KEY_RE = re.compile(
    r"packages/[0-9a-fA-F-]{36}/tasks/[0-9a-fA-F-]{36}/items/\d+", re.I
)
_SPARX_QUESTION_URL_RE = re.compile(
    r"/student/package/([0-9a-fA-F-]{36})/task/([0-9a-fA-F-]{36})/item/(\d+)", re.I
)
_SPARX_LITERAL_BREAK_RE = re.compile(r"\\n(?=\s|\\|$)")


def _grpc_web_payload_texts(raw):
    """Return decoded text payloads from a gRPC-Web/protobuf body plus the raw body."""
    if isinstance(raw, str):
        return [raw]
    data = bytes(raw or b"")
    texts = []
    if len(data) >= 5:
        offset = 0
        framed = []
        valid = True
        while offset + 5 <= len(data):
            flags = data[offset]
            length = int.from_bytes(data[offset + 1:offset + 5], "big")
            if flags not in (0x00, 0x80) or offset + 5 + length > len(data):
                valid = False
                break
            if not (flags & 0x80):
                framed.append(data[offset + 5:offset + 5 + length])
            offset += 5 + length
        if valid and offset == len(data) and framed:
            texts.extend(chunk.decode("utf-8", errors="ignore") for chunk in framed)
    # Raw-body fallback covers plain JSON PUT bodies and responses whose framing
    # is not a single clean gRPC-Web frame stream.
    texts.append(data.decode("utf-8", errors="ignore"))
    return texts


def _normalize_layout_items(obj):
    """Return layout item dicts from a decoded layout array/object, else []."""
    if isinstance(obj, dict):
        if isinstance(obj.get("layout"), dict):
            return [obj]
        return []
    if isinstance(obj, list):
        return [x for x in obj if isinstance(x, dict) and isinstance(x.get("layout"), dict)]
    return []


def _extract_layout_from_text(text):
    """Find and decode the embedded Sparx layout JSON inside a body text."""
    if not text:
        return None
    if isinstance(text, (bytes, bytearray, memoryview)):
        text = bytes(text).decode("utf-8", errors="ignore")
    text = str(text)
    decoder = json.JSONDecoder()
    for pattern in (_SPARX_LAYOUT_ARRAY_RE, _SPARX_LAYOUT_OBJECT_RE):
        for match in pattern.finditer(text):
            try:
                obj, _ = decoder.raw_decode(text, match.start())
            except (TypeError, ValueError):
                continue
            items = _normalize_layout_items(obj)
            if items:
                return items
    return None


def extract_sparx_question_payload(raw):
    """Extract the question layout item list from a captured request/response body."""
    try:
        texts = _grpc_web_payload_texts(raw)
    except Exception:
        return None
    for text in texts:
        items = _extract_layout_from_text(text)
        if items:
            return items
    return None


def _sparx_question_key_from_url(url):
    """Map /student/package/<pkg>/task/<task>/item/<n> to its payload key."""
    match = _SPARX_QUESTION_URL_RE.search(str(url or ""))
    if not match:
        return ""
    return f"packages/{match.group(1).lower()}/tasks/{match.group(2).lower()}/items/{int(match.group(3))}"


def _sparx_question_key_from_text(text):
    """Read packages/<pkg>/tasks/<task>/items/<n> near the layout, ignoring package state."""
    if isinstance(text, (bytes, bytearray, memoryview)):
        text = bytes(text).decode("utf-8", errors="ignore")
    text = str(text or "")
    matches = list(_SPARX_QUESTION_KEY_RE.finditer(text))
    if not matches:
        return ""
    layout = _SPARX_LAYOUT_ARRAY_RE.search(text) or _SPARX_LAYOUT_OBJECT_RE.search(text)
    if layout:
        before = [m for m in matches if m.end() <= layout.start()]
        if before:
            # ActivityAction repeats every item key in package state AFTER the
            # layout; the key immediately before the layout is the live one.
            return before[-1].group(0).lower()
    return matches[0].group(0).lower()


def _normalize_sparx_text(value):
    """Turn literal backslash-n breaks into newlines while preserving LaTeX like \\neq."""
    s = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    s = _SPARX_LITERAL_BREAK_RE.sub("\n", s)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in s.split("\n")]
    return "\n".join(line for line in lines if line)


def _collect_layout_text(node, out=None):
    """Collect normalised text elements below a layout node."""
    out = [] if out is None else out
    if isinstance(node, list):
        for child in node:
            _collect_layout_text(child, out)
    elif isinstance(node, dict):
        if str(node.get("element") or "").lower() == "text":
            value = _normalize_sparx_text(node.get("text", ""))
            if value:
                out.append(value)
            return out
        content = node.get("content")
        if isinstance(content, list):
            _collect_layout_text(content, out)
    return out


def _strip_outer_math_delimiters(value):
    s = str(value or "").strip()
    if len(s) >= 2 and s.startswith("$") and s.endswith("$") and s.count("$") == 2:
        return s[1:-1].strip()
    if len(s) >= 4 and s.startswith("\\(") and s.endswith("\\)"):
        return s[2:-2].strip()
    return s


def _humanize_answer_label(value):
    s = _strip_outer_math_delimiters(_normalize_sparx_text(value))
    s = s.replace("\\pound", "£").replace("\\£", "£").replace("\\%", "%").replace("\\$", "$")
    s = s.replace("\\,", " ").replace("\\;", " ").strip()
    return s


def _figure_description(node):
    parts = []
    ref = node.get("ref")
    if isinstance(ref, str) and ref.strip():
        parts.append(f"ref {ref.strip()}")
    figure = node.get("figure") if isinstance(node.get("figure"), dict) else {}
    for source in (node, figure):
        for key in ("title", "description", "name"):
            value = source.get(key)
            if isinstance(value, str) and value.strip():
                parts.append(_normalize_sparx_text(value))
    image = figure.get("image")
    if isinstance(image, str) and image.strip():
        parts.append(f"image {image.strip()}")
    return "; ".join(dict.fromkeys(p for p in parts if p))


def _choice_rule_text(choice_groups, choices):
    if not choices:
        return ""
    rules = []
    if isinstance(choice_groups, dict):
        for group in choice_groups.values():
            if not isinstance(group, dict):
                continue
            num = int(group.get("num_choice_answers") or 0)
            minimum = int(group.get("min_choices") or 0)
            maximum = int(group.get("max_choices") or 0)
            if num > 0:
                rules.append(f"select exactly {num} choice{'s' if num != 1 else ''}")
            elif maximum == 1:
                rules.append("select exactly 1 choice")
            elif maximum > 1:
                rules.append(f"select up to {maximum} choices" + (f" (minimum {minimum})" if minimum > 1 else ""))
            elif minimum > 0:
                rules.append(f"select at least {minimum} choice{'s' if minimum != 1 else ''}")
    rules = list(dict.fromkeys(rules)) or ["select exactly 1 choice"]
    if rules == ["select exactly 1 choice"]:
        rules.append("copy the exact option text from CHOICES as the answer")
    else:
        rules.append("separate multiple selected option texts with ' | '")
    return "; ".join(rules)


def _format_layout_item(item):
    layout = item.get("layout") if isinstance(item, dict) else None
    input_obj = item.get("input") if isinstance(item.get("input"), dict) else {}
    question_blocks = []
    visuals = []
    choices = []
    input_fields = []
    answer_parts = []

    def walk_question(node):
        if isinstance(node, list):
            for child in node:
                walk_question(child)
            return
        if not isinstance(node, dict):
            return
        el = str(node.get("element") or "").lower()
        types = [str(t).lower() for t in (node.get("type") or [])] if isinstance(node.get("type"), list) else []
        if "answer" in types or el in ("answer", "choices", "choice", "number-field", "text-field", "slot", "card"):
            return
        if el == "text":
            value = _normalize_sparx_text(node.get("text", ""))
            if value:
                question_blocks.append(value)
            return
        if el in ("figure-ref", "figure", "image", "diagram") or isinstance(node.get("figure"), dict):
            desc = _figure_description(node)
            if desc:
                visuals.append(desc)
            return
        content = node.get("content")
        if isinstance(content, list):
            walk_question(content)

    def walk_answer(node, current_part=None):
        if isinstance(node, list):
            for child in node:
                walk_answer(child, current_part)
            return
        if not isinstance(node, dict):
            return
        el = str(node.get("element") or "").lower()
        types = [str(t).lower() for t in (node.get("type") or [])] if isinstance(node.get("type"), list) else []
        if el == "choice":
            text = _strip_outer_math_delimiters(" ".join(_collect_layout_text(node)))
            text = re.sub(r"\s+", " ", text).strip()
            if text and text not in choices:
                choices.append(text)
            return
        if el in ("number-field", "text-field", "text-input", "input", "slot", "card"):
            field = {
                "kind": el if el in ("number-field", "text-field", "slot", "card") else "text-field",
                "ref": str(node.get("ref") or "").strip(),
                "part": current_part,
            }
            input_fields.append(field)
            if current_part is not None:
                current_part["fields"].append(field)
            return
        if el == "text":
            if current_part is not None:
                value = _normalize_sparx_text(node.get("text", ""))
                if value:
                    current_part["labels"].append(value)
            return
        if "answer-part" in types:
            part = {"labels": [], "fields": []}
            answer_parts.append(part)
            walk_answer(node.get("content") or [], part)
            return
        content = node.get("content")
        if isinstance(content, list):
            walk_answer(content, current_part)

    walk_question(layout)
    walk_answer(layout)

    # Fill any inputs declared in the input map but absent from the layout tree.
    seen_fields = {(f["kind"], f["ref"]) for f in input_fields}
    for map_key, kind in (("number_fields", "number-field"), ("text_fields", "text-field"),
                          ("cards", "card"), ("slots", "slot")):
        values = input_obj.get(map_key)
        if isinstance(values, dict):
            for ref in values:
                if (kind, str(ref)) not in seen_fields:
                    input_fields.append({"kind": kind, "ref": str(ref), "part": None})
                    seen_fields.add((kind, str(ref)))

    lines = []
    blocks = list(dict.fromkeys(b for b in question_blocks if b))
    if blocks:
        lines.append("QUESTION: " + "\n".join(blocks))
    for visual in dict.fromkeys(v for v in visuals if v):
        lines.append("VISUAL: " + visual)
    if choices:
        lines.append("CHOICES: " + " | ".join(choices))
    choice_rule = _choice_rule_text(input_obj.get("choice_groups"), choices)
    if choice_rule:
        lines.append("CHOICE RULE: " + choice_rule)
    if input_fields:
        field_descs = []
        for field in input_fields:
            desc = field["kind"] + (f" {field['ref']}" if field["ref"] else "")
            if field.get("part") is not None and len(answer_parts) > 1:
                desc = f"part {answer_parts.index(field['part']) + 1}: {desc}"
            field_descs.append(desc)
        prefix_notes = []
        for idx, part in enumerate(answer_parts, 1):
            labels = [_humanize_answer_label(v) for v in part.get("labels", [])]
            labels = [v for v in labels if v]
            if labels and part.get("fields"):
                prefix = " ".join(dict.fromkeys(labels))
                if len(answer_parts) > 1:
                    prefix_notes.append(f"part {idx} fixed prefix before input: '{prefix}'")
                else:
                    prefix_notes.append(f"fixed prefix before input: '{prefix}'")
        count = len(field_descs)
        inputs_line = f"{count} answer input{'s' if count != 1 else ''} in order: " + ", ".join(field_descs)
        if prefix_notes:
            inputs_line += "; " + "; ".join(prefix_notes)
        lines.append("INPUTS: " + inputs_line)
    return {
        "lines": lines,
        "visual": bool(visuals),
        "choice_count": len(choices),
        "field_count": len(input_fields),
    }


def format_sparx_question_payload(items):
    """Format captured layout items into compact labelled AI evidence."""
    normalized = _normalize_layout_items(items)
    if not normalized:
        return {"text": "", "visual": False, "source": "network", "choiceCount": 0, "fieldCount": 0}
    lines = []
    visual = False
    choice_count = 0
    field_count = 0
    seen = set()
    for item in normalized:
        try:
            formatted = _format_layout_item(item)
        except Exception:
            continue
        for line in formatted["lines"]:
            if line not in seen:
                seen.add(line)
                lines.append(line)
        visual = visual or formatted["visual"]
        choice_count += formatted["choice_count"]
        field_count += formatted["field_count"]
    return {
        "text": "\n".join(lines)[:7000],
        "visual": visual,
        "source": "network",
        "choiceCount": choice_count,
        "fieldCount": field_count,
    }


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
UPDATE_PENDING_FILE = RUNTIME_DIR / "update_pending.json"
UPDATE_BACKUP_DIR = RUNTIME_DIR / "backup"
WINDOW_STATE_FILE = RUNTIME_DIR / "window_state.json"
_APP_WINDOW_HANDLE = None
_APP_WINDOW_LOCK = threading.Lock()


def _list_visible_top_windows():
    """Return visible top-level Windows windows as (hwnd, title, class) tuples."""
    if os.name != "nt":
        return []
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        windows = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        def _callback(hwnd, _lparam):
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                title_buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, title_buf, length + 1)
                class_buf = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, class_buf, 256)
                windows.append((int(hwnd), title_buf.value, class_buf.value))
            except Exception:
                pass
            return True

        user32.EnumWindows(_callback, 0)
        return windows
    except Exception:
        return []


def _strip_native_window_caption(hwnd):
    """Remove the native Windows caption/title bar while keeping resize and taskbar support."""
    if os.name != "nt" or not hwnd:
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.SetWindowLongW.restype = ctypes.c_long
        user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        user32.SetWindowPos.argtypes = [
            wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_uint,
        ]
        GWL_STYLE = -16
        GWL_EXSTYLE = -20
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        WS_MINIMIZEBOX = 0x00020000
        WS_MAXIMIZEBOX = 0x00010000
        WS_SYSMENU = 0x00080000
        WS_EX_APPWINDOW = 0x00040000
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_FRAMECHANGED = 0x0020
        SWP_NOACTIVATE = 0x0010
        style = int(user32.GetWindowLongPtrW(hwnd, GWL_STYLE))
        if style == 0:
            style = int(user32.GetWindowLongW(hwnd, GWL_STYLE))
        new_style = (style & ~WS_CAPTION) | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU
        try:
            user32.SetWindowLongPtrW(hwnd, GWL_STYLE, new_style)
        except Exception:
            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)
        try:
            ex_style = int(user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE))
            user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ex_style | WS_EX_APPWINDOW)
        except Exception:
            pass
        user32.SetWindowPos(
            hwnd, 0, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED | SWP_NOACTIVATE,
        )
        return True
    except Exception:
        return False


def setup_custom_window_titlebar(existing_handles=None):
    """Find the TurboSparx app window and use the page top bar as its title bar."""
    global _APP_WINDOW_HANDLE
    if os.name != "nt":
        return None
    with _APP_WINDOW_LOCK:
        current = _APP_WINDOW_HANDLE
    if current:
        try:
            import ctypes
            if ctypes.windll.user32.IsWindow(current):
                _strip_native_window_caption(current)
                return current
        except Exception:
            pass
    existing = set(existing_handles or ())
    hwnd = None
    for _attempt in range(25):
        windows = _list_visible_top_windows()
        matches = [
            item for item in windows
            if item[0] not in existing
            and "turbosparx" in (item[1] or "").lower()
            and "chrome_widgetwin" in (item[2] or "").lower()
        ]
        if not matches:
            matches = [
                item for item in windows
                if item[0] not in existing
                and "turbosparx" in (item[1] or "").lower()
            ]
        if matches:
            hwnd = matches[0][0]
            break
        time.sleep(0.2)
    if not hwnd:
        return None
    _strip_native_window_caption(hwnd)
    with _APP_WINDOW_LOCK:
        _APP_WINDOW_HANDLE = hwnd
    return hwnd


def window_control(action):
    """Minimize, maximize, close or start dragging the desktop app window."""
    name = str(action or "").strip().lower()
    if name not in ("minimize", "maximize", "close", "drag"):
        return {"ok": False, "error": "Unknown window action."}
    if os.name != "nt":
        return {"ok": False, "error": "Window controls are only available on the Windows desktop app."}
    with _APP_WINDOW_LOCK:
        hwnd = _APP_WINDOW_HANDLE
    if not hwnd:
        return {"ok": False, "error": "The desktop window is not ready."}
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        if not user32.IsWindow(hwnd):
            return {"ok": False, "error": "The desktop window is not available."}
        SW_MINIMIZE = 6
        SW_MAXIMIZE = 3
        SW_RESTORE = 9
        WM_CLOSE = 0x0010
        WM_NCLBUTTONDOWN = 0x00A1
        HTCAPTION = 2
        if name == "minimize":
            user32.ShowWindow(hwnd, SW_MINIMIZE)
        elif name == "maximize":
            user32.ShowWindow(hwnd, SW_RESTORE if user32.IsZoomed(hwnd) else SW_MAXIMIZE)
        elif name == "close":
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        elif name == "drag":
            user32.ReleaseCapture()
            user32.SendMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, ctypes.c_ssize_t, ctypes.c_ssize_t]
            user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)
        return {"ok": True, "action": name}
    except Exception as exc:
        return {"ok": False, "error": str(exc) or "Window action failed."}


PRICING_CACHE_FILE = RUNTIME_DIR / "pricing_cache.json"
FLOW_CHECKPOINT_FILE = RUNTIME_DIR / "flow_checkpoint.json"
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
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]
    except Exception:
        return []


def save_recent_activity_entry(entry):
    items = load_recent_activity()
    if isinstance(entry, dict):
        items.append(entry)
    _atomic_json(RECENT_ACTIVITY_FILE, items)

SPARX_URL     = "https://maths.sparx-learning.com/"
DAILY_LIMIT   = 1500
PAGE_ZOOM     = 0.75
# How long to wait for Sparx's Log in button to enable after both fields were
# typed before falling back to Enter inside the password field.
LOGIN_BUTTON_ENABLE_TIMEOUT_S = 5.0

# Adaptive slow Wi-Fi / slow-PC timing (v0.9.7). Waits are scaled by the
# slowest recent page latency and extended while the browser is still loading,
# so a slow response is never mistaken for a failed click or a rejected login.
ADAPTIVE_MIN_FACTOR = 1.0
ADAPTIVE_MAX_FACTOR = 8.0
LOGIN_NAV_TIMEOUT_MS = 35000
LOGIN_NAV_ATTEMPTS = 3
LOGIN_TOTAL_TIMEOUT_S = 75.0
LOGIN_PROGRESS_EXTENSION_S = 30.0
LOGIN_MAX_TOTAL_TIMEOUT_S = 240.0
LOGIN_STATE_BODY_TIMEOUT_MS = 2000
LOGIN_SUBMIT_GUARD_S = 45.0
ACTION_MAX_BUSY_WAIT_S = 25.0
BROWSER_ERROR_URL_PREFIXES = ("chrome-error://", "edge-error://", "about:neterror")
BROWSER_ERROR_PAGE_MARKERS = (
    "this site can't be reached",
    "this site can\u2019t be reached",
    "err_timed_out",
    "err_internet_disconnected",
    "err_name_not_resolved",
    "err_connection",
    "err_network",
    "err_ssl",
    "err_address_unreachable",
    "server not found",
    "unable to connect",
    "problem loading page",
    "check your internet connection",
    "no internet",
)


class AdaptiveTiming:
    """Scale Sparx waits from observed page latency (slow Wi-Fi / slow PC).

    ``factor`` starts at 1.0, rises when an operation takes noticeably longer
    than its normal reference time (bounded by ``max_factor``) and eases back
    toward 1.0 after fast operations. A single slow load therefore buys extra
    patience without keeping timeouts inflated forever.
    """

    def __init__(self, min_factor=ADAPTIVE_MIN_FACTOR, max_factor=ADAPTIVE_MAX_FACTOR):
        self.min_factor = float(min_factor)
        self.max_factor = float(max_factor)
        self.factor = self.min_factor
        self.samples = 0

    def observe(self, elapsed_s, reference_s=1.0):
        """Record how long an operation took versus its healthy reference time."""
        elapsed = max(0.0, float(elapsed_s or 0.0))
        ref = max(0.05, float(reference_s or 0.05))
        self.samples += 1
        ratio = elapsed / ref
        if ratio <= 1.25:
            self.factor = max(self.min_factor, self.factor * 0.97)
        else:
            target = min(self.max_factor, max(self.min_factor, 1.0 + (ratio - 1.0) * 1.5))
            if target > self.factor:
                self.factor = target
        return self.factor

    def seconds(self, base_s, minimum=None, maximum=120.0):
        value = float(base_s) * self.factor
        if minimum is not None:
            value = max(float(minimum), value)
        return max(0.0, min(float(maximum), value))

    def ms(self, base_ms, minimum=None, maximum=120000):
        value = float(base_ms) * self.factor
        if minimum is not None:
            value = max(float(minimum), value)
        return int(round(max(0.0, min(float(maximum), value))))


class _NavWatch:
    """Track whether a click started a document navigation and if it is in flight."""

    def __init__(self, page):
        self.started = False
        self.pending = 0
        self._in_flight = set()
        self._page = page
        self._events = []
        self._request_handler = self._on_request
        self._finished_handler = self._on_finished
        self._nav_handler = self._on_nav
        on = getattr(page, "on", None)
        if callable(on):
            for event, handler in (
                ("request", self._request_handler),
                ("requestfinished", self._finished_handler),
                ("requestfailed", self._finished_handler),
                ("framenavigated", self._nav_handler),
            ):
                try:
                    on(event, handler)
                    self._events.append((event, handler))
                except Exception:
                    pass

    def _on_request(self, request=None, *_args):
        try:
            is_nav = request is not None and callable(getattr(request, "is_navigation_request", None)) and request.is_navigation_request()
            if is_nav:
                self.started = True
                if request not in self._in_flight:
                    self._in_flight.add(request)
                    self.pending += 1
        except Exception:
            pass

    def _on_finished(self, request=None, *_args):
        try:
            if request in self._in_flight:
                self._in_flight.discard(request)
                self.pending = max(0, self.pending - 1)
        except Exception:
            pass

    def _on_nav(self, *_args):
        self.started = True

    def stop(self):
        remove = getattr(self._page, "remove_listener", None)
        if callable(remove):
            for event, handler in self._events:
                try:
                    remove(event, handler)
                except Exception:
                    pass
        self._events = []
        self._in_flight.clear()
        self.pending = 0

# Sparx login DOM contract (verified against the live site: React school picker,
# auth.sparx-learning.com password form and the CookieScript consent banner).
COOKIE_ACCEPT_SELECTORS = (
    "#cookiescript_accept",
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
)
SCHOOL_INPUT_SELECTORS = (
    "input[placeholder*='school' i]:visible",
    "input[aria-label*='school' i]:visible",
    "input[name*='school' i]:visible",
    "input[type='search']:visible",
    "input[type='text']:visible",
)
# Underscore matters: `_SchoolResult_<hash>` is the real option, while
# `_SelectSchoolResults_<hash>` is the wrapper that used to swallow the click.
SCHOOL_OPTION_SELECTORS = (
    "[class*='SchoolResult_']:visible",
    "[role='listbox'] [role='option']:visible",
    "[role='option']:visible",
    "[class*='MenuList'] > div:visible",
    "ul[role='listbox'] li:visible",
)
USERNAME_INPUT_SELECTORS = (
    "#username",
    "input[name='username']",
    "input[autocomplete='username']",
    "input[placeholder*='sparxuser' i]",
    "input[aria-label*='username' i]",
)
PASSWORD_INPUT_SELECTORS = (
    "#password",
    "input[name='password']",
    "input[autocomplete='current-password']",
    "input[type='password']",
)
LOGIN_BUTTON_SELECTORS = (
    "button.login-button[type='submit']",
    "button.login-button",
)
MICROSOFT_LOGIN_SELECTORS = (
    "button:has-text('Microsoft'):visible",
    "a:has-text('Microsoft'):visible",
    "[role='button']:has-text('Microsoft'):visible",
    "button[aria-label*='Microsoft' i]:visible",
    "a[aria-label*='Microsoft' i]:visible",
    "button:has(img[alt*='Microsoft' i]):visible",
    "a:has(img[alt*='Microsoft' i]):visible",
)
LOGIN_MODE_PASSWORD = "password"
LOGIN_MODE_MICROSOFT = "microsoft"


def normalise_login_mode(raw):
    """Return the saved login method for a profile: password or microsoft."""
    value = str(raw or "").strip().lower()
    if value in ("microsoft", "microsoft_sso", "ms", "microsoft login", "microsoft sign in"):
        return LOGIN_MODE_MICROSOFT
    return LOGIN_MODE_PASSWORD


def profile_missing_login_fields(profile):
    """List the fields a profile needs before TurboSparx can start a session."""
    profile = profile if isinstance(profile, dict) else {}
    missing = []
    if not str(profile.get("school", "")).strip():
        missing.append("school name")
    if normalise_login_mode(profile.get("login_mode")) != LOGIN_MODE_MICROSOFT:
        if not str(profile.get("username", "")).strip():
            missing.append("Sparx username")
        if not str(profile.get("password", "")):
            missing.append("Sparx password")
    return missing

HIGHEST_FREE_MODELS = ("gemini-3.8-flash", "gemini-3.6-flash", "gemini-2.5-flash-lite")
FREE_GEMINI_MODEL_IDS = frozenset(x.lower() for x in HIGHEST_FREE_MODELS)

def model_access_tier(provider, model_id):
    """Return the billing tier for a model.

    Provider model-list endpoints do not publish billing-tier metadata. Every
    Gemini Flash / Flash-Lite model is free-tier eligible, so newly added Flash
    models are detected automatically; Pro and other Gemini models are paid.
    OpenAI and DeepSeek API inference is usage-billed (paid).
    """
    provider = str(provider or "").lower().strip()
    model_id = str(model_id or "").lower().strip().removeprefix("models/")
    if provider == "gemini" and (
        model_id in FREE_GEMINI_MODEL_IDS
        or ("flash" in model_id and "pro" not in model_id)
    ):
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


def merge_discovered_models(current_ai, provider, models):
    """Replace one provider's catalogue and auto-check newly found models.

    Gemini is treated as the free plan: only its free models join the model
    order and existing paid Gemini entries are removed from it. Paid providers
    (OpenAI, DeepSeek) auto-check every model they list.
    """
    provider = str(provider or "").lower().strip()
    gemini_paid = normalise_gemini_plan(current_ai.get("gemini_plan")) == "paid"
    clean = []
    seen = set()
    for item in models or []:
        if not isinstance(item, dict):
            continue
        model_id = str(item.get("id", "")).strip()
        if not model_id or model_id in seen:
            continue
        seen.add(model_id)
        entry = dict(item)
        entry["id"] = model_id
        entry["name"] = str(item.get("name") or model_id)
        entry["vision"] = bool(item.get("vision", True))
        entry["tier"] = model_access_tier(provider, model_id)
        clean.append(entry)
    providers = current_ai.setdefault("providers", {})
    existing = providers.get(provider) or {}
    providers[provider] = {"key": existing.get("key", ""), "models": clean}
    model_ids = {m["id"] for m in clean}
    old_order = []
    for entry in current_ai.get("model_order", []) or []:
        if not isinstance(entry, dict):
            continue
        if entry.get("provider") != provider:
            old_order.append(entry)
            continue
        if entry.get("model") not in model_ids:
            continue
        if provider == "gemini" and not gemini_paid and model_access_tier(provider, entry.get("model", "")) != "free":
            continue
        old_order.append(entry)
    known = {(x.get("provider"), x.get("model")) for x in old_order}
    for m in clean:
        tier = model_access_tier(provider, m["id"])
        if (provider, m["id"]) in known:
            continue
        if tier == "free" or provider != "gemini" or gemini_paid:
            old_order.append({"provider": provider, "model": m["id"], "name": m["name"],
                              "vision": m["vision"], "tier": tier})
    current_ai["model_order"] = old_order
    return current_ai


def normalize_theme(theme_val=None, fallback=None):
    """Every workspace uses the single dynamic ASCII inverted theme."""
    return SINGLE_THEME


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
    if os.name != "nt" and (IS_MACOS or os.environ.get("DISPLAY")):
        try:
            import tkinter
            root = tkinter.Tk()
            try:
                root.withdraw()
                return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()
            finally:
                root.destroy()
        except Exception:
            pass
    return 0, 0, 1920, 1040


def compute_window_bounds(work_area, scale=1.0, max_width=1200, max_height=675, fill=0.92):
    """Return a centered 16:9 DIP window rectangle (left, top, width, height) inside the work area."""
    try:
        area_left, area_top, area_width, area_height = (float(v or 0) for v in work_area)
    except (TypeError, ValueError):
        area_left, area_top, area_width, area_height = 0.0, 0.0, 1920.0, 1040.0
    try:
        scale = float(scale or 1.0)
    except (TypeError, ValueError):
        scale = 1.0
    if scale <= 0:
        scale = 1.0
    work_w = max(1.0, area_width / scale)
    work_h = max(1.0, area_height / scale)
    avail_w = max(1.0, work_w * fill)
    avail_h = max(1.0, work_h * fill)

    width = min(float(max_width), avail_w, avail_h * 16.0 / 9.0)
    height = width * 9.0 / 16.0
    if height > max_height:
        height = float(max_height)
        width = height * 16.0 / 9.0

    width = max(1, int(round(width)))
    height = max(1, int(round(height)))
    left = int(round(area_left / scale + (work_w - width) / 2.0))
    top = int(round(area_top / scale + (work_h - height) / 2.0))
    return left, top, width, height


def get_visible_window_handles():
    """Return top-level visible Windows handles so a newly launched browser can be found."""
    if os.name != "nt":
        return set()
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        handles = set()
        enum_cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

        def _enum(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                handles.add(int(hwnd))
            return True

        user32.EnumWindows(enum_cb_type(_enum), 0)
        return handles
    except Exception:
        return set()


def maximize_sparx_window(launch_handles=None):
    """Win32 fallback: maximize the Sparx browser as a normal OS window (never borderless)."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        enum_cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        candidates = []
        prior = set(int(h) for h in (launch_handles or ())) if launch_handles is not None else None

        def _enum(hwnd, _):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
            low = title.lower()
            if not title or "turbosparx" in low:
                return True
            if prior is not None:
                if int(hwnd) in prior:
                    return True
                hints = ("sparx", "edge", "chrome", "brave", "firefox", "chromium", "new tab", "about:blank")
                rank = 0 if any(hint in low for hint in hints) else 1
            elif "sparx maths" in low:
                rank = 1
            elif "sparx" in low:
                rank = 2
            else:
                return True
            rect = wintypes.RECT()
            try:
                user32.GetWindowRect(hwnd, ctypes.byref(rect))
                area = max(0, rect.right - rect.left) * max(0, rect.bottom - rect.top)
            except Exception:
                area = 0
            candidates.append((rank, -area, hwnd))
            return True

        user32.EnumWindows(enum_cb_type(_enum), 0)
        if not candidates:
            return False
        candidates.sort()
        hwnd = candidates[0][2]
        user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE: normal window with title bar/taskbar, not borderless fullscreen
        try:
            user32.SetForegroundWindow(hwnd)
        except Exception:
            pass
        return True
    except Exception:
        return False


def sparx_browser_launch_args(target_dsf):
    """Chromium flags for the Sparx browser: a normal OS-maximized window, never borderless fullscreen."""
    return ["--start-maximized", f"--force-device-scale-factor={target_dsf}"]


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
    Compute the browser device scale factor so the Sparx page renders at a true
    75% zoom relative to the user's screen, letting the entire question fit while
    the browser stays a normal OS-maximized window (title bar + taskbar visible).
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
    """Load the API key from apikey.enc, migrating a legacy plaintext apikey.txt once."""
    if API_KEY_ENC_FILE.exists():
        try:
            payload = json.loads(API_KEY_ENC_FILE.read_text(encoding="utf-8"))
            dec = _decrypt_secret_local(payload)
            if dec:
                _scrub_plaintext_api_key()
                return dec
        except Exception:
            pass
    plaintext_key = _read_plaintext_api_key()
    if plaintext_key:
        # One-time migration: encrypt the legacy plaintext key and leave only the
        # placeholder note in apikey.txt so no readable key remains on disk.
        try:
            save_api_key(plaintext_key)
        except Exception:
            pass
        return plaintext_key
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    return ""




AI_PROVIDERS = {
    "gemini": {"label": "Google Gemini", "base_url": "", "vision_default": True},
    "openai": {"label": "OpenAI API", "base_url": "https://api.openai.com/v1", "vision_default": False},
    "deepseek": {"label": "DeepSeek", "base_url": "https://api.deepseek.com", "vision_default": False},
}


HUD_LAYOUT_IDS = ("top-wide", "side-left", "side-right", "corner", "compact")


def normalise_hud_layout(value):
    """Return a supported HUD layout id, migrating the legacy side/island ids."""
    key = str(value or "").strip().lower()
    if key == "side":
        key = "side-right"
    elif key == "island":
        key = "corner"
    elif key in ("bottom", "bottom-compact", "mobile", "mini"):
        key = "compact"
    return key if key in HUD_LAYOUT_IDS else "corner"


def normalise_gemini_plan(value):
    """Return 'paid' only when explicitly chosen; free is the default."""
    return "paid" if str(value or "").strip().lower() == "paid" else "free"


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
        "model_order": clean_order,
        "smart_save": bool(raw.get("smart_save", True)),
        "layout": normalise_hud_layout(raw.get("layout", "corner")),
        "gemini_plan": normalise_gemini_plan(raw.get("gemini_plan")),
        "study_mode": bool(raw.get("study_mode", False)),
    }


def save_ai_config(config):
    """Persist provider keys using the app's existing machine-local encryption helper."""
    current = load_ai_config()
    incoming = config if isinstance(config, dict) else {}
    prov_in = incoming.get("providers", {}) if isinstance(incoming.get("providers"), dict) else {}
    stored = {"providers": {}, "model_order": [], "smart_save": bool(incoming.get("smart_save", current["smart_save"])),
              "layout": normalise_hud_layout(incoming.get("layout", current["layout"])),
              "gemini_plan": normalise_gemini_plan(incoming.get("gemini_plan", current.get("gemini_plan"))),
              "study_mode": bool(incoming.get("study_mode", current.get("study_mode", False)))}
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
    stored["layout"] = normalise_hud_layout(stored.get("layout"))
    _atomic_json(AI_CONFIG_FILE, stored)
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
            "smart_save": config.get("smart_save", True), "layout": config.get("layout", "corner"),
            "gemini_plan": normalise_gemini_plan(config.get("gemini_plan")),
            "study_mode": bool(config.get("study_mode", False))}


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


_API_KEY_FILE_PLACEHOLDER = (
    "# Paste your Gemini API key below, or configure it securely in Settings -> AI:\n"
    "PASTE_YOUR_GEMINI_API_KEY_HERE\n"
)


def ensure_api_key_file():
    if not API_KEY_FILE.exists() and not API_KEY_ENC_FILE.exists():
        API_KEY_FILE.write_text(_API_KEY_FILE_PLACEHOLDER, encoding="utf-8")


def _read_plaintext_api_key():
    """Return a real key line from the legacy apikey.txt, or an empty string."""
    if not API_KEY_FILE.exists():
        return ""
    try:
        for line in API_KEY_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and line != "PASTE_YOUR_GEMINI_API_KEY_HERE":
                return line
    except Exception:
        return ""
    return ""


def _scrub_plaintext_api_key():
    """Replace any leftover plaintext key in apikey.txt with the placeholder note."""
    try:
        if API_KEY_FILE.exists() and _read_plaintext_api_key():
            API_KEY_FILE.write_text(_API_KEY_FILE_PLACEHOLDER, encoding="utf-8")
    except Exception:
        pass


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
            "# You can manage or clear your key in TurboSparx Settings -> AI.\n",
            encoding="utf-8",
        )
    else:
        if API_KEY_ENC_FILE.exists():
            try:
                API_KEY_ENC_FILE.unlink()
            except Exception:
                pass
        API_KEY_FILE.write_text(_API_KEY_FILE_PLACEHOLDER, encoding="utf-8")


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


def normalise_currency(value):
    code = str(value or "USD").strip().upper()
    return code if code in CURRENCY_CODES else "USD"


def default_currency_rate(currency):
    return CURRENCY_DEFAULT_RATES.get(normalise_currency(currency), 1.0)


def parse_currency_rate(currency, value):
    """Return a positive manual rate for a non-USD currency, or 1.0 for USD."""
    code = normalise_currency(currency)
    if code == "USD":
        return 1.0
    if value is None or (isinstance(value, str) and not value.strip()):
        return default_currency_rate(code)
    if isinstance(value, bool):
        raise ValueError("Currency rate must be a number greater than 0.")
    try:
        rate = float(value)
    except (TypeError, ValueError):
        raise ValueError("Currency rate must be a number greater than 0.")
    if not math.isfinite(rate) or rate <= 0 or rate > 100000:
        raise ValueError("Currency rate must be a number greater than 0.")
    return round(rate, 6)


def normalise_currency_rate(currency, value):
    try:
        return parse_currency_rate(currency, value)
    except ValueError:
        return default_currency_rate(currency)


CURRENCY_CODES = ("USD", "GBP", "EUR")
CURRENCY_SYMBOLS = {"USD": "$", "GBP": "£", "EUR": "€"}
CURRENCY_DEFAULT_RATES = {"USD": 1.0, "GBP": 0.79, "EUR": 0.92}
UNDO_WINDOW_SECONDS = 5.0
DEFAULT_TASK_PICKER = (
    {"id": "homework", "label": "Homework", "enabled": True},
    {"id": "revision", "label": "Revision", "enabled": True},
    {"id": "times_tables", "label": "Times tables", "enabled": True},
    {"id": "flashcards", "label": "Flashcards", "enabled": True},
)


def load_usage_store():
    store = {
        "token_cap": 0,
        "spending_cap_usd": 0.0,
        "cap_action": "pause",
        "currency": "USD",
        "currency_rate": 1.0,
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
                store["currency"] = normalise_currency(data.get("currency"))
                store["currency_rate"] = normalise_currency_rate(
                    store["currency"], data.get("currency_rate", default_currency_rate(store["currency"]))
                )
                store["last_session"] = _normalize_usage_bucket(data.get("last_session"))
                store["lifetime"] = _normalize_usage_bucket(data.get("lifetime"))
                hist = data.get("history", [])
                if isinstance(hist, list):
                    store["history"] = [x for x in hist[-45:] if isinstance(x, dict) and x.get("date")]
        except Exception:
            pass
    return store


def save_usage_store(store):
    _atomic_json(USAGE_FILE, store)


def reset_usage_store(scope="session"):
    store = load_usage_store()
    store["last_session"] = _default_usage_bucket()
    if scope == "all":
        store["lifetime"] = _default_usage_bucket()
        store["history"] = []
    save_usage_store(store)
    return store


BROWSER_SUPPORT_IDS = ("brave", "chrome", "firefox", "edge", "safari")
BROWSER_PREFERENCE_IDS = ("auto", "brave", "chrome", "firefox", "edge", "safari", "chromium")
DEFAULT_BROWSER_SUPPORT = ["edge"]
WINDOWS_BROWSER_USER_CHOICE_KEY = r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice"


def normalise_browser_preference(value):
    preference = str(value or "auto").lower().strip()
    return preference if preference in BROWSER_PREFERENCE_IDS else "auto"


def normalise_browser_support(value):
    if not isinstance(value, (list, tuple, set)):
        return list(DEFAULT_BROWSER_SUPPORT)
    selected = []
    for item in value:
        browser_id = str(item or "").lower().strip()
        if browser_id in BROWSER_SUPPORT_IDS and browser_id not in selected:
            selected.append(browser_id)
    return selected


def browser_support_for_preference(preference):
    """Explicit browser choices enable exactly that browser; auto follows Windows."""
    pref = normalise_browser_preference(preference)
    if pref in BROWSER_SUPPORT_IDS:
        return [pref]
    return []


def _detect_macos_default_browser():
    """Read the macOS https handler from LaunchServices, or return None."""
    defaults = shutil.which("defaults")
    if not defaults:
        return None
    try:
        result = subprocess.run(
            [defaults, "export", "com.apple.LaunchServices/com.apple.launchservices.secure", "-"],
            capture_output=True, timeout=4,
        )
    except Exception:
        return None
    if getattr(result, "returncode", 1) != 0:
        return None
    raw = getattr(result, "stdout", b"")
    try:
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        data = plistlib.loads(raw)
    except Exception:
        return None
    handlers = data.get("LSHandlers") if isinstance(data, dict) else None
    if not isinstance(handlers, list):
        return None
    for handler in handlers:
        if not isinstance(handler, dict):
            continue
        scheme = str(handler.get("LSHandlerURLScheme") or "").strip().lower()
        if scheme and scheme != "https":
            continue
        bundle = str(handler.get("LSHandlerRoleAll") or handler.get("LSHandlerRoleViewer") or "").strip().lower()
        if bundle.startswith("com.google.chrome"):
            return "chrome"
        if bundle.startswith("org.mozilla.firefox"):
            return "firefox"
        if bundle.startswith("com.brave"):
            return "brave"
        if bundle == "com.microsoft.edgemac" or bundle.startswith("com.microsoft.edge"):
            return "edge"
        if bundle == "com.apple.safari" or bundle.startswith("com.apple.safari"):
            return "safari"
    return None


def detect_windows_default_browser():
    """Return the system default https browser id, or None."""
    if os.name != "nt":
        system = platform.system().lower()
        if system == "linux":
            xdg = shutil.which("xdg-settings")
            if xdg:
                try:
                    result = subprocess.run(
                        [xdg, "get", "default-web-browser"], capture_output=True, text=True, timeout=4,
                    )
                except Exception:
                    result = None
                name = str(getattr(result, "stdout", "") or "").strip().lower()
                if name:
                    if "brave" in name:
                        return "brave"
                    if "edge" in name:
                        return "edge"
                    if "chrome" in name or "chromium" in name:
                        return "chrome"
                    if "firefox" in name:
                        return "firefox"
        elif system == "darwin":
            return _detect_macos_default_browser()
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_BROWSER_USER_CHOICE_KEY) as key:
            prog_id = str(winreg.QueryValueEx(key, "ProgId")[0] or "").strip().lower()
    except Exception:
        return None
    if prog_id == "msedgehtm" or prog_id.startswith("msedge"):
        return "edge"
    if prog_id == "chromehtml" or prog_id.startswith("chrome"):
        return "chrome"
    if prog_id == "firefoxurl" or prog_id.startswith("firefoxurl"):
        return "firefox"
    if prog_id == "bravehtml" or prog_id.startswith("brave"):
        return "brave"
    return None


APP_ROOT_DIR = (Path(os.environ["SPARX_ROOT"]) if os.environ.get("SPARX_ROOT") else Path(__file__).resolve().parent.parent).resolve()


# ── CONFIGURABLE HOTKEYS, SCHEDULES, QUEUE PROGRESS, WINDOW GEOMETRY ────────
DEFAULT_HOTKEYS = {
    "pause": "alt+h",
    "skip": "alt+s",
    "stop": "ctrl+o",
    "screenshot": "alt+r",
}
DEFAULT_ASCII_FPS = 60
ASCII_FPS_PRESETS = (5, 15, 24, 30, 60)
MIN_CUSTOM_ASCII_FPS = 1
MAX_CUSTOM_ASCII_FPS = 360


def normalise_ascii_fps(raw):
    """Return a background frame rate choice.

    0 disables motion (one random still frame per app open), and 1-360 is a
    fixed frame rate (presets 5, 15, 24, 30 and 60 plus any custom value).
    """
    if isinstance(raw, str):
        text = raw.strip().lower()
        if text == "off":
            return 0
        raw = text
    if isinstance(raw, bool):
        return DEFAULT_ASCII_FPS
    try:
        value = int(raw)
    except (TypeError, ValueError, OverflowError):
        return DEFAULT_ASCII_FPS
    if value == 0 or MIN_CUSTOM_ASCII_FPS <= value <= MAX_CUSTOM_ASCII_FPS:
        return value
    return DEFAULT_ASCII_FPS


def normalise_ascii_mouse_reactivity(raw):
    """Return whether the background waves follow the mouse (on by default)."""
    if raw is None:
        return True
    if isinstance(raw, str):
        return raw.strip().lower() not in ("0", "false", "off", "no", "disabled")
    return bool(raw)


_WEEKDAY_NAMES = ("SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT")


def normalise_hotkeys(raw):
    """Return a complete, valid hotkey map using keyboard-package syntax."""
    result = dict(DEFAULT_HOTKEYS)
    if isinstance(raw, dict):
        for key, default in DEFAULT_HOTKEYS.items():
            value = str(raw.get(key, "") or "").strip().lower().replace(" ", "")
            if value and re.fullmatch(r"(?:(?:ctrl|alt|shift|windows)\+)*[a-z0-9_]+", value):
                result[key] = value
    used = set()
    for key in ("pause", "skip", "stop", "screenshot"):
        candidate = result[key]
        while candidate in used:
            candidate = DEFAULT_HOTKEYS[key]
            if candidate in used:
                candidate += "_key"
        result[key] = candidate
        used.add(candidate)
    return result


def normalise_schedules(raw):
    """Validate user schedules: local week day numbers (Sunday=0), HH:MM times.

    A day and time slot can only be used once; duplicate or overlapping
    day/time entries are ignored.
    """
    result = []
    seen = set()
    seen_slots = set()
    if not isinstance(raw, list):
        return result
    for item in raw[:64]:
        if not isinstance(item, dict):
            continue
        sid = str(item.get("id", "") or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", sid) or sid.lower() in seen:
            continue
        match = re.fullmatch(r"(\d{1,2}):(\d{2})", str(item.get("time", "") or "").strip())
        if not match or int(match.group(1)) > 23 or int(match.group(2)) > 59:
            continue
        days = []
        if isinstance(item.get("days"), list):
            for value in item.get("days"):
                try:
                    day = int(value)
                except (TypeError, ValueError):
                    continue
                if 0 <= day <= 6 and day not in days:
                    days.append(day)
        if not days:
            continue
        days.sort()
        time_value = f"{int(match.group(1)):02d}:{match.group(2)}"
        if any((day, time_value) in seen_slots for day in days):
            continue
        result.append({
            "id": sid,
            "days": days,
            "time": time_value,
            "queue": bool(item.get("queue", True)),
            "enabled": bool(item.get("enabled", True)),
        })
        seen.add(sid.lower())
        seen_slots.update((day, time_value) for day in days)
    return result


def _scheduled_task_name(schedule_id):
    return f"TurboSparx-Schedule-{schedule_id}"


POSIX_CRON_START = "# >>> TurboSparx schedules >>>"
POSIX_CRON_END = "# <<< TurboSparx schedules <<<"


def _sync_posix_scheduled_tasks(schedules, root):
    """Mirror enabled schedules into the current user's crontab on macOS and Linux."""
    root_path = Path(root).resolve()
    start_script = root_path / "launcher" / "unix" / "start.sh"
    enabled = [s for s in normalise_schedules(schedules) if s.get("enabled")]
    if enabled and not start_script.is_file():
        return {"ok": False, "message": "TurboSparx launcher files are missing; cannot create scheduled tasks."}
    crontab = shutil.which("crontab")
    if not crontab:
        if not enabled:
            return {"ok": True, "message": "No enabled scheduled runs."}
        return {"ok": False, "message": "Scheduled runs need the cron service on this system."}

    def run(args, input_text=None):
        return subprocess.run(args, input=input_text, capture_output=True, text=True, timeout=25)

    try:
        current_result = run([crontab, "-l"])
    except Exception as exc:
        return {"ok": False, "message": str(exc) or "Could not read the crontab."}
    current = str(getattr(current_result, "stdout", "") or "")
    if getattr(current_result, "returncode", 1) != 0:
        detail = str(getattr(current_result, "stderr", "") or "").lower()
        if "no crontab" in detail or (not current.strip() and getattr(current_result, "returncode", 1) == 1):
            current = ""
        else:
            return {"ok": False, "message": (detail.strip() or "Could not read the crontab.")[:300]}

    base = re.sub(
        rf"\n?{re.escape(POSIX_CRON_START)}.*?{re.escape(POSIX_CRON_END)}\n?",
        "\n",
        current,
        flags=re.S,
    ).strip("\n")
    if not enabled:
        if base == current.strip("\n"):
            return {"ok": True, "message": "No enabled scheduled runs."}
        new_crontab = base + "\n" if base else ""
        try:
            result = run([crontab, "-"], input_text=new_crontab)
        except Exception as exc:
            return {"ok": False, "message": str(exc) or "Could not update the crontab."}
        if getattr(result, "returncode", 0) != 0:
            detail = str(getattr(result, "stderr", "") or "Could not update the crontab.").strip()
            return {"ok": False, "message": detail[:300]}
        return {"ok": True, "message": "No enabled scheduled runs."}

    command_path = shlex.quote(str(start_script)).replace("%", "\\%")
    lines = [POSIX_CRON_START]
    messages = []
    for item in enabled:
        hour, minute = (int(part) for part in item["time"].split(":"))
        day_field = ",".join(str(day) for day in item["days"])
        day_names = ",".join(_WEEKDAY_NAMES[day] for day in item["days"])
        lines.append(
            f"{minute} {hour} * * {day_field} /bin/bash {command_path} --scheduled "
            f"# {_scheduled_task_name(item['id'])}"
        )
        messages.append(f"{item['time']} on {day_names}")
    lines.append(POSIX_CRON_END)
    new_crontab = ((base + "\n\n") if base else "") + "\n".join(lines) + "\n"
    try:
        result = run([crontab, "-"], input_text=new_crontab)
    except Exception as exc:
        return {"ok": False, "message": str(exc) or "Could not update the crontab."}
    if getattr(result, "returncode", 0) != 0:
        detail = str(getattr(result, "stderr", "") or "Could not update the crontab.").strip()
        return {"ok": False, "message": detail[:300]}
    return {"ok": True, "message": ("Scheduled tasks updated: " + "; ".join(messages))[:400]}


def sync_scheduled_tasks(schedules, old_schedules, root, runner=None):
    """Mirror enabled schedules into Task Scheduler (Windows) or crontab (macOS/Linux).

    ``runner`` is injectable so tests never invoke real ``schtasks``. Returns a
    JSON-safe ``{"ok": bool, "message": str}`` result and never raises.
    """
    if os.name != "nt" and runner is None:
        return _sync_posix_scheduled_tasks(schedules, root)
    root_path = Path(root).resolve()
    script = root_path / "launcher" / "run_hidden.vbs"
    batch = root_path / "run.bat"
    enabled = [s for s in normalise_schedules(schedules) if s.get("enabled")]
    enabled_ids = {s["id"].lower() for s in enabled}
    old_ids = {}
    for item in (old_schedules if isinstance(old_schedules, list) else []):
        if isinstance(item, dict):
            oid = str(item.get("id", "") or "").strip()
            if oid:
                old_ids[oid.lower()] = oid
    for sid in enabled:
        old_ids[sid["id"].lower()] = sid["id"]

    def run(args):
        if runner is not None:
            return runner(args)
        return subprocess.run(args, capture_output=True, text=True, timeout=25)

    messages = []
    errors = []
    for key, sid in old_ids.items():
        if key in enabled_ids:
            continue
        args = ["schtasks", "/Delete", "/TN", _scheduled_task_name(sid), "/F"]
        try:
            result = run(args)
            code = getattr(result, "returncode", 0)
            if code not in (0, None):
                detail = str(getattr(result, "stderr", "") or getattr(result, "stdout", "") or "").strip()
                if "cannot find" not in detail.lower() and "does not exist" not in detail.lower():
                    errors.append(detail or f"schtasks exited {code}")
        except Exception as exc:
            errors.append(str(exc))
    for item in enabled:
        if not script.is_file() or not batch.is_file():
            errors.append("TurboSparx launcher files are missing; cannot create scheduled tasks.")
            break
        days = ",".join(_WEEKDAY_NAMES[day] for day in item["days"])
        task_command = (
            f'"wscript.exe" "{script}" "{batch}" --scheduled'
        )
        args = [
            "schtasks", "/Create", "/TN", _scheduled_task_name(item["id"]),
            "/TR", task_command, "/SC", "WEEKLY", "/D", days,
            "/ST", item["time"], "/F",
        ]
        try:
            result = run(args)
            code = getattr(result, "returncode", 0)
            if code not in (0, None):
                detail = str(getattr(result, "stderr", "") or getattr(result, "stdout", "") or "").strip()
                errors.append(detail or f"schtasks exited {code}")
            else:
                messages.append(f"{item['time']} on {days}")
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        return {"ok": False, "message": "; ".join(errors[:3])[:500]}
    if messages:
        return {"ok": True, "message": "Scheduled tasks updated: " + "; ".join(messages)[:400]}
    return {"ok": True, "message": "No enabled scheduled runs."}


def _posix_shortcut_supported(root_path):
    return (Path(root_path) / "launcher" / "unix" / "start.sh").is_file()


def _create_posix_shortcut(shortcut_kind, clean_name, root_path):
    """Create a native launcher on macOS or Linux/ChromeOS."""
    start_script = Path(root_path).resolve() / "launcher" / "unix" / "start.sh"
    label = "Start Menu" if shortcut_kind == "startmenu" else "Desktop"
    display_name = (clean_name or "TurboSparx")[:80]
    safe_file = re.sub(r"[^A-Za-z0-9._-]+", "-", display_name).strip("-") or "TurboSparx"
    quoted_script = shlex.quote(str(start_script))
    try:
        if platform.system().lower() == "darwin":
            if shortcut_kind == "startmenu":
                dest = Path.home() / "Applications" / f"{safe_file}.app"
                macos_dir = dest / "Contents" / "MacOS"
                macos_dir.mkdir(parents=True, exist_ok=True)
                (dest / "Contents" / "Info.plist").write_text(
                    "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
                    "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" "
                    "\"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n"
                    "<plist version=\"1.0\"><dict>\n"
                    f"  <key>CFBundleName</key><string>{display_name}</string>\n"
                    "  <key>CFBundleExecutable</key><string>TurboSparx</string>\n"
                    "  <key>CFBundleIdentifier</key><string>com.x3studios.turbosparx</string>\n"
                    "  <key>CFBundlePackageType</key><string>APPL</string>\n"
                    "</dict></plist>\n",
                    encoding="utf-8",
                )
                launcher = macos_dir / "TurboSparx"
                launcher.write_text(f"#!/bin/bash\nexec /bin/bash {quoted_script} \"$@\"\n", encoding="utf-8")
                launcher.chmod(0o755)
            else:
                dest = Path.home() / "Desktop" / f"{safe_file}.command"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(f"#!/bin/bash\nexec /bin/bash {quoted_script} \"$@\"\n", encoding="utf-8")
                dest.chmod(0o755)
        else:
            exec_path = str(start_script).replace("\\", "\\\\").replace('"', '\\"')
            icon_path = str(Path(root_path).resolve() / "image.png")
            entry = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Version=1.0\n"
                f"Name={display_name}\n"
                "Comment=TurboSparx study assistant\n"
                f"Exec=/bin/bash \"{exec_path}\"\n"
                f"Path={Path(root_path).resolve()}\n"
                f"Icon={icon_path}\n"
                "Terminal=false\n"
                "Categories=Education;\n"
                "StartupNotify=true\n"
            )
            if shortcut_kind == "startmenu":
                dest = Path.home() / ".local" / "share" / "applications" / f"{safe_file.lower()}.desktop"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(entry, encoding="utf-8")
            else:
                dest = Path.home() / "Desktop" / f"{safe_file}.desktop"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(entry, encoding="utf-8")
                dest.chmod(0o755)
    except OSError as exc:
        return False, str(exc)[:300] or "Could not create the shortcut."
    return True, f"{label} shortcut created."


def create_shortcut(kind="desktop", name="", root=None):
    """Create a Desktop or Start Menu shortcut on Windows, macOS or Linux."""
    root_path = Path(root) if root else APP_ROOT_DIR
    shortcut_kind = "startmenu" if str(kind).strip().lower() in ("startmenu", "start-menu", "start_menu") else "desktop"
    clean_name = str(name or "").strip()
    if os.name != "nt" and _posix_shortcut_supported(root_path):
        return _create_posix_shortcut(shortcut_kind, clean_name, root_path)
    script = root_path / "launcher" / "ensure_folder_name.ps1"
    if not script.is_file():
        return False, "Shortcut helper launcher/ensure_folder_name.ps1 is missing."
    args = [
        "powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-WindowStyle", "Hidden", "-File", str(script), "-Root", str(root_path.resolve()),
        "-CreateShortcut", "-ShortcutKind", shortcut_kind,
    ]
    if clean_name:
        args += ["-ShortcutName", clean_name[:80]]
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=45)
    except Exception as exc:
        return False, str(exc) or "Could not create the shortcut."
    if getattr(result, "returncode", 1) == 0:
        label = "Start Menu" if shortcut_kind == "startmenu" else "Desktop"
        return True, f"{label} shortcut created."
    detail = str(getattr(result, "stderr", "") or getattr(result, "stdout", "") or "").strip()
    return False, (detail or "Could not create the shortcut.")[:300]


def _empty_window_state():
    return {"x": None, "y": None, "width": None, "height": None}


def _coerce_window_rect(data):
    if not isinstance(data, dict):
        return None
    rect = {}
    for key in ("x", "y", "width", "height"):
        try:
            value = float(data.get(key))
        except (TypeError, ValueError):
            return None
        if not math.isfinite(value):
            return None
        rect[key] = value
    if rect["width"] < 100 or rect["height"] < 100:
        return None
    return rect


def clamp_window_bounds(data, work_area=None, scale=None):
    """Clamp a saved dashboard rectangle (DIP) inside the current work area."""
    rect = _coerce_window_rect(data)
    if rect is None:
        return None
    try:
        area_left, area_top, area_width, area_height = (
            float(v or 0) for v in (work_area if work_area is not None else get_windows_work_area())
        )
    except Exception:
        area_left, area_top, area_width, area_height = 0.0, 0.0, 1920.0, 1040.0
    try:
        scale = float(scale if scale is not None else get_windows_dpi_scale())
    except (TypeError, ValueError):
        scale = 1.0
    if not math.isfinite(scale) or scale <= 0:
        scale = 1.0
    work_left = area_left / scale
    work_top = area_top / scale
    work_w = max(1.0, area_width / scale)
    work_h = max(1.0, area_height / scale)
    min_w = min(480.0, work_w)
    min_h = min(360.0, work_h)
    width = min(max(rect["width"], min_w), work_w)
    height = min(max(rect["height"], min_h), work_h)
    width_i = int(round(width))
    height_i = int(round(height))
    max_left = max(work_left, work_left + work_w - width_i)
    max_top = max(work_top, work_top + work_h - height_i)
    left = min(max(rect["x"], work_left), max_left)
    top = min(max(rect["y"], work_top), max_top)
    return {
        "x": int(round(left)),
        "y": int(round(top)),
        "width": width_i,
        "height": height_i,
    }


def load_window_state(path=None, work_area=None, scale=None):
    target = Path(path) if path is not None else WINDOW_STATE_FILE
    try:
        if not target.exists():
            return None
        data = json.loads(target.read_text(encoding="utf-8"))
    except Exception:
        return None
    return clamp_window_bounds(data, work_area=work_area, scale=scale)


def save_window_state(data, path=None, work_area=None, scale=None):
    rect = clamp_window_bounds(data, work_area=work_area, scale=scale)
    if rect is None:
        return None
    target = Path(path) if path is not None else WINDOW_STATE_FILE
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(rect, indent=2), encoding="utf-8")
        os.replace(tmp, target)
    except Exception:
        return None
    return rect


async def apply_saved_window_bounds(ctx, page, rect):
    """Apply the dashboard's saved window rectangle via CDP when available."""
    data = _coerce_window_rect(rect)
    if data is None:
        return False
    try:
        cdp = await ctx.new_cdp_session(page)
        win = await cdp.send("Browser.getWindowForTarget")
        bounds = {
            "left": int(round(data["x"])),
            "top": int(round(data["y"])),
            "width": int(round(data["width"])),
            "height": int(round(data["height"])),
        }
        await cdp.send("Browser.setWindowBounds", {
            "windowId": win["windowId"],
            "bounds": {"windowState": "normal"},
        })
        await cdp.send("Browser.setWindowBounds", {
            "windowId": win["windowId"],
            "bounds": bounds,
        })
        return True
    except Exception:
        return False


def _empty_queue_progress():
    return {
        "queue": [],
        "next_index": 0,
        "total": 0,
        "completed": 0,
        "updated_at": "",
    }


def normalise_delay_seconds(value, default=None):
    """Return a whole-number answer delay from 0 to 60 seconds."""
    message = "Answer delay must be a whole number from 0 to 60 seconds."
    if value is None:
        if default is not None:
            return default
        raise ValueError(message)
    if isinstance(value, bool):
        raise ValueError(message)
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError(message)
        seconds = int(value)
    elif isinstance(value, str):
        text = value.strip()
        if not re.fullmatch(r"[0-9]+", text):
            raise ValueError(message)
        seconds = int(text)
    elif isinstance(value, int):
        seconds = value
    else:
        raise ValueError(message)
    if seconds < 0 or seconds > 60:
        raise ValueError(message)
    return seconds


def normalise_profile_schools(raw_schools, primary=""):
    """Return a clean, de-duplicated list of school names with the primary first."""
    names = []
    primary = str(primary or "").strip()[:120]
    if isinstance(raw_schools, (list, tuple)):
        for item in raw_schools:
            name = str(item or "").strip()[:120]
            if name and name.casefold() not in {n.casefold() for n in names}:
                names.append(name)
    if primary:
        names = [primary] + [n for n in names if n.casefold() != primary.casefold()]
    return names[:12]


def profile_school_list(profile):
    """Schools saved for a profile; older single-school profiles return one entry."""
    profile = profile if isinstance(profile, dict) else {}
    return normalise_profile_schools(profile.get("schools"), profile.get("school", ""))


def normalise_profile_overrides(raw, strict=False):
    """Return per-profile overrides; empty values mean follow the global setting."""
    if not isinstance(raw, dict):
        return {}
    out = {}
    provider = str(raw.get("provider") or "").strip().lower()
    if provider in AI_PROVIDERS:
        out["provider"] = provider
    models = raw.get("model_order")
    if isinstance(models, list):
        clean = []
        seen = set()
        for item in models:
            if not isinstance(item, dict):
                continue
            mp = str(item.get("provider") or "").strip().lower()
            mm = str(item.get("model") or "").strip()
            if mp in AI_PROVIDERS and mm and (mp, mm) not in seen:
                seen.add((mp, mm))
                clean.append({
                    "provider": mp,
                    "model": mm,
                    "name": str(item.get("name") or mm),
                    "vision": bool(item.get("vision", mp == "gemini")),
                    "tier": model_access_tier(mp, mm),
                })
        if clean:
            out["model_order"] = clean
    delay = raw.get("delay_sec")
    if delay is not None and not (isinstance(delay, str) and not delay.strip()):
        try:
            out["delay_sec"] = normalise_delay_seconds(delay)
        except ValueError:
            if strict:
                raise
    layout = str(raw.get("hud_layout") or raw.get("layout") or "").strip().lower()
    if layout:
        out["hud_layout"] = normalise_hud_layout(layout)
    browser = str(raw.get("browser") or "").strip().lower()
    if browser in BROWSER_PREFERENCE_IDS:
        out["browser"] = browser
    study = raw.get("study_mode")
    if isinstance(study, bool):
        out["study_mode"] = study
    elif isinstance(study, str) and study.strip().lower() in ("true", "false", "on", "off", "1", "0"):
        out["study_mode"] = study.strip().lower() in ("true", "on", "1")
    return out


def apply_profile_model_overrides(model_order, overrides):
    """Return the model order for a profile after provider/model-order overrides."""
    overrides = overrides if isinstance(overrides, dict) else {}
    base = [dict(m) for m in (model_order or []) if isinstance(m, dict) and m.get("model")]
    override_models = overrides.get("model_order")
    provider = str(overrides.get("provider") or "").strip().lower()
    if isinstance(override_models, list) and override_models:
        chosen = [dict(m) for m in override_models if isinstance(m, dict) and m.get("model")]
        if provider:
            filtered = [m for m in chosen if str(m.get("provider") or "").lower() == provider]
            if filtered:
                chosen = filtered + [m for m in chosen if str(m.get("provider") or "").lower() != provider]
        if chosen:
            return chosen
    if provider:
        filtered = [m for m in base if str(m.get("provider") or "").lower() == provider]
        if filtered:
            return filtered
    return base


def normalise_task_picker(raw):
    """Return the ordered task picker list: homework, revision, times tables, flashcards and discovered tasks."""
    by_id = {}
    order = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                tid = str(item.get("id") or "").strip()
                label = str(item.get("label") or "").strip()[:80]
                enabled = bool(item.get("enabled", True))
            else:
                tid = ""
                label = str(item or "").strip()[:80]
                enabled = True
                if label:
                    tid = "task-" + re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")[:48]
            if not tid or tid in by_id:
                continue
            if not label:
                default = next((d for d in DEFAULT_TASK_PICKER if d["id"] == tid), None)
                label = default["label"] if default else tid
            by_id[tid] = {"id": tid, "label": label, "enabled": enabled}
            order.append(tid)
    result = []
    seen_labels = set()
    for tid in order:
        entry = by_id[tid]
        result.append(entry)
        seen_labels.add(entry["label"].casefold())
    for default in DEFAULT_TASK_PICKER:
        if default["id"] not in by_id and default["label"].casefold() not in seen_labels:
            result.append({"id": default["id"], "label": default["label"], "enabled": True})
    return result if result else [dict(item) for item in DEFAULT_TASK_PICKER]


def task_picker_add_discovered(store, label, task_type="homework"):
    """Add a task label shown by Sparx to the saved picker (in discovery order)."""
    label = re.sub(r"\s+", " ", str(label or "")).strip()[:80]
    if not label:
        return
    picker = normalise_task_picker(store.get("task_picker"))
    low = label.casefold()
    known_labels = {item["label"].casefold() for item in picker}
    if low in known_labels:
        store["task_picker"] = picker
        return
    base = "task-" + (re.sub(r"[^a-z0-9]+", "-", low).strip("-")[:44] or "item")
    tid = base
    used = {item["id"] for item in picker}
    suffix = 2
    while tid in used:
        tid = f"{base}-{suffix}"
        suffix += 1
    entry = {"id": tid, "label": label, "enabled": True}
    # Put discovered tasks after the built-in entries, before any earlier discovered ones only by append.
    picker.append(entry)
    store["task_picker"] = picker[-40:]


def task_picker_match(entry):
    """Keywords used to match a picker entry to a task row shown by Sparx."""
    tid = str(entry.get("id") or "")
    label = str(entry.get("label") or "").strip().lower()
    if tid == "homework":
        return ["task", "homework"]
    if tid == "revision":
        return ["revision", "revise"]
    if tid == "times_tables":
        return ["times table", "times-table", "timestable", "times tables", "tt club"]
    if tid == "flashcards":
        return ["flashcard"]
    return [label] if label else []


def normalise_queue_progress(raw):
    result = _empty_queue_progress()
    if not isinstance(raw, dict):
        return result
    queue = []
    if isinstance(raw.get("queue"), list):
        for item in raw["queue"]:
            name = str(item or "").strip()
            if name and name not in queue:
                queue.append(name)
    total = len(queue)
    try:
        next_index = max(0, int(raw.get("next_index", 0) or 0))
    except (TypeError, ValueError):
        next_index = 0
    try:
        completed = max(0, int(raw.get("completed", 0) or 0))
    except (TypeError, ValueError):
        completed = 0
    if total:
        next_index = min(next_index, total)
        completed = min(completed, total)
    else:
        next_index = 0
        completed = 0
    result["queue"] = queue
    result["next_index"] = next_index
    result["total"] = total
    result["completed"] = completed
    result["updated_at"] = str(raw.get("updated_at", "") or "")
    return result


def save_queue_progress(queue, next_index, completed=0, total=None, updated_at=None):
    names = []
    for item in (queue if isinstance(queue, list) else []):
        name = str(item or "").strip()
        if name and name not in names:
            names.append(name)
    payload = normalise_queue_progress({
        "queue": names,
        "next_index": next_index,
        "completed": completed,
        "total": len(names) if total is None else total,
        "updated_at": updated_at or datetime.datetime.now().isoformat(),
    })
    try:
        store = load_profiles_store()
        store["queue_progress"] = payload
        save_profiles_store(store)
    except Exception:
        pass
    return payload


def clear_queue_progress():
    payload = _empty_queue_progress()
    try:
        store = load_profiles_store()
        store["queue_progress"] = payload
        save_profiles_store(store)
    except Exception:
        pass
    return payload


def _bookwork_entries_from_activity(item):
    """Return ``(code, answer)`` pairs saved on one recent-activity entry."""
    if not isinstance(item, dict):
        return []
    entries = []
    raw = item.get("bookwork")
    if not isinstance(raw, list):
        return []
    for pair in raw:
        if isinstance(pair, dict):
            code = str(pair.get("code") or "").strip()
            answer = str(pair.get("answer") or "").strip()
            if code and answer:
                entries.append((code, answer))
    return entries


def find_recent_activity_entry(session_id):
    """Find one recent-activity entry by its ``id`` (newest wins)."""
    session_id = str(session_id or "").strip()
    if not session_id:
        return None
    for item in reversed(load_recent_activity()):
        if isinstance(item, dict) and str(item.get("id") or "") == session_id:
            return item
    return None


def _format_bookwork_duration(seconds):
    try:
        total = max(0, int(round(float(seconds or 0))))
    except (TypeError, ValueError):
        total = 0
    return f"{total // 60}m {total % 60:02d}s"


def _bookwork_session_export(item):
    """Return ``(entries, title, subtitle, slug)`` for one activity entry."""
    item = item if isinstance(item, dict) else {}
    profile = str(item.get("profile") or "Profile").strip() or "Profile"
    entries = _bookwork_entries_from_activity(item)
    bits = [profile]
    if item.get("queue_mode") or item.get("queue_total") or item.get("queue_run_id"):
        try:
            index = max(0, int(item.get("queue_index", 0) or 0)) + 1
        except (TypeError, ValueError):
            index = 1
        try:
            total = max(0, int(item.get("queue_total", 0) or 0))
        except (TypeError, ValueError):
            total = 0
        if total:
            bits.append(f"Queue {index}/{total}")
        if item.get("queue_run_id"):
            bits.append("Queue run " + str(item.get("queue_run_id")))
    bits.append("Time taken " + _format_bookwork_duration(item.get("duration_sec")))
    try:
        solved = max(0, int(item.get("solved", 0) or 0))
    except (TypeError, ValueError):
        solved = 0
    bits.append(f"{solved} solved")
    title = f"TurboSparx Bookwork - {profile}"
    subtitle = " · ".join(bits)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", profile).strip("-.") or "profile"
    return entries, title, subtitle, slug


def _bookwork_txt_line(value):
    return str(value or "").replace("\r", " ").replace("\n", " ").strip()


def _bookwork_export_txt(entries, title=None, subtitle=None):
    """Render one completed session's bookwork as a plain-text (``.txt``) file."""
    heading = _bookwork_txt_line(title) or "TurboSparx Bookwork"
    lines = [f"# {heading}"]
    subtitle_text = _bookwork_txt_line(subtitle)
    if subtitle_text:
        lines.append(f"# {subtitle_text}")
    count = len(entries)
    lines.append(
        f"# {count} saved code{'s' if count != 1 else ''} - generated "
        + datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    )
    lines.append("")
    if entries:
        for code, answer in entries:
            lines.append(f"{_bookwork_txt_line(code)} = {_bookwork_txt_line(answer)}")
    else:
        lines.append("No saved bookwork codes yet.")
    return "\n".join(lines) + "\n"


def is_scheduled_run():
    return str(os.environ.get("TURBOSPARX_SCHEDULED", "") or "").strip().lower() in ("1", "true", "yes", "on")


def scheduled_browser_headless():
    """Run POSIX scheduled sessions without a display (cron has no X server)."""
    if os.name == "nt" or not is_scheduled_run():
        return False
    display = str(os.environ.get("DISPLAY", "") or "").strip()
    wayland = str(os.environ.get("WAYLAND_DISPLAY", "") or "").strip()
    return not (display or wayland)


def notify_scheduled_done(message="Scheduled TurboSparx queue finished."):
    """Show a desktop notification for a finished scheduled run."""
    if str(os.environ.get("TURBOSPARX_DISABLE_NOTIFY", "") or "").strip().lower() in ("1", "true", "yes", "on"):
        return
    script = APP_ROOT_DIR / "launcher" / "notify_done.ps1"
    if os.name != "nt" and not script.is_file():
        try:
            if IS_MACOS and shutil.which("osascript"):
                safe = str(message)[:220].replace("\\", "\\\\").replace('"', '\\"')
                subprocess.Popen(
                    ["osascript", "-e", f'display notification "{safe}" with title "TurboSparx"'],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            elif shutil.which("notify-send"):
                subprocess.Popen(
                    ["notify-send", "TurboSparx", str(message)[:220]],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
        except Exception:
            pass
        return
    if not script.is_file():
        return
    try:
        subprocess.Popen(
            ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-WindowStyle", "Hidden", "-File", str(script),
             "-Title", "TurboSparx", "-Message", str(message)[:220]],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass


_state_lock = threading.RLock()


def _atomic_json(path, value):
    path = Path(path)
    with _state_lock:
        fd, temp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + "-")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(value, ensure_ascii=True, separators=(",", ":")))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)


def _profile_payload(store):
    payload = copy.deepcopy(store)
    for profile in payload.get("profiles", {}).values():
        if not isinstance(profile, dict):
            raise ValueError("Invalid profile record")
        password = profile.pop("password", "")
        if password:
            profile["password_enc"] = _encrypt_secret_local(json.dumps(password))
        elif "password_enc" not in profile:
            profile["password"] = ""
    return payload


def _read_profiles():
    with _state_lock:
        for path in (PROFILES_FILE, PROFILES_FILE.with_suffix(".json.bak")):
            if not path.exists():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(data, dict) or not isinstance(data.get("profiles", {}), dict):
                    raise ValueError("Invalid profile file")
                migrate = False
                for profile in data.get("profiles", {}).values():
                    if not isinstance(profile, dict):
                        raise ValueError("Invalid profile record")
                    if "password_enc" in profile:
                        raw = _decrypt_secret_local(profile["password_enc"])
                        if not raw:
                            raise RuntimeError("Saved credentials unavailable. Restore the original installation folder or account.")
                        profile["password"] = json.loads(raw)
                        del profile["password_enc"]
                    elif profile.get("password"):
                        migrate = True
            except (ValueError, TypeError, UnicodeError):
                continue
            if migrate or path != PROFILES_FILE:
                _atomic_json(PROFILES_FILE, _profile_payload(data))
            return data
        raise RuntimeError("Unable to read profiles or backup. Original files were preserved.")


def load_profiles_store():
    default = {"theme": SINGLE_THEME, "active_profile": "", "profiles": {}, "preferred_browser": "auto",
               "browser_support": [], "accent_color": "", "onboarding_complete": False,
               "queue": [], "queue_enabled": False, "auto_update": True,
               "ascii_fps": DEFAULT_ASCII_FPS,
               "ascii_mouse_reactivity": True,
               "hotkeys": dict(DEFAULT_HOTKEYS), "schedules": [],
               "queue_progress": _empty_queue_progress(),
               "task_picker": [dict(item) for item in DEFAULT_TASK_PICKER]}
    if PROFILES_FILE.exists() or PROFILES_FILE.with_suffix(".json.bak").exists():
        data = _read_profiles()
        try:
            if isinstance(data, dict):
                default["theme"] = normalize_theme(data.get("theme"), SINGLE_THEME)
                default["active_profile"] = str(data.get("active_profile", ""))
                pref = normalise_browser_preference(data.get("preferred_browser", "auto"))
                default["preferred_browser"] = pref
                if "preferred_browser" in data:
                    default["browser_support"] = browser_support_for_preference(pref)
                elif "browser_support" in data:
                    # Legacy stores only saved the old support checkbox list.
                    default["browser_support"] = normalise_browser_support(data.get("browser_support"))
                else:
                    default["browser_support"] = browser_support_for_preference(pref)
                default["accent_color"] = ""
                profs = data.get("profiles", {})
                if isinstance(profs, dict):
                    default["profiles"] = profs
                if "onboarding_complete" in data:
                    default["onboarding_complete"] = bool(data.get("onboarding_complete"))
                else:
                    # Existing installs that already hold profiles keep their workspace
                    # as-is; a fresh install (no profiles.json) starts the setup wizard.
                    default["onboarding_complete"] = bool(default["profiles"])
                profiles = default["profiles"] if isinstance(default["profiles"], dict) else {}
                queue = []
                raw_queue = data.get("queue", [])
                if isinstance(raw_queue, list):
                    for item in raw_queue:
                        qname = str(item or "").strip()
                        if qname and qname in profiles and qname not in queue:
                            queue.append(qname)
                default["queue"] = queue
                default["queue_enabled"] = bool(data.get("queue_enabled", False)) and bool(queue)
                default["auto_update"] = bool(data.get("auto_update", True))
                default["ascii_fps"] = normalise_ascii_fps(data.get("ascii_fps", DEFAULT_ASCII_FPS))
                default["ascii_mouse_reactivity"] = normalise_ascii_mouse_reactivity(
                    data.get("ascii_mouse_reactivity", True))
                default["hotkeys"] = normalise_hotkeys(data.get("hotkeys"))
                default["schedules"] = normalise_schedules(data.get("schedules"))
                progress = normalise_queue_progress(data.get("queue_progress"))
                default["queue_progress"] = progress
                if "task_picker" in data:
                    default["task_picker"] = normalise_task_picker(data.get("task_picker"))
                pending_retry = data.get("pending_retry")
                if isinstance(pending_retry, dict):
                    default["pending_retry"] = dict(pending_retry)
        except Exception:
            pass
    if not isinstance(default.get("profiles"), dict):
        default["profiles"] = {}
    if not isinstance(default.get("queue"), list):
        default["queue"] = []
    default["queue_enabled"] = bool(default.get("queue_enabled")) and bool(default["queue"])
    default["hotkeys"] = normalise_hotkeys(default.get("hotkeys"))
    default["schedules"] = normalise_schedules(default.get("schedules"))
    default["queue_progress"] = normalise_queue_progress(default.get("queue_progress"))
    default["task_picker"] = normalise_task_picker(default.get("task_picker"))
    return default


def save_profiles_store(store):
    with _state_lock:
        payload = _profile_payload(store)
        _atomic_json(PROFILES_FILE, payload)
        try:
            _atomic_json(PROFILES_FILE.with_suffix(".json.bak"), payload)
        except OSError as exc:
            print(f"[Storage] Could not refresh profile backup: {exc}")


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
    _atomic_json(SESSION_FILE, store)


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
    """Find installed desktop browsers on Windows, macOS and Linux."""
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
                if isinstance(candidate, Path):
                    if candidate.is_file():
                        return str(candidate)
                elif candidate and Path(candidate).is_file():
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

    system = platform.system().lower()
    if system == "darwin":
        app_roots = [Path.home() / "Applications", Path("/Applications")]
        mac_apps = {
            "brave": ("Brave Browser", "Brave Browser"),
            "edge": ("Microsoft Edge", "Microsoft Edge"),
            "chrome": ("Google Chrome", "Google Chrome"),
            "firefox": ("Firefox", "firefox"),
            "safari": ("Safari", "Safari"),
        }
        result = {}
        for browser_id, (app, binary) in mac_apps.items():
            candidates = [base / f"{app}.app/Contents/MacOS/{binary}" for base in app_roots]
            if browser_id == "brave" and os.environ.get("BRAVE_PATH"):
                candidates.insert(0, os.environ["BRAVE_PATH"])
            result[browser_id] = first_existing(candidates)
        return result
    if system == "linux":
        return {
            "brave": first_existing(
                [os.environ.get("BRAVE_PATH")],
                ("brave-browser", "brave-browser-stable", "brave"),
            ),
            "edge": first_existing([], ("microsoft-edge", "microsoft-edge-stable", "microsoft-edge-beta")),
            "chrome": first_existing([], ("google-chrome", "google-chrome-stable", "chrome")),
            "firefox": first_existing([], ("firefox", "firefox-esr")),
        }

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
    names = _playwright_engine_executable_names(engine)
    try:
        for folder in browser_root.glob(engine + "-*"):
            if not folder.is_dir():
                continue
            if (folder / "INSTALLATION_COMPLETE").is_file():
                return True
            for executable_name in names:
                try:
                    if next(folder.rglob(executable_name), None) is not None:
                        return True
                except OSError:
                    continue
        return False
    except OSError:
        return False


def resolve_browser(preference="auto", browser_support=None):
    """Prefer the chosen browser, then the Windows default, then safe fallbacks, then Chromium."""
    preference = normalise_browser_preference(preference)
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
        if browser_id == "safari":
            return bool(paths.get("safari"))
        if browser_id == "chromium":
            return playwright_engine_installed("chromium")
        return False

    def resolved(browser_id):
        # Chrome and Edge are launched through Playwright's supported channel API.
        # Brave and Safari are launched by their detected native executable path.
        return browser_id, paths.get(browser_id) if browser_id in ("brave", "safari") else None

    # Honour the chosen browser when its executable/engine exists.
    if preference == "chromium" and available("chromium"):
        return "chromium", None
    if preference in BROWSER_SUPPORT_IDS and available(preference):
        return resolved(preference)

    # Automatic (or a missing explicit choice) follows the Windows default browser.
    default_browser = detect_windows_default_browser()
    if default_browser and available(default_browser):
        return resolved(default_browser)

    # Safe installed fallbacks before the app-managed Chromium runtime.
    for browser_id in ("edge", "chrome", "brave", "firefox", "safari"):
        if available(browser_id):
            return resolved(browser_id)
    return "chromium", None


def browser_playwright_channel(browser_id, browser_path=None):
    """Use Playwright's supported branded channel for Chrome and Edge."""
    return {"chrome": "chrome", "edge": "msedge"}.get(str(browser_id or "").lower())


def find_brave():
    # Backwards-compatible alias used by older configuration files.
    return find_browser_paths().get("brave")


def _playwright_engine_executable_names(engine):
    """Return executable file names used by a Playwright engine on each OS."""
    engine = str(engine or "").lower().strip()
    if engine == "firefox":
        return ("firefox.exe", "firefox")
    if engine == "chromium":
        return (
            "chrome.exe", "chrome", "Chromium", "Google Chrome for Testing",
            "headless_shell", "chrome-headless-shell",
        )
    return ()


def find_playwright_engine_executable(engine):
    """Find an installed Playwright browser executable without downloading it."""
    engine = str(engine or "").lower().strip()
    names = _playwright_engine_executable_names(engine)
    if not names:
        return None
    roots = []
    env_root = str(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or "").strip()
    if env_root:
        roots.append(Path(env_root))
    roots.append(Path(RUNTIME_DIR) / "browsers")
    def revision_key(folder):
        try:
            return int(folder.name.rsplit("-", 1)[-1])
        except (AttributeError, ValueError):
            return -1

    for root in roots:
        try:
            folders = sorted(root.glob(engine + "-*"), key=revision_key, reverse=True)
        except OSError:
            continue
        for folder in folders:
            if not folder.is_dir():
                continue
            for name in names:
                try:
                    found = next((path for path in folder.rglob(name) if path.is_file()), None)
                except OSError:
                    found = None
                if found is not None:
                    return str(found)
    return None


def resolve_home_browser(preference="auto"):
    """Return ``(browser_id, executable)`` for opening the TurboSparx home page.

    The explicit preferred browser wins when installed. Automatic follows the
    Windows default browser, then installed fallbacks, then the app-managed
    Chromium engine. ``executable`` is ``None`` only when no browser was found.
    """
    pref = normalise_browser_preference(preference)
    paths = find_browser_paths()

    def installed_default():
        default_id = detect_windows_default_browser()
        if default_id and paths.get(default_id):
            return default_id, paths[default_id]
        for browser_id in ("edge", "chrome", "brave", "firefox"):
            if paths.get(browser_id):
                return browser_id, paths[browser_id]
        return None

    if pref == "auto":
        chosen = installed_default()
        if chosen:
            return chosen
        engine = find_playwright_engine_executable("chromium")
        if engine:
            return "chromium", engine
        return "auto", None

    if pref in ("edge", "chrome", "brave", "firefox", "safari"):
        if paths.get(pref):
            return pref, paths[pref]
        if pref == "firefox":
            engine = find_playwright_engine_executable("firefox")
            if engine:
                return "firefox", engine
        chosen = installed_default()
        if chosen:
            return chosen
        engine = find_playwright_engine_executable("chromium")
        if engine:
            return "chromium", engine
        return pref, None

    if pref == "chromium":
        engine = find_playwright_engine_executable("chromium")
        if engine:
            return "chromium", engine
        chosen = installed_default()
        if chosen:
            return chosen
        return "chromium", None

    return installed_default() or (pref, None)


HOME_BROWSER_LABELS = {
    "edge": "Microsoft Edge",
    "chrome": "Google Chrome",
    "brave": "Brave",
    "firefox": "Mozilla Firefox",
    "safari": "Safari",
    "chromium": "Chromium",
}

HOME_BROWSER_PROCESS_IMAGES = {
    "edge": "msedge.exe",
    "chrome": "chrome.exe",
    "brave": "brave.exe",
    "firefox": "firefox.exe",
}


def _normalised_exe_path(value):
    return str(value or "").strip().replace("\\", "/").rstrip("/").lower()


def _window_process_path(hwnd):
    """Return the normalised executable path that owns a Windows window."""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        handle = kernel32.OpenProcess(0x1000, False, pid.value)
        if not handle:
            return ""
        try:
            kernel32.QueryFullProcessImageNameW.argtypes = [
                wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
            ]
            kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
            size = wintypes.DWORD(1024)
            buf = ctypes.create_unicode_buffer(size.value)
            if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
                return _normalised_exe_path(buf.value)
        finally:
            kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
            kernel32.CloseHandle(handle)
    except Exception:
        pass
    return ""


def browser_window_is_open(browser_id, executable=None):
    """Return True when a normal (non-TurboSparx) window of this browser is open.

    A visible browser window means the next URL can be sent to that browser
    as a new tab. The TurboSparx dashboard window itself is ignored, because it
    uses an app-mode profile and is not the user's normal browser window. When
    ``executable`` is given, only windows owned by that exact browser executable
    count, so Chromium and other Chrome-named processes stay distinct.
    """
    browser_id = str(browser_id or "").lower().strip()
    if browser_id not in HOME_BROWSER_LABELS:
        return False
    image = HOME_BROWSER_PROCESS_IMAGES.get(browser_id)
    wanted_exe = _normalised_exe_path(executable)
    if os.name != "nt" or not image:
        return False
    class_name = "MozillaWindowClass" if browser_id == "firefox" else "Chrome_WidgetWin_1"
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        enum_cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        found = {"open": False}
        app_title = APP_NAME.lower()

        def _enum(hwnd, _):
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                class_buf = ctypes.create_unicode_buffer(256)
                if not user32.GetClassNameW(hwnd, class_buf, 256):
                    return True
                if class_buf.value != class_name:
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                title_buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, title_buf, length + 1)
                title = title_buf.value.strip()
                if not title or title.lower() == app_title:
                    return True
                if wanted_exe:
                    if _window_process_path(hwnd) != wanted_exe:
                        return True
                elif os.path.basename(_window_process_path(hwnd)) != image:
                    return True
                found["open"] = True
                return False
            except Exception:
                return True

        user32.EnumWindows(enum_cb_type(_enum), 0)
        return bool(found["open"])
    except Exception:
        return False


def home_browser_launch_args(browser_id, executable, url=HOME_PAGE_URL, browser_open=False):
    """Build browser arguments for a new tab or a new maximized normal window."""
    browser_id = str(browser_id or "").lower().strip()
    target = str(url or HOME_PAGE_URL)
    exe = str(executable)
    if browser_id == "safari":
        return ["open", "-a", "Safari", target]
    if browser_open:
        if browser_id == "firefox":
            return [exe, "-new-tab", target]
        return [exe, target]
    if browser_id == "firefox":
        # Force a brand-new window (the browser is not open normally), then
        # maximize_new_browser_window switches it to a normal OS-maximized window.
        return [exe, "-new-window", target]
    # A normal OS-maximized window: title bar, borders and taskbar stay visible.
    return [exe, "--start-maximized", target]


def maximize_new_browser_window(prior_handles=None, timeout=3.0, executable=None, browser_id=None):
    """Maximize a newly opened browser window as a normal OS window.

    Used for brand-new Firefox windows and as a safety net for Chromium
    browsers. ``SW_MAXIMIZE`` keeps the title bar, borders and taskbar; it is
    never borderless fullscreen. Only a new window owned by the launched
    browser counts. If the browser instead opened a new tab in an existing
    window, no new window appears and this returns False quietly.
    """
    if os.name != "nt":
        return False
    wanted_exe = _normalised_exe_path(executable)
    expected_image = HOME_BROWSER_PROCESS_IMAGES.get(str(browser_id or "").lower().strip(), "")
    prior = set()
    for handle in (prior_handles or ()):
        try:
            prior.add(int(handle))
        except (TypeError, ValueError):
            continue
    try:
        deadline = time.monotonic() + max(0.0, float(timeout))
    except (TypeError, ValueError):
        deadline = time.monotonic() + 1.5
    while True:
        try:
            import ctypes
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            enum_cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
            target = {"hwnd": None}

            def _enum(hwnd, _):
                try:
                    if int(hwnd) in prior or not user32.IsWindowVisible(hwnd):
                        return True
                    if user32.GetWindowTextLengthW(hwnd) <= 0:
                        return True
                    class_buf = ctypes.create_unicode_buffer(256)
                    if not user32.GetClassNameW(hwnd, class_buf, 256):
                        return True
                    if class_buf.value not in ("Chrome_WidgetWin_1", "MozillaWindowClass"):
                        return True
                    if wanted_exe or expected_image:
                        process_path = _window_process_path(hwnd)
                        if wanted_exe:
                            if process_path != wanted_exe:
                                return True
                        elif os.path.basename(process_path) != expected_image:
                            return True
                    target["hwnd"] = int(hwnd)
                    return False
                except Exception:
                    return True

            user32.EnumWindows(enum_cb_type(_enum), 0)
            if target["hwnd"] is not None:
                user32.ShowWindow(target["hwnd"], 3)  # SW_MAXIMIZE: normal window, not borderless
                try:
                    user32.SetForegroundWindow(target["hwnd"])
                except Exception:
                    pass
                return True
        except Exception:
            return False
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)


def open_home_in_preferred_browser(preference="auto", url=HOME_PAGE_URL):
    """Open the home page in the preferred browser.

    * Browser window already open: open a new tab in that browser.
    * Browser not open: start a new full-size, normal-border, maximized window.
      It is never sized to the TurboSparx app window and never borderless.
    """
    pref = normalise_browser_preference(preference)
    target = str(url or HOME_PAGE_URL).strip() or HOME_PAGE_URL
    browser_id, executable = resolve_home_browser(pref)
    if not executable:
        if os.name == "nt":
            try:
                os.startfile(target)  # type: ignore[attr-defined]
            except Exception as exc:
                return {
                    "ok": False,
                    "browser": browser_id or pref,
                    "url": target,
                    "error": str(exc) or "Could not open the TurboSparx home page.",
                }
            return {
                "ok": True,
                "browser": browser_id or "default",
                "browser_id": browser_id or "default",
                "url": target,
                "new_tab": True,
                "new_window": False,
                "message": "Opened the TurboSparx home page in the default browser.",
            }
        if browser_id == "auto":
            try:
                import webbrowser
                if webbrowser.open(target, new=2):
                    return {
                        "ok": True,
                        "browser": "default",
                        "browser_id": "default",
                        "url": target,
                        "new_tab": True,
                        "new_window": False,
                        "message": "Opened the TurboSparx home page in the default browser.",
                    }
            except Exception:
                pass
        return {
            "ok": False,
            "browser": browser_id or pref,
            "url": target,
            "error": "Could not find a browser to open the TurboSparx home page.",
        }
    already_open = browser_window_is_open(browser_id, executable)
    args = home_browser_launch_args(browser_id, executable, target, browser_open=already_open)
    before_handles = None if already_open else get_visible_window_handles()
    try:
        subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as exc:
        return {
            "ok": False,
            "browser": browser_id,
            "url": target,
            "error": str(exc) or "Could not open the TurboSparx home page.",
        }
    if not already_open:
        try:
            maximize_new_browser_window(
                before_handles, executable=executable, browser_id=browser_id,
            )
        except Exception:
            pass
    label = HOME_BROWSER_LABELS.get(browser_id, "your preferred browser")
    if already_open:
        message = f"Opened the TurboSparx home page in a new tab in {label}."
    else:
        message = f"Opened the TurboSparx home page in a new full-size window in {label}."
    return {
        "ok": True,
        "browser": browser_id,
        "browser_id": browser_id,
        "url": target,
        "new_tab": bool(already_open),
        "new_window": not already_open,
        "message": message,
    }


async def apply_page_window_bounds(ctx, page, max_width=1200, max_height=675, fill=0.92, maximized=False, launch_handles=None):
    """Size the browser window to a centered, resizable 16:9 rectangle inside the work area.

    When ``maximized`` is true the window is switched to the normal OS-maximized
    state (title bar and taskbar remain visible), never borderless fullscreen.
    """
    if maximized:
        try:
            cdp = await ctx.new_cdp_session(page)
            win = await cdp.send("Browser.getWindowForTarget")
            window_id = win["windowId"]
            bounds = (await cdp.send("Browser.getWindowBounds", {"windowId": window_id})).get("bounds", {})
            state = str(bounds.get("windowState", "")).lower()
            if state == "fullscreen":
                # Leave borderless fullscreen and return to a normal OS-maximized window.
                await cdp.send("Browser.setWindowBounds", {
                    "windowId": window_id,
                    "bounds": {"windowState": "normal"},
                })
                state = "normal"
            if state != "maximized":
                await cdp.send("Browser.setWindowBounds", {
                    "windowId": window_id,
                    "bounds": {"windowState": "maximized"},
                })
            return
        except Exception:
            if os.name == "nt":
                try:
                    maximize_sparx_window(launch_handles)
                except Exception:
                    pass
            return
    try:
        left, top, width, height = compute_window_bounds(
            get_windows_work_area(), get_windows_dpi_scale(),
            max_width=max_width, max_height=max_height, fill=fill,
        )
    except Exception:
        return
    try:
        cdp = await ctx.new_cdp_session(page)
        win = await cdp.send("Browser.getWindowForTarget")
        await cdp.send("Browser.setWindowBounds", {
            "windowId": win["windowId"],
            "bounds": {"windowState": "normal"},
        })
        await cdp.send("Browser.setWindowBounds", {
            "windowId": win["windowId"],
            "bounds": {"left": left, "top": top, "width": width, "height": height},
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
                        user32.ShowWindow(hwnd, 9)
                        user32.MoveWindow(hwnd, left, top, width, height, True)
                    return True

                user32.EnumWindows(enum_cb_type(_enum), 0)
            except Exception:
                pass


# ── LAUNCHER APP HTML (OKLCH PALETTES + B&W DYNAMIC TEXTURES + USAGE TRACKER + SKELETONS) ─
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
         [PROFILES_FILE, PROFILES_FILE.with_suffix(".json.bak"), SESSION_FILE, BOOKWORK_FILE]),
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


def schedule_post_exit_action(action):
    """Start a detached helper that waits for this process to exit, then clears
    downloads/cache (and relaunches setup) or deletes the whole app folder."""
    action = str(action or "").strip().lower()
    if action not in ("clear-cache", "uninstall"):
        return False, "Unknown maintenance action."
    root = APP_ROOT_DIR
    has_launcher = (root / "run.bat").is_file() or (root / "launcher" / "unix" / "start.sh").is_file()
    if not (root / "app" / "turbosparx_bot.py").is_file() or not has_launcher:
        return False, "TurboSparx could not verify its install folder. This action is only available from a complete install."
    if len(str(root)) < 8 or root == Path(root.anchor):
        return False, "Refusing to modify a drive root."
    try:
        temp_dir = Path(os.environ.get("TEMP") or tempfile.gettempdir())
        if os.name != "nt":
            from maintenance_script import _POSIX_POST_EXIT_MAINTENANCE_SCRIPT
            helper = temp_dir / f"turbosparx_maintenance_{action}_{os.getpid()}.sh"
            helper.write_text(_POSIX_POST_EXIT_MAINTENANCE_SCRIPT, encoding="utf-8")
            helper.chmod(0o700)
            subprocess.Popen(
                ["/bin/sh", str(helper), action, str(os.getpid()), str(root)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                cwd=str(temp_dir), start_new_session=True, close_fds=True,
            )
            return True, ""
        from maintenance_script import _POST_EXIT_MAINTENANCE_SCRIPT
        helper = temp_dir / f"turbosparx_maintenance_{action}_{os.getpid()}.ps1"
        helper.write_text(_POST_EXIT_MAINTENANCE_SCRIPT, encoding="utf-8-sig")
        # Do not use DETACHED_PROCESS: Windows PowerShell exits immediately
        # without running the script when it has no console.
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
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


def parse_stable_version(raw_version):
    """Parse a stable ``X.Y``, ``X.Y.Z`` or ``X.Y.Z.W`` version.

    Returns a tuple of ints padded to at least three parts (so ``1.2`` becomes
    ``(1, 2, 0)``). Tags may carry a leading ``v``. Prerelease and build
    suffixes (``-beta``, ``+build``) and versions with more than four parts
    are rejected.
    """
    text = str(raw_version or "").strip()
    match = re.fullmatch(r"[vV]?(\d+(?:\.\d+){1,3})", text)
    if not match:
        return None
    parts = [int(part) for part in match.group(1).split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def _version_sort_key(parsed):
    """Pad a parsed version to four parts so 0.9.7 == 0.9.7.0 < 0.9.7.1."""
    return tuple(parsed) + (0,) * (4 - len(parsed))


def _same_version(left, right):
    if left is None or right is None:
        return False
    return _version_sort_key(left) == _version_sort_key(right)


def _version_newer(latest, current):
    latest_tuple = parse_stable_version(latest)
    current_tuple = parse_stable_version(current)
    if latest_tuple is None or current_tuple is None:
        return False
    return _version_sort_key(latest_tuple) > _version_sort_key(current_tuple)


def _stable_release_info(payload):
    """Pick the stable TurboSparx ZIP from a GitHub ``releases/latest`` payload."""
    if not isinstance(payload, dict):
        raise ValueError("GitHub returned an invalid release payload.")
    if payload.get("draft") or payload.get("prerelease"):
        raise ValueError("The latest GitHub release is not a stable release.")
    tag = str(payload.get("tag_name", "")).strip()
    parsed = parse_stable_version(tag)
    if parsed is None:
        raise ValueError("The latest GitHub release has no stable version tag.")
    version = ".".join(str(part) for part in parsed)
    assets = payload.get("assets") if isinstance(payload.get("assets"), list) else []
    candidates = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name", "")).strip()
        url = str(asset.get("browser_download_url", "")).strip()
        if not re.fullmatch(r"TurboSparx-[A-Za-z0-9._-]+\.zip", name):
            continue
        if not url.startswith(GITHUB_DOWNLOAD_PREFIX):
            continue
        lowered = name.lower()
        if lowered.endswith(("-macos.zip", "-chromeos.zip", "-linux.zip", "-manifests.zip")):
            continue
        candidates.append((name, url, asset))
    if not candidates:
        raise ValueError("The latest GitHub release has no downloadable TurboSparx ZIP asset.")
    preferred_names = {
        f"TurboSparx-{tag}.zip",
        f"TurboSparx-v{version}.zip",
        f"TurboSparx-{version}.zip",
        f"TurboSparx-{tag}-02-windows.zip",
        f"TurboSparx-v{version}-02-windows.zip",
        f"TurboSparx-{version}-02-windows.zip",
    }
    candidates.sort(key=lambda item: (
        0 if item[0] in preferred_names else 1,
        0 if item[0].lower().endswith("-windows.zip") else 1,
        item[0].lower(),
    ))
    name, url, asset = candidates[0]
    try:
        asset_size = max(0, int(asset.get("size") or 0))
    except Exception:
        asset_size = 0
    return {
        "version": version,
        "tag": tag,
        "name": str(payload.get("name") or f"TurboSparx v{version}"),
        "html_url": str(payload.get("html_url") or GITHUB_RELEASES_LATEST_URL),
        "published_at": str(payload.get("published_at") or ""),
        "asset_name": name,
        "asset_url": url,
        "asset_size": asset_size,
        "digest": str(asset.get("digest") or ""),
    }


def fetch_latest_stable_release(timeout=15):
    """Ask the GitHub API for the latest published stable release."""
    request = Request(GITHUB_LATEST_RELEASE_API, headers={
        "User-Agent": f"TurboSparx/{APP_VERSION}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    response = urlopen(request, timeout=timeout)
    try:
        raw = response.read(2_000_001)
    finally:
        try:
            response.close()
        except Exception:
            pass
    if len(raw) > 2_000_000:
        raise ValueError("GitHub release response was too large.")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"GitHub returned unreadable release data: {exc}") from exc
    return _stable_release_info(payload)


_RELEASE_REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})


class _NoRedirectHandler(HTTPRedirectHandler):
    """Stop urllib from following GitHub's release redirect for HEAD probes."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _stable_version_from_release_location(location):
    """Extract the stable ``X.Y[.Z[.W]]`` version from a GitHub release redirect."""
    text = str(location or "").strip()
    if not text:
        return None
    try:
        target = urlparse(urljoin(GITHUB_RELEASES_LATEST_URL, text))
    except Exception:
        return None
    if target.scheme != "https":
        return None
    if (target.hostname or "").lower() not in ("github.com", "www.github.com"):
        return None
    path = unquote(target.path or "")
    segments = [segment for segment in path.split("/") if segment]
    if len(segments) != 5:
        return None
    if [segment.lower() for segment in segments[:4]] != ["x3studios", "home", "releases", "tag"]:
        return None
    parsed = parse_stable_version(segments[4])
    if parsed is None:
        return None
    return ".".join(str(part) for part in parsed)


def fetch_latest_stable_version(timeout=10, opener=None):
    """Resolve the latest published stable version with one HEAD redirect probe.

    GitHub answers ``/releases/latest`` with a lightweight 302 to
    ``/releases/tag/vX.Y.Z`` (or a four-part ``vX.Y.Z.W``). Reading only that
    Location header avoids the REST API (and its hourly unauthenticated
    quota) during the low-frequency background check.
    """
    opener = opener or build_opener(_NoRedirectHandler())
    request = Request(GITHUB_RELEASES_LATEST_URL, method="HEAD", headers={
        "User-Agent": f"TurboSparx/{APP_VERSION}",
        "Accept": "text/html",
    })
    response = None
    try:
        try:
            response = opener.open(request, timeout=timeout)
        except HTTPError as exc:
            try:
                if exc.code not in _RELEASE_REDIRECT_CODES:
                    raise
                headers = getattr(exc, "headers", None)
                location = headers.get("Location") if headers is not None else None
                version = _stable_version_from_release_location(location)
                if not version:
                    raise ValueError("GitHub's latest release redirect was not a stable TurboSparx release.")
                return version
            finally:
                try:
                    exc.close()
                except Exception:
                    pass
        status = getattr(response, "status", None)
        if status is None:
            status = getattr(response, "code", None)
        if status not in _RELEASE_REDIRECT_CODES:
            raise ValueError("GitHub did not return a latest release redirect.")
        headers = getattr(response, "headers", None)
        location = headers.get("Location") if headers is not None else None
        version = _stable_version_from_release_location(location)
        if not version:
            raise ValueError("GitHub's latest release redirect was not a stable TurboSparx release.")
        return version
    finally:
        if response is not None:
            try:
                response.close()
            except Exception:
                pass


def _update_check_for_latest_version(latest_version, current_version=None):
    """Build check_for_update-style result from the redirect version alone."""
    current = str(current_version or APP_VERSION).strip()
    current_parsed = parse_stable_version(current)
    if current_parsed is None:
        current = APP_VERSION
        current_parsed = parse_stable_version(current)
    current = ".".join(str(part) for part in current_parsed)
    latest_parsed = parse_stable_version(str(latest_version or "").strip())
    if latest_parsed is None:
        raise ValueError("The latest release version is not a stable version.")
    latest = ".".join(str(part) for part in latest_parsed)
    available = _version_newer(latest, current)
    return {
        "ok": True,
        "status": "available" if available else "up_to_date",
        "current_version": current,
        "latest_version": latest,
        "available": available,
        "release": None,
        "message": (f"TurboSparx v{latest} is available." if available
                    else f"TurboSparx is up to date (v{current})."),
    }


def check_for_update(current_version=None, release=None):
    """Return a JSON-safe update check result for the current app version."""
    current = str(current_version or APP_VERSION).strip()
    current_parsed = parse_stable_version(current)
    if current_parsed is None:
        current = APP_VERSION
        current_parsed = parse_stable_version(current)
    current = ".".join(str(part) for part in current_parsed)
    result = {
        "ok": False,
        "status": "error",
        "current_version": current,
        "latest_version": "",
        "available": False,
        "release": None,
        "message": "",
    }
    try:
        if release is None:
            release = fetch_latest_stable_release()
        if not isinstance(release, dict) or not release.get("version"):
            raise ValueError("GitHub returned release data without a version.")
        latest_parsed = parse_stable_version(str(release.get("version")))
        if latest_parsed is None:
            raise ValueError("The latest release version is not a stable version.")
        latest = ".".join(str(part) for part in latest_parsed)
        available = _version_newer(latest, current)
        result.update({
            "ok": True,
            "status": "available" if available else "up_to_date",
            "latest_version": latest,
            "available": available,
            "release": release if available else None,
            "message": (f"TurboSparx v{latest} is available." if available
                        else f"TurboSparx is up to date (v{current})."),
        })
    except Exception as exc:
        result["message"] = f"Could not check GitHub releases: {exc}"
    return result


def check_for_update_fast(current_version=None):
    """Check with the rate-limit-free release redirect probe.

    Release details are fetched from the GitHub API only when a newer stable
    version actually exists, so repeated up-to-date checks never spend the
    hourly REST API quota.
    """
    try:
        result = _update_check_for_latest_version(
            fetch_latest_stable_version(), current_version
        )
        if result.get("available"):
            try:
                release = fetch_latest_stable_release()
                if isinstance(release, dict) and release.get("version"):
                    result["release"] = release
            except Exception:
                result["release"] = None
        return result
    except Exception as exc:
        current = str(current_version or APP_VERSION).strip()
        return {
            "ok": False,
            "status": "error",
            "current_version": current or APP_VERSION,
            "latest_version": "",
            "available": False,
            "release": None,
            "message": f"Could not check GitHub releases: {exc}",
        }


def validate_update_zip(zip_path, expected_version=None):
    """Validate a downloaded release ZIP before it is allowed to overlay the app.

    Rejects path traversal, symlinks, user-state files, duplicate entries and
    oversized archives. Requires the root launcher and main app module, and
    verifies the embedded ``APP_VERSION`` when ``expected_version`` is given.
    """
    zip_path = Path(zip_path)
    expected = None
    if expected_version is not None:
        expected = parse_stable_version(str(expected_version))
        if expected is None:
            raise ValueError("Expected update version is not a stable version.")
    try:
        archive = zipfile.ZipFile(zip_path)
    except Exception as exc:
        raise ValueError(f"Update archive could not be opened: {exc}") from exc
    with archive:
        infos = archive.infolist()
        if not infos:
            raise ValueError("Update archive is empty.")
        if len(infos) > 5000:
            raise ValueError("Update archive contains too many entries.")
        names = set()
        file_names = set()
        total_size = 0
        file_count = 0
        allowed_top_level = {"README.md", "image.png", "run.bat", "app", "launcher"}
        for info in infos:
            raw = info.filename
            if not raw or "\x00" in raw or "\\" in raw or raw.startswith("/"):
                raise ValueError("Update archive contains an unsafe path.")
            is_dir = raw.endswith("/")
            clean = raw.rstrip("/")
            parts = clean.split("/")
            if not parts or any(part in ("", ".", "..") for part in parts):
                raise ValueError("Update archive contains path traversal.")
            if re.match(r"^[A-Za-z]:", parts[0]):
                raise ValueError("Update archive contains an absolute path.")
            if parts[0] not in allowed_top_level:
                raise ValueError("Update archive contains an unexpected top-level entry.")
            if len(parts) == 1 and parts[0] in ("app", "launcher") and not is_dir:
                raise ValueError("Update archive has an invalid payload directory.")
            mode = (info.external_attr >> 16) & 0xFFFF
            if (mode & 0o170000) == 0o120000:
                raise ValueError("Update archive contains a symbolic link.")
            lowered = parts[-1].lower()
            if lowered in UPDATE_STATE_FILENAMES:
                raise ValueError("Update archive must not overwrite saved user state.")
            normalized = "/".join(parts)
            if normalized in names:
                raise ValueError("Update archive contains duplicate paths.")
            names.add(normalized)
            if not is_dir:
                file_names.add(normalized)
            total_size += max(0, int(info.file_size or 0))
            if total_size > MAX_UPDATE_UNCOMPRESSED_BYTES:
                raise ValueError("Update archive is larger than the allowed limit.")
            if info.flag_bits & 0x1:
                raise ValueError("Update archive must not be encrypted.")
            if not is_dir:
                file_count += 1
        for required in ("README.md", "image.png", "run.bat", "app/turbosparx_bot.py"):
            if required not in file_names:
                raise ValueError(f"Update archive is missing {required}.")
        if not any(name.startswith("launcher/") for name in file_names):
            raise ValueError("Update archive is missing launcher/.")
        try:
            source = archive.read("app/turbosparx_bot.py")
        except Exception as exc:
            raise ValueError(f"Could not read the app version from the update: {exc}") from exc
        match = re.search(rb'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', source, re.M)
        found_raw = match.group(1).decode("utf-8", "replace") if match else ""
        found_tuple = parse_stable_version(found_raw)
        if expected is not None:
            if not _same_version(found_tuple, expected):
                raise ValueError("Update archive version does not match the latest release.")
        found_version = ".".join(str(part) for part in found_tuple) if found_tuple else ""
        version = found_version or (".".join(str(part) for part in expected) if expected else "")
    return {"ok": True, "version": version, "files": file_count, "size": total_size}


def _download_url(url, target, *, timeout=30, max_bytes=MAX_UPDATE_ZIP_BYTES, headers=None,
                  progress_callback=None):
    """Stream one URL to ``target`` with a hard byte cap."""
    request = Request(url, headers=headers or {"User-Agent": f"TurboSparx/{APP_VERSION}"})
    part_path = target.with_name(target.name + ".part")
    response = urlopen(request, timeout=timeout)
    try:
        raw_length = None
        expected_total = 0
        try:
            raw_length = response.headers.get("Content-Length")
        except Exception:
            raw_length = None
        if raw_length is not None:
            try:
                expected_total = max(0, int(raw_length))
                if expected_total > max_bytes:
                    raise ValueError("Download is larger than the allowed limit.")
            except ValueError as exc:
                if "larger" in str(exc):
                    raise
        if progress_callback:
            try:
                progress_callback("downloading", 0, expected_total)
            except Exception:
                pass
        total = 0
        with open(part_path, "wb") as handle:
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError("Download is larger than the allowed limit.")
                handle.write(chunk)
                if progress_callback:
                    try:
                        progress_callback("downloading", total, expected_total)
                    except Exception:
                        pass
        if progress_callback and expected_total <= 0:
            try:
                progress_callback("downloading", total, total)
            except Exception:
                pass
    except Exception:
        try:
            part_path.unlink(missing_ok=True)
        except Exception:
            pass
        raise
    finally:
        try:
            response.close()
        except Exception:
            pass
    if total <= 0:
        try:
            part_path.unlink(missing_ok=True)
        except Exception:
            pass
        raise ValueError("Downloaded update archive was empty.")
    part_path.replace(target)
    return target


def download_update_zip(release, dest_dir=None, timeout=30, max_bytes=MAX_UPDATE_ZIP_BYTES,
                        progress_callback=None):
    """Download the release ZIP asset into a private temporary folder."""
    if not isinstance(release, dict):
        raise ValueError("Release information is missing.")
    url = str(release.get("asset_url") or "").strip()
    name = str(release.get("asset_name") or "").strip()
    if not url.startswith(GITHUB_DOWNLOAD_PREFIX):
        raise ValueError("Update download URL is not a trusted GitHub release asset.")
    if not re.fullmatch(r"TurboSparx-[A-Za-z0-9._-]+\.zip", name):
        raise ValueError("Update asset name is invalid.")
    if dest_dir is None:
        dest_dir = Path(tempfile.mkdtemp(prefix="turbosparx_update_"))
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / name
    _download_url(url, target, timeout=timeout, max_bytes=max_bytes,
                  progress_callback=progress_callback)
    digest = release.get("digest")
    if digest:
        with target.open("rb") as stream:
            actual = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            target.unlink(missing_ok=True)
            raise ValueError("Update checksum mismatch. Download discarded.")
    return target


def _ready_update_message(version):
    version = str(version or "").strip()
    if version:
        return f"TurboSparx v{version} is ready. Restart to install."
    return "The update is ready. Restart to install."


def _update_staging_dir():
    return Path(RUNTIME_DIR) / UPDATE_STAGING_DIRNAME


def _staged_update_paths():
    staging = _update_staging_dir()
    return staging / UPDATE_STAGED_ZIP_NAME, staging / UPDATE_STAGED_META_NAME


def clear_staged_update():
    """Remove the persisted staged update archive and its metadata."""
    for path in _staged_update_paths():
        try:
            Path(path).unlink(missing_ok=True)
        except Exception:
            pass
    staging = _update_staging_dir()
    for suffix in (".tmp",):
        for name in (UPDATE_STAGED_ZIP_NAME, UPDATE_STAGED_META_NAME):
            try:
                (staging / (name + suffix)).unlink(missing_ok=True)
            except Exception:
                pass


def _persist_staged_update(zip_path, release, version, progress_callback=None):
    staging = _update_staging_dir()
    staging.mkdir(parents=True, exist_ok=True)
    zip_target, meta_target = _staged_update_paths()
    zip_tmp = staging / (UPDATE_STAGED_ZIP_NAME + ".tmp")
    meta_tmp = staging / (UPDATE_STAGED_META_NAME + ".tmp")
    try:
        source_path = Path(zip_path)
        try:
            source_size = max(0, source_path.stat().st_size)
        except Exception:
            source_size = 0
        copied = 0
        if progress_callback:
            try:
                progress_callback("staging", 0, source_size)
            except Exception:
                pass
        with open(source_path, "rb") as src, open(zip_tmp, "wb") as dst:
            while True:
                chunk = src.read(512 * 1024)
                if not chunk:
                    break
                dst.write(chunk)
                copied += len(chunk)
                if progress_callback:
                    try:
                        progress_callback("staging", copied, source_size)
                    except Exception:
                        pass
        if progress_callback and source_size <= 0:
            try:
                progress_callback("staging", copied, copied)
            except Exception:
                pass
        zip_tmp.replace(zip_target)
        meta = {
            "version": str(version or ""),
            "asset_name": str(release.get("asset_name") or ""),
            "staged_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        meta_tmp.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        meta_tmp.replace(meta_target)
    except Exception:
        for path in (zip_tmp, meta_tmp, zip_target, meta_target):
            try:
                Path(path).unlink(missing_ok=True)
            except Exception:
                pass
        raise


def load_staged_update():
    """Return metadata for a valid, newer staged update, or ``None``.

    A staged archive only counts when both the ZIP and metadata exist, the
    version is a stable release newer than the running app, and the archive
    still passes the same validation used before staging.
    """
    zip_path, meta_path = _staged_update_paths()
    if not zip_path.is_file() or not meta_path.is_file():
        if zip_path.exists() or meta_path.exists():
            clear_staged_update()
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if not isinstance(meta, dict):
            raise ValueError("Invalid staged update metadata.")
        parsed = parse_stable_version(str(meta.get("version") or ""))
        if parsed is None:
            raise ValueError("Invalid staged update version.")
        version = ".".join(str(part) for part in parsed)
        if not _version_newer(version, APP_VERSION):
            raise ValueError("Staged update is not newer than the running app.")
        info = validate_update_zip(zip_path, expected_version=version)
    except Exception:
        clear_staged_update()
        return None
    return {
        "version": version,
        "zip_path": zip_path,
        "asset_name": str(meta.get("asset_name") or ""),
        "files": int(info.get("files") or 0),
        "size": int(info.get("size") or 0),
    }


def restore_staged_update_state(update_state):
    """Mark ``update_state`` ready when a valid newer update was staged earlier."""
    if not isinstance(update_state, dict):
        return None
    staged = load_staged_update()
    if not staged:
        return None
    with UPDATE_STATE_LOCK:
        update_state.update({
            "checking": False,
            "applying": False,
            "restarting": False,
            "ready": True,
            "checked": True,
            "available": False,
            "latest_version": staged["version"],
            "status": "ready",
            "message": _ready_update_message(staged["version"]),
            "error": "",
        })
    return staged


def clear_update_pending_marker(path=None):
    """Remove the post-update launch marker once startup reaches READY.

    The post-exit helper writes ``runtime/update_pending.json`` after applying
    an update. If the updated app fails to launch, run.bat sees this marker and
    restores the snapshot in ``runtime/backup``. Reaching READY proves the new
    payload started, so the marker is no longer needed.
    """
    target = Path(path) if path is not None else UPDATE_PENDING_FILE
    try:
        target.unlink(missing_ok=True)
        return True
    except Exception:
        return False


def schedule_update_install(zip_path, wait_pid=None):
    """Start a detached helper that waits for TurboSparx to exit, applies the
    already-downloaded update ZIP and relaunches the app."""
    root = APP_ROOT_DIR
    if not (root / "run.bat").is_file() or not (root / "app" / "turbosparx_bot.py").is_file():
        return False, "TurboSparx could not verify its install folder. Updates are only available from a complete install."
    if len(str(root)) < 8 or root == Path(root.anchor):
        return False, "Refusing to update a drive root."
    zip_path = Path(zip_path)
    if not zip_path.is_file():
        return False, "The downloaded update archive could not be found."
    try:
        temp_dir = Path(os.environ.get("TEMP") or tempfile.gettempdir())
        helper = temp_dir / f"turbosparx_update_{os.getpid()}.ps1"
        helper.write_text(_POST_EXIT_UPDATE_SCRIPT, encoding="utf-8-sig")
        # CREATE_NO_WINDOW keeps the helper hidden without starting it in a
        # detached console; Windows PowerShell exits immediately and silently
        # when launched with DETACHED_PROCESS, which skipped every staged update.
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(
            ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
             "-File", str(helper), "-WaitPid", str(wait_pid if wait_pid is not None else os.getpid()),
             "-Root", str(root), "-ZipPath", str(zip_path)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            cwd=str(temp_dir), creationflags=flags, close_fds=True,
        )
    except Exception as exc:
        return False, f"Could not start the update helper: {exc}"
    return True, ""


POSIX_UPDATE_MESSAGE = (
    "Automatic in-app updates apply to the Windows package. "
    "Download the latest macOS, ChromeOS, Linux, Android or iOS build from GitHub Releases."
)


def apply_update(release, progress_callback=None):
    """Download, validate and persist the release ZIP for a manual restart.

    Staging never schedules the post-exit helper and never closes the app.
    Optional ``progress_callback(phase, done_bytes, total_bytes)`` reports
    exact byte progress while downloading and staging. Returns ``(ok, error_message)``.
    """
    if not IN_APP_UPDATES_SUPPORTED:
        return False, POSIX_UPDATE_MESSAGE
    work_dir = None
    try:
        if not isinstance(release, dict):
            raise ValueError("Release information is missing.")
        version = str(release.get("version") or "").strip()
        if parse_stable_version(version) is None:
            raise ValueError("The update release version is not a stable version.")
        work_dir = Path(tempfile.mkdtemp(prefix="turbosparx_update_"))
        zip_path = download_update_zip(release, dest_dir=work_dir,
                                       progress_callback=progress_callback)
        if progress_callback:
            try:
                progress_callback("staging", 0, max(0, zip_path.stat().st_size))
            except Exception:
                pass
        info = validate_update_zip(zip_path, expected_version=version)
        staged_version = str(info.get("version") or version)
        _persist_staged_update(zip_path, release, staged_version,
                               progress_callback=progress_callback)
        return True, ""
    except Exception as exc:
        return False, str(exc) or "The update could not be prepared."
    finally:
        if work_dir is not None:
            try:
                shutil.rmtree(work_dir, ignore_errors=True)
            except Exception:
                pass


def restart_to_install_update():
    """Start the post-exit helper for the persisted staged update."""
    if not IN_APP_UPDATES_SUPPORTED:
        return False, POSIX_UPDATE_MESSAGE
    staged = load_staged_update()
    if not staged:
        return False, "No staged update is ready to install."
    return schedule_update_install(staged["zip_path"])


def _invoke_update_applier(applier, release, progress_cb=None):
    """Call an update applier, passing a progress callback when it accepts one."""
    try:
        parameters = inspect.signature(applier).parameters.values()
    except (TypeError, ValueError):
        parameters = []
    accepts_progress = any(
        param.name == "progress_callback"
        or param.kind == inspect.Parameter.VAR_KEYWORD
        for param in parameters
    )
    if accepts_progress:
        return applier(release, progress_callback=progress_cb)
    return applier(release)


def _run_auto_update_worker(store, update_state, stop_event, probe=None,
                            update_checker=None, update_applier=None,
                            current_version=None,
                            interval=AUTO_UPDATE_INTERVAL_SECONDS,
                            update_restarter=None, on_update_started=None):
    """Check GitHub every ``interval`` seconds and report newer stable releases.

    The worker never closes, restarts or installs the app by itself.

    * On the first successful check after launch (the update was published
      while TurboSparx was closed) with Automatic updates enabled, the newer
      release is downloaded and staged automatically while reporting exact
      download/staging progress. Once staged, the worker stops and waits for
      the user to click Restart to install.
    * Updates that appear during a later check while the app is open are only
      reported as available; the yellow header notice then asks the user to
      click to download, followed by a second click to restart/install.
    * With Automatic updates disabled the worker only reports available
      releases; the user clicks to download (with progress), then clicks
      again to restart/install.

    ``update_restarter`` and ``on_update_started`` are accepted for backwards
    compatibility with existing call sites and tests; the worker never calls
    them.
    """
    probe = probe or fetch_latest_stable_version
    if update_checker is None:
        update_checker = lambda: check_for_update(current_version)  # noqa: E731
    update_applier = update_applier or apply_update
    try:
        wait_seconds = float(interval)
    except (TypeError, ValueError):
        wait_seconds = float(AUTO_UPDATE_INTERVAL_SECONDS)
    if wait_seconds <= 0:
        wait_seconds = float(AUTO_UPDATE_INTERVAL_SECONDS)
    attempted_versions = set()
    first_successful_check = True

    def _wait():
        return bool(stop_event.wait(wait_seconds))

    def _auto_enabled():
        return bool(store.get("auto_update", True))

    def _blocked():
        with UPDATE_STATE_LOCK:
            return bool(update_state.get("ready") or update_state.get("applying")
                        or update_state.get("restarting"))

    def _clear_progress():
        update_state["progress_phase"] = ""
        update_state["progress_percent"] = 100
        update_state["downloaded_bytes"] = 0
        update_state["total_bytes"] = 0

    while not stop_event.is_set():
        if _blocked():
            return
        try:
            latest_version = probe()
            check = _update_check_for_latest_version(latest_version, current_version)
        except Exception as exc:
            message = str(exc) or "Could not check for updates."
            failure = {
                "ok": False,
                "status": "error",
                "available": False,
                "message": f"Could not check GitHub releases: {message}",
            }
            if _blocked():
                return
            _apply_update_check_to_state(update_state, failure)
            if _wait():
                return
            continue
        if not check.get("available"):
            if _blocked():
                return
            _apply_update_check_to_state(update_state, check)
            first_successful_check = False
            if _wait():
                return
            continue

        candidate_version = str(check.get("latest_version") or "")
        auto_download = (
            _auto_enabled()
            and first_successful_check
            and bool(candidate_version)
            and candidate_version not in attempted_versions
        )
        if not auto_download:
            # Auto updates off, or the update appeared while the app was
            # already open: only report it so the user clicks to download.
            if _blocked():
                return
            previous_error = ""
            with UPDATE_STATE_LOCK:
                if (update_state.get("available")
                        and str(update_state.get("latest_version") or "") == candidate_version):
                    previous_error = str(update_state.get("error") or "")
            _apply_update_check_to_state(update_state, check)
            if previous_error:
                with UPDATE_STATE_LOCK:
                    if str(update_state.get("latest_version") or "") == candidate_version:
                        update_state["error"] = previous_error
            first_successful_check = False
            if _wait():
                return
            continue

        attempted_versions.add(candidate_version)
        if stop_event.is_set():
            return
        with UPDATE_STATE_LOCK:
            if update_state.get("ready") or update_state.get("applying") or update_state.get("restarting"):
                return
            update_state["checking"] = True
        try:
            full_check = update_checker()
        except Exception as exc:
            with UPDATE_STATE_LOCK:
                update_state["checking"] = False
            message = str(exc) or "Could not check for updates."
            failure = {
                "ok": False,
                "status": "error",
                "available": False,
                "message": f"Could not check GitHub releases: {message}",
            }
            if _blocked():
                return
            _apply_update_check_to_state(update_state, failure)
            if _wait():
                return
            continue
        with UPDATE_STATE_LOCK:
            update_state["checking"] = False
            blocked = bool(update_state.get("ready") or update_state.get("applying")
                           or update_state.get("restarting"))
        if blocked:
            return
        if not isinstance(full_check, dict):
            full_check = {
                "ok": False,
                "status": "error",
                "available": False,
                "latest_version": "",
                "release": None,
                "message": "The update check returned an invalid result.",
            }
        if not (full_check.get("ok") and full_check.get("available")
                and isinstance(full_check.get("release"), dict)):
            _apply_update_check_to_state(update_state, full_check)
            if _wait():
                return
            continue
        release = full_check["release"]
        version = str(release.get("version") or full_check.get("latest_version")
                      or candidate_version)
        if stop_event.is_set():
            return
        with UPDATE_STATE_LOCK:
            if update_state.get("ready") or update_state.get("applying") or update_state.get("restarting"):
                return
            update_state["applying"] = True
            update_state["checked"] = True
            update_state["available"] = False
            update_state["latest_version"] = version
            update_state["status"] = "applying"
            update_state["message"] = (
                f"Downloading TurboSparx v{version}... 0%" if version else "Downloading update... 0%"
            )
            update_state["error"] = ""
            update_state["progress_phase"] = ""
            update_state["progress_percent"] = 0
            update_state["downloaded_bytes"] = 0
            update_state["total_bytes"] = 0
        progress_cb = _record_update_progress(update_state)
        try:
            ok, err = _invoke_update_applier(update_applier, release, progress_cb)
        except Exception as exc:
            ok, err = False, str(exc) or "The update could not be prepared."
        first_successful_check = False
        if not ok:
            with UPDATE_STATE_LOCK:
                update_state["applying"] = False
                update_state["checked"] = True
                update_state["available"] = True
                update_state["latest_version"] = version
                update_state["status"] = "available"
                update_state["error"] = str(err or "The update could not be prepared.")
                update_state["message"] = str(err or "The update could not be prepared.")
                update_state["progress_phase"] = ""
                update_state["progress_percent"] = 0
                update_state["downloaded_bytes"] = 0
                update_state["total_bytes"] = 0
            # Keep this version in attempted_versions so a broken asset is not
            # downloaded again on every poll; the user may retry manually.
            if _wait():
                return
            continue
        with UPDATE_STATE_LOCK:
            update_state["applying"] = False
            update_state["restarting"] = False
            update_state["ready"] = True
            update_state["checked"] = True
            update_state["available"] = False
            update_state["latest_version"] = version
            update_state["status"] = "ready"
            update_state["message"] = _ready_update_message(version)
            update_state["error"] = ""
            _clear_progress()
        # Staged: stop polling and wait for the user to click Restart to install.
        return


_POST_EXIT_UPDATE_SCRIPT = r"""param(
    [Parameter(Mandatory=$true)][int]$WaitPid,
    [Parameter(Mandatory=$true)][string]$Root,
    [Parameter(Mandatory=$true)][string]$ZipPath,
    [string[]]$ShortcutRoot = @()
)
$ErrorActionPreference = 'SilentlyContinue'
$logFile = Join-Path $env:TEMP 'turbosparx_update.log'
$Root = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
$ZipPath = [System.IO.Path]::GetFullPath($ZipPath)
$rootPrefix = $Root + '\'
$allowedRootFiles = @('README.md', 'image.png', 'run.bat')
$allowedRootDirs = @('app', 'launcher')
$protectedStateNames = @('profiles.json', 'profiles.json.bak', 'session.json', 'usage.json', 'bookwork_codes.txt', 'ai_config.json', 'apikey.enc', 'apikey.txt', 'recent_activity.json', 'response_cache.json', 'startup_status.txt')
$manifestDir = Join-Path $Root 'runtime'
$manifestPath = Join-Path $manifestDir 'update_manifest.txt'
$backupDir = Join-Path $manifestDir 'backup'
$pendingMarkerPath = Join-Path $manifestDir 'update_pending.json'
$newVersion = ''
$backupReady = $false

function Backup-Payload([string]$rootDir) {
    if (Test-Path -LiteralPath $backupDir) { Remove-PathWithRetry $backupDir }
    New-Item -ItemType Directory -Path $backupDir -Force -ErrorAction Stop | Out-Null
    foreach ($dirName in @('app', 'launcher')) {
        $sourceDir = Join-Path $rootDir $dirName
        if (Test-Path -LiteralPath $sourceDir -PathType Container) {
            Copy-Item -LiteralPath $sourceDir -Destination (Join-Path $backupDir $dirName) -Recurse -Force -ErrorAction Stop
        }
    }
    foreach ($fileName in @('README.md', 'image.png', 'run.bat')) {
        $sourceFile = Join-Path $rootDir $fileName
        if (Test-Path -LiteralPath $sourceFile -PathType Leaf) {
            Copy-Item -LiteralPath $sourceFile -Destination (Join-Path $backupDir $fileName) -Force -ErrorAction Stop
        }
    }
}
function Restore-PayloadBackup([string]$rootDir) {
    if (-not (Test-Path -LiteralPath $backupDir -PathType Container)) { return $false }
    foreach ($dirName in @('app', 'launcher')) {
        $savedDir = Join-Path $backupDir $dirName
        $liveDir = Join-Path $rootDir $dirName
        if (Test-Path -LiteralPath $liveDir) { Remove-PathWithRetry $liveDir }
        if (Test-Path -LiteralPath $savedDir -PathType Container) {
            Copy-Item -LiteralPath $savedDir -Destination $liveDir -Recurse -Force -ErrorAction Stop
        }
    }
    foreach ($fileName in @('README.md', 'image.png', 'run.bat')) {
        $savedFile = Join-Path $backupDir $fileName
        if (Test-Path -LiteralPath $savedFile -PathType Leaf) {
            Copy-FileWithRetry $savedFile (Join-Path $rootDir $fileName)
        }
    }
    try { if (Test-Path -LiteralPath $pendingMarkerPath) { Remove-Item -LiteralPath $pendingMarkerPath -Force -ErrorAction SilentlyContinue } } catch { }
    return $true
}

function Write-UpdateLog([string]$message) {
    try { Add-Content -LiteralPath $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message) -Encoding UTF8 } catch {}
}
function Wait-TurboSparxExit {
    $deadline = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $deadline) {
        if (-not (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue)) { return }
        Start-Sleep -Milliseconds 250
    }
    Write-UpdateLog ("TurboSparx process {0} did not exit in time; stopping it." -f $WaitPid)
    try { Stop-Process -Id $WaitPid -Force -ErrorAction SilentlyContinue } catch { }
    Start-Sleep -Milliseconds 800
}
function Stop-RootProcesses {
    for ($round = 0; $round -lt 5; $round++) {
        $found = $false
        try {
            $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
                if (-not $_ -or $_.ProcessId -eq $PID) { return $false }
                if ($_.Name -match '^(explorer|winlogon|csrss|wininit|services|lsass|smss|System|Idle|dwm|sihost|taskhostw|fontdrvhost)\.exe$') { return $false }
                $exe = [string]$_.ExecutablePath
                $cmd = [string]$_.CommandLine
                if ($exe -and $exe.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
                if ($cmd -and $cmd.IndexOf($Root, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -and $cmd.IndexOf('turbosparx_update', [System.StringComparison]::OrdinalIgnoreCase) -lt 0) { return $true }
                return $false
            }
            foreach ($proc in @($procs)) {
                $found = $true
                try {
                    Write-UpdateLog ("Stopping leftover process {0} ({1})." -f $proc.Name, $proc.ProcessId)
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
function Remove-PathWithRetry([string]$target) {
    if (-not (Test-Path -LiteralPath $target)) { return }
    for ($i = 0; $i -lt 20; $i++) {
        try {
            Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction Stop
            if (-not (Test-Path -LiteralPath $target)) { return }
        } catch { }
        Start-Sleep -Milliseconds 300
    }
    if (Test-Path -LiteralPath $target) { throw ("Could not remove " + $target) }
}
function Copy-FileWithRetry([string]$source, [string]$target) {
    $parent = Split-Path -Parent $target
    if ($parent -and -not (Test-Path -LiteralPath $parent -PathType Container)) {
        New-Item -ItemType Directory -Path $parent -Force -ErrorAction Stop | Out-Null
    }
    if (Test-Path -LiteralPath $target -PathType Container) { Remove-PathWithRetry $target }
    for ($i = 0; $i -lt 20; $i++) {
        try {
            Copy-Item -LiteralPath $source -Destination $target -Force -ErrorAction Stop
            if (Test-Path -LiteralPath $target -PathType Leaf) { return }
        } catch { }
        Start-Sleep -Milliseconds 300
    }
    throw ("Could not replace " + $target)
}
function Sync-PayloadDirectory([string]$source, [string]$destination) {
    # Mirror the update directory exactly: overwrite every shipped file and
    # delete destination entries that the new release no longer ships.
    if (-not (Test-Path -LiteralPath $destination -PathType Container)) {
        if (Test-Path -LiteralPath $destination -PathType Leaf) { Remove-PathWithRetry $destination }
        New-Item -ItemType Directory -Path $destination -Force -ErrorAction Stop | Out-Null
    }
    $sourceMap = @{}
    foreach ($child in @(Get-ChildItem -LiteralPath $source -Force -ErrorAction Stop)) {
        $sourceMap[$child.Name.ToLowerInvariant()] = $child
    }
    foreach ($child in @($sourceMap.Values)) {
        $target = Join-Path $destination $child.Name
        if ($child.PSIsContainer) {
            Sync-PayloadDirectory $child.FullName $target
        } else {
            Copy-FileWithRetry $child.FullName $target
        }
    }
    foreach ($existing in @(Get-ChildItem -LiteralPath $destination -Force -ErrorAction Stop)) {
        $lower = $existing.Name.ToLowerInvariant()
        if ($sourceMap.ContainsKey($lower)) { continue }
        if ((-not $existing.PSIsContainer) -and ($protectedStateNames -contains $lower)) { continue }
        Remove-PathWithRetry $existing.FullName
    }
}
function Add-PayloadFiles([string]$directory, [string]$prefix, $list) {
    foreach ($child in @(Get-ChildItem -LiteralPath $directory -Force -ErrorAction Stop)) {
        $relative = $prefix + '/' + $child.Name
        if ($child.PSIsContainer) {
            Add-PayloadFiles $child.FullName $relative $list
        } else {
            $list.Add($relative)
        }
    }
}
function Get-PayloadRelativePaths([string]$stage) {
    # Walk the extracted tree by name instead of slicing FullName strings so
    # 8.3 short paths (for example RUNNER~1) and long paths always agree.
    $list = New-Object System.Collections.Generic.List[string]
    foreach ($entry in @(Get-ChildItem -LiteralPath $stage -Force -ErrorAction Stop)) {
        if ($entry.PSIsContainer) {
            Add-PayloadFiles $entry.FullName $entry.Name $list
        } else {
            $list.Add($entry.Name)
        }
    }
    return $list.ToArray()
}
function Remove-RetiredPayloadFiles([string[]]$oldPaths, [string[]]$newPaths) {
    $newMap = @{}
    foreach ($item in @($newPaths)) {
        if ($item) { $newMap[([string]$item).ToLowerInvariant()] = $true }
    }
    foreach ($item in @($oldPaths)) {
        $rel = ([string]$item).Trim().Replace('\', '/')
        if (-not $rel) { continue }
        if ($newMap.ContainsKey($rel.ToLowerInvariant())) { continue }
        if ($rel.StartsWith('/') -or $rel -match '^[A-Za-z]:' -or $rel -match '(^|/)\.\.(/|$)') { continue }
        $segments = @($rel.Split('/') | Where-Object { $_ })
        if ($segments.Count -lt 1) { continue }
        $first = $segments[0].ToLowerInvariant()
        if (($allowedRootFiles -notcontains $first) -and ($allowedRootDirs -notcontains $first)) { continue }
        $last = $segments[$segments.Count - 1].ToLowerInvariant()
        if ($protectedStateNames -contains $last) { continue }
        if ($segments.Count -eq 1) {
            $target = Join-Path $Root $segments[0]
            if (Test-Path -LiteralPath $target -PathType Leaf) { Remove-PathWithRetry $target }
            continue
        }
        $target = Join-Path $Root (($segments[0..($segments.Count - 1)]) -join '\')
        $full = [System.IO.Path]::GetFullPath($target)
        if (-not $full.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { continue }
        if (Test-Path -LiteralPath $full -PathType Leaf) { Remove-PathWithRetry $full }
    }
}
function Get-ArchiveVersion([string]$stageDir, [string]$zipPath) {
    $botPath = Join-Path $stageDir 'app\turbosparx_bot.py'
    if (Test-Path -LiteralPath $botPath -PathType Leaf) {
        try {
            $text = [System.IO.File]::ReadAllText($botPath)
            $match = [regex]::Match($text, '(?m)^APP_VERSION\s*=\s*"([^"]+)"')
            if ($match.Success) {
                $value = ([string]$match.Groups[1].Value).Trim() -replace '^[vV]', ''
                if ($value -match '^\d+(\.\d+){1,3}$') { return $value }
            }
        } catch { }
    }
    $metaPath = Join-Path (Split-Path -Parent $zipPath) 'pending-update.json'
    if (Test-Path -LiteralPath $metaPath -PathType Leaf) {
        try {
            $meta = Get-Content -LiteralPath $metaPath -Raw -ErrorAction Stop | ConvertFrom-Json
            $value = ([string]$meta.version).Trim() -replace '^[vV]', ''
            if ($value -match '^\d+(\.\d+){1,3}$') { return $value }
        } catch { }
    }
    return ''
}
function Rename-InstallRoot([string]$currentRoot, [string]$version) {
    if (-not $version) { return $currentRoot }
    $leaf = Split-Path -Leaf $currentRoot
    $match = [regex]::Match($leaf, '^(?i)(TurboSparx-)(v?)(\d+(?:\.\d+){1,3})$')
    if (-not $match.Success) { return $currentRoot }
    $newLeaf = $match.Groups[1].Value + $match.Groups[2].Value + $version
    if ($newLeaf -ieq $leaf) { return $currentRoot }
    $parent = Split-Path -Parent $currentRoot
    if (-not $parent) { return $currentRoot }
    $target = Join-Path $parent $newLeaf
    if (Test-Path -LiteralPath $target) {
        Write-UpdateLog ("install folder rename skipped; target exists: " + $target)
        return $currentRoot
    }
    for ($i = 0; $i -lt 20; $i++) {
        try {
            Move-Item -LiteralPath $currentRoot -Destination $target -ErrorAction Stop
            if ((Test-Path -LiteralPath $target -PathType Container) -and (-not (Test-Path -LiteralPath $currentRoot))) {
                Write-UpdateLog ("renamed install folder to " + $target)
                return $target
            }
        } catch { }
        Start-Sleep -Milliseconds 300
    }
    Write-UpdateLog ("install folder rename failed: " + $leaf + " -> " + $newLeaf)
    return $currentRoot
}
function Replace-PathText([string]$text, [string]$oldRoot, [string]$newRoot) {
    if (-not $text) { return $text }
    $pattern = [regex]::Escape($oldRoot)
    $replacement = $newRoot.Replace('$', '$$')
    return [regex]::Replace($text, $pattern, $replacement, [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
}
function Update-ShortcutFiles([string]$oldRoot, [string]$newRoot, [string[]]$roots) {
    $seen = @{}
    $dirs = New-Object System.Collections.Generic.List[string]
    foreach ($dir in @($roots)) {
        if (-not $dir) { continue }
        try { $clean = [System.IO.Path]::GetFullPath([string]$dir).TrimEnd('\') } catch { continue }
        if (-not (Test-Path -LiteralPath $clean -PathType Container)) { continue }
        $key = $clean.ToLowerInvariant()
        if ($seen.ContainsKey($key)) { continue }
        $seen[$key] = $true
        $dirs.Add($clean)
    }
    if ($dirs.Count -eq 0) { return }
    $shell = $null
    try { $shell = New-Object -ComObject WScript.Shell } catch { return }
    $updated = 0
    foreach ($dir in $dirs) {
        $links = @(Get-ChildItem -LiteralPath $dir -Recurse -File -Force -Filter '*.lnk' -ErrorAction SilentlyContinue)
        foreach ($link in $links) {
            try {
                $shortcut = $shell.CreateShortcut($link.FullName)
                $changed = $false
                $targetPath = [string]$shortcut.TargetPath
                $replaced = Replace-PathText $targetPath $oldRoot $newRoot
                if ($replaced -ne $targetPath) { $shortcut.TargetPath = $replaced; $changed = $true }
                $arguments = [string]$shortcut.Arguments
                $replaced = Replace-PathText $arguments $oldRoot $newRoot
                if ($replaced -ne $arguments) { $shortcut.Arguments = $replaced; $changed = $true }
                $workingDir = [string]$shortcut.WorkingDirectory
                $replaced = Replace-PathText $workingDir $oldRoot $newRoot
                if ($replaced -ne $workingDir) { $shortcut.WorkingDirectory = $replaced; $changed = $true }
                $iconLocation = [string]$shortcut.IconLocation
                $replaced = Replace-PathText $iconLocation $oldRoot $newRoot
                if ($replaced -ne $iconLocation) { $shortcut.IconLocation = $replaced; $changed = $true }
                if ($changed) { $shortcut.Save(); $updated++ }
            } catch { }
        }
    }
    if ($updated -gt 0) { Write-UpdateLog ("updated shortcuts: " + $updated) }
}
function Get-ShortcutRoots([string[]]$customRoots) {
    if ($customRoots -and $customRoots.Count -gt 0) { return @($customRoots) }
    $list = New-Object System.Collections.Generic.List[string]
    foreach ($id in @('Desktop', 'Programs', 'Startup', 'CommonDesktopDirectory', 'CommonPrograms', 'CommonStartup')) {
        try {
            $path = [Environment]::GetFolderPath($id)
            if ($path) { $list.Add($path) }
        } catch { }
    }
    if ($env:USERPROFILE) { $list.Add((Join-Path $env:USERPROFILE 'Desktop')) }
    if ($env:PUBLIC) {
        $list.Add((Join-Path $env:PUBLIC 'Desktop'))
        $list.Add((Join-Path $env:PUBLIC 'Start Menu\Programs'))
        $list.Add((Join-Path $env:PUBLIC 'Start Menu\Startup'))
    }
    if ($env:APPDATA) {
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'))
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Startup'))
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch'))
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'))
    }
    if ($env:ProgramData) {
        $list.Add((Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs'))
        $list.Add((Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Startup'))
    }
    return $list.ToArray()
}
function Update-VenvConfig([string]$newRoot, [string]$oldRoot) {
    foreach ($relative in @(
        'runtime\venv\pyvenv.cfg',
        'runtime\venv\Scripts\activate',
        'runtime\venv\Scripts\activate.bat',
        'runtime\venv\Scripts\Activate.ps1',
        'runtime\venv\Scripts\deactivate.bat'
    )) {
        $target = Join-Path $newRoot $relative
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { continue }
        try {
            $text = [System.IO.File]::ReadAllText($target)
            $updated = Replace-PathText $text $oldRoot $newRoot
            if ($updated -ne $text) { [System.IO.File]::WriteAllText($target, $updated) }
        } catch { }
    }
}
function Write-PayloadManifest([string[]]$paths) {
    if (-not (Test-Path -LiteralPath $manifestDir -PathType Container)) {
        New-Item -ItemType Directory -Path $manifestDir -Force -ErrorAction Stop | Out-Null
    }
    $sorted = @($paths | Sort-Object -Unique)
    $temp = $manifestPath + '.tmp'
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllLines($temp, [string[]]$sorted, $encoding)
    if (Test-Path -LiteralPath $manifestPath -PathType Leaf) {
        Remove-Item -LiteralPath $manifestPath -Force -ErrorAction Stop
    }
    Move-Item -LiteralPath $temp -Destination $manifestPath -Force -ErrorAction Stop
}
function Start-TurboSparx {
    $launcher = Join-Path $Root 'run.bat'
    if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) { return }
    try {
        Start-Sleep -Milliseconds 500
        Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /c call "' + $launcher + '"') -WorkingDirectory $env:TEMP -WindowStyle Hidden
        Write-UpdateLog 'Reloaded run.bat'
    } catch { Write-UpdateLog ("Failed to reload run.bat: " + $_.Exception.Message) }
}
Write-UpdateLog ("helper started pid={0} wait_pid={1} root={2}" -f $PID, $WaitPid, $Root)
Wait-TurboSparxExit
Start-Sleep -Milliseconds 900
Stop-RootProcesses
Write-UpdateLog ("update start pid={0} root={1} zip={2}" -f $WaitPid, $Root, $ZipPath)
$stage = Join-Path $env:TEMP ("turbosparx_update_stage_" + $PID)
$ok = $false
try {
    if (-not (Test-Path -LiteralPath $ZipPath -PathType Leaf)) { throw 'Update archive is missing.' }
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction Stop }
    New-Item -ItemType Directory -Path $stage -Force -ErrorAction Stop | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction Stop
    [System.IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $stage)
    $topEntries = @(Get-ChildItem -LiteralPath $stage -Force -ErrorAction Stop)
    foreach ($entry in $topEntries) {
        $lower = $entry.Name.ToLowerInvariant()
        if ($entry.PSIsContainer) {
            if ($allowedRootDirs -notcontains $lower) { throw ("Unexpected folder in update: " + $entry.Name) }
        } else {
            if ($allowedRootFiles -notcontains $lower) { throw ("Unexpected file in update: " + $entry.Name) }
        }
    }
    foreach ($requiredFile in $allowedRootFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $stage $requiredFile) -PathType Leaf)) { throw ("Update archive is missing " + $requiredFile) }
    }
    foreach ($requiredDir in $allowedRootDirs) {
        if (-not (Test-Path -LiteralPath (Join-Path $stage $requiredDir) -PathType Container)) { throw ("Update archive is missing " + $requiredDir + "/") }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $stage 'app\turbosparx_bot.py') -PathType Leaf)) { throw 'Update archive is incomplete.' }
    $newPayload = @(Get-PayloadRelativePaths $stage)
    foreach ($rel in $newPayload) {
        $relParts = @(([string]$rel).Split('/'))
        if ($relParts.Count -lt 1) { continue }
        $leaf = $relParts[$relParts.Count - 1].ToLowerInvariant()
        if ($protectedStateNames -contains $leaf) { throw 'Update archive must not contain saved user state.' }
    }
    $oldPayload = @()
    if (Test-Path -LiteralPath $manifestPath -PathType Leaf) {
        try {
            $oldPayload = @(Get-Content -LiteralPath $manifestPath -ErrorAction Stop | ForEach-Object { ([string]$_).Trim() } | Where-Object { $_ })
        } catch { $oldPayload = @() }
    }
    Backup-Payload $Root
    $backupReady = $true
    $newVersion = Get-ArchiveVersion $stage $ZipPath
    Sync-PayloadDirectory (Join-Path $stage 'app') (Join-Path $Root 'app')
    Sync-PayloadDirectory (Join-Path $stage 'launcher') (Join-Path $Root 'launcher')
    foreach ($rootFile in $allowedRootFiles) {
        $entry = Get-ChildItem -LiteralPath $stage -Force -ErrorAction Stop | Where-Object { (-not $_.PSIsContainer) -and ($_.Name.ToLowerInvariant() -eq $rootFile.ToLowerInvariant()) } | Select-Object -First 1
        if (-not $entry) { throw ("Update archive is missing " + $rootFile) }
        Copy-FileWithRetry $entry.FullName (Join-Path $Root $entry.Name)
    }
    Remove-RetiredPayloadFiles $oldPayload $newPayload
    Write-PayloadManifest $newPayload
    $pending = @{
        version = $newVersion
        applied_at = (Get-Date).ToString('o')
        backup = 'runtime/backup'
        root = $Root
    } | ConvertTo-Json -Compress
    $pendingTmp = $pendingMarkerPath + '.tmp'
    [System.IO.File]::WriteAllText($pendingTmp, $pending, (New-Object System.Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $pendingTmp -Destination $pendingMarkerPath -Force -ErrorAction Stop
    $ok = $true
    Write-UpdateLog 'update applied and backup snapshot saved'
} catch {
    Write-UpdateLog ("update failed: " + $_.Exception.Message)
    if ($backupReady) {
        try {
            if (Restore-PayloadBackup $Root) { Write-UpdateLog 'payload restored after failed update apply' }
        } catch { Write-UpdateLog ("backup restore failed: " + $_.Exception.Message) }
    }
} finally {
    try { if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue } } catch { }
    if ($ok) {
        try { if (Test-Path -LiteralPath $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force -ErrorAction SilentlyContinue } } catch { }
        try {
            $stagedMeta = Join-Path (Split-Path -Parent $ZipPath) 'pending-update.json'
            if (Test-Path -LiteralPath $stagedMeta -PathType Leaf) { Remove-Item -LiteralPath $stagedMeta -Force -ErrorAction SilentlyContinue }
        } catch { }
    }
}
if ($ok) {
    $oldRoot = $Root
    $renamedRoot = Rename-InstallRoot $Root $newVersion
    if ($renamedRoot -and ($renamedRoot -ne $oldRoot)) {
        $Root = $renamedRoot
        $rootPrefix = $Root + '\'
        $manifestDir = Join-Path $Root 'runtime'
        $manifestPath = Join-Path $manifestDir 'update_manifest.txt'
        Update-ShortcutFiles $oldRoot $Root (Get-ShortcutRoots $ShortcutRoot)
        Update-VenvConfig $Root $oldRoot
    }
}
if ($ok -or (Test-Path -LiteralPath (Join-Path $Root 'run.bat') -PathType Leaf)) {
    Start-TurboSparx
}
"""


APP_MAX_POST_BYTES = 1_048_576
PAIRING_CODE_TTL_SECONDS = 600
PAIRING_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAIRING_CODE_FAILURE_LIMIT = 20
PAIRING_CODE_LOCKOUT_SECONDS = 60.0


def _lan_ipv4_addresses():
    """Return non-loopback IPv4 addresses for this PC, best effort.

    Hostname resolution covers adapters with registered names, and a UDP
    ``connect`` (which sends no packets) finds the outbound interface. Falls
    back to ``127.0.0.1`` when no LAN address is available.
    """
    addresses = []

    def _add(value):
        text = str(value or "").strip()
        parts = text.split(".")
        if len(parts) != 4:
            return
        try:
            octets = [int(part) for part in parts]
        except (TypeError, ValueError):
            return
        if any(octet < 0 or octet > 255 for octet in octets):
            return
        if octets[0] in (0, 127):
            return
        if octets[0] == 169 and octets[1] == 254:
            return
        if text not in addresses:
            addresses.append(text)

    try:
        host = socket.gethostname()
        for info in socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_STREAM):
            try:
                _add(info[4][0])
            except (IndexError, TypeError):
                continue
    except OSError:
        pass
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("8.8.8.8", 80))
            _add(probe.getsockname()[0])
        finally:
            probe.close()
    except OSError:
        pass
    if not addresses:
        addresses.append("127.0.0.1")
    return addresses


def make_app_handler(store, session_store, usage_store, app_token, on_launched=None,
                     on_maintenance_started=None, schedule_action=None,
                     update_checker=None, update_applier=None, on_update_started=None,
                     update_state=None, update_restarter=None,
                     schedule_registrar=None, shortcut_creator=None,
                     changelog_state=None, home_opener=None,
                     auto_resume_queue=False):
    """Build the dashboard ``BaseHTTPRequestHandler`` bound to the given state.

    Every ``/api/*`` request must present the per-launch token in ``X-App-Token``
    or a paired-device token in ``X-Pair-Token`` (obtained from the unauthenticated
    ``/api/pair`` endpoint using a short-lived code). State-changing POSTs must
    also carry a same-origin ``Origin`` header; paired devices may also use local
    WebView origins or the LAN dashboard origin. The uninstall endpoint
    additionally requires ``{"confirm": "UNINSTALL"}`` in the body, so a stray
    request can never delete the install folder.
    """
    page_html = (
        LAUNCHER_HTML
        .replace("__APP_TOKEN__", app_token)
        .replace("__APP_VERSION__", APP_VERSION)
        .replace("__APP_NAME__", APP_NAME)
        .replace("__APP_BRAND__", APP_BRAND)
        .replace("__AUTO_RESUME_QUEUE__", "true" if auto_resume_queue else "false")
    ).encode("utf-8")
    schedule_action = schedule_action or schedule_post_exit_action
    update_checker = update_checker or check_for_update_fast
    update_applier = update_applier or apply_update
    update_restarter = update_restarter or restart_to_install_update
    schedule_registrar = schedule_registrar or (
        lambda schedules, old_schedules: sync_scheduled_tasks(schedules, old_schedules, APP_ROOT_DIR)
    )
    shortcut_creator = shortcut_creator or (
        lambda kind, name="": create_shortcut(kind, name, APP_ROOT_DIR)
    )
    if not isinstance(update_state, dict):
        update_state = _empty_update_state()
    if not isinstance(changelog_state, dict):
        changelog_state = _empty_changelog_state()
    last_manual_update_check = {"at": 0.0, "retry_after": UPDATE_CHECK_RETRY_SECONDS}
    undo_lock = threading.Lock()
    pending_undos = {}
    maintenance_state = {"pending": False, "error": ""}

    def _undo_window_seconds():
        try:
            return max(0.0, float(UNDO_WINDOW_SECONDS))
        except Exception:
            return 5.0

    def _run_expired_undo(token):
        with undo_lock:
            entry = pending_undos.pop(token, None)
        if not entry:
            return
        if entry.get("kind") != "clear-cache":
            return
        maint = entry.get("maintenance") or maintenance_state
        try:
            ok, err = entry["schedule"]("clear-cache")
        except Exception as exc:
            ok, err = False, str(exc) or "Could not clear cache."
        if ok:
            maint["pending"] = False
            maint["error"] = ""
            callback = entry.get("on_maintenance")
            if callback:
                try:
                    callback()
                except Exception:
                    pass
        else:
            maint["pending"] = False
            maint["error"] = str(err or "Could not clear cache.")

    def _register_undo(kind, label, *, restore=None, snapshot=None, schedule=None, on_maintenance=None):
        token = secrets.token_hex(12)
        delay = _undo_window_seconds()
        with undo_lock:
            entry = {
                "kind": kind,
                "label": label,
                "restore": restore,
                "snapshot": snapshot,
                "schedule": schedule,
                "on_maintenance": on_maintenance,
                "maintenance": maintenance_state,
                "expires_at": time.time() + delay,
            }
            timer = threading.Timer(delay, _run_expired_undo, args=(token,))
            timer.daemon = True
            entry["timer"] = timer
            pending_undos[token] = entry
            timer.start()
        return {
            "token": token,
            "seconds": max(1, int(round(delay))),
            "label": label,
            "expires_at": entry["expires_at"],
        }

    def _cancel_undo(token):
        if not token:
            return None
        with undo_lock:
            entry = pending_undos.pop(token, None)
        if not entry:
            return None
        timer = entry.get("timer")
        if timer:
            try:
                timer.cancel()
            except Exception:
                pass
        return entry

    def _normalised_queue():
        profiles = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
        raw_queue = store.get("queue")
        if not isinstance(raw_queue, list):
            return []
        cleaned = []
        for entry in raw_queue:
            qname = str(entry or "").strip()
            if qname and qname in profiles and qname not in cleaned:
                cleaned.append(qname)
        return cleaned

    def _queue_enabled(queue_names=None):
        names = _normalised_queue() if queue_names is None else queue_names
        return bool(store.get("queue_enabled", False)) and bool(names)

    # PC pairing state: a short-lived code shown in Settings on the PC and a
    # map of paired device token -> details. Paired devices are saved under
    # runtime/paired_devices.json so a pairing lasts until it is disconnected,
    # even after the PC app restarts.
    pairing_lock = threading.Lock()
    pairing_state = {"code": "", "expires_at": 0.0, "failures": 0, "locked_until": 0.0}
    paired_devices = {}

    def _paired_devices_file():
        return Path(RUNTIME_DIR) / "paired_devices.json"

    def _load_paired_devices():
        try:
            raw = _paired_devices_file().read_text(encoding="utf-8")
            data = json.loads(raw)
        except Exception:
            return {}
        if not isinstance(data, dict):
            return {}
        loaded = {}
        for token, device in data.items():
            token_text = str(token or "").strip()
            if not token_text or not isinstance(device, dict):
                continue
            device_id = str(device.get("id") or "").strip() or secrets.token_hex(8)
            loaded[token_text] = {
                "id": device_id,
                "name": str(device.get("name") or "Paired device")[:80],
                "created_at": str(device.get("created_at") or ""),
                "last_seen": str(device.get("last_seen") or ""),
            }
        return loaded

    def _save_paired_devices_locked():
        try:
            path = _paired_devices_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(paired_devices, indent=2), encoding="utf-8")
            os.replace(tmp, path)
        except Exception:
            pass

    paired_devices.update(_load_paired_devices())

    def _pairing_iso_now():
        return datetime.datetime.now().astimezone().isoformat(timespec="seconds")

    def _normalise_pairing_code(value):
        return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())

    def _generate_pairing_code():
        raw = "".join(secrets.choice(PAIRING_CODE_ALPHABET) for _ in range(6))
        return f"{raw[:3]}-{raw[3:]}"

    def _pairing_devices_snapshot_locked():
        return [
            {
                "id": device["id"],
                "name": device["name"],
                "created_at": device["created_at"],
                "last_seen": device["last_seen"],
            }
            for device in paired_devices.values()
        ]

    def _pairing_devices_snapshot():
        with pairing_lock:
            return _pairing_devices_snapshot_locked()

    def _pairing_addresses(port):
        addresses = _lan_ipv4_addresses()
        return addresses, [f"http://{address}:{port}/" for address in addresses]

    def _pairing_info_payload(port):
        now = time.time()
        with pairing_lock:
            if pairing_state["code"] and now >= float(pairing_state["expires_at"] or 0.0):
                pairing_state["code"] = ""
                pairing_state["expires_at"] = 0.0
            code = pairing_state["code"]
            expires_at = float(pairing_state["expires_at"]) if code else None
            devices = _pairing_devices_snapshot_locked()
        addresses, urls = _pairing_addresses(port)
        return {
            "ok": True,
            "enabled": True,
            "code": code,
            "expires_at": expires_at,
            "ttl_seconds": max(0, int(math.ceil((expires_at or 0.0) - now))) if code else 0,
            "port": port,
            "addresses": addresses,
            "urls": urls,
            "devices": devices,
        }

    def _pairing_summary(port):
        now = time.time()
        with pairing_lock:
            if pairing_state["code"] and now >= float(pairing_state["expires_at"] or 0.0):
                pairing_state["code"] = ""
                pairing_state["expires_at"] = 0.0
            code_active = bool(pairing_state["code"])
            devices = _pairing_devices_snapshot_locked()
            device_count = len(devices)
        addresses, urls = _pairing_addresses(port)
        return {
            "enabled": True,
            "port": port,
            "addresses": addresses,
            "urls": urls,
            "code_active": code_active,
            "device_count": device_count,
            "devices": devices,
        }

    class AppHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def _cors_origin(self):
            origin = (self.headers.get("Origin") or "").strip()
            if not origin or origin.lower() == "null":
                return "*"
            return origin

        def _send_cors_headers(self):
            self.send_header("Access-Control-Allow-Origin", self._cors_origin())
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-App-Token, X-Pair-Token")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

        def _send_json(self, obj, code=200):
            if isinstance(obj, dict) and "profiles" in obj and self._token_kind() == "pair":
                obj = copy.deepcopy(obj)
                for profile in obj["profiles"].values():
                    if isinstance(profile, dict):
                        profile["has_password"] = bool(profile.pop("password", None))
                        profile.pop("password_enc", None)
            raw = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(raw)

        def _desktop_origins(self):
            port = self.server.server_address[1]
            return {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}

        def _allowed_origins(self):
            port = self.server.server_address[1]
            origins = set(self._desktop_origins())
            for address in _lan_ipv4_addresses():
                origins.add(f"http://{address}:{port}")
            origins.update({
                "null",
                "file://",
                "http://localhost",
                "https://localhost",
                "capacitor://localhost",
                "https://appassets.androidplatform.net",
            })
            return origins

        def _is_local_lan_origin(self, origin):
            if not origin:
                return False
            if origin in self._allowed_origins():
                return True
            try:
                parsed = urlparse(origin)
                host = (parsed.hostname or "").lower()
                port = parsed.port
            except ValueError:
                return False
            if parsed.scheme not in ("http", "https"):
                return False
            if port != self.server.server_address[1] or not host:
                return False
            if host == "localhost" or host == socket.gethostname().lower():
                return True
            octets = host.split(".")
            if len(octets) != 4:
                return False
            try:
                values = [int(part) for part in octets]
            except ValueError:
                return False
            if any(value < 0 or value > 255 for value in values):
                return False
            if values[0] == 127 or values[0] == 10:
                return True
            if values[0] == 192 and values[1] == 168:
                return True
            if values[0] == 172 and 16 <= values[1] <= 31:
                return True
            if values[0] == 169 and values[1] == 254:
                return True
            return False

        def _pair_device_for_token(self):
            supplied = (self.headers.get("X-Pair-Token") or "").strip()
            if not supplied:
                return None
            now = time.time()
            with pairing_lock:
                for token, device in paired_devices.items():
                    if hmac.compare_digest(supplied, token):
                        if isinstance(device, dict):
                            device["last_seen"] = _pairing_iso_now()
                            return dict(device)
                return None

        def _token_kind(self):
            supplied = self.headers.get("X-App-Token", "")
            if supplied and hmac.compare_digest(supplied, app_token):
                return "app"
            if self._pair_device_for_token() is not None:
                return "pair"
            return ""

        def _has_valid_token(self):
            return bool(self._token_kind())

        def _deny(self, code, message):
            self._send_json({"ok": False, "error": message}, code)

        def _drain_request_body(self, limit=APP_MAX_POST_BYTES):
            """Consume the request body before an error reply.

            Closing the socket with unread request bytes makes Windows send a
            TCP reset, which can hide the JSON error from the client. Draining
            (bounded by ``limit``) lets the response arrive intact.
            """
            try:
                length = int(self.headers.get("Content-Length", 0) or 0)
            except (TypeError, ValueError):
                return
            if length <= 0 or length > limit:
                return
            remaining = length
            try:
                while remaining > 0:
                    chunk = self.rfile.read(min(remaining, 65536))
                    if not chunk:
                        break
                    remaining -= len(chunk)
            except Exception:
                pass

        def _check_api_access(self, require_origin=False, app_only=False):
            """Reject cross-origin, token-less or oversized API requests.

            ``app_only`` is used for desktop-only management actions (creating
            pairing codes, revoking paired devices): those require the
            per-launch app token and a strict desktop Origin, so a paired
            phone or tablet can never mint codes or disconnect other devices.
            """
            if require_origin:
                origin = (self.headers.get("Origin") or "").strip()
                auth = self._token_kind()
                if auth == "pair" and not app_only:
                    # Paired mobile apps post from a local WebView or the LAN
                    # dashboard origin; they never need a desktop Origin header.
                    origin_ok = (
                        not origin
                        or origin == "null"
                        or origin.startswith("file://")
                        or self._is_local_lan_origin(origin)
                    )
                else:
                    # App-token and unauthenticated requests keep the strict
                    # desktop same-origin rule.
                    origin_ok = origin in self._desktop_origins()
                if not origin_ok:
                    self._drain_request_body()
                    self._deny(403, "Cross-origin request rejected.")
                    return False
                if not auth or (app_only and auth != "app"):
                    self._drain_request_body()
                    self._deny(403, "Missing or invalid app token.")
                    return False
                return True
            if not self._has_valid_token():
                self._drain_request_body()
                self._deny(403, "Missing or invalid app token.")
                return False
            return True

        def _handle_pair_request(self, data):
            """Exchange a valid pairing code for a long-lived device token."""
            supplied = _normalise_pairing_code(data.get("code"))
            raw_name = re.sub(r"[\x00-\x1f\x7f]+", " ", str(data.get("device_name") or ""))
            device_name = raw_name.strip()[:80] or "Paired device"
            now = time.time()
            with pairing_lock:
                if pairing_state["locked_until"] and now < float(pairing_state["locked_until"]):
                    status, payload = 429, {
                        "ok": False,
                        "error": "Too many failed pairing attempts. Try again later.",
                    }
                else:
                    active_code = ""
                    if pairing_state["code"]:
                        if now < float(pairing_state["expires_at"] or 0.0):
                            active_code = pairing_state["code"]
                        else:
                            pairing_state["code"] = ""
                            pairing_state["expires_at"] = 0.0
                    valid = bool(supplied) and bool(active_code) and hmac.compare_digest(
                        supplied, _normalise_pairing_code(active_code)
                    )
                    if not valid:
                        pairing_state["failures"] = int(pairing_state.get("failures") or 0) + 1
                        if pairing_state["failures"] >= PAIRING_CODE_FAILURE_LIMIT:
                            pairing_state["failures"] = 0
                            pairing_state["locked_until"] = now + PAIRING_CODE_LOCKOUT_SECONDS
                        status, payload = 403, {
                            "ok": False,
                            "error": "Invalid or expired pairing code.",
                        }
                    else:
                        pairing_state["failures"] = 0
                        pairing_state["locked_until"] = 0.0
                        device_id = secrets.token_hex(8)
                        token = secrets.token_urlsafe(32)
                        stamp = _pairing_iso_now()
                        paired_devices[token] = {
                            "id": device_id,
                            "name": device_name,
                            "created_at": stamp,
                            "last_seen": stamp,
                        }
                        _save_paired_devices_locked()
                        status, payload = 200, {
                            "ok": True,
                            "token": token,
                            "device_id": device_id,
                            "device_name": device_name,
                            "server_name": "TurboSparx",
                            "expires_in": None,
                        }
            self._send_json(payload, status)

        def do_OPTIONS(self):
            self.send_response(204)
            self._send_cors_headers()
            self.send_header("Access-Control-Max-Age", "600")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _is_loopback_client(self):
            host = str(self.client_address[0] if self.client_address else "")
            return host in ("127.0.0.1", "::1", "::ffff:127.0.0.1") or host.startswith("127.")

        def do_GET(self):
            if self.path.startswith("/api/") and not self._check_api_access():
                return
            if self.path == "/" or self.path.startswith("/?"):
                if not self._is_loopback_client():
                    # The dashboard HTML embeds the per-launch app token, so the
                    # LAN listener only serves the pairing API; phones and tablets
                    # use the bundled app and the unauthenticated /api/pair route.
                    raw = (
                        b"TurboSparx is running on the PC. Open TurboSparx on the PC and "
                        b"generate a pairing code in Settings > Phone & Tablet."
                    )
                    self.send_response(403)
                    self.send_header("Content-Type", "text/plain; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                    return
                raw = page_html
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
                    if icon_name == "provider-gemini.svg":
                        # Keep the updated provider mark inside the app payload so
                        # existing installs do not depend on setup-only icon downloads.
                        raw = GEMINI_PROVIDER_ICON_SVG.encode("utf-8")
                    elif icon_name == "bolt.svg":
                        raw = TURBOSPARX_BOLT_ICON_SVG.encode("utf-8")
                    elif icon_name == "bolt-mask.svg":
                        raw = TURBOSPARX_BOLT_MASK_SVG.encode("utf-8")
                    elif icon_path.is_file():
                        raw = icon_path.read_bytes()
                    else:
                        self.send_response(404)
                        self.end_headers()
                        return
                    self.send_response(200)
                    self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)
                else:
                    self.send_response(404)
                    self.end_headers()
            elif self.path.split("?", 1)[0] == "/api/pairing/info":
                if self._token_kind() == "pair":
                    self._send_json(_pairing_summary(self.server.server_address[1]))
                else:
                    self._send_json(_pairing_info_payload(self.server.server_address[1]))
            elif self.path == "/api/state":
                queue_names = _normalised_queue()
                self._send_json({
                    "theme": SINGLE_THEME,
                    "version": APP_VERSION,
                    "app_name": APP_NAME,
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
                    "preferred_browser": normalise_browser_preference(store.get("preferred_browser", "auto")),
                    "browser_support": browser_support_for_preference(store.get("preferred_browser", "auto")),
                    "recent_activity": load_recent_activity(),
                    "onboarding_complete": bool(store.get("onboarding_complete", False)),
                    "queue": queue_names,
                    "queue_enabled": _queue_enabled(queue_names),
                    "queue_progress": normalise_queue_progress(store.get("queue_progress")),
                    "hotkeys": normalise_hotkeys(store.get("hotkeys")),
                    "schedules": normalise_schedules(store.get("schedules")),
                    "auto_update": bool(store.get("auto_update", True)),
                    "ascii_fps": normalise_ascii_fps(store.get("ascii_fps", DEFAULT_ASCII_FPS)),
                    "ascii_mouse_reactivity": normalise_ascii_mouse_reactivity(
                        store.get("ascii_mouse_reactivity", True)),
                    "update": _update_state_snapshot(update_state),
                    "changelog": _changelog_snapshot(changelog_state),
                    "changelog_history": changelog_history(),
                    "task_picker": normalise_task_picker(store.get("task_picker")),
                    "pending_retry": store.get("pending_retry") if isinstance(store.get("pending_retry"), dict) else None,
                    "clear_cache": {
                        "pending": bool(maintenance_state.get("pending")),
                        "error": str(maintenance_state.get("error") or ""),
                    },
                    "pairing": _pairing_summary(self.server.server_address[1]),
                })
            elif self.path == "/api/check_update":
                cooldown_remaining = 0
                with UPDATE_STATE_LOCK:
                    applying = bool(update_state.get("applying"))
                    restarting = bool(update_state.get("restarting"))
                    ready = bool(update_state.get("ready"))
                    latest_version = str(update_state.get("latest_version") or "")
                    if not applying and not restarting and not ready:
                        now = time.monotonic()
                        last_at = float(last_manual_update_check.get("at") or 0.0)
                        elapsed = now - last_at
                        wait_seconds = float(last_manual_update_check.get("retry_after") or UPDATE_CHECK_RETRY_SECONDS)
                        if last_at > 0 and elapsed < wait_seconds:
                            cooldown_remaining = max(1, int(math.ceil(wait_seconds - elapsed)))
                        else:
                            last_manual_update_check["at"] = now
                            last_manual_update_check["retry_after"] = UPDATE_CHECK_RETRY_SECONDS
                            update_state["checking"] = True
                if cooldown_remaining:
                    self._send_json({
                        "ok": True,
                        "status": "cooldown",
                        "current_version": APP_VERSION,
                        "latest_version": latest_version,
                        "available": False,
                        "release": None,
                        "retry_after_seconds": cooldown_remaining,
                        "message": f"Please wait {cooldown_remaining} seconds before checking again.",
                    })
                    return
                if applying or restarting:
                    self._send_json({
                        "ok": True,
                        "status": "applying" if applying else "restarting",
                        "current_version": APP_VERSION,
                        "latest_version": latest_version,
                        "available": False,
                        "release": None,
                        "message": ("An update is already being prepared." if applying
                                    else "TurboSparx is restarting to install the update."),
                    })
                    return
                if ready:
                    self._send_json({
                        "ok": True,
                        "status": "ready",
                        "current_version": APP_VERSION,
                        "latest_version": latest_version,
                        "available": False,
                        "release": None,
                        "message": _ready_update_message(latest_version),
                    })
                    return
                result = None
                try:
                    result = update_checker()
                    if not isinstance(result, dict):
                        result = {"ok": False, "status": "error", "current_version": APP_VERSION,
                                  "latest_version": "", "available": False, "release": None,
                                  "message": "The update check returned an invalid result."}
                except Exception as exc:
                    result = {"ok": False, "status": "error", "current_version": APP_VERSION,
                              "latest_version": "", "available": False, "release": None,
                              "message": f"Could not check GitHub releases: {exc}"}
                finally:
                    with UPDATE_STATE_LOCK:
                        update_state["checking"] = False
                        last_manual_update_check["retry_after"] = (
                            UPDATE_CHECK_COOLDOWN_SECONDS
                            if isinstance(result, dict) and result.get("ok")
                            else UPDATE_CHECK_RETRY_SECONDS
                        )
                _apply_update_check_to_state(update_state, result)
                self._send_json(result)
            elif self.path == "/api/usage":
                self._send_json({"ok": True, "usage": load_usage_store()})
            elif self.path == "/api/storage":
                self._send_json(get_storage_report())
            elif self.path.startswith("/api/export_bookwork"):
                query = parse_qs(urlparse(self.path).query)
                fmt = str((query.get("format") or ["txt"])[0] or "txt").strip().lower()
                if fmt not in ("txt", "text"):
                    self._send_json({"ok": False, "error": "Unsupported export format."}, 400)
                    return
                session_id = str((query.get("session") or [""])[0] or "").strip()
                if not session_id:
                    self._send_json({"ok": False, "error": "A session is required."}, 400)
                    return
                item = find_recent_activity_entry(session_id)
                if not item:
                    self._send_json({"ok": False, "error": "Session not found."}, 404)
                    return
                entries, title, subtitle, slug = _bookwork_session_export(item)
                sid_slug = re.sub(r"[^A-Za-z0-9_-]+", "-", session_id).strip("-") or "session"
                body = _bookwork_export_txt(entries, title=title, subtitle=subtitle).encode("utf-8")
                filename = f"turbosparx-bookwork-{slug}-{sid_slug}.txt"
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self._send_cors_headers()
                self.send_header("Access-Control-Expose-Headers", "Content-Disposition")
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            path_only = self.path.split("?", 1)[0]
            pair_request = path_only == "/api/pair"
            if self.path.startswith("/api/") and not pair_request:
                pairing_admin = path_only in ("/api/pairing/code", "/api/pairing/revoke")
                if not self._check_api_access(require_origin=True, app_only=pairing_admin):
                    return
            try:
                length = int(self.headers.get("Content-Length", 0) or 0)
            except (TypeError, ValueError):
                self._deny(400, "Invalid Content-Length.")
                return
            if length < 0 or length > APP_MAX_POST_BYTES:
                self._deny(413, "Request body too large.")
                return
            body = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(body.decode("utf-8")) if body else {}
            except Exception:
                data = {}
            if not isinstance(data, dict):
                data = {}

            if pair_request:
                self._handle_pair_request(data)
                return

            if path_only == "/api/pair/disconnect":
                supplied = (self.headers.get("X-Pair-Token") or "").strip()
                with pairing_lock:
                    for token in list(paired_devices.keys()):
                        if supplied and hmac.compare_digest(supplied, token):
                            paired_devices.pop(token, None)
                    _save_paired_devices_locked()
                self._send_json({"ok": True, "devices": _pairing_devices_snapshot()})
                return

            if path_only == "/api/pairing/code":
                now = time.time()
                code = _generate_pairing_code()
                with pairing_lock:
                    pairing_state["code"] = code
                    pairing_state["expires_at"] = now + PAIRING_CODE_TTL_SECONDS
                    pairing_state["failures"] = 0
                    pairing_state["locked_until"] = 0.0
                self._send_json(_pairing_info_payload(self.server.server_address[1]))
            elif path_only == "/api/pairing/revoke":
                device_id = str(data.get("device_id") or "").strip()
                with pairing_lock:
                    if device_id:
                        for token, device in list(paired_devices.items()):
                            if device.get("id") == device_id:
                                paired_devices.pop(token, None)
                    else:
                        paired_devices.clear()
                    _save_paired_devices_locked()
                self._send_json({"ok": True, "devices": _pairing_devices_snapshot()})
            elif self.path == "/api/changelog/seen":
                self._send_json({"ok": True, "changelog": mark_changelog_seen(changelog_state)})
            elif self.path == "/api/discover_models":
                provider = str(data.get("provider", "")).lower().strip()
                key = str(data.get("api_key", "")).strip()
                current_ai = load_ai_config()
                if not key:
                    key = current_ai["providers"].get(provider, {}).get("key", "")
                try:
                    models = discover_provider_models(provider, key)
                    current_ai["providers"][provider] = {"key": key, "models": models}
                    current_ai = merge_discovered_models(current_ai, provider, models)
                    current_ai = save_ai_config(current_ai)
                    if provider == "gemini" and key:
                        save_api_key(key)
                    self._send_json({"ok":True,"models":models,"ai_config":public_ai_config(current_ai)})
                except Exception as e:
                    self._send_json({"ok":False,"error":f"{AI_PROVIDERS.get(provider,{}).get('label','Provider')} check failed: {str(e)[:350]}"}, 400)

            elif self.path == "/api/refresh_models":
                current_ai = load_ai_config()
                changed = False
                results = {}
                for provider in AI_PROVIDERS:
                    key = str((current_ai.get("providers", {}).get(provider) or {}).get("key", "")).strip()
                    if not key:
                        continue
                    try:
                        models = discover_provider_models(provider, key)
                    except Exception as e:
                        results[provider] = {"ok": False, "error": str(e)[:200]}
                        continue
                    if not models:
                        results[provider] = {"ok": True, "count": 0}
                        continue
                    current_ai["providers"].setdefault(provider, {})["key"] = key
                    current_ai = merge_discovered_models(current_ai, provider, models)
                    results[provider] = {"ok": True, "count": len(models)}
                    changed = True
                if changed:
                    current_ai = save_ai_config(current_ai)
                self._send_json({"ok": True, "ai_config": public_ai_config(current_ai), "providers": results})

            elif self.path == "/api/save_ai_config":
                current_ai = load_ai_config()
                provider = str(data.get("provider", "")).lower().strip()
                requested_key = str(data.get("api_key", "")).strip()
                if provider in AI_PROVIDERS:
                    existing = current_ai["providers"].get(provider, {})
                    key = "" if data.get("clear_key") else (requested_key or existing.get("key", ""))
                    models = [] if data.get("clear_key") else existing.get("models", [])
                    current_ai["providers"][provider] = {"key":key,"models":models}
                    if data.get("clear_key"):
                        current_ai["model_order"] = [m for m in current_ai.get("model_order", []) if m.get("provider") != provider]
                        if provider == "gemini":
                            save_api_key("")
                    elif provider == "gemini" and requested_key:
                        save_api_key(requested_key)
                if isinstance(data.get("model_order"), list):
                    current_ai["model_order"] = data["model_order"]
                if "smart_save" in data:
                    current_ai["smart_save"] = bool(data.get("smart_save"))
                if "layout" in data:
                    current_ai["layout"] = normalise_hud_layout(data.get("layout"))
                if "gemini_plan" in data:
                    current_ai["gemini_plan"] = normalise_gemini_plan(data.get("gemini_plan"))
                if "study_mode" in data:
                    current_ai["study_mode"] = bool(data.get("study_mode"))
                saved = save_ai_config(current_ai)
                self._send_json({"ok":True,"ai_config":public_ai_config(saved)})

            elif self.path == "/api/save_theme":
                # Only the dynamic ASCII inverted theme exists; legacy ids are
                # accepted but resolve to the single supported theme.
                store["theme"] = SINGLE_THEME
                save_profiles_store(store)
                self._send_json({"ok": True, "theme": SINGLE_THEME})

            elif self.path == "/api/save_accent":
                store["accent_color"] = ""
                save_profiles_store(store)
                self._send_json({"ok": True, "accent_color": ""})

            elif self.path == "/api/save_settings":
                store["theme"] = SINGLE_THEME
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
                if "currency" in data or "currency_rate" in data:
                    previous_currency = normalise_currency(u.get("currency"))
                    new_currency = normalise_currency(data.get("currency", previous_currency))
                    if "currency_rate" in data and data.get("currency_rate") is not None and str(data.get("currency_rate")).strip() != "":
                        rate_value = data.get("currency_rate")
                    elif new_currency != previous_currency:
                        rate_value = default_currency_rate(new_currency)
                    else:
                        rate_value = u.get("currency_rate")
                    try:
                        parsed_rate = parse_currency_rate(new_currency, rate_value)
                    except ValueError as exc:
                        self._deny(400, str(exc))
                        return
                    u["currency"] = new_currency
                    u["currency_rate"] = parsed_rate
                if "preferred_browser" in data:
                    store["preferred_browser"] = normalise_browser_preference(data.get("preferred_browser"))
                    store["browser_support"] = browser_support_for_preference(store["preferred_browser"])
                elif "browser_support" in data:
                    # Legacy clients may still send the old support list.
                    store["browser_support"] = normalise_browser_support(data.get("browser_support"))
                if "auto_update" in data:
                    store["auto_update"] = bool(data.get("auto_update"))
                if "ascii_fps" in data:
                    store["ascii_fps"] = normalise_ascii_fps(data.get("ascii_fps"))
                if "ascii_mouse_reactivity" in data:
                    store["ascii_mouse_reactivity"] = normalise_ascii_mouse_reactivity(
                        data.get("ascii_mouse_reactivity"))
                if "hotkeys" in data:
                    store["hotkeys"] = normalise_hotkeys(data.get("hotkeys"))
                save_profiles_store(store)
                save_usage_store(u)
                usage_store.clear()
                usage_store.update(u)
                self._send_json({
                    "ok": True,
                    "theme": SINGLE_THEME,
                    "key_info": get_api_key_storage_info(),
                    "usage": u,
                    "preferred_browser": normalise_browser_preference(store.get("preferred_browser", "auto")),
                    "browser_support": normalise_browser_support(store.get("browser_support", [])),
                    "auto_update": bool(store.get("auto_update", True)),
                    "ascii_fps": normalise_ascii_fps(store.get("ascii_fps", DEFAULT_ASCII_FPS)),
                    "ascii_mouse_reactivity": normalise_ascii_mouse_reactivity(
                        store.get("ascii_mouse_reactivity", True)),
                    "hotkeys": normalise_hotkeys(store.get("hotkeys")),
                })

            elif self.path == "/api/save_queue":
                profiles = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
                raw_queue = data.get("queue", [])
                if not isinstance(raw_queue, list):
                    self._deny(400, "Queue must be a list of saved profile names.")
                    return
                if len(raw_queue) > 100:
                    self._deny(400, "Queue contains too many profiles.")
                    return
                cleaned = []
                for entry in raw_queue:
                    qname = str(entry or "").strip()
                    if not qname:
                        continue
                    if qname not in profiles:
                        self._deny(400, f"Profile '{qname}' does not exist.")
                        return
                    if qname not in cleaned:
                        cleaned.append(qname)
                enabled = bool(data.get("queue_enabled", _queue_enabled(cleaned))) and bool(cleaned)
                old_queue = _normalised_queue()
                store["queue"] = cleaned
                store["queue_enabled"] = enabled
                if cleaned != old_queue:
                    store["queue_progress"] = _empty_queue_progress()
                save_profiles_store(store)
                self._send_json({
                    "ok": True,
                    "queue": cleaned,
                    "queue_enabled": enabled,
                    "queue_progress": normalise_queue_progress(store.get("queue_progress")),
                })

            elif self.path == "/api/clear_queue_progress":
                store["queue_progress"] = _empty_queue_progress()
                save_profiles_store(store)
                self._send_json({"ok": True, "queue_progress": store["queue_progress"]})

            elif self.path == "/api/open_home":
                preference = normalise_browser_preference(store.get("preferred_browser", "auto"))
                try:
                    opener = home_opener or open_home_in_preferred_browser
                    opened = opener(preference)
                except Exception as exc:
                    opened = {"ok": False, "error": str(exc) or "Could not open the TurboSparx home page."}
                if not isinstance(opened, dict):
                    opened = {"ok": False, "error": "Home page opener returned an invalid result."}
                if opened.get("ok"):
                    self._send_json(opened)
                else:
                    message = str(opened.get("error") or "Could not open the TurboSparx home page.")
                    self._send_json({
                        "ok": False,
                        "error": message,
                        "browser": opened.get("browser", ""),
                        "url": opened.get("url", HOME_PAGE_URL),
                    }, 400)

            elif self.path == "/api/window_state":
                saved = save_window_state(data)
                if saved is None:
                    self._send_json({"ok": False, "error": "Invalid window geometry."}, 400)
                else:
                    self._send_json({"ok": True, "window_state": saved})

            elif self.path == "/api/window_control":
                result = window_control(data.get("action"))
                if result.get("ok"):
                    self._send_json(result)
                else:
                    self._send_json(result, 400)

            elif self.path == "/api/save_schedules":
                old_schedules = normalise_schedules(store.get("schedules"))
                schedules = normalise_schedules(data.get("schedules"))
                store["schedules"] = schedules
                save_profiles_store(store)
                try:
                    task_sync = schedule_registrar(schedules, old_schedules)
                    if not isinstance(task_sync, dict):
                        task_sync = {"ok": False, "message": "Scheduled task sync returned an invalid result."}
                except Exception as exc:
                    task_sync = {"ok": False, "message": str(exc) or "Could not update scheduled tasks."}
                self._send_json({"ok": True, "schedules": schedules, "task_sync": task_sync})

            elif self.path == "/api/create_shortcut":
                kind = str(data.get("kind", "desktop") or "desktop").strip().lower()
                if kind not in ("desktop", "startmenu"):
                    self._send_json({"ok": False, "error": "Shortcut kind must be desktop or startmenu."}, 400)
                    return
                name = str(data.get("name", "") or "").strip()[:80]
                try:
                    created = shortcut_creator(kind, name)
                    if isinstance(created, tuple) and len(created) == 2:
                        ok, message = bool(created[0]), str(created[1] or "")
                    elif isinstance(created, dict):
                        ok, message = bool(created.get("ok")), str(created.get("message") or created.get("error") or "")
                    else:
                        ok, message = bool(created), "Shortcut created." if created else "Could not create the shortcut."
                except Exception as exc:
                    ok, message = False, str(exc) or "Could not create the shortcut."
                if not ok:
                    self._send_json({"ok": False, "error": message or "Could not create the shortcut."}, 400)
                else:
                    self._send_json({"ok": True, "kind": kind, "message": message or "Shortcut created."})

            elif self.path == "/api/update/apply":
                with UPDATE_STATE_LOCK:
                    if update_state.get("applying") or update_state.get("restarting"):
                        self._deny(409, "An update is already being prepared.")
                        return
                    if update_state.get("ready"):
                        staged_version = str(update_state.get("latest_version") or "")
                        self._send_json({
                            "ok": True,
                            "staged": True,
                            "ready": True,
                            "closing": False,
                            "version": staged_version,
                            "message": _ready_update_message(staged_version),
                        })
                        return
                    update_state["applying"] = True
                    update_state["error"] = ""
                    update_state["checked"] = True
                    update_state["latest_version"] = str(update_state.get("latest_version") or "")
                    update_state["status"] = "applying"
                    update_state["message"] = "Preparing update..."
                    update_state["progress_phase"] = ""
                    update_state["progress_percent"] = 0
                    update_state["downloaded_bytes"] = 0
                    update_state["total_bytes"] = 0
                pending = True
                try:
                    check = update_checker()
                    if not isinstance(check, dict) or not check.get("ok"):
                        raise ValueError((check or {}).get("message") or "Could not check GitHub for updates.")
                    if not check.get("available") or not isinstance(check.get("release"), dict):
                        _apply_update_check_to_state(update_state, check)
                        self._send_json({
                            "ok": False,
                            "error": check.get("message") or f"TurboSparx v{APP_VERSION} is already up to date.",
                        }, 400)
                        return
                    release = check["release"]
                    target_version = str(release.get("version") or check.get("latest_version") or "")
                    if target_version:
                        with UPDATE_STATE_LOCK:
                            update_state["latest_version"] = target_version
                            update_state["message"] = f"Downloading TurboSparx v{target_version}... 0%"
                    progress_cb = _record_update_progress(update_state)
                    ok, err = _invoke_update_applier(update_applier, release, progress_cb)
                    if not ok:
                        raise ValueError(err or "The update could not be prepared.")
                    applied_version = target_version
                    with UPDATE_STATE_LOCK:
                        update_state["applying"] = False
                        update_state["restarting"] = False
                        update_state["ready"] = True
                        update_state["checked"] = True
                        update_state["available"] = False
                        update_state["latest_version"] = applied_version
                        update_state["status"] = "ready"
                        update_state["message"] = _ready_update_message(applied_version)
                        update_state["error"] = ""
                        update_state["progress_phase"] = ""
                        update_state["progress_percent"] = 100
                        update_state["downloaded_bytes"] = 0
                        update_state["total_bytes"] = 0
                    pending = False
                    self._send_json({
                        "ok": True,
                        "staged": True,
                        "ready": True,
                        "closing": False,
                        "version": applied_version,
                        "message": _ready_update_message(applied_version),
                        "release": release,
                    })
                except Exception as exc:
                    message = str(exc) or "The update could not be prepared."
                    with UPDATE_STATE_LOCK:
                        update_state["applying"] = False
                        update_state["error"] = message
                        update_state["status"] = "available" if update_state.get("available") else "error"
                        update_state["progress_phase"] = ""
                        update_state["progress_percent"] = 0
                        update_state["downloaded_bytes"] = 0
                        update_state["total_bytes"] = 0
                    self._send_json({"ok": False, "error": message}, 400)
                finally:
                    if pending:
                        with UPDATE_STATE_LOCK:
                            update_state["applying"] = False

            elif self.path == "/api/update/restart":
                with UPDATE_STATE_LOCK:
                    if update_state.get("restarting"):
                        self._deny(409, "TurboSparx is already restarting to install the update.")
                        return
                    if update_state.get("applying"):
                        self._deny(409, "Wait for the update to finish preparing before restarting.")
                        return
                    if not update_state.get("ready"):
                        self._deny(400, "No staged update is ready to install.")
                        return
                    staged_version = str(update_state.get("latest_version") or "")
                    update_state["restarting"] = True
                    update_state["error"] = ""
                try:
                    ok, err = update_restarter()
                    if not ok:
                        raise ValueError(err or "The staged update could not be started.")
                except Exception as exc:
                    message = str(exc) or "The staged update could not be started."
                    with UPDATE_STATE_LOCK:
                        update_state["restarting"] = False
                        update_state["error"] = message
                    self._send_json({"ok": False, "error": message}, 400)
                    return
                with UPDATE_STATE_LOCK:
                    update_state["restarting"] = True
                    update_state["status"] = "restarting"
                    update_state["message"] = (
                        f"Restarting TurboSparx to install v{staged_version}..."
                        if staged_version else "Restarting TurboSparx to install the update..."
                    )
                    update_state["error"] = ""
                self._send_json({
                    "ok": True,
                    "closing": True,
                    "restarting": True,
                    "version": staged_version,
                })
                try:
                    self.wfile.flush()
                except Exception:
                    pass
                if on_update_started:
                    on_update_started()

            elif self.path == "/api/save_task_picker":
                picker = normalise_task_picker(data.get("task_picker"))
                store["task_picker"] = picker
                save_profiles_store(store)
                self._send_json({"ok": True, "task_picker": picker})

            elif self.path == "/api/undo":
                token = str(data.get("token", "") or "").strip()
                entry = _cancel_undo(token)
                if not entry:
                    self._deny(400, "Undo window has ended.")
                    return
                kind = str(entry.get("kind") or "")
                payload = {"ok": True, "kind": kind, "label": str(entry.get("label") or "")}
                if kind == "profile-delete":
                    snapshot = entry.get("snapshot") if isinstance(entry.get("snapshot"), dict) else {}
                    restored_profiles = copy.deepcopy(snapshot.get("profiles") or {})
                    if not isinstance(store.get("profiles"), dict):
                        store["profiles"] = {}
                    store["profiles"].clear()
                    store["profiles"].update(restored_profiles)
                    store["active_profile"] = str(snapshot.get("active_profile") or "")
                    store["queue"] = copy.deepcopy(snapshot.get("queue") or [])
                    store["queue_enabled"] = bool(snapshot.get("queue_enabled", False))
                    store["queue_progress"] = normalise_queue_progress(snapshot.get("queue_progress"))
                    save_profiles_store(store)
                    restored_session = copy.deepcopy(snapshot.get("session_store") or {})
                    session_store.clear()
                    session_store.update(restored_session)
                    save_session_store(session_store)
                    payload.update({
                        "profiles": store["profiles"],
                        "sessions": session_store,
                        "active_profile": store.get("active_profile", ""),
                        "queue": _normalised_queue(),
                        "queue_enabled": _queue_enabled(),
                        "queue_progress": normalise_queue_progress(store.get("queue_progress")),
                    })
                elif kind == "usage-reset":
                    restored_usage = copy.deepcopy(entry.get("snapshot") or {})
                    if not restored_usage:
                        restored_usage = load_usage_store()
                    save_usage_store(restored_usage)
                    usage_store.clear()
                    usage_store.update(restored_usage)
                    payload.update({"usage": restored_usage})
                elif kind == "clear-cache":
                    maintenance_state["pending"] = False
                    maintenance_state["error"] = ""
                    payload.update({"restored": "clear-cache"})
                self._send_json(payload)

            elif self.path == "/api/retry_question":
                model_spec = str(data.get("model", "") or "").strip()
                if model_spec != "auto":
                    if ":" not in model_spec:
                        self._deny(400, "Choose a model as provider:model (or auto).")
                        return
                    provider, model_id = model_spec.split(":", 1)
                    if provider.strip().lower() not in AI_PROVIDERS or not model_id.strip():
                        self._deny(400, "Choose a supported provider model.")
                        return
                    model_spec = f"{provider.strip().lower()}:{model_id.strip()}"
                profile_name = str(data.get("profile", "") or "").strip()
                profiles_map = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
                if profile_name and profile_name not in profiles_map:
                    profile_name = ""
                if not profile_name:
                    profile_name = str(store.get("active_profile", "") or "").strip()
                pending_retry = {
                    "model": model_spec,
                    "profile": profile_name,
                    "code": str(data.get("code", "") or "").strip()[:20],
                    "question": str(data.get("question", "") or "")[:300],
                    "created_at": datetime.datetime.now().astimezone().isoformat(),
                }
                store["pending_retry"] = pending_retry
                save_profiles_store(store)
                self._send_json({"ok": True, "pending_retry": pending_retry})

            elif self.path == "/api/reset_usage":
                scope = str(data.get("scope", "session")).strip().lower()
                previous_usage = copy.deepcopy(load_usage_store())
                u = reset_usage_store("all" if scope == "all" else "session")
                usage_store.clear()
                usage_store.update(u)
                undo_info = _register_undo(
                    "usage-reset",
                    "Usage reset",
                    snapshot=previous_usage,
                )
                self._send_json({"ok": True, "usage": u, "undo": undo_info})

            elif self.path == "/api/onboarding/complete":
                store["onboarding_complete"] = True
                save_profiles_store(store)
                self._send_json({"ok": True, "onboarding_complete": True})

            elif self.path in ("/api/clear_cache", "/api/uninstall"):
                action = "uninstall" if self.path == "/api/uninstall" else "clear-cache"
                if action == "uninstall" and str(data.get("confirm", "")).strip().upper() != "UNINSTALL":
                    self._deny(400, "Type UNINSTALL to confirm uninstalling TurboSparx.")
                    return
                if action == "clear-cache":
                    if maintenance_state.get("pending"):
                        self._deny(409, "Clear cache is already waiting to start.")
                        return
                    maintenance_state["pending"] = True
                    maintenance_state["error"] = ""
                    undo_info = _register_undo(
                        "clear-cache",
                        "Clearing downloads and cache",
                        schedule=schedule_action,
                        on_maintenance=on_maintenance_started,
                    )
                    self._send_json({
                        "ok": True,
                        "action": action,
                        "closing": False,
                        "pending": True,
                        "undo": undo_info,
                    })
                    return
                ok, err = schedule_action(action)
                if not ok:
                    self._send_json({"ok": False, "error": err}, 400)
                else:
                    self._send_json({"ok": True, "action": action, "closing": True})
                    try:
                        self.wfile.flush()
                    except Exception:
                        pass
                    if on_maintenance_started:
                        on_maintenance_started()

            elif self.path == "/api/save_profile":
                profiles = store.get("profiles")
                if not isinstance(profiles, dict):
                    profiles = {}
                    store["profiles"] = profiles
                name = str(data.get("profile_name", "")).strip()
                original_name = str(data.get("original_name", "") or "").strip()
                existing = None
                if original_name:
                    if original_name not in profiles:
                        self._send_json({
                            "ok": False,
                            "error": f"Profile '{original_name}' does not exist.",
                        }, 400)
                        return
                    existing = profiles[original_name] if isinstance(profiles[original_name], dict) else {}
                if "login_mode" in data:
                    login_mode = normalise_login_mode(data.get("login_mode"))
                elif existing is not None:
                    login_mode = normalise_login_mode(existing.get("login_mode"))
                else:
                    login_mode = LOGIN_MODE_PASSWORD
                primary_school = str(data.get("school", "") or "").strip()[:120]
                if "schools" in data:
                    schools = normalise_profile_schools(data.get("schools"), primary_school)
                else:
                    schools = [primary_school] if primary_school else []
                if not primary_school and schools:
                    primary_school = schools[0]
                overrides = None
                if "overrides" in data:
                    try:
                        overrides = normalise_profile_overrides(data.get("overrides"), strict=True)
                    except ValueError as exc:
                        self._send_json({"ok": False, "error": str(exc)}, 400)
                        return
                missing_fields = []
                if not name: missing_fields.append("profile name")
                if not primary_school: missing_fields.append("school name")
                if login_mode != LOGIN_MODE_MICROSOFT:
                    if not str(data.get("username", "")).strip(): missing_fields.append("Sparx username")
                    if not str(data.get("password", "")): missing_fields.append("Sparx password")
                if missing_fields:
                    self._send_json({"ok": False, "error": "Required: " + ", ".join(missing_fields) + "."}, 400)
                    return
                for other_name in profiles:
                    if original_name and other_name == original_name:
                        continue
                    if other_name.casefold() == name.casefold():
                        self._send_json({
                            "ok": False,
                            "error": f"A profile named '{name}' already exists.",
                        }, 400)
                        return
                try:
                    if "delay_sec" in data:
                        delay_sec = normalise_delay_seconds(data.get("delay_sec"))
                    elif existing is not None:
                        delay_sec = normalise_delay_seconds(existing.get("delay_sec"), 2)
                    else:
                        delay_sec = 2
                except ValueError as exc:
                    self._send_json({"ok": False, "error": str(exc)}, 400)
                    return
                if existing is not None:
                    profile = dict(existing)
                    profile.setdefault("model", "gemini-3.5-flash-lite")
                    profile.setdefault("resume", False)
                    profile.setdefault("track_bookwork", True)
                    profile["school"] = primary_school
                    if len(schools) > 1:
                        profile["schools"] = schools
                    else:
                        profile.pop("schools", None)
                    if "overrides" in data:
                        if overrides:
                            profile["overrides"] = overrides
                        else:
                            profile.pop("overrides", None)
                    profile["username"] = str(data.get("username", "")).strip()
                    profile["password"] = str(data.get("password", ""))
                    profile["login_mode"] = login_mode
                    profile["delay_sec"] = delay_sec
                    if "model" in data and str(data.get("model", "") or "").strip():
                        profile["model"] = str(data.get("model")).strip()
                    if "resume" in data:
                        profile["resume"] = bool(data.get("resume"))
                    if "track_bookwork" in data:
                        profile["track_bookwork"] = bool(data.get("track_bookwork"))
                        store["track_bookwork"] = profile["track_bookwork"]
                    if original_name != name:
                        reordered = {}
                        for key, value in profiles.items():
                            if key == original_name:
                                reordered[name] = profile
                            else:
                                reordered[key] = value
                        store["profiles"] = reordered
                        profiles = reordered
                        if store.get("active_profile") == original_name:
                            store["active_profile"] = name
                        raw_queue = store.get("queue")
                        if isinstance(raw_queue, list):
                            store["queue"] = [
                                name if str(entry or "").strip() == original_name else entry
                                for entry in raw_queue
                            ]
                        progress = normalise_queue_progress(store.get("queue_progress"))
                        if original_name in progress["queue"]:
                            progress = normalise_queue_progress({
                                **progress,
                                "queue": [name if item == original_name else item for item in progress["queue"]],
                            })
                        store["queue_progress"] = progress
                        session_profiles = session_store.get("profiles")
                        if isinstance(session_profiles, dict) and original_name in session_profiles:
                            session_entry = session_profiles[original_name]
                            reordered_sessions = {}
                            for key, value in session_profiles.items():
                                if key == original_name:
                                    reordered_sessions[name] = session_entry
                                else:
                                    reordered_sessions[key] = value
                            session_store["profiles"] = reordered_sessions
                            save_session_store(session_store)
                    else:
                        profiles[name] = profile
                else:
                    new_profile = {
                        "school": primary_school,
                        "username": str(data.get("username", "")).strip(),
                        "password": str(data.get("password", "")),
                        "login_mode": login_mode,
                        "delay_sec": delay_sec,
                        "model": str(data.get("model", "gemini-3.5-flash-lite")),
                        "track_bookwork": bool(data.get("track_bookwork", True)),
                        "resume": bool(data.get("resume", False)),
                    }
                    if len(schools) > 1:
                        new_profile["schools"] = schools
                    if overrides:
                        new_profile["overrides"] = overrides
                    store["profiles"][name] = new_profile
                    store["track_bookwork"] = bool(data.get("track_bookwork", True))
                    store["active_profile"] = name
                queue_names = _normalised_queue()
                store["queue"] = queue_names
                if not queue_names:
                    store["queue_enabled"] = False
                store["queue_progress"] = normalise_queue_progress(store.get("queue_progress"))
                save_profiles_store(store)
                self._send_json({
                    "ok": True,
                    "profiles": store["profiles"],
                    "sessions": session_store,
                    "active_profile": store.get("active_profile", ""),
                    "queue": queue_names,
                    "queue_enabled": _queue_enabled(queue_names),
                    "queue_progress": store["queue_progress"],
                })

            elif self.path == "/api/delete_profile":
                name = str(data.get("name", "")).strip()
                undo_info = None
                if name in store["profiles"]:
                    snapshot = {
                        "profiles": copy.deepcopy(store.get("profiles") or {}),
                        "active_profile": store.get("active_profile", ""),
                        "queue": copy.deepcopy(store.get("queue") or []),
                        "queue_enabled": bool(store.get("queue_enabled", False)),
                        "queue_progress": copy.deepcopy(store.get("queue_progress")),
                        "session_store": copy.deepcopy(session_store),
                    }
                    del store["profiles"][name]
                    if store.get("active_profile") == name:
                        store["active_profile"] = ""
                    if isinstance(store.get("queue"), list):
                        store["queue"] = [entry for entry in _normalised_queue() if entry != name]
                    if not store.get("queue"):
                        store["queue"] = []
                        store["queue_enabled"] = False
                    pending_retry_now = store.get("pending_retry")
                    if isinstance(pending_retry_now, dict) and pending_retry_now.get("profile") == name:
                        store.pop("pending_retry", None)
                    save_profiles_store(store)
                    undo_info = _register_undo(
                        "profile-delete",
                        f"Deleted {name}",
                        snapshot=snapshot,
                    )
                updated_sessions = delete_profile_session(name)
                session_store.clear()
                session_store.update(updated_sessions)
                self._send_json({
                    "ok": True,
                    "profiles": store["profiles"],
                    "sessions": session_store,
                    "active_profile": store.get("active_profile", ""),
                    "queue": _normalised_queue(),
                    "queue_enabled": _queue_enabled(),
                    "queue_progress": normalise_queue_progress(store.get("queue_progress")),
                    "undo": undo_info,
                })

            elif self.path == "/api/launch":
                ai_config = load_ai_config()
                model_order = ai_config.get("model_order", [])
                has_any_key = any(v.get("key") for v in ai_config.get("providers", {}).values())
                if not has_any_key or not model_order:
                    self._send_json({"ok": False, "error": "Add a provider API key and load available models in Settings first."}, 400)
                    return
                api_key = ai_config["providers"].get("gemini", {}).get("key", "")
                selected_browser_id, selected_browser_path = resolve_browser(
                    store.get("preferred_browser", "auto"))
                pname = str(data.get("profile_name", "")).strip()
                profiles = store.get("profiles")
                if not isinstance(profiles, dict):
                    profiles = {}
                    store["profiles"] = profiles
                if not pname or pname not in profiles:
                    self._send_json({"ok": False, "error": "Create or select a saved profile before starting a session."}, 400)
                    return
                saved_profile = profiles.get(pname)
                if not isinstance(saved_profile, dict):
                    saved_profile = {}
                    profiles[pname] = saved_profile
                launch_missing = profile_missing_login_fields(saved_profile)
                if launch_missing:
                    self._send_json({"ok": False, "error": "Complete the profile before launching: " + ", ".join(launch_missing) + "."}, 400)
                    return
                resume_queue = bool(data.get("resume_queue"))
                # Launching never rewrites saved profile credentials, model, name
                # or answer delay; only the two session switches can be updated.
                if "resume" in data:
                    saved_profile["resume"] = bool(data.get("resume"))
                if "track_bookwork" in data:
                    saved_profile["track_bookwork"] = bool(data.get("track_bookwork"))
                    store["track_bookwork"] = saved_profile["track_bookwork"]
                queue_mode = bool(data.get("queue_mode", False))
                incoming_queue = data.get("queue", None)
                if incoming_queue is not None:
                    if not isinstance(incoming_queue, list):
                        self._send_json({"ok": False, "error": "Queue must be a list of saved profile names."}, 400)
                        return
                    queue_names = []
                    for entry in incoming_queue:
                        qname = str(entry or "").strip()
                        if not qname:
                            continue
                        if qname not in profiles:
                            self._send_json({"ok": False, "error": f"Queue profile '{qname}' does not exist."}, 400)
                            return
                        if qname not in queue_names:
                            queue_names.append(qname)
                else:
                    queue_names = _normalised_queue()
                if queue_mode:
                    if not queue_names:
                        self._send_json({"ok": False, "error": "Add at least one profile to the queue before starting queue mode."}, 400)
                        return
                    incomplete = []
                    for qname in queue_names:
                        qp = profiles.get(qname)
                        if not isinstance(qp, dict):
                            qp = {}
                        if profile_missing_login_fields(qp):
                            incomplete.append(qname)
                    if incomplete:
                        self._send_json({
                            "ok": False,
                            "error": "Complete the saved profiles before starting queue mode: "
                                     + ", ".join(incomplete) + ".",
                        }, 400)
                        return
                queue_start_index = 0
                if queue_mode and resume_queue:
                    saved_progress = normalise_queue_progress(store.get("queue_progress"))
                    if (saved_progress["queue"] == queue_names
                            and 0 <= saved_progress["next_index"] < len(queue_names)):
                        queue_start_index = saved_progress["next_index"]
                store["queue"] = queue_names
                store["queue_enabled"] = bool(queue_mode and queue_names)
                store["active_profile"] = (
                    queue_names[queue_start_index]
                    if queue_mode and queue_start_index < len(queue_names) else pname
                )
                theme = SINGLE_THEME
                store["theme"] = theme
                save_profiles_store(store)

                u_now = load_usage_store()
                first_model = (model_order[0]["provider"] + ":" + model_order[0]["model"])

                pending_retry_now = store.get("pending_retry") if isinstance(store.get("pending_retry"), dict) else None
                retry_assignment = {}
                retry_code_assignment = {}
                if pending_retry_now and str(pending_retry_now.get("model") or "").strip():
                    retry_model_value = str(pending_retry_now.get("model") or "").strip()
                    retry_target = str(pending_retry_now.get("profile") or "").strip()
                    retry_code_value = str(pending_retry_now.get("code") or "").strip()
                    if retry_target and retry_target in profiles:
                        if not queue_mode or retry_target in queue_names:
                            retry_assignment[retry_target] = retry_model_value
                            retry_code_assignment[retry_target] = retry_code_value
                    elif not retry_target:
                        first_target = (
                            queue_names[queue_start_index]
                            if queue_mode and queue_start_index < len(queue_names) else pname
                        )
                        retry_assignment[first_target] = retry_model_value
                        retry_code_assignment[first_target] = retry_code_value
                if retry_assignment:
                    store.pop("pending_retry", None)
                    save_profiles_store(store)

                def _build_cfg(profile_name):
                    saved = profiles.get(profile_name)
                    if not isinstance(saved, dict):
                        saved = {}
                    saved_resume = bool(saved.get("resume", False))
                    overrides = normalise_profile_overrides(saved.get("overrides"))
                    effective_order = apply_profile_model_overrides(model_order, overrides)
                    first_for_profile = (
                        effective_order[0]["provider"] + ":" + effective_order[0]["model"]
                        if effective_order else first_model
                    )
                    try:
                        saved_delay = normalise_delay_seconds(saved.get("delay_sec"), 2)
                    except ValueError:
                        saved_delay = 2
                    effective_delay = overrides.get("delay_sec", saved_delay)
                    selected_school = ""
                    if profile_name == pname:
                        selected_school = str(data.get("school", "") or "").strip()
                    elif isinstance(data.get("school_overrides"), dict):
                        selected_school = str(data.get("school_overrides", {}).get(profile_name, "") or "").strip()
                    available_schools = profile_school_list(saved)
                    if selected_school and selected_school.casefold() in {s.casefold() for s in available_schools}:
                        school_for_profile = next(
                            s for s in available_schools if s.casefold() == selected_school.casefold()
                        )
                    else:
                        school_for_profile = (
                            str(saved.get("school", "")).strip()
                            or (available_schools[0] if available_schools else "")
                        )
                    effective_browser_pref = overrides.get("browser") or store.get("preferred_browser", "auto")
                    profile_browser_id, profile_browser_path = resolve_browser(effective_browser_pref)
                    profile_session = get_profile_session(session_store, profile_name)
                    return {
                        "api_key":        api_key,
                        "ai_config":      ai_config,
                        "model_order":    effective_order,
                        "smart_save":     ai_config.get("smart_save", True),
                        "layout":         overrides.get("hud_layout") or ai_config.get("layout", "corner"),
                        "profile_name":   profile_name,
                        "username":       str(saved.get("username", "")).strip(),
                        "password":       str(saved.get("password", "")),
                        "login_mode":     normalise_login_mode(saved.get("login_mode")),
                        "school":         school_for_profile,
                        "delay_sec":      effective_delay,
                        "model":          first_for_profile,
                        "resume":         saved_resume,
                        "track_bookwork": bool(saved.get("track_bookwork", True)),
                        "study_mode":     bool(overrides.get("study_mode", ai_config.get("study_mode", False))),
                        "retry_model":    retry_assignment.get(profile_name, ""),
                        "retry_code":     retry_code_assignment.get(profile_name, ""),
                        "saved_data":     profile_session if saved_resume else {},
                        "brave_path":     find_brave(),
                        "browser_id":     profile_browser_id,
                        "browser_path":   profile_browser_path,
                        "theme":          theme,
                        "usage_cfg":      u_now,
                        "hotkeys":        normalise_hotkeys(store.get("hotkeys")),
                    }

                launch_cfg = _build_cfg(pname)
                launch_cfg["queue_mode"] = queue_mode
                launch_cfg["queue"] = [_build_cfg(qname) for qname in queue_names] if queue_mode else []
                launch_cfg["queue_total"] = len(queue_names) if queue_mode else 1
                launch_cfg["queue_start_index"] = queue_start_index if queue_mode else 0
                launch_cfg["queue_profile_names"] = queue_names if queue_mode else [pname]
                self._send_json({
                    "ok": True,
                    "queue_mode": queue_mode,
                    "queue_count": (len(queue_names) - queue_start_index) if queue_mode else 1,
                    "queue_start_index": queue_start_index if queue_mode else 0,
                    "version": APP_VERSION,
                })
                if on_launched:
                    on_launched(launch_cfg)
            else:
                self.send_response(404)
                self.end_headers()
    return AppHandler


async def launch_app_screen():
    """Open the full-window desktop Launcher App and return the chosen session config (or None if closed)."""
    global _QUEUE_HANDOFF_AUTO
    auto_resume_queue = bool(_QUEUE_HANDOFF_AUTO)
    _QUEUE_HANDOFF_AUTO = False
    ensure_api_key_file()
    store = load_profiles_store()
    session_store = load_session_store()
    usage_store = load_usage_store()
    preferred_browser = store.get("preferred_browser", "auto")
    browser_id, browser_path = resolve_browser(preferred_browser)
    if browser_id == "safari":
        # Safari has no Playwright automation channel; use the bundled Chromium
        # engine for the controlled session while keeping Safari for links.
        browser_id, browser_path = "chromium", None

    result = {"cfg": None}
    launch_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    update_state = _empty_update_state()
    worker_stop = threading.Event()
    restore_staged_update_state(update_state)
    changelog_state = prepare_changelog_state()

    app_token = secrets.token_urlsafe(32)

    def _on_launched(cfg):
        worker_stop.set()
        result["cfg"] = cfg
        loop.call_soon_threadsafe(launch_event.set)

    def _on_maintenance_started():
        worker_stop.set()
        threading.Timer(0.9, lambda: loop.call_soon_threadsafe(launch_event.set)).start()

    def _on_update_started():
        worker_stop.set()
        threading.Timer(0.9, lambda: loop.call_soon_threadsafe(launch_event.set)).start()

    def _schedule_registrar(schedules, old_schedules):
        return sync_scheduled_tasks(schedules, old_schedules, APP_ROOT_DIR)

    def _shortcut_creator(kind, name=""):
        return create_shortcut(kind, name, APP_ROOT_DIR)

    def _auto_update_worker():
        if os.name != "nt":
            return
        disabled = str(os.environ.get("TURBOSPARX_DISABLE_UPDATE", "")).strip().lower()
        if disabled in ("1", "true", "yes", "on"):
            return
        try:
            _run_auto_update_worker(
                store, update_state, worker_stop,
                update_restarter=restart_to_install_update,
                on_update_started=_on_update_started,
            )
        except Exception as exc:
            with UPDATE_STATE_LOCK:
                update_state["checking"] = False
                update_state["applying"] = False
                update_state["restarting"] = False
                update_state["error"] = str(exc) or "Automatic update failed."

    AppHandler = make_app_handler(
        store=store,
        session_store=session_store,
        usage_store=usage_store,
        app_token=app_token,
        on_launched=_on_launched,
        on_maintenance_started=_on_maintenance_started,
        on_update_started=_on_update_started,
        update_state=update_state,
        changelog_state=changelog_state,
        schedule_registrar=_schedule_registrar,
        shortcut_creator=_shortcut_creator,
        auto_resume_queue=auto_resume_queue,
    )


    class DesktopHTTPServer(ThreadingHTTPServer):
        # Browser requests must never keep the Python process alive after the
        # dashboard window has closed. The server thread itself is daemonised
        # below; daemon request threads prevent a lingering keep-alive socket
        # from holding the install directory open during shutdown.
        daemon_threads = True
        block_on_close = False
        allow_reuse_address = True

    # Listen on all interfaces so paired phones on the same home Wi-Fi can
    # reach the PC. TURBOSPARX_LAN_BIND=127.0.0.1 restores loopback-only mode.
    bind_host = str(os.environ.get("TURBOSPARX_LAN_BIND") or "0.0.0.0").strip() or "0.0.0.0"
    bind_parts = bind_host.split(".")
    try:
        bind_valid = (
            len(bind_parts) == 4
            and all(part.isdigit() and 0 <= int(part) <= 255 for part in bind_parts)
        )
    except Exception:
        bind_valid = False
    if not bind_valid:
        bind_host = "0.0.0.0"
    # Preserve the pairing address across dashboard reopen and application restarts.
    port_file = RUNTIME_DIR / "dashboard.port"
    try:
        preferred = int(port_file.read_text(encoding="ascii"))
        if not 1024 <= preferred <= 65535:
            raise ValueError
    except (ValueError, OSError):
        preferred = 0
    try:
        server = DesktopHTTPServer((bind_host, preferred), AppHandler)
    except OSError:
        if not preferred:
            raise
        server = DesktopHTTPServer((bind_host, 0), AppHandler)
    try:
        port_file.write_text(str(server.server_address[1]), encoding="ascii")
    except OSError:
        print("[Pairing] Could not persist the dashboard port.")
    port = server.server_address[1]
    srv_thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=1.0), daemon=True)
    srv_thread.start()

    app_url = f"http://127.0.0.1:{port}/"
    app_profile_dir = RUNTIME_DIR / f"app_profile_{browser_id}"
    app_profile_dir.mkdir(parents=True, exist_ok=True)
    saved_window = load_window_state()
    if saved_window:
        win_left, win_top, win_w, win_h = (
            saved_window["x"], saved_window["y"], saved_window["width"], saved_window["height"],
        )
    else:
        win_left, win_top, win_w, win_h = compute_window_bounds(
            get_windows_work_area(), get_windows_dpi_scale(),
        )

    posix_native = os.name != "nt"
    if posix_native and browser_id in ("chrome", "edge") and not browser_path:
        browser_path = find_browser_paths().get(browser_id)

    app_args = [
        f"--app={app_url}",
        f"--window-position={win_left},{win_top}",
        f"--window-size={win_w},{win_h}",
        "--disable-features=Windows10CustomTitlebar,Windows11CustomTitlebar",
    ]
    existing_windows = [item[0] for item in _list_visible_top_windows()] if os.name == "nt" else []
    ctx = None
    fallback_browser = None
    auto_update_thread = None

    from playwright.async_api import async_playwright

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
                channel = None if posix_native else browser_playwright_channel(browser_id, browser_path)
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
                    normal_args = [f"--window-position={win_left},{win_top}", f"--window-size={win_w},{win_h}"]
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
                # Chromium may already have loaded --app. Never reuse a stale
                # dashboard from the persistent profile or a previous session.
                loaded = False
                if page.url == app_url:
                    try:
                        await page.wait_for_load_state("domcontentloaded", timeout=5000)
                        loaded = await page.evaluate(
                            """() => document.querySelector('meta[name="app-token"]')?.content"""
                        ) == app_token
                    except Exception:
                        pass
                if not loaded:
                    await page.goto(app_url, wait_until="domcontentloaded", timeout=30000)

            # domcontentloaded is enough for the dashboard; waiting for every
            # asset's load event can add several seconds on slower PCs.
            await page.bring_to_front()
            if os.name == "nt":
                try:
                    await asyncio.to_thread(setup_custom_window_titlebar, existing_windows)
                except Exception:
                    pass
            try:
                STARTUP_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
                STARTUP_STATUS_FILE.write_text("READY", encoding="utf-8")
            except Exception:
                pass
            try:
                clear_update_pending_marker()
            except Exception:
                pass
            await apply_page_window_bounds(ctx, page)
            if saved_window:
                try:
                    await apply_saved_window_bounds(ctx, page, saved_window)
                except Exception:
                    pass
            if os.name == "nt":
                try:
                    await asyncio.to_thread(setup_custom_window_titlebar, existing_windows)
                except Exception:
                    pass
            apply_window_icon_by_title(APP_NAME, ICON_FILE)

            closed_event = asyncio.Event()

            def _on_dashboard_closed(*_):
                worker_stop.set()
                loop.call_soon_threadsafe(closed_event.set)

            page.on("close", _on_dashboard_closed)
            ctx.on("close", _on_dashboard_closed)
            auto_update_thread = threading.Thread(
                target=_auto_update_worker, name="TurboSparxAutoUpdate", daemon=True
            )
            auto_update_thread.start()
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
        worker_stop.set()
        if auto_update_thread is not None and auto_update_thread.is_alive():
            try:
                await asyncio.to_thread(auto_update_thread.join, 2.0)
            except Exception:
                pass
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
class SparxBot:
    def __init__(self, cfg):
        self.cfg                 = cfg
        try:
            ensure_pricing_loaded(cache_path=PRICING_CACHE_FILE)
        except Exception:
            pass
        self.profile_name        = str(cfg.get("profile_name", "")).strip()
        self.queue_mode          = bool(cfg.get("queue_mode", False))
        self.queue_run_id        = str(cfg.get("queue_run_id") or "").strip()
        try:
            self.queue_index     = int(cfg.get("queue_index", -1))
        except (TypeError, ValueError):
            self.queue_index     = -1
        try:
            self.queue_total     = max(0, int(cfg.get("queue_total", 0) or 0))
        except (TypeError, ValueError):
            self.queue_total     = 0
        self.logout_after        = bool(cfg.get("logout_after", False))
        self.queue_profile_names = [
            str(name or "").strip() for name in (cfg.get("queue_profile_names") or [])
            if str(name or "").strip()
        ]
        self.login_mode          = normalise_login_mode(cfg.get("login_mode"))
        self._microsoft_click_at = 0.0
        self.track_bookwork      = bool(cfg.get("track_bookwork", True))
        self.bookwork            = self._load_bookwork() if self.track_bookwork else {}
        self.session_bookwork    = {}
        self.solved              = 0
        self.session_solved      = 0
        self.terminate_requested = False
        # Set only when the user closes/crashes the study browser mid-session;
        # async_main reopens the dashboard without rerunning setup or splash.
        self.browser_closed      = False
        # Cleanup itself closes the context and browser via Playwright; raise
        # this before doing so to ignore those self-inflicted close events.
        self._cleanup_started    = False
        self.current_code        = "--"
        self.hud_theme           = SINGLE_THEME
        self.ai_config           = cfg.get("ai_config") or load_ai_config()
        self.model_order         = cfg.get("model_order") or self.ai_config.get("model_order", [])
        self.smart_save          = bool(cfg.get("smart_save", self.ai_config.get("smart_save", True)))
        self.display_layout      = normalise_hud_layout(cfg.get("layout", self.ai_config.get("layout", "corner")))
        self.study_mode          = bool(cfg.get("study_mode", self.ai_config.get("study_mode", False)))
        self.check_again_enabled = bool(cfg.get("check_again", True))
        self.attempt_log         = []
        self.current_feedback    = ""
        self.check_again_pending = {}
        self.check_again_context = {}
        self._current_question_text = ""
        self._retry_model_requested = None
        self._active_retry_model = None
        self._last_ui_retry_req = 0
        self.hotkeys             = normalise_hotkeys(
            cfg.get("hotkeys") if isinstance(cfg.get("hotkeys"), dict)
            else load_profiles_store().get("hotkeys")
        )
        self.base_model          = cfg.get("model") or (self.model_order[0]["provider"] + ":" + self.model_order[0]["model"] if self.model_order else "")
        self.model_name          = self.base_model

        # Latest homework locking & strict in-order tracking
        self.target_hwk_key      = None
        self.target_hwk_bounds   = None
        self.latest_hwk_done     = False

        # Login + interruption-recovery checkpoints ("knows where it is")
        self.login_complete        = False
        self._login_blocked_error  = ""
        self._login_submit_at      = 0.0
        self._login_submit_sig     = None
        self._pending_action       = None
        self._flow_checkpoint      = {}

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

        # Silently captured Sparx question layouts (no DevTools window or UI).
        self._network_question_payloads = {}
        self._network_question_by_page = {}
        self._network_question_latest = None
        self._network_capture_tasks = set()

        # Pause (Alt+H), interruptible AI, and token/credit usage cap tracking
        self.paused               = False
        self._last_hotkey_ts      = 0.0
        self._last_ui_pause_req   = 0
        self._last_ui_skip_req    = 0
        self._last_ui_recapture_req = 0
        self._last_ui_retry_req   = 0
        self._retry_model_requested = None
        pending_retry_model = str(cfg.get("retry_model") or "").strip()
        pending_retry_code = str(cfg.get("retry_code") or "").strip()
        self._retry_model_code = ""
        if pending_retry_model:
            self._retry_model_requested = pending_retry_model
            self._retry_model_code = pending_retry_code
        self.skip_question_requested = False
        self.recapture_requested  = False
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

    def _log_attempt(self, code, answer, result, pass_type="first", feedback="", model=""):
        entry = {
            "at": datetime.datetime.now().astimezone().isoformat(),
            "code": str(code or ""),
            "answer": str(answer or ""),
            "result": str(result or ""),
            "pass": str(pass_type or "first"),
            "feedback": str(feedback or "")[:400],
            "model": str(model or self.model_name or self.base_model or ""),
            "question": str(self._current_question_text or "")[:400],
        }
        self.attempt_log.append(entry)
        del self.attempt_log[:-120]
        return entry

    @staticmethod
    def _extract_feedback_text(raw_text):
        text = re.sub(r"\s+", " ", str(raw_text or "")).strip()
        if not text:
            return ""
        low = text.lower()
        for marker in ("not quite", "incorrect", "try again", "not right", "check your answer"):
            idx = low.find(marker)
            if idx >= 0:
                snippet = text[max(0, idx - 100): idx + 260].strip()
                return snippet[:360]
        return ""

    def _consume_retry_model(self, code_key=None):
        """Resolve a one-question Retry with... request without touching the saved order."""
        spec = getattr(self, "_retry_model_requested", None)
        if not spec:
            return None
        target_code = str(getattr(self, "_retry_model_code", "") or "").strip().lower()
        if target_code:
            if code_key is None:
                return None
            if str(code_key or "").strip().lower() != target_code:
                return None
        self._retry_model_requested = None
        self._retry_model_code = ""
        if spec == "auto":
            for entry in self.model_order:
                if not isinstance(entry, dict) or not entry.get("model"):
                    continue
                identity = f"{entry.get('provider')}:{entry.get('model')}"
                if identity != self.model_name and self.provider_keys.get(entry.get("provider")):
                    return dict(entry)
            return dict(self.model_order[0]) if self.model_order else None
        if ":" not in spec:
            return None
        provider, model = spec.split(":", 1)
        provider = provider.strip().lower()
        model = model.strip()
        if provider not in AI_PROVIDERS or not model or not self.provider_keys.get(provider):
            return None
        for entry in self.model_order:
            if entry.get("provider") == provider and entry.get("model") == model:
                return dict(entry)
        provider_models = (self.ai_config.get("providers", {}).get(provider) or {}).get("models", [])
        for item in provider_models if isinstance(provider_models, list) else []:
            if isinstance(item, dict) and item.get("id") == model:
                return {
                    "provider": provider,
                    "model": model,
                    "name": str(item.get("name") or model),
                    "vision": bool(item.get("vision", provider == "gemini")),
                    "tier": model_access_tier(provider, model),
                }
        return None

    def _check_again_model_sequence(self, failed_model, has_visual):
        """Try another configured model first, then repeat with the failed model and the new feedback."""
        queue = self._ordered_models_for_request(None, has_visual=has_visual)
        others = []
        for entry in queue:
            if not self.provider_keys.get(entry.get("provider")):
                continue
            if f"{entry.get('provider')}:{entry.get('model')}" != failed_model:
                others.append(dict(entry))
        same = None
        for entry in self.model_order:
            if not isinstance(entry, dict) or not self.provider_keys.get(entry.get("provider")):
                continue
            if has_visual and not entry.get("vision"):
                continue
            if f"{entry.get('provider')}:{entry.get('model')}" == failed_model:
                same = dict(entry)
                break
        if others or same:
            return others + ([same] if same else [])
        return None

    async def _show_study_answer(self, page, code, answer, unit=""):
        try:
            await page.evaluate(
                """([code, answer, unit]) => {
                  if (typeof window.__turbosparx_show_study_answer === 'function') {
                    window.__turbosparx_show_study_answer(code, answer, unit);
                  }
                }""",
                [str(code or ""), str(answer or ""), str(unit or "")],
            )
        except Exception:
            pass

    def _record_recent_activity(self):
        solved = max(0, int(self.session_solved or 0))
        if solved <= 0:
            return
        with LIVE_LOG_LOCK:
            logs = [dict(x) for x in LIVE_SESSION_LOGS[-180:]]
        started_at = datetime.datetime.fromtimestamp(
            float(self.session_started_at or time.time())
        ).astimezone().isoformat()
        entry = {
            "id": str(int(time.time() * 1000)),
            "profile": self.profile_name or "Default profile",
            "solved": solved,
            "duration_sec": max(0, int(time.time() - self.session_started_at)),
            "started_at": started_at,
            "model": self.model_name or self.base_model or "Unknown model",
            "created_at": datetime.datetime.now().astimezone().isoformat(),
            "queue_mode": bool(self.queue_mode),
            "queue_run_id": self.queue_run_id if self.queue_mode else "",
            "queue_index": self.queue_index if self.queue_mode else -1,
            "queue_total": self.queue_total if self.queue_mode else 0,
            "study_mode": bool(getattr(self, "study_mode", False)),
            "attempts": [dict(item) for item in getattr(self, "attempt_log", [])[-80:]],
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

    def _daily_token_total(self):
        today = datetime.date.today().isoformat()
        total = 0
        for item in self.usage_store.get("history", []) or []:
            if isinstance(item, dict) and item.get("date") == today:
                try:
                    total += int(item.get("tokens", 0) or 0)
                except (TypeError, ValueError):
                    pass
        return total

    def _queue_eta_seconds(self):
        """Estimate remaining queue time from saved session durations."""
        if not self.queue_mode or self.queue_total <= 1:
            return 0
        durations = {}
        for item in load_recent_activity()[-60:]:
            name = str(item.get("profile") or "").strip()
            try:
                duration = float(item.get("duration_sec", 0) or 0)
                solved = int(item.get("solved", 0) or 0)
            except (TypeError, ValueError):
                continue
            if name and solved > 0 and duration > 0:
                durations.setdefault(name, []).append(duration)
        all_values = [v for values in durations.values() for v in values]
        fallback = (sum(all_values) / len(all_values)) if all_values else 480.0

        def _average_for(name):
            values = durations.get(name) or []
            return (sum(values) / len(values)) if values else fallback

        elapsed = max(0.0, time.time() - float(self.session_started_at or time.time()))
        remaining = max(0.0, _average_for(self.profile_name) - elapsed)
        names = self.queue_profile_names
        for offset in range(1, max(0, self.queue_total - 1 - max(0, self.queue_index)) + 1):
            next_index = self.queue_index + offset
            if 0 <= next_index < len(names):
                remaining += _average_for(names[next_index])
            else:
                remaining += fallback
        return max(0, int(round(remaining)))

    @staticmethod
    def _format_eta_label(seconds):
        seconds = max(0, int(seconds or 0))
        if seconds < 60:
            return "~<1m left" if seconds > 0 else "~1m left"
        minutes = int(round(seconds / 60.0))
        if minutes < 60:
            return f"~{max(1, minutes)}m left"
        hours, mins = divmod(minutes, 60)
        return f"~{hours}h {mins}m left" if mins else f"~{hours}h left"

    def _hotkey_label(self, key):
        value = str(self.hotkeys.get(key) or DEFAULT_HOTKEYS.get(key, "") or "")
        return "+".join(part.capitalize() for part in value.split("+") if part)

    async def _sync_hud_controls(self, page):
        try:
            flags = await page.evaluate("""
            (() => ({
              terminated: Boolean(window.__turbosparx_terminated),
              pauseReq: Number(window.__turbosparx_pause_toggle_req || 0),
              skipReq: Number(window.__turbosparx_skip_question_req || 0),
              recaptureReq: Number(window.__turbosparx_recapture_req || 0),
              retryModelReq: Number(window.__turbosparx_retry_model_req || 0),
              retryModel: String(window.__turbosparx_retry_model || ''),
              uiPaused: Boolean(window.__turbosparx_paused),
              aiInterrupted: Boolean(window.__turbosparx_ai_interrupted)
            }))();
            """)
            if flags.get("terminated") and not self.terminate_requested:
                print(f"\n[Stop] HUD Stop / {self._hotkey_label('stop')} triggered.")
                self.terminate_requested = True
            if flags.get("aiInterrupted"):
                self._ai_interrupt_flag = True
                await page.evaluate("window.__turbosparx_ai_interrupted = false;")
            skip_req = int(flags.get("skipReq", 0) or 0)
            if skip_req != self._last_ui_skip_req:
                self._last_ui_skip_req = skip_req
                if skip_req > 0:
                    self.skip_question_requested = True
                    self._ai_interrupt_flag = True
                    print(f"\n[Skip] Skipping current question via HUD / {self._hotkey_label('skip')}.")
            recapture_req = int(flags.get("recaptureReq", 0) or 0)
            if recapture_req != self._last_ui_recapture_req:
                self._last_ui_recapture_req = recapture_req
                if recapture_req > 0:
                    self.recapture_requested = True
                    self._ai_interrupt_flag = True
                    print(f"\n[Recapture] Re-capturing screenshot via HUD / {self._hotkey_label('screenshot')}.")
            retry_req = int(flags.get("retryModelReq", 0) or 0)
            if retry_req != getattr(self, "_last_ui_retry_req", 0):
                self._last_ui_retry_req = retry_req
                if retry_req > 0:
                    requested = str(flags.get("retryModel") or "").strip()
                    self._retry_model_requested = requested or "auto"
                    self._retry_model_code = ""
                    print(f"\n[Retry] Retry with {requested or 'another model'} requested via HUD.")
            req = int(flags.get("pauseReq", 0) or 0)
            if req != self._last_ui_pause_req:
                self._last_ui_pause_req = req
                if (time.monotonic() - self._last_hotkey_ts) > 0.45:
                    self.paused = bool(flags.get("uiPaused"))
                    print(f"\n[{'Paused' if self.paused else 'Resumed'}] Toggled via HUD / {self._hotkey_label('pause')}.")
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
        await self._set_ai_state(page, "paused", f"Paused ({self._hotkey_label('pause')} to resume)")
        while self.paused and not self.terminate_requested:
            if self.skip_question_requested:
                self.paused = False
                break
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
            print(f"\n[Cap] {reason} reached! Pausing bot (press {self._hotkey_label('pause')} to continue).")
            self.paused = True
            await self._set_ai_state(page, "paused", f"{reason} reached! Paused ({self._hotkey_label('pause')})")
            return True

    async def _update_hud(self, page, action=""):
        if action:
            print(f"  [Action] {action}")

        try:
            theme_json = json.dumps(self.hud_theme)
            await page.evaluate(
                f"(() => {{ window.__turbosparx_theme = {theme_json}; }})();"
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
            await page.evaluate(
                f"(() => {{ if (window.__turbosparx_apply_theme && window.__turbosparx_theme !== {theme_json}) window.__turbosparx_apply_theme({theme_json}); }})();"
            )
            theme_now = await page.evaluate("() => window.__turbosparx_theme || null")
            if theme_now in VALID_THEMES:
                self.hud_theme = theme_now

            await self._sync_hud_controls(page)
            hotkey_labels = {
                "pause": self._hotkey_label("pause"),
                "skip": self._hotkey_label("skip"),
                "stop": self._hotkey_label("stop"),
                "screenshot": self._hotkey_label("screenshot"),
            }
            try:
                await page.evaluate(
                    """(hk) => {
                      window.__turbosparx_hotkeys = hk;
                      const hint = document.getElementById('ts-hint');
                      if (hint) hint.innerText = hk.pause + ' pause \u2022 ' + hk.skip + ' skip \u2022 ' + hk.stop + ' stop';
                    }""",
                    hotkey_labels,
                )
            except Exception:
                pass

            has_cap = (self.token_cap > 0 or self.spending_cap_usd > 0)
            cap_pct = self._compute_cap_pct()
            credits_str = f"{self.session_usage['credits']:.1f} cr"
            currency = normalise_currency(self.usage_store.get("currency"))
            currency_rate = normalise_currency_rate(currency, self.usage_store.get("currency_rate"))
            currency_symbol = CURRENCY_SYMBOLS.get(currency, "$")
            tokens_lbl = (
                f"{self.session_usage['total_tokens']:,} tok "
                f"({currency_symbol}{self.session_usage['cost_usd'] * currency_rate:.4f})"
            )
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
              if (a && hasAction) {
                if (typeof window.__turbosparx_set_action === 'function') window.__turbosparx_set_action(actTxt);
                else a.innerText = actTxt;
              }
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

            queue_eta = self._queue_eta_seconds() if self.queue_mode else 0
            question_number = max(1, int(self.session_solved or 0) + 1)
            hud_payload = {
                "session_tokens": int(self.session_usage.get("total_tokens", 0) or 0),
                "session_credits": float(self.session_usage.get("credits", 0.0) or 0.0),
                "session_cost": float(self.session_usage.get("cost_usd", 0.0) or 0.0),
                "elapsed_sec": max(0, int(time.time() - self.session_started_at)),
                "session_solved": int(self.session_solved or 0),
                "total_solved": int(self.solved or 0),
                "profile": self.profile_name or "Default profile",
                "model": self.model_name or self.base_model or "",
                "daily_tokens": self._daily_token_total(),
                "token_cap": int(self.token_cap or 0),
                "currency": currency,
                "currency_symbol": currency_symbol,
                "currency_rate": currency_rate,
                "study_mode": bool(getattr(self, "study_mode", False)),
                "queue_mode": bool(getattr(self, "queue_mode", False)),
                "queue_index": int(self.queue_index) if self.queue_mode else -1,
                "queue_total": int(self.queue_total) if self.queue_mode else 0,
                "queue_label": (
                    f"Profile {self.queue_index + 1} of {self.queue_total}"
                    if self.queue_mode and self.queue_total > 1 and self.queue_index >= 0 else ""
                ),
                "question_number": question_number,
                "question_label": f"Question {question_number}",
                "current_code": self.current_code if self.current_code != "--" else "",
                "eta_sec": queue_eta,
                "eta_label": self._format_eta_label(queue_eta) if self.queue_mode else "",
                "models": [
                    f"{m.get('provider')}:{m.get('model')}"
                    for m in self.model_order
                    if isinstance(m, dict) and m.get("provider") in AI_PROVIDERS and m.get("model")
                ],
            }
            await page.evaluate(
                "(payload) => { if (typeof window.__turbosparx_update_hud === 'function') window.__turbosparx_update_hud(payload); }",
                hud_payload,
            )
        except Exception:
            pass

    # ── ADAPTIVE SLOW-NETWORK / SLOW-PC WAITS ───────────────────────

    def _adaptive_timing(self):
        timing = getattr(self, "_net_timing", None)
        if timing is None:
            timing = AdaptiveTiming()
            self._net_timing = timing
        return timing

    def _adaptive_ms(self, base_ms, minimum=None, maximum=120000):
        return self._adaptive_timing().ms(base_ms, minimum=minimum, maximum=maximum)

    def _adaptive_s(self, base_s, minimum=None, maximum=120.0):
        return self._adaptive_timing().seconds(base_s, minimum=minimum, maximum=maximum)

    async def _page_is_busy(self, page):
        """True while the browser is still loading/parsing a document or mid-navigation."""
        try:
            if page.is_closed():
                return False
        except Exception:
            pass
        try:
            state = await page.evaluate("() => document.readyState")
        except Exception:
            # Execution context destroyed mid-navigation: a load is in flight.
            return True
        if not isinstance(state, str):
            return False
        return state.strip().lower() == "loading"

    async def _is_browser_error_page(self, page):
        """Detect Chrome/Firefox offline/timeout error pages so loads can be retried."""
        try:
            url_low = str(page.url or "").lower()
        except Exception:
            url_low = ""
        if any(url_low.startswith(prefix) for prefix in BROWSER_ERROR_URL_PREFIXES):
            return True
        try:
            body_low = (
                await page.inner_text("body", timeout=self._adaptive_ms(1500, minimum=800, maximum=6000))
                or ""
            ).lower()
        except Exception:
            return False
        return any(marker in body_low for marker in BROWSER_ERROR_PAGE_MARKERS)

    async def _goto_with_retry(
        self,
        page,
        url,
        *,
        wait_until="domcontentloaded",
        timeout_ms=LOGIN_NAV_TIMEOUT_MS,
        attempts=LOGIN_NAV_ATTEMPTS,
        action_name="Page load",
    ):
        """Navigate with adaptive timeouts and bounded retries for slow/flaky Wi-Fi.

        Returns ``(ok, last_error)``. Only failed loads (timeout, DNS/connection
        error, 5xx or browser error page) are retried; a successful load is never
        repeated.
        """
        pacer = self._adaptive_timing()
        loop = asyncio.get_running_loop()
        attempts = max(1, int(attempts or 1))
        last_error = ""
        for attempt in range(1, attempts + 1):
            if self.terminate_requested:
                return False, "cancelled"
            try:
                if page.is_closed():
                    return False, "page closed"
            except Exception:
                pass
            timeout = max(1000, min(pacer.ms(timeout_ms), 120000))
            started = loop.time()
            status = None
            try:
                response = await page.goto(url, wait_until=wait_until, timeout=timeout)
                if response is not None:
                    status = getattr(response, "status", None)
                    if callable(status):
                        status = status()
                if isinstance(status, int) and status >= 500:
                    last_error = f"HTTP {status}"
                elif await self._is_browser_error_page(page):
                    last_error = "browser error page"
                else:
                    last_error = ""
            except Exception as exc:
                msg = re.sub(r"\s+", " ", str(exc) or exc.__class__.__name__).strip()
                last_error = msg[:180] or "navigation error"
            pacer.observe(loop.time() - started, reference_s=3.0)
            if not last_error:
                if attempt > 1:
                    add_live_log(f"{action_name} succeeded on attempt {attempt}/{attempts}.", "info")
                return True, ""
            if attempt >= attempts or self.terminate_requested:
                break
            delay = pacer.seconds(1.2 * attempt, minimum=0.4, maximum=8.0)
            add_live_log(
                f"{action_name} did not load yet ({attempt}/{attempts}): {last_error} — retrying in {delay:.1f}s...",
                "info",
            )
            try:
                await self._update_hud(
                    page, f"Slow connection — retrying {action_name.lower()} ({attempt}/{attempts})..."
                )
            except Exception:
                pass
            await self._sleep_interruptible(page, int(delay * 1000))
        return False, last_error

    async def _is_button_enabled(self, locator):
        """Return True only if a visible button/control is genuinely enabled and clickable."""
        try:
            if not await locator.is_visible(timeout=self._adaptive_ms(250, minimum=250, maximum=4000)):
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
        """Reliably click an element ONCE using Playwright (moves the real mouse cursor).

        If the click succeeded but its navigation/re-render detached the element,
        Playwright may raise even though the click took effect. In that case the
        element is no longer actionable: treat the click as done instead of
        firing a duplicate click. Only a still-visible, still-enabled target is
        retried (force click, then a DOM click as the last resort).
        """
        pacer = self._adaptive_timing()
        try:
            await locator.scroll_into_view_if_needed(timeout=pacer.ms(1500, minimum=1500, maximum=10000))
        except Exception:
            pass
        try:
            await locator.click(timeout=pacer.ms(3500, minimum=3500, maximum=25000))
            return True
        except Exception:
            pass

        async def _still_clickable():
            try:
                return await self._is_button_enabled(locator)
            except Exception:
                return False

        # Click already navigated / re-rendered the target away: do NOT click again.
        if not await _still_clickable():
            try:
                if await locator.count() == 0:
                    return True
            except Exception:
                return True
            return False

        if allow_force:
            try:
                await locator.click(force=True, timeout=pacer.ms(2500, minimum=2500, maximum=18000))
                return True
            except Exception:
                if not await _still_clickable():
                    try:
                        return await locator.count() == 0
                    except Exception:
                        return True
        try:
            if await self._is_button_enabled(locator):
                await locator.evaluate("el => el.click()")
                return True
        except Exception:
            pass
        return False

    async def _click_continue_if_present(self, page):
        """Click an enabled 'Continue' button on post-answer (right or wrong) or transition screens."""
        try:
            url_low = page.url.lower()
            body_low = (await page.inner_text("body", timeout=self._adaptive_ms(5000, minimum=5000, maximum=25000))).lower()
            if "/student/homework" in url_low or "homework due" in body_low:
                return False
            cont_pattern = re.compile(r"^\s*continue\s*$", re.I)
            cont_btn = await self._role_control(page, ("button", "link"), cont_pattern)
            if cont_btn is None:
                cont_btn = page.locator("button:visible, a:visible, [role='button']:visible").filter(
                    has_text=cont_pattern
                ).first
            cont_ready = await cont_btn.is_visible(timeout=250)
            if not cont_ready:
                text_btn = await self._text_control(page, cont_pattern, timeout=250)
                if text_btn is not None:
                    cont_btn = text_btn
                    cont_ready = True
            if cont_ready and await self._is_button_enabled(cont_btn):
                await self._update_hud(page, "Clicking Continue...")
                await self._safe_click(cont_btn)
                await page.wait_for_timeout(1000)
                return True
        except Exception:
            pass
        return False

    async def _marked_target_state(self, page, locator):
        """Snapshot the marked target so we can tell whether a click took effect."""
        try:
            return await locator.evaluate("""
            (el) => {
              if (!el || !el.isConnected) return null;
              const s = window.getComputedStyle(el);
              const r = el.getBoundingClientRect();
              return {
                visible: s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) !== 0 && r.width > 0 && r.height > 0,
                expanded: el.getAttribute('aria-expanded'),
                text: (el.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 90),
                url: location.href
              };
            }
            """)
        except Exception:
            return None

    @staticmethod
    def _action_took_effect(before, after):
        if before is None:
            return True
        if after is None:
            return True
        if not after.get("visible"):
            return True
        if after.get("url") != before.get("url"):
            return True
        if after.get("expanded") != before.get("expanded"):
            return True
        if after.get("text") != before.get("text"):
            return True
        return False

    async def _click_marked_target(self, page, position=None, action_name="Click target", detail="", wait_ms=1500, attempts=3):
        """Click the element marked with data-ts-click='1', redoing the SAME click if it had no effect.

        The pending action is checkpointed before the first attempt. If the page
        navigates, the target disappears or its state changes, the click counts as
        done and is never repeated. While a slow page/navigation is still loading
        the wait is extended instead of re-clicking; only a settled, unchanged
        target is retried.
        """
        loc = page.locator("[data-ts-click='1']").first
        nav_watch = None
        try:
            if await loc.count() == 0:
                return False
            try:
                label = re.sub(r"\s+", " ", (await loc.inner_text() or "")).strip()[:90]
            except Exception:
                label = ""
            self._begin_action(action_name, detail or label or action_name, page)
            before = await self._marked_target_state(page, loc)
            pacer = self._adaptive_timing()
            loop = asyncio.get_running_loop()
            attempts = max(1, int(attempts))
            for attempt in range(1, attempts + 1):
                if self.terminate_requested or page.is_closed():
                    return False
                await self._wait_if_paused(page)
                if attempt > 1:
                    await self._handle_cookies(page)
                loc = page.locator("[data-ts-click='1']").first
                if await loc.count() == 0:
                    if attempt > 1:
                        self._finish_action(action_name, detail or label or "target changed")
                        return True
                    return False
                if nav_watch is not None:
                    nav_watch.stop()
                nav_watch = _NavWatch(page)
                clicked = False
                try:
                    if position:
                        await loc.scroll_into_view_if_needed(timeout=pacer.ms(1200, minimum=1200, maximum=10000))
                        await loc.click(position=position, timeout=pacer.ms(3000, minimum=3000, maximum=25000))
                    else:
                        await loc.click(timeout=pacer.ms(3000, minimum=3000, maximum=25000))
                    clicked = True
                except Exception:
                    clicked = await self._safe_click(loc)
                if not clicked:
                    # A click that detached the target mid-flight still counts as done.
                    try:
                        if await loc.count() == 0:
                            clicked = True
                    except Exception:
                        clicked = True

                # Poll for the effect (navigation, detach, aria-expanded/text change).
                # On slow Wi-Fi keep waiting while a navigation is in flight or the
                # page is still loading: never re-click a page that is mid-load.
                base_wait_s = max(0.15, pacer.seconds(max(150, float(wait_ms)) / 1000.0, minimum=0.15, maximum=30.0))
                settle_deadline = loop.time() + base_wait_s
                busy_grace_s = pacer.seconds(ACTION_MAX_BUSY_WAIT_S, minimum=ACTION_MAX_BUSY_WAIT_S, maximum=80.0)
                busy_deadline = settle_deadline + busy_grace_s
                took_effect = False
                noted_loading = False
                while True:
                    after = await self._marked_target_state(page, loc)
                    if self._action_took_effect(before, after):
                        took_effect = True
                        break
                    if self.terminate_requested:
                        break
                    now = loop.time()
                    nav_pending = bool(nav_watch.pending > 0)
                    busy = nav_pending or await self._page_is_busy(page)
                    if busy:
                        if not noted_loading:
                            noted_loading = True
                            add_live_log(
                                f"Page still loading on this connection — waiting before retrying: {action_name}",
                                "info",
                            )
                        if now >= busy_deadline:
                            # The load is still in flight after an extended wait: the
                            # click started it, so never fire a duplicate click.
                            self._finish_action(action_name, f"{detail or label or action_name} (still loading)")
                            return True
                        await page.wait_for_timeout(150)
                        continue
                    if now >= settle_deadline:
                        break
                    await page.wait_for_timeout(150)
                if took_effect:
                    self._finish_action(action_name, detail or label or "clicked")
                    return True
                if attempt < attempts:
                    add_live_log(f"Action had no effect — retrying ({attempt + 1}/{attempts}): {action_name}", "info")
                    await page.wait_for_timeout(300)
            self._finish_action(action_name, f"no effect after {attempts} attempts: {detail or label}")
            return False
        except Exception:
            return False
        finally:
            if nav_watch is not None:
                nav_watch.stop()
            try:
                await asyncio.wait_for(
                    page.evaluate(
                        "document.querySelectorAll('[data-ts-click]').forEach(el => el.removeAttribute('data-ts-click'));"
                    ),
                    timeout=self._adaptive_s(5.0, minimum=2.0, maximum=15.0),
                )
            except Exception:
                pass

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
                await self._click_marked_target(page, action_name="Close Video Support popup", wait_ms=900, attempts=2)
                await page.wait_for_timeout(400)
                if "this support video may help" in (await page.inner_text("body")).lower():
                    await page.keyboard.press("Escape")
                    await page.wait_for_timeout(400)
            else:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(400)
            return True
        except Exception:
            return False

    # ── FLOW CHECKPOINT (interruption recovery) ─────────────────────

    def _save_flow_checkpoint(self, step, action="", pending=True, page=None, attempts=1):
        """Persist exactly which step/action is in progress so an interruption can be recovered."""
        data = {
            "version": APP_VERSION,
            "profile": self.profile_name,
            "step": str(step or ""),
            "action": str(action or "")[:240],
            "pending": bool(pending),
            "attempts": int(attempts or 1),
            "url": str(getattr(page, "url", "") or "") if page is not None else "",
            "updated_at": time.time(),
        }
        self._flow_checkpoint = data
        try:
            RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
            tmp = FLOW_CHECKPOINT_FILE.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(tmp, FLOW_CHECKPOINT_FILE)
        except Exception:
            pass
        return data

    def _load_flow_checkpoint(self):
        try:
            data = json.loads(FLOW_CHECKPOINT_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _begin_action(self, name, detail="", page=None):
        """Record the button/action about to be attempted, BEFORE touching the page."""
        self._pending_action = {"name": str(name), "detail": str(detail)[:240]}
        return self._save_flow_checkpoint(name, detail, pending=True, page=page)

    def _finish_action(self, name="", detail=""):
        self._pending_action = None
        return self._save_flow_checkpoint(name or "session:ready", detail or "done", pending=False)

    async def _recover_previous_checkpoint(self, page):
        """If the previous run stopped mid-action, report it; the state machine redoes it."""
        data = self._load_flow_checkpoint()
        self._flow_checkpoint = data
        if not data or not data.get("pending"):
            return
        step = data.get("step") or "previous action"
        action = data.get("action") or ""
        msg = f"Recovering interrupted step: {step}" + (f" — {action}" if action else "")
        print(f"  [Recover] {msg}")
        add_live_log(msg, "info")
        try:
            await self._update_hud(page, "Recovering interrupted action...")
        except Exception:
            pass

    async def _first_visible_locator(self, page, selectors, timeout=180):
        scaled = self._adaptive_ms(timeout, minimum=timeout, maximum=1500)
        for sel in selectors:
            try:
                loc = page.locator(sel).first
                if await loc.is_visible(timeout=scaled):
                    return loc
            except Exception:
                continue
        return None

    async def _role_control(self, page, roles, name, timeout=None, exact=False, last=False):
        """Prefer accessible Playwright role locators over brittle CSS selectors.

        Returns ``None`` when the page exposes no ``get_by_role`` (the fake pages
        used by tests) or no matching control is present, so callers fall back to
        their exact legacy selectors.
        """
        get_role = getattr(page, "get_by_role", None)
        if not callable(get_role):
            return None
        if isinstance(roles, str):
            roles = (roles,)
        for role in roles:
            try:
                candidate = get_role(role, name=name, exact=exact)
                if await candidate.count() <= 0:
                    continue
                loc = candidate.last if last else candidate.first
                if timeout is not None and not await loc.is_visible(timeout=timeout):
                    continue
                return loc
            except Exception:
                continue
        return None

    async def _label_control(self, page, label, timeout=180):
        """Prefer get_by_label for form fields instead of placeholder/type guesses."""
        get_label = getattr(page, "get_by_label", None)
        if not callable(get_label):
            return None
        try:
            loc = get_label(label).first
            if await loc.is_visible(timeout=timeout):
                return loc
        except Exception:
            pass
        return None

    async def _text_control(self, page, text, timeout=180, exact=False):
        """Prefer get_by_text for loose text controls when no role matches."""
        get_text = getattr(page, "get_by_text", None)
        if not callable(get_text):
            return None
        try:
            loc = get_text(text, exact=exact).first
            if await loc.is_visible(timeout=timeout):
                return loc
        except Exception:
            pass
        return None

    # ── COOKIES / CONSENT ───────────────────────────────────────────

    async def _accept_cookie_banner_once(self, page):
        """Click one visible consent control (CookieScript first). True when a click was issued."""
        frames = []
        seen = set()
        for frame in [page] + list(page.frames):
            try:
                fid = id(frame)
                if fid in seen:
                    continue
                seen.add(fid)
                frames.append(frame)
            except Exception:
                continue

        for frame in frames:
            for sel in COOKIE_ACCEPT_SELECTORS:
                try:
                    loc = frame.locator(sel).first
                    if not await loc.is_visible(timeout=self._adaptive_ms(60, minimum=60, maximum=300)):
                        continue
                    clicked = await self._safe_click(loc)
                    if not clicked:
                        try:
                            await loc.evaluate("el => el.click()")
                            clicked = True
                        except Exception:
                            clicked = False
                    if clicked:
                        return True
                except Exception:
                    continue

        for frame in frames:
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
                    'cookiescript_accept',
                    'cookiescript_accept_all',
                    'CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll',
                    'CybotCookiebotDialogBodyButtonAccept',
                    'onetrust-accept-btn-handler'
                  ];
                  for (const id of ids) {
                    const el = document.getElementById(id);
                    if (el && isVis(el)) { el.click(); return true; }
                  }
                  const btns = Array.from(document.querySelectorAll('button, a, [role="button"], div[id*="cookie" i]'));
                  for (const b of btns) {
                    if (b.closest('#turbosparx-hud') || !isVis(b)) continue;
                    const t = (b.innerText || b.textContent || '').replace(/\\s+/g, ' ').trim().toUpperCase();
                    if (
                      t === 'ALLOW ALL' ||
                      t === 'ACCEPT ALL' ||
                      t === 'ACCEPT' ||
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
                    return True
            except Exception:
                continue
        return False

    async def _handle_cookies(self, page, wait_ms=0):
        """Accept CookieScript / Cookiebot / OneTrust consent banners in main page and iframes."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + max(0.0, float(wait_ms or 0)) / 1000.0
        first = True
        while True:
            if not first:
                await asyncio.sleep(0.18)
            first = False
            try:
                if await self._accept_cookie_banner_once(page):
                    await self._update_hud(page, "Accepted cookies banner.")
                    await page.wait_for_timeout(350)
                    return True
            except Exception:
                pass
            if loop.time() >= deadline:
                return False

    # ── SPARX LOGIN STATE MACHINE ───────────────────────────────────

    async def _login_page_state(self, page):
        """Detect where we are from the live DOM: homework | app | select_school | auth | landing | other.

        A slow body read (slow PC / slow Wi-Fi) is not treated as an empty page:
        when the read fails or returns nothing while the document is still
        loading, ``info["loading"]`` is True so callers wait rather than guess.
        """
        try:
            url = page.url or ""
            url_low = url.lower()
            host = (urlparse(url).hostname or "").lower()
            pacer = self._adaptive_timing()
            loop = asyncio.get_running_loop()
            started = loop.time()
            body_low = ""
            body_failed = False
            timeout_ms = pacer.ms(LOGIN_STATE_BODY_TIMEOUT_MS, minimum=LOGIN_STATE_BODY_TIMEOUT_MS, maximum=20000)
            try:
                body_low = (await page.inner_text("body", timeout=timeout_ms) or "").lower()
            except Exception:
                body_failed = True
            pacer.observe(loop.time() - started, reference_s=0.6)
            loading = False
            if body_failed or not body_low.strip():
                loading = await self._page_is_busy(page)
            info = {"url": url, "loading": loading}
            if body_failed:
                info["error"] = "body read failed"
            if (
                "homework due" in body_low
                or "compulsory" in body_low
                or "/student/homework" in url_low
            ):
                return "homework", info
            if (
                host == "login.microsoftonline.com"
                or host.endswith(".login.microsoftonline.com")
                or host == "login.live.com"
                or host.endswith(".login.live.com")
            ):
                return "microsoft", info
            if (
                "selectschool.sparx-learning.com" in host
                or "select your school" in body_low
                or ("find your school" in body_low and "log in as a student" not in body_low and "use your sparx login" not in body_low)
            ):
                return "select_school", info
            has_password = False
            if not host.startswith("auth."):
                try:
                    has_password = await page.locator("input[type='password']:visible").count() > 0
                except Exception:
                    has_password = False
            if (
                host.startswith("auth.")
                or "log in as a student" in body_low
                or "use your sparx login" in body_low
                or has_password
            ):
                return "auth", info
            if "sparx-learning.com" in host and ("/student/" in url_low or "my homework" in body_low):
                return "app", info
            if "sparx-learning.com" in host and ("log in" in body_low or "/login" in url_low):
                return "landing", info
            return "other", info
        except Exception as exc:
            return "other", {"url": "", "loading": False, "error": str(exc)}

    async def _wait_for_login_state(self, page, wanted=None, timeout_ms=4000, exclude=None):
        """Poll the login state until it is in ``wanted`` (or different from ``exclude``).

        The wait stretches with observed page latency and while a slow page is
        still loading, so a sluggish first render is never read as the final state.
        """
        loop = asyncio.get_running_loop()
        pacer = self._adaptive_timing()
        scaled_s = pacer.ms(timeout_ms, minimum=timeout_ms, maximum=60000) / 1000.0
        deadline = loop.time() + scaled_s
        hard_deadline = deadline + pacer.seconds(LOGIN_PROGRESS_EXTENSION_S, minimum=30.0, maximum=120.0)
        state = "other"
        while True:
            state, info = await self._login_page_state(page)
            if wanted is None:
                if state != exclude:
                    return state
            elif state in wanted:
                return state
            if loop.time() >= deadline or self.terminate_requested:
                return state
            if info.get("loading"):
                # Still loading: wait a bit longer, but never forever.
                deadline = min(hard_deadline, max(deadline, loop.time() + pacer.seconds(1.5, minimum=1.5, maximum=8.0)))
            await page.wait_for_timeout(200)

    async def _login_error_text(self, page):
        """Return visible Sparx login error text (e.g. invalid credentials), else ''."""
        try:
            url_low = (page.url or "").lower()
            is_auth_page = "auth.sparx-learning.com" in url_low
            if not is_auth_page:
                try:
                    is_auth_page = (
                        await self._label_control(page, re.compile(r"password", re.I), timeout=250)
                    ) is not None
                    if not is_auth_page:
                        is_auth_page = await page.locator("input[type='password']:visible").count() > 0
                except Exception:
                    is_auth_page = False
            if not is_auth_page:
                return ""
        except Exception:
            return ""
        alert = await self._role_control(
            page, "alert", None,
            timeout=self._adaptive_ms(120, minimum=120, maximum=1500),
        )
        if alert is not None:
            try:
                txt = re.sub(r"\s+", " ", (await alert.inner_text(timeout=self._adaptive_ms(1500, minimum=1000, maximum=8000)) or "")).strip()
                if txt:
                    return txt[:300]
            except Exception:
                pass
        for sel in (
            "div.error:visible",
            ".error:visible",
            "[role='alert']:visible",
            "[class*='login-error' i]:visible",
            "[class*='error-message' i]:visible",
        ):
            try:
                loc = page.locator(sel).first
                if await loc.is_visible(timeout=self._adaptive_ms(120, minimum=120, maximum=1500)):
                    txt = re.sub(r"\s+", " ", (await loc.inner_text(timeout=self._adaptive_ms(1500, minimum=1000, maximum=8000)) or "")).strip()
                    if txt:
                        return txt[:300]
            except Exception:
                continue
        return ""

    async def _find_login_button(self, page):
        # Match only the plain Sparx Log in button. Never match a
        # "Log in with Microsoft" button in username/password mode.
        loc = await self._role_control(
            page, "button", re.compile(r"^\s*(?:log\s*in|sign\s*in)\s*$", re.I),
            timeout=self._adaptive_ms(180, minimum=180, maximum=1500),
        )
        if loc is None:
            loc = await self._first_visible_locator(page, LOGIN_BUTTON_SELECTORS)
        if loc is not None:
            return loc
        try:
            candidates = page.locator("button:visible, [role='button']:visible, input[type='submit']:visible")
            count = await candidates.count()
        except Exception:
            return None
        for idx in range(min(count, 25)):
            cand = candidates.nth(idx)
            try:
                txt = await cand.inner_text() or ""
                if not txt.strip():
                    txt = await cand.get_attribute("value") or ""
                # Sparx renders the button as "↵ Log in↵" — strip the return/keyboard glyphs.
                txt = re.sub(r"[\s\u21b5\u23ce\u2039\u203a\u2190\u2192]+", " ", txt).strip().lower()
                if txt == "log in":
                    return cand
            except Exception:
                continue
        return None

    async def _click_landing_login(self, page):
        """Click the Log in link/button on the Sparx landing page."""
        await self._handle_cookies(page)
        btn = await self._find_login_button(page)
        if btn is None:
            login_re = re.compile(r"^\s*log\s*in\s*$", re.I)
            btn = await self._role_control(page, ("link", "button"), login_re, timeout=500)
            if btn is None:
                btn = await self._text_control(page, login_re, timeout=500)
            if btn is None:
                try:
                    legacy_btn = page.locator("a:visible, button:visible, [role='button']:visible").filter(
                        has_text=login_re
                    ).first
                    if await legacy_btn.is_visible(timeout=500):
                        btn = legacy_btn
                except Exception:
                    btn = None
        if btn is None:
            return False
        await self._update_hud(page, "Opening the Sparx login page...")
        self._begin_action("login:open_form", "Click Log in on the Sparx landing page", page)
        clicked = await self._safe_click(btn)
        await page.wait_for_timeout(1000)
        return clicked

    async def _fill_and_verify(self, locator, value):
        """Type a value with real key events (React ignores programmatic fill) and verify it stuck."""
        value = str(value)
        pacer = self._adaptive_timing()
        loop = asyncio.get_running_loop()
        try:
            if await locator.input_value() == value:
                return True
        except Exception:
            pass
        for _attempt in range(3):
            try:
                await locator.scroll_into_view_if_needed(timeout=pacer.ms(1200, minimum=1200, maximum=10000))
            except Exception:
                pass
            try:
                await locator.click(timeout=pacer.ms(2000, minimum=2000, maximum=15000))
            except Exception:
                await self._safe_click(locator)
            try:
                await locator.press("Control+A")
                await locator.press("Backspace")
            except Exception:
                try:
                    await locator.fill("")
                except Exception:
                    pass
            try:
                await locator.press_sequentially(value, delay=25)
            except Exception:
                try:
                    await locator.fill(value)
                except Exception:
                    return False
            # A slow PC may take a moment to commit the typed value into React state.
            verify_deadline = loop.time() + pacer.seconds(0.6, minimum=0.15, maximum=5.0)
            while True:
                try:
                    if await locator.input_value() == value:
                        return True
                except Exception:
                    pass
                if loop.time() >= verify_deadline:
                    break
                await asyncio.sleep(0.05)
        return False

    async def _select_school(self, page):
        """Pick the configured school from Sparx's React school picker, then press Continue.

        Safe to call repeatedly: reads the current DOM and repeats only the unfinished
        part (type school -> choose the real SchoolResult option -> Continue).
        """
        if not self.cfg.get("school"):
            return False
        school_name = str(self.cfg["school"]).strip()
        loop = asyncio.get_running_loop()
        pacer = self._adaptive_timing()

        async def _continue_btn():
            btn = await self._role_control(
                page, "button", re.compile(r"^\s*(?:continue|confirm|next)\s*$", re.I),
                timeout=pacer.ms(250, minimum=250, maximum=3000),
            )
            if btn is not None:
                return btn
            btn = page.locator(
                "button:visible:has-text('Continue'), [role='button']:visible:has-text('Continue'), "
                "button:visible:has-text('Confirm'), button:visible:has-text('Next')"
            ).first
            try:
                if await btn.is_visible(timeout=pacer.ms(250, minimum=250, maximum=3000)):
                    return btn
            except Exception:
                pass
            return None

        async def _left_school_page(timeout_ms):
            deadline = loop.time() + pacer.seconds(max(0.1, float(timeout_ms) / 1000.0), minimum=0.1, maximum=120.0)
            state = "select_school"
            while loop.time() < deadline and not self.terminate_requested:
                state, _ = await self._login_page_state(page)
                if state != "select_school":
                    return state
                await page.wait_for_timeout(200)
            state, _ = await self._login_page_state(page)
            return state if state != "select_school" else ""

        await self._handle_cookies(page)
        state, _ = await self._login_page_state(page)
        if state != "select_school":
            return state in ("auth", "homework", "app")

        school_input = await self._role_control(
            page, ("searchbox", "textbox"), re.compile(r"school", re.I),
            timeout=self._adaptive_ms(180, minimum=180, maximum=1500),
        )
        if school_input is None:
            school_input = await self._label_control(
                page, re.compile(r"school", re.I),
                timeout=self._adaptive_ms(180, minimum=180, maximum=1500),
            )
        if school_input is None:
            school_input = await self._first_visible_locator(page, SCHOOL_INPUT_SELECTORS)
        if school_input is not None:
            await self._update_hud(page, f"Entering school: '{school_name}'...")
            chosen = False
            for _attempt in range(1, 3):
                if self.terminate_requested:
                    return False
                await self._wait_if_paused(page)
                self._begin_action("login:select_school", f"Search school '{school_name}'", page)
                await self._handle_cookies(page)
                if not await self._fill_and_verify(school_input, school_name):
                    await page.wait_for_timeout(300)
                    continue

                option = None
                nudge_at = loop.time() + pacer.seconds(2.0, minimum=2.0, maximum=15.0)
                nudged = False
                deadline = loop.time() + pacer.seconds(6.0, minimum=6.0, maximum=45.0)
                while loop.time() < deadline and not self.terminate_requested:
                    option = await self._role_control(
                        page, "option", re.compile(re.escape(school_name), re.I),
                        timeout=self._adaptive_ms(120, minimum=120, maximum=1000),
                    )
                    if option is None:
                        option = await self._first_visible_locator(page, SCHOOL_OPTION_SELECTORS, timeout=120)
                    if option is not None:
                        break
                    if not nudged and loop.time() >= nudge_at:
                        nudged = True
                        # One extra real key event helps React re-run the search if it missed the burst.
                        try:
                            await school_input.focus()
                            await school_input.press("Backspace")
                            await school_input.press_sequentially(school_name[-1], delay=20)
                        except Exception:
                            pass
                    await page.wait_for_timeout(250)

                if option is not None:
                    try:
                        option_text = re.sub(r"\s+", " ", (await option.inner_text() or "")).strip()[:80]
                    except Exception:
                        option_text = ""
                    self._begin_action("login:select_school", f"Click school result: {option_text or school_name}", page)
                    # Real mouse click on the actual `_SchoolResult_` option — never the wrapper.
                    for click_try in range(2):
                        try:
                            await option.scroll_into_view_if_needed(timeout=pacer.ms(1000, minimum=1000, maximum=8000))
                        except Exception:
                            pass
                        try:
                            await option.click(timeout=pacer.ms(3000, minimum=3000, maximum=20000))
                            break
                        except Exception:
                            await self._handle_cookies(page)
                            option = await self._first_visible_locator(page, SCHOOL_OPTION_SELECTORS, timeout=250)
                            if option is None:
                                # First click may already have selected it and closed the list.
                                break
                            if click_try == 1:
                                await self._safe_click(option)

                    # Verify the choice took effect before pressing anything else.
                    verify_deadline = loop.time() + pacer.seconds(2.5, minimum=2.5, maximum=20.0)
                    while loop.time() < verify_deadline and not self.terminate_requested:
                        state, _ = await self._login_page_state(page)
                        if state != "select_school":
                            chosen = True
                            break
                        try:
                            input_still_visible = await school_input.is_visible(timeout=pacer.ms(100, minimum=100, maximum=1200))
                        except Exception:
                            input_still_visible = False
                        if not input_still_visible:
                            chosen = True
                            break
                        cont = await _continue_btn()
                        if cont is not None and await self._is_button_enabled(cont):
                            chosen = True
                            break
                        await page.wait_for_timeout(150)
                    if chosen:
                        await self._update_hud(page, "Selected school.")
                        break
                    continue

                # No suggestion showed up: Enter may submit the search, otherwise retry.
                try:
                    await school_input.press("Enter")
                except Exception:
                    pass
                await page.wait_for_timeout(500)
                if await _left_school_page(1200):
                    self._finish_action("login:select_school", "School submitted with Enter")
                    return True

            if not chosen:
                state, _ = await self._login_page_state(page)
                cont = await _continue_btn() if state == "select_school" else None
                if cont is None or not await self._is_button_enabled(cont):
                    msg = f"School '{school_name}' was not found in Sparx's school list."
                    await self._update_hud(page, msg)
                    add_live_log(msg, "error")
                    self._finish_action("login:select_school", "School not found")
                    return False

        # School is selected (or was already selected before an interruption): press Continue.
        self._begin_action("login:continue_school", "Continue from school selection", page)
        state = await _left_school_page(1200)
        if state:
            self._finish_action("login:continue_school", f"Left school page -> {state}")
            return state in ("auth", "homework", "app", "other")

        continue_btn = await _continue_btn()
        if continue_btn is not None:
            enable_deadline = loop.time() + pacer.seconds(3.0, minimum=3.0, maximum=25.0)
            enabled = False
            while loop.time() < enable_deadline and not self.terminate_requested:
                if await self._is_button_enabled(continue_btn):
                    enabled = True
                    break
                await page.wait_for_timeout(150)
            if enabled:
                await self._handle_cookies(page)
                await self._safe_click(continue_btn)
                state = await _left_school_page(9000)
                if state:
                    self._finish_action("login:continue_school", f"School confirmed -> {state}")
                    return state in ("auth", "homework", "app", "other")

        msg = "Could not continue past Sparx school selection."
        await self._update_hud(page, msg)
        add_live_log(msg, "error")
        return False

    def _mark_login_submit(self, username, password):
        self._login_submit_at = asyncio.get_running_loop().time()
        self._login_submit_sig = (str(username), str(password))

    async def _wait_for_login_result(self, page, timeout_ms=9000):
        """Wait for Sparx to accept/reject a submitted login: 'success' | 'invalid' | 'pending'.

        The wait scales with observed page latency. A transient DOM read failure
        during a slow page load is never mistaken for a successful login.
        """
        loop = asyncio.get_running_loop()
        pacer = self._adaptive_timing()
        effective_ms = pacer.ms(timeout_ms, minimum=max(0, timeout_ms), maximum=90000)
        deadline = loop.time() + effective_ms / 1000.0
        while loop.time() < deadline and not self.terminate_requested:
            err = await self._login_error_text(page)
            if err:
                return "invalid"
            state, info = await self._login_page_state(page)
            url_low = str(info.get("url", "")).lower()
            loading = bool(info.get("loading"))
            error_url = any(url_low.startswith(prefix) for prefix in BROWSER_ERROR_URL_PREFIXES)
            if state == "other" and loading:
                # Document still loading/re-rendering on a slow connection: keep waiting.
                await page.wait_for_timeout(250)
                continue
            if state == "other" and (not url_low or error_url):
                # Could not read the page this round; do not assume the login succeeded.
                await page.wait_for_timeout(250)
                continue
            if state in ("homework", "app", "select_school", "landing"):
                return "success"
            if state != "auth" and url_low and "auth.sparx-learning.com" not in url_low:
                # OAuth redirect chain left the auth host.
                return "success"
            await page.wait_for_timeout(250)
        return "pending"

    async def _find_microsoft_login_button(self, page):
        """Return the visible Microsoft sign-in control, or None."""
        try:
            loc = await self._role_control(
                page, ("button", "link"), re.compile(r"microsoft", re.I),
                timeout=self._adaptive_ms(180, minimum=180, maximum=1500),
            )
            if loc is not None:
                return loc
            return await self._first_visible_locator(
                page, MICROSOFT_LOGIN_SELECTORS,
                timeout=self._adaptive_ms(180, minimum=180, maximum=1500),
            )
        except Exception:
            return None

    async def _submit_microsoft_login(self, page):
        """Open the Microsoft sign-in flow. Never types Sparx credentials.

        Returns "success" when Sparx is open, or "pending" while the user
        completes Microsoft sign-in in the browser.
        """
        if self.terminate_requested:
            return "pending"
        loop = asyncio.get_running_loop()
        pacer = self._adaptive_timing()
        await self._handle_cookies(page)
        state, info = await self._login_page_state(page)
        if state in ("homework", "app"):
            return "success"
        if state == "microsoft":
            await self._update_hud(page, "Waiting for Microsoft sign-in to complete...")
            return "pending"
        if state != "auth":
            return "pending"

        btn = None
        deadline = loop.time() + pacer.seconds(7.0, minimum=7.0, maximum=45.0)
        hard_deadline = loop.time() + pacer.seconds(45.0, minimum=45.0, maximum=120.0)
        while loop.time() < deadline and not self.terminate_requested:
            state, info = await self._login_page_state(page)
            if state in ("homework", "app"):
                return "success"
            if state == "microsoft":
                await self._update_hud(page, "Waiting for Microsoft sign-in to complete...")
                return "pending"
            if state == "select_school":
                return "pending"
            if state == "auth":
                btn = await self._find_microsoft_login_button(page)
                if btn is not None:
                    break
                if info.get("loading") or await self._page_is_busy(page):
                    deadline = min(hard_deadline, max(deadline, loop.time() + 1.5))
            await page.wait_for_timeout(250)
        if btn is None:
            await self._update_hud(page, "Waiting for the Microsoft sign-in button...")
            return "pending"

        # Never click the same Microsoft button repeatedly while the redirect loads.
        now = loop.time()
        last_click = float(getattr(self, "_microsoft_click_at", 0.0) or 0.0)
        if 0.0 <= now - last_click < 20.0:
            return "pending"
        await self._update_hud(page, "Opening Microsoft sign-in...")
        self._begin_action("login:microsoft", "Click Sign in with Microsoft", page)
        clicked = await self._safe_click(btn)
        if not clicked:
            return "pending"
        self._microsoft_click_at = now
        redirect_deadline = now + 8.0
        while loop.time() < redirect_deadline and not self.terminate_requested:
            state, info = await self._login_page_state(page)
            if state in ("homework", "app"):
                self._finish_action("login:microsoft", "Microsoft sign-in accepted")
                return "success"
            if state == "microsoft":
                self._finish_action("login:microsoft", "Microsoft sign-in page opened")
                await self._update_hud(page, "Continue Microsoft sign-in in the browser window...")
                return "pending"
            if state != "auth":
                self._finish_action("login:microsoft", "Microsoft sign-in redirect opened")
                return "pending"
            await page.wait_for_timeout(250)
        return "pending"

    async def _submit_login_form(self, page):
        """Fill the Sparx auth form (username + password) and submit it.

        Returns "success" (left auth page), "invalid" (credentials rejected),
        "pending" (still processing / retry later) or "incomplete" (form not ready
        or credentials missing).
        """
        if normalise_login_mode(self.cfg.get("login_mode")) == LOGIN_MODE_MICROSOFT:
            return await self._submit_microsoft_login(page)
        username = str(self.cfg.get("username") or "")
        password = str(self.cfg.get("password") or "")
        if not username or not password:
            await self._update_hud(page, "Sparx login needs both a username and password.")
            self._finish_action("login:form", "Missing saved username/password")
            return "incomplete"

        loop = asyncio.get_running_loop()
        pacer = self._adaptive_timing()
        await self._handle_cookies(page)
        err = await self._login_error_text(page)
        if err:
            return "invalid"

        # Require BOTH a username field and a visible password field before typing anything.
        # This prevents the username leaking into the school-search or another text input.
        user_input = None
        pass_input = None
        fields_started = loop.time()
        deadline = fields_started + pacer.seconds(7.0, minimum=7.0, maximum=45.0)
        hard_deadline = fields_started + pacer.seconds(45.0, minimum=45.0, maximum=120.0)
        while loop.time() < deadline and not self.terminate_requested:
            state, info = await self._login_page_state(page)
            if state == "select_school":
                return "pending"
            if state in ("homework", "app"):
                return "success"
            if state == "auth":
                user_input = await self._first_visible_locator(page, USERNAME_INPUT_SELECTORS, timeout=150)
                pass_input = await self._first_visible_locator(page, PASSWORD_INPUT_SELECTORS, timeout=150)
                if user_input is not None and pass_input is not None:
                    break
                if info.get("loading") or await self._page_is_busy(page):
                    # Slow PC/Wi-Fi: the login form is still rendering.
                    deadline = min(hard_deadline, max(deadline, loop.time() + 1.5))
            await page.wait_for_timeout(250)
        if user_input is None or pass_input is None:
            return "incomplete"

        # If a click was sent moments ago, wait for its outcome instead of double-submitting.
        # The guard is generous on slow connections so a pending auth redirect is
        # never mistaken for a lost click and re-submitted.
        now = loop.time()
        sig = (username, password)
        guard_s = min(120.0, max(LOGIN_SUBMIT_GUARD_S, LOGIN_SUBMIT_GUARD_S * pacer.factor))
        elapsed = now - self._login_submit_at
        if self._login_submit_sig == sig and 0.0 <= elapsed < guard_s:
            remaining_ms = max(600, int((guard_s - elapsed) * 1000))
            return await self._wait_for_login_result(page, timeout_ms=min(3500, remaining_ms))
        if self._login_submit_sig == sig and 0.0 <= elapsed and await self._page_is_busy(page):
            # Guard elapsed but the browser is still loading the auth redirect:
            # extend the guard rather than typing/clicking a second time.
            self._login_submit_at = now
            return await self._wait_for_login_result(page, timeout_ms=min(3500, int(guard_s * 1000)))

        await self._update_hud(page, "Entering username...")
        self._begin_action("login:fill_username", "Type saved Sparx username", page)
        if not await self._fill_and_verify(user_input, username):
            await self._update_hud(page, "Could not enter the username yet — retrying...")
            return "pending"

        await self._update_hud(page, "Entering password...")
        self._begin_action("login:fill_password", "Type saved Sparx password", page)
        if not await self._fill_and_verify(pass_input, password):
            await self._update_hud(page, "Could not enter the password yet — retrying...")
            return "pending"

        await self._handle_cookies(page)
        await page.wait_for_timeout(250)
        err = await self._login_error_text(page)
        if err:
            return "invalid"

        # The real Sparx login button only enables after both fields received key input.
        login_btn = await self._find_login_button(page)
        enabled = False
        if login_btn is not None:
            enable_deadline = loop.time() + pacer.seconds(
                LOGIN_BUTTON_ENABLE_TIMEOUT_S,
                minimum=LOGIN_BUTTON_ENABLE_TIMEOUT_S,
                maximum=60.0,
            )
            while loop.time() < enable_deadline and not self.terminate_requested:
                if await self._is_button_enabled(login_btn):
                    enabled = True
                    break
                await page.wait_for_timeout(150)
                newer = await self._find_login_button(page)
                if newer is not None:
                    login_btn = newer

        if not enabled:
            # Enter inside the password field submits the same React form.
            await self._update_hud(page, "Submitting login with Enter...")
            self._begin_action("login:submit_enter", "Press Enter in the password field", page)
            self._mark_login_submit(username, password)
            try:
                await pass_input.press("Enter")
            except Exception:
                pass
            result = await self._wait_for_login_result(page, timeout_ms=6000)
            if result == "success":
                self._finish_action("login:submit_enter", "Login submitted with Enter")
            elif result == "invalid":
                self._finish_action("login:submit_enter", "Sparx rejected the saved credentials")
            return result

        await self._update_hud(page, "Signing in with Sparx login...")
        self._begin_action("login:submit", "Click the Log in button", page)
        self._mark_login_submit(username, password)
        clicked = await self._safe_click(login_btn)
        if not clicked:
            try:
                await pass_input.press("Enter")
                clicked = True
            except Exception:
                clicked = False
        if not clicked:
            return "pending"
        result = await self._wait_for_login_result(page, timeout_ms=10000)
        if result == "success":
            self._finish_action("login:submit", "Login accepted")
        elif result == "invalid":
            self._finish_action("login:submit", "Sparx rejected the saved credentials")
        return result

    async def _mark_logged_in(self, page):
        self.login_complete = True
        self._login_blocked_error = ""
        self._login_submit_sig = None
        self._microsoft_click_at = 0.0
        self._pending_action = None
        self._save_flow_checkpoint("session:ready", "Logged in to Sparx", pending=False, page=page)
        await self._update_hud(page, "Signed in to Sparx.")

    async def _login(self, page, initial_nav=True):
        """Open Sparx and sign in, driven by the live page state.

        Every stage (landing -> school picker -> auth form -> homework/app) is
        detected from the DOM and checkpointed. Calling this again after an
        interruption redoes only the unfinished step, so it is safe to re-enter.

        Slow Wi-Fi / slow PCs: opening Sparx retries with backoff, the overall
        deadline extends on real progress or while the page is still loading,
        and slow first renders are waited out instead of being misread.
        """
        await self._update_hud(page, "Opening Sparx Maths...")
        self.login_complete = False
        self._login_blocked_error = ""
        loop = asyncio.get_running_loop()
        pacer = self._adaptive_timing()
        started_at = loop.time()
        max_deadline = started_at + LOGIN_MAX_TOTAL_TIMEOUT_S
        deadline = started_at + LOGIN_TOTAL_TIMEOUT_S
        reload_attempts = 0
        last_state = None
        last_loading_hud = 0.0

        def _extend_for_progress(extension_s=LOGIN_PROGRESS_EXTENSION_S):
            nonlocal deadline
            deadline = min(max_deadline, max(deadline, loop.time() + float(extension_s)))

        async def _open_sparx():
            self._begin_action("login:open_sparx", "Open Sparx Maths", page)
            ok, err = await self._goto_with_retry(
                page,
                SPARX_URL,
                wait_until="domcontentloaded",
                timeout_ms=LOGIN_NAV_TIMEOUT_MS,
                attempts=LOGIN_NAV_ATTEMPTS,
                action_name="Opening Sparx Maths",
            )
            if ok:
                _extend_for_progress()
            elif err and err != "cancelled":
                add_live_log(f"Sparx page load was interrupted: {err}", "error")
            await page.wait_for_timeout(1000)

        if initial_nav:
            await _open_sparx()

        # The initial load/retries may have used most of the opening budget; the
        # state machine gets a fresh (still bounded) window once the page is open.
        started_at = loop.time()
        max_deadline = started_at + LOGIN_MAX_TOTAL_TIMEOUT_S
        deadline = started_at + LOGIN_TOTAL_TIMEOUT_S

        if not self.terminate_requested:
            state, info = await self._login_page_state(page)
            if (
                state == "other"
                and not info.get("loading")
                and not await self._page_is_busy(page)
                and not await self._is_browser_error_page(page)
            ):
                state = await self._wait_for_login_state(page, None, timeout_ms=2500, exclude="other")
            if state in ("homework", "app"):
                await self._mark_logged_in(page)
                return True

        while not self.terminate_requested and not page.is_closed() and loop.time() < deadline:
            await self._wait_if_paused(page)
            if self.terminate_requested or page.is_closed():
                break
            try:
                await self._handle_cookies(page)
            except Exception:
                pass
            state, info = await self._login_page_state(page)
            if state in ("homework", "app"):
                await self._mark_logged_in(page)
                return True
            if state != last_state:
                if last_state is not None:
                    _extend_for_progress()
                last_state = state
            page_busy = await self._page_is_busy(page)
            loading = bool(info.get("loading")) or (state in ("other", "landing") and page_busy)
            if loading:
                _extend_for_progress()
                if loop.time() - last_loading_hud >= 10.0:
                    last_loading_hud = loop.time()
                    await self._update_hud(page, "Sparx is still loading on this connection — waiting...")
                await page.wait_for_timeout(400)
                continue
            if state == "other" and await self._is_browser_error_page(page):
                if reload_attempts < 2 and not self.terminate_requested:
                    reload_attempts += 1
                    add_live_log("Sparx connection error page detected — reloading...", "info")
                    _extend_for_progress()
                    await self._goto_with_retry(
                        page,
                        SPARX_URL,
                        wait_until="domcontentloaded",
                        timeout_ms=LOGIN_NAV_TIMEOUT_MS,
                        attempts=2,
                        action_name="Reloading Sparx",
                    )
                    await page.wait_for_timeout(500)
                    continue
                await page.wait_for_timeout(1000)
                continue
            if state == "microsoft":
                # The user completes Microsoft sign-in in the browser window.
                # Keep this waiting window open until Sparx returns.
                deadline = max(deadline, loop.time() + 120.0)
                max_deadline = max(max_deadline, deadline)
                await self._update_hud(page, "Waiting for Microsoft sign-in to complete...")
                await page.wait_for_timeout(900)
                continue
            if state == "select_school":
                if await self._select_school(page):
                    _extend_for_progress()
                await page.wait_for_timeout(700)
                continue
            if state == "auth":
                result = await self._submit_login_form(page)
                if result == "invalid":
                    err = await self._login_error_text(page) or "Sparx rejected the saved username or password."
                    self._login_blocked_error = err
                    self._save_flow_checkpoint("login:manual_sign_in", err, pending=False, page=page)
                    await self._update_hud(page, f"Login failed: {err}")
                    add_live_log(f"Login failed: {err}", "error")
                    return False
                if result == "success":
                    _extend_for_progress()
                    await self._update_hud(page, "Login accepted — opening Sparx...")
                await page.wait_for_timeout(900)
                continue
            if state == "landing":
                if await self._click_landing_login(page):
                    _extend_for_progress()
                await page.wait_for_timeout(900)
                continue
            await page.wait_for_timeout(700)

        if not self.terminate_requested:
            await self._update_hud(page, "Login is taking longer than expected — still retrying...")
        return False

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
                    position = {"x": min(28, box["width"] * 0.2), "y": box["height"] / 2} if box else None
                except Exception:
                    position = None
                await self._click_marked_target(
                    page,
                    position=position,
                    action_name="Open latest homework",
                    detail=str(info.get("text", ""))[:90],
                    wait_ms=1300,
                    attempts=2,
                )
                await page.wait_for_timeout(700)

                vis_count = await page.locator(
                    "button:has-text('Continue'):visible, button:has-text('Start'):visible, "
                    "a:has-text('Continue'):visible, a:has-text('Start'):visible, "
                    "button:has-text('Task'):visible, a:has-text('Task'):visible"
                ).count()
                if vis_count == 0:
                    # No visible task buttons yet; the click helper already retried the same
                    # header when the first click had no effect. Give React a last moment.
                    await page.wait_for_timeout(700)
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
            store_now = load_profiles_store()
            picker_rules = []
            for rank_now, entry in enumerate(normalise_task_picker(store_now.get("task_picker"))):
                picker_rules.append({
                    "id": entry["id"],
                    "label": entry["label"],
                    "enabled": bool(entry["enabled"]),
                    "rank": rank_now,
                    "keywords": [kw.casefold() for kw in task_picker_match(entry) if kw],
                })

            picked = await page.evaluate("""
            ([minTop, maxTop, hwkKey, skippedTasks, picker]) => {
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
              const discovered = new Set();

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
                let kindLabel = '';
                if (mTask) kindLabel = 'Task ' + mTask[1];
                else if (lowerRow.includes('times table')) kindLabel = 'Times tables';
                else if (lowerRow.includes('flashcard')) kindLabel = 'Flashcards';
                else if (lowerRow.includes('revision')) kindLabel = 'Revision';
                if (kindLabel) discovered.add(kindLabel);

                let chosenRule = null;
                let chosenLen = 0;
                for (const rule of (picker || [])) {
                  for (const kw of (rule.keywords || [])) {
                    if (kw && lowerRow.includes(kw) && kw.length > chosenLen) {
                      chosenRule = rule;
                      chosenLen = kw.length;
                    }
                  }
                }
                if (chosenRule && !chosenRule.enabled) continue;
                const pickerRank = chosenRule ? chosenRule.rank : 999;

                const taskId = taskNum !== 9999
                  ? `${hwkKey}::task_${taskNum}`
                  : `${hwkKey}::${lowerRow.replace(/\\d+\\s*%/g, '').trim().slice(0, 30)}`;

                if (skippedTasks.includes(taskId)) continue;

                candidates.push({
                  el,
                  taskId,
                  pct,
                  taskNum,
                  pickerRank,
                  top: rect.top,
                  label: (rowText || btnText).slice(0, 45)
                });
              }

              if (candidates.length === 0) {
                return discovered.size ? { discovered: Array.from(discovered) } : null;
              }

              candidates.sort((a, b) => (a.pickerRank - b.pickerRank) || (a.taskNum - b.taskNum) || (a.top - b.top));
              const best = candidates[0];
              best.el.setAttribute('data-ts-click', '1');
              return { taskId: best.taskId, pct: best.pct, label: best.label, discovered: Array.from(discovered) };
            }
            """, [min_top, max_top, self.current_hwk_key, exhausted_tasks, picker_rules])

            if not picked:
                return False

            discovered = picked.get("discovered") if isinstance(picked, dict) else None
            if isinstance(discovered, list) and discovered:
                before_picker = json.dumps(normalise_task_picker(store_now.get("task_picker")), sort_keys=True)
                for label_now in discovered:
                    label_now = str(label_now or "").strip()
                    if label_now.startswith("Task "):
                        continue
                    task_picker_add_discovered(store_now, label_now)
                if json.dumps(normalise_task_picker(store_now.get("task_picker")), sort_keys=True) != before_picker:
                    save_profiles_store(store_now)

            if not picked.get("taskId"):
                return False

            tid = picked["taskId"]
            self.current_task_key = tid
            self.task_visits[tid] = self.task_visits.get(tid, 0) + 1
            await self._update_hud(page, f"Opening ({picked['pct']}%): {picked['label']}...")
            await self._click_marked_target(
                page,
                action_name="Open next task",
                detail=f"{picked['taskId']} · {picked['label']}"[:110],
                wait_ms=1800,
                attempts=3,
            )
            await page.wait_for_timeout(900)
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
        await self._goto_with_retry(
            page,
            "https://maths.sparx-learning.com/student/homework?pkg_type=homework",
            wait_until="domcontentloaded",
            timeout_ms=20000,
            attempts=2,
            action_name="Returning to homework list",
        )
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
                summary_re = re.compile(r"^\s*(?:view\s+)?summary\s*$", re.I)
                summary_btn = await self._role_control(
                    page, ("button", "link", "tab"), summary_re, last=True,
                )
                if summary_btn is None:
                    summary_btn = page.locator("button:visible, a:visible, [role='button']:visible, [role='tab']:visible").filter(
                        has_text=summary_re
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

    def _install_network_question_capture(self, page):
        """Listen silently to page traffic and cache Sparx question layouts.

        Uses Playwright page events only (no visible DevTools/Inspect window and
        no extra browser surface). All failures are ignored so capture never
        interferes with navigation or answering.
        """
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        tasks = getattr(self, "_network_capture_tasks", None)
        if tasks is None:
            tasks = self._network_capture_tasks = set()

        def spawn(coro):
            try:
                task = loop.create_task(coro)
            except Exception:
                return

            def _finish(done_task):
                tasks.discard(done_task)
                try:
                    if not done_task.cancelled():
                        done_task.exception()
                except Exception:
                    pass

            tasks.add(task)
            task.add_done_callback(_finish)

        def on_request(request):
            spawn(self._handle_network_request(request, page))

        def on_response(response):
            spawn(self._handle_network_response(response, page))

        try:
            page.on("request", on_request)
            page.on("response", on_response)
        except Exception:
            pass

    async def _handle_network_request(self, request, page):
        try:
            if str(getattr(request, "method", "") or "").upper() != "PUT":
                return
            url = str(getattr(request, "url", "") or "")
            if "sparx-learning.com" not in url.lower():
                return
            raw = None
            try:
                raw = request.post_data_buffer
            except Exception:
                raw = None
            if not raw:
                try:
                    raw = request.post_data
                except Exception:
                    raw = None
            if not raw:
                return
            try:
                page_url = page.url
            except Exception:
                page_url = ""
            self._record_network_question_payload(url, raw, "PUT request", page_url)
        except Exception:
            pass

    async def _handle_network_response(self, response, page):
        try:
            url = str(getattr(response, "url", "") or "")
            lowered = url.lower()
            if "sparx-learning.com" not in lowered:
                return
            # Real Sparx delivery path: gRPC-Web POST responses from the
            # package-activity service carry the layout JSON. Keep any
            # Activities/* RPC covered so renamed/new activity methods work.
            if "/activities/" not in lowered and "packageactivity" not in lowered:
                return
            raw = await response.body()
            if not raw:
                return
            try:
                page_url = page.url
            except Exception:
                page_url = ""
            try:
                method = str(response.request.method or "").upper()
            except Exception:
                method = ""
            source = f"{method} response".strip() if method else "response"
            self._record_network_question_payload(url, raw, source, page_url)
        except Exception:
            pass

    def _record_network_question_payload(self, url, raw, source, page_url=""):
        """Parse a captured body and store its formatted question evidence."""
        if not raw:
            return False
        try:
            items = extract_sparx_question_payload(raw)
        except Exception:
            items = None
        if not items:
            return False
        payload_key = ""
        try:
            for text in _grpc_web_payload_texts(raw):
                payload_key = _sparx_question_key_from_text(text)
                if payload_key:
                    break
        except Exception:
            payload_key = ""
        url_key = _sparx_question_key_from_url(page_url) or _sparx_question_key_from_url(url)
        evidence = format_sparx_question_payload(items)
        if not str(evidence.get("text", "") or "").strip():
            return False
        record = {
            "evidence": evidence,
            "key": payload_key or url_key,
            "page_url": str(page_url or ""),
            "url": str(url or ""),
            "source": str(source or ""),
            "captured_at": time.monotonic(),
        }
        payloads = getattr(self, "_network_question_payloads", None)
        if not isinstance(payloads, dict):
            payloads = self._network_question_payloads = {}
        by_page = getattr(self, "_network_question_by_page", None)
        if not isinstance(by_page, dict):
            by_page = self._network_question_by_page = {}
        key = payload_key or url_key
        if key:
            payloads[key] = record
        if url_key and not payload_key:
            payloads[url_key] = record
        scope = str(page_url or "").split("#", 1)[0].split("?", 1)[0].rstrip("/")
        if scope:
            by_page[scope] = record
        self._network_question_latest = record
        return True

    async def _network_question_evidence_for_page(self, page):
        """Return captured layout evidence matching the current page, if available.

        Item URLs key directly to packages/<pkg>/tasks/<task>/items/<n>. Personal
        Practice keeps a stable /student/personalpractice URL, so its latest
        captured layout for that page scope is used instead.
        """
        try:
            page_url = str(page.url or "")
        except Exception:
            page_url = ""
        url_key = _sparx_question_key_from_url(page_url)
        scope = page_url.split("#", 1)[0].split("?", 1)[0].rstrip("/")
        deadline = time.monotonic() + 1.25
        while True:
            payloads = getattr(self, "_network_question_payloads", {}) or {}
            by_page = getattr(self, "_network_question_by_page", {}) or {}
            record = payloads.get(url_key) if url_key else by_page.get(scope)
            if isinstance(record, dict):
                evidence = record.get("evidence")
                if isinstance(evidence, dict) and str(evidence.get("text", "") or "").strip():
                    return dict(evidence)
            if time.monotonic() >= deadline or getattr(self, "terminate_requested", False):
                return None
            try:
                if page.is_closed():
                    return None
            except Exception:
                pass
            await asyncio.sleep(0.08)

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
            _ensure_genai_sdk()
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

    def _ask_gemini_vision_sync(self, screenshots, prompt, thinking_level="low", model_sequence=None, question_text="", has_visual=True, skip_cache=False):
        """Multi-provider request with ordered fallback, local response caching, and usage extraction."""
        self._last_ai_transient_fail = False
        self._last_ai_cache_hit = False
        screenshots = [img for img in (screenshots or []) if img]
        cache_key = self._cache_key(screenshots if has_visual else [], prompt, question_text)
        cached = self.response_cache.get(cache_key) if not skip_cache else None
        if isinstance(cached, dict) and cached.get("text"):
            self._last_ai_cache_hit = True
            return str(cached["text"]), {"cache_hit":True,"prompt_tokens":int(cached.get("prompt_tokens",0) or 0),
                                           "output_tokens":int(cached.get("output_tokens",0) or 0),
                                           "model": str(cached.get("model") or self.model_name or "")}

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
                        usage["model"]=provider+":"+model
                        usage["provider"]=provider
                        if not skip_cache:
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
        skip_cache=False,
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
                    screenshots, prompt, thinking_level, model_sequence, question_text, has_visual, skip_cache=skip_cache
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
            tt_submit_re = re.compile(r"^\s*(?:submit(?:\s+answer)?|enter|ok|check(?:\s+answer)?)\s*$", re.I)
            tt_submit = await self._role_control(page, "button", tt_submit_re)
            if tt_submit is None:
                tt_submit = page.locator("button:visible, [role='button']:visible").filter(
                    has_text=tt_submit_re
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

        if self.skip_question_requested:
            self.skip_question_requested = False
            self.recapture_requested = False
            self._ai_interrupt_flag = False
            self.permanently_skipped.add(code_key)
            await self._update_hud(page, f"Skipped {code_key} -> moving on...")
            if not await self._advance_or_retry_pills(page):
                await self._exit_task_to_list(page)
            return
        if self.recapture_requested:
            self.recapture_requested = False
            self._ai_interrupt_flag = False
            self.question_attempts[code_key] = 0
            await self._update_hud(page, f"Recapturing {code_key}...")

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
        retry_entry = self._consume_retry_model(code_key)
        check_again_round = int(self.check_again_pending.get(code_key, 0) or 0)
        check_again_ctx = self.check_again_context.get(code_key) or {}
        pass_type = "retry" if retry_entry else ("check_again" if check_again_round > 0 else "first")

        try_again = await self._role_control(
            page, "button", re.compile(r"try\s+again|second\s+chance", re.I)
        )
        if try_again is None:
            try_again = page.locator("button:has-text('Try again'):visible, button:has-text('Second chance'):visible").first
        try:
            if await try_again.is_visible(timeout=400):
                await self._update_hud(page, f"{code_key}: Clicking 'Try again'...")
                await self._safe_click(try_again)
                await page.wait_for_timeout(900)
                await self._dismiss_video_support(page)
        except Exception:
            pass

        answer_re = re.compile(r"^\s*answer\s*$", re.I)
        answer_btn = await self._role_control(page, ("button", "link"), answer_re)
        if answer_btn is None:
            answer_btn = page.locator("button:visible, [role='button']:visible, a:visible").filter(
                has_text=answer_re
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
        network_evidence = await self._network_question_evidence_for_page(page)
        if network_evidence and str(network_evidence.get("text", "") or "").strip():
            question_evidence = network_evidence
            await self._live_log(page, "Reading question from captured Sparx payload", "process")
        else:
            await self._live_log(page, "Reading question from page text", "process")
            question_evidence = await self._extract_visible_question_text(page)
        extracted_text = str(question_evidence.get("text", "") or "").strip()
        self._current_question_text = extracted_text[:400]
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
        feedback_blocks = []
        if prev_wrong:
            feedback_blocks.append(
                f"NOTE: A previous attempt answered '{prev_wrong}' and was marked INCORRECT. Re-solve carefully from scratch."
            )
        if check_again_round > 0:
            check_feedback = str(check_again_ctx.get("feedback") or self.current_feedback or "").strip()
            feedback_blocks.append(
                "CHECK AGAIN PASS: The previous answer was rejected by Sparx. "
                f"Sparx feedback text: '{check_feedback or 'the answer was marked incorrect'}'. "
                "Use this feedback carefully, check every value again, and give a corrected answer. "
                "If the feedback shows the previous answer was wrong, do not repeat the same wrong answer unless you are sure."
            )
        elif self.current_feedback:
            feedback_blocks.append(
                f"FEEDBACK FROM SPARX after a rejected answer: '{self.current_feedback}'. Use it to correct the answer."
            )
        retry_note = ("\n" + "\n".join(feedback_blocks)) if feedback_blocks else ""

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
            has_visual_now = bool(images) or bool(evidence.get("visual", False))
            forced_sequence = None
            skip_cache_now = False
            status_label = f"Solving {code_key} ({self.base_model})..."
            thinking_level = "high" if is_final_retry else "low"
            if retry_entry:
                forced_sequence = [dict(retry_entry)]
                skip_cache_now = True
                status_label = f"Retrying {code_key} with {retry_entry['provider']}:{retry_entry['model']}..."
            elif check_again_round > 0 and self.check_again_enabled:
                failed_model = str(check_again_ctx.get("failed_model") or "")
                forced_sequence = self._check_again_model_sequence(failed_model, has_visual_now)
                skip_cache_now = True
                chosen = forced_sequence[0] if forced_sequence else None
                chosen_name = f"{chosen['provider']}:{chosen['model']}" if chosen else "configured models"
                status_label = f"Check again {code_key} ({chosen_name}) using Sparx feedback..."
            elif is_final_retry:
                status_label = f"Final try {code_key} (configured model priority)..."
            if forced_sequence and not self._ordered_models_for_request(forced_sequence, has_visual=has_visual_now):
                # The chosen model cannot read this visual question; fall back to the saved order.
                forced_sequence = None
                skip_cache_now = False
            return await self._ask_gemini_vision_async(
                page,
                list(images),
                prompt,
                thinking_level=thinking_level,
                model_sequence=forced_sequence,
                crop_box=box_for_anim,
                crop_saved_pct=pct_saved,
                status_label=status_label,
                question_data=evidence,
                skip_cache=skip_cache_now,
            )

        answer_text = await run_ai(question_images, q_clip, saved_pct)
        # A HUD Retry with... click during the AI request reruns this same question
        # once with the chosen model for this question only.
        if (
            self._retry_model_requested
            and not (self.skip_question_requested or self.recapture_requested
                     or self.terminate_requested or self._ai_interrupt_flag)
        ):
            live_retry = self._consume_retry_model(code_key)
            if live_retry:
                retry_entry = live_retry
                self._active_retry_model = f"{live_retry.get('provider')}:{live_retry.get('model')}"
                pass_type = "retry"
                await self._update_hud(
                    page,
                    f"Retrying {code_key} with {self._active_retry_model}...",
                )
                answer_text = await run_ai(question_images, q_clip, saved_pct)
        if self.skip_question_requested:
            self.skip_question_requested = False
            self.recapture_requested = False
            self._ai_interrupt_flag = False
            self.permanently_skipped.add(code_key)
            await self._update_hud(page, f"Skipped {code_key} -> moving on...")
            if not await self._advance_or_retry_pills(page):
                await self._exit_task_to_list(page)
            return
        if self.recapture_requested:
            self.recapture_requested = False
            self._ai_interrupt_flag = False
            self.question_attempts[code_key] = 0
            await self._update_hud(page, f"Recapturing {code_key}...")
            return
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

        if self.study_mode and (clean_ans or is_interactive_hint):
            shown_answer = (
                "Interactive question - follow the steps on screen" if is_interactive_hint else clean_ans
            )
            unit_lbl = f" ({expected_unit})" if expected_unit and not is_interactive_hint else ""
            self._log_attempt(
                code_key, shown_answer, "shown", pass_type=pass_type, feedback=self.current_feedback
            )
            await self._show_study_answer(page, code_key, shown_answer, expected_unit)
            await self._update_hud(
                page,
                f"Study mode {code_key}: {shown_answer}{unit_lbl} - enter it yourself, then Resume",
            )
            self.paused = True
            return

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

        submit_re = re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|mark(?:\s+answer)?|verify(?:\s+answer)?|enter)\s*$", re.I)
        submit_btn = await self._role_control(page, ("button", "link"), submit_re)
        if submit_btn is None:
            submit_btn = page.locator("button:visible, [role='button']:visible, a:visible").filter(
                has_text=submit_re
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
            feedback_text = self._extract_feedback_text(body_after) or "Sparx marked the answer incorrect."
            self.current_feedback = feedback_text
            self.last_wrong_answer[code_key] = saved_val
            self.failed_first_pass.add(code_key)
            failed_model = self.model_name or self.base_model or ""
            self._log_attempt(
                code_key, saved_val, "rejected", pass_type=pass_type,
                feedback=feedback_text, model=failed_model,
            )
            next_round = check_again_round + 1
            if self.check_again_enabled and next_round <= 2:
                self.check_again_pending[code_key] = next_round
                self.check_again_context[code_key] = {
                    "failed_model": failed_model,
                    "feedback": feedback_text,
                    "round": next_round,
                }
                await self._update_hud(
                    page,
                    f"{code_key} was marked incorrect — check-again pass {next_round} with Sparx feedback...",
                )
            else:
                self.check_again_pending.pop(code_key, None)
                self.check_again_context.pop(code_key, None)
                await self._update_hud(page, f"{code_key} was marked incorrect — recalculating and queuing another attempt...")
            if not clicked_continue:
                await self._advance_or_retry_pills(page)
        else:
            if self.track_bookwork and self.current_code and self.current_code != "--" and saved_val:
                self._save_bookwork(self.current_code, saved_val)
            self.failed_first_pass.discard(code_key)
            self.permanently_skipped.discard(code_key)
            self.last_wrong_answer.pop(code_key, None)
            self.check_again_pending.pop(code_key, None)
            self.check_again_context.pop(code_key, None)
            self.current_feedback = ""
            self._log_attempt(
                code_key, saved_val, "accepted", pass_type=pass_type, feedback="",
                model=self.model_name or self.base_model or "",
            )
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
        bw_submit_re = re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|confirm)\s*$", re.I)
        submit_loc = await self._role_control(page, "button", bw_submit_re)
        if submit_loc is None:
            submit_loc = page.locator(
                "button:visible, [role='button']:visible"
            ).filter(has_text=bw_submit_re).first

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

        bw_probe_re = re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|confirm)\s*$", re.I)
        submit_btn_probe = await self._role_control(page, "button", bw_probe_re)
        if submit_btn_probe is None:
            submit_btn_probe = page.locator(
                "button:visible, [role='button']:visible"
            ).filter(has_text=bw_probe_re).first
        after_re = re.compile(r"continue|start question|retry question|got it", re.I)
        after_btn = await self._role_control(page, ("button", "link"), after_re)
        if after_btn is None:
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
                await self._click_marked_target(page, action_name="Open My Homework", detail=marked, wait_ms=1800, attempts=3)
                await page.wait_for_timeout(1000)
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
                await self._click_marked_target(
                    page,
                    action_name="End-of-homework popup",
                    detail=clicked_label,
                    wait_ms=1300,
                    attempts=3,
                )
                await page.wait_for_timeout(700)
                return True
        except Exception:
            pass
        return False

    async def _logout(self, page):
        """Best-effort explicit sign-out between queued profiles."""
        try:
            if page is None or page.is_closed():
                return False
            await self._update_hud(page, "Signing out before the next queued profile...")
            selectors = (
                "a[href*='logout' i]:visible, a[href*='signout' i]:visible, "
                "a[href*='sign-out' i]:visible, [aria-label*='log out' i]:visible, "
                "[aria-label*='sign out' i]:visible",
                "a:visible, button:visible, [role='button']:visible, [role='menuitem']:visible",
            )
            for selector in selectors:
                controls = page.locator(selector)
                if selector.startswith("a:visible"):
                    controls = controls.filter(has_text=re.compile(r"^\s*(?:log\s*out|sign\s*out)\s*$", re.I))
                try:
                    count = await controls.count()
                except Exception:
                    count = 0
                for index in range(min(count, 4)):
                    try:
                        await self._safe_click(controls.nth(index))
                    except Exception:
                        continue
                    await page.wait_for_timeout(1400)
                    try:
                        confirm = page.locator("button:visible, [role='button']:visible").filter(
                            has_text=re.compile(r"^\s*(?:log\s*out|sign\s*out|yes|confirm)\s*$", re.I)
                        ).first
                        if await confirm.is_visible(timeout=700):
                            await self._safe_click(confirm)
                            await page.wait_for_timeout(1200)
                    except Exception:
                        pass
                    return True
            try:
                await page.context.clear_cookies()
            except Exception:
                pass
            return False
        except Exception:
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
        pal = THEME_MODAL_PALETTES[SINGLE_THEME]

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
        browser_id = self.cfg.get("browser_id", "chromium")
        browser_path = self.cfg.get("browser_path")
        if browser_id == "safari":
            # Safari cannot be scripted by Playwright; run the controlled
            # session in the bundled Chromium engine as a safe fallback.
            browser_id, browser_path = "chromium", None
        print(f"  [i] Browser: {browser_id} · scale {target_dsf} · work area {work_w}x{work_h}.")
        add_live_log(f"Browser selected · {browser_id}", "success")
        headless = scheduled_browser_headless()
        if browser_id == "firefox":
            # Stock Firefox ignores Chromium's --force-device-scale-factor; its own
            # device-pixels-per-CSS-pixel pref applies the same 75% page zoom.
            firefox_options = {
                "headless": headless,
                "slow_mo": 50,
                "args": [] if headless else ["--new-window"],
                "firefox_user_prefs": {"layout.css.devPixelsPerPx": f"{target_dsf:.2f}"},
            }
            if browser_path:
                firefox_options["executable_path"] = browser_path
            return await pw.firefox.launch(**firefox_options)
        args = sparx_browser_launch_args(target_dsf)
        base = {"headless":headless,"slow_mo":50,"args":args,"chromium_sandbox":True,"ignore_default_args":["--no-sandbox"]}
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

    def _on_browser_gone(self, *_):
        # Closing the Sparx browser window while it is working is a stop
        # request that must bring the dashboard back. Ignore close events
        # fired while our own shutdown cleanup closes the context/browser.
        if self._cleanup_started:
            return
        self.terminate_requested = True
        self.browser_closed = True

    async def run(self):
        from hud_script import HUD_SCRIPT
        from playwright.async_api import async_playwright
        keyboard_api = _ensure_keyboard()
        async with async_playwright() as pw:
            if keyboard_api:
                hotkeys = normalise_hotkeys(self.hotkeys)
                self.hotkeys = hotkeys

                def on_global_terminate():
                    print(f"\n[Stop] {self._hotkey_label('stop')} pressed! Stopping after current step...")
                    self.terminate_requested = True

                def on_global_pause():
                    now = time.monotonic()
                    if now - self._last_hotkey_ts < 0.4:
                        return
                    self._last_hotkey_ts = now
                    self.paused = not self.paused
                    print(f"\n[{'Paused' if self.paused else 'Resumed'}] {self._hotkey_label('pause')} pressed.")

                def on_global_skip():
                    self.skip_question_requested = True
                    self._ai_interrupt_flag = True
                    print(f"\n[Skip] {self._hotkey_label('skip')} pressed! Skipping current question...")

                def on_global_recapture():
                    self.recapture_requested = True
                    self._ai_interrupt_flag = True
                    print(f"\n[Recapture] {self._hotkey_label('screenshot')} pressed! Re-capturing screenshot...")

                try:
                    keyboard_api.add_hotkey(hotkeys["stop"], on_global_terminate)
                    keyboard_api.add_hotkey(hotkeys["pause"], on_global_pause)
                    keyboard_api.add_hotkey(hotkeys["skip"], on_global_skip)
                    keyboard_api.add_hotkey(hotkeys["screenshot"], on_global_recapture)
                    print(
                        "  [i] Global shortcuts activated: "
                        f"{self._hotkey_label('pause')} (pause), "
                        f"{self._hotkey_label('skip')} (skip), "
                        f"{self._hotkey_label('stop')} (stop), "
                        f"{self._hotkey_label('screenshot')} (recapture)."
                    )
                except Exception as e:
                    print(f"  [!] Keyboard hook skipped: {e}")

            launch_handles = get_visible_window_handles()
            try:
                browser = await self._launch_browser(pw)
            except BaseException:
                # Hotkey hooks are global OS hooks. Always release them even if
                # the selected browser fails before the session try/finally.
                if keyboard_api:
                    try:
                        keyboard_api.unhook_all()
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
                    browser.on("disconnected", self._on_browser_gone)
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
                page.on("close", self._on_browser_gone)
                self._install_network_question_capture(page)
                try:
                    await page.bring_to_front()
                except Exception:
                    pass
                await apply_page_window_bounds(ctx, page, maximized=True, launch_handles=launch_handles)
                apply_window_icon_by_title("Sparx", ICON_FILE)
                await self._recover_previous_checkpoint(page)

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
                            body = (
                                await page.inner_text("body", timeout=self._adaptive_ms(8000, minimum=5000, maximum=30000))
                            ).lower()
                        except Exception:
                            pass
                        url = page.url.lower()

                        # 0. Login / school picker / SSO screen: resume from the exact live state.
                        # _login() is idempotent: it redoes only the unfinished step, so an
                        # interrupted school choice, typing or Log in click is retried here.
                        login_state, _login_info = await self._login_page_state(page)
                        if login_state in ("select_school", "auth", "landing", "microsoft") or (
                            "login.microsoftonline.com" in url and "homework" not in body
                        ):
                            idle_cycles = 0
                            done_checks = 0
                            if login_state == "auth" and await self._login_error_text(page):
                                # Sparx already rejected the saved credentials. Do not hammer the
                                # account: wait for a manual sign-in (or an edited profile).
                                await self._update_hud(page, "Waiting for login details / manual sign-in...")
                                await page.wait_for_timeout(1000)
                                continue
                            if login_state == "microsoft" or "login.microsoftonline.com" in url:
                                await self._update_hud(page, "Waiting for Microsoft sign-in to complete...")
                                await page.wait_for_timeout(1200)
                                continue
                            await self._login(page, initial_nav=False)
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
                        transition_re = re.compile(
                            r"next question|back to task list|back to tasks|back to homework|view summary|finish",
                            re.I,
                        )
                        transition_btn = await self._role_control(page, ("button", "link"), transition_re)
                        if transition_btn is None:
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
                            end_summary_re = re.compile(r"^\s*summary\s*$", re.I)
                            summary_action = await self._role_control(
                                page, ("button", "link"), end_summary_re, last=True,
                            )
                            if summary_action is None:
                                summary_action = page.locator(
                                    "button:visible, a:visible, [role='button']:visible"
                                ).filter(has_text=end_summary_re).last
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
                        loop_answer_re = re.compile(r"^\s*answer\s*$", re.I)
                        answer_controls = await self._role_control(page, ("button", "link"), loop_answer_re)
                        if answer_controls is not None:
                            has_answer_btn = True
                        else:
                            has_answer_btn = await page.locator("button:visible, [role='button']:visible, a:visible").filter(
                                has_text=loop_answer_re
                            ).count() > 0
                        loop_submit_re = re.compile(r"^\s*(?:submit(?:\s+answer)?|check(?:\s+answer)?|mark(?:\s+answer)?|verify(?:\s+answer)?|enter)\s*$", re.I)
                        submit_controls = await self._role_control(page, ("button", "link"), loop_submit_re)
                        if submit_controls is None:
                            submit_controls = page.locator("button:visible, [role='button']:visible, a:visible").filter(
                                has_text=loop_submit_re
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

                if not self.terminate_requested and page is not None and not page.is_closed():
                    if self.queue_mode:
                        if self.logout_after:
                            await self._logout(page)
                    else:
                        await self._prompt_download_session_codes(ctx, page)
            finally:
                self._cleanup_started = True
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
                if self.queue_mode and ctx is not None:
                    try:
                        await ctx.clear_cookies()
                    except Exception:
                        pass
                if keyboard_api:
                    try:
                        keyboard_api.unhook_all()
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


def _queue_profile_names(queue):
    """Return stable display names for every entry in a queue config list."""
    names = []
    for index, entry in enumerate(queue if isinstance(queue, list) else [], 1):
        if isinstance(entry, dict):
            names.append(str(entry.get("profile_name") or f"Profile {index}"))
        else:
            names.append(f"Profile {index}")
    return names


# True when the latest queue run stopped because the study browser was closed
# by the user; async_main then reopens the dashboard without the setup splash.
_LAST_SESSION_BROWSER_CLOSED = False
# Interactive queue runs reopen the dashboard after each finished profile and
# auto-continue the queue. Scheduled runs leave this hook as None.
_QUEUE_HANDOFF_HOOK = None
_QUEUE_HANDOFF_AUTO = False
_QUEUE_HANDOFF_CANCELLED = False


async def _run_queue(queue, *, total=None, start_index=0):
    """Run queued profiles sequentially, persisting resume progress after each one."""
    global _LAST_SESSION_BROWSER_CLOSED
    _LAST_SESSION_BROWSER_CLOSED = False
    if not isinstance(queue, list) or not queue:
        return True
    names_all = _queue_profile_names(queue)
    try:
        total = int(total or len(queue))
    except (TypeError, ValueError):
        total = len(queue)
    total = max(total, len(queue))
    try:
        start_index = max(0, int(start_index or 0))
    except (TypeError, ValueError):
        start_index = 0
    queue_run_id = f"queue-{int(time.time() * 1000)}-{secrets.token_hex(3)}"
    for index in range(start_index, len(queue)):
        entry = queue[index]
        if not isinstance(entry, dict):
            continue
        run_cfg = dict(entry)
        run_cfg["queue_mode"] = True
        run_cfg["queue_run_id"] = queue_run_id
        run_cfg["queue_index"] = index
        run_cfg["queue_total"] = total
        run_cfg["queue_start_index"] = start_index
        run_cfg["queue_profile_names"] = list(names_all)
        run_cfg["logout_after"] = index < len(queue) - 1
        name = names_all[index] if index < len(names_all) else f"Profile {index + 1}"
        save_queue_progress(names_all, index, index, total=total)
        if total > 1:
            print(f"\n[Queue] Profile {index + 1}/{total}: {name}")
            add_live_log(f"Queue {index + 1}/{total} · {name}", "info")
        bot = SparxBot(run_cfg)
        try:
            await bot.run()
        finally:
            if keyboard:
                try:
                    keyboard.unhook_all()
                except Exception:
                    pass
        if bot.terminate_requested:
            _LAST_SESSION_BROWSER_CLOSED = bool(getattr(bot, "browser_closed", False))
            save_queue_progress(names_all, index, index, total=total)
            if index < total - 1:
                print(f"[Queue] Stopped at profile {index + 1}/{total}; remaining profiles were not started.")
            return False
        save_queue_progress(names_all, index + 1, index + 1, total=total)
        if index + 1 < len(queue):
            handoff = _QUEUE_HANDOFF_HOOK
            if handoff is not None:
                keep_going = await handoff()
                if not keep_going:
                    return False
    clear_queue_progress()
    return True


def _build_scheduled_cfg(store, profile_name, ai_config, model_order, api_key,
                         browser_id, browser_path, usage_store):
    profiles = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
    saved = profiles.get(profile_name) or {}
    saved_resume = bool(saved.get("resume", False))
    session_store = load_session_store()
    profile_session = get_profile_session(session_store, profile_name)
    overrides = normalise_profile_overrides(saved.get("overrides"))
    effective_order = apply_profile_model_overrides(model_order, overrides)
    first_model = (effective_order[0]["provider"] + ":" + effective_order[0]["model"]) if effective_order else ""
    try:
        scheduled_delay = normalise_delay_seconds(saved.get("delay_sec"), 2)
    except ValueError:
        scheduled_delay = 2
    effective_browser_pref = overrides.get("browser") or store.get("preferred_browser", "auto")
    if overrides.get("browser"):
        browser_id, browser_path = resolve_browser(effective_browser_pref)
    return {
        "api_key": api_key,
        "ai_config": ai_config,
        "model_order": effective_order,
        "smart_save": ai_config.get("smart_save", True),
        "layout": overrides.get("hud_layout") or ai_config.get("layout", "corner"),
        "profile_name": profile_name,
        "username": str(saved.get("username", "")).strip(),
        "password": str(saved.get("password", "")),
        "login_mode": normalise_login_mode(saved.get("login_mode")),
        "school": str(saved.get("school", "")).strip(),
        "delay_sec": overrides.get("delay_sec", scheduled_delay),
        "model": first_model,
        "resume": saved_resume,
        "track_bookwork": bool(saved.get("track_bookwork", True)),
        "study_mode": bool(overrides.get("study_mode", ai_config.get("study_mode", False))),
        "saved_data": profile_session if saved_resume else {},
        "brave_path": find_brave(),
        "browser_id": browser_id,
        "browser_path": browser_path,
        "theme": SINGLE_THEME,
        "usage_cfg": usage_store,
        "hotkeys": normalise_hotkeys(store.get("hotkeys")),
    }


async def async_scheduled_main():
    """Run the saved queue from a scheduled task without opening the dashboard."""
    try:
        STARTUP_STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
        STARTUP_STATUS_FILE.write_text("READY", encoding="utf-8")
    except Exception:
        pass
    try:
        clear_update_pending_marker()
    except Exception:
        pass
    store = load_profiles_store()
    profiles = store.get("profiles") if isinstance(store.get("profiles"), dict) else {}
    queue_names = []
    if isinstance(store.get("queue"), list):
        for item in store["queue"]:
            qname = str(item or "").strip()
            if qname and qname in profiles and qname not in queue_names:
                queue_names.append(qname)
    if not queue_names:
        print("[Scheduled] No saved queue is configured; skipping this run.")
        notify_scheduled_done("Scheduled TurboSparx run skipped: no saved queue is configured.")
        return
    ai_config = load_ai_config()
    model_order = ai_config.get("model_order", [])
    if not any(v.get("key") for v in ai_config.get("providers", {}).values()) or not model_order:
        print("[Scheduled] AI provider key or models are missing; skipping this run.")
        notify_scheduled_done("Scheduled TurboSparx run skipped: add an AI provider key and load models.")
        return
    api_key = ai_config["providers"].get("gemini", {}).get("key", "")
    browser_id, browser_path = resolve_browser(store.get("preferred_browser", "auto"))
    usage_store = load_usage_store()
    queue_cfgs = []
    runnable_names = []
    for qname in queue_names:
        profile = profiles.get(qname) or {}
        if profile_missing_login_fields(profile):
            continue
        queue_cfgs.append(_build_scheduled_cfg(
            store, qname, ai_config, model_order, api_key,
            browser_id, browser_path, usage_store,
        ))
        runnable_names.append(qname)
    if not queue_cfgs:
        print("[Scheduled] Saved queue profiles are incomplete; skipping this run.")
        notify_scheduled_done("Scheduled TurboSparx run skipped: complete the saved queue profiles first.")
        return
    progress = normalise_queue_progress(store.get("queue_progress"))
    start_index = 0
    if progress["queue"] == runnable_names and 0 <= progress["next_index"] < len(queue_cfgs):
        start_index = progress["next_index"]
    total = len(queue_cfgs)
    for qcfg in queue_cfgs:
        qcfg["queue_mode"] = True
        qcfg["queue_total"] = total
        qcfg["queue_start_index"] = start_index
    completed_all = await _run_queue(queue_cfgs, total=total, start_index=start_index)
    after = normalise_queue_progress(load_profiles_store().get("queue_progress"))
    if completed_all:
        notify_scheduled_done(f"Scheduled queue finished: all {total} profile(s) completed.")
    else:
        done = after.get("completed", start_index)
        notify_scheduled_done(f"Scheduled queue stopped after {done}/{total} profile(s).")


async def _queue_handoff_dashboard():
    """Open the dashboard between queued profiles and auto-resume the next one."""
    global _QUEUE_HANDOFF_AUTO, _QUEUE_HANDOFF_CANCELLED
    _QUEUE_HANDOFF_CANCELLED = False
    _QUEUE_HANDOFF_AUTO = True
    cfg = await launch_app_screen()
    if not cfg:
        _QUEUE_HANDOFF_CANCELLED = True
        return False
    return True


async def async_main():
    global _QUEUE_HANDOFF_HOOK, _QUEUE_HANDOFF_CANCELLED
    if is_scheduled_run():
        await async_scheduled_main()
        return
    while True:
        cfg = await launch_app_screen()
        if not cfg:
            print("  Launcher closed.")
            return
        queue = cfg.get("queue") if cfg.get("queue_mode") else None
        if isinstance(queue, list) and queue:
            _QUEUE_HANDOFF_HOOK = _queue_handoff_dashboard
            try:
                await _run_queue(
                    queue,
                    total=cfg.get("queue_total", len(queue)),
                    start_index=cfg.get("queue_start_index", 0),
                )
            finally:
                _QUEUE_HANDOFF_HOOK = None
            if _QUEUE_HANDOFF_CANCELLED:
                _QUEUE_HANDOFF_CANCELLED = False
                return
            # Reopen the dashboard when the queued browser closes. Between
            # profiles the handoff already showed the next queue state.
            continue
        run_cfg = dict(cfg)
        run_cfg["queue_mode"] = False
        run_cfg["logout_after"] = False
        bot = SparxBot(run_cfg)
        await bot.run()
        # The study browser has closed (finished or closed by the user):
        # reopen TurboSparx immediately so the dashboard is ready again.
        continue


def main():
    try:
        # Avoid loading pricing and optional SDKs until their features are used.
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
        sys.exit(1)
