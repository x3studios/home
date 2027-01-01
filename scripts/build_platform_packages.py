#!/usr/bin/env python3
"""Build the macOS, ChromeOS and Linux TurboSparx release packages.

All three packages share one cross-platform payload: the Python application,
the interface icons and the POSIX launcher (``launcher/unix``). The macOS
package wraps the payload in a ``TurboSparx.app`` bundle. The ChromeOS and
Linux packages are a folder with ``start-turbosparx.sh`` and ``install.sh``.

Standard library only so the release workflow and local checks can run it
without extra dependencies.
"""

from __future__ import annotations

import argparse
import plistlib
import re
import shutil
import stat
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXED_ZIP_DATE = (2026, 1, 9, 15, 0, 0)
FIXED_MTIME = 1796914800  # 2027-01-09 15:00:00 UTC

UNIX_FILES = ("bootstrap.py", "start.sh", "install.sh", "README.txt")


def read_version(root: Path) -> str:
    source = (root / "TurboSparx" / "app" / "turbosparx_bot.py").read_text(encoding="utf-8")
    match = re.search(r'^APP_VERSION\s*=\s*"([^"]+)"', source, re.M)
    if not match:
        raise SystemExit("Could not read APP_VERSION from TurboSparx/app/turbosparx_bot.py")
    version = match.group(1)
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:\.\d+)?", version):
        raise SystemExit(f"Invalid APP_VERSION: {version!r}")
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    project = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M)
    if not project or project.group(1) != version:
        raise SystemExit("APP_VERSION and pyproject.toml version do not match.")
    return version


def set_executable(path: Path) -> None:
    path.chmod(path.stat().st_mode | 0o755)


def build_payload(root: Path, dest: Path) -> None:
    """Create the shared POSIX payload folder at ``dest``."""
    dest.mkdir(parents=True, exist_ok=True)
    app_dest = dest / "app"
    app_dest.mkdir()
    app_source = root / "TurboSparx" / "app"
    for entry in sorted(app_source.iterdir()):
        if entry.is_file() and (entry.suffix == ".py" or entry.name == "pricing.json"):
            shutil.copy2(entry, app_dest / entry.name)

    icons_source = root / "TurboSparx" / "icons"
    if not (icons_source / "provider-openai.svg").is_file():
        raise SystemExit(f"Interface icons are missing from {icons_source}")
    shutil.copytree(icons_source, dest / "icons")

    shutil.copy2(root / "TurboSparx" / "image.png", dest / "image.png")

    unix_source = root / "TurboSparx" / "launcher" / "unix"
    shutil.copy2(unix_source / "README.txt", dest / "README.md")
    unix_dest = dest / "launcher" / "unix"
    unix_dest.mkdir(parents=True)
    for name in UNIX_FILES:
        source = unix_source / name
        if not source.is_file():
            raise SystemExit(f"Missing POSIX launcher file: {source}")
        shutil.copy2(source, unix_dest / name)
    shutil.copy2(unix_source / "start-turbosparx.sh", dest / "start-turbosparx.sh")

    (dest / "install.sh").write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\n'
        'export TURBOSPARX_PACKAGE_ROOT="$ROOT"\n'
        'exec /bin/bash "$ROOT/launcher/unix/install.sh" "$@"\n',
        encoding="utf-8",
    )
    for script in (
        dest / "start-turbosparx.sh",
        dest / "install.sh",
        unix_dest / "start.sh",
        unix_dest / "install.sh",
        unix_dest / "bootstrap.py",
    ):
        set_executable(script)


