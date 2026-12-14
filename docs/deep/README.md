# Deep docs

How the work in the video actually got done: the filtergraphs, thresholds, math and failure stories, with code that was run while writing each page. These are for an agent to read for ideas and traps, then build what fits the footage in front of it. The numbers came from one project; measure your own.

| Page | What's in it |
|---|---|
| [speech-cutting.md](speech-cutting.md) | Snapping cuts to real sound, pauses, overlaps, clicks and crossfades, speed control for slow talkers |
| [ffmpeg-filtergraphs.md](ffmpeg-filtergraphs.md) | The project's real graphs, flag by flag |
| [timestamps-and-vfr.md](timestamps-and-vfr.md) | Phone frame rates, drift, sync traps |
| [color-pipelines.md](color-pipelines.md) | iPhone HDR to SDR: Apple's converter, a learned LUT, zscale, tags |
| [loudness.md](loudness.md) | Targets, two-pass loudnorm, gain plus limiter, leveling |
| [voice-matching.md](voice-matching.md) | Voice/noise split, mic rub, mic matching, room tone, why heavy denoise sounds tinny |
| [blender-headless.md](blender-headless.md) | Scripts, solved cameras, mattes, render engines, GPUs, cloud |
| [tracking.md](tracking.md) | Detection, tracking, missed frames, id switches, per-frame verification |
| [pose.md](pose.md) | Skeletons, 2D to 3D, smoothing, foot locking |
| [lidar-scans.md](lidar-scans.md) | Phone scans for real dimensions and camera solves |
| [code-layouts.md](code-layouts.md) | Timed graphics with Pillow or Remotion, and what they cost |
| [chunked-rendering.md](chunked-rendering.md) | Crash-safe chunks, frame counts, pops, many machines |
| [model-grader.md](model-grader.md) | A second model judging renders, and how it fails |

Common problems beyond what this project needed, with the same depth: [../problems/](../problems/).
