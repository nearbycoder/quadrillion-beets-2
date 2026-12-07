#!/bin/bash
# capture.sh APP: re-takes every App Store screenshot from the Mac test app (macos/test-app.sh WORK makes it) and
# rewrites screenshot-manifest.json. The views are in shots.py. About 4 minutes. BEETS_LOCK works as in run-shots.sh.
set -e
cd "$(dirname "$0")/.."
APP=${1:?usage: app-store/capture.sh "WORK/app/Quadrillion Beets 2.app"}
T=$(mktemp -d)
python3 app-store/shots.py > "$T/list.txt"
macos/run-shots.sh "$APP" "$T/list.txt" "$T/png" 900 || true
uv run -q --with pillow python app-store/convert.py "$T/png"
rm -rf "$T"