def macos_launcher_script() -> str:
    return """#!/bin/bash
# Copy the bundled payload to Application Support (keeping saved data) and start.
set -euo pipefail

RESOURCES="$(cd "$(dirname "$0")/../Resources" && pwd)"
PAYLOAD="$RESOURCES/payload"
INSTALL="$HOME/Library/Application Support/TurboSparx/TurboSparx"
mkdir -p "$INSTALL"
rm -rf "$INSTALL/app" "$INSTALL/launcher" "$INSTALL/icons"

for item in app launcher icons image.png README.md README-macOS.txt start-turbosparx.sh install.sh; do
  if [ -d "$PAYLOAD/$item" ]; then
    mkdir -p "$INSTALL/$item"
    cp -R "$PAYLOAD/$item/." "$INSTALL/$item/"
  elif [ -f "$PAYLOAD/$item" ]; then
    cp "$PAYLOAD/$item" "$INSTALL/$item"
  fi
done

chmod +x "$INSTALL/start-turbosparx.sh" "$INSTALL/install.sh" 2>/dev/null || true
chmod +x "$INSTALL/launcher/unix/start.sh" "$INSTALL/launcher/unix/bootstrap.py" 2>/dev/null || true
exec /bin/bash "$INSTALL/start-turbosparx.sh" "$@"
"""


def build_macos_stage(root: Path, stage: Path, version: str) -> None:
    app = stage / "TurboSparx.app"
    contents = app / "Contents"
    macos = contents / "MacOS"
    resources = contents / "Resources"
    macos.mkdir(parents=True)
    resources.mkdir(parents=True)

    info = {
        "CFBundleDevelopmentRegion": "en",
        "CFBundleDisplayName": "TurboSparx",
        "CFBundleExecutable": "TurboSparx",
        "CFBundleIdentifier": "com.x3studios.turbosparx",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": "TurboSparx",
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": version,
        "LSApplicationCategoryType": "public.app-category.education",
        "LSMinimumSystemVersion": "11.0",
        "NSHighResolutionCapable": True,
    }
    (contents / "Info.plist").write_bytes(plistlib.dumps(info, fmt=plistlib.FMT_XML, sort_keys=False))
    (contents / "PkgInfo").write_text("APPL????", encoding="ascii")
    launcher = macos / "TurboSparx"
    launcher.write_text(macos_launcher_script(), encoding="utf-8")
    set_executable(launcher)

    payload = resources / "payload"
    build_payload(root, payload)
    readme = root / "packaging" / "macos" / "README-macOS.txt"
    shutil.copy2(readme, stage / "README-macOS.txt")
    shutil.copy2(readme, payload / "README-macOS.txt")


def build_folder_stage(root: Path, stage: Path, folder_name: str, readme_source: Path, readme_name: str) -> None:
    folder = stage / folder_name
    build_payload(root, folder)
    shutil.copy2(readme_source, folder / readme_name)


def write_zip(stage: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(stage.rglob("*")):
            rel = path.relative_to(stage).as_posix()
            is_dir = path.is_dir()
            info = zipfile.ZipInfo(rel + ("/" if is_dir else ""), date_time=FIXED_ZIP_DATE)
            info.create_system = 3  # Unix, so executable bits survive extraction.
            if is_dir:
                info.external_attr = ((stat.S_IFDIR | 0o755) << 16) | 0x10
                info.compress_type = zipfile.ZIP_STORED
                archive.writestr(info, b"")
            else:
                mode = stat.S_IFREG | (path.stat().st_mode & 0o777)
                info.external_attr = mode << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes())


