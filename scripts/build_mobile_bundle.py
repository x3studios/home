#!/usr/bin/env python3
"""Bundle the complete standalone TurboSparx web UI for the mobile shells.

Usage:
    python scripts/build_mobile_bundle.py <output_dir>

The command writes a self-contained web bundle:

    <output_dir>/index.html
    <output_dir>/turbosparx-mobile-bridge.js
    <output_dir>/image.png
    <output_dir>/icons/*.svg

The launcher HTML is rebuilt with standalone placeholders, relative asset
URLs, the mobile bootstrap payload and the shared mobile bridge loaded before
any launcher script runs. Android copies this into assets/www and iOS copies
it into Payload/TurboSparx.app/www.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import sys
from pathlib import Path

BRIDGE_FILENAME = "turbosparx-mobile-bridge.js"
STANDALONE_TOKEN = "standalone-mobile"
AUTO_RESUME_QUEUE = "false"

_SCRIPT_TAG_RE = re.compile(r"<script\b(?![^>]*\bsrc\s*=)[^>]*>", re.IGNORECASE)
# Root-absolute asset URLs (quoted CSS url(...), JS string/template literals or
# unquoted attribute values) do not resolve from file:// app bundles. Only a
# leading "/" directly after a delimiter is rewritten, so external URLs such as
# https://host/icons/... are never touched.
_ROOT_ASSET_RE = re.compile(
    r"""(?P<prefix>^|[\s'"`(=])/(?P<asset>icons/|image\.png)"""
)
_ICON_REF_RE = re.compile(r"(?<![\w./-])icons/([A-Za-z0-9_.-]+\.svg)")


class BundleError(RuntimeError):
    """Raised when the standalone mobile bundle cannot be produced."""


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _eval_node(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise BundleError(f"Unsupported name in app metadata: {node.id}")
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(str(value.value))
            elif isinstance(value, ast.FormattedValue):
                if value.conversion not in (-1, None) or value.format_spec is not None:
                    raise BundleError("Unsupported f-string in app metadata")
                parts.append(str(_eval_node(value.value, env)))
            else:
                raise BundleError("Unsupported f-string part in app metadata")
        return "".join(parts)
    if isinstance(node, ast.Dict):
        result = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                raise BundleError("Unsupported dictionary unpacking in app metadata")
            result[_eval_node(key_node, env)] = _eval_node(value_node, env)
        return result
    if isinstance(node, (ast.List, ast.Tuple)):
        items = [_eval_node(item, env) for item in node.elts]
        return tuple(items) if isinstance(node, ast.Tuple) else items
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _eval_node(node.left, env) + _eval_node(node.right, env)
    raise BundleError(
        f"Unsupported expression in app metadata: {type(node).__name__}"
    )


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


def build_changelog_history(version, raw_notes):
    """Mirror turbosparx_bot.changelog_history() so the bundle stays static."""
    entries = []
    seen = set()
    for raw_version, notes in (raw_notes or {}).items():
        label = str(raw_version or "").strip()
        if not label or label in seen:
            continue
        seen.add(label)
        entries.append({
            "version": label,
            "title": f"What's new in TurboSparx v{label}",
            "notes": [str(note) for note in (notes or []) if str(note).strip()],
        })
    current = str(version or "").strip()
    if current and current not in seen:
        entries.append({
            "version": current,
            "title": f"What's new in TurboSparx v{current}",
            "notes": ["Bug fixes and improvements."],
        })
    entries.sort(key=lambda item: _changelog_version_key(item["version"]), reverse=True)
    return entries


def load_app_metadata(bot_path):
    """Read version constants and changelog notes with ast (no bot imports)."""
    bot_path = Path(bot_path)
    try:
        source = bot_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(bot_path))
    except (OSError, SyntaxError) as exc:
        raise BundleError(f"Could not read {bot_path}: {exc}") from exc

    wanted = {"APP_VERSION", "APP_NAME", "APP_BRAND", "CHANGELOG_NOTES"}
    env = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets = [t for t in node.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target] if isinstance(node.target, ast.Name) else []
        else:
            continue
        for target in targets:
            if target.id in wanted:
                env[target.id] = _eval_node(node.value, env)

    version = str(env.get("APP_VERSION") or "").strip()
    if not version:
        raise BundleError(f"APP_VERSION was not found in {bot_path}")
    brand = str(env.get("APP_BRAND") or "TurboSparx").strip() or "TurboSparx"
    app_name = str(env.get("APP_NAME") or f"{brand} v{version}").strip()
    raw_notes = env.get("CHANGELOG_NOTES") or {}
    if not isinstance(raw_notes, dict):
        raise BundleError("CHANGELOG_NOTES in turbosparx_bot.py is not a dictionary")
    return {
        "version": version,
        "app_name": app_name,
        "app_brand": brand,
        "changelog_history": build_changelog_history(version, raw_notes),
    }


def load_launcher_html(launcher_path):
    launcher_path = Path(launcher_path)
    try:
        source = launcher_path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(launcher_path))
    except (OSError, SyntaxError) as exc:
        raise BundleError(f"Could not read {launcher_path}: {exc}") from exc
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "LAUNCHER_HTML"
            for target in node.targets
        ):
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, SyntaxError) as exc:
                raise BundleError("LAUNCHER_HTML is not a literal string") from exc
            if not isinstance(value, str) or not value.strip():
                raise BundleError("LAUNCHER_HTML is empty")
            return value
    raise BundleError(f"LAUNCHER_HTML was not found in {launcher_path}")


