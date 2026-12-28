#!/usr/bin/env bash
# Top-level launcher for Linux, ChromeOS and the macOS app payload.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec /bin/bash "$ROOT/launcher/unix/start.sh" "$@"
