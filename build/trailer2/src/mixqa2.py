"""mixqa2.py MIX.wav|TRAILER.mp4 [OUT.json] (lane TR2-B): Whisper on the finished mix, the way a viewer hears it (score, sound
design and all). Each kept line is cut out of the mix at its slot in tl2 (from its start to the next line) and transcribed
alone, then matched against the script with vo_pick2's norm()/match(); the whole mix is transcribed once as well.
  uv run --with faster-whisper --with librosa --with numpy --with scipy python build/trailer2/src/mixqa2.py work/mix.wav"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, librosa
from faster_whisper import WhisperModel
import tl2
from lines import ROWS
path = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(tl2.WORK, 'mixqa2.json')
sys.argv = sys.argv[:1]
src = open(os.path.join(HERE, 'vo_pick2.py')).read(); src = src[:src.index('WIDE, NARROW')]
exec(src)   # norm() and match()
L = {r['id']: r for r in ROWS}
y, _ = librosa.load(path, sr=16000, mono=True)
m = WhisperModel('small.en', compute_type='int8')
ids = [l for l in tl2.LINE_AT if l in tl2.VO]
res = {}
for n, lid in enumerate(ids):
    a = tl2.LINE_AT[lid] - .1
    b = min(tl2.line_end(lid) + .3, tl2.LINE_AT[ids[n + 1]] if n + 1 < len(ids) else tl2.END)
    seg, _ = m.transcribe(y[int(a * 16000):int(b * 16000)], condition_on_previous_text=False, language='en')
    heard = ' '.join(s.text.strip() for s in seg)
    want = L[lid]['text'] if lid != 'f02' else 'Ladies and gentlemen and vegetables'
    if lid == 'c06': sc = 1.0 if heard.strip() else 0.0           # a scream: anything heard counts
    else: sc = match(want, heard)
    res[lid] = dict(t=round(a + .1, 2), heard=heard, match=round(sc, 2))
    print(f'{lid} {a + .1:6.2f} {sc:.2f} | {heard}')
seg, _ = m.transcribe(y, condition_on_previous_text=False, language='en')
whole = ' '.join(s.text.strip() for s in seg)
print('\nwhole mix:', whole)
sc = [v['match'] for v in res.values()]
print(f'\nlines {len(sc)}  mean match {np.mean(sc):.3f}  min {min(sc):.2f}  below .8: {[k for k, v in res.items() if v["match"] < .8]}')
json.dump(dict(lines=res, whole=whole), open(outp, 'w'), indent=1)
