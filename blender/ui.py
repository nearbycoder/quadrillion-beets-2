"""Draws the menu artwork (panels, buttons, ribbons) as stretchable images.
Run:  uv run --with pillow --with numpy --with resvg-py python blender/ui.py"""
import io, os
import numpy as np
from PIL import Image
import resvg_py

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '../game/Assets/UI/Art/')
os.makedirs(OUT, exist_ok=True)


def svg(w, h, body, defs=''):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{defs}</defs>{body}</svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s)))).convert('RGBA')


def lin(i, *stops, x2=0, y2=1):
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="{x2}" y2="{y2}">' + ''.join(
        f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops) + '</linearGradient>'


BLUR = '<filter id="b" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="{}"/></filter>'

# a big sheet of cream paper in a plum and gold frame, with a soft shadow. Margins: 60 all round
svg(400, 400, '<rect x="62" y="76" width="276" height="276" rx="62" fill="#1c0410" opacity=".62" filter="url(#b)"/>'
    '<rect x="56" y="56" width="288" height="288" rx="66" fill="url(#rim)"/>'
    '<rect x="66" y="66" width="268" height="268" rx="57" fill="#e7a43a"/>'
    '<rect x="71" y="71" width="258" height="258" rx="52" fill="#6b1f3d"/>'
    '<rect x="75" y="75" width="250" height="250" rx="48" fill="url(#p)"/>'
    '<rect x="78" y="78" width="244" height="244" rx="45" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="3"/>',
    BLUR.format(17) + lin('rim', (0, '#7c2446', 1), (1, '#4a1029', 1)) + lin('p', (0, '#fff9ea', 1), (1, '#fbecd0', 1))).save(OUT + 'panel.png')

# a raised card, white so the stylesheet can tint it
svg(128, 128, '<rect x="4" y="8" width="120" height="118" rx="30" fill="#b9aea6"/><rect x="4" y="3" width="120" height="115" rx="30" fill="url(#c)"/>'
    '<rect x="7" y="6" width="114" height="109" rx="27" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="3"/>',
    lin('c', (0, '#ffffff', 1), (1, '#f3efec', 1))).save(OUT + 'card.png')
# a glossy button, also tinted
svg(192, 144, '<rect x="6" y="10" width="180" height="130" rx="46" fill="#8d8d8d"/><rect x="6" y="4" width="180" height="124" rx="46" fill="url(#c)"/>'
    '<rect x="10" y="8" width="172" height="116" rx="42" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="4"/>'
    '<path d="M52 16H140C160 16 172 28 172 46V52C150 60 42 60 20 52V46C20 28 32 16 52 16z" fill="#fff" opacity=".38"/>',
    lin('c', (0, '#f4f4f4', 1), (1, '#d2d2d2', 1))).save(OUT + 'button.png')
# the glowing ring that follows the controller
svg(160, 160, '<rect x="22" y="22" width="116" height="116" rx="38" fill="none" stroke="#ffb71c" stroke-width="18" opacity=".75" filter="url(#b)"/>'
    '<rect x="22" y="22" width="116" height="116" rx="38" fill="none" stroke="#fff3c4" stroke-width="9"/>'
    '<rect x="22" y="22" width="116" height="116" rx="38" fill="none" stroke="#ffbd2b" stroke-width="5"/>', BLUR.format(7)).save(OUT + 'ring.png')
# a ribbon with folded tails for page titles. Middle 120 px stretch
svg(480, 150, '<path d="M4 40H120V134H4L34 87z" fill="#7a0f3d"/><path d="M476 40H360V134H476L446 87z" fill="#7a0f3d"/>'
    '<path d="M72 112V134L120 112zM408 112V134L360 112z" fill="#4c0625"/>'
    '<rect x="72" y="10" width="336" height="104" rx="12" fill="url(#r)"/><path d="M84 20H396M84 103H396" stroke="#ffcf6b" stroke-width="4" stroke-linecap="round" stroke-dasharray="1 0"/>',
    lin('r', (0, '#d93574', 1), (1, '#ab1552', 1))).save(OUT + 'ribbon.png')