def write_tar_gz(stage: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(output, "w:gz", format=tarfile.PAX_FORMAT) as archive:
        for path in sorted(stage.rglob("*")):
            rel = path.relative_to(stage).as_posix()
            info = archive.gettarinfo(str(path), arcname=rel)
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mtime = FIXED_MTIME
            if path.is_dir():
                info.mode = 0o755
                archive.addfile(info)
            else:
                if path.stat().st_mode & 0o111:
                    info.mode = 0o755
                else:
                    info.mode = 0o644
                with path.open("rb") as handle:
                    archive.addfile(info, handle)


def zip_modes(output: Path) -> dict[str, int]:
    modes = {}
    with zipfile.ZipFile(output) as archive:
        for info in archive.infolist():
            modes[info.filename.rstrip("/")] = (info.external_attr >> 16) & 0o777
    return modes


def verify_zip(output: Path, required: dict[str, bool]) -> None:
    modes = zip_modes(output)
    for name, executable in required.items():
        if name not in modes:
            raise SystemExit(f"{output.name}: missing {name}")
        if executable and not modes[name] & 0o111:
            raise SystemExit(f"{output.name}: {name} is not executable")


def verify_tar(output: Path, required: dict[str, bool]) -> None:
    modes = {}
    with tarfile.open(output, "r:gz") as archive:
        for member in archive.getmembers():
            modes[member.name.rstrip("/")] = member.mode
    for name, executable in required.items():
        if name not in modes:
            raise SystemExit(f"{output.name}: missing {name}")
        if executable and not modes[name] & 0o111:
            raise SystemExit(f"{output.name}: {name} is not executable")


def build_macos(root: Path, tag: str, version: str, output_dir: Path) -> Path:
    with tempfile.TemporaryDirectory(prefix="turbosparx-macos-") as temp:
        stage = Path(temp)
        build_macos_stage(root, stage, version)
        output = output_dir / f"TurboSparx-{tag}-03-macos.zip"
        write_zip(stage, output)
    payload = "TurboSparx.app/Contents/Resources/payload"
    verify_zip(output, {
        "TurboSparx.app/Contents/Info.plist": False,
        "TurboSparx.app/Contents/MacOS/TurboSparx": True,
        "TurboSparx.app/Contents/PkgInfo": False,
        f"{payload}/app/turbosparx_bot.py": False,
        f"{payload}/icons/provider-openai.svg": False,
        f"{payload}/start-turbosparx.sh": True,
        f"{payload}/launcher/unix/bootstrap.py": True,
        f"{payload}/launcher/unix/start.sh": True,
        "README-macOS.txt": False,
    })
    return output


def build_chromeos(root: Path, tag: str, output_dir: Path) -> Path:
    with tempfile.TemporaryDirectory(prefix="turbosparx-chromeos-") as temp:
        stage = Path(temp)
        build_folder_stage(
            root, stage, "TurboSparx",
            root / "packaging" / "chromeos" / "Install-on-ChromeOS.txt", "Install-on-ChromeOS.txt",
        )
        output = output_dir / f"TurboSparx-{tag}-04-chromeos.zip"
        write_zip(stage, output)
    verify_zip(output, {
        "TurboSparx/start-turbosparx.sh": True,
        "TurboSparx/install.sh": True,
        "TurboSparx/launcher/unix/bootstrap.py": True,
        "TurboSparx/launcher/unix/start.sh": True,
        "TurboSparx/app/turbosparx_bot.py": False,
        "TurboSparx/icons/provider-openai.svg": False,
        "TurboSparx/Install-on-ChromeOS.txt": False,
    })
    return output


def build_linux(root: Path, tag: str, output_dir: Path) -> Path:
    with tempfile.TemporaryDirectory(prefix="turbosparx-linux-") as temp:
        stage = Path(temp)
        build_folder_stage(
            root, stage, "TurboSparx",
            root / "packaging" / "linux" / "README-Linux.txt", "README-Linux.txt",
        )
        output = output_dir / f"TurboSparx-{tag}-05-linux.tar.gz"
        write_tar_gz(stage, output)
    verify_tar(output, {
        "TurboSparx/start-turbosparx.sh": True,
        "TurboSparx/install.sh": True,
        "TurboSparx/launcher/unix/bootstrap.py": True,
        "TurboSparx/launcher/unix/start.sh": True,
        "TurboSparx/app/turbosparx_bot.py": False,
        "TurboSparx/icons/provider-openai.svg": False,
        "TurboSparx/README-Linux.txt": False,
    })
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Release tag such as v1.7.1 (default: v + APP_VERSION)")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist", help="Folder for built packages")
    parser.add_argument(
        "--targets", nargs="+", choices=("macos", "chromeos", "linux"), default=["macos", "chromeos", "linux"],
        help="Packages to build",
    )
    args = parser.parse_args(argv)

    root = ROOT
    version = read_version(root)
    tag = (args.tag or f"v{version}").strip()
    if tag != f"v{version}":
        raise SystemExit(f"Tag {tag!r} does not match APP_VERSION v{version}.")
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    builders = {
        "macos": lambda: build_macos(root, tag, version, output_dir),
        "chromeos": lambda: build_chromeos(root, tag, output_dir),
        "linux": lambda: build_linux(root, tag, output_dir),
    }
    for target in args.targets:
        output = builders[target]()
        print(f"Built {output.name} ({output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
