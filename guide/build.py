"""Builds the strategy guide. See guide/README.md."""
import os, re, sys, math, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

SITE = 'nearbycoder.github.io/quadrillion-beets-2'
TITLE = 'Quadrillion Beets 2: Electric Beetaloo. The Complete Strategy Guide'

# ---- the areas, in the order the walkthrough visits them ---------------------------------------------------------
# key: (zone id, short name, kicker, colours: main, dark, light, sweep a, sweep b)
AREA = dict(
    allot=(0, 'Allotments', 'AREA 1', ('#12907f', '#07564b', '#dcf7f1', '#4fd6bf', '#ffd84a')),
    town=(-1, 'Beetsburg', 'THE TOWN', ('#d2321f', '#7d170b', '#ffe6df', '#ff7a58', '#ffc93c')),
    prairie=(1, 'Prairie', 'AREA 2', ('#c98a00', '#6e4a00', '#fff1cc', '#ffcf3a', '#9fd84a')),
    orchard=(2, 'Orchard', 'AREA 3', ('#4d9a12', '#2b5a05', '#ecf8d4', '#a8dc3c', '#ff8fb0')),
    bog=(3, 'Bog', 'AREA 4', ('#2f8a63', '#164e37', '#ddf5e8', '#6fd6a2', '#c6e04a')),
    woods=(12, 'Woods', 'OFF THE PATH', ('#5a7d1e', '#2f4708', '#edf5d8', '#9cc94a', '#e8c46a')),
    ridge=(4, 'Ridge', 'AREA 5', ('#1479c9', '#084677', '#ddf0ff', '#55bdfc', '#8fe0a0')),
    beach=(5, 'Beach', 'AREA 6', ('#0f9fb0', '#065763', '#d9f6f8', '#4fe0e6', '#ffd56a')),
    peaks=(6, 'Peaks', 'AREA 7', ('#4f6fc4', '#25397a', '#e4ebff', '#9bb6ff', '#e6f6ff')),
    canyon=(7, 'Canyon', 'AREA 8', ('#c9441c', '#76220a', '#ffe6da', '#ff8a52', '#ffcf4a')),
    underroot=(8, 'Underroot', 'DOWN BELOW', ('#6a35b8', '#3a1670', '#eee3ff', '#a678f0', '#37cfe0')),
    volt=(9, 'Volt Island', 'THE LAST LAND', ('#2b4fd6', '#14256e', '#e1e8ff', '#5f8bff', '#ffe04a')),
    cove=(10, 'Cove', 'SECRET', ('#8d6a0c', '#513b02', '#fff4cf', '#ffd54a', '#4fd6e6')),
    summit=(11, 'Summit', 'SECRET', ('#8d6a0c', '#513b02', '#fff4cf', '#ffd54a', '#bfe6ff')),
)
ORDER = list(AREA)
ZKEY = {v[0]: k for k, v in AREA.items()}
def NAME_OF(k): return 'Beetsburg' if k == 'town' else ZONES[AREA[k][0]]['title']
NAME = {k: NAME_OF(k) for k in AREA}
SHORT = {k: v[1] for k, v in AREA.items()}
COL = {k: v[3] for k, v in AREA.items()}
COL.update(intro=('#c8174f', '#7c0b31', '#ffe4ec', '#ff5d8f', '#ffc93c'), stones=('#7a2bd0', '#3d0f75', '#efe2ff', '#b07cff', '#5fd0ff'),
           tools=('#e0641a', '#7a3208', '#ffeadb', '#ff9e52', '#ffd84a'), full=('#b01284', '#640648', '#ffe1f5', '#ff79cd', '#ffd84a'), end=('#2b4fd6', '#14256e', '#e1e8ff', '#ff5fd2', '#ffe04a'))

pages, refs, OLD = [], {}, {}
def page(html, ch='intro', tab='', ref=None, title=None, bg=True, style='', chrome=True):
    i = len(pages) + 1
    if ref: refs[ref] = i
    c = COL[ch]
    side = 'left' if i % 2 == 0 else 'right'
    fur = (f'<div class="tab">{tab.upper()}</div><div class="foot">QUADRILLION BEETS 2 STRATEGY GUIDE</div><div class="no">{i}</div>' if chrome else '')
    pages.append(dict(title=title, html=f'<section class="page {side}" id="p{i}" style="--c:{c[0]};--d:{c[1]};--l:{c[2]};{f"background-image:url({paper(ch, c[3], c[4])});" if bg else ""}{style}">{html}{fur}</section>'))
