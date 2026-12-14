# FFmpeg

Deep dive: [ffmpeg-filtergraphs](../deep/ffmpeg-filtergraphs.md) (every graph flag by flag); [timestamps-and-vfr](../deep/timestamps-and-vfr.md) (sync and phone frame rates); [speech-cutting](../deep/speech-cutting.md) (cutting talking).

A free command-line program that reads, cuts, converts, mixes and writes almost any video or audio file.

## When it helps

Nearly always. Cutting, joining, speeding up, color conversion, audio levels, beeps, exporting. Most other tools here need it installed too.

## Install

- **macOS:** `brew install ffmpeg` (needs [Homebrew](https://brew.sh))
- **Windows:** `winget install Gyan.FFmpeg`, then open a new terminal
- **Linux:** `sudo apt install ffmpeg` (Debian/Ubuntu) or your distro's package

Check it with `ffmpeg -version`. Some checks here use the `scdet` filter, which needs FFmpeg 5 or newer.

## How it was used in my video

Every cut of my talking was rendered straight from the iPhone original: each kept piece seeked, converted from HDR to normal color, sped up to 1.2x, and joined. Its sound was trimmed to exactly the length of its picture so nothing drifted. FFmpeg also measured loudness, found silences and cuts in renders, made the court background sound from my pauses, and did the final -14 LUFS master. ffprobe (it comes with FFmpeg) counted frames to prove each piece was the right length.

## Example

Keep two spans of a 60 fps clip, join them, and play the result at 1.2x (adapted from the project's talking-cut renderer; [`tools/cut.py`](../../tools/cut.py) does this for any cut list):

```sh
ffmpeg -ss 3.20 -t 6.6 -i in.mov -ss 14.00 -t 17.5 -i in.mov -filter_complex \
 "[0:v]setpts=PTS-STARTPTS[v0];[0:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st=6.58:d=0.02[a0];
  [1:v]setpts=PTS-STARTPTS[v1];[1:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st=17.48:d=0.02[a1];
  [v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a];[v]setpts=PTS/1.2,fps=60[vo];[a]atempo=1.2[ao]" \
 -map "[vo]" -map "[ao]" -c:v libx264 -crf 18 -c:a aac out.mp4
```

Other one-liners that came up:

```sh
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,color_transfer -of compact in.mov
ffmpeg -i in.mov -vf "fps=1/10,scale=320:-2,tile=6x5" -frames:v 1 sheet.jpg      # a sheet of frames, one every 10 s
ffmpeg -i in.mp4 -af silencedetect=n=-45dB:d=0.5 -f null -                         # where it goes silent
```

## Gotchas

- **Sync drifts over many cuts** unless each piece is a whole number of frames and its sound is trimmed to match. One render was 5 frames off by 2:16.
- **Joining without re-encoding** (`-c copy`) only works when every piece was encoded the same way. Pieces from different settings gave a violet sky and a yellow ball.
- **Put `-ss` before `-i`** for fast seeking. When re-encoding it is still frame-accurate.
- **Tag the colors.** Add `setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709` after a conversion, or players guess, and some guess wrong.
- On a Mac, `hevc_videotoolbox` encodes many times faster than `libx264`.
- Short fades (20 ms) on the sound at every cut stop clicks.

License: LGPL/GPL, [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html).
