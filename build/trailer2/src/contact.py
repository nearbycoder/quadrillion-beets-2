"""Contact sheet of the draft clips: three frames per shot (15/50/85%) with the shot id and its note from shots.json.
  python3 build/trailer2/src/contact.py FRAMES_DIR OUT.jpg   (frames named <shot>_<1-3>.jpg, 384x216)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, '..', 'fonts')
src, out = sys.argv[1], sys.argv[2]
shots = json.load(open(os.path.join(HERE, '..', 'shots', 'shots.json')))
shots = shots if isinstance(shots, list) else shots.get('shots', shots)
ids = sorted({f.rsplit('_', 1)[0] for f in os.listdir(src) if f.endswith('.jpg')})
note = {}
for s in (shots if isinstance(shots, list) else []):
    if isinstance(s, dict): note[s.get('id', s.get('name'))] = s.get('purpose', '')
W, H, cols, lab = 384, 216, 2, 26
cw = 3 * W + 8
img = Image.new('RGB', (cols * cw + 8, ((len(ids) + cols - 1) // cols) * (H + lab + 6) + 70), (11, 10, 18))
d = ImageDraw.Draw(img)
big = ImageFont.truetype(os.path.join(F, 'ChakraPetch-Bold.ttf'), 34)
mono = ImageFont.truetype(os.path.join(F, 'SpaceMono-Bold.ttf'), 15)
d.text((12, 14), 'RADIO BEETSBURG  //  DRAFT 1280x720p60  //  %d SHOTS' % len(ids), font=big, fill=(34, 230, 255))
for i, n in enumerate(ids):
    x, y = 8 + (i % cols) * cw, 70 + (i // cols) * (H + lab + 6)
    d.text((x, y + 3), f'{n}  {note.get(n, "")}'[:120], font=mono, fill=(255, 43, 214) if n[0] in 'DE' else (242, 247, 255))
    for k in (1, 2, 3):
        p = os.path.join(src, f'{n}_{k}.jpg')
        if os.path.exists(p): img.paste(Image.open(p), (x + (k - 1) * W, y + lab))
img.save(out, quality=86); print(out, img.size)
