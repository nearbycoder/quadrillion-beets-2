# The words and the layout of every page. build.py runs this with everything from kit.py and build.py at hand.
COMPASS = ('<g transform="translate({x} {y})"><circle r="40" fill="#fff7e3" stroke="#2c0a18" stroke-width="3"/><circle r="33" fill="none" stroke="#c8174f" stroke-width="2"/><path d="M0-30 6-6 30 0 6 6 0 30-6 6-30 0-6-6Z" fill="#ffc93c" stroke="#2c0a18" stroke-width="2"/>'
           '<path d="M0-30 6-6 0 0Z" fill="#c8174f"/><path d="M0-30-6-6 0 0Z" fill="#ff5d8f"/><circle r="4" fill="#2c0a18"/><text y="-45" text-anchor="middle" style="font:400 20px Lilita" fill="#fff" stroke="#2c0a18" stroke-width="5" paint-order="stroke">N</text></g>')
SCRIPTS = ROOT + '/game/Assets/Scripts'
def code_has(pat):
    for d, _, fs in os.walk(SCRIPTS):
        if '/Dev' in d: continue
        for f in fs:
            if f.endswith('.cs') and re.search(pat, open(os.path.join(d, f)).read()): return True
    return False
MAGNET_OK = code_has(r'Add\("fixed_all_types"\)')                       # the flag the Professor waits for
FIGS_OK = any(i['k'] == 'figurine' for i in ITEMS)
CAVE_TARGETS_HIGH = [d for d in ALL['target'] if d['ch'] == 'underroot' and d['y'] > -20]
PRICE = next(u for g in GROUPS for u in g['ups'] if u['id'] == 'price')
UP = {u['id']: u for g in GROUPS for u in g['ups']}
def cost(*ids): return sum(sum(UP[i]['cost']) for i in ids)
def first(i, k): return n(sum(UP[i]['cost'][:k]))
TOOLS = [  # id, art, where it comes from, what it does
    ('Hand', 'tool_Hand', 'Yours from the start', 'Tug beets out one at a time. Buy <b>Hold to Pull</b> and just keep the button down.'),
    ('Pitchfork', 'tool_Pitchfork', 'The Shed, 90 coins', 'Stabs out a whole patch at once. The beets land loose: grab them with the other button. It digs up treasure too.'),
    ('Rake', 'tool_Rake', 'The Shed, 240 coins', 'Drags loose beets into a heap at your feet, ready for a robot or your bag.'),
    ('Vacuum', 'tool_Vacuum', 'The Shed, 600 coins', 'Sucks loose beets straight into your bag. With <b>Turbo Motor</b> it rips them out of the soil as well.'),
    ('Beacon', 'tool_Beacon', 'The Shed, 600 coins', 'Plant it in a field and your working robots come running to work round it.'),
    ('GustFan', 'tool_GustFan', 'The Shed, 900 coins', 'Hold the button to blow loose beets into a pile, or aim at a chute and blow them straight in.'),
    ('Launcher', 'tool_Launcher', 'The Shed, 1,600 coins', 'Fires beets that knock other beets out of the soil. The best way to hit a far target.'),
    ('Scythe', 'tool_Scythe', 'The Shed, 2,400 coins', 'Spins a full circle and loosens everything round you. It digs up treasure too.'),
    ('MoleBot', 'tool_MoleBot', 'The Shed, 4,000 coins', 'Sends a mole burrowing ahead, popping up every beet it passes. It digs up treasure too.'),
    ('Tractor', 'tool_Tractor', 'The Shed, 12,000 coins', 'Press the button or E to climb on and steer with the keys. It harvests a wide strip as you drive.'),
    ('Boomerang', 'tool_Boomerang', 'Lying in Wobbly Orchard, or under the giant beet', 'Cuts a long path out and back, and comes home to you while you walk.'),
    ('Airstrike', 'tool_Radio', 'Lying on Turbine Ridge, by the radio mast', 'Point at a field and press the button. A plane drops a line of bombs. Stand back.'),
    ('ZapHoe', 'tool_ZapHoe', 'Trix, once the Orchard gate is open', 'Swing at a beet and the lightning jumps along the row. It recharges by itself.'),
    ('WaterCannon', 'tool_WaterCannon', 'Captain Redbeard, the first time you meet', 'Hold the button to soak the soil: the beets float up out of it.'),
    ('BoomBox', 'tool_BoomBox', 'Bolt, once a Thunder Stone is awake', 'Put it down in a field and stand back for the drop. The bass shakes beets loose.'),
    ('TornadoJar', 'tool_TornadoJar', 'Sven, for bringing his three goats home', 'Uncorks a tornado that eats loose beets and spits them into the nearest chute.'),
    ('Lasso', 'tool_Lasso', 'Dusty, the first time you meet', 'Aim along a row: the loop yanks the whole row out. It catches Mandrakes too.'),
    ('Magnet', 'tool_Magnet', 'The Professor, once you have fixed a Plucker, a Collector and a Hauler', 'Hold the button to pull every loose beet and coin round you into your bag.'),
    ('Pogo', 'tool_Pogo', 'Lying on the Summit Patch', 'Hold the button to bounce. Every landing is a ground pound, and higher bounces hit harder.'),
    ('ThunderRod', 'tool_ThunderRod', 'Yours when the Storm Bridge rises', 'Calls lightning down in a line across the field. Storms and Battery Packs refill it.'),
]
TOOLREF = dict(Boomerang='orchard_map', Airstrike='ridge_map', ZapHoe='town', WaterCannon='beach', BoomBox='stones', TornadoJar='peaks', Lasso='canyon', Magnet='people', Pogo='summit', ThunderRod='stones')

