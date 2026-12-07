"""Transcribe, time and rank every voice take (lane TR2-A): vo/qa.json and vo/picks.json.

  uv run --with faster-whisper --with librosa --with numpy python build/trailer2/src/vo_qa.py

Per take: what Whisper hears, the word match against the script (tags removed), the speech length after trimming
silence against the line's `fit`, the lead-in, and the peak. picks.json holds the best take per line: words right first,
then fits its slot, then the shorter. Lines it can't vouch for (match under 0.8, or too long for every take) are listed
at the end for a listen. The Mother's scream and Bolt's numbers are compared loosely (see LOOSE).
"""
import glob, json, os, re, sys
import numpy as np, librosa
from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lines import ROWS   # noqa: E402
D = os.path.join(HERE, '..', 'vo')
LINES = {r['id']: r for r in ROWS}
LOOSE = {'c06'}   # a scream: any loud sound of the right length will do


def words(t):
    t = re.sub(r'\[[^\]]+\]', ' ', t).lower().replace('-', ' ')
    return re.findall(r"[a-z0-9']+", t)


def match(want, got):
    """Share of the script's words heard, in order (longest common subsequence)."""
    a, b = words(want), words(got)
    if not a: return 1.0
    m = np.zeros((len(a) + 1, len(b) + 1), int)
    for i in range(len(a)):
        for j in range(len(b)):
            m[i + 1, j + 1] = m[i, j] + 1 if a[i] == b[j] else max(m[i, j + 1], m[i + 1, j])
    return m[-1, -1] / len(a)


model = WhisperModel('small.en', compute_type='int8')
qa = {}
for f in sorted(glob.glob(os.path.join(D, '*_[0-9].mp3'))):
    name = os.path.basename(f)[:-4]
    lid = name.rsplit('_', 1)[0]
    L = LINES.get(lid)
    if not L: continue
    y, sr = librosa.load(f, sr=16000)
    iv = librosa.effects.split(y, top_db=35)
    s0, s1 = (iv[0][0] / sr, iv[-1][1] / sr) if len(iv) else (0, 0)
    seg, _ = model.transcribe(y, word_timestamps=True, condition_on_previous_text=False)
    ws = [(w.word.strip(), round(float(w.start), 2), round(float(w.end), 2)) for s in seg for w in s.words]
    heard = ' '.join(w[0] for w in ws)
    score = 1.0 if lid in LOOSE and s1 - s0 > .4 else match(L['text'], heard)
    qa[name] = dict(line=lid, heard=heard, match=round(float(score), 2), speech=round(float(s1 - s0), 2), lead=round(float(s0), 2),
                    fits=bool(s1 - s0 <= L['fit']), peak_db=round(float(20 * np.log10(np.abs(y).max() + 1e-9)), 1), words=ws)
    print(f"{name:7} {s1 - s0:5.2f}s/{L['fit']:.1f} {'ok ' if s1 - s0 <= L['fit'] else 'LONG'} match {score:.2f} | {heard}")
json.dump(qa, open(os.path.join(D, 'qa.json'), 'w'), indent=1)

picks, doubt = {}, []
for lid in LINES:
    ts = [(k, v) for k, v in qa.items() if v['line'] == lid]
    if not ts:
        doubt.append(f'{lid}: no takes'); continue
    k, v = max(ts, key=lambda kv: (kv[1]['match'] >= .8, kv[1]['fits'], kv[1]['match'], -kv[1]['speech']))
    picks[lid] = dict(take=k, **{x: v[x] for x in ('match', 'speech', 'fits', 'heard')})
    if v['match'] < .8 or not v['fits']: doubt.append(f"{lid}: best {k} match {v['match']} speech {v['speech']}s fit {LINES[lid]['fit']}s | {v['heard']}")
json.dump(picks, open(os.path.join(D, 'picks.json'), 'w'), indent=1)
print(f'\npicked {len(picks)} of {len(LINES)} lines -> vo/picks.json')
if doubt: print('listen to these:\n  ' + '\n  '.join(doubt))
