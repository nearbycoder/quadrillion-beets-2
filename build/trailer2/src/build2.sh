#!/bin/bash
# build2.sh (lane TR2-B): the Mac test build for filming "Radio Beetsburg", in an APFS clone of its own.
#   TR2_WORK=<scratch dir> build2.sh        -> $TR2_WORK/app/Quadrillion Beets 2.app (~302 MB)
# Every build: rsync --delete of the repo into the clone, then BeetsBuild.All (world data), then BeetsBuild.Mac.
# First run: the clone's Library is an APFS copy (cp -c) of a warm Library given as $TR2_LIBRARY (read only).
S=${TR2_WORK:?set TR2_WORK}; P=$(cd "$(dirname "$0")/../../.." && pwd); R=$S/clone; C=$R/game
U=/Applications/Unity/Hub/Editor/6000.3.29f1/Unity.app/Contents/MacOS/Unity
mkdir -p $C $R/build
if [ ! -d $C/Library ] && [ -n "$TR2_LIBRARY" ]; then cp -cR "$TR2_LIBRARY" $C/Library; fi
for d in Assets ProjectSettings Packages; do rsync -a --delete $P/game/$d/ $C/$d/; done
for d in design blender; do rsync -a --delete $P/$d/ $R/$d/; done
cp $P/build/voice-ids.json $R/build/ 2>/dev/null
rm -rf $C/Temp $C/Library/*.lock $C/Library/*-lock
$U -batchmode -nographics -quit -projectPath $C -executeMethod Beets.EditorTools.BeetsBuild.All -logFile $S/buildall.log; echo "all exit $?"
rm -rf "$S/app/Quadrillion Beets 2.app"
BEETS_OUT=$S/app $U -batchmode -nographics -quit -projectPath $C -executeMethod Beets.EditorTools.BeetsBuild.Mac -logFile $S/buildmac.log; echo "mac exit $?"
grep -E "error CS|BEETS build" $S/buildmac.log | head
du -sh "$S/app/Quadrillion Beets 2.app"
python3 -c "import json;m=json.load(open('$C/Assets/Resources/World/meta.json'));print('meta', len(m['fields']), 'fields', sum(f['count'] for f in m['fields']), 'beets')"
