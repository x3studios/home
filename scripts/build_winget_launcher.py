#!/usr/bin/env python3
"""Build the single-file Windows portable launcher used by the winget package.

The launcher embeds the release ZIP byte for byte and extracts it to
%LOCALAPPDATA%\\TurboSparx on first launch. Winget installs the .exe as a
portable package, so the manifest never points at a script file.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "packaging" / "winget" / "launcher"
GO_MOD = "module turbosparx-launcher\n\ngo 1.23\n"


def build_launcher(zip_path: Path, version: str, output_path: Path) -> None:
    if not zip_path.is_file():
        raise SystemExit(f"Release ZIP not found: {zip_path}")
    if not re.fullmatch(r"\d+(?:\.\d+){1,3}", version):
        raise SystemExit(f"Invalid release version: {version!r}")
    go = shutil.which("go")
    if not go:
        raise SystemExit("Go toolchain not found on PATH.")
    sources = sorted(SOURCE_DIR.glob("*.go"))
    if not sources:
        raise SystemExit(f"Launcher source not found in {SOURCE_DIR}")

    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="turbosparx-launcher-") as temp_dir:
        work = Path(temp_dir)
        for source in sources:
            shutil.copy2(source, work / source.name)
        shutil.copy2(zip_path, work / "payload.zip")
        (work / "go.mod").write_text(GO_MOD, encoding="ascii")
        env = os.environ.copy()
        env.update({"GOOS": "windows", "GOARCH": "amd64", "CGO_ENABLED": "0"})
        ldflags = f"-s -w -H=windowsgui -X main.launcherVersion={version}"
        command = [
            go,
            "build",
            "-trimpath",
            "-buildvcs=false",
            "-ldflags",
            ldflags,
            "-o",
            str(output_path),
            ".",
        ]
        result = subprocess.run(command, cwd=work, env=env)
        if result.returncode != 0:
            raise SystemExit(result.returncode)
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise SystemExit(f"Launcher output was not created: {output_path}")
    print(f"Built winget portable launcher: {output_path} ({output_path.stat().st_size} bytes)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", required=True, type=Path, help="Release ZIP to embed")
    parser.add_argument("--version", required=True, help="Application version")
    parser.add_argument("--output", required=True, type=Path, help="Output .exe path")
    args = parser.parse_args()
    build_launcher(args.zip, args.version, args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
