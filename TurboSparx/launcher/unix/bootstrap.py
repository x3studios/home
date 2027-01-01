#!/usr/bin/env python3
"""Set up and start TurboSparx on macOS, Linux and ChromeOS (Linux container).

Standard library only. Creates a local Python virtual environment inside
``runtime/venv``, installs the pinned packages, downloads the Playwright
Chromium engine into ``runtime/browsers``, then launches the desktop app.
Later launches reuse the runtime and start immediately.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PACKAGE_PINS = ("google-genai==3.12.0", "playwright==1.66.1")
SETUP_STAMP = "posix-v1 " + " ".join(PACKAGE_PINS)


def package_root() -> Path:
    return Path(__file__).resolve().parents[2]


def append_log(root: Path, message: str) -> None:
    try:
        runtime = root / "runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        with (runtime / "startup.log").open("a", encoding="utf-8") as handle:
            handle.write(message.rstrip("\n") + "\n")
    except OSError:
        pass


def show_error(root: Path, message: str) -> None:
    print(f"[TurboSparx] {message}", file=sys.stderr, flush=True)
    append_log(root, message)
    try:
        runtime = root / "runtime"
        runtime.mkdir(parents=True, exist_ok=True)
        (runtime / "bootstrap_error.txt").write_text(message + "\n", encoding="utf-8")
    except OSError:
        pass
    if sys.platform == "darwin" and shutil.which("osascript"):
        safe = message.replace("\\", "\\\\").replace('"', '\\"')[:500]
        try:
            subprocess.run(
                ["osascript", "-e", f'display dialog "{safe}" with title "TurboSparx" buttons {{"OK"}}'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
            )
        except Exception:
            pass
    elif shutil.which("zenity"):
        try:
            subprocess.run(
                ["zenity", "--error", "--title=TurboSparx", f"--text={message}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
            )
        except Exception:
            pass
    elif shutil.which("notify-send"):
        try:
            subprocess.run(
                ["notify-send", "TurboSparx", message[:220]],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
            )
        except Exception:
            pass


def read_app_version(app_file: Path) -> str:
    try:
        source = app_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    match = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', source, re.M)
    return match.group(1) if match else ""


def python_has_pip(python: str) -> bool:
    try:
        result = subprocess.run(
            [python, "-m", "pip", "--version"], capture_output=True, text=True, timeout=60,
        )
    except Exception:
        return False
    return result.returncode == 0


def runtime_signature(paths):
    # Validate the same interpreter, SDK and browser on every warm start.
    return [[str(path), path.stat().st_size, path.stat().st_mtime_ns] for path in paths]


def cached_runtime_valid(cache, python):
    try:
        records = json.loads(cache.read_text(encoding="utf-8"))
        if len(records) != 5 or records[0][0] != str(python):
            return False
        paths = [Path(record[0]) for record in records]
        return (all(path.is_file() for path in paths) and os.access(paths[-1], os.X_OK)
                and runtime_signature(paths) == records)
    except (OSError, ValueError, TypeError, IndexError, KeyError):
        return False


def ready_interpreter(root: Path, runtime: Path, app_file: Path) -> tuple[str, str] | None:
    """Return ``(python, extra_pythonpath)`` when the runtime is ready, else None."""
    stamp = runtime / "setup_ready.txt"
    if not stamp.is_file() or not app_file.is_file():
        return None
    try:
        if stamp.read_text(encoding="utf-8").strip() != SETUP_STAMP:
            return None
    except OSError:
        return None
    if not (root / "icons" / "provider-openai.svg").is_file():
        return None
    try:
        if not any((runtime / "browsers").glob("chromium-*")):
            return None
    except OSError:
        return None
    venv_python = runtime / "venv" / "bin" / "python"
    if venv_python.is_file():
        cache = runtime / "verified_runtime.json"
        if cached_runtime_valid(cache, venv_python):
            return str(venv_python), ""
        try:
            check = subprocess.run(
                [str(venv_python), "-c",
                 "from google import genai; from playwright.sync_api import sync_playwright; "
                 "import json, playwright.sync_api, pathlib; p=sync_playwright().start(); "
                 "exe=pathlib.Path(p.chromium.executable_path); p.stop(); "
                 "print(json.dumps([genai.__file__,playwright.sync_api.__file__,str(exe)])); "
                 "raise SystemExit(int(not exe.is_file()))"],
                env={**os.environ, "PLAYWRIGHT_BROWSERS_PATH": str(runtime / "browsers")},
                capture_output=True, timeout=20,
            )
            if check.returncode == 0:
                try:
                    paths = [venv_python, stamp, *map(Path, json.loads(check.stdout.splitlines()[-1]))]
                    cache.write_text(json.dumps(runtime_signature(paths)), encoding="utf-8")
                except (OSError, ValueError, TypeError, IndexError):
                    pass
                return str(venv_python), ""
        except (OSError, subprocess.TimeoutExpired):
            pass
        return None
    site_packages = runtime / "site-packages"
    if (site_packages / "playwright").is_dir():
        return sys.executable, str(site_packages)
    return None


def create_venv(runtime: Path) -> Path | None:
    venv_dir = runtime / "venv"
    venv_python = venv_dir / "bin" / "python"
    if venv_python.is_file() and python_has_pip(str(venv_python)):
        return venv_python
    print("[TurboSparx] Creating local Python environment...", flush=True)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "venv", str(venv_dir)],
            capture_output=True, text=True, timeout=240,
        )
    except Exception as exc:
        print(f"[TurboSparx] Could not create venv: {exc}", flush=True)
        return None
    if result.returncode == 0 and venv_python.is_file() and python_has_pip(str(venv_python)):
        return venv_python
    detail = (result.stderr or result.stdout or "").strip().splitlines()
    if detail:
        print("[TurboSparx] " + detail[-1][:300], flush=True)
    return None


def install_with_target(runtime: Path) -> str | None:
    """Fallback when venv creation is unavailable: install into runtime/site-packages."""
    python = sys.executable
    if not python_has_pip(python):
        return None
    target = runtime / "site-packages"
    target.mkdir(parents=True, exist_ok=True)
    command = [
        python, "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
        "--upgrade", "--target", str(target), *PACKAGE_PINS,
    ]
    if subprocess.run(command, timeout=900).returncode != 0:
        return None
    return str(target)


def run_checked(command: list[str], env: dict[str, str], root: Path, timeout: int = 900) -> bool:
    print("[TurboSparx] Running: " + " ".join(command[:4]), flush=True)
    append_log(root, "$ " + " ".join(command))
    log_path = root / "runtime" / "startup.log"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as log_handle:
            result = subprocess.run(
                command, env=env, cwd=str(root), timeout=timeout,
                stdout=log_handle, stderr=subprocess.STDOUT,
            )
    except Exception as exc:
        show_error(root, f"Setup command failed: {exc}")
        return False
    if result.returncode != 0:
        show_error(
            root,
            "TurboSparx setup failed. Check your internet connection and run the launcher again. "
            f"Details are in {root / 'runtime' / 'bootstrap_error.txt'}.",
        )
        return False
    return True


def main() -> int:
    root = package_root()
    runtime = root / "runtime"
    app_dir = root / "app"
    app_file = app_dir / "turbosparx_bot.py"
    runtime.mkdir(parents=True, exist_ok=True)
    if not app_file.is_file():
        show_error(root, f"TurboSparx application files are missing from {root}.")
        return 1
    if not (root / "icons" / "provider-openai.svg").is_file():
        show_error(root, "TurboSparx interface icons are missing from the icons/ folder. Extract the whole package again.")
        return 1

    venv_python = runtime / "venv" / "bin" / "python"
    base_env = os.environ.copy()
    base_env["SPARX_ROOT"] = str(root)
    base_env["PLAYWRIGHT_BROWSERS_PATH"] = str(runtime / "browsers")
    # Keep compiled modules for subsequent launches in the private runtime.
    base_env["PYTHONPYCACHEPREFIX"] = str(runtime / "pycache")

    ready = ready_interpreter(root, runtime, app_file)
    if ready is not None:
        python, extra_path = ready
    else:
        python = ""
        extra_path = ""
        candidate = create_venv(runtime)
        if candidate is not None:
            python = str(candidate)
        else:
            target = install_with_target(runtime)
            if target:
                python = sys.executable
                extra_path = target
            else:
                show_error(
                    root,
                    "TurboSparx needs Python 3.11+ with venv support. On Debian, Ubuntu or ChromeOS Linux run: "
                    "sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip",
                )
                return 1
        env = base_env.copy()
        if extra_path:
            env["PYTHONPATH"] = extra_path
        if candidate is not None:
            if not run_checked(
                [python, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", *PACKAGE_PINS],
                env, root,
            ):
                return 1
        # Optional global hotkeys: install best-effort and keep going if unavailable.
        keyboard_cmd = [python, "-m", "pip", "install", "--disable-pip-version-check", "--no-input"]
        if extra_path:
            keyboard_cmd += ["--upgrade", "--target", extra_path]
        keyboard_cmd.append("keyboard")
        append_log(root, "$ " + " ".join(keyboard_cmd))
        try:
            with (runtime / "startup.log").open("a", encoding="utf-8") as keyboard_log:
                subprocess.run(
                    keyboard_cmd, env=env, cwd=str(root), timeout=300,
                    stdout=keyboard_log, stderr=subprocess.STDOUT,
                )
        except Exception:
            pass
        if not run_checked([python, "-m", "playwright", "install", "chromium"], env, root, timeout=1200):
            return 1
        try:
            (runtime / "setup_ready.txt").write_text(SETUP_STAMP + "\n", encoding="utf-8")
        except OSError:
            pass

    env = base_env.copy()
    if extra_path:
        env["PYTHONPATH"] = extra_path
    env["TURBOSPARX_LAUNCHER"] = "posix"
    print(f"[TurboSparx] Starting TurboSparx v{read_app_version(app_file) or '?'}...", flush=True)
    try:
        os.chdir(root)
        os.execve(python, [python, str(app_file), *sys.argv[1:]], env)
    except Exception as exc:
        show_error(root, f"Could not start TurboSparx: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