# a soft round plate behind icons, tinted
svg(128, 128, '<circle cx="64" cy="66" r="60" fill="#9c9c9c"/><circle cx="64" cy="62" r="60" fill="url(#d)"/><circle cx="64" cy="62" r="56" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="4"/>',
    '<radialGradient id="d" cx=".5" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#cfcfcf"/></radialGradient>').save(OUT + 'disc.png')
# a folder tab, flat at the bottom, tinted
svg(160, 112, '<path d="M4 112V44C4 20 20 4 44 4H116C140 4 156 20 156 44V112z" fill="url(#t)"/><path d="M7 112V44C7 22 22 7 44 7H116C138 7 153 22 153 44V112" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="3"/>',
    lin('t', (0, '#ffffff', 1), (1, '#f2f2f2', 1))).save(OUT + 'tab.png')
# dark gradients that keep text readable over the farm
x = np.linspace(1, 0, 512); a = (np.clip(x, 0, 1) ** 1.5 * 232).astype(np.uint8)
im = np.zeros((8, 512, 4), np.uint8); im[..., :3] = (36, 6, 22); im[..., 3] = a; Image.fromarray(im).save(OUT + 'fadeL.png')
y = np.linspace(0, 1, 256); a = (y ** 1.6 * 215).astype(np.uint8)
im = np.zeros((256, 8, 4), np.uint8); im[..., :3] = (36, 6, 22); im[..., 3] = a[:, None]; Image.fromarray(im).save(OUT + 'fadeB.png')
# drifting beets behind the menus
beet = Image.open(os.path.join(HERE, '../game/Assets/Resources/Icons/beet.png')).convert('RGBA').resize((74, 74), Image.LANCZOS)
wh = Image.new('RGBA', beet.size, (255, 255, 255, 0)); wh.putalpha(beet.getchannel('A'))
t = Image.new('RGBA', (256, 256), (255, 255, 255, 0))
t.alpha_composite(wh.rotate(18, Image.BICUBIC), (27, 27)); t.alpha_composite(wh.rotate(-22, Image.BICUBIC), (155, 155)); t.save(OUT + 'pattern.png')
print('ui art', len(os.listdir(OUT)))

# ---- the sequel: Electric Beetaloo ----------------------------------------------------------------------------------
import random, re, uuid
from PIL import ImageFilter, ImageChops
FONT = os.path.join(HERE, '../game/Assets/Fonts/Fredoka-SemiBold.ttf')
ICONS = os.path.join(HERE, '../game/Assets/Resources/Icons/')


def svgf(w, h, body, defs=''):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{defs}</defs>{body}</svg>'
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=s, font_files=[FONT])))).convert('RGBA')


def meta(path):
    """New pictures get the same import settings as the old ones (no mipmaps, clamped, uncompressed alpha)."""
    if os.path.exists(path + '.meta'): return
    m = open(OUT + 'card.png.meta').read()
    open(path + '.meta', 'w').write(re.sub(r'guid: \w+', 'guid: ' + uuid.uuid4().hex, m, count=1))


def save(im, name):
    im.save(OUT + name)
    meta(OUT + name)


def jag(rng, x0, y0, x1, y1, n, amp):
    """A lightning path: a straight line broken into n kinks that wander sideways."""
    dx, dy = x1 - x0, y1 - y0
    l = (dx * dx + dy * dy) ** .5 or 1
    nx, ny = -dy / l, dx / l
    pts = [(x0, y0)]
    for i in range(1, n):
        t = i / n
        o = rng.uniform(-amp, amp) * (1 - abs(t - .5) * .8)
        pts.append((x0 + dx * t + nx * o, y0 + dy * t + ny * o))
    pts.append((x1, y1))
    return 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts)


def bolt_svg(d, w, glow='#46dcff'):
    return (f'<path d="{d}" fill="none" stroke="{glow}" stroke-width="{w * 5}" stroke-linejoin="round" stroke-linecap="round" opacity=".55" filter="url(#g1)"/>'
            f'<path d="{d}" fill="none" stroke="{glow}" stroke-width="{w * 2.2}" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="#ffffff" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')


