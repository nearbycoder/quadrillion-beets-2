"""sublist.py LIST.txt OUT.txt SHOT [SHOT...] (lane TR2-B): a shot list with only some shots, for re-filming them.
The list's head (everything before the first '# ') is kept; each shot is its '# NAME:' block up to and including 'end'."""
import sys
src, out, want = sys.argv[1], sys.argv[2], set(sys.argv[3:])
lines = open(src).read().splitlines()
head, blocks, cur = [], [], None
for l in lines:
    if l.startswith('# '):
        cur = [l]; blocks.append(cur)
    elif cur is None: head.append(l)
    else: cur.append(l)
keep = [b for b in blocks if b[0][2:].split(':')[0] in want]
missing = want - {b[0][2:].split(':')[0] for b in keep}
if missing: sys.exit(f'not in {src}: {sorted(missing)}')
open(out, 'w').write('\n'.join(head + [l for b in keep for l in b]) + '\n')
print(out, len(keep), 'shots')
