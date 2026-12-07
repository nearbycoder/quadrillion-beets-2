"""python guide/previews.py: the guide's preview pictures for the website, from the finished PDF.
site/img/guide.webp is the cover at 760x984; guide2.webp and guide3.webp are two inside pages at 560x725."""
import subprocess, tempfile, os
from PIL import Image
PDF, OUT = 'site/strategy-guide.pdf', 'site/img/'
for name, page, size in (('guide', 1, (760, 984)), ('guide2', 6, (560, 725)), ('guide3', 14, (560, 725))):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['pdftoppm', '-r', '200', '-f', str(page), '-l', str(page), '-png', '-singlefile', PDF, f'{d}/p'], check=True)
        im = Image.open(f'{d}/p.png').convert('RGB')
    w, h = im.size; want = size[0] / size[1]
    if w / h > want: c = round(h * want); im = im.crop(((w - c) // 2, 0, (w - c) // 2 + c, h))
    else: c = round(w / want); im = im.crop((0, (h - c) // 2, w, (h - c) // 2 + c))
    im.resize(size, Image.LANCZOS).save(f'{OUT}{name}.webp', quality=86, method=6)
    print(f'{OUT}{name}.webp', size, f'page {page}', f'{os.path.getsize(f"{OUT}{name}.webp") // 1024} KB')
