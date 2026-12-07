"""Renders the cut-out pictures for the strategy guide from the game's own Blender models (characters, robots, tools,
collectables, landmarks) with a see-through background, into guide/art/*.webp.

    blender -b -P guide/art.py            # all of them
    blender -b -P guide/art.py -- bolt    # only the ones whose output name starts with "bolt"

It opens the .blend files in blender/ read-only and never saves them."""
import bpy, math, os, sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'guide', 'art')
ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []

# output name: (blend file, root object, which way it faces in degrees (0 = at the camera), height in pixels, camera pitch in degrees)
JOBS = {
    'bolt': ('chars', '_NpcBolt', -25, 900, 8), 'bolt_l': ('chars', '_NpcBolt', 28, 900, 8), 'bolt_f': ('chars', '_NpcBolt', 0, 900, 4),
    'trix': ('chars', '_NpcTrix', 20, 900, 6), 'mayor': ('chars', '_NpcMayor', 20, 900, 6), 'tilly': ('chars', '_NpcTilly', 20, 900, 6),
    'prof': ('chars', '_NpcProf', 20, 900, 6), 'mother': ('chars', '_NpcMother', 20, 900, 6), 'captain': ('chars', '_NpcCaptain', 20, 900, 6),
    'sven': ('chars', '_NpcSven', 20, 900, 6), 'dusty': ('chars', '_NpcDusty', 20, 900, 6), 'dj': ('chars', '_NpcDj', 20, 900, 6),
    'plucker': ('tools', '_RobotPlucker', 30, 700, 14), 'collector': ('tools', '_RobotCollector', 30, 700, 14), 'hauler': ('tools', '_RobotHauler', 30, 700, 14),
    'drone': ('tools', '_RobotDrone', 30, 700, 18), 'mandrake': ('beets', '_Mandrake', 10, 800, 8), 'boombeet': ('beets', '_BoomBeet', 20, 700, 10),
    'giantbeet': ('beets', '_GiantBeet', 20, 800, 10), 'c_goldbeet': ('collect', '_GoldenBeet', 15, 600, 8),
}
for t in ('Hand', 'Pitchfork', 'Rake', 'Vacuum', 'Launcher', 'Boomerang', 'Radio', 'Beacon', 'ZapHoe', 'GustFan', 'Scythe', 'Lasso', 'Magnet',
          'WaterCannon', 'MoleBot', 'BoomBox', 'TornadoJar', 'Pogo', 'Tractor', 'ThunderRod'):
    JOBS['tool_' + t] = ('tools', '_' + t, 35, 560, 20)

def tree(o):
    yield o
    for c in o.children: yield from tree(c)

def render(name, root, turn, h, pitch):
    sc = bpy.context.scene
    keep = set(tree(bpy.data.objects[root]))
    for o in bpy.data.objects:
        o.hide_render = o not in keep and o.type not in ('CAMERA', 'LIGHT')
    r = bpy.data.objects[root]
    was = r.rotation_euler[2]
    r.rotation_euler[2] = math.radians(turn)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in keep if o.type == 'MESH' and o.visible_get() is not None for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    mid, size = (lo + hi) / 2, (hi - lo)
    cam = sc.camera
    d = Vector((0, -math.cos(math.radians(pitch)), math.sin(math.radians(pitch))))
    rad = max(size.length / 2, .05)
    dist = rad / math.sin(math.atan(cam.data.sensor_width / 2 / cam.data.lens)) * 1.02
    cam.location = mid + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_start, cam.data.clip_end = dist / 100, dist * 10
    sc.render.resolution_x = sc.render.resolution_y = h
    sc.render.filepath = os.path.join(OUT, name + '.webp')
    bpy.ops.render.render(write_still=True)
    r.rotation_euler[2] = was
    print('RENDERED', name)

def setup():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'WEBP'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.quality = 90
    try: sc.eevee.taa_render_samples = 32
    except Exception: pass
    cam = bpy.data.objects.new('guidecam', bpy.data.cameras.new('guidecam'))
    cam.data.lens = 85
    sc.collection.objects.link(cam)
    sc.camera = cam
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']: o.hide_render = True
    for rot, e, col in (((50, 0, 30), 3.2, (1, .96, .9)), ((65, 0, -140), 1.3, (.8, .85, 1)), ((-20, 0, 180), 1.6, (1, 1, 1))):
        s = bpy.data.objects.new('gl', bpy.data.lights.new('gl', 'SUN'))
        s.data.energy, s.data.color = e, col
        s.rotation_euler = [math.radians(a) for a in rot]
        sc.collection.objects.link(s)
    w = bpy.data.worlds.new('gw'); sc.world = w; w.use_nodes = True
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.75, .72, .78, 1)

by = {}
for name, job in JOBS.items():
    if ONLY and not any(name.startswith(x) for x in ONLY): continue
    by.setdefault(job[0], []).append((name,) + job[1:])
for blend, jobs in by.items():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'blender', blend + '.blend'), load_ui=False)
    setup()
    for name, root, turn, h, pitch in jobs:
        if root in bpy.data.objects: render(name, root, turn, h, pitch)
        else: print('MISSING', root)
