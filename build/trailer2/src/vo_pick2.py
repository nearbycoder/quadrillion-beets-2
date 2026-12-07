"""vo_pick2.py (lane TR2-B): pick one take per line from vo/qa.json (vo_qa.py's Whisper pass), with a fairer word match
and the take's real speaking length once its internal pauses are tightened (the edit does that, see mix2.py).

  uv run --with librosa --with numpy python build/trailer2/src/vo_pick2.py      -> vo/picks2.json, and a table

Fairer match: Whisper writes numbers as digits ("20 tools", "128") and hears "beets" as "beats" (the same sound); both
are normalised before the words are compared. Length: from the first word to the last, with every gap between words
capped at GAP (a [short pause] or [beat] in the script keeps up to BEAT). Delivery: the F0 range (pyin, semitones,
10th-90th percentile) and loudness spread stand in for an ear: tags like [excited], [shouting], [screams] want a wide
range, [deadpan], [flatly], [whispers] a narrow one; Bolt is always read as deadpan.
"""
import json, os, re, sys
import numpy as np, librosa
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lines import ROWS
D = os.path.join(HERE, '..', 'vo')
GAP, BEAT = .16, .34
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()
def say(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' and ' + say(n % 100))
    return say(n // 1000) + ' thousand' + ('' if n % 1000 == 0 else (' and ' if n % 1000 < 100 else ' ') + say(n % 1000))
def norm(t):
    t = re.sub(r'\[[^\]]+\]', ' ', t).lower()
    t = re.sub(r'(\d),(\d)', r'\1\2', t)
    t = re.sub(r'\d+', lambda m: ' ' + say(m.group()) + ' ', t)
    t = t.replace('%', ' percent').replace('-', ' ').replace('beats', 'beets').replace('beat ', 'beet ').replace('thunderstones', 'thunder stones')
    t = t.replace('beet a loo', 'beetaloo').replace('beetaloo', 'beetaloo')
    w = re.findall(r"[a-z']+", t)
    return [x for x in w if x not in ('and', 'a', 'the', 'ha', 'hehe', 'ahhh', 'aaaaaaaaaaah')] or w
def match(a, b):
    a, b = norm(a), norm(b)
    if not a: return 1.0
    m = np.zeros((len(a) + 1, len(b) + 1), int)
    for i in range(len(a)):
        for j in range(len(b)):
            m[i + 1, j + 1] = m[i, j] + 1 if a[i] == b[j] else max(m[i, j + 1], m[i + 1, j])
    return m[-1, -1] / len(a)
WIDE, NARROW = ('excited', 'shouting', 'screams', 'indignant', 'cackles', 'laughs', 'incredulous', 'proudly'), ('deadpan', 'flatly', 'whispers', 'dry')
qa = json.load(open(os.path.join(D, 'qa.json')))
picks, table = {}, []
for r in ROWS:
    tags = re.findall(r'\[([^\]]+)\]', r['text'])
    pauses = sum(1 for t in tags if t in ('short pause', 'beat')) + r['text'].count('...')
    want = 'wide' if any(t in WIDE for t in tags) else 'narrow' if any(t in NARROW for t in tags) or r['who'] == 'bolt' else 'any'
    rows = []
    for k, v in sorted(qa.items()):
        if v['line'] != r['id']: continue
        ws = v['words']
        if not ws: continue
        gaps = sorted([b[1] - a[2] for a, b in zip(ws, ws[1:])], reverse=True)
        keep = sum(min(g, BEAT) for g in gaps[:pauses]) + sum(min(g, GAP) for g in gaps[pauses:])
        tight = sum(w[2] - w[1] for w in ws) + keep
        y, sr = librosa.load(os.path.join(D, k + '.mp3'), sr=16000)
        f0, vf, _ = librosa.pyin(y, fmin=60, fmax=700, sr=sr, frame_length=1024)
        f0 = f0[vf & ~np.isnan(f0)]
        rng = float(np.subtract(*np.percentile(12 * np.log2(f0 / 100), [90, 10]))) if len(f0) > 10 else 0.0
        mt = 1.0 if r['id'] == 'c06' else match(r['text'], v['heard'])
        rows.append(dict(take=k, match=round(mt, 2), raw=v['speech'], tight=round(tight, 2), lead=ws[0][1], f0range=round(rng, 1), heard=v['heard']))
    def score(x):
        s = (x['match'] >= .85) * 10 + x['match'] * 2
        s -= max(0, x['tight'] - r['fit']) * 1.2            # over its slot costs
        if want == 'wide': s += min(x['f0range'], 14) * .12
        if want == 'narrow': s -= min(x['f0range'], 14) * .08
        return s
    best = max(rows, key=score)
    picks[r['id']] = dict(best, who=r['who'], fit=r['fit'], want=want, others=[x['take'] for x in rows if x is not best])
    table.append((r['id'], r['who'], r['fit'], best, rows))
json.dump(picks, open(os.path.join(D, 'picks2.json'), 'w'), indent=1)
print(f"{'id':4} {'who':8} {'fit':>4}  pick   match  raw   tight  f0rng | all takes: match/tight/f0range")
for lid, who, fit, b, rows in table:
    print(f"{lid:4} {who:8} {fit:4.1f}  {b['take'][-1]:>4}  {b['match']:5.2f} {b['raw']:5.2f} {b['tight']:6.2f} {b['f0range']:5.1f} | " +
          '  '.join(f"{x['take'][-1]}:{x['match']:.2f}/{x['tight']:.2f}/{x['f0range']:.0f}" for x in rows))
print('total tight speech of the picks: %.1f s' % sum(t[3]['tight'] for t in table))
