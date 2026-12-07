"""Writes shots/railcheck_frames.txt: the Beet Express on its line, filmed from fixed cameras placed from meta.json's path
(tunnel mouth, side-on low on the straight and on the bend, overhead on the bend, end-on, the garden end, a Beet Rail
station). Lane TR2-A's before/after proof for the train fix. Run with python3; no arguments."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
m = json.load(open(os.path.join(ROOT, 'game', 'Assets', 'Resources', 'World', 'meta.json')))
R, ST = m['rail'], m['railStep']
N = len(R) // 3


def at(s):
    u = min(max(s / ST, 0), N - 1.0001); i = int(u); f = u - i
    return [R[i * 3 + k] * (1 - f) + R[i * 3 + 3 + k] * f for k in range(3)]


def left(s):
    a, b = at(s + 1), at(s - 1); dx, dz = a[0] - b[0], a[2] - b[2]; L = math.hypot(dx, dz)
    return (-dz / L, dx / L)


def cam(s, side, up, ahead=0.0):
    """A point side metres left of the line at s (negative: right), up metres above the rail top."""
    p, l = at(s + ahead), left(s + ahead)
    return (p[0] + l[0] * side, p[1] + up, p[2] + l[1] * side)


def v(p): return ' '.join(f'{x:.2f}' for x in p)


face, dark, end = m['railFace'], m['railDark'], m['railEnd']
shots = []
def shot(name, sec, keys, acts, sky='morning'):
    shots.append((name, sec, keys, acts, sky))

# 1 tunnel mouth: low on the left, looking into the bore; the nose comes out of the dark (the arrival's speeds)
shot('RC_TUNNEL', 3.2, [(0, cam(face + 9, 3.2, 1.2), at(face - 1), 38), (3.2, cam(face + 9, 3.2, 1.2), at(face + 4), 38)],
     [(0, f'tr2 express {dark - 2.2:.1f} 6 10 3.2')])
# 2 side-on low, the straight: the train rolls past at walking pace, wheels on the rails; then the wheels close up, parked,
# from the left (the arrival camera's side, where the flanges hung outside the rail) and from the right
shot('RC_SIDE', 4, [(0, cam(44, 4.2, 1.1), at(44), 42), (4, cam(46, 4.2, 1.1), at(46), 42)], [(0, 'tr2 express 36 4 4 4')])
shot('RC_WHEELS_L', 1, [(0, cam(44.6, 2.4, .45), at(44.6), 34), (1, cam(44.6, 2.4, .45), at(44.6), 34)], [(0, 'tr2 expressat 46')])
shot('RC_WHEELS_R', 1, [(0, cam(44.6, -2.4, .45), at(44.6), 34), (1, cam(44.6, -2.4, .45), at(44.6), 34)], [(0, 'tr2 expressat 46')])
# 3 side-on low on the bend, from the outside of the curve (the right) and from the inside (the left)
shot('RC_BEND_OUT', 4, [(0, cam(90, -6, .6), at(90), 42), (4, cam(92, -6, .6), at(92), 42)], [(0, 'tr2 express 84 3.5 3.5 4')])
shot('RC_BEND_IN', 4, [(0, cam(90, 6.5, .9), at(89), 44), (4, cam(92, 6.5, .9), at(91), 44)], [(0, 'tr2 express 84 3.5 3.5 4')])
# 4 straight down over the bend: the carriage must follow the rails, not cut the corner
o = at(89)
shot('RC_OVER', 1, [(0, (o[0] + .01, o[1] + 17, o[2] + .01), o, 50), (1, (o[0] + .01, o[1] + 17, o[2] + .01), o, 50)], [(0, 'tr2 expressat 94.5')])
# 5 end-on, low between the rails ahead of a parked train: both wheel rows on the rail heads (the flanges inside)
shot('RC_ENDON', 1, [(0, cam(64, 0, .9), at(56), 30), (1, cam(64, 0, .9), at(56), 30)], [(0, 'tr2 expressat 55')])
shot('RC_ENDON_BEND', 1, [(0, cam(99, -.6, 1.0), at(91), 32), (1, cam(99, -.6, 1.0), at(91), 32)], [(0, 'tr2 expressat 96')])
# 6 the end of the line: the train runs down to the buffer stop
shot('RC_END', 4, [(0, cam(end - 2, -7, 2.4), at(end - 14), 44), (4, cam(end - 2, -7, 2.4), at(end - 4), 44)], [(0, f'tr2 express {end - 24:.1f} 5 3 4')])

L = ['new', 'wait 1', 'hud 0', 'quality 3', 'hour 10', 'wait 2']
for name, sec, keys, acts, sky in shots:
    L.append(f'film {name} {sec}')
    L.append(f' sky {sky}')
    for t, c in acts: L.append(f' at {t} {c}')
    for t, p, a, fov in keys: L.append(f' key {t} {v(p)} {v(a)} {fov}')
    L.append('end')
    L.append('tr2 expressoff')
# 7 a Beet Rail station (0, Beetsburg, at (-18.0, -28.8) yaw 32; its track runs along local X at z -3.75), from across the track: the same model (now with a Carriage part) still rolls in whole
L += ['tr npcs', 'film RC_STATION 5', ' sky morning', ' at .3 tr train 0 4.5', ' key 0 -21.07 g1.4 -37.52 -21.69 g1 -30.95 45', ' key 5 -21.07 g1.4 -37.52 -23.39 g1 -29.89 45', 'end',
      'tr2 railcheck',
      # 8 the game's own arrival cutscene, through its own camera, from the tunnel to the garden wall
      'new', 'wait 1', 'hud 0', 'quality 3', 'wait 2', 'film RC_ARRIVAL 7', ' pre 19.6', ' at -19.6 scene arrival', 'end']
out = os.path.join(HERE, '..', 'shots', 'railcheck_frames.txt')
open(out, 'w').write('\n'.join(L) + '\n')
print('wrote', os.path.relpath(out, ROOT), len(shots) + 1, 'shots')