def P(ref, word='page '): return f'<a class="pgref" href="#p{OLD.get(ref, 1)}">{word}{OLD.get(ref, "??")}</a>'
POSE = dict(cheer='bolt_f', point='bolt', map='bolt_l', lamp='bolt', shock='bolt_f')
def prof(pose, title, text, size=120, right=False, style=''):
    """Bolt on the radio, with a tip."""
    return f'<div class="prof {"r" if right else ""}" style="{style}"><img src="{cut(POSE.get(pose, pose))}" style="height:{size}px" alt="Bolt"><div class="tip"><h3>{title}</h3>{text}</div></div>'
def k(*s): return ' '.join(f'<span class="k">{x}</span>' for x in s)
def pk(*s): return ' '.join(f'<span class="k p">{x}</span>' for x in s)
def ph(name, w, h=None, cls='', crop=None, px=None, inner='', style=''):
    h = h or w * 9 / 16
    return f'<div class="ph {cls}" style="width:{w}px;height:{h:.0f}px;{style}"><img src="{pic(name, px or int(w * 2), crop, w / h)}" alt="">{inner}</div>'
def has(name): return any(os.path.exists(p) for p in (f'{B}shots/{name}.png', f'{B}shots/{name}.jpg', f'{ROOT}/guide/art/{name}.webp'))
def pin(c): return f'<i class="pin {c[0]}{" l" if len(c) > 2 else ""}">{c}</i>'
def pins(c): return f'<i class="pin s {c[0]}{" l" if len(c) > 2 else ""}">{c}</i>'

# ---- the island's shape, and which area every metre belongs to -----------------------------------------------------
_b = open(ROOT + '/game/Assets/Resources/World/world.bytes', 'rb').read()
_, _ver, X0, Z0, WW, HH = struct.unpack('<4siiiii', _b[:24])
_n = WW * HH
HEIGHT = np.frombuffer(_b, '<f4', _n, 24).reshape(HH, WW)
_o = 24 + 4 * _n + 2 * _n
_bc = struct.unpack('<i', _b[_o:_o + 4])[0]
ZMAP = np.frombuffer(_b, 'u1', _n, _o + 4 + _bc + 8 * _bc).reshape(HH, WW)
def zone_at(x, z):
    i, j = round(x) - X0, round(z) - Z0
    if not (0 <= i < WW and 0 <= j < HH): return -1
    v = int(ZMAP[j, i])
    return -1 if v == 255 else v
def ground(x, z):
    i, j = min(max(int(x) - X0, 0), WW - 1), min(max(int(z) - Z0, 0), HH - 1)
    return float(HEIGHT[j, i])
def area_of(x, z, y=0):
    """Which area a point is in: its zone, or for the town and the sea round the island, the nearest zone (the docks
    and the ship belong to the Beach) unless it is in Beetsburg itself."""
    if y < -25: return 'underroot'
    zid = zone_at(x, z)
    if zid >= 0 or math.hypot(x, z) < 62: return ZKEY.get(zid, 'town')
    for r in range(2, 80, 2):
        for a in range(0, 360, 10):
            v = zone_at(x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a)))
            if v >= 0 and v in ZKEY: return ZKEY[v]
    return 'town'

# ---- the game's data, grouped --------------------------------------------------------------------------------------
def prm(i): return {p['k']: p['v'] for p in i['p']}
BEETS = sum(f['count'] for f in FIELDS)
def flds(ch): return [f for f in FIELDS if f['zone'] == AREA[ch][0]]
def beets(ch): return sum(f['count'] for f in flds(ch))
REWARD = dict(speed='Movement +6%', harvest='Harvest speed +6%', income='Income +3%', power='Pull power +6%', propeller='A propeller', bigincome='Income +15%')
KEYNAME = ['Allotments key', 'Prairie key', 'Orchard key', 'Bog key', 'Ridge key', 'Beach key', 'Peaks key', 'Canyon key']
KEYPED = [prm(i) | dict(x=i['x'], y=i['y'], z=i['z']) for i in ITEMS if i['k'] == 'keyped']
KEYFIELD = {int(p['field']): int(p['gate']) for p in KEYPED if p.get('reward') == 'key' or p['field'] == '0'}
def reward(f):
    if f['id'] in KEYFIELD: return KEYNAME[KEYFIELD[f['id']]]
    return REWARD[f['reward']]
