# FFmpeg filtergraphs, flag by flag

The graphs this project actually rendered with, and why each part is there. Every graph here was run on test clips while writing this page. Use them to build your own; change the parts, keep the reasons.

## The talking piece

One kept span of the phone original, converted from iPhone HDR to SDR, sped up, at an exact frame count:

```sh
ffmpeg -ss 12.340 -t 6.200 -i IMG_0001.MOV -an \
  -vf "setpts=(PTS-STARTPTS)/1.2,fps=60,\
scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le,\
lut3d=tools/luts/apple_hlg_to_sdr.cube:interp=tetrahedral,\
scale=3840:2160:out_color_matrix=bt709:out_range=tv:flags=lanczos,format=yuv420p10le,\
setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv" \
  -frames:v 310 -c:v hevc_videotoolbox -profile:v main10 -b:v 80M -tag:v hvc1 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 piece_0042.mov
```

| Part | Why |
|---|---|
| `-ss 12.340` before `-i` | Input seeking: jumps to the keyframe before 12.34 s and decodes forward, dropping frames until 12.34. Fast, and exact when re-encoding. After `-i` it would decode everything from the start |
| `-t 6.200` (span + 0.1 s) | A little more than needed, so `-frames:v` decides the length, not a rounding of `-t` |
| `-an` | The sound is built separately, as one continuous track, and joined at the end. Per-piece AAC adds priming samples at every join |
| `setpts=(PTS-STARTPTS)/1.2` | Restart time at 0, then play 1.2x faster. Only for a speed change |
| `fps=60` | Back onto a steady 60 fps grid: drops frames evenly after a speed-up, and makes phone video (really 59.97 fps with gaps) constant. See [timestamps-and-vfr.md](timestamps-and-vfr.md) |
| `scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le` | Convert YUV to 16-bit RGB with the right matrix. The LUT works in RGB, and 16 bits avoids banding in skies |
| `lut3d=...:interp=tetrahedral` | The HDR-to-SDR look. Tetrahedral interpolation is smoother than trilinear between LUT points. See [color-pipelines.md](color-pipelines.md) |
| `scale=...:out_color_matrix=bt709:out_range=tv:flags=lanczos` | Back to YUV with the SDR matrix, limited range, sharp resize |
| `format=yuv420p10le` | 10-bit, so gradients survive another generation of encoding |
| `setparams=...` | Writes the color tags into the frames. The `-color_*` output flags alone were not enough: with them only, the file still said HLG |
| `-frames:v 310` | Exactly the frame count the timeline expects: `round(span / speed × fps)` |
| `hevc_videotoolbox -b:v 80M -tag:v hvc1` | Apple's hardware encoder: many times faster than x265. It takes a bitrate, not a quality setting; 80 Mb/s for 4K intermediates, 140 Mb/s for the 4K master. `hvc1` makes QuickTime open it |

On Linux or Windows, swap the encoder for `-c:v libx265 -crf 16 -preset medium -pix_fmt yuv420p10le` (slow), or `-c:v prores_ks -profile:v 2` for an intermediate that edits fast and is large.

## Joining pieces

Two ways, and the difference matters:

```sh
# concat demuxer: stream copy, no re-encode. Fast. Only safe when every piece was encoded identically
printf "file '%s'\n" work/pieces/*.mov > list.txt
ffmpeg -f concat -safe 0 -i list.txt -i voice.wav -map 0:v -map 1:a -c:v copy \
  -af "alimiter=limit=0.84:attack=5:release=60:level=disabled" -c:a aac -b:a 320k -movflags +faststart out.mp4

# concat filter: decodes and re-encodes. Slower. Works with anything
ffmpeg -i a.mov -i b.mov -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" out.mp4
```

- The demuxer copies each piece's compressed frames. A decoder reading the joined file uses the first piece's parameter sets for all of them. In this project, pieces encoded with different color settings came out with a violet sky and a yellow ball after a stream-copy join. Same encoder, same settings, same tags, or use the filter.
- `alimiter=limit=0.84` is a soft ceiling at about -1.5 dBFS after the voice gain, so a loud word doesn't clip. `level=disabled` stops it from raising everything to the ceiling.
- `-movflags +faststart` puts the index at the front, so the file plays while it uploads or downloads.

