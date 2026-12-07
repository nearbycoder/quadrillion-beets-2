#!/bin/bash
# Lane MK: films the marketing key-art lists (mk_town.txt, mk_late.txt) with a Mac test build, one game per call.
#   MK_APP=".../Quadrillion Beets 2.app" build/trailer2/mk/film.sh LIST OUT [W H] [timeout]
# Default 3840x2160 (4 sub-frames, the stills are static). Clips land in OUT as <name>.mp4; mk.py pulls frames from them.
APP=${MK_APP:?set MK_APP to the built app}; L=${1:?list}; O=${2:?out}; SW=${3:-3840}; SH=${4:-2160}
P=$(cd "$(dirname "$0")/../../.." && pwd); mkdir -p "$O"; O=$(cd "$O" && pwd)
LT=$O/list_$(basename "$L"); sed "s#@REPO@#$P#g" "$L" > "$LT"; LOG=$O/log_$(basename "$L" .txt).log
"$APP/Contents/MacOS/Quadrillion Beets 2" -batchmode -shots "$LT" -out "$O" -fps 30 -size $SW $SH -logFile "$LOG" >/dev/null 2>&1 & p=$!
( sleep ${5:-2400}; kill $p ) >/dev/null 2>&1 & w=$!
wait $p; pkill -P $w 2>/dev/null; kill $w 2>/dev/null
grep -E "^BEETS filmed|Exception|NullRef" "$LOG" | sort | uniq -c | sort -rn | head -60
