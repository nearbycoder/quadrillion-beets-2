#!/bin/bash
# test-app.sh WORK: builds the Mac player the capture scripts use (app-store/capture.sh, art/site/capture.sh,
# guide/shots.sh) into WORK/app, from a scratch APFS clone of game/ in WORK/clone, never from game/ itself.
#   WORK/clone/game is made with cp -c the first time (give it a warm Library by cloning one there first).
#   Every build syncs the repo with rsync --delete, then runs BeetsBuild.All (world data), then BeetsBuild.Mac.
#   --dev as the second argument only copies game/Assets/Scripts/Dev in and rebuilds the player (world data kept).
set -e
W=${1:-${BEETS_WORK:?usage: macos/test-app.sh WORK}}; P=$(cd "$(dirname "$0")/.." && pwd); C=$W/clone/game
U=${UNITY:-/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity}
APP="$W/app/Quadrillion Beets 2.app"
mkdir -p "$W/app"
[ -d "$C" ] || { mkdir -p "$W/clone"; cp -cR "$P/game" "$C"; }
rm -rf "$C/Temp" "$C"/Library/*.lock "$C"/Library/*-lock
if [ "$2" = --dev ]; then
  rsync -a "$P/game/Assets/Scripts/Dev/" "$C/Assets/Scripts/Dev/"
else
  for d in Assets ProjectSettings Packages; do rsync -a --delete "$P/game/$d/" "$C/$d/"; done
  "$U" -batchmode -nographics -quit -projectPath "$C" -executeMethod Beets.EditorTools.BeetsBuild.All -logFile "$W/buildall.log" || { echo "BuildAll failed, see $W/buildall.log"; exit 1; }
fi
rm -rf "$APP"
BEETS_OUT="$W/app" "$U" -batchmode -nographics -quit -projectPath "$C" -executeMethod Beets.EditorTools.BeetsBuild.Mac -logFile "$W/buildmac.log" || true
grep -E "error CS|BEETS build" "$W/buildmac.log" | head
[ -x "$APP/Contents/MacOS/Quadrillion Beets 2" ] || { echo "no app, see $W/buildmac.log"; exit 1; }
mb=$(du -sm "$APP" | cut -f1); echo "app: $APP ($mb MB)"
[ "$mb" -gt 270 ] || echo "WARNING: under 270 MB, so BeetsBuild.All probably did not regenerate the world data"
