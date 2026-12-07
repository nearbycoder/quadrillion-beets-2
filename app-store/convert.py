"""Turns capture.sh's PNGs into the App Store JPEGs and rewrites screenshot-manifest.json.  convert.py PNG_DIR"""
import glob, json, os, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import DEVICES, TITLE

HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1]
kinds = {d: k for d, k, *_ in DEVICES + [TITLE]}
got = sorted(glob.glob(f'{src}/*__*.png'))
assert got, 'no screenshots in ' + src
for d in kinds:                                          # a new set replaces the old one completely
    for f in glob.glob(f'{HERE}/screenshots/{d}/*.jpg'): os.remove(f)
man = {}
for f in got:
    d, name = os.path.basename(f)[:-4].split('__')
    im = Image.open(f).convert('RGB')
    rel = f'screenshots/{d}/{name}.jpg'
    os.makedirs(f'{HERE}/screenshots/{d}', exist_ok=True)
    im.save(f'{HERE}/{rel}', quality=92, subsampling=0, optimize=True)
    man.setdefault(kinds[d], []).append(dict(file=rel, width=im.width, height=im.height))
order = [k for _, k, *_ in DEVICES]
man = {k: sorted(man[k], key=lambda e: e['file'].split('/')[-1]) for k in order if k in man}
json.dump(man, open(f'{HERE}/screenshot-manifest.json', 'w'), indent=2)
open(f'{HERE}/screenshot-manifest.json', 'a').write('\n')
print(sum(len(v) for v in man.values()), 'screenshots:', {k: len(v) for k, v in man.items()})
