# Timestamps, variable frame rate and sync

Phones and screen recorders don't film at a perfectly steady frame rate. Most tools assume they do. Mismatches between "frame number" and "time" were behind several sync bugs in this project.

## What phone footage really looks like

Measured on the project's iPhone clips (4K, "60 fps"):

| File | `r_frame_rate` | `avg_frame_rate` | Frames | Duration |
|---|---|---|---|---|
| Talking take | 60/1 | 59.972 | 81,342 | 1356.32 s |
| Basketball take | 60/1 | 59.97 | 45,802 | 763.72 s |
| Screen recording on a Mac | 240/1 | 44.34 | 411 | 9.26 s |

- `r_frame_rate` is the rate the container advertises. `avg_frame_rate` is frames divided by duration. When they differ, the timestamps carry the truth.
- The talking take has no missing frames, yet its last frame is at 1356.308 s, where counting frames at 60 fps says 1355.710 s: **0.6 s of drift** by the end. Its time base is 1/600 s, so a 60 fps step is 10 ticks; a few hundred steps of 11 ticks explain the drift. Anything that maps "frame k" to "k / 60 s" is wrong by up to 0.6 s late in the clip, while the sound (which is continuous) is right.
- The screen recording only writes a frame when the screen changes: 58 gaps in 9 s, one of them six frames long. Frame-index math there is off by seconds.

## Checking a file

```python
import subprocess, sys
f = sys.argv[1]
out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                      "-of", "csv=p=0", f], capture_output=True, text=True).stdout.split()
t = sorted(float(x) for x in out if x not in ("", "N/A"))
d = [b - a for a, b in zip(t, t[1:])]
nominal = min(d, key=lambda x: abs(x - sorted(d)[len(d) // 2]))          # the usual frame step
gaps = [(t[i], d[i]) for i in range(len(d)) if d[i] > nominal * 1.5]
print(f"{len(t)} frames over {t[-1] - t[0]:.3f} s = {len(t) / (t[-1] - t[0] + nominal):.3f} fps average, usual step {nominal * 1000:.2f} ms")
print(f"{len(gaps)} gaps (a frame or more missing); the first few:")
for at, dd in gaps[:5]:
    print(f"   at {at:9.3f} s: {dd * 1000:.1f} ms step ({dd / nominal - 1:.0f} frame(s) missing)")
k = len(t) - 1
print(f"frame {k} is at {t[k]:.3f} s; counting frames at a fixed rate puts it at {k * nominal:.3f} s ({(t[k] - k * nominal) * 1000:+.0f} ms off)")
```

Packet timestamps come from the container, so nothing is decoded, but on a 23 minute 4K file it still took about 3 minutes. For a quick look, add `-read_intervals "%+30"` to check only the first 30 s.

## The fix: one constant-rate working copy, or always use time

**Option 1: conform once.** Make every working file constant frame rate on the timeline's rate. `fps=60` duplicates or drops frames to follow the timestamps, so picture stays locked to sound:

```sh
ffmpeg -i screen.mov -vf "fps=60" -c:v libx264 -crf 16 -c:a copy screen_cfr.mp4
```

After this, frame k really is k / 60 s. The project's render pipeline ran `fps=60` on every piece for this reason.

**Option 2: never count frames, always seek by time.** `-ss <seconds>` in FFmpeg uses timestamps. Store times in seconds everywhere (cut lists, tracks, captions) and convert to frames only at the end, from the output's constant rate.

## Traps

- **OpenCV.** `cv2.VideoCapture` reports `CAP_PROP_FPS` as the average (44.34 for the screen recording) and seeking with `CAP_PROP_POS_FRAMES` lands on the nearest keyframe on many builds. Read sequentially and take each frame's own time from `CAP_PROP_POS_MSEC`, or decode with FFmpeg to raw frames on a constant grid (`-vf fps=60 -f rawvideo -pix_fmt bgr24 -`), which is what the project's tracking scripts did.
- **Trackers and pose data saved per frame.** Save the frame's time with every row. A track saved as "frame 1234" from one decoder and applied to frames from another drifts.
- **Whisper's times are audio time.** They're correct against the sound. Map them to picture through timestamps, not frame counts.
- **AAC adds silence.** Every AAC encode adds priming samples at the start (1024 or more). Joining many short AAC pieces adds up gaps and drift. Build the whole soundtrack as one WAV, encode it once, and mux it with the joined picture.
- **Each piece's sound must be exactly its picture's length.** A piece of n frames at 60 fps gets exactly `n / 60 × 48000` samples, trimmed or padded. Without that, one render was 5 frames off by 2:16.
- **Mixed frame rates.** A 30 fps clip on a 60 fps timeline shows each frame twice; that's fine. A 24 fps clip on 60 fps has uneven repeats (judder) that look like stutter on slow pans. Conform with `fps=60` and accept it, or slow it down instead.
- **Slow-motion clips.** iPhone slow motion is recorded at 120 or 240 fps and flagged to play slowly in Photos. In FFmpeg it plays at real speed. To get the slow look: `setpts=4*PTS` (240 to 60), then `fps=60`.
- **Interpolated slow motion.** `minterpolate=fps=240:mi_mode=mci` invents frames between real ones. It works on simple motion and tears on hands, balls and crossing bodies. The project made 240 fps (and later 480 fps) versions of one shot for its slow-motion moment and checked every frame for pops ([chunked-rendering.md](chunked-rendering.md)).

## Proving sync

- Count frames of every rendered piece with `ffprobe -count_frames -show_entries stream=nb_read_frames` and compare with what the timeline expects. The project refused to join if any piece was off by one.
- Clap or a ball bounce: find the transient in the sound (largest jump in 10 ms level) and the frame where it visibly happens. They should be within one frame.
- For two recordings of the same moment (two cameras, camera and mic), see [../problems/second-camera-or-mic.md](../problems/second-camera-or-mic.md).