def build_bootstrap_script(metadata):
    payload = {
        "version": metadata["version"],
        "app_name": metadata["app_name"],
        "app_brand": metadata["app_brand"],
        "changelog_history": metadata["changelog_history"],
        "auto_resume_queue": False,
    }
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    # Keep the inline script safe for older WebViews: no literal "</script>"
    # and no raw JS line separators inside string literals.
    encoded = (
        encoded.replace("<", "\\u003c")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )
    # Mark the page as the standalone mobile bundle so the launcher shows the
    # phone/tablet pairing panel instead of the PC pairing panel.
    return (
        f"<script>window.__TS_MOBILE_BOOTSTRAP__ = {encoded};"
        "window.__TS_MOBILE_STANDALONE__ = true;</script>"
    )


def build_index_html(launcher_html, metadata):
    html = launcher_html
    for placeholder, value in (
        ("__APP_TOKEN__", STANDALONE_TOKEN),
        ("__APP_VERSION__", metadata["version"]),
        ("__APP_NAME__", metadata["app_name"]),
        ("__APP_BRAND__", metadata["app_brand"]),
        ("__AUTO_RESUME_QUEUE__", AUTO_RESUME_QUEUE),
    ):
        html = html.replace(placeholder, value)

    # Local absolute asset URLs do not resolve from file:// app bundles; keep
    # them relative so icons and the brand image load next to index.html.
    html = _ROOT_ASSET_RE.sub(r"\g<prefix>\g<asset>", html)

    leftover_asset = _ROOT_ASSET_RE.search(html)
    if leftover_asset:
        raise BundleError(
            "Absolute asset URL was not rewritten: "
            f"{leftover_asset.group(0).strip()}"
        )
    for placeholder in (
        "__APP_TOKEN__",
        "__APP_VERSION__",
        "__APP_NAME__",
        "__APP_BRAND__",
        "__AUTO_RESUME_QUEUE__",
    ):
        if placeholder in html:
            raise BundleError(f"Launcher placeholder was not replaced: {placeholder}")

    bootstrap_script = build_bootstrap_script(metadata)
    bridge_tag = f'<script src="{BRIDGE_FILENAME}"></script>'
    injection = f"{bootstrap_script}\n{bridge_tag}\n"

    head_match = re.search(r"<head\b[^>]*>", html, re.IGNORECASE)
    if not head_match:
        raise BundleError("Launcher HTML is missing a <head> section")
    head_close = html.lower().find("</head>", head_match.end())
    if head_close == -1:
        raise BundleError("Launcher HTML is missing </head>")
    first_inline = _SCRIPT_TAG_RE.search(html, head_match.end(), head_close)
    insert_at = first_inline.start() if first_inline else head_close
    html = html[:insert_at] + injection + html[insert_at:]

    original_script_at = insert_at + len(injection)
    bootstrap_at = html.find("window.__TS_MOBILE_BOOTSTRAP__")
    bridge_at = html.find(bridge_tag)
    if not (0 <= bootstrap_at < bridge_at < original_script_at):
        raise BundleError(
            "Mobile bootstrap and bridge were not injected before the launcher scripts"
        )
    return html


