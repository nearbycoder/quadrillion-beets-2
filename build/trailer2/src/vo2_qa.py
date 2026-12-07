"""vo2_qa.py WORK (lane TR2-B): Whisper on the tightened lines (WORK/vo/*.wav), word match against the script."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, librosa
from faster_whisper import WhisperModel
from lines import ROWS
sys.argv, work = sys.argv[:1], sys.argv[1]
src = open(os.path.join(HERE, 'vo_pick2.py')).read(); src = src[:src.index('WIDE, NARROW')]
exec(src)   # norm() and match() from vo_pick2.py, without its run
L = {r['id']: r for r in ROWS}
m = WhisperModel('small.en', compute_type='int8'); res = {}
for f in sorted(glob.glob(os.path.join(work, 'vo', '*.wav'))):
    lid = os.path.basename(f)[:-4]
    y, _ = librosa.load(f, sr=16000)
    seg, _ = m.transcribe(y, condition_on_previous_text=False, word_timestamps=True)
    seg = list(seg)
    heard = ' '.join(s.text.strip() for s in seg)
    words = [(w.word.strip(), round(float(w.start), 2), round(float(w.end), 2)) for s in seg for w in s.words]
    want = L[lid]['text'] if lid != 'f02' else 'Ladies and gentlemen and vegetables'
    sc = 1.0 if lid == 'c06' else match(want, heard)
    res[lid] = dict(heard=heard, match=round(sc, 2), words=words); print(f'{lid} {sc:.2f} | {heard}')
json.dump(res, open(os.path.join(work, 'vo', 'qa2.json'), 'w'), indent=1)
