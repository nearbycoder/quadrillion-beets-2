"""Grades a clip with look.py's power-on grade (or power-off), frame by frame, for the site's loops (lane MK).

  uv run --with numpy --with pillow python build/trailer2/src/mk_grade.py IN.mp4 OUT.mp4 WIDTH [on|off] [amount]

OUT is near-lossless H.264 (crf 10) at WIDTH; site/tools/encode.sh makes the web encodes from it.
"""
import subprocess, sys
import numpy as np
from PIL import Image
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look

src, dst, W = sys.argv[1], sys.argv[2], int(sys.argv[3])
mode = sys.argv[4] if len(sys.argv) > 4 else 'on'
amt = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', src],
                       capture_output=True, text=True, check=True).stdout.strip().split(',')
w0, h0, fps = int(probe[0]), int(probe[1]), probe[2]
H = round(h0 * W / w0 / 2) * 2
rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', fps, '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
n = 0; size = W * H * 3
while True:
    raw = rd.stdout.read(size)
    if len(raw) < size: break
    im = Image.frombytes('RGB', (W, H), raw)
    im = look.grade_on(im, amt) if mode == 'on' else look.grade_off(im, amt, seed=n % 7)
    wr.stdin.write(im.tobytes()); n += 1
wr.stdin.close(); wr.wait(); rd.wait()
print(dst, n, 'frames')
