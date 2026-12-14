#!/bin/sh
# Convert iPhone HDR video (HLG) to normal SDR colours, so it looks right next to everything else in an edit.
# Uses tools/luts/apple_hlg_to_sdr.cube, a 3D LUT learned from Apple's own HDR-to-SDR conversion of an iPhone clip.
#
#   tools/hdr_to_sdr.sh footage/IMG_0001.MOV work/IMG_0001_sdr.mp4
#   tools/hdr_to_sdr.sh footage/IMG_0001.MOV work/IMG_0001_sdr.mp4 1080     # also scale to 1080p (faster to work with)
#
# If the file isn't HLG it says so and does nothing. Writes a new file; the original is only read.
# On a Mac it encodes with the hardware encoder (fast); elsewhere with x264. Needs ffmpeg and ffprobe.
set -e
IN="$1"; OUT="$2"; H="$3"
[ -n "$IN" ] && [ -n "$OUT" ] || { echo "usage: $0 IN OUT [height]"; exit 2; }
LUT="$(cd "$(dirname "$0")" && pwd)/luts/apple_hlg_to_sdr.cube"
TRC=$(ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "$IN")
if [ "$TRC" != "arib-std-b67" ]; then
  echo "$IN is not HLG (colour transfer: ${TRC:-unknown}). Nothing to convert."; exit 0
fi
SCALE=""; [ -n "$H" ] && SCALE=",scale=-2:$H:flags=lanczos"
VF="scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le,lut3d='$LUT':interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv$SCALE,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q hevc_videotoolbox; then
  ENC="-c:v hevc_videotoolbox -b:v 60M -tag:v hvc1"
else
  ENC="-c:v libx264 -preset medium -crf 16"
fi
mkdir -p "$(dirname "$OUT")"
# shellcheck disable=SC2086
ffmpeg -v error -stats -y -i "$IN" -map 0:v:0 -map 0:a:0? -vf "$VF" $ENC \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 256k -movflags +faststart "$OUT"
echo "$OUT"
