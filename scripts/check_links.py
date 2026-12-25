#!/usr/bin/env python3
"""Check landing-page integrity and links in ``index.html`` and ``README.md``.

Standard library only, so it runs before any ``pip install`` in CI. By default
the check is offline: it validates markup requirements, that local relative
links exist, and that every external URL is on the project allowlist. Pass
``--online`` to also request each external URL over the network.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DOWNLOAD_URL = "https://github.com/x3studios/home/releases/latest"
BMC_URL = "https://www.buymeacoffee.com/yourname"
BMC_COMMENT = "<!-- Replace href with your live Buy Me a Coffee URL -->"
BMC_SVG_PATH = "M9.197 0L7.578 3.735"
DISCORD_URL = "https://discord.gg/zY4wkTTwsG"
DISCORD_SVG_PATH = "M20.317 4.3698"

# External URLs the repository is allowed to publish. Keep this list tight so a
# typo or a stale/third-party link fails CI instead of shipping.
ALLOWED_URL_PREFIXES = (
    "https://github.com/x3studios/home",
    "https://x3studios.github.io/home",
    "https://www.buymeacoffee.com/yourname",
    "https://discord.gg/zY4wkTTwsG",
    "https://img.shields.io/badge/",
    "https://www.python.org/",
    "https://playwright.dev/",
    "https://docs.pytest.org/",
    "https://docs.astral.sh/ruff/",
)

REQUIRED_OG_PROPERTIES = ("og:type", "og:site_name", "og:title", "og:description", "og:url")
REQUIRED_TWITTER_NAMES = ("twitter:card", "twitter:title", "twitter:description")

ATTR_RE = re.compile(r'\b(href|src)\s*=\s*"([^"]*)"')
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
AUTOLINK_RE = re.compile(r"<((?:https?://)[^>\s]+)>")
CODE_FENCE_RE = re.compile(r"^[ \t]*(`{3,}|~{3,}).*?^[ \t]*\1[ \t]*$", re.M | re.S)


def _strip_code_fences(text: str) -> str:
    return CODE_FENCE_RE.sub("", text)


def _is_external(value: str) -> bool:
    return value.startswith(("http://", "https://"))


def _check_target(target: str, source: str, root: Path, errors: list[str]) -> str | None:
    """Validate one href/src/link target; return it if it is an external URL."""
    value = target.strip()
    if not value or value.startswith(("#", "data:", "mailto:", "tel:", "javascript:")):
        return None
    if _is_external(value):
        if not value.startswith(ALLOWED_URL_PREFIXES):
            errors.append(f"{source}: external URL is not on the allowlist: {value}")
        return value
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", value):
        errors.append(f"{source}: unsupported link scheme: {value}")
        return None

    path_part = urllib.parse.unquote(value.split("#", 1)[0].split("?", 1)[0])
    if not path_part:
        return None
    candidate = (root / path_part).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        errors.append(f"{source}: local link escapes the repository: {value}")
        return None
    if not candidate.exists():
        errors.append(f"{source}: local link target does not exist: {value}")
    return None


def check_index(root: Path, errors: list[str]) -> list[str]:
    path = root / "index.html"
    source = "index.html"
    if not path.is_file():
        errors.append("index.html is missing")
        return []

    html = path.read_text(encoding="utf-8")

    description = re.search(r'<meta\s+name="description"\s+content="([^"]+)"', html)
    if not description or len(description.group(1).strip()) < 20:
        errors.append(f"{source}: missing or too-short meta description")

    for prop in REQUIRED_OG_PROPERTIES:
        if not re.search(rf'<meta\s+property="{re.escape(prop)}"\s+content="[^"]+"', html):
            errors.append(f"{source}: missing Open Graph tag {prop}")
    for name in REQUIRED_TWITTER_NAMES:
        if not re.search(rf'<meta\s+name="{re.escape(name)}"\s+content="[^"]+"', html):
            errors.append(f"{source}: missing Twitter card tag {name}")

    if not re.search(r'<link[^>]*rel="icon"[^>]*href="data:image/svg\+xml,', html):
        errors.append(f"{source}: missing inline SVG favicon link")

    dl_button = re.search(r'<button\b[^>]*\bid="dl-btn"[^>]*>', html)
    if not dl_button:
        errors.append(f"{source}: download button #dl-btn is missing")
    if f'const DOWNLOAD_URL = "{DOWNLOAD_URL}"' not in html:
        errors.append(f"{source}: script constant DOWNLOAD_URL is missing or wrong")

    # Buy Me a Coffee placeholder block must stay untouched for the owner to fill in.
    if BMC_COMMENT not in html:
        errors.append(f"{source}: Buy Me a Coffee placeholder comment is missing")
    if f'href="{BMC_URL}"' not in html:
        errors.append(f"{source}: Buy Me a Coffee placeholder href is missing")
    if BMC_SVG_PATH not in html:
        errors.append(f"{source}: Buy Me a Coffee SVG path is missing")

    # Discord invite button in the header: fixed invite, brand icon and label.
    if html.count('id="discord-btn"') != 1:
        errors.append(f"{source}: Discord button #discord-btn must appear exactly once")
    else:
        discord_match = re.search(r'<a\b[^>]*\bid="discord-btn"[^>]*>(.*?)</a>', html, re.S)
        if not discord_match:
            errors.append(f"{source}: #discord-btn must be a link")
        else:
            discord_tag = discord_match.group(0)[:discord_match.group(0).index(">") + 1]
            discord_body = discord_match.group(1)
            if f'href="{DISCORD_URL}"' not in discord_tag:
                errors.append(f"{source}: #discord-btn must link to {DISCORD_URL}")
            if 'target="_blank"' not in discord_tag or 'rel="noopener noreferrer"' not in discord_tag:
                errors.append(f"{source}: #discord-btn must open safely in a new tab")
            if "Join Discord" not in discord_body:
                errors.append(f"{source}: #discord-btn must be labelled Join Discord")
            if DISCORD_SVG_PATH not in discord_body:
                errors.append(f"{source}: #discord-btn must include the Discord icon")

    # Countdown: the updating grid itself must not be a live region (it would
    # announce every second); only the separate unlock status is announced.
    grid_tag = re.search(r'<div\b[^>]*\bclass="countdown-grid"[^>]*>', html)
    if not grid_tag:
        errors.append(f"{source}: countdown grid is missing")
    elif "aria-live" in grid_tag.group(0):
        errors.append(f"{source}: countdown grid must not carry aria-live")
    live_tag = re.search(r"<[^>]*\bid=\"countdown-live\"[^>]*>", html)
    if not live_tag or 'aria-live="polite"' not in live_tag.group(0) or 'role="status"' not in live_tag.group(0):
        errors.append(f"{source}: #countdown-live must be role=status with aria-live=polite")

    external: list[str] = []
    for match in ATTR_RE.finditer(html):
        url = _check_target(match.group(2), source, root, errors)
        if url:
            external.append(url)
    return external


def check_readme(root: Path, errors: list[str]) -> list[str]:
    path = root / "README.md"
    source = "README.md"
    if not path.is_file():
        errors.append("README.md is missing")
        return []

    text = _strip_code_fences(path.read_text(encoding="utf-8"))
    targets = [m.group(1) for m in MARKDOWN_LINK_RE.finditer(text)]
    targets += [m.group(1) for m in AUTOLINK_RE.finditer(text)]
    targets += [m.group(2) for m in ATTR_RE.finditer(text)]

    external: list[str] = []
    for target in targets:
        url = _check_target(target, source, root, errors)
        if url:
            external.append(url)

    if "icon.svg" in text:
        errors.append(f"{source}: references icon.svg, which does not exist in this repository")
    return external


def check_online(urls: list[str], errors: list[str], timeout: float = 15.0) -> None:
    seen: set[str] = set()
    for url in urls:
        if url in seen or url == BMC_URL:
            # The Buy Me a Coffee URL is an intentional placeholder until the
            # owner replaces it, so it cannot be checked online.
            continue
        seen.add(url)
        request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "TurboSparx-link-check"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status >= 400:
                    errors.append(f"online: {url} returned HTTP {response.status}")
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 405, 501):
                retry = urllib.request.Request(url, headers={"User-Agent": "TurboSparx-link-check"})
                try:
                    with urllib.request.urlopen(retry, timeout=timeout) as response:
                        if response.status >= 400:
                            errors.append(f"online: {url} returned HTTP {response.status}")
                except Exception as retry_exc:  # noqa: BLE001 - report any network failure
                    errors.append(f"online: {url} failed: {retry_exc}")
            else:
                errors.append(f"online: {url} returned HTTP {exc.code}")
        except Exception as exc:  # noqa: BLE001 - report any network failure
            errors.append(f"online: {url} failed: {exc}")


def check_repository(root: Path | None = None, online: bool = False) -> list[str]:
    """Return a list of problems; an empty list means the repository is clean."""
    base = Path(root) if root is not None else ROOT
    errors: list[str] = []
    external: list[str] = []
    external += check_index(base, errors)
    external += check_readme(base, errors)
    if online:
        check_online(external, errors)
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: parent of scripts/)")
    parser.add_argument("--online", action="store_true", help="also request every external URL")
    args = parser.parse_args(argv)

    errors = check_repository(args.root, online=args.online)
    if errors:
        print("Link/static check FAILED:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    suffix = " (including online URLs)" if args.online else " (offline)"
    print(f"Link/static check passed{suffix}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