NPCS = {i['m'][3:].lower(): i for i in ITEMS if i['k'] == 'npc'}
SHOP = [dict(prm(i), x=i['x'], z=i['z']) for i in ITEMS if i['k'] == 'shop']
TOOLPICK = {prm(i)['tool']: i for i in ITEMS if i['k'] == 'pickup'}
GATES = {int(prm(i)['zone']): i for i in ITEMS if i['k'] == 'gate'}
STATIONS = META['stations']
LIFT = META['lift']
G = {g['id']: g for g in GROUPS}

# ---- landmarks for directions ---------------------------------------------------------------------------------------
LM = []
for i in ITEMS:
    m, x, z = i['m'], i['x'], i['z']
    nm = dict(Shed='the Shed', TownHall='town hall', CrashedTrain='the crashed train', BarnRuin='the old barn ruin', Lab="the Professor's lab", Docks='the docks',
              BaseCamp='base camp', Lighthouse='the lighthouse', PirateShip="the Captain's ship", Waterfall='the waterfall', GiantBeet='the giant beet',
              Beetaloo='the Beetaloo', Elevator='the mine lift', LiftRails='the lift', CiderPress='the cider press', Windpump='the big windpump', StormDrain='the storm drain').get(m)
    if i['k'] == 'gate': nm = f'the {SHORT[ZKEY[int(prm(i)["zone"])]]} gate'
    if not nm: nm = dict(Silo='the silo', SunkenShack='the sunken shack', MineEntrance='the old mine', FrozenFall='the frozen waterfall', MaintHut='the turbine hut',
                         RadioMast='the radio mast', Bandstand='the bandstand', ChargingDock="Bolt's dock", Substation='the substation', TreasureHoard='the treasure hoard',
                         Jukebox='the Shed', SeedBed='the seed beds').get(re.sub(r'\d+$', '', m))
    if nm == 'the seed beds' and any(l[0] == nm for l in LM): nm = None
    if m == 'Campfire' and x < 0: nm = 'the campfire'
    if nm: LM.append((nm, x, z))
for s in STATIONS: LM.append((f'{s["title"]} station', s['x'], s['z']))
for nk, i in NPCS.items():
    if nk in ('mother', 'captain', 'sven', 'dusty', 'prof'): LM.append((dict(mother="Mother Mandrake's willow", captain='the Captain', sven="Sven's camp", dusty='Dusty', prof='the Professor')[nk], i['x'], i['z']))
for p in KEYPED: LM.append(('the key pedestal' if p.get('reward') != 'propeller' else 'a propeller pedestal', p['x'], p['z']))
for i in ITEMS:
    if i['k'] == 'fountain': LM.append(('a fountain', i['x'], i['z']))
    if i['k'] == 'sell': LM.append(('a chute', i['x'], i['z']))
COMP = ['east', 'north-east', 'north', 'north-west', 'west', 'south-west', 'south', 'south-east']
def compass(dx, dz): return COMP[int(round(math.degrees(math.atan2(dz, dx)) / 45)) % 8]
def fr(f): return math.sqrt(f['count'] * .085) + 7
def where(x, y, z, ch, near=True):
    """Directions to a point, from the fields and landmarks round it."""
    zid = AREA[ch][0]
    out = []
    best, bd = None, 1e9
    for f in FIELDS:
        if zone_at(f['x'], f['z']) != zid and not (ch == 'underroot' and f['zone'] == 8): continue
        d = math.hypot(x - f['x'], z - f['z']) - fr(f)
        if d < bd: best, bd = f, d
    lm, ld = None, 1e9
    for nm, lx, lz in LM:
        if area_of(lx, lz, -50 if ch == 'underroot' else 0) != ch and ch not in ('cove', 'summit'): continue
        d = math.hypot(x - lx, z - lz)
        if d < ld: lm, ld = (nm, lx, lz), d
    if best and bd < -fr(best) * .45: out.append(f'in the middle of field {best["num"]}')
    elif best and bd < 0: out.append(f'in field {best["num"]}, on its {compass(x - best["x"], z - best["z"])} side')
    elif best and bd < 9 and not (lm and ld < 9): out.append(f'just off the {compass(x - best["x"], z - best["z"])} edge of field {best["num"]}')
    elif lm and ld < 6: out.append(f'right by {lm[0]}')
    elif lm and (not best or ld < bd + 25): out.append(f'{max(5, round(ld / 5) * 5)} m {compass(x - lm[1], z - lm[2])} of {lm[0]}')
    elif best: out.append(f'{max(5, round(bd / 5) * 5)} m {compass(x - best["x"], z - best["z"])} of field {best["num"]}')
    up = y - ground(x, z)
    if ch != 'underroot' and up > 3: out.append(f'{round(up)} m up')
    return ', '.join(out)

