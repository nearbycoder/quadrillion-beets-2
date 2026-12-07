#!/bin/bash
# run-shots.sh APP SHOTS OUT [timeout seconds] [extra game arguments...]
# Runs the Mac test app (macos/test-app.sh) in batch mode on an AutoTest shot list, writing pictures and clips to OUT.
# One game at a time: if BEETS_LOCK names a folder path, runs wait for each other on it. The game is stopped by its own
# PID when it overruns, never by name. Prints the harness's own log lines and any errors.
APP=${1:?app}; SH=${2:?shot list}; OUT=${3:?out dir}; T=${4:-1200}; shift 4 2>/dev/null
mkdir -p "$OUT"; SH=$(cd "$(dirname "$SH")" && pwd)/$(basename "$SH"); OUT=$(cd "$OUT" && pwd)
if [ -n "$BEETS_LOCK" ]; then until mkdir "$BEETS_LOCK" 2>/dev/null; do sleep 5; done; trap 'rmdir "$BEETS_LOCK"' EXIT; fi
LOG="$OUT/log_$(basename "$SH" .txt).txt"
"$APP/Contents/MacOS/$(basename "$APP" .app)" -batchmode -shots "$SH" -out "$OUT" -logFile "$LOG" "$@" >/dev/null 2>&1 & p=$!
( sleep "$T"; kill $p ) >/dev/null 2>&1 & w=$!
wait $p; s=$?; kill $w 2>/dev/null; pkill -P $w 2>/dev/null
grep -E "^BEETS|Exception|NullRef|error CS" "$LOG" | grep -v "^BEETS stats\|memorysetup\|UnityMemory" | sort | uniq -c | sort -rn | head -${LINES_SHOWN:-30}
exit $s
