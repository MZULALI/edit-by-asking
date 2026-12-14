# iPhone HDR to normal colors

Deep dive: [color-pipelines](../deep/color-pipelines.md) (HLG, PQ, LUTs, zscale, tags).

iPhones film in HDR (a format called HLG) by default. This turns it into normal (SDR) video so it matches everything else.

## When it helps

Any time iPhone footage is mixed with graphics, screen recordings, renders or clips from other cameras, or when a tool reads the frames (OpenCV, YOLO). Treated as normal video, HLG looks flat and gray, and it won't match anything made in normal colors.

To see if a file is HLG: `ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 clip.mov` prints `arib-std-b67`.

## Install

Needs only [FFmpeg](ffmpeg.md). The color table is in this repo: `tools/luts/apple_hlg_to_sdr.cube`.

## How it was used in my video

Apple's own converter (`avconvert`, built into macOS) gives the look Apple intends, but at 4K it only makes 30 fps, and my footage is 4K at 60 fps. So the agent converted the clip once with Apple's tool at 1080p, matched frames of that against the HDR original, and learned Apple's conversion as a 3D color table (a LUT, 33×33×33). Every piece of footage then went from the 4K original through that table, at full resolution and 60 fps. It was tested on frames held back from the learning, and pieces made through it later matched the finished edit within one or two code values.

That table is `tools/luts/apple_hlg_to_sdr.cube`. It was made in this project, from my footage, and it's MIT licensed with the rest of the repo.

## Example

```sh
tools/hdr_to_sdr.sh footage/IMG_0001.MOV work/IMG_0001_sdr.mp4          # full size
tools/hdr_to_sdr.sh footage/IMG_0001.MOV work/IMG_0001_sdr.mp4 1080     # 1080p working copy
python tools/cut.py footage/IMG_0001.MOV work/IMG_0001.cuts.json renders/v1.mp4 --sdr   # convert while cutting
```

The filter chain inside them (from the project's render scripts):

```
scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le,
lut3d=tools/luts/apple_hlg_to_sdr.cube:interp=tetrahedral,
scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,
setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv
```

On a Mac, Apple's converter by itself: `avconvert --preset Preset1920x1080 --source in.MOV --output out.mov`.

## Gotchas

- The table was learned from one outdoor clip on one iPhone. For very different footage, compare a frame against Apple's own conversion first.
- Tag the output as BT.709 (`setparams`), and join only pieces encoded the same way.
- Convert before anything reads the frames (blur, tracking, pose).

How the table was learned (with the script), zscale tone mapping, and the tagging traps: [../deep/color-pipelines.md](../deep/color-pipelines.md).