# ---- everything there is to find --------------------------------------------------------------------------------------
SETS = [('bobble', 'B', 'Bobblehead'), ('target', 'T', 'Target'), ('postcard', 'D', 'Postcard'), ('tape', 'M', 'Cassette'), ('seed', 'G', 'Golden seed'),
        ('buried', 'X', 'Buried treasure'), ('goat', 'Y', 'Goat'), ('chest', 'C', 'Chest'), ('coins', 'P', 'Coin pile'), ('juicebox', 'J', 'Juice box'),
        ('voltcell', 'V', 'Volt Cell'), ('snack', 'N', 'Picnic'), ('fountain', 'W', 'Fountain'), ('robot', 'R', 'Robot'), ('sell', 'S', 'Chute')]
LETTER = {s: l for s, l, _ in SETS}
DIALOG = json.load(open(ROOT + '/design/dialogue.json'))
BOBNAME = {re.sub(r'\W', '', n): n for n in DIALOG['bobbleheads']}
TAPES, CARDS = DIALOG['tapes'], DIALOG['postcards']
BUFFNAME = dict(giant='Giant', doublebag='Double Bag', zaphands='Zap Hands', overclock='Overclock', coinrain='Coin Rain',
                speed='Swift water', harvest='Wild water', income='Golden water', power='Strong water', luck='Lucky water')
BUFFDO = dict(giant='you grow three times as big, for 30 s', doublebag='carry twice as many beets, for 90 s', zaphands='every tug zaps the beets round it, for 45 s',
              overclock='every robot works twice as fast, for 60 s', coinrain='every beet you sell rains coins, for 60 s',
              speed='run 40% faster', harvest='harvest 40% faster', income='beets sell for 20% more', power='pull 40% harder', luck='coins hide in the beets you pull')
ALL = {}
for s, l, label in SETS:
    L = []
    for i in ITEMS:
        if i['k'] != s: continue
        p = prm(i)
        ch = ('town' if p['zone'] == '-1' else ZKEY[int(p['zone'])]) if s == 'sell' else area_of(i['x'], i['z'], i['y'])
        L.append(dict(set=s, x=i['x'], y=i['y'], z=i['z'], ch=ch, m=i['m'], p=p, label=label))
    L.sort(key=lambda d: (ORDER.index(d['ch']), -d['z'], d['x']))
    for k_, d in enumerate(L):
        d["n"] = k_ + 1
        d["code"] = f"{l}{k_ + 1}" if s not in ('sell', 'fountain', 'robot') else l
        d["shot"] = f"{s}{k_ + 1}"
        d['where'] = where(d['x'], d['y'], d['z'], d['ch'])
        p = d['p']
        d['name'] = (BOBNAME.get(d['m'].replace('Bobble_', ''), d['m'][7:]) if s == 'bobble' else CARDS[int(p['id'])]['title'] if s == 'postcard' else TAPES[int(p['id'])] if s == 'tape'
                     else BUFFNAME[p['buff']] if s in ('juicebox', 'fountain') else p.get('type', label) if s == 'robot' else label)
        d['coins'] = float(p.get('coins', p.get('cost', 0)) or 0)
        d['kind'] = 'balloon' if 'Balloon' in d['m'] else 'wall' if 'Wall' in d['m'] else 'post' if 'Post' in d['m'] else ''
    ALL[s] = L
def items(ch, *sets): return [d for s in sets for d in ALL[s] if d['ch'] == ch]
MAPTREASURE = [d for d in ALL['buried'] if d['p'].get('map') == '1']

