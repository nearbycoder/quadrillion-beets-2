"""The sequel's app icon: the first game's beet on a stormy night sky with lightning, and the yellow "2" from the logo.

uv run --with pillow --with numpy --with scipy python art/icon.py

Reads art/icon_first_game.png (the first game's icon) and art/logo.png (the sequel logo). Writes
game/Assets/UI/appicon.png (the game's icon on every platform), art/icon.png, site/img/icon.png (180 px, the website's
favicon and touch icon), assets/icon.svg (the README's), the web build's favicon
(game/Assets/WebGLTemplates/Beets/TemplateData/icon.png) and the Xbox tiles and splash (game/Assets/Xbox/*.png)."""
import base64, io, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = 1024


def beet():
    """The beet and its leaves, cut out of the first icon's orange background."""
    a = np.asarray(Image.open(f'{ROOT}/art/icon_first_game.png').convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bg = (r > 175) & (g > 95) & (b < 120) & (r - g > 18) & (r - b > 120)
    lab, n = ndimage.label(~bg)
    keep = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    keep = ndimage.binary_fill_holes(ndimage.binary_opening(keep, iterations=2))
    alpha = ndimage.gaussian_filter(keep.astype(float), 1.2)
    im = Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), 'RGBA')
    return im.crop(im.getbbox())


def two():
    """The yellow 2 of the logo with its dark outline."""
    L = Image.open(f'{ROOT}/art/logo.png').convert('RGBA').crop((1690, 300, 2250, 930))
    a = np.asarray(L).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    warm = (r > 200) & (g > 110) & (r - b > 40)
    lab, n = ndimage.label(warm)
    core = ndimage.binary_fill_holes(lab == lab[450, 300])
    ring = ndimage.binary_dilation(core, iterations=36) & ((r + g + b) / 3 < 125) & (b < 120)
    shape = core | ring
    lab, n = ndimage.label(shape)
    shape = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    shape = ndimage.binary_closing(shape, iterations=8, border_value=0)    # the notch a sparkle leaves in the rim
    alpha = ndimage.gaussian_filter(shape.astype(float), 1.0) * (a[..., 3] / 255)
    im = Image.fromarray(np.dstack([a[..., :3], alpha * 255]).astype(np.uint8), 'RGBA')
    return im.crop(im.getbbox())


def sky():
    y, x = np.mgrid[0:S, 0:S].astype(float)
    d = np.hypot(x - S * .46, y - S * .42) / S
    stops = [(0, (186, 84, 255)), (.32, (104, 38, 214)), (.62, (44, 16, 120)), (1, (18, 8, 56))]
    out = np.zeros((S, S, 3))
    for (d0, c0), (d1, c1) in zip(stops, stops[1:]):
        t = np.clip((d - d0) / (d1 - d0), 0, 1)[..., None]
        m = ((d >= d0) & (d <= d1))[..., None]
        out = np.where(m, np.array(c0) * (1 - t) + np.array(c1) * t, out)
    out = np.where((d > 1)[..., None], np.array(stops[-1][1]), out)
    return Image.fromarray(out.astype(np.uint8)).convert('RGBA')


def bolt(draw, start, angle, length, width, rnd):
    pts, (x, y) = [start], start
    for i in range(9):
        a = angle + rnd.uniform(-.55, .55)
        step = length / 9
        x, y = x + math.cos(a) * step, y + math.sin(a) * step
        pts.append((x, y))
    draw.line(pts, fill=255, width=width, joint='curve')
    return pts


