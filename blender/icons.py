"""Full-colour UI icons rendered from the real models.

    blender -b -P blender/icons.py [-- tools chars collect]      (no stage names = all three)

tools    t_<Model>.png, 192px: the first game's tools and robots, the sequel's tools (t_ZapHoe ... t_ThunderRod, t_Tractor)
         and t_RobotDrone.
chars    p_<who>.png, 512px head-and-shoulders portraits for the dialogue box; <who> is the dialogue speaker id
         (bolt, trix, mayor, tilly, prof, mother, captain, sven, dusty, dj).
collect  c_<thing>.png, 192px: counters c_voltcell, c_bobble, c_postcard, c_tape, c_seed; pickups c_goldenbeet,
         c_seedbed, c_treasure, c_picnic, c_goat, c_batterypack, c_juicebox, c_juice_<buff>; and one per bobblehead,
         c_bobble_<Name>. The c_ prefix keeps them apart from the flat symbol icons textures.py draws.
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beetlib import *
import beetlib, tools, beets
OUT = os.path.join(ROOT, 'game', 'Assets', 'Resources', 'Icons')

# Unity-space euler (YXZ) each model is turned by before its picture; positive x tips the top towards the camera
# (the first game's tools use -12, a slight look up from below, which the sequel keeps for t_ icons)
ROT = dict(Pitchfork=(0, 0, -40), Rake=(0, 0, -40), Beacon=(0, 0, -30), Vacuum=(8, 62, 0), Launcher=(8, 62, 0), Hand=(0, 180, 14), Radio=(0, 160, -8), Boomerang=(0, 0, -20),
           ZapHoe=(0, 60, -35), Scythe=(60, 60, -30), ThunderRod=(20, 90, -45), GustFan=(8, 62, 0), WaterCannon=(8, 62, 0), MoleBot=(8, 62, 0),
           Lasso=(20, 0, 0), Magnet=(0, 20, -20), BoomBox=(-8, 20, 0), TornadoJar=(-8, 25, 0), Pogo=(0, 25, -20), Tractor=(-12, 40, 0), RobotDrone=(-18, 28, 0),
           Postcard=(10, -18, 6), Cassette=(10, -18, 6), SeedBed=(32, 30, 0), TreasureX=(42, 20, 0), Picnic=(48, 20, 0), Goat=(8, 35, 0), GoldenBeet=(8, 20, 0),
           BatteryPack=(18, 30, 0), VoltCell=(14, 25, 0), GoldenSeed=(8, 20, 0))
CROP = dict(Pitchfork=.45, Rake=.45, Beacon=.5, Hand=.62, ZapHoe=.45, Scythe=.4, ThunderRod=.5, Pogo=.75)
# how much of each character (from the top) a portrait shows, and its turn
PORTRAIT = dict(NpcBolt=('bolt', .56), NpcTrix=('trix', .5), NpcMayor=('mayor', .42), NpcTilly=('tilly', .5), NpcProf=('prof', .45),
                NpcMother=('mother', .5), NpcCaptain=('captain', .5), NpcSven=('sven', .5), NpcDusty=('dusty', .3), NpcDj=('dj', .5))
PIC = dict(Cassette='tape', GoldenSeed='seed', VoltCell='voltcell', Postcard='postcard', GoldenBeet='goldenbeet', SeedBed='seedbed', TreasureX='treasure',
           Picnic='picnic', Goat='goat', BatteryPack='batterypack', JuiceBox='juicebox')
SKIP = ('Drone', 'Plane', 'Grenade', 'Grip', 'Mole', 'Tornado')


def screen_face(W=256, H=160):
    """The robot Screen shader's happy face (mood 2), baked to an image so Blender renders what Unity draws."""
    import numpy as np
    u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
    px, py = (u - .5) * 1.6, v - .5
    ex, ey = np.abs(px) - .28, py - .08
    def seg(x, y, a, b):
        bx, by = b[0] - a[0], b[1] - a[1]; ax, ay = x - a[0], y - a[1]
        h = np.clip((ax * bx + ay * by) / (bx * bx + by * by), 0, 1)
        return np.hypot(ax - bx * h, ay - by * h)
    d = np.minimum(seg(ex, ey, (-.11, -.05), (0, .09)), seg(ex, ey, (0, .09), (.11, -.05))) - .028
    d = np.where((np.abs(np.hypot(px, py + .2) - .13) < .026) & (py < -.22), np.minimum(d, -.01), d)
    ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    f, glow = ss(.012, -.008, d), np.exp(-np.maximum(d, 0) * 14) * .28
    sc = (.86 + .14 * np.sin(v * 190)) * (f * 2.2 + glow)
    vig = ss(.72, .35, np.hypot(px * .62, py))
    img = np.ones((H, W, 4), np.float32)
    for i, (base, k) in enumerate(((.012, .55), (.03, 1.0), (.022, .12))): img[..., i] = (base + k * sc) * vig
    im = bpy.data.images.new('face', W, H, float_buffer=True); im.pixels.foreach_set(img.ravel()); return im