# ---- Mandrakes, from Mandrake.cs ----------------------------------------------------------------------------------------
SHARE = [0, .3, .3, .3, .3, .3, .22, .55, .85]
def holds(z): return 4 if z == 9 else sum(1 for f in FIELDS if f['zone'] == z and f['count'] >= 2000)
def mark(z, k=0):
    tot = sum(f['count'] for f in FIELDS if f['zone'] == z)
    n = holds(z)
    a, b = (.08, .74) if z == 9 else (SHARE[z], .9)
    f = a if n <= 1 else a + (b - a) * min(k, n - 1) / (n - 1)
    return max(100, round(tot * f / 100) * 100)
STONELAND = [1, 2, 4, 3, 6, 8, 5, 7]
SOULS_NEED = sum(g['souls'] for g in GROUPS)
SOULS_HAVE = sum(holds(z) for z in range(1, 10)) + 10

# ---- page parts -------------------------------------------------------------------------------------------------------
def small(d, crop=(.5, .5, .8)):
    """A card with a photo, for something worth finding."""
    extra = f'<span class=w>{n(d["coins"])}</span>' if d['coins'] and d['set'] in ('buried',) else ''
    ring = '<i class="ring sm"></i>' if d['set'] in ('bobble', 'postcard', 'tape', 'seed') else ''
    img = f'<div class="pr"><img src="{pic(d["shot"], 380, crop, 4 / 3)}" alt="">{ring}</div>' if has(d['shot']) else f'<div class="noimg">{d["code"]}</div>'
    title = d['name'] if d['set'] in ('bobble', 'postcard', 'tape') else d['label'] + (f' ({d["kind"]})' if d['kind'] else '')
    return f'<div class="card mini">{pin(d["code"])}{extra}{img}<div class="t"><h3>{title}</h3>{d["where"][:1].upper() + d["where"][1:]}.</div></div>'
def dlist(ds):
    """Directions as a list, two columns."""
    def v(d):
        bits = {'chest': f'{n(d["coins"])} coins', 'coins': f'{n(d["coins"])} coins', 'juicebox': d['name'], 'voltcell': '', 'snack': ''}.get(d['set'], '')
        return f'<div>{pins(d["code"])}<span>{d["where"][:1].upper() + d["where"][1:]}{"." if not bits else f". <b>{bits}</b>"}</span></div>'
    return f'<div class="dl">{"".join(v(d) for d in ds)}</div>'
LEG = [('B', 'Bobblehead'), ('T', 'Target'), ('D', 'Postcard'), ('M', 'Cassette'), ('G', 'Golden seed'), ('X', 'Treasure'), ('Y', 'Goat'), ('C', 'Chest'), ('P', 'Coins'),
       ('J', 'Juice box'), ('V', 'Volt Cell'), ('N', 'Picnic'), ('K', 'Key or prize'), ('R', 'Robot'), ('S', 'Chute'), ('W', 'Fountain'), ('Q', 'Station'), ('H', 'Person'), ('L', 'Landmark')]
def area_pins(ch, more=()):
    out = []
    for s, l, _ in SETS:
        out += [(d['code'], d['x'], d['z']) for d in ALL[s] if d['ch'] == ch]
    zid = AREA[ch][0]
    out += [('Q', s['x'], s['z']) for s in STATIONS if s['zone'] == zid]
    out += [('K', p['x'], p['z']) for p in KEYPED if area_of(p['x'], p['z'], p['y']) == ch]
    return list(dict.fromkeys(out + list(more)))
def legend(ps, extra=()):
    have = {p[0][0] for p in ps}
    ex = {c for c, _ in extra}
    return '<div class="legend">' + ''.join(f'<span>{pins(c)}{t}</span>' for c, t in LEG if c in have and c not in ex) + ''.join(f'<span>{pins(c)}{t}</span>' for c, t in extra) + '</div>'
def ftable(ch):
    F = flds(ch)
    return ('<table><tr><th>Field</th><th class="r">Beets</th><th>Prize for clearing it</th></tr>' + ''.join(
        f'<tr><td><b>{f["num"]}</b></td><td class="r">{f["count"]:,}</td><td>{reward(f)}{" <b>(opens the next gate)</b>" if f["id"] in KEYFIELD else ""}</td></tr>' for f in F) + '</table>')