# soft round glow, tinted by the stylesheet
r = np.hypot(*np.meshgrid(np.linspace(-1, 1, 256), np.linspace(-1, 1, 256)))
im = np.zeros((256, 256, 4), np.uint8); im[..., :3] = 255; im[..., 3] = (np.exp(-(r * 1.5) ** 2) * np.clip(1 - r, 0, 1) ** .7 * 255).astype(np.uint8)
save(Image.fromarray(im), 'glow.png')
# the dark edges of the title and pause screens
v = np.clip((r / 1.3) ** 2.2, 0, 1)
im = np.zeros((256, 256, 4), np.uint8); im[..., :3] = (30, 4, 18); im[..., 3] = (v * 235).astype(np.uint8)
save(Image.fromarray(im), 'vignette.png')
# a four-pointed sparkle
save(svgf(128, 128, '<circle cx="64" cy="64" r="34" fill="#fff" opacity=".55" filter="url(#g1)"/>'
          '<path d="M64 4C68 46 82 60 124 64C82 68 68 82 64 124C60 82 46 68 4 64C46 60 60 46 64 4z" fill="#fff"/>',
          BLUR.replace('id="b"', 'id="g1"').format(9)), 'spark.png')
# three crackling arcs for the title logo (they flicker between them)
for i in range(3):
    rng = random.Random(40 + i)
    body = bolt_svg(jag(rng, 30, 64, 482, 64, 9, 30), 7) + bolt_svg(jag(rng, 160 + 30 * i, 64, 300 + 40 * i, 116, 4, 12), 3.5)
    save(svgf(512, 128, body, BLUR.replace('id="b"', 'id="g1"').format(6)), f'bolt{i}.png')
# the HUD's cards: deep plum glass with a lit top edge and a soft shadow. Slice 40 all round
save(svgf(128, 128, '<rect x="10" y="14" width="108" height="108" rx="30" fill="#14020a" opacity=".55" filter="url(#b)"/>'
          '<rect x="8" y="6" width="112" height="110" rx="28" fill="url(#c)"/>'
          '<rect x="9.5" y="7.5" width="109" height="107" rx="26.5" fill="none" stroke="url(#e)" stroke-width="3"/>'
          '<rect x="14" y="10" width="100" height="40" rx="22" fill="url(#s)"/>',
          BLUR.format(5) + lin('c', (0, '#5a1a3a', .93), (1, '#2c0819', .9)) + lin('e', (0, '#ffffff', .5), (.5, '#ffffff', .08), (1, '#ff7ab8', .25))
          + lin('s', (0, '#ffffff', .13), (1, '#ffffff', 0))), 'hud.png')
# a light version for the goal, cream with a gold rim
save(svgf(128, 128, '<rect x="10" y="14" width="108" height="108" rx="30" fill="#2a0614" opacity=".45" filter="url(#b)"/>'
          '<rect x="8" y="6" width="112" height="110" rx="28" fill="url(#c)"/>'
          '<rect x="9.5" y="7.5" width="109" height="107" rx="26.5" fill="none" stroke="#f3b23a" stroke-width="3"/>'
          '<rect x="14" y="10" width="100" height="40" rx="22" fill="url(#s)"/>',
          BLUR.format(5) + lin('c', (0, '#fffaf0', .98), (1, '#f6e2bf', .97)) + lin('s', (0, '#ffffff', .6), (1, '#ffffff', 0))), 'hudl.png')
# tool slots: an empty socket, and the chosen one glowing with charge
save(svgf(128, 128, '<rect x="10" y="12" width="108" height="108" rx="26" fill="#14020a" opacity=".5" filter="url(#b)"/>'
          '<rect x="8" y="8" width="112" height="110" rx="26" fill="url(#c)"/>'
          '<rect x="9.5" y="9.5" width="109" height="107" rx="24.5" fill="none" stroke="#ffffff" stroke-opacity=".22" stroke-width="3"/>'
          '<rect x="14" y="74" width="100" height="40" rx="18" fill="#000" opacity=".18"/>',
          BLUR.format(4) + lin('c', (0, '#5c1d3d', .9), (1, '#2e0a1c', .88))), 'slot.png')