def stage():

    """Finish the built models without exporting, then set up an ortho camera, two suns and a soft sky."""
    for m in Model.all[:]: m.finish(export=False)
    g = bpy.data.materials.get('Glass')
    if g:
        bs = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Alpha'].default_value = .35
        try: g.surface_render_method = 'BLENDED'
        except Exception: pass
    sm = bpy.data.materials.get('Screen')
    if sm:   # glowing face instead of the blank panel
        nt = sm.node_tree; nt.nodes.clear()
        tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = screen_face(); em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(tx.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
    cam.location = (0, -30, 0); cam.rotation_euler = (math.radians(90), 0, 0)
    for r, e in (((45, 0, 30), 4), ((70, 0, -110), 1.6)):
        s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = e; s.rotation_euler = [math.radians(a) for a in r]; sc.collection.objects.link(s)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.8, .85, .9, 1)
    return sc, cam


def shoot(sc, cam, m, path, px=192, rot=(-12, 28, 0), crop=None, top=None, pad=1.08):
    """Render model m alone. crop keeps the top fraction of the model along its own up axis (the business end);
    top keeps the top fraction of the picture's height and frames it square (portraits)."""
    allo = [o for mm in Model.all for o in mm.objs]
    for o in allo: o.hide_render = o not in m.objs
    for o in m.objs:
        if o.name.startswith('Propeller'): o.hide_render = True
    root = m.objs[0]
    R = U2B.to_3x3() @ Euler([math.radians(a) for a in rot], 'YXZ').to_matrix() @ U2B.to_3x3().inverted()
    root.matrix_world = R.to_4x4(); bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in m.objs if not o.hide_render for v in o.data.vertices]
    if crop:
        hi_ = max((R.inverted() @ p).z for p in pts); lo_ = min((R.inverted() @ p).z for p in pts)
        pts = [p for p in pts if (R.inverted() @ p).z > hi_ - (hi_ - lo_) * crop]
    if top:
        hi_ = max(p.z for p in pts); lo_ = min(p.z for p in pts)
        cut = hi_ - (hi_ - lo_) * top
        pts = [p for p in pts if p.z > cut]
    lo = [min(p[i] for p in pts) for i in range(3)]; hi = [max(p[i] for p in pts) for i in range(3)]
    if top:   # square frame hung from the top of the head, so shoulders run off the bottom edge
        size = max(hi[0] - lo[0], hi[2] - lo[2]) * pad
        root.location = (-(lo[0] + hi[0]) / 2, 0, -(hi[2] + size * .04 - size / 2))
    else:
        size = max(hi[0] - lo[0], hi[2] - lo[2]) * pad
        root.location = (-(lo[0] + hi[0]) / 2, 0, -(lo[2] + hi[2]) / 2)
    cam.data.ortho_scale = size
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.render.filepath = os.path.join(OUT, path); bpy.ops.render.render(write_still=True)
    print('ICON', path)


def do_tools():
    reset(); Model.all.clear(); tools.tools(); tools.robots(); tools.sequel()
    sc, cam = stage()
    for m in Model.all:
        if m.name in SKIP: continue
        shoot(sc, cam, m, 't_' + m.name + '.png', rot=ROT.get(m.name, (-12, 28, 0)), crop=CROP.get(m.name))


def do_chars():
    import chars
    reset(); Model.all.clear(); chars.build()
    sc, cam = stage()
    for m in Model.all:
        if m.name not in PORTRAIT: continue
        who, top = PORTRAIT[m.name]
        shoot(sc, cam, m, 'p_' + who + '.png', 512, (-4, -16, 0), top=top, pad=1.12)


def do_collect():
    import collect
    reset(); Model.all.clear(); collect.build()
    sc, cam = stage()
    for m in Model.all:
        n = m.name
        if n.startswith('Bobble_'):
            shoot(sc, cam, m, 'c_bobble_' + n[7:] + '.png', rot=(10, 22, 0))
            if n == 'Bobble_King': shoot(sc, cam, m, 'c_bobble.png', rot=(10, 22, 0))
        elif n.startswith('JuiceBox_'): shoot(sc, cam, m, 'c_juice_' + n[9:] + '.png', rot=(10, 24, 0))
        elif n in PIC: shoot(sc, cam, m, 'c_' + PIC[n] + '.png', rot=ROT.get(n, (10, 24, 0)))


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for st in args or ('tools', 'chars', 'collect'): dict(tools=do_tools, chars=do_chars, collect=do_collect)[st]()