JOB = dict(Plucker='Pulls up beets', Collector='Packs loose beets into crates', Hauler='Takes crates to a chute', Drone='Collects and flies over anything')
def rtable(ch):
    R = items(ch, 'robot')
    S = sorted(d['coins'] for d in ALL['sell'] if d['ch'] == ch)
    rows = ''.join(f'<tr><td>{d["name"]}</td><td>{JOB[d["name"]]}</td><td class="r">{n(d["coins"])}</td></tr>' for d in R)
    paid = [n(x) for x in S if x]
    if S: rows += f'<tr><td>{"Chutes" if len(S) > 1 else "Chute"}</td><td>{len(S) - len(paid)} free{f", {len(paid)} to buy" if paid else ""}</td><td class="r">{" / ".join(paid) if paid else "&ndash;"}</td></tr>'
    return f'<table><tr><th>For sale</th><th>What it does</th><th class="r">Coins</th></tr>{rows}</table>'

def opener(ch, art, kicker, title, intro, steps, tip, facts, ref=None, size=66, top=470, ink=('#fff6c8', '#ffc21a'), pose='point', strip=(), crop=(.5, .5, 1)):
    f = ''.join(f'<div><b>{a}</b>{b}</div>' for a, b in facts)
    h = (len(steps) + 1) // 2
    ol = ''.join('<ol class="steps">' + ''.join(f'<li data-n="{o + i + 1}">{x}</li>' for i, x in enumerate(part)) + '</ol>' for o, part in ((0, steps[:h]), (h, steps[h:])))
    pics = ''.join(ph(a, 234, 128, crop=c, cls=t) for (a, c), t in zip(strip, ('tl', 'tr', 'tl')) if has(a))
    page(f'''<div style="position:absolute;inset:0 0 auto 0;height:{top}px;border-bottom:5px solid #2c0a18;background:url({pic(art, 1600, crop, 816 / top)}) center/cover"></div>
<div style="position:absolute;left:38px;top:{top - 40 - size * (title.count(chr(10)) + 1) * .95 - 26:.0f}px"><span class="kick">{kicker}</span>{T(title, size, *ink, rot=-2, tag="h1")}</div>
<div class="in" style="top:{top + 16}px"><div class="facts">{f}</div><p style="font-size:14px;line-height:1.36;margin:10px 0 11px">{intro}</p>
<div class="row" style="gap:22px">{ol}</div><div class="row" style="margin-top:4px;gap:13px">{pics}</div></div>
<div style="position:absolute;left:44px;right:52px;bottom:46px">{prof(pose, tip[0], tip[1], 112)}</div>''', ch, NAME.get(ch, title.replace('\n', ' ')), ref or ch, title.replace('\n', ' ').title())

def mappage(ch, title, more=(), labels=(), extra=(), tail='', mapname=None, w=736):
    ps = area_pins(ch, more)
    page(f'<div class="in">{T(title, 40, rot=-1)}<div style="margin:6px -4px 0">{pinmap(mapname or ch, ps, flds(ch), w, labels)}</div>{legend(ps, extra)}'
         f'<div class="row"><div class="f1">{ftable(ch) if flds(ch) else ""}</div><div class="f1">{rtable(ch)}</div></div>{tail}</div>', ch, NAME[ch], ch + '_map')

def findpage(ch, title, photo=('bobble', 'target', 'postcard', 'tape', 'seed', 'buried', 'goat'), rest=('chest', 'coins', 'juicebox', 'voltcell', 'snack'), tail='', ref=None):
    cards = [small(d) for d in items(ch, *photo)]
    page(f'''<div class="in">{T(title, 42, rot=-1)}<div class="grid {"g6" if len(cards) > 15 else "g5"}" style="margin-top:8px">{"".join(cards)}</div>
<div class="box" style="margin-top:10px;padding:9px 12px"><h3 style="margin-bottom:5px">Chests, coins, juice boxes, Volt Cells and picnics</h3>{dlist(items(ch, *rest))}</div>{tail}</div>''', ch, NAME[ch], ref or ch + '_finds')

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pages.py')).read())

def build():
    global OLD
    for _ in range(2):                                    # twice, so that every page knows the number of every other page
        OLD = dict(refs)
        pages.clear(); refs.clear()
        write()
    html = f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{TITLE}</title><link rel="stylesheet" href="../../guide/style.css"><body>' + ''.join(p['html'] for p in pages) + '</body></html>'
    open(B + 'guide.html', 'w').write(html)
    json.dump([(p['title'], i) for i, p in enumerate(pages) if p['title']], open(B + 'outline.json', 'w'))
    print(len(pages), 'pages' + (f', MISSING PICTURES: {" ".join(sorted(MISSING))}' if MISSING else ''))
if __name__ == '__main__': build()
