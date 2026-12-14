# YOLO (Ultralytics)

Deep dive: [tracking](../deep/tracking.md) (missed frames, id switches, verifying every frame).

Free models that find people in every frame of a video, with a body outline or skeleton for each, and follow each person over time.

## When it helps

Blurring someone's face, tracking a player, knowing who is in which shot, cutting a person out from the background.

## Install

```sh
pip install ultralytics opencv-python
```

Same on macOS, Windows and Linux. It pulls in PyTorch (a large download) and fetches the model file the first time you name it (`yolo11n-pose.pt` is small and fast; `yolo11x-pose.pt` is big and misses less). On a Mac, `device="mps"` uses the GPU; on an NVIDIA PC, `device=0`.

## How it was used in my video

"Anytime my little brother is in the shot, please blur his face." The agent:

1. scanned the cut five times a second to find the shots he was in;
2. tracked every person on every frame at 60 fps with a pose model (`yolo11x-pose`) and a tracker, so each person kept the same number from frame to frame;
3. picked him out by the color of his pants;
4. placed his head from the face points (nose, eyes, ears), or the top of his body box when he turned away;
5. blurred only his head, cut from his outline (a segmentation model), so raised arms, the ball and me stayed sharp.

It also found the people in the game shots for an on-screen overlay showing the tracking itself.

## Example

Track everyone and get a head position per person per frame (adapted from the project's `track_head.py`; [`tools/blur_faces.py`](../../tools/blur_faces.py) is the full version with gap filling and the per-frame report):

```python
import cv2
from ultralytics import YOLO

model = YOLO("yolo11n-pose.pt")
cap = cv2.VideoCapture("clip.mp4")
k = 0
while True:
    ok, img = cap.read()
    if not ok:
        break
    r = model.track(img, persist=True, tracker="bytetrack.yaml", conf=0.25, verbose=False)[0]
    if r.boxes.id is not None:
        for pid, kp, kc in zip(r.boxes.id.int().tolist(), r.keypoints.xy.tolist(), r.keypoints.conf.tolist()):
            head = [kp[i] for i in range(5) if kc[i] > 0.35]       # nose, eyes, ears
            print(k, pid, head)
    k += 1
```

## Gotchas

- It misses frames, and one missed frame shows a face. In this project a model's blur missed a face for about a frame at a cut. Check every frame.
- Tracker numbers change after someone is hidden. Pick people by something stable (clothing color worked here).
- Run it on SDR footage; OpenCV reads iPhone HDR with the wrong colors.

Details, a way to verify a blur independently on every frame, and the numbers: [../deep/tracking.md](../deep/tracking.md).

License: Ultralytics models and code are AGPL-3.0 (an enterprise license exists for closed products). This repo only calls the package; it doesn't include it.
