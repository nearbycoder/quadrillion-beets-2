"""The voice lines as the cut uses them (lane TR2-B): the chosen take of every line, trimmed and tightened.

  uv run --with numpy --with scipy --with pedalboard python build/trailer2/src/vo2.py WORK

Takes come from vo/<id>_<k>.mp3 (vo.py already put each character's in-game post chain on them: Bolt's crusher and
wobble, the Mother's cave echo; nobody else has one in blender/voice.py). Per line, in this order:
  cut     keep only part of the take (f02: the Mayor gets as far as "vegetables" before the DJ takes the broadcast over)
  trim    leading and trailing silence
  tighten every pause between words cut to GAP s, the line's scripted pauses ([short pause], [beat], "...") to BEAT s:
          the cast's takes ran 30-100% over their slots with their pauses in
  speed   a few lines are sped up a touch, pitch kept (pedalboard's Rubber Band time stretch)
Writes WORK/vo/<id>.wav (48 kHz mono, -18 LUFS as vo.py levelled it) and WORK/vo/lines.json (length of each).
CUT lists the lines left out of the cut, and why.
"""
import json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lines import ROWS
VO = os.path.join(HERE, '..', 'vo')
R = 48000
GAP, BEAT = .16, .34

# the take of each line, from vo_pick2.py's table (vo/picks2.json): every take is word-perfect to Whisper; among those,
# the one that fits its slot best, and wider or narrower in pitch as its tag asks
# g03: take 1, not vo_pick2's 2: Whisper heard take 2's "Free?" as "3." once tightened
# b01: take 2 (TR2-C), not 1: in the mix Whisper heard take 1 as "the beetle at night"; take 2 says "Beet-a-loo" in three
#      clean syllables and was heard the same way in every mix tried, and at 3.5 s it leaves air before b02
TAKE = dict(a01=4, a02=3, b01=2, b02=1, b03=2, b04=4, b05=1, c00=2, c01=2, c02=2, c03=4, c05=2, c06=3, d01=3, d02=2, d03=2,
            d04=2, d06=3, d07=4, e01=3, e02=1, e03=4, f01=4, f02=4, f03=3, f04=4, g02=1, g03=1, g04=2, g05=4)
SPEED = dict(b04=1.07, f04=1.08, f01=1.04)
CUTAT = dict(f02='vegetables')     # end the take after this word (Whisper's word times)
CUT = {'c04': "Prof's remote: 6.3 s of take in a 2.8 s slot, and Bolt's d06 says the same thing (robots, drones)",
       'd05': "Captain: 3.7 s for a 2.2 s slot; D needed the room for Sven's tornado and Bolt's d06",
       'd08': "Dusty: 4.0 s of cackle across the 12-lands run, which plays better on the music and the counter alone",
       'c03': "Trix's remote: C had 15 s for 6 lines of 16 s; she keeps d03 (the Zap Hoe) and e03 (here it comes)",
       'g01': 'the title read: the logo says it, the DJ has already said "the Electric Beetaloo", and G had 3 s too few'}


def load(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ar', str(R), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def frames_db(x, hop):
    n = len(x) // hop
    r = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    return 20 * np.log10(r)


def tighten(x, pauses):
    hop = int(R * .01)
    db = frames_db(x, hop); top = np.percentile(db, 98)
    quiet = db < top - 34
    # trim
    loud = np.where(~quiet)[0]
    a, b = max(0, loud[0] - 7), min(len(db), loud[-1] + 6)   # 70 ms before the first loud frame: soft onsets ("Free?")
    x = x[a * hop:b * hop]; quiet = quiet[a:b]
    # runs of quiet frames inside the line
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]: j += 1
            if i > 0 and j < len(quiet): runs.append((i, j))
            i = j
        else: i += 1
    longest = sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:pauses]
    out, last, fade = [], 0, int(R * .008)
    for r in runs:
        cap = BEAT if r in longest else GAP
        keep = int(cap / .01)
        if r[1] - r[0] <= keep: continue
        cut0 = (r[0] + keep // 2) * hop; cut1 = (r[1] - keep // 2) * hop
        seg = x[last:cut0].copy()
        if out and len(seg) > fade: seg[:fade] *= np.linspace(0, 1, fade)
        if len(seg) > fade: seg[-fade:] *= np.linspace(1, 0, fade)
        out.append(seg); last = cut1
    seg = x[last:].copy()
    if out and len(seg) > fade: seg[:fade] *= np.linspace(0, 1, fade)
    out.append(seg)
    y = np.concatenate(out)
    y[-int(R * .02):] *= np.linspace(1, 0, int(R * .02))
    return y


def main(work):
    out = os.path.join(work, 'vo'); os.makedirs(out, exist_ok=True)
    qa = json.load(open(os.path.join(VO, 'qa.json')))
    meta = {}
    for r in ROWS:
        lid = r['id']
        if lid in CUT: continue
        name = f'{lid}_{TAKE[lid]}'
        x = load(os.path.join(VO, name + '.mp3'))
        if lid in CUTAT:
            w = next(w for w in qa[name]['words'] if w[0].strip(',.!?').lower() == CUTAT[lid])
            # Whisper's times are on the 16 kHz file vo_qa.py loaded: the same take, so the same clock
            e = int((w[2] + .05) * R); x = x[:e]; x[-int(R * .03):] *= np.linspace(1, 0, int(R * .03))
        pauses = len(re.findall(r'\[(short pause|beat)\]', r['text'])) + r['text'].count('...')
        y = tighten(x, pauses)
        if lid in SPEED:
            from pedalboard import time_stretch
            y = time_stretch(y[None, :].astype(np.float32), R, SPEED[lid], high_quality=True)[0]
        p = os.path.join(out, lid + '.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-c:a', 'pcm_f32le', p],
                       input=y.astype(np.float32).tobytes(), check=True)
        meta[lid] = dict(take=name, sec=round(len(y) / R, 3), raw=round(len(x) / R, 3), who=r['who'], radio=r['radio'], fit=r['fit'])
        print(f"{lid} {name:7} {len(x) / R:5.2f} -> {len(y) / R:5.2f} s (slot {r['fit']:.1f})")
    json.dump(dict(lines=meta, cut=CUT), open(os.path.join(out, 'lines.json'), 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1])
