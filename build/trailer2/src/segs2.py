"""segs2.py CLIPS_DIR [TRAILER.mp4] [--json out.json]: the old trailer's smoothness method (build/trailer/src/smooth.py,
as its segs.py used it) on Radio Beetsburg's cut. For every shot in tl2.SHOTS: the clip's own frames over exactly the range
the cut uses (so the grade's grain, scanlines and flicker can't read as pops), the 3 frames at each end left out.
With TRAILER.mp4 it also measures the finished trailer over the same shot ranges, for comparison.
  uv run --with opencv-python --with numpy python build/trailer2/src/segs2.py CLIPS_DIR"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'trailer', 'src'))
import tl2, smooth

KINDS = ('dup', 'stop', 'obj', 'pop', 'cam')


def one(job):
    path, a, b, t0 = job
    r = smooth.analyse(path, 480, a, b)
    n = r['frames']; ev = r['events']
    def cnt(kind): return sum(1 for e in ev[kind] if 3 <= (e if isinstance(e, int) else e[0]) < n - 3)
    where = sorted({round(t0 + (e if isinstance(e, int) else e[0]) / r['fps'], 2) for k in ('dup', 'stop', 'cam') for e in ev[k]
                    if 3 <= (e if isinstance(e, int) else e[0]) < n - 3})
    return dict(frames=max(0, n - 6), moving_tiles=r['moving_tiles'], moving_cam=r['moving_cam_frames'], at=where, **{k: cnt(k) for k in KINDS})


def main():
    clips = sys.argv[1]; trailer = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else None
    shots = [s for s in tl2.SHOTS if os.path.exists(os.path.join(clips, s[2] + '.mp4')) and s[1] - s[0] > .3]
    jobs = [(os.path.join(clips, c + '.mp4'), at, at + t1 - t0, t0) for t0, t1, c, at, lk in shots]
    if trailer: jobs += [(trailer, t0, t1, t0) for t0, t1, c, at, lk in shots]
    with ProcessPoolExecutor(8) as ex: res = list(ex.map(one, jobs))
    rows = [dict(t=s[0], clip=s[2], **r) for s, r in zip(shots, res[:len(shots)])]
    print(f"{'t':>7} {'clip':5} {'frames':>6} " + ' '.join(f'{k:>4}' for k in KINDS) + '  (clip ranges)' + ('   | trailer ' + ' '.join(f'{k:>4}' for k in KINDS) if trailer else ''))
    for k, x in enumerate(rows):
        line = f"{x['t']:7.3f} {x['clip']:5} {x['frames']:6d} " + ' '.join(f'{x[q]:4d}' for q in KINDS)
        if trailer: y = res[len(shots) + k]; line += '                  | ' + ' '.join(f'{y[q]:4d}' for q in KINDS)
        if x['dup'] or x['stop'] or x['cam']: line += '   ' + str(x['at'][:8])
        print(line)
    tot = {q: sum(x[q] for x in rows) for q in ('frames',) + KINDS}
    secs = tot['frames'] / tl2.FPS
    print('total', tot, f'over {secs:.1f} s; per second:', {q: round(tot[q] / secs, 3) for q in KINDS})
    if '--json' in sys.argv:
        json.dump(dict(rows=rows, total=tot, trailer=res[len(shots):] if trailer else None), open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)


if __name__ == '__main__':
    main()