def resolve_sources(root=None, bridge_path=None):
    base = Path(root).resolve() if root is not None else repo_root()
    bridge = (
        Path(bridge_path).resolve()
        if bridge_path is not None
        else base / "packaging" / "mobile" / BRIDGE_FILENAME
    )
    return {
        "root": base,
        "launcher": base / "TurboSparx" / "app" / "launcher_ui.py",
        "bot": base / "TurboSparx" / "app" / "turbosparx_bot.py",
        "bridge": bridge,
        "image": base / "TurboSparx" / "image.png",
        "icons": base / "TurboSparx" / "icons",
    }


def build_mobile_bundle(output_dir, *, root=None, bridge_path=None):
    sources = resolve_sources(root=root, bridge_path=bridge_path)
    output = Path(output_dir).resolve()

    if not sources["bridge"].is_file():
        raise BundleError(
            f"Mobile bridge not found: {sources['bridge']} "
            "(expected packaging/mobile/turbosparx-mobile-bridge.js; "
            "pass --bridge <path> to use a different file)"
        )
    if sources["bridge"].stat().st_size <= 0:
        raise BundleError(f"Mobile bridge is empty: {sources['bridge']}")
    if not sources["image"].is_file():
        raise BundleError(f"Brand image not found: {sources['image']}")
    if not sources["icons"].is_dir():
        raise BundleError(f"Icons directory not found: {sources['icons']}")
    icon_files = sorted(
        path for path in sources["icons"].glob("*.svg") if path.is_file()
    )
    if not icon_files:
        raise BundleError(f"No SVG icons found in: {sources['icons']}")

    launcher_html = load_launcher_html(sources["launcher"])
    metadata = load_app_metadata(sources["bot"])
    html = build_index_html(launcher_html, metadata)

    available_icons = {icon.name for icon in icon_files}
    referenced_icons = sorted(set(_ICON_REF_RE.findall(html)))
    missing_icons = [name for name in referenced_icons if name not in available_icons]
    if missing_icons:
        raise BundleError(
            "Launcher references missing icon files: " + ", ".join(missing_icons)
        )

    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_bytes(html.encode("utf-8"))
    shutil.copyfile(sources["bridge"], output / BRIDGE_FILENAME)
    shutil.copyfile(sources["image"], output / "image.png")
    output_icons = output / "icons"
    if output_icons.exists():
        shutil.rmtree(output_icons)
    output_icons.mkdir(parents=True, exist_ok=True)
    for icon in icon_files:
        shutil.copyfile(icon, output_icons / icon.name)

    relative_files = ["index.html", BRIDGE_FILENAME, "image.png"]
    relative_files.extend(f"icons/{icon.name}" for icon in icon_files)
    for relative in relative_files:
        target = output / relative
        if not target.is_file() or target.stat().st_size <= 0:
            raise BundleError(f"Bundle output is missing or empty: {target}")

    print(
        f"Bundled standalone mobile app (version {metadata['version']}): "
        f"{len(relative_files)} files"
    )
    return {
        "output_dir": str(output),
        "version": metadata["version"],
        "app_name": metadata["app_name"],
        "files": relative_files,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Bundle the standalone TurboSparx web UI for Android and iOS."
    )
    parser.add_argument(
        "output_dir",
        help="Directory to write index.html, the mobile bridge, image.png and icons/ into",
    )
    parser.add_argument(
        "--bridge",
        default=None,
        help="Optional override path for turbosparx-mobile-bridge.js",
    )
    args = parser.parse_args(argv)
    try:
        build_mobile_bundle(args.output_dir, bridge_path=args.bridge)
    except BundleError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