save(svgf(128, 128, '<rect x="6" y="6" width="116" height="116" rx="30" fill="#ffe14a" opacity=".85" filter="url(#b)"/>'
          '<rect x="8" y="8" width="112" height="110" rx="26" fill="url(#c)"/>'
          '<rect x="9.5" y="9.5" width="109" height="107" rx="24.5" fill="none" stroke="#fff6c8" stroke-width="5"/>'
          '<path d="M20 12H108C116 12 116 20 116 26V40C90 48 38 48 12 40V26C12 18 14 12 20 12z" fill="#fff" opacity=".28"/>',
          BLUR.format(5) + lin('c', (0, '#f2468e', 1), (1, '#a9124f', 1))), 'sloton.png')
# progress bars: a sunken trough and a glossy fill the stylesheet tints. Slice 14 left and right
save(svgf(64, 28, '<rect x="1" y="1" width="62" height="26" rx="13" fill="#12020a" fill-opacity=".55"/><rect x="2" y="2" width="60" height="9" rx="4.5" fill="#000" opacity=".25"/>'
          '<rect x="1.5" y="1.5" width="61" height="25" rx="12.5" fill="none" stroke="#fff" stroke-opacity=".14" stroke-width="1.5"/>'), 'trough.png')
save(svgf(64, 28, '<rect x="1" y="1" width="62" height="26" rx="13" fill="url(#c)"/><rect x="6" y="4" width="52" height="8" rx="4" fill="#fff" opacity=".55"/>',
          lin('c', (0, '#ffffff', 1), (1, '#c9c9c9', 1))), 'fill.png')
# a lightning bolt glyph for labels and dividers
save(svgf(96, 128, '<path d="M58 4L14 72H44L34 124L82 50H52z" fill="#ffe14a" stroke="#7a3b00" stroke-width="6" stroke-linejoin="round"/>'
          '<path d="M56 14L24 66H50" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="5" stroke-linejoin="round"/>'), 'zap.png')


