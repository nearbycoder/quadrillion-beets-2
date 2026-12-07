#!/bin/bash
# capture-bg.sh APP: re-makes art/installer_bg.jpg, the macOS installer window's backdrop (macos/installer.py), in the
# "Radio Beetsburg" style (lane MK): Beetsburg at blue hour with its power back on, graded, the station bug and signal
# meter in the top corners. Films one 3840x2160 take with the Mac test app (macos/test-app.sh WORK makes it), then
# build/trailer2/src/mk.py composes it. MK_KEYS=dir reuses app-store/capture.sh's takes instead. About two minutes.
set -e
cd "$(dirname "$0")/.."
APP=${1:?usage: art/capture-bg.sh "WORK/app/Quadrillion Beets 2.app"}
K=${MK_KEYS:-}
if [ -z "$K" ]; then
  K=$(mktemp -d)
  awk '/^# K_plate/{p=1} p&&/^end$/{print; exit} p' build/trailer2/mk/shots/mk_town.txt > "$K/plate.txt"
  { printf 'new\nwait 1\nhud 0\nquality 3\nhour 20.6\nwait 2\ntr2 power on\n'; cat "$K/plate.txt"; } > "$K/list.txt"
  MK_APP=$APP build/trailer2/mk/film.sh "$K/list.txt" "$K"
fi
uv run -q --with numpy --with pillow python build/trailer2/src/mk.py "$K" installer
