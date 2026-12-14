# Shaky handheld footage

**The problem.** Filmed handheld, walking, or on a wobbly surface. The picture shakes, and on a big screen it's tiring to watch.

Phones already stabilize while filming (and the iPhone's stabilization crops the sensor to do it), so what's left is usually slow wobble and walking bounce. A tripod shot needs none of this.

## How stabilization works

1. Track features (corners in the picture) from each frame to the next.
2. Fit the camera's move between frames: shift, rotation, a little zoom. A robust fit (RANSAC) ignores features on things that move by themselves, like a person walking.
3. Add the moves up into the camera's path over time.
4. Smooth that path: the smoothed path is where a steady operator would have pointed the camera.
5. Move each frame by the difference between the real and the smooth path, and zoom in slightly so the moved edges stay outside the frame.

## Without special FFmpeg builds: OpenCV

```python
# Stabilize handheld footage without special FFmpeg builds: track features frame to frame, smooth the camera path,
# and move each frame by the difference. Crops a little to hide the moving edges.
#   python stabilize.py shaky.mp4 steady.mp4 [smooth_seconds] [crop]
import subprocess, sys, numpy as np, cv2

src, out = sys.argv[1:3]
smooth_s = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
crop = float(sys.argv[4]) if len(sys.argv) > 4 else 0.06            # zoom in 6% so moved edges stay off screen
cap = cv2.VideoCapture(src); W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(cv2.CAP_PROP_FPS)
frames, steps = [], []
ok, prev = cap.read(); frames.append(prev); pg = cv2.cvtColor(prev, cv2.COLOR_BGR2GRAY)
while True:
    ok, f = cap.read()
    if not ok: break
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    p0 = cv2.goodFeaturesToTrack(pg, 300, 0.01, 20)                   # corners in the previous frame
    p1, st, _ = cv2.calcOpticalFlowPyrLK(pg, g, p0, None)             # where they went
    m, _ = cv2.estimateAffinePartial2D(p0[st == 1], p1[st == 1], method=cv2.RANSAC)   # move + rotate + scale, robust to a moving person
    steps.append([m[0, 2], m[1, 2], np.arctan2(m[1, 0], m[0, 0])] if m is not None else [0, 0, 0])
    frames.append(f); pg = g
path = np.cumsum(np.array(steps), axis=0)                             # where the camera went
k = max(1, int(smooth_s * fps)) | 1
pad = np.pad(path, ((k // 2, k // 2), (0, 0)), mode="edge")
smooth = np.stack([np.convolve(pad[:, i], np.ones(k) / k, mode="valid") for i in range(3)], 1)   # where it should have gone
fix = np.vstack([[0, 0, 0], smooth - path])
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps}",
                        "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", out], stdin=subprocess.PIPE)
Z = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + crop)
for f, (dx, dy, da) in zip(frames, fix):
    M = np.array([[np.cos(da), -np.sin(da), dx], [np.sin(da), np.cos(da), dy]])
    g = cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    enc.stdin.write(cv2.warpAffine(g, Z, (W, H)).tobytes())
enc.stdin.close(); enc.wait()
print(f"{len(frames)} frames; average correction {np.abs(fix[:, :2]).mean():.1f} px, {np.degrees(np.abs(fix[:, 2])).mean():.2f} deg -> {out}")
```

Tested on a clip with synthetic handheld wobble (random shifts of a few pixels and rotations of a fraction of a degree, correlated from frame to frame): frame-to-frame shake went from **4.18 px to 0.22 px**. FFmpeg's built-in `deshake` filter on the same clip got it to 2.68 px.

- `smooth_seconds` sets how steady: 0.5 s keeps intentional moves lively, 2 s looks like a gimbal, and very long windows fight deliberate pans.
- `crop` must cover the biggest correction, or black or mirrored edges show. Check the frames with the largest correction.
- It holds every frame in memory: fine for clips of a minute at 1080p, not for a 20 minute 4K file. For long clips, run the first pass (tracking) once and stream the second.

## With FFmpeg's vid.stab (if your build has it)

```sh
ffmpeg -i shaky.mp4 -vf vidstabdetect=shakiness=5:accuracy=15:result=transforms.trf -f null -
ffmpeg -i shaky.mp4 -vf vidstabtransform=input=transforms.trf:smoothing=30:zoom=0:optzoom=1:interpol=bicubic,unsharp=5:5:0.8:3:3:0.4 \
  -c:v libx264 -crf 18 -c:a copy steady.mp4
```

Two passes: detect writes the camera path to a file; transform smooths it (`smoothing=30` frames each side) and applies it, `optzoom=1` picks the smallest zoom that hides the edges, and a light `unsharp` recovers the softness from resampling. Check with `ffmpeg -filters | grep vidstab`; the FFmpeg used for this project didn't have it, so these two lines weren't run here.

## What stabilization can't fix

- **Motion blur.** A frame blurred by a fast shake stays blurred, and stabilizing makes the blur look odd because the picture is now still but smeared. Cut those frames, or use less smoothing.
- **Rolling shutter wobble** ("jello") from fast shakes: the frame is skewed, and a shift-and-rotate model can't undo it.
- **Walking bounce in a close-up** often looks worse fully stabilized than gently smoothed.

## Next time

Hold the phone with both hands close to the body, walk heel-to-toe, use the phone's "Action mode" for walking shots, or prop it on something.