def logo():
    """The first game's logo (art/logo_first_game.png), charged up: an electric halo, arcs behind it, a big volt-yellow 2 and an Electric
    Beetaloo plate underneath. Also the source of the cutscene title card."""
    src = Image.open(os.path.join(HERE, '../art/logo_first_game.png')).convert('RGBA')
    W, H = 2260, 1300
    s = 1760 / src.width
    base = src.resize((1760, round(src.height * s)), Image.LANCZOS)
    bx, by = 70, 120
    a = Image.new('L', (W, H), 0); a.paste(base.getchannel('A'), (bx, by))
    # arcs radiating out behind the letters
    rng = random.Random(7)
    arcs = ''
    import math
    for ang, ln in [(-168, 190), (-150, 150), (-118, 120), (-64, 120), (-30, 170), (164, 170), (186, 200), (120, 110)]:
        cx, cy = 950, 527
        c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        x0, y0 = cx + c * 700, cy + s_ * 330
        x1, y1 = cx + c * (700 + ln * 1.6), cy + s_ * (330 + ln)
        arcs += bolt_svg(jag(rng, x0, y0, x1, y1, 6, 34), 6)
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        arcs += bolt_svg(jag(rng, mx, my, mx + rng.uniform(-120, 120), my + rng.uniform(-90, 90), 4, 18), 2.5)
    back = svgf(W, H, arcs, BLUR.replace('id="b"', 'id="g1"').format(9))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.alpha_composite(back)
    # the halo: the letters' outline grown and blurred, cyan inside a violet haze
    for rad, col, k in [(60, (150, 60, 255), .55), (22, (60, 220, 255), .9)]:
        g = a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(rad))
        g = g.point(lambda v: min(255, int(v * 1.9 * k)))
        layer = Image.new('RGBA', (W, H), col + (0,)); layer.putalpha(g)
        out.alpha_composite(layer)
    out.alpha_composite(base, (bx, by))
    defs = (BLUR.replace('id="b"', 'id="g1"').format(16) + lin('y', (0, '#fffbd0', 1), (.45, '#ffe14a', 1), (1, '#ff9a0a', 1))
            + lin('hl', (0, '#ffffff', .85), (.5, '#ffffff', 0)) + lin('pl', (0, '#5e1238', 1), (1, '#2b0618', 1))
            + lin('vt', (0, '#fffbd8', 1), (.55, '#ffe14a', 1), (1, '#ffb21a', 1)))
    T = 'font-family="Fredoka" font-weight="600" text-anchor="middle"'
    # the plate: a dark slab with zig-zag ends, a volt-yellow rim, the words in lit yellow
    px0, px1, py0, py1 = 470, 1800, 948, 1136
    zig = f'M{px0} {py0}H{px1}L{px1 + 40} {py0 + 60}L{px1 + 12} {py0 + 92}L{px1 + 56} {py1}H{px0}L{px0 - 40} {py1 - 60}L{px0 - 12} {py1 - 92}L{px0 - 56} {py0}z'
    plate = (f'<path d="{zig}" fill="#2a0414" opacity=".5" transform="translate(0 14)" filter="url(#g1)"/>'
             f'<path d="{zig}" fill="#46dcff" opacity=".7" filter="url(#g1)"/>'
             f'<path d="{zig}" fill="url(#pl)" stroke="#ffe14a" stroke-width="12" stroke-linejoin="round"/>'
             f'<path d="{zig}" fill="none" stroke="#fff6c0" stroke-width="3" stroke-linejoin="round" transform="translate(0 -1)"/>'
             f'<text x="{(px0 + px1) / 2}" y="{py1 - 50}" {T} font-size="118" letter-spacing="9" fill="none" stroke="#46dcff" stroke-width="22" stroke-linejoin="round" opacity=".55" filter="url(#g1)">ELECTRIC BEETALOO</text>'
             f'<text x="{(px0 + px1) / 2}" y="{py1 - 50}" {T} font-size="118" letter-spacing="9" fill="none" stroke="#1c0210" stroke-width="16" stroke-linejoin="round">ELECTRIC BEETALOO</text>'
             f'<text x="{(px0 + px1) / 2}" y="{py1 - 50}" {T} font-size="118" letter-spacing="9" fill="url(#vt)">ELECTRIC BEETALOO</text>')
    # the 2, leaning in over the S
    two = ''.join(f'<text x="0" y="0" {T} font-size="760" {a_}>2</text>' for a_ in [
        'fill="none" stroke="#46dcff" stroke-width="96" stroke-linejoin="round" opacity=".8" filter="url(#g1)"',
        'fill="#1c0210" stroke="#3a0820" stroke-width="74" stroke-linejoin="round" transform="translate(0 22)"',
        'fill="none" stroke="#3a0820" stroke-width="74" stroke-linejoin="round"',
        'fill="none" stroke="#ff8a00" stroke-width="34" stroke-linejoin="round"',
        'fill="url(#y)"', 'fill="url(#hl)"'])
    two = f'<g transform="translate(1950 940) rotate(9)">{two}</g>'
    # a sparkle or two on the gloss
    sp = ''.join(f'<path transform="translate({x} {y}) scale({k})" d="M0 -60C4 -18 18 -4 60 0C18 4 4 18 0 60C-4 18 -18 4 -60 0C-18 -4 -4 -18 0 -60z" fill="#fff"/>'
                 for x, y, k in [(1880, 420, .9), (2080, 760, .55), (420, 300, .6)])
    out.alpha_composite(svgf(W, H, plate + two + sp, defs))
    box = out.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    out = out.crop((max(0, box[0] - 8), max(0, box[1] - 8), min(W, box[2] + 8), min(H, box[3] + 8)))
    # an exact 2:1 canvas (clear margins), so the game imports it as 2048x1024 without stretching: a texture that is not
    # a power of two keeps no mipmaps in compressed form on the web, and the 11 MB raw logo was the web's biggest texture
    w, h = out.size
    pad = Image.new('RGBA', (max(w, 2 * h), max(h, (w + 1) // 2)), (0, 0, 0, 0))
    pad.paste(out, ((pad.width - w) // 2, (pad.height - h) // 2))
    out = pad
    out.save(ICONS + 'logo.png')
    print('logo', out.size)


logo()
print('sequel ui art done')
