"""The "Radio Beetsburg" shot lists, written from scratch from world positions (lane TR2-A).

  python3 build/trailer2/src/shots.py          # writes build/trailer2/shots/tr2_town.txt and tr2_late.txt + shots.json

Two lists, so two games can film at once:
  tr2_town.txt  a new game (the Beetaloo dark, the town as the Big Zap left it): dead air, the bulletin, live from...,
                the storm, the power coming back, the sign-off
  tr2_late.txt  the late-game save (every tool, robots, drones, every land open): the SURGE and the colour flood

Every shot is named after its section (A dead air, B bulletin, C live from, D surge, E storm, F power on, G sign-off) and
has a slot in BIBLE.md's structure; shots.json lists each with its section, length and what it is for, for edit.py.
Film block syntax: Dev/Film.cs (key t x y z  x y z fov roll; y "g2" is 2 m above the ground). Set pieces: Dev/Trailer.cs
(tr) and Dev/Trailer2.cs (tr2: power off / sputter / wave / on, the Beet Express).
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(HERE, '..', 'shots')
META = json.load(open(os.path.join(ROOT, 'game', 'Assets', 'Resources', 'World', 'meta.json')))
LATE = '@REPO@/game/Assets/Scripts/Dev/LateSaves/busy_late.json'

# where the cast stand (tr npcs in a new game): x, y, z of the feet, yaw, head height above the feet
NPC = {'bolt': (6.0, 4.0, 6.0, 225, .6), 'mayor': (-8.13, 4.92, 28.36, 164, 1.13), 'tilly': (24.97, 4.0, 23.25, 147, .55),
       'trix': (18.70, 4.0, -18.06, 314, .58), 'prof': (20.22, 18.10, 231.12, 185, .45), 'mother': (-126.01, 2.13, 72.75, 120, 1.73),
       'captain': (-25.75, 3.70, -183.20, 8, .55), 'sven': (-198.02, 3.20, 53.06, 105, .67), 'dusty': (141.42, 2.15, -141.42, 315, 1.1),
       'dj': (386.57, 5.10, 28.70, 290, .59)}   # the DJ: his after-the-party spot (Npc.Travel moves him off the field to here)
FIELDS = {(f['zone'], f['num']): (f['x'], f['z']) for f in META['fields']}
BIG = {}
for f in META['fields']:
    if f['zone'] not in BIG or f['count'] > BIG[f['zone']][2]: BIG[f['zone']] = (f['x'], f['z'], f['count'])


def n(v): return f'{v:.2f}'.rstrip('0').rstrip('.') if isinstance(v, float) else str(v)
def P(x, y, z): return f'{n(float(x))} {y if isinstance(y, str) else n(float(y))} {n(float(z))}'
def fwd(yaw): return math.sin(math.radians(yaw)), math.cos(math.radians(yaw))


shots = []   # (list, name, section, seconds, purpose, lines)
def shot(lst, name, sec, purpose, body, pre=None):
    shots.append((lst, name, name[0], sec, purpose, pre or [], body))


# ---------------------------------------------------------------- A: DEAD AIR (night, the grid down)
# TR2-C: the dead town under a low, bright, cold moon behind what we look at (rim light, silhouettes against a lifted
# horizon) instead of the purple night that read as murk on a phone; lightning flashes light the whole shot for a frame or two
def bolt(t, x, z, k=1.0):
    return [f' at {t} tr sky {n(float(x))} 0 {n(float(z))} 1 .1', f' at {t} tr2 flash {k}', f' at {round(t + .13, 2)} tr2 flash {round(k * .55, 2)}']
shot('town', 'A01', 6, 'slow push through the dead square at walking height, every lamp dark',
     [' sky moon', ' sunyaw 180', ' hand .08', ' at -.4 tr2 power off'] + bolt(2.2, 10, 150) + [ f' key 0 {P(-1, "g1.5", -34)} {P(-9, "g3.5", 34)} 42',
      f' key 6 {P(-3, "g1.7", -16)} {P(-9, "g3.8", 34)} 40'])
shot('town', 'A02', 5, 'one lamp post dying: it catches, buzzes and goes out (the grid sputtering)',
     [' sky moon', ' sunyaw 150', ' hand .05', ' at -.4 tr2 power sputter .45'] + bolt(1.55, -40, 60, .8) + [ f' key 0 {P(-1.5, "g.9", -31.5)} {P(-4.6, "g3.6", -26.1)} 38',
      f' key 5 {P(-1.2, "g.8", -30.8)} {P(-4.6, "g3.7", -26.1)} 34'])
shot('town', 'A03', 5, 'Bolt\'s radio mast on Turbine Ridge against the night: slow orbit up its height, the signal\'s source',
     [' sky moon', ' sunyaw 238', ' hand .06'] + bolt(3.3, -30, 300) + [f' key 0 {P(-112, "g1.5", 262)} {P(-98.5, "g6", 270.6)} 46', f' key 5 {P(-108, "g2.5", 283)} {P(-98.5, "g13", 270.6)} 42'])
shot('town', 'A04', 5, 'dead power lines across the Ridge: low under the wires, long lens, the poles marching off',
     [' sky moon', ' sunyaw 84', ' hand .05'] + bolt(1.45, -210, 222) +   # TR2-C: lifted clear of the grass blade that filled the left
     [f' key 0 {P(4, "g1.7", 241)} {P(-91, "g7.5", 231)} 24 -4', f' key 5 {P(4, "g2.6", 241)} {P(-91, "g8.5", 231)} 22 -3'])
shot('town', 'A05', 5, 'the dead Beetaloo from Beetsburg, 9-degree long lens, sputtering red and cyan on the horizon',
     [' sky night', ' hand .04', ' at 0 tr flicker 5', f' key 0 {P(40, "g16", -6)} {P(372, "g20", 10)} 9', f' key 5 {P(40, "g16.5", -4)} {P(372, "g21", 10)} 8.4'])

# ---------------------------------------------------------------- B: THE BULLETIN
bx, by, bz, byaw, bh = NPC['bolt']
fx, fz = fwd(byaw); rx, rz = fz, -fx
hb = (bx, by + bh, bz)
cam = (bx + fx * 2.3 + rx * .45, by + bh + .12, bz + fz * 2.3 + rz * .45)
shot('town', 'B01', 4, 'THE STUDIO: Bolt at his charging dock, locked-off broadcast camera, a cold monitor light on him, power off',
     [' sky night', ' at -.4 tr2 power off', f' at -.3 tr fill {n(bx + fx * 1.2)} 1.6 {n(bz + fz * 1.2)} 5 2.2 .45 .85 1', ' at .4 tr hello bolt',
      f' key 0 {P(*cam)} {P(*hb)} 30', f' key 4 {P(cam[0] - fx * .25, cam[1], cam[2] - fz * .25)} {P(*hb)} 27'])
shot('town', 'B02', 4, 'ARCHIVE: the Big Zap. Lightning hammers the Beetaloo from a storm sky (graded as found footage)',
     [' sky night', ' at -.4 storm 1', ' at .3 tr strike 372 30 10 .55 .9 1 1.6', ' at 1.5 tr strike 372 26 10 1 1 1 2.2',
      ' at 2.6 tr strike 372 32 10 .9 .5 1 1.8', f' key 0 {P(300, "g5", 46)} {P(372, "g16", 10)} 34', f' key 4 {P(306, "g5.5", 42)} {P(372, "g17", 10)} 31'])
f1 = FIELDS[(1, 1)]
shot('town', 'B03', 5, 'every volt into the ground: a strike in a field at night and the beets burst up from it in a ring, glowing',
     [' sky night', f' at -.4 bare {n(f1[0])} {n(f1[1])} 34', f' at -.3 tr fill {n(f1[0])} 9 {n(f1[1])} 34 1.1 .55 .8 1',
      f' at .5 tr strike {n(f1[0])} 4.6 {n(f1[1])} .55 .9 1 1.4', f' at .6 tr2 ring {n(f1[0])} {n(f1[1])} 9 26',
      f' key 0 {P(f1[0] - 19, "g9", f1[1] - 16)} {P(f1[0], "g0", f1[1])} 50', f' key 5 {P(f1[0] - 15, "g11", f1[1] - 14)} {P(f1[0], "g0", f1[1])} 48'])
bg = BIG[3]
shot('town', 'B04', 5, '256,088: a crane up off the soil over the Bog\'s biggest field at dawn, rows to the horizon (the counter rolls in the edit)',
     [' sky dawn', ' hand .06', f' key 0 {P(bg[0] - 16, "g1.5", bg[1] - 15)} {P(bg[0] + 10, "g.3", bg[1] + 12)} 50',
      f' key 5 {P(bg[0] - 12, "g24", bg[1] - 20)} {P(bg[0] + 16, "g0", bg[1] + 18)} 54'])

# ---------------------------------------------------------------- C: LIVE FROM... (the cast, as remote reports)
LIVE = [('C01', 'mayor', 'morning', 'Town Hall steps'), ('C02', 'tilly', 'morning', 'the Shed'), ('C03', 'trix', 'morning', 'the substation'),
        ('C04', 'prof', 'morning', 'the lab, Turbine Ridge'), ('C05', 'mother', 'dusk', 'under the willow, Soggy Bottom Bog'),
        ('C06', 'captain', 'morning', 'the docks, Brine Beach'), ('C07', 'sven', 'morning', 'base camp, Frostbeet Peaks'),
        ('C08', 'dusty', 'morning', 'Borscht Canyon')]
# framing fixes from the first draft: Tilly stands inside the Shed (a short lens-distance or the wall is in shot), the
# Professor's ridge grass is knee-high on him (lift the camera and look down a little)
FRAME = {'tilly': (1.55, .35, .12), 'prof': (2.4, .6, .55)}   # distance, side, lift
for name, who, sky, where in LIVE:
    x, y, z, yaw, h = NPC[who]
    fx, fz = fwd(yaw); rx, rz = fz, -fx
    head = (x, y + h, z)
    d, side, lift = FRAME.get(who, (2.6 + h * .8, .85, .08))
    c0 = (x + fx * d + rx * side, y + h + lift, z + fz * d + rz * side)
    fill = [f' at -.3 tr fill {n(x + fx * 1.1)} 1.4 {n(z + fz * 1.1)} 4 1.6 1 .88 .76'] if who == 'tilly' else []   # TR2-B: she stood in the dark
    shot('town', name, 4.5, f'LIVE FROM {where}: {who}, news-remote framing (crash zoom in, handheld, off-centre for the lower-third)',
         [f' sky {sky}', ' hand .3'] + fill + [f' at .3 tr hello {who}', f' key 0 {P(*c0)} {P(*head)} 44', f' key .35 {P(*c0)} {P(*head)} 31',
          f' key 4.5 {P(c0[0] - fx * .3, c0[1], c0[2] - fz * .3)} {P(*head)} 28'])   # TR2-B: 4.5 s, the cut holds them longer

# ---------------------------------------------------------------- D: SURGE (late game: tools, robots, drones, lands)
TOOLS = [('D01', 'ZapHoe', (1, 6)), ('D02', 'Scythe', (2, 3)), ('D03', 'Lasso', (7, 2)), ('D04', 'Magnet', (5, 2)), ('D05', 'WaterCannon', (5, 4)),
         ('D06', 'MoleBot', (2, 5)), ('D07', 'BoomBox', (3, 4)), ('D08', 'TornadoJar', (6, 3)), ('D09', 'ThunderRod', (7, 4)), ('D10', 'Tractor', (1, 4))]
LEVEL = {'D01', 'D02', 'D03', 'D05'}   # TR2-C: at 22 degrees down the leaves and the beets flying in filled the frame
for i, (name, tool, fk) in enumerate(TOOLS):
    fx_, fz_ = FIELDS[fk]
    yaw = (i * 47) % 360
    ox, oz = fwd(yaw)
    whip = 16 if i % 2 == 0 else -16
    shot('late', name, 2.6, f'SURGE POV: {tool}, then a whip pan out (the cut lands on the next shot\'s whip in)',
         [' hand .1', ' at .15 fire 1', f' at 1.85 spin {whip} 0', ' at 2.5 spin 0 0'],
         pre=[f'go {n(fx_ - ox * 7)} {n(fz_ - oz * 7)} {yaw} {12 if name in LEVEL else 22}', f'equip {tool}'] + (['wait 1'] if name in LEVEL else []))
shot('late', 'D11', 4, 'robots: a low Dutch-angle dolly beside a column of Pluckers, Collectors and Haulers rolling at camera speed',
     [' hand .15', ' at -.3 march 100 2 1 0 6 4 2.4 6', f' key 0 {P(96, "g2.2", -4)} {P(100, "g.8", 5)} 44 10', f' key 4 {P(116, "g2.4", -4)} {P(120, "g.8", 5)} 46 7'])
shot('late', 'D12', 4, 'drones: lying on our back in the grass as a fleet of Drones flies over, low to high',
     [' hand .1', ' at -.4 march 92 -10 0 1 5 3 4 7 air', f' key 0 {P(92, "g.4", 6)} {P(92, "g10", -6)} 62 0', f' key 4 {P(92, "g.4", 6)} {P(92, "g14", 14)} 66 25'])
LANDS = [(0, 'Allotments'), (1, 'Sugarbeet Prairie'), (2, 'Wobbly Orchard'), (3, 'Soggy Bottom Bog'), (4, 'Turbine Ridge'), (5, 'Brine Beach'),
         (6, 'Frostbeet Peaks'), (7, 'Borscht Canyon'), (8, 'The Underroot'), (9, 'Volt Island'), (10, "Smuggler's Cove"), (11, 'Summit Patch')]
for k, title in LANDS:
    tx, tz, _ = BIG[k]
    a = math.radians(k * 83 + 20 + {6: 150, 10: 110}.get(k, 0))   # Frostbeet and the Cove came in through rock in draft 1
    dx, dz = math.cos(a), math.sin(a)
    roll = (-9 if k % 2 else 9)
    if k == 10:   # TR2-C: the Cove's pass still ended in its rocks: higher, and it stops short of them
        body = [f' key 0 {P(tx + dx * 52, "g30", tz + dz * 52)} {P(tx, "g1", tz)} 60 {roll}', f' key 1.6 {P(tx + dx * 28, "g15", tz + dz * 28)} {P(tx, "g1", tz)} 66 {-roll * .4}']
    elif k == 8:   # the cave: absolute heights (the ground there is the surface's)
        body = [f' key 0 {P(tx + dx * 34, -33, tz + dz * 34)} {P(tx, -44, tz)} 66 {roll}', f' key 1.6 {P(tx + dx * 14, -38, tz + dz * 14)} {P(tx, -44, tz)} 70 {-roll * .4}']
    else:
        body = [f' key 0 {P(tx + dx * 46, "g18", tz + dz * 46)} {P(tx, "g1", tz)} 64 {roll}', f' key 1.6 {P(tx + dx * 16, "g7", tz + dz * 16)} {P(tx, "g1", tz)} 70 {-roll * .4}']
    shot('late', f'D{13 + k}', 1.6, f'12 LANDS {k + 1:02d}/12: {title}, a fast low drone pass with a roll (one beat each in the cut)', [' hand .2'] + body)

# ---------------------------------------------------------------- E: THE STORM
shot('town', 'E01', 5, 'the eight Thunder Stones woken by lightning, a broadcast-helicopter spiral down over the square',
     [' sky night', ' at -.4 storm 1', ' at -.3 tr2 power off', ' at .3 tr stones .3', f' key 0 {P(0, "g44", -34)} {P(0, "g0", 0)} 52 0',
      f' key 5 {P(26, "g20", -8)} {P(0, "g1", 0)} 56 18'])
shot('town', 'E02', 6, 'the Storm Bridge heaves up out of the sea, from the waterline, rain and lightning',
     [' sky dusk', ' expose .4', ' at -.4 storm 1', ' at -.3 tr bridge 0', ' at .2 tr rise 5.5', ' at 1.2 tr sky 290 0 10 6 5',
      f' key 0 {P(280, 1.6, -7)} {P(300, 4, 12)} 34', f' key 6 {P(283, 2.4, -4)} {P(302, 7, 12)} 32'])

# ---------------------------------------------------------------- F: POWER ON (the drop)
shot('town', 'F01', 7, 'THE MONEY SHOT: the power comes back from the square in a ring, lamps and windows stutter on, the crane rises and pulls back over Beetsburg',
     [' sky night', ' skyto golden 1.0 1.3', ' at -.4 tr2 power off', ' at 1.0 tr2 power wave 0 0 26 14 3', ' at 1.0 tr wake', f' key 0 {P(-6, "g8", -26)} {P(0, "g3", 10)} 50',
      f' key 7 {P(-16, "g48", -74)} {P(0, "g0", 22)} 56'])
shot('town', 'F02', 5, 'A01 again with the power coming back: the wave runs up the square past the camera, lamp by lamp, to the Town Hall',
     [' sky golden', ' at -.4 tr2 power off', ' at .3 tr2 power wave -2 -46 15 7 3', f' key 0 {P(-1, "g1.5", -34)} {P(-9, "g3.5", 34)} 42',
      f' key 5 {P(-2.6, "g1.7", -19)} {P(-9, "g3.8", 34)} 40'])
shot('town', 'F03', 4, 'the Ridge wakes: the lab lights up from the inside, the turbines turning behind',
     [' sky golden', ' at -.4 tr2 power off', ' at .3 tr2 power wave 20 241 30 8 3', f' key 0 {P(-14, "g2", 214)} {P(20, "g5", 240)} 36', f' key 4 {P(-10, "g2.6", 212)} {P(20, "g5.5", 240)} 33'])
shot('town', 'F04', 6, 'the Beetaloo from underneath: a worm\'s-eye looking straight up its side as it glows from the bottom up',
     [' sky golden', ' at .2 tr glow 4 .6', ' at 4.3 tr wave', f' key 0 {P(356, "g1.2", -4)} {P(372, "g42", 10)} 64 6', f' key 6 {P(352, "g1.4", -1)} {P(372, "g44", 10)} 68 -4'])
dx_, dy_, dz_, dyaw, dh = NPC['dj']
ox, oz = fwd(dyaw); sx, sz = oz, -ox
dc = (dx_ + ox * 3.2 + sx * .6, dy_ + dh + .45, dz_ + oz * 3.2 + sz * .6)
dhd = (dx_, dy_ + dh, dz_)
dlook = (dx_, dy_ + dh + .4, dz_)
fwx, fwz = dx_ - ox * 75 - sx * 14, dz_ - oz * 75 - sz * 14
shot('town', 'F05', 4, 'DJ Shallot takes over the broadcast: live from Volt Island, fireworks behind, crash zoom',
     [' sky golden', ' sunyaw 110', ' at -.6 tr2 finished 1', f' at -.5 tr npc dj {n(dx_)} {n(dz_)} {dyaw}', ' at -.4 tr lit 1',
      f' at -.3 tr fill {n(dx_ + ox * 1.5)} 2 {n(dz_ + oz * 1.5)} 6 2.5 1 .5 .9', f' at -.2 tr fireworks {n(fwx)} {n(fwz)} 4.4 9 17 8 11',
      ' at .4 tr hello dj', ' at 3.9 tr2 finished 0',
      f' key 0 {P(*dc)} {P(*dlook)} 42', f' key .3 {P(*dc)} {P(*dlook)} 30', f' key 4 {P(dc[0] - ox * .2, dc[1] + .05, dc[2] - oz * .2)} {P(*dlook)} 28'])
shot('town', 'F06', 8, 'the whole island in golden light as the power ring races out to the coast, the Beetaloo blazing (TR2-C: was night to morning)',
     [' sky golden', ' at -.3 tr2 power off', ' at -.3 tr lit 1', ' at .2 tr2 power wave 0 0 70 20 3', ' at .2 tr wave',
      f' key 0 {P(-70, 150, -150)} {P(40, 0, 40)} 52', f' key 8 {P(-30, 165, -170)} {P(66, 0, 53)} 49.5'])   # TR2-B: 8 s, so the morning is in
shot('late', 'F07', 5, 'the colour flood: robots and drones crossing the Prairie in full sun, a crane up into a sky of flying beets',
     [' hand .12', ' at -.3 march 150 -40 0 1 5 3 3.2 6', ' at -.3 march 140 -40 0 1 4 2 4 7 air', ' at .6 tr suck 160 -30 22 30 150 12 -10',
      f' key 0 {P(132, "g1", -58)} {P(160, "g2", -30)} 52', f' key 5 {P(128, "g16", -70)} {P(165, "g3", -20)} 58'])

# ---------------------------------------------------------------- G: SIGN-OFF
shot('town', 'G01', 8, 'end plate under the logo: Beetsburg at blue hour with every light on, a slow drift (darkened in the edit)',
     [' sky dusk', ' at -.4 hour 20.6', f' key 0 {P(-46, "g26", -62)} {P(0, "g4", 12)} 46', f' key 8 {P(-36, "g29", -56)} {P(0, "g4", 12)} 44'])
shot('town', 'G02', 7, 'the studio again, power on: Bolt signs off, warm lamplight now instead of the cold monitor',
     [' sky night', ' at -.3 tr2 power on', ' at .3 tr hello bolt', ' at 3.7 tr hello bolt', f' key 0 {P(*cam)} {P(*hb)} 30', f' key 7 {P(cam[0] - fx * .3, cam[1], cam[2] - fz * .3)} {P(*hb)} 27.5'])   # TR2-B: 7 s, the slate's inset holds it

# ---------------------------------------------------------------- write
HEAD = {'town': ['new', 'wait 1', 'hud 0', 'quality 3', 'hour 23', 'wait 2'],
        'late': ['new', 'wait 1', f'load {LATE}', 'wait 3', 'hud 0', 'quality 3', 'hour 11', 'wait 2',
                 'tool ZapHoe', 'tool Scythe', 'tool Lasso', 'tool Magnet', 'tool WaterCannon', 'tool MoleBot', 'tool BoomBox',
                 'tool TornadoJar', 'tool ThunderRod', 'tool Tractor', 'maxall', 'ability']}
os.makedirs(OUT, exist_ok=True)
shots.sort(key=lambda s: s[1] == 'F04')   # TR2-B: F04 last (stable sort keeps the rest in order)
for lst in HEAD:
    L = HEAD[lst][:]
    for l, name, sec_, sec, purpose, pre, body in shots:
        if l != lst: continue
        L.append(f'# {name}: {purpose}')
        if l == 'town': L += ['tr2 power on', 'storm 0', 'clear']    # each shot starts from the same town
        else: L += ['storm 0', 'clear', 'fire 0', 'spin 0 0']
        sky = next((b.split()[1] for b in body if b.startswith(' sky ')), None)
        if sky and not any(b.startswith(' at -.4 hour') for b in body):   # the game's clock to match the look (lamps on at night only)
            L.append('hour ' + {'night': '23', 'morning': '10', 'dawn': '6.2', 'dusk': '19.3', 'moon': '23', 'golden': '20.6'}[sky])
        L += pre
        L.append(f'film {name} {sec}')
        L += body
        L.append('end')
    open(os.path.join(OUT, f'tr2_{lst}.txt'), 'w').write('\n'.join(L) + '\n')
json.dump([dict(name=name, list=l, section=s, seconds=sec, purpose=p) for l, name, s, sec, p, _, _ in shots],
          open(os.path.join(OUT, 'shots.json'), 'w'), indent=1)
print(f'{len(shots)} shots:', ', '.join(f'{lst} {sum(1 for s in shots if s[0] == lst)}' for lst in HEAD),
      f'| {sum(s[3] for s in shots):.0f} s of footage')
