# A vertical cut for Shorts, TikTok and Reels

**The problem.** The video was made 16:9 for YouTube. A vertical version needs 9:16, and simply fitting the wide picture into a tall frame leaves it tiny.

## What went wrong in this project first

The first vertical cut of this video shrank the finished 16:9 layout onto a beige vertical canvas, cropped out the tripod shot, and opened slowly. Everything sat small in the middle of the phone screen. It was thrown out and rebuilt vertical-first:

- **Every shot fills the 9:16 frame edge to edge.** No canvas, no letterbox.
- **A single shot is a full-bleed crop of the 4K source.** A 9:16 window at full height shows 1215 of the 3840 px width, so the crop has to follow the subject.
- **The window follows the subject per clip:** the person, the ball, the hoop, the arena, the sun. The project read keyframes off 10-column grid sheets of each clip; for talking shots it centered on the face (measured with Apple Vision) with a slow 6% push, so a held line never sits still.
- **Comparisons are stacked**, two panels of 9:8 each, with big labels inside each panel. Then one panel grows to fill the frame and plays in full with its real sound, back to the stack, then the other.
- **Clips with burned-in captions** inside the window were pushed in 1.3–1.35x so the old captions fell off the bottom.
- **Text for a phone:** at 1080 px wide, prompt cards at 58 px, labels at 75 px, a big title at 145 px. Nothing in the bottom 20% (captions and buttons) or the right-edge button column.
- **Length:** 2:52, so one file works on TikTok and on Shorts (3:00 maximum).
- **Sound:** the voice, and clips' real sound in the gaps, as in the main video.

## A crop that follows the person

From per-frame person boxes (`tools/blur_faces.py` writes them as `<out>.tracks.json`, or any detector):

```python
# Reframe a 16:9 shot to 9:16 with a crop window that follows the person, like a calm camera operator would.
#   python reframe.py in.mp4 tracks.json out.mp4
# tracks.json: per frame, {id: {"box": [x0,y0,x1,y1]}} (tools/blur_faces.py writes this as <out>.tracks.json)
import json, subprocess, sys, numpy as np, cv2

src, tracks, out = sys.argv[1:4]
T = [{int(k): v for k, v in f.items()} for f in json.load(open(tracks))]
cap = cv2.VideoCapture(src); W, H = int(cap.get(3)), int(cap.get(4))
fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                      "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip()
cw = int(round(H * 9 / 16)) // 2 * 2                    # the 9:16 window: 1215 px of a 3840x2160 frame's width

# 1. where the subject is: center of the biggest person per frame (or pick an id); gaps hold the last position
xs, last = [], W / 2
for f in T:
    if f:
        b = max(f.values(), key=lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]))["box"]
        last = (b[0] + b[2]) / 2
    xs.append(last)
xs = np.array(xs)

# 2. a calm operator: ignore small moves (dead zone), then follow smoothly with limited speed
dead, max_speed = cw * 0.12, cw * 1.5 / 60             # px; px per frame (1.5 window widths per second at 60 fps)
cam, path = xs[0], []
for x in xs:
    err = x - cam
    if abs(err) > dead:
        cam += np.clip((abs(err) - dead) * 0.08, 0, max_speed) * np.sign(err)
    path.append(cam)
path = np.convolve(np.pad(path, 15, mode="edge"), np.hanning(31) / np.hanning(31).sum(), mode="valid")   # no jerks
left = np.clip(path - cw / 2, 0, W - cw).astype(int)

# 3. crop every frame and stream to FFmpeg, sound copied from the source
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{cw}x{H}", "-r", fps,
                        "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-vf", "scale=1080:1920:flags=lanczos",
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", out], stdin=subprocess.PIPE)
k = 0
while True:
    ok, img = cap.read()
    if not ok: break
    x0 = left[min(k, len(left) - 1)]
    enc.stdin.write(np.ascontiguousarray(img[:, x0:x0 + cw]).tobytes()); k += 1
enc.stdin.close(); enc.wait()
print(f"{k} frames, window {cw}x{H} of {W}x{H}; window moved {np.ptp(left)} px in total range -> {out}")
```

The window behaves like a calm camera operator: it ignores moves smaller than 12% of its width (a dead zone), follows bigger ones at a limited speed, and is smoothed over half a second. A crop that follows every twitch of a detector is nauseating on a phone.

Tested on a 640×360 talking clip: a 202×360 window, scaled to 1080×1920, sound kept.

For more than one subject (two people talking, a person and a hoop), either choose who the shot is about and follow them, or cut between two crops, or stack two 9:8 panels. Don't widen the window until both fit; you're back to a small picture.

## Checklist

- Faces never cut off at the frame edge; heads at roughly the upper third.
- No important text from the 16:9 version cropped in half. Rebuild text for the vertical frame instead of cropping it.
- Captions sized for a phone, above the bottom 20%.
- The first second is the strongest picture you have, full frame, with sound. The vertical cut here opened on the most striking shot mid-transformation.
- Export 1080×1920, 30 or 60 fps, H.264, AAC, -14 LUFS.