def write():
    # ---- cover ------------------------------------------------------------------------------------------
    line = lambda t, x, y, size, rot=0, top='#ffffff', bot='#ffe04a', right=False: f'<div style="position:absolute;{"right" if right else "left"}:{x}px;top:{y}px">{T(t, size, top, bot, "#2a0b3c", "", rot, "div")}</div>'
    page(f'''<img src="{pic('cover_a', 1300, None, 816 / 1056, 1.06)}" alt="" style="position:absolute;inset:0;width:816px;height:1056px">
<div style="position:absolute;inset:0;background:linear-gradient(#1a0830cc,#1a083000 34%,#1a083000 62%,#1a0830dd)"></div>
<div style="position:absolute;left:0;right:0;top:0;height:30px;background:#2b4fd6;border-bottom:3px solid #2c0a18;color:#fff;font:400 14.5px/27px Lilita;letter-spacing:1.6px;display:flex;justify-content:space-between;padding:0 22px"><span>ISSUE 2</span><span style="color:#ffe86b">THE COMPLETE STRATEGY GUIDE &nbsp;&#9733;&nbsp; EVERY SECRET INSIDE</span><span>DECEMBER 2026</span></div>
<img src="../../game/Assets/Resources/Icons/logo.png" alt="Quadrillion Beets 2: Electric Beetaloo" style="position:absolute;left:58px;top:34px;width:700px">
{burst('ALL 20<br>TOOLS!', 128, '#ffde2e', '#2b4fd6', 12, 'right:16px;top:330px', fs=26)}
{line("TURN THE\nLIGHTS BACK ON!", 22, 382, 34, -4)}
<img src="{cut('bolt_f')}" alt="" style="position:absolute;right:-6px;bottom:96px;height:330px">
<img src="{cut('mandrake')}" alt="" style="position:absolute;left:34px;bottom:120px;height:150px;transform:rotate(-8deg)">
{line("100%", 190, 742, 78, -5, '#fff6c8', '#ffb800')}{line("COMPLETE!", 196, 812, 35, -5)}
<div style="position:absolute;left:0;right:0;bottom:0;height:104px;background:#1a0b2c;border-top:5px solid #ffd21f"></div>
<div style="position:absolute;left:24px;bottom:15px;color:#fff;font:400 17px/1.12 Lilita;letter-spacing:.4px"><span style="color:#ffe01a;font-size:30px">FIND THEM ALL!</span><br>30 bobbleheads &nbsp;&#9733;&nbsp; 40 targets &nbsp;&#9733;&nbsp; 50 chests &nbsp;&#9733;&nbsp; {len(AWARDS)} awards<br>All 8 Thunder Stones &nbsp;&#9733;&nbsp; Full-color maps of every land</div>
{barcode()}''', chrome=False, bg=False, title='Cover')

    # ---- welcome and contents ------------------------------------------------------------------------------
    toc = [('GET STARTED', 'intro', [('controls', 'Controls and the screen'), ('allot', 'Your first ten minutes'), ('island', 'The whole island'), ('road', 'The road to Volt Island'), ('tools', 'All 20 tools'), ('robots', 'Robots and Drones'), ('wild', 'Wild things in the soil'), ('money', 'Coins, water and souls'), ('people', 'Folk and their errands')]),
           ('THE WALKTHROUGH', 'ridge', [(c, NAME[c]) for c in ('town', 'prairie', 'orchard', 'bog', 'woods', 'ridge', 'beach', 'peaks', 'canyon', 'underroot')] + [('stones', 'The Thunder Stones'), ('volt', 'Volt Island'), ('ending', 'The big lever'), ('cove', "Smuggler's Cove"), ('summit', 'Summit Patch')]),
           ('THE 100% CLUB', 'full', [('keepsakes', 'Bobbleheads and keepsakes'), ('awards', f'All {len(AWARDS)} awards'), ('costs', 'Every upgrade and its price'), ('check', 'The big checklist'), ('plus', 'New game +')])]
    page(f'''<div class="in">{T("WELCOME, BEET\nIN BOOTS!", 56, rot=-2, tag="h1")}
<div style="margin:8px 0 16px">{prof('cheer', 'BOLT HERE. HELLO.', f"""<p>THREE NIGHTS AGO THE BIG ZAP HIT THE BEETALOO. EVERY VOLT IN THE GRID WENT INTO THE GROUND, AND THE GROUND GREW BEETS. <b>{BEETS:,} OF THEM.</b> I HAVE COUNTED THEM. TWICE.</p>
<p>This book takes you through all of it: which key opens which gate, where every bobblehead, target and chest is hidden, how to wake the eight Thunder Stones and how to switch the Beetaloo back on. Look for me when you want a shortcut. Skip the pages marked <b>SPOILER</b> if you like surprises.</p>""", 190)}</div>
<div class="grid g3" style="gap:12px">{"".join(f"""<div class="box" style="--c:{COL[c][0]};padding:0 0 6px;overflow:hidden"><h3 style="background:var(--c);color:#fff;padding:9px 13px 8px;border-bottom:3px solid #2c0a18">{t}</h3>{"".join(f'<a href="#p{OLD.get(r, 1)}" style="display:flex;justify-content:space-between;padding:3.4px 13px;font-size:12.6px;font-weight:900"><span>{w}</span><b style="font:400 14px/1.2 Lilita;color:var(--c)">{OLD.get(r, "")}</b></a>' for r, w in L)}</div>""" for t, c, L in toc)}</div>
<div class="box c" style="margin-top:14px"><h3>How to read the maps</h3><p style="margin-bottom:7px">North is always up. Every find has a code: the letter says what it is, the number which one. The same code is on the map, on the photo and in the checklist, and the numbers run in the order of this book.</p>
<div class="grid g4" style="gap:4px;font:400 12.5px/1.2 Lilita">{"".join(f'<span style="display:flex;gap:6px;align-items:center">{pins(c)}{t}</span>' for c, t in LEG)}</div></div></div>''', 'intro', 'START', 'welcome', 'Welcome')

    # ---- controls ---------------------------------------------------------------------------------------------
    rows = [('Walk and look', k('W', 'A', 'S', 'D') + ' and the mouse', pk('Left stick', 'Right stick')), ('Run', k('Shift'), 'Push ' + pk('Left stick') + ' all the way'), ('Jump', k('Space'), pk('A')),
            ('Use the tool in your hand', k('Left mouse button'), pk('RT')), ('Grab loose beets (any tool but your hands)', k('Right mouse button'), pk('LT')),
            ('Use: talk, sell, open, fix, pet, drink, dig', k('E'), pk('X')), ('Hold use: carry a robot', 'Hold ' + k('E'), 'Hold ' + pk('X')),
            ('Switch tools', k('1') + ' to ' + k('0') + ' or the wheel', pk('LB', 'RB')), ('Upgrade book', k('Tab'), pk('View')), ('Map', k('M'), pk('D-pad up')),
            ('Beet Vision (once you own it)', k('V'), pk('Y')), ('Pause, Scrapbook and settings', k('Esc'), pk('Menu'))]
    page(f'''<div class="in">{T("TAKE CONTROL", 56, rot=-2, tag="h1")}
<table style="margin:8px 0 12px;font-size:11.8px"><tr><th style="width:38%">Do this</th><th>Keyboard and mouse</th><th>Controller</th></tr>{"".join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>' for a, b, c in rows)}</table>
<div class="row" style="gap:14px;align-items:flex-start"><div class="tl" style="flex:none">{ph('s_hud', 420, 236, px=1100)}</div><div class="f1 box" style="padding:9px 12px"><h3>The screen</h3><p><b>Top left:</b> what to do next. Follow it and you can never get lost. A second line follows the Thunder Stones once the story starts.</p><p><b>Top:</b> the field you are standing in, its beets left and its prize.</p><p><b>Right:</b> coins, Beet Souls and how many upgrades you can afford. <b>Bottom:</b> your bag and your tools.</p></div></div>
<div class="row" style="gap:14px;margin-top:14px;align-items:flex-start"><div class="f1 box" style="padding:9px 12px"><h3>The book</h3><p>{k('Tab')} opens it. <b>Player</b>, <b>Tools</b> and <b>Robots</b> hold every upgrade, <b>Map</b> shows the island with its stations, <b>Guide</b> repeats every tip you have seen, and <b>Awards</b> counts your trophies. The <b>Scrapbook</b>, in the pause menu, keeps your bobbleheads, postcards, tapes and seeds.</p></div><div class="tr" style="flex:none">{ph('s_book', 360, 203, px=1000)}</div></div>
</div>''', 'intro', 'START', 'controls', 'Controls')

    # ---- the Allotments: first ten minutes -------------------------------------------------------------------
    keyp = next(p for p in KEYPED if p['field'] == '0')
    opener('allot', 'ch_allot', 'AREA 1  &#9733;  START HERE', 'YOUR FIRST\nTEN MINUTES', f'You wake up in a walled vegetable plot west of Beetsburg, with nothing but your hands, {beets("allot")} beets and Bolt on the radio. The line at the top left of the screen always says what to do next.',
           ['Aim at a beet and press the button. Every press is a tug, and a beet takes a few. Pull up five.', f'Take them to the <b>chute</b>, the funnel by the path, and press {k("E")}. A beet sells for a quarter of a coin.',
            f'Press {k("Tab")} and buy <b>Hold to Pull</b> for {first("hold", 1)} coin. Then <b>Bigger Bag</b>: its first three levels cost {first("bag", 3)} coins together.', f'Sell all {beets("allot")}. The <b>Allotments key</b> on its pedestal lights up. Take it.',
            'On the way, grab the bobblehead, the tape, the postcard, the Volt Cell, the chest and the coins.', 'Unlock the gate on the east side. Beetsburg is through it.'],
           ('THE BEDS BY THE WALL', 'Those twenty little plots are <b>seed beds</b>. Every golden seed you find on the island gets planted here, and grows a golden beet that pays out every sunrise.'),
           [(f'{beets("allot")}', 'BEETS'), ('1', 'FIELD'), ('1', 'BOBBLEHEAD'), ('1', 'TARGET'), ('1', 'CHEST'), ('20', 'SEED BEDS')], top=470, strip=(('s_hud', (.5, .5, 1)), ('s_seeds', None), ('s_train', None)), pose='cheer')
    ps = area_pins('allot')
    cards = [small(d) for d in items('allot', 'bobble', 'target', 'postcard', 'tape')]
    page(f'''<div class="in">{T("ALLOTMENTS MAP", 40, rot=-1)}<div style="margin:6px -4px 0">{pinmap('allot', ps, flds('allot'), 736, [('Seed beds', -88, -17, ''), ('Crashed train', -92, -46, ''), ('Gate to Beetsburg', -48, -24, 'background:#ffe86b')])}</div>{legend(ps)}
<div class="grid g4">{"".join(cards)}</div><div class="box" style="margin-top:10px;padding:9px 12px"><h3>Everything else here</h3>{dlist(items('allot', 'chest', 'coins', 'juicebox', 'voltcell', 'snack'))}</div>
<div class="row" style="margin-top:10px"><div class="f1">{ftable('allot')}</div><div class="f1 box c"><h3>The last beet</h3><p>One short? Walk the edges and look for leaves. In Beetsburg the <b>Rescue Lever</b> on the back wall inside the Shed sends every lost beet back to its field.</p></div></div></div>''', 'allot', NAME['allot'], 'allot_map')

    # ---- the island -------------------------------------------------------------------------------------------
    spots = dict(town=(0, 0), allot=(-75, -36), prairie=(175, 40), orchard=(60, 125), bog=(-100, 90), woods=(-128, -95), ridge=(-10, 245), beach=(10, -160),
                 peaks=(-250, 60), canyon=(200, -190), volt=(366, 10), cove=(-85, -228), summit=(-298, 0))
    lab = [(f'<a href="#p{OLD.get(c, 1)}">{SHORT[c]}<br><span style="color:{COL[c][0]}">p. {OLD.get(c, "")}</span></a>', x, z, 'font-size:11px') for c, (x, z) in spots.items()]
    lab.append((f'<a href="#p{OLD.get("underroot", 1)}">Lift down to<br>the Underroot <span style="color:{COL["underroot"][0]}">p. {OLD.get("underroot", "")}</span></a>', LIFT['x'] - 10, LIFT['z'] - 22, 'font-size:10.5px'))
    cols = [('bobble', 'Bobble&shy;heads'), ('target', 'Targets'), ('chest', 'Chests'), ('robot', 'Robots')]
    tot = [(c, NAME[c], beets(c), len(flds(c))) + tuple(len(items(c, s)) for s, _ in cols) for c in ORDER]
    page(f'''<div class="in">{T("THE WHOLE ISLAND", 58, rot=-2, tag="h1")}<div style="margin:6px -4px 10px">{pinmap('world', [], (), 736, lab, extra=COMPASS.format(x=690, y=62))}</div>
<table style="font-size:11.4px"><tr><th>Land</th><th class="r">Beets</th><th class="r">Fields</th>{"".join(f'<th class="r">{t}</th>' for _, t in cols)}<th class="r">Page</th></tr>
{"".join(f'<tr><td style="padding:3px 9px"><span style="display:inline-block;width:12px;height:12px;border-radius:50%;border:2px solid #2c0a18;background:{COL[c][0]};vertical-align:-2px;margin-right:7px"></span><b>{nm}</b></td>' + "".join(f'<td class="r" style="padding:3px 9px">{f"{v:,}" if v else "&ndash;"}</td>' for v in r) + f'<td class="r" style="padding:3px 9px">{P(c, "")}</td></tr>' for c, nm, *r in tot)}
<tr><td><b>TOTAL</b></td>{"".join(f'<td class="r"><b>{sum(t[j] for t in tot):,}</b></td>' for j in range(2, 8))}<td></td></tr></table></div>''', 'intro', 'START', 'island', 'The whole island')

    # ---- the road ---------------------------------------------------------------------------------------------
    road = [('allot', 'Allotments key', f'Sell all {beets("allot")} beets in the Allotments.', 'Beetsburg'),
            ('town', 'Prairie key', 'Free, on the pedestal by the door of the Shed.', 'Sugarbeet Prairie'),
            ('prairie', 'Orchard key', f'Clear Prairie field 3 ({flds("prairie")[2]["count"]:,} beets).', 'Wobbly Orchard'),
            ('orchard', 'Bog key', f'Clear Orchard field 3 ({flds("orchard")[2]["count"]:,}).', 'Soggy Bottom Bog'),
            ('bog', 'Ridge key', f'Clear Bog field 3 ({flds("bog")[2]["count"]:,}).', 'Turbine Ridge'),
            ('ridge', 'Beach key', f'Clear Ridge field 3 ({flds("ridge")[2]["count"]:,}).', 'Brine Beach'),
            ('beach', 'Peaks key', f'Clear Beach field 3 ({flds("beach")[2]["count"]:,}).', 'Frostbeet Peaks'),
            ('peaks', 'Canyon key', f'Clear Peaks field 2 ({flds("peaks")[1]["count"]:,}).', 'Borscht Canyon')]
    keys_need = beets('allot') + sum(f['count'] for f in FIELDS if f['id'] in KEYFIELD and f['zone'] > 0)
    gate_at = {0: 'east side of the Allotments', 1: 'east side of town', 2: 'north side of town', 3: 'north-west side of town', 4: 'north end of the Bog', 5: 'south side of town', 6: 'west end of the Bog', 7: 'east end of the Beach'}
    page(f'''<div class="in">{T("THE ROAD TO\nVOLT ISLAND", 52, rot=-2, tag="h1")}
<p class="lede" style="font-size:13px;margin:4px 0 8px;max-width:640px">Every gate has its own key, and every key but one comes from clearing one field. The rest of a land can wait. The gates open in this order:</p>
<table style="font-size:11.6px"><tr><th></th><th>Key</th><th>How to get it</th><th>Opens</th><th>Gate</th><th class="r">Page</th></tr>{"".join(f'<tr><td style="font:400 17px/1 Lilita;color:{COL[c][0]}">{i + 1}</td><td><b>{nm}</b></td><td>{tx}</td><td>{op}</td><td>{gate_at[i]}</td><td class="r">{P(c, "")}</td></tr>' for i, (c, nm, tx, op) in enumerate(road))}</table>
<div class="grid g3" style="margin-top:12px;gap:10px">{"".join(f'<div class="card" style="--c:{COL[c][0]}"><img src="{pic(a, 480, cr)}" alt=""><div class="t" style="font-size:11.4px"><h3 style="font-size:15px">{t}</h3>{x} {P(r)}</div></div>' for a, cr, c, r, t, x in (
        ('s_lift', None, 'underroot', 'underroot', 'The mine lift', f'On Turbine Ridge. Fixing it costs half the coins you carry, never less than 250 and never more than 2,500. It goes down to the Underroot.'),
        ('s_stones', None, 'stones', 'stones', 'Eight Thunder Stones', 'They ring the town square. Each wakes for a Mandrake from its own land. Wake all eight and the Storm Bridge rises.'),
        ('s_bridge', None, 'volt', 'volt', 'The Storm Bridge', 'From the east shore of the Prairie out to Volt Island. Light four pylons, clear the island and pull the lever.')))}</div>
<div style="margin-top:14px">{prof('point', 'IN A HURRY?', f'The eight keys need <b>{keys_need:,} beets</b> out of {BEETS:,}. The stones are another matter: a Mandrake only wakes once a good share of its land has been pulled up. See {P("wild")}.', 104)}</div></div>''', 'intro', 'START', 'road', 'The road to Volt Island')

    # ---- tools --------------------------------------------------------------------------------------------------
    def toolcard(t):
        i, art, src, text = t
        g = G[i]
        ref = TOOLREF.get(i)
        warn = ' <b style="color:#c8174f">(see page ' + str(OLD.get("people", "")) + ')</b>' if i == 'Magnet' and not MAGNET_OK else ''
        return f'''<div class="tool"><img src="{cut(art, 300)}" alt=""><div class="t"><h3>{g["name"]}</h3><div class="from">{src}{" &middot; " + P(ref) if ref and i != "Magnet" else ""}{warn}</div>{text}
<div class="ab"><b>{g["ability"]}</b> ({g["souls"]} soul{"s" if g["souls"] > 1 else ""}): {g["about"]}.</div></div></div>'''
    page(f'''<div class="in">{T("ALL 20 TOOLS", 52, rot=-2, tag="h1")}<p class="lede" style="font-size:12.4px;margin:2px 0 9px">Ten from the Shed, three lying about, and seven given by folk you help. Own all twenty for <b>Fully Stocked</b>. The purple line is the tool's <b>Beet Soul ability</b>: max out the tool's upgrades, then buy it with souls.</p>
<div class="grid g2" style="gap:8px">{"".join(toolcard(t) for t in TOOLS[:10])}</div></div>''', 'tools', 'TOOLS', 'tools', 'All 20 tools')
    page(f'''<div class="in"><div class="grid g2" style="gap:8px">{"".join(toolcard(t) for t in TOOLS[10:])}</div>
<div style="margin-top:12px">{prof('cheer', "BOLT'S SHOPPING LIST", f"""<p><b>1.</b> Pitchfork (90). <b>2.</b> Bigger Bag and <b>Better Prices</b>, every level, as soon as you can: it pays on every beet from then on. <b>3.</b> The Prairie robots. <b>4.</b> Vacuum, then Launcher. <b>5.</b> Save for the Tractor: 12,000 coins of pure joy.</p>""", 120)}</div></div>''', 'tools', 'TOOLS')

    # ---- robots ---------------------------------------------------------------------------------------------------
    rb = [('plucker', 'PLUCKERS', '#e0641a', 'Pull beets out of the ground and leave them lying there.'), ('collector', 'COLLECTORS', '#1769d2', 'Sweep up loose beets and pack them into crates.'),
          ('hauler', 'HAULERS', '#4d9a12', 'Carry crates to the nearest chute you own and sell them.'), ('drone', 'DRONES', '#6a35b8', 'Collect beets and fly them home, over walls, cliffs and water.')]
    nrob = {t: sum(1 for d in ALL['robot'] if d['name'] == t) for t in JOB}
    props = [f'{SHORT[ZKEY[f["zone"]]]} {f["num"]}' for f in FIELDS if f['reward'] == 'propeller' and f['id'] not in KEYFIELD]
    page(f'''<div class="in">{T("ROBOTS AND DRONES", 52, rot=-2, tag="h1")}{burst(f'FIX ALL<br>{len(ALL["robot"])}!', 112, rot=9, style='right:0;top:-8px')}
<p class="lede" style="font-size:13px;margin:2px 0 10px;max-width:560px">{len(ALL["robot"])} broken robots wait round the island. Pay once and each works for you for good, even while you are somewhere else.</p>
<div class="grid g4" style="gap:10px">{"".join(f"""<div class="box" style="--c:{c};padding:6px 9px 9px;text-align:center"><img src="{cut(a, 360)}" style="height:118px" alt=""><h3 style="font-size:19px">{t}</h3><p style="font-size:11.4px">{x}</p><p style="font:400 12px Lilita;color:var(--c);margin-top:3px">{nrob[t.title()[:-1]]} on the island</p></div>""" for a, t, c, x in rb)}</div>
<div class="row" style="margin:11px 0"><div class="tl" style="flex:none">{ph('s_robots', 330, 186)}</div><div class="f1 box c"><h3>Build a crew</h3><p>One of each in the same land: one pulls, one packs, one sells. The Prairie has that trio for {n(sum(d["coins"] for d in items("prairie", "robot")))} coins, and every land after it has its own.</p><p><b>Propellers</b> sit on the pedestals of {", ".join(props[:-1])} and {props[-1]}. Take one, walk up to a robot and press use: it flies from then on. Drones fly from the start.</p></div></div>
<div class="row"><div class="box f1"><h3>Pet, carry, annoy</h3><p>Press use to pet a working robot. Hold it to pick the robot up and carry it to another field. Pet one <b>more than six times in a row</b> and it sulks: that is the <b>Personal Space</b> award.</p></div>
<div class="box f1"><h3>Make them hurry</h3><p>The <b>Robo-Beacon</b> calls robots to you. An <b>Overclock</b> juice box makes every robot work twice as fast for a minute, and sharing a <b>picnic</b> with a robot cheers it into working faster for a while.</p></div>
<div class="box f1"><h3>Volt Cells</h3><p>Forty little batteries lie about. The <b>Professor</b> on Turbine Ridge collects them: bring him ten and he builds the power packs Drones run on. No Drone can be fixed until then. Find all forty for <b>Battery Included</b>.</p></div></div></div>''', 'intro', 'START', 'robots', 'Robots and Drones')

    # ---- wild things ----------------------------------------------------------------------------------------------
    mt = ''.join(f'<tr><td><b>{NAME[ZKEY[z]]}</b></td><td class="r">{holds(z)}</td><td>{" &middot; ".join(f"{mark(z, i):,}" for i in range(holds(z)))}</td><td class="r">{sum(f["count"] for f in FIELDS if f["zone"] == z):,}</td></tr>' for z in (1, 2, 3, 4, 5, 6, 7, 8, 9))
    page(f'''<div class="in">{T("WILD THINGS IN THE SOIL", 48, rot=-2, tag="h1")}
<div class="box" style="display:flex;gap:12px;align-items:center;margin-top:8px;padding:10px 14px"><img src="{cut('mandrake', 400)}" style="height:170px;flex:none" alt=""><div class="f1" style="font-size:12.2px">{T("MANDRAKES", 30, rot=-1, edge='')}<p>Once the Orchard gate is open, every farm land grows Mandrakes. Pull up enough of a land and one bursts out screaming and runs. Chase it: after about <b>16 seconds</b> with you behind it, it tires. Press use to grab it. The <b>Lasso</b> catches one from a distance.</p><p>Each land's first Mandrake is for its own <b>Thunder Stone</b> ({P("stones")}); the rest are spares, and any awake stone takes a spare for a <b>Beet Soul</b>. Volt Island wakes four for its pylons.</p></div></div>
<table style="margin-top:9px;font-size:11.2px"><tr><th>Land</th><th class="r">Mandrakes</th><th>Each wakes once you have pulled up this many of the land's beets</th><th class="r">Land total</th></tr>{mt}</table>
<div class="grid g3" style="margin-top:10px;gap:10px">
<div class="box" style="padding:9px 12px"><img src="{cut('boombeet', 300)}" style="height:64px;float:right" alt=""><h3>Boom beets</h3><p style="font-size:11.6px">From the Orchard on, now and then a beet comes up with a lit fuse and hops after you. <b>Pull the fuse</b> with use, or run and let it dig up the beets round it. Both are awards.</p></div>
<div class="box" style="padding:9px 12px"><img src="{cut('c_goldbeet', 300)}" style="height:64px;float:right" alt=""><h3>Golden beets</h3><p style="font-size:11.6px">About one beet in 4,000 is golden, and a new handful is picked every sunrise. One pays <b>a hundred beets' worth</b> the moment it leaves the ground.</p></div>
<div class="box" style="padding:9px 12px"><img src="{cut('giantbeet', 300)}" style="height:64px;float:right" alt=""><h3>The giant beet</h3><p style="font-size:11.6px">On the tallest mesa in Borscht Canyon. Keep heaving: under it are <b>500 coins</b> and the <b>Boomerang</b>, and Dusty pays 40,000 more. {P("canyon")}</p></div></div>
<div class="row" style="margin-top:10px;align-items:center"><div class="tl" style="flex:none">{ph('s_storm', 300, 169)}</div><div class="f1 box"><h3>Storms and lightning beets</h3><p>Now and then the sky turns. Lightning knocks beets loose and leaves <b>crackling beets</b> behind: grab one for coins, and it refills the Zap Hoe and the Thunder Rod. Catching one is the <b>Bottled Lightning</b> award. At night the beets glow, the robots keep working and the fountains sleep.</p></div></div></div>''', 'intro', 'START', 'wild', 'Wild things in the soil')

    # ---- money ------------------------------------------------------------------------------------------------------
    loot = sum(d['coins'] for d in ALL['chest']) + sum(d['coins'] for d in ALL['coins']) + sum(d['coins'] for d in ALL['buried'])
    kinds = {}
    for d in ALL['fountain']: kinds.setdefault(d['p']['buff'], []).append(SHORT[d['ch']])
    fo = ''.join(f'<tr><td><b>{BUFFNAME[b]}</b></td><td>{BUFFDO[b]}</td><td>{", ".join(v)}</td></tr>' for b, v in kinds.items())
    jb = ''.join(f'<div style="display:flex;gap:7px;align-items:center"><img src="../../game/Assets/Resources/Icons/c_juice_{b}.png" style="width:34px" alt=""><span><b>{BUFFNAME[b]}</b>: {BUFFDO[b]}.</span></div>' for b in ('giant', 'doublebag', 'zaphands', 'overclock', 'coinrain'))
    ab = sum(g['souls'] for g in GROUPS)
    page(f'''<div class="in">{T("COINS, WATER, SOULS", 50, rot=-2, tag="h1")}
<div class="row" style="margin-top:8px"><div class="box f1" style="--c:#b36b00"><h3>What a beet is worth</h3><p style="display:flex;gap:4px;margin:4px 0 7px">{"".join(f'<span style="flex:1;text-align:center;background:#ffd21f;border:2px solid #2c0a18;border-radius:8px;font:400 13px/1 Lilita;padding:6px 0">{v:.2f}</span>' for v in PRICE["v"])}</p><p>The price per beet at each level of <b>Better Prices</b>. Golden water adds 20%, and every field that pays income adds 3% more.</p></div>
<div class="box f1" style="--c:#b36b00"><h3>Money lying around</h3><p>The {len(ALL["chest"])} chests, {len(ALL["coins"])} coin piles and {len(ALL["buried"])} buried treasures hold <b>{n(loot)} coins</b>. Targets pay 25 each. Errands pay far more: the Mayor alone hands out 55,500 ({P("people")}).</p></div></div>
<div style="--c:#1479c9;--l:#ddf0ff;margin-top:10px">{T("FOUNTAINS", 28, rot=-1, edge='')}<table style="font-size:11.4px"><tr><th>Water</th><th>For a minute or more</th><th>Where</th></tr>{fo}</table><p style="margin:5px 4px 0;font-size:11.6px">Drinking empties a fountain for a few minutes, and they all sleep at night. <b>Long Drink</b> makes the water last up to four minutes. Drink all five kinds for <b>Tasting Notes</b>.</p></div>
<div class="box" style="margin-top:10px;--c:#e0641a"><h3>Juice boxes</h3><div class="grid g2" style="gap:4px 14px;font-size:11.4px">{jb}<div style="font-size:11.4px">There are {len(ALL["juicebox"])}, floating where you can see them. They come back every day.</div></div></div>
<div style="--c:#6a35b8;--l:#eee3ff;margin-top:10px" class="box c"><h3>Beet Souls</h3><p>Every Mandrake you offer to a stone or a pylon is a soul ({SOULS_HAVE - 10}), every fifth target is one more, and the last target three more: <b>{SOULS_HAVE} in all</b>. Every soul ability in the game together costs <b>{ab}</b>, so you can have nearly all of them. Abilities are bought in the book once a tool's upgrades are maxed; the list is on {P("tools")}.</p></div></div>''', 'intro', 'START', 'money', 'Coins, water and souls')

    # ---- people ------------------------------------------------------------------------------------------------------
    ppl = [('mayor', 'Mayor Puddleworth', 'Town Hall, Beetsburg', 'Lost thirty bobbleheads in the Big Zap. Talk to him after you find <b>10</b> (500 coins), <b>20</b> (5,000) and <b>all 30</b> (50,000, and a golden statue).'),
           ('tilly', 'Tilly Turnip', 'The Shed, Beetsburg', 'Sells ten tools and hands you the Prairie key. The <b>jukebox</b> in the Shed plays every tape you find.'),
           ('trix', 'Trix Volt', 'The substation, Beetsburg', 'The plan: wake the stones, cross the bridge, light the pylons. Gives you the <b>Zap Hoe</b> once the Orchard gate is open.'),
           ('bolt', 'Bolt', 'His dock in the square', 'On the radio the whole game. Once you have met Mother Mandrake and woken a stone, he gives you the <b>Boom Box</b>.'),
           ('mother', 'Mother Mandrake', 'Under the big willow, Bog', 'Knows how the Thunder Stones wake. Talk to her before your first stone.'),
           ('prof', 'Professor Kohlrabi', 'His lab, Turbine Ridge', 'Collects Volt Cells. Promises the <b>Magnet</b> once you have fixed a Plucker, a Collector and a Hauler.'),
           ('captain', 'Captain Redbeard', 'The docks, Brine Beach', 'Gives you the <b>Water Cannon</b> and a map with three X\'s. Dig up all three for <b>20,000 coins</b> and a secret.'),
           ('sven', 'Sven Swede', 'Base camp, Frostbeet Peaks', 'Push his three goats back to the pen at his camp and he gives you the <b>Tornado Jar</b>.'),
           ('dusty', 'Dusty Rhubarb', 'Borscht Canyon', 'Gives you the <b>Lasso</b>. Pull up the giant beet and come back for <b>40,000 coins</b>.'),
           ('dj', 'DJ Shallot', 'Volt Island', 'Waiting for the lights to come back on, so the party can start.')]
    magnet = '' if MAGNET_OK else f'<div class="box" style="margin-top:9px;border-color:#c8174f;background:#ffe9ef;padding:8px 12px"><h3 style="color:#c8174f">A word about the Magnet</h3><p style="font-size:11.6px">In this version of the game the Professor never actually hands it over: the flag he waits for is never set. Until a patch fixes it, the Magnet, <b>Magnetic Personality</b>, <b>Fully Stocked</b> and <b>Fully Charged</b> are out of reach.</p></div>'
    page(f'''<div class="in">{T("FOLK AND THEIR ERRANDS", 48, rot=-2, tag="h1")}<p class="lede" style="font-size:12.6px;margin:2px 0 9px">Press {k("E")} by anyone to talk. Talk to all of them for <b>People Person</b>. Most have something for you.</p>
<div class="grid g2" style="gap:8px">{"".join(f'<div class="npc"><img src="{cut(a, 300)}" alt=""><div class="t"><h3 style="font-size:16px">{nm}</h3><div style="font:400 11.5px/1.2 Lilita;color:#8a5a10;margin-bottom:2px">{w}</div>{x}</div></div>' for a, nm, w, x in ppl)}</div>{magnet}</div>''', 'intro', 'START', 'people', 'Folk and their errands')

    # ---- Beetsburg ------------------------------------------------------------------------------------------------------
    opener('town', 'ch_town', 'THE MIDDLE OF EVERYTHING', 'BEETSBURG', 'A seaside town with no electricity, eight humming stones in the square and beets coming up through the cobbles. Nothing grows here for you, but you will pass through more than anywhere else.',
           ['Bolt waits at his dock in the middle of the square. Say hello.', 'Find the <b>Mayor</b> at Town Hall, north of the square. He wants his bobbleheads back.', 'Walk to the <b>Shed</b> on the north-east side. Tilly sells tools, and the <b>Prairie key</b> is free on the pedestal by the door.',
            'Buy the <b>Pitchfork</b> for 90 as soon as you have it.', 'Meet <b>Trix</b> at the substation, south-east of the square. She has a plan.', 'Take the Prairie key to the <b>east gate</b>.'],
           ('BEET RAIL', 'Beetsburg Central is south-west of the square. Every land you reach gets a station: walk up to a platform once and it joins the line. Stations also sell <b>Battery Packs</b> for the Zap Hoe and the Thunder Rod.'),
           [('5', 'GATES'), ('8', 'STONES'), ('2', 'FOUNTAINS'), ('3', 'POSTCARDS'), ('1', 'BOBBLEHEAD'), ('1', 'CHUTE')], top=490, strip=(('s_shed', None), ('s_hall', None), ('s_stones', None)))
    gates = [(GATES[z]['x'], GATES[z]['z'], t) for z, t in ((0, 'Allotments'), (1, 'Prairie'), (2, 'Orchard'), (3, 'Bog'), (5, 'Beach'))]
    off = {'Allotments': (-6, -6), 'Prairie': (5, -7), 'Orchard': (5, 6), 'Bog': (-6, 6), 'Beach': (0, 7)}
    ps = area_pins('town', [('H', NPCS[x]['x'], NPCS[x]['z']) for x in ('bolt', 'mayor', 'tilly', 'trix')])
    cards = [small(d) for d in items('town', 'bobble', 'target', 'postcard', 'tape')]
    page(f'''<div class="in">{T("BEETSBURG MAP", 40, rot=-1)}<div style="margin:6px -4px 0">{pinmap('town', ps, (), 736, [(f'to the {t}', x + off[t][0], z + off[t][1], 'font-size:11px;background:#ffe86b') for x, z, t in gates] + [('The Shed', 33, 26, ''), ('Town Hall', -10, 42, ''), ('Substation', 27, -28, ''), ('Station', -24, -34, ''), ('Bandstand', -34, 12, '')])}</div>{legend(ps)}
<div class="grid g6">{"".join(cards)}</div><div class="box" style="margin-top:10px;padding:9px 12px"><h3>Everything else in town</h3>{dlist(items('town', 'chest', 'coins', 'juicebox', 'snack', 'fountain'))}</div></div>''', 'town', NAME['town'], 'town_map')
    shop = ''.join(f'<tr><td><b>{G[s["tool"]]["name"]}</b></td><td class="r">{n(float(s["price"]))}</td></tr>' for s in SHOP)
    page(f'''<div class="in">{T("AROUND TOWN", 44, rot=-1)}
<div class="row" style="margin-top:8px;align-items:flex-start"><div class="f1"><table style="font-size:11.6px"><tr><th>The Shed sells</th><th class="r">Coins</th></tr>{shop}<tr><td><b>All ten</b></td><td class="r"><b>{n(sum(float(s["price"]) for s in SHOP))}</b></td></tr></table></div>
<div class="col f1"><div class="tr">{ph('s_jukebox', 340, 170)}</div><div class="box"><h3>The jukebox</h3><p>In the Shed. Every cassette you find is a song it can play. Play one for <b>Press Play</b>.</p></div></div></div>
<div class="row" style="margin-top:12px"><div class="box f1"><h3>Town Hall</h3><p>The two cases on the porch, either side of the door, hold the Mayor's thirty bobbleheads. Every one you pick up goes straight into them.</p></div><div class="box f1"><h3>The Rescue Lever</h3><p>On the back wall inside the Shed, under the Replant sign. It sends lost beets back to their fields: pull it when a field is one beet short.</p></div><div class="box f1"><h3>The storm drain</h3><p>In the middle of the square, ringed by the eight Thunder Stones. Something very old lives under it.</p></div></div>
<div class="row" style="margin-top:12px;align-items:center"><div class="tl" style="flex:none">{ph('s_square', 360, 203)}</div><div class="f1 box c"><h3>Which stone is which</h3><p>Each stone faces its own land and wants a Mandrake from it. Walk up to a stone and it tells you which land it wants. More on {P("stones")}.</p></div></div>
<div style="margin-top:14px">{prof('lamp', 'MONEY FOR NOTHING', f'The square has a free chute on its east side, on the way to the Prairie gate, so you never need to carry a bag far. Sprint is worth maxing early ({n(cost("sprint"))} coins): you will walk further than any beet alive.', 110)}</div></div>''', 'town', NAME['town'])

    # ---- the lands -------------------------------------------------------------------------------------------------------
    def facts(ch, last=None):
        f = [(f'{beets(ch):,}', 'BEETS'), (str(len(flds(ch))), 'FIELDS'), (str(len(items(ch, 'bobble'))), 'BOBBLEHEADS'), (str(len(items(ch, 'target'))), 'TARGETS'), (str(len(items(ch, 'chest'))), 'CHESTS')]
        z = AREA[ch][0]
        f.append(last or ((str(holds(z)), 'MANDRAKES') if 1 <= z <= 9 else ('', '')))
        return f
    def mtip(ch):
        z = AREA[ch][0]
        return f'Mandrakes here wake after <b>{" / ".join(f"{mark(z, i):,}" for i in range(holds(z)))}</b> of its beets are pulled.' if 1 <= z <= 9 else ''
    def kp(field):
        p = next(p for p in KEYPED if p['field'] == str(field))
        return ('K', p['x'], p['z'])
    def lm(ch, *names):
        out = []
        for nm, x, z in LM:
            if any(nm == q[0] for q in names):
                q = next(q for q in names if q[0] == nm)
                out.append((q[1], x + q[2], z + q[3], 'font-size:10.5px'))
        return out
    def gl(z, text, dx=0, dz=0): return (text, GATES[z]['x'] + dx, GATES[z]['z'] + dz, 'font-size:10.5px;background:#ffe86b')

    # Prairie
    pf = flds('prairie')
    opener('prairie', 'ch_prairie', AREA['prairie'][2], 'SUGARBEET\nPRAIRIE', 'Flat, wide and gold, with six fields, an old barn and a windpump. This is where you stop being a beet who pulls beets and start being a beet who owns robots.',
           [f'Fix the <b>Collector</b> (150), the <b>Plucker</b> (220) and the <b>Hauler</b> (320). Together they work the Prairie while you do something else.', 'Walk up to <b>Prairie Halt</b> by the gate so the Beet Rail knows it.',
            f'Clear <b>field 3</b> ({pf[2]["count"]:,}) for the <b>Orchard key</b>. Its pedestal is on the field\'s west side.', 'Fields 1 and 2 pay movement and harvest speed: worth clearing on the way.',
            f'Field 6, far out east, pays a <b>propeller</b>. Give it to the hauler.', 'Remember the east shore. When the stones wake, the <b>Storm Bridge</b> rises there.'],
           ('ONE CHUTE IS FREE', 'Four chutes, and the one nearest the gate costs nothing. Buy the one by field 3 (60) next: your hauler always heads for the nearest chute you own.'),
           facts('prairie'), strip=(('ch_prairie_b', None), ('s_robots', None), ('bobble3', (.5, .55, .7))))
    mappage('prairie', 'PRAIRIE MAP', [kp(3), kp(6)], [gl(1, 'from town', -8, 10)] + lm('prairie', ('the old barn ruin', 'Barn ruin', 0, 9), ('the big windpump', 'Windpump', 0, 8), ('the silo', 'Silo', 6, 6)) + [('Storm Bridge', 270, 22, 'font-size:10.5px;background:#bfe6ff')],
            tail=f'<div style="margin-top:10px">{prof("map", "MANDRAKES, LATER", mtip("prairie") + " They start once the Orchard gate is open, so come back when the story sends you.", 96)}</div>')
    findpage('prairie', 'PRAIRIE FINDS')

    # Orchard
    of = flds('orchard')
    bm = TOOLPICK['Boomerang']
    opener('orchard', 'ch_orchard', AREA['orchard'][2], 'WOBBLY\nORCHARD', 'Crooked apple trees, a cider press and five fields tucked between them. The story starts here: open this gate and the Mandrakes begin to wake all over the island.',
           ['Go back to town and see <b>Trix</b>. Opening the Orchard gate earns you the <b>Zap Hoe</b>.', f'The <b>Boomerang</b> lies {where(bm["x"], bm["y"], bm["z"], "orchard")}. Free!',
            f'Clear <b>field 3</b> ({of[2]["count"]:,}) for the <b>Bog key</b>.', 'Fix the three robots here and buy a second chute.', 'Watch for lit fuses: <b>boom beets</b> start in the Orchard.',
            'Pull up enough of the Orchard and its first <b>Mandrake</b> wakes. Catch it for the Orchard stone.'],
           ('A SCREAM IN THE TREES', f'{mtip("orchard")} The first one is for the Orchard Stone in the square. Not sure what to do with it? Mother Mandrake in the Bog explains.'),
           facts('orchard'), strip=(('ch_orchard_b', None), ('s_cider', None), ('s_mandrake', None)))
    mappage('orchard', 'ORCHARD MAP', [kp(9), ('L', bm['x'], bm['z'])], [gl(2, 'from town', 0, -8)] + lm('orchard', ('the cider press', 'Cider press', 0, -7)), (('L', 'Boomerang'),),
            tail=f'<div style="margin-top:10px">{prof("point", "FIELD ORDER", "Movement and harvest speed first (fields 1 and 2), then the key. The speed prizes make every field after them quicker.", 96)}</div>')
    findpage('orchard', 'ORCHARD FINDS')

    # Bog
    bf = flds('bog')
    opener('bog', 'ch_bog', AREA['bog'][2], 'SOGGY\nBOTTOM BOG', 'Reeds, pools and a sunken shack. Under the big willow lives the oldest thing on the island, and she knows how to wake the Thunder Stones.',
           ['Find <b>Mother Mandrake</b> under the big willow on the west side and listen to her.', f'Clear <b>field 3</b> ({bf[2]["count"]:,}) for the <b>Ridge key</b>. The Ridge gate is at the north end of the Bog.',
            f'Field 2 ({bf[1]["count"]:,}) pays a <b>propeller</b>.', 'The <b>Peaks gate</b> is at the west end. You need the Peaks key from the Beach first.',
            'Walk south out of the Bog and you are in <b>Whispering Woods</b>. No gate, no fields, lots of finds.', 'Wake your first stone with an Orchard or Bog Mandrake, then see <b>Bolt</b> for the Boom Box.'],
           ('SHE SCREAMS. IT IS FINE.', 'Mother Mandrake screams when she says hello. Also on Tuesdays. Talking to her is what turns the story on in your goal list.'),
           facts('bog'), strip=(('s_willow', None), ('ch_bog_b', None), ('bobble9', (.5, .55, .7))))
    mappage('bog', 'BOG MAP', [kp(14), kp(13), ('H', NPCS['mother']['x'], NPCS['mother']['z'])], [gl(3, 'from town', 6, -8), gl(4, 'to the Ridge', 8, -8), gl(6, 'to the Peaks', 10, -6)] + lm('bog', ('the sunken shack', 'Sunken shack', 0, -7)) + [('to the Woods', -120, 2, 'font-size:10.5px')],
            tail=f'<div style="margin-top:10px">{prof("map", "MANDRAKES", mtip("bog"), 90)}</div>')
    findpage('bog', 'BOG FINDS')

    # Woods
    ps = area_pins('woods')
    page(f'''<div style="position:absolute;inset:0 0 auto 0;height:330px;border-bottom:5px solid #2c0a18;background:url({pic('ch_woods', 1600, None, 816 / 330)}) center/cover"></div>
<div style="position:absolute;left:38px;top:196px"><span class="kick">OFF THE PATH</span>{T("WHISPERING WOODS", 58, rot=-2, tag="h1")}</div>
<div class="in" style="top:346px"><div class="row"><div class="f1" style="font-size:12.8px"><p>Thick old forest between the Bog, the Beach and the Allotments wall. There is <b>no gate and not one field</b>, so most players walk past. Do not: the Woods hide {len(items("woods", "bobble"))} bobbleheads, {len(items("woods", "target"))} targets, {len(items("woods", "chest"))} chests, a woodcutter's campfire and one of the Captain's three treasures.</p><p style="margin-top:6px">Walk in from the <b>south side of the Bog</b>. The Beach side is walled off.</p></div>
<div style="flex:none;width:250px">{prof("lamp", "BRING A SPADE", "The treasure X here wants the Pitchfork, the Scythe or the Mole Bot.", 80)}</div></div>
<div style="margin:8px -4px 0">{pinmap('woods', ps, (), 736, lm('woods', ('the campfire', 'Campfire', 0, 7)) + [('from the Bog', -120, -6, 'font-size:10.5px;background:#ffe86b')])}</div>{legend(ps)}</div>''', 'woods', NAME['woods'], 'woods', 'Whispering Woods')
    findpage('woods', 'WOODS FINDS')

    # Ridge
    rf = flds('ridge')
    ar = TOOLPICK['Airstrike']
    opener('ridge', 'ch_ridge', AREA['ridge'][2], 'TURBINE\nRIDGE', 'A high, windy shelf of land with twelve wind turbines on it and none of them wired to anything. The Professor has his lab up here, and the mine lift goes down from its west end.',
           ['Climb from the Bog gate to <b>Ridge Top</b> station.', 'Visit <b>Professor Kohlrabi</b> in his lab on the north side.', f'Pick up the <b>Airstrike radio</b> {where(ar["x"], ar["y"], ar["z"], "ridge")}.',
            f'Clear <b>field 3</b> ({rf[2]["count"]:,}) for the <b>Beach key</b>. The Beach gate is on the south side of town.', 'Bring the Professor ten <b>Volt Cells</b>, then fix the first <b>Drone</b> here. It flies over the cliffs.',
            'At the west end, fix the <b>mine lift</b> and ride down to the Underroot when you are ready.'],
           ('BOMBS AWAY', 'Once you have the radio, stand above a field and call the plane down. The beets land loose, right next to your collector.'),
           facts('ridge'), strip=(('s_turbines', None), ('s_lab', None), ('s_lift', None)))
    mappage('ridge', 'RIDGE MAP', [kp(20), ('L', ar['x'], ar['z']), ('L', LIFT['x'], LIFT['z'])], [gl(4, 'from the Bog', 0, -9)] + lm('ridge', ("the Professor's lab", 'Lab', 0, 8), ('the turbine hut', 'Turbine hut', 0, 6)) + [('Mine lift', LIFT['x'] - 4, LIFT['z'] - 8, 'font-size:10.5px;background:#e8d9ff')], (('L', 'Radio, lift'),),
            tail=f'<div style="margin-top:10px">{prof("map", "MANDRAKES", mtip("ridge"), 90)}</div>')
    findpage('ridge', 'RIDGE FINDS')

    # Beach
    bf = flds('beach')
    opener('beach', 'ch_beach', AREA['beach'][2], 'BRINE BEACH', "Sand, sea, a lighthouse and a pirate ship parked on the docks. Somewhere behind the waterfall there is a cove that nobody talks about.",
           ['From the <b>south gate</b> of town, walk down to Brine Beach station.', 'Find <b>Captain Redbeard</b> by his ship. He gives you the <b>Water Cannon</b> and his treasure map.',
            f'Clear <b>field 3</b> ({bf[2]["count"]:,}) for the <b>Peaks key</b>. The Peaks gate is at the west end of the Bog.', f'Field 2 ({bf[1]["count"]:,}) pays a <b>propeller</b>.',
            'The <b>Canyon gate</b> is at the east end of the beach. You need the key from the Peaks.', 'Dig up the map\'s three X\'s: one here, one in the Woods and one in the Canyon.'],
           ('WHAT IS BEHIND THE WATERFALL?', f'Walk behind it and look for a slot in the rock. {P("cove")}, if you cannot wait.'),
           facts('beach'), strip=(('s_captain', None), ('s_lighthouse', None), ('s_waterfall', None)))
    mappage('beach', 'BEACH MAP', [kp(25), kp(24), ('H', NPCS['captain']['x'], NPCS['captain']['z'])], [gl(5, 'from town', 0, 8), gl(7, 'to the Canyon', 8, 8)] + lm('beach', ('the lighthouse', 'Lighthouse', 0, -8), ('the waterfall', 'Waterfall', -8, 6), ('the docks', 'Docks', 0, -7)),
            tail=f'<div style="margin-top:10px">{prof("map", "MANDRAKES", mtip("beach"), 90)}</div>')
    findpage('beach', 'BEACH FINDS')

    # Peaks
    pk_ = flds('peaks')
    opener('peaks', 'ch_peaks', AREA['peaks'][2], 'FROSTBEET\nPEAKS', 'Three snowy terraces climbing west, with ramps between them and a cone of rock on top. Sven runs a base camp at the bottom, and his goats have run off.',
           ['Through the <b>Peaks gate</b> at the west end of the Bog, to <b>Base Camp</b> station.', 'Talk to <b>Sven</b> at the camp. Then find his <b>three goats</b> and walk into each one to push it back to his pen.',
            'Bring all three home for the <b>Tornado Jar</b>.', f'Clear <b>field 2</b> ({pk_[1]["count"]:,}) for the <b>Canyon key</b>.',
            f'Field 5 ({pk_[4]["count"]:,}) pays a <b>propeller</b>.', 'Ramps lead up to each terrace. The narrow path round the cone on top leads to the <b>Summit Patch</b>.'],
           ('GOATS ARE STUBBORN', 'Push from behind and keep going: a goat only moves the way you shove it. Two are on the upper terraces, so bring the Pogo or Spring Boots if you have them.'),
           facts('peaks'), strip=(('s_sven', None), ('goat1', (.5, .55, .8)), ('ch_peaks_b', None)))
    mappage('peaks', 'PEAKS MAP', [kp(30), kp(33), ('H', NPCS['sven']['x'], NPCS['sven']['z'])], [gl(6, 'from the Bog', 10, 8)] + lm('peaks', ('the frozen waterfall', 'Frozen waterfall', 0, 8)) + [('Summit Patch', -298, 40, 'font-size:10.5px;background:#ffe86b')],
            tail=f'<div style="margin-top:10px">{prof("map", "MANDRAKES", mtip("peaks"), 90)}</div>')
    findpage('peaks', 'PEAKS FINDS')

    # Canyon
    cf = flds('canyon')
    opener('canyon', 'ch_canyon', AREA['canyon'][2], 'BORSCHT\nCANYON', 'Red rock, hot geysers, rope bridges and flat-topped mesas. It smells like soup. Dusty Rhubarb has been digging here for forty years.',
           ['Through the <b>Canyon gate</b> at the east end of the Beach, to <b>Canyon Junction</b>.', 'Meet <b>Dusty</b> for the <b>Lasso</b>.', 'Stand on a <b>geyser</b> when it rumbles: it throws you up. Each mesa has two at its foot.',
            'Ride one up the tallest mesa and heave out the <b>giant beet</b>. Then go back to Dusty for 40,000 coins.', f'Field 3 ({cf[2]["count"]:,}) pays a <b>propeller</b>.', 'Two of the Captain\'s treasures? One is here.'],
           ('THE BIG ONE', 'The giant beet takes a lot of heaves. Every level of <b>Grip</b> means fewer. Under it: 500 coins and the Boomerang, if you do not have it yet.'),
           facts('canyon'), strip=(('s_giant', None), ('s_geyser', None), ('s_dusty', None)))
    mappage('canyon', 'CANYON MAP', [kp(36), ('H', NPCS['dusty']['x'], NPCS['dusty']['z']), ('L', 152, -225)] + [('L', i['x'], i['z']) for i in ITEMS if i['k'] == 'geyser'], [gl(7, 'from the Beach', -6, 8)] + lm('canyon', ('the old mine', 'Old mine', 0, -7)) + [('Giant beet', 152, -213, 'font-size:10.5px;background:#ffe86b')], (('L', 'Geyser, giant beet'),),
            tail=f'<div style="margin-top:10px">{prof("map", "MANDRAKES", mtip("canyon") + " That is late: the Canyon stone is usually the last to wake.", 90)}</div>')
    findpage('canyon', 'CANYON FINDS')

    # Underroot
    uf = flds('underroot')
    high = f' In this version the three balloon targets here float above the cave roof, out of reach: <b>Sharpshooter</b> waits for a patch.' if CAVE_TARGETS_HIGH else ''
    opener('underroot', 'ch_underroot', AREA['underroot'][2], 'THE UNDERROOT', f'A purple cave under the sea, three fields of {beets("underroot"):,} beets glowing in the dark, and very little radio signal.',
           ['Fix the <b>mine lift</b> at the west end of Turbine Ridge. It costs half the coins you carry: between 250 and 2,500.', 'Ride it down. The ride itself is the <b>Going Down</b> award.',
            'Fix the three robots. A collector, a hauler and a plucker are all down here.', 'Drink the <b>wild water</b> before you start a field.',
            f'The Underroot Mandrake only wakes after <b>{mark(8, 0):,}</b> of its beets are up. Bring robots.', 'Ride the lift back up when you are done.'],
           ('NOTHING GETS OUT', 'The cave is round and closed, so a Mandrake down here cannot run far. The Underroot stone is in the square like the others.' + high),
           facts('underroot'), ink=('#f6e9ff', '#c193ff'), pose='lamp', strip=(('ch_underroot_b', None), ('s_lift', None), ('bobble25', (.5, .55, .7))))
    mappage('underroot', 'UNDERROOT MAP', [('L', LIFT['bx'], LIFT['bz'])], [('Lift up', LIFT['bx'], LIFT['bz'] + 10, 'font-size:10.5px;background:#e8d9ff')], (('L', 'The lift'),),
            tail=f'<div style="margin-top:10px">{prof("lamp", "WORTH THE TRIP", f"With Better Prices maxed the Underroot is worth {n(beets("underroot") * PRICE["v"][-1])} coins before bonuses. Buy the second chute: the walk back is longer than it looks in the dark.", 90)}</div>')
    findpage('underroot', 'UNDERROOT FINDS')

    # ---- the stones ---------------------------------------------------------------------------------------------------
    st = [i for i in ITEMS if i['k'] == 'stone']
    S, R = 300, 6.5
    def sp(x, z): return (S / 2 + x * R, S / 2 - z * R)
    ring = ''.join(f'<g transform="translate({sp(i["x"], i["z"])[0]:.0f} {sp(i["x"], i["z"])[1]:.0f})"><circle r="25" fill="{COL[ZKEY[STONELAND[int(prm(i)["id"])]]][0]}" stroke="#2c0a18" stroke-width="3"/><text y="5" text-anchor="middle" style="font:400 12.5px Lilita" fill="#fff">{SHORT[ZKEY[STONELAND[int(prm(i)["id"])]]]}</text></g>' for i in st)
    ring = f'<svg viewBox="0 0 {S} {S}" width="{S}" height="{S}"><circle cx="{S / 2}" cy="{S / 2}" r="128" fill="#e9dcc0" stroke="#2c0a18" stroke-width="3"/><circle cx="{S / 2}" cy="{S / 2}" r="22" fill="#5a4a3a" stroke="#2c0a18" stroke-width="3"/>{ring}<text x="{S / 2}" y="{S / 2 + 4}" text-anchor="middle" style="font:400 9px Lilita" fill="#fff">DRAIN</text><text x="{S / 2}" y="16" text-anchor="middle" style="font:400 14px Lilita" fill="#2c0a18">N &#8593;</text></svg>'
    page(f'''<div class="in">{T("THE EIGHT\nTHUNDER STONES", 54, '#f4e6ff', '#c79bff', '#2d0f5c', rot=-2, tag="h1")}
<div class="row" style="margin-top:8px;align-items:center"><div style="flex:none">{ring}</div><div class="f1" style="font-size:12.8px"><p>Eight old stones ring the storm drain in the middle of Beetsburg. Each one stands for a land and sleeps until it is given a <b>Mandrake from that land</b>. Walk up to a sleeping stone and it says which.</p><p style="margin-top:6px">Hold the Mandrake, walk up and press {k("E")}. The stone wakes, and you get a <b>Beet Soul</b>. An awake stone takes spare Mandrakes for a soul each.</p>
<ol class="steps" style="margin-top:8px"><li data-n="1">Talk to Mother Mandrake in the Bog.</li><li data-n="2">Wake one stone: Bolt gives you the Boom Box.</li><li data-n="3">Wake all eight. A storm gathers over the square.</li></ol></div></div>
<div class="row" style="margin-top:8px">{ph('s_stones_n', 360, 203, cls='tl')}{ph('s_bridge_b', 360, 203, cls='tr')}</div>
<div class="box" style="margin-top:12px"><h3>The Storm Bridge</h3><p>Eight bolts of lightning hit the stones, and a bridge rises out of the sea off the <b>east shore of the Prairie</b>, out to Volt Island. You get the <b>Thunder Rod</b> and the <b>Bridge Over Troubled Water</b> award. The bridge stays up for good.</p></div>
<div style="margin-top:12px">{prof('shock', 'THE LAST ONE IS THE HARDEST', f'The Underroot and the Canyon wake their Mandrakes late: after {mark(8, 0):,} and {mark(7, 0):,} of their beets. Robots in both lands early make it painless.', 110)}</div></div>''', 'stones', 'STONES', 'stones', 'The Thunder Stones')

    # ---- Volt Island ----------------------------------------------------------------------------------------------------
    vf = flds('volt')
    opener('volt', 'ch_volt', AREA['volt'][2], 'VOLT ISLAND', f'The Beetaloo: the biggest power station on the coast, shaped like a beet because the town voted for it. Four pylons, three fields, {beets("volt"):,} beets and one very big lever.',
           ['Cross the <b>Storm Bridge</b> from the Prairie. Trix meets you there.', f'Start pulling. The island wakes a Mandrake after <b>{" / ".join(f"{mark(9, i):,}" for i in range(4))}</b> of its beets.',
            'Take each one to a <b>Volt Pylon</b>, one at each corner round the Beetaloo. Any Mandrake will do.', f'Field 2 ({vf[1]["count"]:,}) pays the last <b>propeller</b>.', 'Clear <b>every field</b> on the island.',
            'Pull the <b>big lever</b> in front of the Beetaloo.'],
           ('FOUR DRONES FOR SALE', 'Two Drones and a pair of ground robots wait here. With four pylons to light you want the beets coming up fast.'),
           facts('volt', ('4', 'PYLONS')), strip=(('s_pylon', None), ('s_lever', None), ('s_beetaloo_dark', None)))
    py = [('L', i['x'], i['z']) for i in ITEMS if i['k'] == 'pylon']
    lev = next(i for i in ITEMS if i['k'] == 'lever')
    mappage('volt', 'VOLT ISLAND MAP', py + [('L', lev['x'], lev['z']), ('H', NPCS['dj']['x'], NPCS['dj']['z'])], [('Beetaloo', 372, 12, 'font-size:11px;background:#ffe86b'), ('Storm Bridge', 304, 20, 'font-size:10.5px;background:#bfe6ff')], (('L', 'Pylon, lever'),),
            tail=f'<div style="margin-top:10px">{prof("cheer", "ALMOST THERE", "Every pylon is a soul too. If you still need souls for abilities, this is the last free handful.", 90)}</div>')
    findpage('volt', 'VOLT ISLAND FINDS')

    # ---- ending ---------------------------------------------------------------------------------------------------------
    page(f'''<div class="in">{T("SPOILER!", 92, '#ffd9d9', '#ff5a5a', rot=-3, tag="h1")}<p class="lede" style="font:400 19px/1.2 Lilita;margin:4px 0 14px">Turn the book over to find out what happens when you pull the lever.</p>
<div class="box" style="transform:rotate(180deg);padding:18px 22px;font-size:14px;line-height:1.45"><div class="row"><div class="f1">{T("LIGHTS ON!", 46, rot=-1)}<p>The lever goes down. The pylons crackle, the Beetaloo glows gold, and every light in Beetsburg comes on at once.</p><p>Then the party starts. DJ Shallot drops the beat, the fireworks go up, and the Mayor dances. The newspapers call it &ldquo;a performance&rdquo;. He is choosing to take that well.</p><p>After the credits choose <b>Keep farming</b>: you are back where you were, with everything you own. The award is <b>Electric Beetaloo</b>.</p></div><div style="flex:none" class="tr">{ph('s_party', 250, 300, crop=(.5, .5, .5))}</div></div></div>
<div class="row" style="margin-top:22px">{ph('s_beetaloo', 360, 203, cls='tl')}{ph('cover_a', 360, 203, crop=(.5, .4, 1), cls='tr')}</div>
<div style="margin-top:22px">{prof('shock', 'I DANCED TOO', 'NOBODY SAW. MY WHEELS WERE VERY QUICK. IT WAS A GOOD NIGHT.', 150)}</div></div>''', 'end', 'SPOILER', 'ending', 'The big lever (spoiler)')

    # ---- secrets --------------------------------------------------------------------------------------------------------------------
    def secret(ch, title, art, text, tail, ref, labels=()):
        ps = area_pins(ch)
        cards = [small(d) for d in items(ch, 'bobble', 'target', 'postcard', 'tape', 'seed', 'buried')]
        page(f'''<div style="position:absolute;inset:0 0 auto 0;height:360px;border-bottom:5px solid #2c0a18;background:url({pic(art, 1600, None, 816 / 360)}) center/cover"></div>
<div style="position:absolute;left:38px;top:226px"><span class="kick">SHHH! A SECRET</span>{T(title, 58, rot=-2, tag="h1")}</div>
<div class="in" style="top:376px"><div class="row"><div class="f1" style="font-size:12.8px">{text}{ftable(ch)}</div><div style="flex:none">{pinmap(ch, ps, flds(ch), 340, labels)}</div></div>
<div class="grid g5" style="margin-top:10px">{"".join(cards)}</div><div class="box" style="margin-top:8px;padding:7px 12px">{dlist(items(ch, 'chest', 'coins', 'juicebox', 'voltcell', 'snack'))}</div>
<div style="margin-top:10px">{tail}</div></div>''', ch, NAME[ch], ref, NAME[ch])
    secret('cove', "SMUGGLER'S COVE", 'ch_cove', f'<p>A ring of cliff hidden behind the <b>waterfall on Brine Beach</b>. Walk behind the falling water and a slot in the rock leads through. The Captain tells you about it once you have dug up his three treasures, but nothing stops you going first.</p><p style="margin:6px 0 8px">Inside grow exactly <b>{beets("cove")} beets</b>, with a free chute. Clear them for <b>income +15%</b>, the best prize there is.</p>',
           prof('cheer', 'DO IT EARLY', 'Fifteen per cent more for every beet, for ever. You can walk in as soon as the Beach gate is open.', 96), 'cove')
    secret('summit', 'SUMMIT PATCH', 'ch_summit', f'<p>The very top of the island, on the cone of rock above the Frostbeet Peaks. From the <b>top terrace</b>, a narrow path winds round the cone to the flat top, 55 m up.</p><p style="margin:6px 0 8px">Up there: <b>{beets("summit"):,} beets</b> for another <b>income +15%</b>, a free chute and the <b>Pogo Stick</b>, lying in the open.</p>',
           prof('lamp', 'DO NOT LOOK DOWN', 'The path is narrow. Walk, do not run. And the Pogo makes the trip down much faster.', 96), 'summit', [('Pogo', TOOLPICK['Pogo']['x'], TOOLPICK['Pogo']['z'] + 3, 'font-size:10px;background:#ffe86b')])

    # ---- keepsakes ---------------------------------------------------------------------------------------------------------------------------
    bob = ''.join(f'''<div style="display:flex;gap:6px;align-items:center;background:#fffdf6;border:2px solid #2c0a18;border-radius:9px;padding:3px 6px;--c:{COL[d["ch"]][0]}"><img src="../../game/Assets/Resources/Icons/c_bobble_{re.sub(r"[^A-Za-z]", "", d["name"])}.png" style="width:44px;height:44px;object-fit:contain" alt=""><div style="font-size:10.4px;line-height:1.2"><span style="display:flex;gap:4px;align-items:center">{pins(d["code"])}<b style="font:400 13px Lilita">{d["name"]}</b></span><span style="color:var(--c);font-weight:1000">{SHORT[d["ch"]]}</span> {P(d["ch"] + "_finds" if d["ch"] not in ("town", "allot", "cove", "summit") else d["ch"] + "_map" if d["ch"] in ("town", "allot") else d["ch"], "p. ")}</div><span class="chk" style="margin-left:auto"></span></div>''' for d in ALL['bobble'])
    page(f'''<div class="in">{T("THE MAYOR'S BOBBLEHEADS", 48, rot=-2, tag="h1")}{burst('FIND<br>ALL 30!', 108, rot=10, style='right:0;top:-6px')}
<p class="lede" style="font-size:12.6px;margin:2px 0 9px;max-width:560px">Walk up to one and press use. It goes straight into the Mayor's cases on the Town Hall porch. Talk to him at 10, 20 and 30 for <b>500</b>, <b>5,000</b> and <b>50,000 coins</b>.</p>
<div class="grid g3" style="gap:6px">{bob}</div>
<div class="row" style="margin-top:10px;gap:14px;align-items:center"><div class="f1">{prof('map', 'MISSING ONE?', 'The Scrapbook in the pause menu shows which are still out there. The Woods and the Underroot hide the ones most people miss.', 96)}</div><div style="flex:none" class="tr">{ph('s_porch', 300, 169)}</div></div></div>''', 'full', '100%', 'keepsakes', 'Bobbleheads and keepsakes')
    cards = ''.join(f'<div><span class="chk"></span><b>{d["code"]}</b> {d["name"]} <span style="color:{COL[d["ch"]][0]}">{SHORT[d["ch"]]}</span></div>' for d in ALL['postcard'])
    tapes = ''.join(f'<div><span class="chk"></span><b>{d["code"]}</b> {d["name"]} <span style="color:{COL[d["ch"]][0]}">{SHORT[d["ch"]]}</span></div>' for d in ALL['tape'])
    xs = ''.join(f'<div><span class="chk"></span><b>{d["code"]}</b> {SHORT[d["ch"]]}, {n(d["coins"])} coins{" <b>(on the map)</b>" if d["p"].get("map") == "1" else ""}</div>' for d in ALL['buried'])
    page(f'''<div class="in">{T("MORE KEEPSAKES", 48, rot=-2, tag="h1")}
<div class="row" style="margin-top:8px"><div class="box f1" style="padding:9px 12px"><h3>{len(ALL["postcard"])} postcards</h3><p style="font-size:11.4px;margin-bottom:5px">Written during the Big Zap. Read them in the Scrapbook: a few are clues.</p><div class="ck" style="columns:1">{cards}</div></div>
<div class="col f1"><div class="box" style="padding:9px 12px"><h3>{len(ALL["tape"])} cassettes</h3><p style="font-size:11.4px;margin-bottom:5px">Each is a song for the jukebox in the Shed.</p><div class="ck" style="columns:1">{tapes}</div></div>
<div class="box" style="padding:9px 12px"><h3>{len(ALL["buried"])} buried treasures</h3><p style="font-size:11.4px;margin-bottom:5px">A glinting X. Dig with the Pitchfork, Scythe or Mole Bot. The Captain's map marks three: 20,000 coins for all of them.</p><div class="ck" style="columns:1">{xs}</div></div></div></div>
<div class="grid g3" style="margin-top:10px;gap:9px"><div class="box" style="padding:8px 11px"><h3>{len(ALL["seed"])} golden seeds</h3><p style="font-size:11.2px">Each is planted in a seed bed in the Allotments and grows a golden beet that pays every sunrise.</p></div>
<div class="box" style="padding:8px 11px"><h3>{len(ALL["snack"])} picnics</h3><p style="font-size:11.2px">Eat one, or share it with a robot to cheer it up. They are laid out again every sunrise.</p></div>
<div class="box" style="padding:8px 11px"><h3>{len(ALL["voltcell"])} Volt Cells</h3><p style="font-size:11.2px">For the Professor. The Scrapbook counts how many you have found.</p></div></div></div>''', 'full', '100%')

    # ---- awards ---------------------------------------------------------------------------------------------------------------------------------------
    tot = lambda t: n(sum(sum(u['cost']) for g in GROUPS if g['tab'] == t for u in g['ups']))
    HOW = dict(first='Your first ten seconds.', allotments=P('allot'), prairie=P('prairie'), orchard=P('orchard'), bog=P('bog'), ridge=P('ridge'), beach=P('beach'), peaks=P('peaks'), canyon=P('canyon'), underroot=P('underroot'), volt=P('volt'),
               cove=P('cove'), summit=P('summit'), explorer='Every land in this book, the secret ones too.', chest='The nearest is in the Allotments.', fountain='Two in Beetsburg.', chute='The cheapest costs 60, on the Prairie.',
               robot='The Prairie collector costs 150.', angry='Pet one robot seven times in a row.', mandrake=P('wild'), stone=P('stones'), portal=P('stones'), boom='Stand next to one. From the Orchard on.', defuse='Press use before it blows.',
               rake='Hold the Rake, look straight down at your boots, and rake.', elevator=P('underroot'), dunk='Pick up a crate, back off 12 m from a chute and throw it in.', strike=P('ridge_map'), giant=P('canyon'),
               tools=P('tools'), geyser=P('canyon'), maxbots=f'{tot("Robots")} coins in all.', maxall=f'The whole Player page: {tot("Player")} coins.', targets=f'All {len(ALL["target"])}. {P("check")}', end=P('ending'), talk=P('people'),
               t_zap='One long swing along a full row.', t_fan='Aim the fan at a chute with beets in front of it.', t_scythe='Spin in the middle of a full field.', t_lasso='Rope a running Mandrake.', t_magnet='Hold it in a field full of loose beets.',
               t_water='Soak the middle of a full field.', t_mole='Send it straight down a long row.', t_bass='Drop it in the middle of a full field.', t_tornado='Uncork it near a chute.', t_pogo='Bounce high over a full field.',
               t_tractor='Drive the tractor through big fields.', t_thunder='Aim along the longest field you can find.', t_souls='Every new tool\'s soul ability: Zap Hoe to Thunder Rod.',
               bobble1=P('keepsakes'), bobble10='Then talk to the Mayor.', bobbles=P('keepsakes'), postcard1='Three in Beetsburg alone.', postcards=P('check'), tape1='The Allotments has one.', tapes=P('check'), jukebox='The Shed.',
               plant='Seed beds by the Allotments wall.', seeds='All twenty beds.', harvestgold='The morning after you plant.', golden='One beet in 4,000.', golden10='Keep pulling.', voltcell1='The Allotments has one.', voltcells=P('check'),
               juicebox='The Allotments has one.', juiceall='Giant, Double Bag, Zap Hands, Overclock and Coin Rain.', giantjuice='The Giant juice box.', treasure='The Prairie has one.', treasures=P('keepsakes'), goats=P('peaks'),
               snack='Press use at a picnic with a working robot close by.', snacks=P('check'), rail='Walk up to any station and press use.', railall='Visit all nine stations.', spark=P('wild'), fountains=P('money'),
               drone=P('robots'), robotset='The Prairie\'s three cost 690 in all. Then see the Professor.')
    def aw(a):
        no = (a[0] in ('fig1', 'figs') and not FIGS_OK) or (a[0] in ('tools', 't_magnet', 't_souls') and not MAGNET_OK) or (a[0] == 'targets' and CAVE_TARGETS_HIGH)
        why = ('Not in this version: there are no figurines on the island.' if a[0] in ('fig1', 'figs') else 'Needs the Magnet, which the Professor never hands over in this version.' if a[0] != 'targets' else 'The Underroot balloons float out of reach in this version.') if no else HOW.get(a[0], '')
        return f'<div class="aw{" off" if no else ""}"><img src="{icon("trophy")}" style="width:22px;flex:none{";opacity:.45" if no else ""}" alt=""><div><h3>{a[1]}</h3><b>{a[2]}.</b> {f'<span class="why">{why}</span>' if no else why}</div><span class="chk"></span></div>'
    per = 28
    for i in range(0, len(AWARDS), per):
        page(f'''<div class="in">{T(f"ALL {len(AWARDS)} AWARDS" if not i else "AWARDS, CONTINUED", 50 if not i else 40, rot=-2, tag="h1")}<div class="grid g2" style="margin-top:8px;gap:5px 9px">{"".join(aw(a) for a in AWARDS[i:i + per])}</div></div>''', 'full', '100%', 'awards' if not i else None, f'All {len(AWARDS)} awards' if not i else None)

    # ---- upgrades ---------------------------------------------------------------------------------------------------------------------------------------
    def ugroup(g):
        rows = ''.join(f'<tr><td><span class="ic"><img src="{icon(u["icon"])}" alt=""></span>{u["name"]}</td><td>{u["desc"]}</td><td style="white-space:nowrap">{(n(u["v"][0]) + " &rarr; " + n(u["v"][-1]) + " " + u["unit"].lower()) if u["unit"] else ""}</td><td>{" &middot; ".join(n(c) for c in u["cost"])}</td><td class="r"><b>{n(sum(u["cost"]))}</b></td></tr>' for u in g['ups'])
        return f'<table class="up" style="margin-bottom:7px"><tr><th style="width:18%">{g["name"]}</th><th style="width:28%;font-size:11px">What it does</th><th style="width:20%;font-size:11px">From and to</th><th style="font-size:11px">Price of each level</th><th class="r" style="font-size:11px">Total</th></tr>{rows}</table>'
    U = lambda *ids: ''.join(ugroup(G[i]) for i in ids)
    allc = sum(sum(u['cost']) for g in GROUPS for u in g['ups'])
    tl = [g['id'] for g in GROUPS if g['tab'] == 'Tools']
    page(f'''<div class="in">{T("EVERY UPGRADE", 54, rot=-2, tag="h1")}<p class="lede" style="font-size:13px;margin:2px 0 10px">{sum(len(g["ups"]) for g in GROUPS)} upgrades, <b>{n(allc)} coins</b> for the lot. Prices are in coins.</p><div class="big">{U('Hand', 'Body', 'Sell', 'Fount')}</div>
<div style="margin-top:8px">{prof('point', 'BUY THESE FIRST', '<b>Hold to Pull</b>, the first levels of <b>Bigger Bag</b>, then <b>Better Prices</b> the moment you can. <b>Beet Vision</b> is cheap and finds the last beet in any field.', 110)}</div>
<div class="row" style="margin-top:12px;align-items:center">{ph('s_book', 300, 169, cls='tl')}<div class="f1 box"><h3>Unbeetable</h3><p>Max out every tile on the Player page for the <b>Unbeetable</b> award. The purple tiles are soul abilities: you do not need those for it.</p></div></div></div>''', 'full', '100%', 'costs', 'Every upgrade and its price')
    third = (len(tl) + 2) // 3
    for j in range(3):
        page(f'<div class="in">{T(("TOOL UPGRADES", "MORE TOOL UPGRADES", "THE LAST TOOL UPGRADES")[j], 44, rot=-1)}<div style="margin-top:6px">{U(*tl[j * third:(j + 1) * third])}</div></div>', 'full', '100%')
    rl = [g['id'] for g in GROUPS if g['tab'] == 'Robots']
    page(f'''<div class="in">{T("ROBOT UPGRADES", 44, rot=-1)}<div style="margin-top:6px" class="big">{U(*rl)}</div>
<div class="row" style="margin-top:10px;align-items:center"><img src="{cut('plucker', 360)}" style="height:120px" alt=""><img src="{cut('collector', 360)}" style="height:120px" alt=""><img src="{cut('hauler', 360)}" style="height:120px" alt=""><img src="{cut('drone', 360)}" style="height:90px" alt=""><div class="f1 box c"><h3>Which first?</h3><p>Bigger boxes for the collectors, then faster haulers. A crew is only as quick as its slowest robot.</p></div></div>
<div class="box" style="margin-top:12px"><h3 style="font-size:22px">Can you afford it all?</h3><table style="margin-top:6px"><tr><th>Bill</th><th class="r">Coins</th></tr><tr><td>Every upgrade</td><td class="r">{n(allc)}</td></tr><tr><td>The Shed's ten tools</td><td class="r">{n(sum(float(s["price"]) for s in SHOP))}</td></tr><tr><td>All {len(ALL["robot"])} robots</td><td class="r">{n(sum(d["coins"] for d in ALL["robot"]))}</td></tr><tr><td>All {sum(1 for d in ALL["sell"] if d["coins"])} chutes with a price</td><td class="r">{n(sum(d["coins"] for d in ALL["sell"]))}</td></tr>
<tr><td><b>Everything in the game</b></td><td class="r"><b>{n(allc + sum(float(s["price"]) for s in SHOP) + sum(d["coins"] for d in ALL["robot"]) + sum(d["coins"] for d in ALL["sell"]))}</b></td></tr></table><p style="margin-top:8px">{BEETS:,} beets at the top price of {n(PRICE["v"][-1])} come to <b>{n(BEETS * PRICE["v"][-1])} coins</b>, and the errands add over 100,000 more. Buy Better Prices early and there is plenty to go round.</p></div></div>''', 'full', '100%')

    # ---- checklist --------------------------------------------------------------------------------------------------------------------------------------------
    chip = lambda c, ch: f'<span style="display:inline-flex;align-items:center;gap:3px;margin:0 7px 3px 0;font:400 11.5px/1 Lilita;color:{COL[ch][0]}"><span class="chk" style="width:12px;height:12px;border-width:1.6px"></span>{c}</span>'
    bx = lambda t, body: f'<div class="box" style="padding:7px 11px"><h3 style="margin-bottom:4px;font-size:16px">{t}</h3><div style="line-height:1">{body}</div></div>'
    sets = lambda s: ''.join(chip(d['code'], d['ch']) for d in ALL[s])
    page(f'''<div class="in">{T("THE BIG CHECKLIST", 50, rot=-2, tag="h1")}<p class="lede" style="font-size:12.4px;margin:0 0 8px;padding:4px 12px">Every code, coloured by its land. Tick them off as you go.</p><div class="col" style="gap:7px">
{bx(f'{len(FIELDS)} fields', "".join(chip(f"{SHORT[ZKEY[f['zone']]]} {f['num']}", ZKEY[f['zone']]) for f in FIELDS))}
{bx('30 bobbleheads', sets('bobble'))}{bx(f'{len(ALL["target"])} targets', sets('target'))}{bx(f'{len(ALL["postcard"])} postcards', sets('postcard'))}{bx(f'{len(ALL["tape"])} cassettes and {len(ALL["seed"])} golden seeds', sets('tape') + ' ' + sets('seed'))}
{bx(f'{len(ALL["buried"])} treasures and {len(ALL["goat"])} goats', sets('buried') + ' ' + sets('goat'))}{bx(f'{len(ALL["chest"])} chests', sets('chest'))}</div></div>''', 'full', '100%', 'check', 'The big checklist')
    page(f'''<div class="in"><div class="col" style="gap:7px">{bx(f'{len(ALL["coins"])} coin piles', sets('coins'))}{bx(f'{len(ALL["juicebox"])} juice boxes', sets('juicebox'))}{bx(f'{len(ALL["voltcell"])} Volt Cells', sets('voltcell'))}{bx(f'{len(ALL["snack"])} picnics', sets('snack'))}
{bx('20 tools', "".join(chip(G[t[0]]["name"], "tools") for t in TOOLS))}{bx(f'{len(ALL["robot"])} robots', "".join(chip(f"{d['name']}, {SHORT[d['ch']]}", d['ch']) for d in ALL['robot']))}
{bx('8 stones, 4 pylons, 9 stations', "".join(chip(f"{SHORT[ZKEY[z]]} stone", ZKEY[z]) for z in STONELAND) + "".join(chip(f"Pylon {i}", "volt") for i in (1, 2, 3, 4)) + "".join(chip(s["title"], "town") for s in STATIONS))}
{bx('Soul abilities', "".join(chip(g["ability"], "stones") for g in GROUPS if g["ability"]))}</div></div>''', 'full', '100%')

    # ---- new game plus -------------------------------------------------------------------------------------------------------------------------------------------
    page(f'''<div class="in">{T("NEW GAME +", 84, rot=-3, tag="h1")}{burst('DO IT ALL<br>AGAIN!', 136, rot=11, style='right:0;top:0')}
<p class="lede" style="font-size:14px;line-height:1.42;margin:6px 0 14px;max-width:560px;padding:9px 14px">Switched the Beetaloo on? The title screen now offers <b>New game +</b>. The island grows back, all {BEETS:,} beets of it, and this time <b>every beet sells for 25% more</b>. It adds up each time you go round.</p>
<div class="row" style="--c:#4d9a12"><div class="box f1"><h3 style="font-size:22px">You keep</h3><p style="font-size:13.4px;line-height:1.6">Coins and Beet Souls<br>Every upgrade and ability<br>All your tools<br>Your awards<br>Targets you have hit</p></div><div class="box f1" style="--c:#c9541c"><h3 style="font-size:22px">You do again</h3><p style="font-size:13.4px;line-height:1.6">Fields, keys and gates<br>Chests, coins and keepsakes<br>Robots (they broke again)<br>Mandrakes, stones and the bridge<br>The pylons and the lever</p></div></div>
<div class="row" style="margin:14px 0">{ph('s_robots', 360, 203, cls='tl')}{ph('cover_c', 360, 203, crop=(.5, .5, 1), cls='tr')}</div>
{T("DARE YOURSELF", 38, rot=-1)}<div class="grid g2" style="margin-top:6px">{"".join(f'<div class="box" style="padding:9px 13px"><h3>{a}</h3><p>{b}</p></div>' for a, b in (('Hands Only', 'Clear the Allotments and the Prairie without buying a single tool.'), ('The Management', 'After your first robot, never pull another beet yourself.'), ('Lights Out Speedrun', f'Reach the lever with as few beets sold as you can. The keys alone need {keys_need:,}.'), ('Bomb Disposal', 'Defuse every boom beet you meet. Never let one go off.')))}</div>
<div style="margin-top:10px">{prof('point', 'SAME SOIL. NEW BEETS.', 'THEY GROW BACK. IT IS WHAT THEY DO. I WILL COUNT THEM AGAIN.', 110)}</div></div>''', 'full', '100%', 'plus', 'New game +')

    # ---- back cover --------------------------------------------------------------------------------------------------------------------------------------------------
    page(f'''<img src="{pic('back', 1300, None, 816 / 1056, 1.05)}" alt="" style="position:absolute;inset:0;width:816px;height:1056px">
<img src="../../game/Assets/Resources/Icons/logo.png" style="position:absolute;left:178px;top:24px;width:460px" alt="Quadrillion Beets 2">
<div style="position:absolute;left:0;right:0;top:268px;display:grid;place-items:center">{T("THE LIGHTS WENT OUT.\nTHE BEETS CAME UP.", 46, '#ffffff', '#ffd9a0', '#2d0f3c', '', -2, 'h2', '', True)}</div>
<img src="{cut('trix')}" alt="" style="position:absolute;left:24px;bottom:150px;height:230px"><img src="{cut('captain')}" alt="" style="position:absolute;right:30px;bottom:150px;height:220px">
<div style="position:absolute;left:0;right:0;bottom:0;height:136px;background:#1a0b2c;border-top:5px solid #ffd21f;color:#fff;display:flex;align-items:center;gap:20px;padding:0 26px">
<a href="https://{SITE}/" style="flex:none;width:104px;height:104px;background:#fff;border-radius:8px;padding:7px">{qr('https://' + SITE + '/')}</a>
<div style="flex:1;font:400 19px/1.25 Lilita"><span style="font-size:31px;color:#ffe01a">Play it free</span><br><a href="https://{SITE}/">{SITE}</a><p style="font:800 10.5px/1.3 Nunito;color:#d9b9c6;margin-top:5px">In your browser, or on Windows, Mac, Linux and phones. Made for version 1 of Quadrillion Beets 2: Electric Beetaloo.</p></div></div>''', chrome=False, bg=False, title='Back cover')
