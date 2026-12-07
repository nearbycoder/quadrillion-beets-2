#!/bin/bash
# capture-bg.sh APP: re-takes art/installer_bg.jpg, the sky and Volt Island at dusk behind the macOS installer
# window (macos/installer.py), from the Mac test app (macos/test-app.sh WORK makes it). No HUD. About a minute.
set -e
cd "$(dirname "$0")/.."
APP=${1:?usage: art/capture-bg.sh "WORK/app/Quadrillion Beets 2.app"}
T=$(mktemp -d)
cat > "$T/list.txt" <<SHOTS
new
wait 1
load $PWD/game/Assets/Scripts/Dev/LateSaves/busy_late.json
wait 2
quality 3
hour 18
go 300 10 90 -4
tr lit 1
hud 0
as quiet 1
wait 10
shot installer_bg
SHOTS
macos/run-shots.sh "$APP" "$T/list.txt" "$T/png" 300 || true
uv run -q --with pillow python - "$T/png/installer_bg.png" art/installer_bg.jpg <<'PY'
import sys
from PIL import Image
Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=90)
PY
rm -rf "$T"
