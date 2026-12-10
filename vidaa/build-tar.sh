#!/usr/bin/env bash
# Usage: ./build-tar.sh [OUT_DIR]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="${1:-$HERE/out}"
python3 "$HERE/build-tar.py" "$OUT"
