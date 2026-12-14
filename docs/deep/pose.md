# Pose: a body that moves like the person

Measuring someone's skeleton from video and driving a 3D figure or a diagram with it. In this project a 3D twin stood on the court next to the real person and did the real shot, in sync, from one take.

Related: [../tools/apple-vision.md](../tools/apple-vision.md) (3D pose on a Mac, with a tested Swift program), [tracking.md](tracking.md), [blender-headless.md](blender-headless.md).

## Which pose model

| | Output | Runs on | Notes |
|---|---|---|---|
| Apple Vision `VNDetectHumanBodyPose3DRequest` | 17 joints in meters, relative to the hips, plus body height | macOS 14+ | Real 3D proportions; one person per image |
| YOLO pose (`yolo11x-pose`) | 17 joints in pixels, with confidence | Anywhere | Fast, tracks several people, 2D only |
| MediaPipe Pose | 33 landmarks, rough depth | Anywhere | Hands and feet detail; depth is relative |

The project measured every frame twice, on the same crop: YOLO for where each joint is in the picture (exact pixels), Apple Vision for the body's 3D shape. Then it combined them through the solved camera.

## Measure on a steady crop

Pose models are more accurate when the person fills the frame. The project cut a 1024 px square around the person from the 4K original (converted to SDR first), centered on their box from a detector, with the box **smoothed over time** so the crop itself never jumped. A crop that follows every wobble of the detector adds that wobble to every joint.

## From 2D joints to 3D, through the real camera

With the tripod camera solved ([lidar-scans.md](lidar-scans.md)), each 2D joint defines a ray from the camera. Where that ray crosses a known surface is the joint's 3D position: the ground for a planted foot, or a vertical plane through the body for the rest. The camera in this project saw the person about 60° off their back, so the ray pinned down height and forward/back well; the small sideways offsets came from a body template.

```python
# From 2D joints in a tripod shot to clean 3D motion: rays through a solved camera, foot locking, zero-phase smoothing,
# and a fitted ball arc. Camera: OpenCV {"f_px", "W", "H", "rvec", "tvec"}, world in meters, Z up.
import json, numpy as np, cv2
from scipy.signal import butter, filtfilt

cam = json.load(open("camera.json"))
K = np.array([[cam["f_px"], 0, cam["W"] / 2], [0, cam["f_px"], cam["H"] / 2], [0, 0, 1]])
R, _ = cv2.Rodrigues(np.array(cam["rvec"], float)); t = np.array(cam["tvec"], float)
C = -R.T @ t                                                     # camera center in the world

def ray(px):
    """unit direction in the world for an image point"""
    d = R.T @ np.linalg.solve(K, np.array([px[0], px[1], 1.0]))
    return d / np.linalg.norm(d)

def on_plane(px, n, d0):
    """where the ray through px meets the plane n·X = d0 (e.g. the ground: n=(0,0,1), d0=0)"""
    v = ray(px); s = (d0 - n @ C) / (n @ v)
    return C + s * v

def lowpass(x, fps=60, cutoff=6.0):
    """zero-phase Butterworth: removes tracker jitter without shifting the timing of a dip or a release"""
    b, a = butter(2, cutoff / (fps / 2))
    return filtfilt(b, a, x, axis=0)

def lock_feet(ankle, fps=60, still=0.3):
    """an ankle moving slower than `still` m/s is planted: hold it at the mean of its planted run (no skating)"""
    v = np.r_[0, np.linalg.norm(np.diff(ankle, axis=0), axis=1) * fps]
    out, k = ankle.copy(), 0
    while k < len(v):
        if v[k] < still:
            e = k
            while e < len(v) and v[e] < still: e += 1
            out[k:e] = ankle[k:e].mean(0); k = e
        else: k += 1
    return out

def ball_arc(times, pts):
    """fit x, y linear and z = z0 + vz t - g t²/2 to a ball's flight, so it can fly on after it leaves the frame"""
    tt = np.asarray(times) - times[0]
    vx, x0 = np.polyfit(tt, pts[:, 0], 1); vy, y0 = np.polyfit(tt, pts[:, 1], 1)
    a2, vz, z0 = np.polyfit(tt, pts[:, 2], 2)
    return dict(p0=[x0, y0, z0], v=[vx, vy, vz], g=-2 * a2)

if __name__ == "__main__":
    X = np.array([-2.0, 0.5, 0.0])                                # a point on the court
    p, _ = cv2.projectPoints(X[None], cv2.Rodrigues(R)[0], t, K, None)
    back = on_plane(p.ravel(), np.array([0, 0, 1.0]), 0.0)
    print("round trip on the ground:", X, "->", np.round(back, 4))
    rng = np.random.default_rng(0); T = np.arange(240) / 60
    z = 1.0 - 0.25 * np.exp(-((T - 2) / 0.3) ** 2)                # a quick dip at 2.0 s
    noisy = z + rng.normal(0, 0.01, z.shape)
    from scipy.signal import lfilter
    b, a = butter(2, 6.0 / 30)
    lag = lambda y: np.argmax(np.correlate(y - y.mean(), z - z.mean(), "full")) - (len(z) - 1)
    print(f"jitter {np.std(np.diff(noisy)) * 1000:.1f} -> {np.std(np.diff(lowpass(noisy))) * 1000:.1f} mm/frame; "
          f"timing shift: zero-phase {lag(lowpass(noisy))} frames, one-way filter {lag(lfilter(b, a, noisy))} frames")
    ank = np.c_[np.r_[np.zeros(60), np.linspace(0, 0.5, 60)], np.zeros(120), np.zeros(120)] + rng.normal(0, 0.003, (120, 3))
    sm = lowpass(ank)
    print("planted ankle wander (mm): raw", round(np.ptp(ank[:50, 0]) * 1000, 1), "smoothed", round(np.ptp(sm[:50, 0]) * 1000, 1),
          "locked", round(np.ptp(lock_feet(sm)[:50, 0]) * 1000, 1))
    tb = np.arange(20) / 60; true = np.c_[2 * tb, 0 * tb, 2.2 + 6 * tb - 4.905 * tb ** 2]
    print("ball fit:", {k: np.round(v, 2).tolist() for k, v in ball_arc(tb, true + rng.normal(0, 0.005, true.shape)).items()})
```

