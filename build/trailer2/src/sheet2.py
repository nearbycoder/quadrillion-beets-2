"""sheet2.py TRAILER.mp4 OUT.jpg: contact sheet of the finished trailer, one cell row per shot of tl2.SHOTS (the frames at
15/50/85% of its time on screen), labelled with its time code, shot, grade and section.
  uv run --with numpy --with scipy --with pillow python build/trailer2/src/sheet2.py out/beets2_radio_1440p.mp4 out/contact_sheet.jpg"""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl2
F = os.path.join(HERE, '..', 'fonts')
src, out = sys.argv[1], sys.argv[2]
W, H, lab, cols = 384, 216, 28, 3
shots = [s for s in tl2.SHOTS if s[1] - s[0] > .2]
cw = 3 * W + 16
rows = (len(shots) + cols - 1) // cols
img = Image.new('RGB', (cols * cw + 16, rows * (H + lab + 8) + 80), (11, 10, 18))
d = ImageDraw.Draw(img)
big = ImageFont.truetype(os.path.join(F, 'ChakraPetch-Bold.ttf'), 36)
mono = ImageFont.truetype(os.path.join(F, 'SpaceMono-Bold.ttf'), 16)
d.text((16, 18), f'RADIO BEETSBURG  //  {os.path.basename(src)}  //  {tl2.END:.1f} s  //  {len(shots)} SHOTS  //  128 BPM',
       font=big, fill=(34, 230, 255))
sec = lambda t: max((v, k) for k, v in tl2.SEC.items() if v <= t + 1e-6)[1]
def grab(t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', f'scale={W}:{H}:flags=area',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return Image.frombytes('RGB', (W, H), raw)
for i, (t0, t1, clip, at, look) in enumerate(shots):
    x, y = 8 + (i % cols) * cw, 80 + (i // cols) * (H + lab + 8)
    mm, ss = divmod(t0, 60)
    d.text((x, y + 4), f'{int(mm):02d}:{ss:06.3f}  {sec(t0)}  {clip:6} {look:6} {t1 - t0:5.2f}s', font=mono,
           fill=(255, 43, 214) if look in ('on', 'surge') else (242, 247, 255))
    for k, f in enumerate((.15, .5, .85)):
        img.paste(grab(t0 + (t1 - t0) * f), (x + k * (W + 4), y + lab))
img.save(out, quality=86); print(out, img.size)
