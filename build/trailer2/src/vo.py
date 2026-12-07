"""Radio Beetsburg: voice takes for every line in lines.py, in each character's own designed ElevenLabs voice (lane TR2-A).

  python3 build/trailer2/src/vo.py --dry-run                 # what would be asked for: requests and characters, nothing sent
  ELEVENLABS_API_KEY=... python3 build/trailer2/src/vo.py   # make every missing take (re-runs only fill the gaps)
  ELEVENLABS_API_KEY=... python3 build/trailer2/src/vo.py a01 c06 --takes 4

Voices: the cast's own voices from build/voice-ids.json (made by blender/voice.py's Voice Design, "Beets2 <who>"); nothing
else. Never the account's personal cloned voices (Kit, Josh, Joe) and not the first trailer's narrator: a voice id that
is not in voice-ids.json is refused, and so is any voice whose name on the account isn't "Beets2 ...".

Model eleven_v3, at most 2 requests at once (the plan's limit; leave the other slot free if music is running, --jobs 1).
Takes alternate v3's stabilities: Bolt and Sven (steady voices, stability >= .7 in design/audio.json) get 1.0 (robust)
and .5 (natural); everyone else .5 and 0 (creative). Similarity from audio.json.

Writes, per line id and take k (1-based):
  vo/raw/<id>_<k>.mp3   what ElevenLabs returned (44.1 kHz, kept for the mix to treat its own way)
  vo/<id>_<k>.mp3       the game's own per-character chain from blender/voice.py (Bolt's crusher and wobble, the Mother's
                        cave echo), trimmed of leading silence and levelled to -18 LUFS, but kept at 44.1 kHz
  vo/lines.json         the script as sent (for vo_qa.py and the edit)
"""
import argparse, concurrent.futures as cf, json, os, subprocess, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
from lines import ROWS, caption   # noqa: E402

OUT = os.path.join(HERE, '..', 'vo')
IDS = json.load(open(os.path.join(ROOT, 'build', 'voice-ids.json')))
VOICES = json.load(open(os.path.join(ROOT, 'design', 'audio.json')))['voices']
MODEL = 'eleven_v3'
API = 'https://api.elevenlabs.io/v1'
# blender/voice.py's per-character chain, as the game's lines have it
POST = {'bolt': 'acrusher=bits=9:mode=log:aa=1:samples=1,vibrato=f=55:d=0.15',
        'mother': 'aecho=0.8:0.7:90|160:0.3|0.2'}
NEVER = ('kit', 'josh', 'joe', 'desmond')   # the account's personal clones and the first trailer's narrator


def stabilities(who):
    steady = VOICES[who].get('settings', {}).get('stability', .5) >= .7
    return (1.0, .5) if steady else (.5, 0.0)


def jobs(want, takes):
    out = []
    for r in ROWS:
        if want and r['id'] not in want: continue
        s = stabilities(r['who'])
        for k in range(1, takes + 1):
            out.append((r, k, s[(k - 1) % 2]))
    return out


def raw_path(r, k): return os.path.join(OUT, 'raw', f"{r['id']}_{k}.mp3")
def take_path(r, k): return os.path.join(OUT, f"{r['id']}_{k}.mp3")
def have(r, k): return os.path.exists(take_path(r, k)) and os.path.getsize(take_path(r, k)) > 2000


def call(path, body=None, raw=False):
    q = urllib.request.Request(API + path, json.dumps(body).encode() if body is not None else None,
                               {'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(q, timeout=180) as resp:
                data = resp.read()
                return data if raw else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 5:
                time.sleep(5 * (attempt + 1)); continue
            raise RuntimeError(f'{e.code} {e.read()[:300]!r}')


def check_voices(cast):
    """Every voice must be the cast's own designed voice: in voice-ids.json and named "Beets2 <who>" on the account."""
    for who in cast:
        if who not in IDS: sys.exit(f'no designed voice for {who} in build/voice-ids.json (run blender/voice.py first)')
    try:
        names = {v['voice_id']: v.get('name', '') for v in call('/voices').get('voices', [])}
    except Exception as e:   # a key without voices_read: fall back to the ids alone
        print(f'(could not list voices: {e}; checking ids only)')
        return
    for who in cast:
        name = names.get(IDS[who], '')
        if not name: sys.exit(f'{who}: voice {IDS[who]} is not on the account')
        if any(n in name.lower() for n in NEVER) or not name.startswith('Beets2'):
            sys.exit(f'{who}: voice {IDS[who]} is "{name}", not a Beets2 cast voice: refusing')


def make(r, k, stab):
    if have(r, k): return f"{r['id']}_{k} kept"
    os.makedirs(os.path.dirname(raw_path(r, k)), exist_ok=True)
    vid = IDS[r['who']]
    sim = VOICES[r['who']].get('settings', {}).get('similarity_boost', .75)
    body = dict(text=r['text'], model_id=MODEL, voice_settings=dict(stability=stab, similarity_boost=sim))
    try:
        data = call(f'/text-to-speech/{vid}?output_format=mp3_44100_192', body, raw=True)
    except Exception as e:
        return f"{r['id']}_{k} ERROR {e}"
    open(raw_path(r, k), 'wb').write(data)
    af = ([POST[r['who']]] if r['who'] in POST else []) + ['silenceremove=start_periods=1:start_threshold=-50dB', 'loudnorm=I=-18:TP=-2:LRA=9']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw_path(r, k), '-af', ','.join(af), '-ac', '1', '-ar', '44100',
                    '-c:a', 'libmp3lame', '-b:a', '192k', take_path(r, k)], check=True)
    return f"{r['id']}_{k} new (stability {stab})"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('ids', nargs='*', help='line ids (default: all)')
    a.add_argument('--takes', type=int, default=4, help='takes per line (3-4)')
    a.add_argument('--jobs', type=int, default=2, help='requests at once (the account allows 2)')
    a.add_argument('--dry-run', action='store_true')
    o = a.parse_args()
    o.takes = max(1, min(o.takes, 4)); o.jobs = max(1, min(o.jobs, 2))
    want = set(o.ids)
    unknown = want - {r['id'] for r in ROWS}
    if unknown: sys.exit(f'unknown line ids: {sorted(unknown)}')
    js = jobs(want, o.takes)
    todo = [j for j in js if not have(j[0], j[1])]
    chars = sum(len(r['text']) for r, _, _ in todo)
    by = {}
    for r, _, _ in todo: by[r['who']] = by.get(r['who'], 0) + len(r['text'])
    print(f'{len(js)} takes in all ({len({j[0]["id"] for j in js})} lines x {o.takes}), {len(js) - len(todo)} already made')
    print(f'{len(todo)} requests to make, {chars:,} characters (eleven_v3 bills about one credit per character), {o.jobs} at a time')
    for w, c in sorted(by.items(), key=lambda x: -x[1]): print(f'  {w:8} {IDS.get(w, "NO VOICE"):22} {c:5,} chars')
    if o.dry_run or not todo: return
    if 'ELEVENLABS_API_KEY' not in os.environ: sys.exit('set ELEVENLABS_API_KEY')
    check_voices({r['who'] for r, _, _ in todo})
    os.makedirs(OUT, exist_ok=True)
    json.dump([dict(r, caption=caption(r)) for r in ROWS], open(os.path.join(OUT, 'lines.json'), 'w'), indent=1)
    with cf.ThreadPoolExecutor(o.jobs) as ex:
        for msg in ex.map(lambda j: make(*j), todo): print(msg, flush=True)


if __name__ == '__main__':
    main()
