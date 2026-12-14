#!/bin/sh
# Set a finished video's loudness for YouTube: -14 LUFS integrated, true peak at most -1 dBTP.
# Two passes: the first measures, the second applies one steady gain (linear), so quiet and loud parts keep
# their balance. The picture is copied untouched.
#
#   tools/loudness.sh renders/v7.mp4 renders/v7_loud.mp4
#   tools/loudness.sh renders/v7.mp4 renders/v7_loud.mp4 -16      # another target, e.g. -16 for podcasts
#
# Works on audio files too (out.wav). Prints the measured result at the end. Needs ffmpeg and python3.
set -e
IN="$1"; OUT="$2"; T="${3:--14}"
[ -n "$IN" ] && [ -n "$OUT" ] || { echo "usage: $0 IN OUT [target_LUFS]"; exit 2; }
M=$(ffmpeg -hide_banner -nostats -i "$IN" -vn -af "loudnorm=I=$T:TP=-1.0:LRA=11:print_format=json" -f null - 2>&1 | sed -n '/^{/,/^}/p')
set -- $(echo "$M" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['input_i'], d['input_tp'], d['input_lra'], d['input_thresh'], d['target_offset'])")
echo "before: $1 LUFS, true peak $2 dBTP"
AF="loudnorm=I=$T:TP=-1.0:LRA=11:measured_I=$1:measured_TP=$2:measured_LRA=$3:measured_thresh=$4:offset=$5:linear=true"
mkdir -p "$(dirname "$OUT")"
case "$OUT" in
  *.wav) ffmpeg -v error -y -i "$IN" -vn -af "$AF" -ar 48000 -c:a pcm_s24le "$OUT" ;;
  *)     ffmpeg -v error -y -i "$IN" -map 0:v? -map 0:a:0 -c:v copy -af "$AF" -ar 48000 -c:a aac -b:a 320k -movflags +faststart "$OUT" ;;
esac
ffmpeg -hide_banner -nostats -i "$OUT" -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I:|Peak:)" | tail -2 | sed 's/^ */after: /'