What the self-test printed:

```
round trip on the ground: [-2.   0.5  0. ] -> [-2.   0.5 -0. ]
jitter 14.4 -> 4.5 mm/frame; timing shift: zero-phase 0 frames, one-way filter 3 frames
planted ankle wander (mm): raw 19.6 smoothed 5.8 locked 0.0
ball fit: {'p0': [0.0, -0.0, 2.2], 'v': [1.99, 0.01, 6.04], 'g': 10.03}
```

Why each piece:

- **Zero-phase smoothing (`filtfilt`).** Tracker noise makes a figure shiver. A normal low-pass filter delays the motion (3 frames in the test), so the dip and the release happen late against the real footage. Filtering forward and backward cancels the delay. In the test, a 6 Hz cutoff kept the shape of a quick dip; pick the cutoff by looking at the fastest real motion you need to keep.
- **Foot locking.** Even smoothed, a planted foot wanders a few millimeters, which reads as skating. Any run where the ankle moves slower than about 0.3 m/s is held at one spot. When the foot moves or the person hops, it follows its ray again.
- **A fitted ball arc.** The ball leaves the frame or gets blurry. Fitting straight lines in x and y and a parabola in z to its first frames of flight lets it fly on believably; the fitted gravity is a sanity check (about 9.8 m/s² means the scale and camera are right).

## Driving a figure in Blender

The project's figure: Blender Studio's Human Base Mesh (CC0), with a skeleton fitted to the mesh and bound with automatic weights. Every frame:

- the pelvis goes where the person's pelvis was;
- each foot is locked where theirs was planted, and the legs are two-bone IK with the mesh's own leg lengths, so when the hips drop, the knees bend by exactly that amount;
- the torso lean and the directions of the upper arms and forearms come from the person's joints (directions, not positions, so a mesh with different proportions still looks right);
- the ball sits in the shooting hand until release, then follows the fitted arc.

Setting bone directions from joint vectors in `bpy`: for each bone, compute the vector from its parent joint to its child joint in world space, and rotate the bone so its Y axis points along it (`bone.matrix = ...` in pose mode, or a "Damped Track" constraint to an empty placed at the child joint each frame, which is simpler and keyframes cleanly).

## Things that went wrong or mattered

- **Jitter is the first thing anyone notices.** One request was for a figure that bends down and shoots like the person, "not a jittering, epileptic muscle body". Smooth before anything else.
- **Timing beats accuracy.** A figure a few centimeters off but on the beat reads as the person. One that's exact but late reads as wrong.
- **Missing frames come back empty** from Apple Vision. Fill them from their neighbors and look at them.
- **Hands and fast arms blur.** At a release, wrists can vanish for several frames at 60 fps. The fitted ball and the smoothing carry through it.
