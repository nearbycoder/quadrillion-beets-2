#!/bin/bash
# capture.sh APP: re-makes every App Store screenshot in the "Radio Beetsburg" style (lane MK) and rewrites
# screenshot-manifest.json. It films the key-art takes (build/trailer2/mk/shots/mk_town.txt and mk_late.txt, 3840x2160,
# two games at once, about 15 minutes) with the Mac test app (macos/test-app.sh WORK makes it), then composes the
# shots with build/trailer2/src/mk.py (views and copy in mk.py's store(); devices and sizes in shots.py).
# MK_KEYS=dir reuses takes already filmed there (the same takes make the site stills, card, poster and installer art).
set -e
cd "$(dirname "$0")/.."
APP=${1:?usage: app-store/capture.sh "WORK/app/Quadrillion Beets 2.app"}
K=${MK_KEYS:-}
if [ -z "$K" ]; then
  K=$(mktemp -d)
  MK_APP=$APP build/trailer2/mk/film.sh build/trailer2/mk/shots/mk_town.txt "$K" & a=$!
  MK_APP=$APP build/trailer2/mk/film.sh build/trailer2/mk/shots/mk_late.txt "$K"
  wait $a
fi
uv run -q --with numpy --with pillow python build/trailer2/src/mk.py "$K" appstore
echo "takes kept in $K (MK_KEYS=$K for the site, card, poster and installer art)"
