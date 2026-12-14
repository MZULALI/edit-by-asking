# Loudness

Deep dive: [loudness](../deep/loudness.md) (the numbers and the traps).

Setting how loud the finished video is, measured the way YouTube measures it (LUFS), with FFmpeg.

## When it helps

At the end of every video meant for YouTube, and any time the voice sounds quieter than the clips around it.

## Install

Needs only [FFmpeg](ffmpeg.md). `tools/loudness.sh` also uses Python 3 to read FFmpeg's measurement.

## How it was used in my video

I said: "Me talking is kind of quiet throughout the video, especially compared to the basketball clips themselves. Boost that so it's louder and matches best YouTube practice, but not just blindly." So it went in three steps:

1. Each line of my talking was leveled against the others, gently, at most 4 dB either way, with the same gain across a whole line so nothing jumps mid-sentence.
2. The whole voice track was set to about -16 LUFS, so clips sit under it.
3. The final mix was set to -14 LUFS with the true peak at most -1 dBTP, in two passes: one to measure, one to apply a single steady gain.

The check afterwards: integrated loudness, true peak, how much the voice varies from line to line, and whether any clip plays louder than my voice.

## Example

```sh
tools/loudness.sh renders/v7.mp4 renders/v7_final.mp4
```

What it does, from the project's master script:

```sh
# pass 1: measure
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json -f null -
# pass 2: apply, with the numbers pass 1 printed
ffmpeg -i mix.wav -af "loudnorm=I=-14:TP=-1.0:LRA=11:measured_I=-21.3:measured_TP=-4.1:measured_LRA=6.2:measured_thresh=-31.6:offset=0.4:linear=true" -ar 48000 out.wav
# check
ffmpeg -i out.wav -af ebur128=peak=true -f null -
```

## Gotchas

- `loudnorm` with `linear=true` silently switches to dynamic mode when the peaks are too high for one gain, and lands off target. Check the result (the script prints it).
- Level the voice before the final master.
- Always set `-ar 48000` on the output.

The numbers, a gain-plus-limiter alternative and the checks: [../deep/loudness.md](../deep/loudness.md).
