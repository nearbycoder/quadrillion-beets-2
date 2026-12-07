#!/bin/bash
# film.sh LIST [draft|full] [timeout]: record a "Radio Beetsburg" shot list with a Mac test build (one game per call).
#   draft: 1280x720 60 fps, 4 sub-frames (pre-production); look: 1920x1080 (look-dev stills); full: 2560x1440 60 fps, 8 sub-frames (stage 2)
#   TR2_APP=".../Quadrillion Beets 2.app"  TR2_WORK=<scratch dir>; clips land in $TR2_WORK/<draft|full>/
# Build the app as every lane does: APFS clone, rsync --delete, BeetsBuild.All, BeetsBuild.Mac (~302 MB; ~230 = a step skipped).
APP=${TR2_APP:?set TR2_APP to the built app}; W=${TR2_WORK:?set TR2_WORK}; M=${2:-draft}
P=$(cd "$(dirname "$0")/../../.." && pwd); D=$W/$M; mkdir -p $D
LT=$W/list_$(basename $1 .txt)_$M.txt; sed "s#@REPO@#$P#g" $1 > $LT
L=$W/log_$(basename $1 .txt)_$M.log
case $M in draft) X="-size 1280 720";; look) X="-size 1920 1080";; *) X="";; esac
"$APP/Contents/MacOS/Quadrillion Beets 2" -batchmode -shots $LT -out $D $X -logFile $L & p=$!
( sleep ${3:-1800}; kill $p ) >/dev/null 2>&1 & w=$!
wait $p; pkill -P $w 2>/dev/null; kill $w 2>/dev/null
grep -E "^BEETS|Exception|NullRef|error" $L | grep -v "^BEETS stats\|memorysetup\|UnityMemory" | sort | uniq -c | sort -rn | head -${4:-40}
