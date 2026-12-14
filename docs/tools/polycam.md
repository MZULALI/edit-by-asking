# Polycam

Deep dive: [lidar-scans](../deep/lidar-scans.md) (floor fit, measuring, camera solve).

A phone app that scans a real place into a 3D model. iPhones and iPads with LiDAR (the Pro models) scan rooms and spaces directly.

## When it helps

When a 3D world has to line up with a real place: the arena had to sit on my real court, at its real size, from where my tripod stood.

## Install

From the App Store or Google Play. Free tier. Which scan modes and export formats are free changes over time, so check in the app. The project used GLB exports.

## How it was used in my video

I walked around the court with my phone while Polycam painted over what it had covered, then exported the scan as a GLB file into the project folder. The agent:

1. imported the scan into Blender and rendered a straight-down view of it, with a flat ground plane fitted to it;
2. measured the court lines, the walls, the pole and the rim off that view, in meters;
3. solved where my tripod camera was by matching court lines in my video to the same points on the scan (median error under one pixel);
4. built the arena on that geometry, so it grows out of the real hoop and the camera can move through it.

## Example

Solve the tripod camera from a few points you can see in both the video and the scan (adapted from the project's `court.py`; the world points come from the scan in meters, the image points from a frame of the video):

```python
import numpy as np, cv2

def solve(img_pts, world_pts, W=3840, H=2160, f0=3000.0):
    ip = np.array(img_pts, np.float32).reshape(-1, 1, 2)
    wp = np.array(world_pts, np.float32).reshape(-1, 1, 3)
    K = np.array([[f0, 0, W / 2], [0, f0, H / 2], [0, 0, 1]], np.float64)
    flags = (cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_PRINCIPAL_POINT | cv2.CALIB_FIX_ASPECT_RATIO |
             cv2.CALIB_ZERO_TANGENT_DIST | cv2.CALIB_FIX_K1 | cv2.CALIB_FIX_K2 | cv2.CALIB_FIX_K3)
    rms, K, d, rv, tv = cv2.calibrateCamera([wp], [ip], (W, H), K, np.zeros(5), flags=flags)
    R, _ = cv2.Rodrigues(rv[0])
    proj, _ = cv2.projectPoints(wp, rv[0], tv[0], K, d)
    err = np.linalg.norm(proj.reshape(-1, 2) - ip.reshape(-1, 2), axis=1)
    return K, R, tv[0].ravel(), err        # err: pixels per point. Under a pixel or two is a good solve
```

Use points spread over the whole frame: court corners, the ends of lines, the base of the pole.

## Gotchas

- The scan gave sizes and positions. What you see on screen came from the video: the real tripod frame was projected onto the scan's shapes through the solved camera, so the court on screen is the real court.
- The project fit a flat plane to the scan's floor before measuring anything from it.
- Screen recordings of the app can catch notifications. The project skipped a stretch of my recording that had one.

License: Polycam's own terms. The scan is yours.
