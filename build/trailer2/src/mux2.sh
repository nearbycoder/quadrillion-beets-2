#!/bin/bash
# mux2.sh PICTURE.mp4 MIX.wav OUT_DIR: Radio Beetsburg's deliverables (lane TR2-B).
#   beets2_radio_1440p.mp4   master: x264 crf 18 slow, high@5.1, AAC 320k (the off grade's grain is most of its size)
#   beets2_radio_1080p.mp4   x264 crf 19 slow, high@4.2, AAC 192k
#   beets2_radio_web1080.mp4 for the site: two-pass x264 high to fit 25 MB (WEB_KBPS), a touch of denoise first so the bits go
#                            to the picture rather than the grade's grain; faststart. TR2-C: veryslow, aq-mode 3, psy-rd 1.0/0.15,
#                            deblock -1, 5 B-frames, 6 refs, a lighter denoise and 1880k video + AAC 160k: SSIM against the master
#                            in the surge (39.4-58.1 s) .853 -> .864 and over the whole film .869 -> .882, file 23.9 -> 24.8 MB (measured, TR2-C)
#   trailer.vtt              the burnt-in captions (edit2.py vtt)
# Every encode takes its sound from MIX.wav (never from another AAC), and every file is measured (ebur128, true peak).
set -euo pipefail
PIC=$1; MIX=$2; O=$3; HERE=$(cd "$(dirname "$0")" && pwd)
WEB_KBPS=${WEB_KBPS:-1880}
X264="aq-mode=3:psy-rd=1.0,0.15:deblock=-1,-1:bframes=5:ref=6"
TITLE="Quadrillion Beets 2: Electric Beetaloo - Radio Beetsburg (launch trailer)"
mkdir -p "$O"; T=$(mktemp -d)
COL=(-color_primaries bt709 -color_trc bt709 -colorspace bt709)
ffmpeg -v error -y -i "$PIC" -i "$MIX" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -profile:v high -level 5.1 "${COL[@]}" \
  -c:a aac -b:a 320k -ar 48000 -shortest -movflags +faststart -metadata title="$TITLE" "$O/beets2_radio_1440p.mp4"
ffmpeg -v error -y -i "$PIC" -i "$MIX" -map 0:v -map 1:a -vf scale=1920:1080:flags=lanczos -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p \
  -profile:v high -level 4.2 "${COL[@]}" -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart -metadata title="$TITLE" "$O/beets2_radio_1080p.mp4"
WV="scale=1920:1080:flags=lanczos,hqdn3d=1:1:3:3"
ffmpeg -v error -y -i "$PIC" -vf "$WV" -c:v libx264 -preset veryslow -x264-params $X264 -b:v ${WEB_KBPS}k -maxrate 6000k -bufsize 8000k -pass 1 -passlogfile "$T/p" \
  -pix_fmt yuv420p -profile:v high -level 4.2 "${COL[@]}" -an -f mp4 /dev/null
ffmpeg -v error -y -i "$PIC" -i "$MIX" -map 0:v -map 1:a -vf "$WV" -c:v libx264 -preset veryslow -x264-params $X264 -b:v ${WEB_KBPS}k -maxrate 6000k -bufsize 8000k -pass 2 \
  -passlogfile "$T/p" -pix_fmt yuv420p -profile:v high -level 4.2 "${COL[@]}" -c:a aac -b:a 160k -ar 48000 -shortest -movflags +faststart \
  -metadata title="$TITLE" "$O/beets2_radio_web1080.mp4"
rm -rf "$T"
uv run --with numpy --with scipy --with pillow python "$HERE/edit2.py" - vtt "$O/trailer.vtt"
for f in "$O"/beets2_radio_*.mp4; do
  printf '%s  %s bytes  ' "$(basename "$f")" "$(stat -f %z "$f")"
  ffmpeg -nostats -i "$f" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):" | tr -s ' ' | tr '\n' ' '; echo
done