## A soft round blur on a few frames

Used to patch frames where a face blur had missed. Crop the region, blur it, give it a round alpha with a soft edge, lay it back only on the frames that need it:

```sh
ffmpeg -i in.mp4 -filter_complex "\
[0:v]split[a][b];\
[b]crop=120:120:260:40,gblur=sigma=20,format=yuva444p,\
geq=lum='p(X,Y)':cb='p(X,Y)':cr='p(X,Y)':a='255*clip((60-hypot(X-60,Y-60))/(60*0.25),0,1)'[bl];\
[a][bl]overlay=260:40:enable='between(n,10,20)':format=yuv444,format=yuv420p[v]" \
  -map "[v]" -map 0:a? -c:v libx264 -crf 17 -c:a copy out.mp4
```

- `crop=W:H:X:Y` is a square around the head; the radius here is 60 px.
- `gblur=sigma=20`: heavy enough that no feature survives. The project used `sigma=34` at 4K.
- `geq ... a=...`: alpha 255 inside the circle, falling to 0 over the outer quarter of the radius. A hard-edged circle looks like a sticker.
- `enable='between(n,10,20)'`: frames 10 to 20 only (`n` counts frames, `t` is seconds).
- For 10-bit sources, use `format=yuva444p10le` and `a='1023*clip(...)'`.
- In zsh, don't build this from variables as `$Y:enable`: `:e` is a zsh modifier and silently eats the `e`. Use `${Y}`.

## Picture-in-picture grid over a blurred speaker

A way to show several clips while someone keeps talking: the speaker blurred and darkened behind, the clips in a grid on top, muted.

```sh
ffmpeg -i talk.mp4 -i c1.mp4 -i c2.mp4 -i c3.mp4 -i c4.mp4 -filter_complex "\
[0:v]fps=60,scale=1280:720,boxblur=20:2,eq=brightness=-0.08[bg];\
[1:v]scale=400:225[t1];[2:v]scale=400:225[t2];[3:v]scale=400:225[t3];[4:v]scale=400:225[t4];\
[bg][t1]overlay=228:123:shortest=1[o1];[o1][t2]overlay=652:123[o2];\
[o2][t3]overlay=228:372[o3];[o3][t4]overlay=652:372,format=yuv420p[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 18 -c:a aac out.mp4
```

- `-map 0:a` keeps only the speaker's sound. The clips' own sound under a voice was the most common mistake in this project.
- `boxblur=20:2` (radius 20, two passes) is cheap and smooth; `eq=brightness=-0.08` pushes the background back so the tiles read.
- Chained `overlay`s instead of `xstack`: `xstack` leaves the gaps between tiles uninitialized (they came out green) unless you give it a `fill` color.

## Analysis graphs

These print measurements instead of making video:

```sh
ffmpeg -i in.mp4 -af silencedetect=n=-45dB:d=0.5 -f null -                 # silence_start / silence_end lines
ffmpeg -i in.mp4 -an -vf "scale=480:-2,scdet=threshold=12" -f null -       # lavfi.scd.time = each cut
ffmpeg -i in.mp4 -af ebur128=peak=true -f null -                           # I: integrated LUFS, Peak: true peak
ffmpeg -i in.mp4 -af "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level" -f null -
ffmpeg -i in.mp4 -vf "fps=1/10,scale=320:-2,tile=6x5" -frames:v 1 sheet.jpg  # one picture of the whole clip
```

`scdet` at 480 px wide is fast and still finds hard cuts; threshold 12 worked for this footage (lower finds more, including fast motion). Cut times closer than 0.4 s apart are flash cuts.

## Small things that cost time

- `-ss` with `-c copy` cuts at keyframes only. The cut lands up to a second early. Re-encode for exact cuts.
- `-shortest` with AAC audio can drop the last video frame. Leave it off and trim deliberately.
- Untagged RGB converted to YUV uses BT.601 by default. Graphics rendered as PNG and laid over BT.709 video shift slightly in color unless converted with `out_color_matrix=bt709`.
- `-pix_fmt yuv420p` for anything going to a browser, phone or upload. 4:2:2 and 4:4:4 won't play in many places.
- Audio intermediates as `pcm_s24le` WAV. Every AAC encode loses a little and adds a delay.
