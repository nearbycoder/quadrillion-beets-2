"""Writes guide/shots.txt, the AutoTest shot list for the strategy guide, from the game's own placements and meta.

uv run --with numpy --with pillow --with fonttools --with brotli --with scipy python guide/shotlist.py
Every collectible gets a photo named after its code in the guide (bobble3, target12, ...); maps, chapter openers and a
few set pieces follow. Late-game pictures load the test saves in game/Assets/Scripts/Dev/LateSaves."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as b
from maps import MAPS

SAVES = b.ROOT + '/game/Assets/Scripts/Dev/LateSaves/'
L = []
def add(*s): L.extend(s)
def fresh(w=1280, h=720, hour=11):
    add('new', 'hud 0', f'as size {w} {h}', f'hour {hour}', 'storm 0', 'wait 2')
def snap(name, *cmds, wait=1.4):
    add(*cmds, f'wait {wait}', f'shot {name}')

# ---- maps, from straight above (maps.py paints the sea in afterwards) --------------------------------------------------
fresh(1920, 1080)
for name, (cx, cz, half) in MAPS.items():
    snap(f'map_{name}', f'plan {cx} {cz} {-22 if name == "underroot" else 420 if name == "world" else 300} {half}', wait=2.5)

# ---- every collectible: the thing itself is in the middle of the picture -------------------------------------------------------------------------------------------------
def at(code): return next((d['x'], d['y'], d['z']) for s in b.ALL for d in b.ALL[s] if d['shot'] == code)
FIX = {  # views the automatic side-picking gets wrong: behind a roof, inside a tree
    'target2': at('target2') + (10, 0, 50, 90), 'target14': at('target14') + (16, 3, 50), 'target16': at('target16') + (13, 7, 50), 'target17': at('target17') + (13, 7, 50),
    'bobble29': tuple(a + o for a, o in zip(at('bobble29'), (0, .05, 0))) + (2.0, .8, 40, 336), 'buried4': at('buried4') + (7, 5, 50)}
fresh()
for s in ('bobble', 'target', 'postcard', 'tape', 'seed', 'buried', 'goat'):
    for d in b.ALL[s]:
        x, y, z = d['x'], d['y'], d['z']
        if d['shot'] in FIX: v = FIX[d['shot']]
        elif s == 'target': v = (x, y, z, 10, 0, 50) if d['kind'] == 'balloon' else (x, y + 1.2, z, 7, 1, 50)
        elif s == 'buried': v = (x, y, z, 5, 3.5, 50)
        elif s == 'goat': v = (x, y + .6, z, 5.5, 1.5, 50)
        elif s == 'bobble': v = (x, y + .05, z, 2.0, .8, 40)
        else: v = (x, y - .3, z, 2.1, 1.0, 40)
        snap(d['shot'], 'spot ' + ' '.join(f'{a:.2f}' for a in v), wait=1.1)

# ---- chapter openers, wide and sharp --------------------------------------------------------------------------------------
fresh(1920, 1080)
OPEN = dict(allot=(-77, 4, -36, 30, 13, 55), town=(0, 5, 0, 46, 22, 55), prairie=(130, 5, -9, 50, 18, 55), orchard=(60, 7, 110, 45, 16, 55),
            bog=(-126, 3, 73, 36, 12, 55), woods=(-124, 4, -43, 22, 17, 60), ridge=(60, 20, 250, 70, 22, 55), beach=(38, 4, -216, 60, 30, 55),
            peaks=(-201, 5, 50, 55, 26, 55), canyon=(152, 26, -225, 62, 20, 55), underroot=(-320, -43, -320, 40, 12, 60), volt=(372, 10, 10, 65, 16, 55),
            cove=(-85, 3, -210, 16, 8, 60), summit=(-298, 56, 26, 22, 9, 60))
for k, v in OPEN.items():
    snap(f'ch_{k}', 'spot ' + ' '.join(map(str, v)), wait=2)
    snap(f'ch_{k}_b', 'spot ' + ' '.join(map(str, v[:3] + (v[3] * .7, v[4] * 1.6, v[5]))), wait=2)

# ---- places and set pieces ---------------------------------------------------------------------------------------------------
fresh()
P = dict(s_shed=(29, 5, 16, 14, 4, 50), s_hall=(-10, 6, 36, 18, 6, 50), s_jukebox=(21, 5, 21, 4, 1.5, 50), s_seeds=(-88, 4.5, -22, 11, 5, 50),
         s_dock=(6, 5, 6, 5, 1.5, 45), s_station=(-18, 5, -29, 11, 4, 50), s_lift=(-119.5, 19, 225.5, 10, 4, 50), s_giant=(152, 26, -225, 9, 3, 50),
         s_geyser=(167, 3, -150, 9, 3, 50), s_pylon=(388, 8, 26, 15, 4, 50), s_lever=(359, 8, 7, 8, 2.5, 50), s_waterfall=(-75, 6, -187, 22, 6, 50),
         s_ship=(-18, 4, -261, 40, 12, 50), s_train=(-92, 5, -42, 12, 5, 50), s_lab=(21, 20, 241, 22, 7, 50), s_camp=(-201, 5, 50, 18, 6, 50),
         s_mine=(84, 4, -212, 14, 5, 50), s_lighthouse=(38, 8, -216, 26, 6, 50), s_turbines=(101, 25, 278, 34, 10, 55), s_cider=(37, 7, 114, 10, 3, 50),
         s_willow=(-126, 4, 73, 14, 4, 50), s_sven=(-198, 5, 53, 7, 2, 50), s_square=(0, 5, 0, 26, 12, 55), s_stoneone=(18, 5, 8, 6, 2, 50),
         s_key=(33.97, 5, 22.06, 4, 1.5, 50), s_mother=(-126, 4, 73, 6, 1.8, 50), s_captain=(-26, 4, -183, 6, 1.8, 50), s_dusty=(141, 4, -141, 6, 1.8, 50),
         s_prof=(20, 20, 231, 6, 1.8, 50), s_trix=(19, 5, -18, 6, 1.8, 50), s_mayor=(-8, 5, 28, 6, 1.8, 50), s_tilly=(25, 5, 23, 6, 1.8, 50),
         s_bolt=(6, 5, 6, 6, 1.8, 50), s_dj=(372, 7, 34, 6, 1.8, 50), s_beetaloo_dark=(372, 10, 10, 50, 12, 55), s_cove=(-85, 3, -210, 12, 6, 60))
for k, v in P.items(): snap(k, 'spot ' + ' '.join(map(str, v)))
snap('s_mandrake', 'mandrake 128 -2', 'spot 128 5 -2 7 2 50', wait=2.2)
add('hud 1')
snap('s_hud', 'go -70 -30 225 14', 'fire 1', wait=1.6)
add('fire 0', 'hud 0')
snap('s_book', 'hud 1', 'menu Player', wait=1.2)
add('close', 'hud 0')

# ---- late game: the bridge, a crew at work, the Beetaloo lit -------------------------------------------------------------------
add(f'load {SAVES}story_bridge.json', 'hud 0', 'as size 1600 900', 'hour 11', 'storm 0', 'wait 24', 'hud 0')
snap('s_bridge', 'tr bridge 1', 'spot 289 4 10 50 16 55', wait=2)
snap('s_bridge_b', 'spot 289 4 10 34 8 55', wait=2)
snap('s_stones', 'spot 0 5 0 30 14 55', wait=2)
snap('s_stones_n', 'hour 21', 'spot 0 5 0 30 14 55', wait=2)
add('hour 11')
add(f'load {SAVES}busy_late.json', 'hud 0', 'as size 1600 900', 'hour 11', 'storm 0', 'wait 3')
snap('s_robots', 'go 0 -30 0 4', 'as robots 36 6', 'spot 0 1.6 -23.5 7 .4 60 180', wait=.2)
snap('s_storm', 'storm 1', 'spot 130 5 -9 40 12 55', wait=14)
add('storm 0')
add(f'load {SAVES}full_end.json', 'hud 0', 'as size 1600 900', 'hour 11', 'storm 0', 'wait 3')
# lane P5: the Mayor's two bobblehead cases on the Town Hall porch, every one found
add(*[f'flag bobble_{i}' for i in range(30)], 'wait 1')
snap('s_porch', 'fly -6.95 6.25 24.4 -16 6.5', wait=1.5)
snap('s_beetaloo', 'tr lit 1', 'spot 372 10 10 55 12 55', wait=2)
snap('s_party', 'hour 20', 'tr lit 1', 'tr party 366 10 90', 'tr fireworks 372 10 6', 'spot 372 9 10 42 9 55', wait=3)

# ---- covers: upright pictures for the front and back ------------------------------------------------------------------------------
add('as size 1530 1980', 'hour 19.5', 'tr lit 1.3', 'tr fireworks 372 10 6')
snap('cover_a', 'spot 372 22 10 72 6 50', wait=3)
add('hour 11', 'tr lit 0')
snap('cover_b', 'spot 0 7 0 42 18 55', wait=2)
snap('back', 'spot 130 5 -9 46 14 55', wait=2)
snap('cover_c', 'spot 60 22 250 60 14 55', wait=2)

open(b.ROOT + '/guide/shots.txt', 'w').write('# Written by guide/shotlist.py: do not edit by hand.\n' + '\n'.join(L) + '\n')
print(sum(1 for l in L if l.startswith('shot')), 'shots')
