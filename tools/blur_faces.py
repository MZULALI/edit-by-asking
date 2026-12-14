"""Blur people's faces in a video on every frame, and report every frame where the blur had to guess.

    python tools/blur_faces.py renders/v3.mp4 renders/v3_blur.mp4 --show-ids       # step 1: who is who
    python tools/blur_faces.py renders/v3.mp4 renders/v3_blur.mp4 --ids 2,5         # step 2: blur those people
    python tools/blur_faces.py renders/v3.mp4 renders/v3_blur.mp4 --all             # or everyone in the shot

How it works: a YOLO pose model finds every person on every frame and tracks them, so each person keeps a number
(an id). The head is placed from the face points (nose, eyes, ears), or from the top of the body box when the
person faces away. Each chosen head gets a soft round blur.

Detectors miss frames, and a single missed frame shows a face. In this project a model's blur missed one person
for about a frame at a cut. So this tool does not trust the detector alone:
  - a gap in a person's track (seen, missed, seen again) is filled by moving the blur between the frames around it
  - the blur is held for --hold frames before a person first appears and after they last appear (cuts, edges)
  - a new id that appears right where a chosen id vanished is reported: trackers sometimes give the same person a
    new number, and that person would then go unblurred
It writes <out>.coverage.json and <out>.check.jpg, a sheet of the frames where the blur was guessed. Look at
that sheet, then look at the whole output frame by frame around anything it lists. Stills of a few frames are
not enough.

Run it on SDR footage (iPhone HDR: tools/hdr_to_sdr.sh first). The sound is copied from the input.
Needs: pip install ultralytics opencv-python (Ultralytics is AGPL-3.0). The first run downloads the model.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from fractions import Fraction

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit("Needs opencv and numpy: pip install ultralytics opencv-python")

HEAD_KPS = range(5)   # COCO pose: nose, left eye, right eye, left ear, right ear


def fps_of(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip()
    return Fraction(r)


def head_from(box, kp, kc):
    """(cx, cy, r, how) for one detection"""
    x0, y0, x1, y1 = box
    h = y1 - y0
    pts = [kp[i] for i in HEAD_KPS if kc[i] > 0.35]
    if len(pts) >= 2:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        spread = max(max(xs) - min(xs), max(ys) - min(ys))
        r = max(spread * 1.1, h * 0.075) * 1.35
        return cx, cy, r, "face"
    # facing away or too small: top of the body box
    return (x0 + x1) / 2, y0 + h * 0.08, max(h * 0.1, 8) * 1.4, "box"


def track(path, model_name, device):
    from ultralytics import YOLO
    model = YOLO(model_name)
    cap = cv2.VideoCapture(path)
    frames = []
    n = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        r = model.track(img, persist=True, tracker="bytetrack.yaml", conf=0.25, verbose=False,
                        **({"device": device} if device else {}))[0]
        people = {}
        if r.boxes is not None and r.boxes.id is not None and r.keypoints is not None:
            for j in range(len(r.boxes)):
                pid = int(r.boxes.id[j])
                box = [float(v) for v in r.boxes.xyxy[j].tolist()]
                kp = r.keypoints.xy[j].tolist()
                kc = r.keypoints.conf[j].tolist() if r.keypoints.conf is not None else [0] * 17
                cx, cy, rad, how = head_from(box, kp, kc)
                people[pid] = {"box": [round(v, 1) for v in box], "head": [round(cx, 1), round(cy, 1), round(rad, 1)], "how": how}
        frames.append(people)
        n += 1
        if n % 100 == 0:
            print(f"  tracked {n} frames", flush=True)
    cap.release()
    return frames


def plan(frames, ids, hold, max_gap):
    """per frame: list of (cx, cy, r) to blur, plus a log of every guessed frame"""
    N = len(frames)
    out = [[] for _ in range(N)]
    guessed = []   # (frame, id, why)
    for pid in ids:
        seen = [k for k in range(N) if pid in frames[k]]
        if not seen:
            continue
        for k in seen:
            out[k].append(tuple(frames[k][pid]["head"]))
            if frames[k][pid]["how"] == "box":
                guessed.append((k, pid, "no face points (back of head or small): blurred from the body box"))
        for a, b in zip(seen, seen[1:]):
            if 1 < b - a <= max_gap:
                ha, hb = frames[a][pid]["head"], frames[b][pid]["head"]
                for k in range(a + 1, b):
                    t = (k - a) / (b - a)
                    h = [ha[i] + (hb[i] - ha[i]) * t for i in range(3)]
                    h[2] *= 1.25                     # a guessed position gets a bigger blur
                    out[k].append(tuple(h))
                    guessed.append((k, pid, f"missed by the detector, filled between frames {a} and {b}"))
            elif b - a > max_gap:
                guessed.append((a + 1, pid, f"gone for {b - a - 1} frames (left the shot or hidden): not blurred in between"))
        for k in list(range(max(0, seen[0] - hold), seen[0])) + list(range(seen[-1] + 1, min(N, seen[-1] + 1 + hold))):
            h = frames[seen[0] if k < seen[0] else seen[-1]][pid]["head"]
            out[k].append((h[0], h[1], h[2] * 1.25))
            guessed.append((k, pid, "held past the first/last frame the detector saw"))
    return out, guessed


def id_switches(frames, ids, window):
    """new ids that appear within `window` frames of a chosen id vanishing, near where it was"""
    warn = []
    N = len(frames)
    first = {}
    for k, f in enumerate(frames):
        for pid in f:
            first.setdefault(pid, k)
    for pid in ids:
        seen = [k for k in range(N) if pid in frames[k]]
        for k in seen:
            if k + 1 < N and pid not in frames[k + 1]:
                hx, hy, hr = frames[k][pid]["head"]
                for other, k2 in first.items():
                    if other in ids or not (k < k2 <= k + window):
                        continue
                    ox, oy, _ = frames[k2][other]["head"]
                    if math.hypot(ox - hx, oy - hy) < hr * 6:
                        warn.append((k2, other, pid))
    return sorted(set(warn))


def soft_blur(img, heads):
    H, W = img.shape[:2]
    for cx, cy, r in heads:
        r = int(r)
        x0, y0 = max(0, int(cx - r)), max(0, int(cy - r))
        x1, y1 = min(W, int(cx + r)), min(H, int(cy + r))
        if x1 <= x0 or y1 <= y0:
            continue
        roi = img[y0:y1, x0:x1]
        sigma = max(r / 3, 4)
        bl = cv2.GaussianBlur(roi, (0, 0), sigma)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(xx - cx, yy - cy)
        m = np.clip((r - d) / (r * 0.25), 0, 1)[..., None]      # solid inside, soft edge
        img[y0:y1, x0:x1] = (bl * m + roi * (1 - m)).astype(np.uint8)
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--ids", help="comma-separated person ids to blur (see --show-ids)")
    ap.add_argument("--all", action="store_true", help="blur every person")
    ap.add_argument("--show-ids", action="store_true", help="only write <out>.ids.jpg showing each person's id")
    ap.add_argument("--model", default="yolo11n-pose.pt", help="any Ultralytics pose model; bigger (yolo11x-pose.pt) misses less")
    ap.add_argument("--device", default=None, help="cpu, mps (Apple), 0 (first NVIDIA GPU). Default: auto")
    ap.add_argument("--hold", type=int, default=3, help="frames to keep blurring before/after a person is seen")
    ap.add_argument("--max-gap", type=int, default=30, help="fill gaps up to this many frames")
    a = ap.parse_args()
    if not (a.ids or a.all or a.show_ids):
        sys.exit("Say who to blur: --show-ids first, then --ids 2,5 or --all")

    base = os.path.splitext(a.out)[0]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cache = base + ".tracks.json"
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(a.inp):
        frames = [{int(k): v for k, v in f.items()} for f in json.load(open(cache))]
        print(f"using tracks from {cache}")
    else:
        print(f"tracking people in {a.inp} ...")
        frames = track(a.inp, a.model, a.device)
        json.dump(frames, open(cache, "w"))
    N = len(frames)
    all_ids = sorted({pid for f in frames for pid in f})

    if a.show_ids:
        cap = cv2.VideoCapture(a.inp)
        tiles = []
        for pid in all_ids:
            k = max((k for k in range(N) if pid in frames[k]),
                    key=lambda k: (frames[k][pid]["box"][2] - frames[k][pid]["box"][0]) * (frames[k][pid]["box"][3] - frames[k][pid]["box"][1]))
            cap.set(cv2.CAP_PROP_POS_FRAMES, k)
            ok, img = cap.read()
            if not ok:
                continue
            x0, y0, x1, y1 = map(int, frames[k][pid]["box"])
            crop = cv2.resize(img[max(0, y0):y1, max(0, x0):x1], (160, 320))
            n_seen = sum(1 for f in frames if pid in f)
            cv2.putText(crop, f"id {pid}", (6, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
            cv2.putText(crop, f"{n_seen} fr", (6, 310), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            tiles.append(crop)
        cap.release()
        if tiles:
            cv2.imwrite(base + ".ids.jpg", np.hstack(tiles))
        print(f"{len(all_ids)} people found: ids {all_ids}. Picture: {base}.ids.jpg")
        print("One person can show up under two ids (after being hidden). Pick every id that is them.")
        return

    ids = all_ids if a.all else [int(x) for x in a.ids.split(",")]
    heads, guessed = plan(frames, ids, a.hold, a.max_gap)
    switches = id_switches(frames, ids, window=a.max_gap)

    fps = fps_of(a.inp)
    cap = cv2.VideoCapture(a.inp)
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(fps), "-i", "-", "-i", a.inp, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264",
                            "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy",
                            "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    want = sorted({k for k, _, _ in guessed})[:12]
    sheet = []
    k = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        if k < N and heads[k]:
            img = soft_blur(img, heads[k])
        if k in want:
            t = cv2.resize(img, (480, int(480 * H / W)))
            cv2.putText(t, f"frame {k}  {k / float(fps):.2f}s", (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            sheet.append(t)
        enc.stdin.write(img.tobytes())
        k += 1
    cap.release()
    enc.stdin.close()
    enc.wait()

    blurred = sum(1 for h in heads if h)
    report = {"frames": N, "fps": float(fps), "ids": ids, "frames_with_blur": blurred,
              "guessed": [{"frame": f, "time": round(f / float(fps), 3), "id": pid, "why": why} for f, pid, why in sorted(guessed)],
              "possible_id_switches": [{"frame": f, "new_id": o, "after_id": p, "time": round(f / float(fps), 3)} for f, o, p in switches]}
    json.dump(report, open(base + ".coverage.json", "w"), indent=1)
    if sheet:
        rows = [np.hstack(sheet[i:i + 4] + [np.zeros_like(sheet[0])] * (4 - len(sheet[i:i + 4]))) for i in range(0, len(sheet), 4)]
        cv2.imwrite(base + ".check.jpg", np.vstack(rows))

    print(f"{a.out}: blurred {len(ids)} people on {blurred} of {N} frames")
    kinds = {}
    for _, _, why in guessed:
        kinds[why.split(":")[0].split(",")[0]] = kinds.get(why.split(":")[0].split(",")[0], 0) + 1
    for why, c in kinds.items():
        print(f"  {c:4d} frames: {why}")
    for f, o, p in switches:
        print(f"  CHECK frame {f} ({f / float(fps):.2f}s): id {o} appears where id {p} vanished. Same person? Add it to --ids.")
    print(f"Details: {base}.coverage.json" + (f"; guessed frames: {base}.check.jpg" if sheet else ""))


if __name__ == "__main__":
    main()