def lightning():
    """Forked bolts behind the beet: a wide cyan glow, then a white core."""
    rnd = random.Random(4)
    core = Image.new('L', (S, S))
    d = ImageDraw.Draw(core)
    for start, ang, ln, w in (((40, 120), .55, 520, 9), ((990, 70), 2.45, 560, 10), ((1010, 560), 3.0, 330, 7), ((20, 640), -.25, 300, 7)):
        pts = bolt(d, start, ang, ln, w, rnd)
        bolt(d, pts[4], ang + .7, ln * .45, max(3, w - 4), rnd)
    glow = core.filter(ImageFilter.GaussianBlur(18))
    layer = Image.new('RGBA', (S, S), (90, 220, 255, 0))
    layer.putalpha(glow.point(lambda v: min(255, v * 3)))
    white = Image.new('RGBA', (S, S), (235, 250, 255, 0))
    white.putalpha(core.filter(ImageFilter.GaussianBlur(1.2)))
    return layer, white


def main():
    im = sky()
    glow, white = lightning()
    im.alpha_composite(glow)
    im.alpha_composite(white)
    b = beet()
    k = 790 / b.height
    b = b.resize((round(b.width * k), 790), Image.LANCZOS)
    halo = Image.new('RGBA', (S, S), (120, 230, 255, 0))
    sh = Image.new('L', (S, S))
    sh.paste(b.getchannel('A'), ((S - b.width) // 2 - 50, 70))
    halo.putalpha(sh.filter(ImageFilter.GaussianBlur(26)).point(lambda v: v * .85))
    im.alpha_composite(halo)
    im.alpha_composite(b, ((S - b.width) // 2 - 50, 70))
    t = two()
    k = 500 / t.height
    t = t.resize((round(t.width * k), 500), Image.LANCZOS)
    shadow = Image.new('RGBA', (S, S), (20, 0, 30, 0))
    sh = Image.new('L', (S, S))
    sh.paste(t.getchannel('A'), (S - t.width - 40 + 10, S - t.height - 40 + 14))
    shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * .7))
    im.alpha_composite(shadow)
    im.alpha_composite(t, (S - t.width - 40, S - t.height - 40))
    icon = im.convert('RGB')                                                # app icons have no transparency
    icon.save(f'{ROOT}/game/Assets/UI/appicon.png', optimize=True)
    icon.save(f'{ROOT}/art/icon.png', optimize=True)
    icon.resize((180, 180), Image.LANCZOS).save(f'{ROOT}/site/img/icon.png', optimize=True)
    small = io.BytesIO()
    icon.resize((128, 128), Image.LANCZOS).save(small, 'PNG', optimize=True)
    data = base64.b64encode(small.getvalue()).decode()
    open(f'{ROOT}/assets/icon.svg', 'w').write(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 64 64">\n'
        '  <clipPath id="r"><rect width="64" height="64" rx="14"/></clipPath>\n'
        f'  <image width="64" height="64" clip-path="url(#r)" href="data:image/png;base64,{data}"/>\n</svg>\n')
    back = sky()
    back.alpha_composite(glow)
    back.alpha_composite(white)
    platforms(icon, back)


def platforms(icon, sky_im):
    """The web build's favicon and the Xbox app's tiles (the icon) and wide tile and splash (the logo)."""
    G = f'{ROOT}/game/Assets'
    icon.resize((192, 192), Image.LANCZOS).save(f'{G}/WebGLTemplates/Beets/TemplateData/icon.png', optimize=True)
    for name, n in (('small', 88), ('store', 100), ('tile', 300), ('large', 620)):
        icon.resize((n, n), Image.LANCZOS).save(f'{G}/Xbox/{name}.png', optimize=True)
    logo = Image.open(f'{ROOT}/art/logo.png').convert('RGBA')
    for name, (w, h), back in (('splash', (1240, 600), Image.new('RGBA', (1240, 600), (42, 8, 24, 255))),
                               ('wide', (620, 300), sky_im.resize((620, 620)).crop((0, 160, 620, 460)))):
        L = logo.copy()
        L.thumbnail((w * .86, h * .86), Image.LANCZOS)
        back.alpha_composite(L, ((w - L.width) // 2, (h - L.height) // 2))
        back.convert('RGB').save(f'{G}/Xbox/{name}.png', optimize=True)


if __name__ == '__main__': main()
