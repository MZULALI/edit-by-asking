# Tracking people

Finding a person on every frame, keeping track of which person is which, and proving a blur or overlay followed them on every single frame. In this project a face blur that looked right on stills missed a face for about a frame at a cut. This page is about not letting that happen.

Related: [../tools/yolo.md](../tools/yolo.md), `tools/blur_faces.py` (a working blur with gap filling and a report), [pose.md](pose.md).

## Detect, then track

- **Detection** finds people in one frame: boxes, and with a pose model, 17 keypoints (nose, eyes, ears, shoulders, elbows, wrists, hips, knees, ankles), or with a segmentation model, an outline.
- **Tracking** links detections across frames into ids. Ultralytics ships ByteTrack and BoT-SORT: `model.track(frame, persist=True, tracker="bytetrack.yaml")`. `persist=True` carries the tracker's memory between calls; reset it (`model.predictor = None`) at every cut, or ids carry across shots.

Settings that worked: `yolo11x-pose` (the large model; it misses less than the small ones), `imgsz=1920` on 1080p frames so small people far away are still found, `conf=0.2` for tracking (low, so a half-hidden person isn't dropped), every frame at 60 fps. Device `mps` on Apple Silicon, `0` on NVIDIA.

Decode frames with FFmpeg to raw pixels on a constant frame grid instead of seeking with OpenCV, and store a time with every row ([timestamps-and-vfr.md](timestamps-and-vfr.md)).

## Failure 1: missed frames

Detectors miss people for a frame or a few: motion blur, an arm across the face, a turn, the first frame after a cut. A blur driven only by detections disappears on exactly those frames.

- **Fill short gaps** by interpolating between the frames on either side. The project filled gaps up to 0.6 s (36 frames at 60 fps).
- **Hold at the ends.** Keep the blur a few frames before the first and after the last detection. A face can be visible on the frame of a cut before the detector "sees" it.
- **Grow the blur on guessed frames.** An interpolated position is less certain; a bigger circle costs nothing.
- **Don't blur a hidden person's spot.** If the filled position falls inside someone else's box (the target is behind another person), the project drew no blur there, so the person in front stayed sharp. Check those frames by eye: that rule is also how a face can slip through when the target steps out from behind.

## Failure 2: id switches

After being hidden, crossing another person, or leaving the frame, a person often comes back with a new id. A blur keyed to "id 3" then stops.

- **Identify by something stable, not by id.** The project picked out its target by clothing color: the share of the lower half of each box inside a color range, averaged over that id's last 30 frames, above 0.12. A new id with the same pants is the same person.
- **Report suspicious new ids:** a new id appearing near where a chosen one vanished, within a second. `tools/blur_faces.py` prints these as CHECK lines.

```python
# Follow ONE person through a tracker's output, even when the tracker gives them a new id,
# fill the frames it missed, and smooth the path.
# tracks: list over frames of [{"id", "box": [x0,y0,x1,y1], "share": fraction of the lower body in their clothing color}]
import numpy as np
from scipy.signal import savgol_filter

def color_share(img_bgr, box, lo=(0, 70, 30), hi=(12, 255, 170)):
    """fraction of the lower half of a box inside an HSV range (default: dark red / maroon)"""
    import cv2
    x0, y0, x1, y1 = map(int, box); h = y1 - y0
    leg = img_bgr[max(0, int(y0 + 0.55 * h)):y1, max(0, x0):x1]
    if leg.size == 0: return 0.0
    hsv = cv2.cvtColor(leg, cv2.COLOR_BGR2HSV)
    return float(cv2.inRange(hsv, np.array(lo), np.array(hi)).mean() / 255)

def follow(tracks, min_share=0.12, window=30):
    """per frame: the target's box or None. Identity = rolling mean of color share over the id's last `window` frames"""
    hist, path = {}, []
    for people in tracks:
        best = None
        for p in people:
            h = hist.setdefault(p["id"], []); h.append(p["share"]); del h[:-window]
            score = sum(h) / len(h)
            if score > min_share and (best is None or score > best[0]): best = (score, p["box"])
        path.append(best[1] if best else None)
    return path

def fill_and_smooth(path, max_gap=36, win=9):
    """linear fill for gaps up to max_gap frames (0.6 s at 60 fps); Savitzky-Golay smoothing on each seen run"""
    P = [None if b is None else np.array(b, float) for b in path]
    seen = [k for k, b in enumerate(P) if b is not None]
    filled = []
    for a, b in zip(seen, seen[1:]):
        if 1 < b - a <= max_gap:
            for k in range(a + 1, b):
                P[k] = P[a] + (P[b] - P[a]) * (k - a) / (b - a); filled.append(k)
    k = 0
    while k < len(P):                                   # smooth each continuous run so the blur doesn't jitter
        if P[k] is None: k += 1; continue
        e = k
        while e < len(P) and P[e] is not None: e += 1
        if e - k >= win:
            run = savgol_filter(np.stack(P[k:e]), win, 2, axis=0)
            for i in range(k, e): P[i] = run[i - k]
        k = e
    return P, filled

if __name__ == "__main__":
    rng = np.random.default_rng(0); T = []
    for k in range(120):                                # synthetic: target walks right; tracker loses them at 40-44
        x = 100 + 3 * k + rng.normal(0, 2)              # and gives them a new id (7) from frame 45
        tgt = {"id": 3 if k < 40 else 7, "box": [x, 200, x + 80, 400], "share": 0.4}
        other = {"id": 5, "box": [600, 210, 680, 410], "share": 0.02}
        T.append(([] if 40 <= k < 45 else [tgt]) + [other])
    path = follow(T)
    P, filled = fill_and_smooth(path)
    missing = [k for k, b in enumerate(P) if b is None]
    print(f"target found on {sum(b is not None for b in path)} of {len(T)} frames; filled {filled}; still missing {missing}")
    print("frame 42 box (filled):", np.round(P[42]).tolist())
```

On synthetic data where the tracker loses the target for 5 frames and gives them a new id afterwards, it follows them on all 120 frames: 115 found by color, 5 filled.

## Where to put a face blur

From pose keypoints, with confidence above 0.35:

- **Face visible** (2+ of nose, eyes, ears): center between the visible head points, radius from their spread, with a floor of about 8.5% of the box height so a small face still gets a real blur.
- **Facing away** (no face points): the top of the box, about 8% of its height down. The back of a head can still identify someone in a personal video.
- **Shape:** a soft circle is quick. The project's final version cut the head out of the person's segmentation outline (above the shoulders, near the tracked head), so a raised arm, a ball or the person in front stayed sharp.

Smooth the path so the blur doesn't jitter; a jittering blur draws the eye to what it hides. The project used Savitzky-Golay filters on each continuous run: a 7-frame window (order 2) on the position and a 31-frame window (order 1) on the radius, so the size changes slowly.

## Verify every frame, independently

The check that found the miss in this project compared the blur against the head track on all 3,173 tracked frames. A stronger version doesn't trust the blur's own data: measure whether the head region in the output still has detail.

```python
# Independent check of a face blur on EVERY frame: is the head region in the output still sharp?
#   python verify_blur.py original.mp4 blurred.mp4 heads.json
# heads.json: per frame, a list of [cx, cy, r] for every head that must be hidden (from your own tracking, ideally
# a second, different detector from the one that drove the blur)
import json, sys, numpy as np, cv2
a, b = cv2.VideoCapture(sys.argv[1]), cv2.VideoCapture(sys.argv[2])
heads = json.load(open(sys.argv[3]))
bad = []
for k, hs in enumerate(heads):
    ok1, f1 = a.read(); ok2, f2 = b.read()
    if not (ok1 and ok2): break
    for cx, cy, r in hs:
        x0, y0 = max(0, int(cx - r * 0.6)), max(0, int(cy - r * 0.6))
        x1, y1 = int(cx + r * 0.6), int(cy + r * 0.6)
        s1 = cv2.Laplacian(cv2.cvtColor(f1[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        s2 = cv2.Laplacian(cv2.cvtColor(f2[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
        if s1 > 1 and s2 / s1 > 0.25:              # kept more than a quarter of its detail: not hidden
            bad.append((k, round(s2 / s1, 2)))
print(f"{len(heads)} frames checked, {len(bad)} with a visible head")
runs = []
for k, r in bad:
    if runs and k == runs[-1][1] + 1: runs[-1][1] = k
    else: runs.append([k, k])
for s, e in runs: print(f"  frames {s}-{e}")
sys.exit(1 if bad else 0)
```

On a test where a person got a new id partway through and wasn't added to the blur, it flagged exactly the frames where they were visible (63 to 89; 60 to 62 were covered by the hold).

- Laplacian variance measures fine detail. A good blur removes almost all of it; a ratio above 0.25 of the original means features are still readable.
- Feed it head positions from a **different** detector or model size than the one that drove the blur, so one model's blind spot can't pass its own test.
- Then look: a sheet of every frame within half a second of each cut and each moment the person enters, leaves or turns (`ffmpeg -ss T -t 1 -i out.mp4 -vf "scale=480:-2,tile=8x8" -frames:v 1 sheet.jpg`).
- After any re-cut, run it again on the new render. A cut that moves by a few frames can land on one that was never checked.

## Other things tracking is good for

- Telling makes from misses: the project tracked the ball near the hoop, and ended each shot clip when the bounce sound after the rim was heard.
- Reframing a wide shot for vertical video: the crop follows the person ([../problems/vertical-shorts.md](../problems/vertical-shorts.md)).
- On-screen overlays that show the tracking itself (boxes and skeletons drawn over the game).
- Counting: the scoreboard counted shots seen in the cut.
