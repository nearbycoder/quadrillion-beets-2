#!/bin/bash
# Captures the website's footage and stills from a Mac build of the game, and encodes them into site/media.
#
#   WEB_WORK=/scratch/folder site/tools/capture.sh            # build, film, encode (everything)
#   WEB_WORK=/scratch/folder site/tools/capture.sh build      # only the Mac build (an APFS clone of game/ in $WEB_WORK)
#   WEB_WORK=/scratch/folder site/tools/capture.sh film [list] # only filming: every list in site/tools/shots, or one
#   WEB_WORK=/scratch/folder site/tools/capture.sh encode     # only encoding the clips already filmed
#   DRAFT=1 ... film                                           # quick 640x360 takes in $WEB_WORK/drafts, for framing
#
# Optional: WARM_LIBRARY=/path/to/game/Library gives the first build a warm Unity Library (otherwise game/Library).
# Needs Unity 6000.3.29f1, ffmpeg (with libx264, libsvtav1) and cwebp. Runs one game at a time, never touches game/.
# What each clip and still becomes is in encode.sh; the camera work is in shots/*.txt (Dev/Film.cs "film" blocks).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
W=${WEB_WORK:-$repo/build/site}; C=$W/clone/game; app="$W/app/Quadrillion Beets 2.app"
U=/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity
mkdir -p "$W"

build() {
  if [[ ! -d $C/Library ]]; then
    mkdir -p "$C"
    cp -cR "${WARM_LIBRARY:-$repo/game/Library}" "$C/Library"
  fi
  # the clone always matches the repo, then the world data is regenerated (a ~230 MB app means that step was skipped)
  for d in Assets ProjectSettings Packages; do rsync -a --delete "$repo/game/$d/" "$C/$d/"; done
  rm -rf "$C/Temp" "$C"/Library/*.lock "$C"/Library/*-lock
  "$U" -batchmode -nographics -quit -projectPath "$C" -executeMethod Beets.EditorTools.BeetsBuild.All -logFile "$W/buildall.log" \
    || { echo "BeetsBuild.All failed, see $W/buildall.log"; exit 1; }
  rm -rf "$app"
  BEETS_OUT=$W/app "$U" -batchmode -nographics -quit -projectPath "$C" -executeMethod Beets.EditorTools.BeetsBuild.Mac -logFile "$W/buildmac.log" \
    || { echo "BeetsBuild.Mac failed, see $W/buildmac.log"; exit 1; }
  grep -E "error CS" "$W/buildmac.log" | head || true
  du -sh "$app"
}

film() {
  [[ -x "$app/Contents/MacOS/Quadrillion Beets 2" ]] || { echo "no build in $W/app: run '$0 build' first"; exit 1; }
  local out=$W/clips; [[ -n ${DRAFT:-} ]] && out=$W/drafts   # DRAFT=1: quick 640x360 takes to check the framing
  mkdir -p "$out"
  local lists=("$@"); [[ ${#lists[@]} -gt 0 ]] || lists=("$here"/shots/*.txt)
  for l in "${lists[@]}"; do
    [[ -f $l ]] || l=$here/shots/$l.txt
    local n; n=$(basename "$l" .txt); local lt=$W/list_$n.txt log=$W/film_$n.log
    sed "s#@REPO@#$repo#g" "$l" > "$lt"   # late-game saves are named @REPO@/game/...
    echo "filming $n"
    "$app/Contents/MacOS/Quadrillion Beets 2" -batchmode -shots "$lt" -out "$out" -fps "${FILM_FPS:-30}" ${DRAFT:+-draft} -logFile "$log" >/dev/null 2>&1 & local p=$!
    ( sleep "${FILM_TIMEOUT:-1500}"; kill $p ) >/dev/null 2>&1 & local w=$!
    wait $p || true
    kill $w 2>/dev/null || true; wait $w 2>/dev/null || true
    grep -E "Exception|NullRef|error CS" "$log" | sort -u | head -20 || true
  done
}

case "${1:-all}" in
  build) build ;;
  film) shift; film "$@" ;;
  encode) WEB_WORK=$W "$here/encode.sh" ;;
  all) build; film; WEB_WORK=$W "$here/encode.sh" ;;
  *) sed -n 2,12p "$0"; exit 1 ;;
esac
