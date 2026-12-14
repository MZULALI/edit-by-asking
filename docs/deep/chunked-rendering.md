# Long renders: chunks, frame counts, and pops

Long renders fail. In this project, long Blender runs died as memory built up, browser renders of 4K layouts ran for hours, and laptops sleep and run out of battery. The answer in every case was the same: render in pieces that are each saved as a finished file, prove each piece is complete, and only then join.

## The pattern

1. Split the shot into chunks of frames.
2. Render each chunk to a temporary name (`.part`). Rename it only when the renderer exits cleanly **and** the file has exactly the expected frame count.
3. On re-run, skip every chunk whose final file exists with the right count.
4. Render the sound once for the whole thing, separately. Joining per-chunk sound adds seams and AAC padding at every join.
5. Join the chunks (stream copy is fine: they're all encoded by the same command with the same settings), mux the sound, count the frames of the result.
6. Check the picture for pops before anyone watches it.

```python
# Render anything in chunks that survive crashes, verify every chunk's frame count, then join.
#   python chunks.py TOTAL_FRAMES CHUNK OUTDIR -- render command with {a} {b} {out}
# The command renders frames a..b (inclusive) to {out}. Re-run the same line after a crash: finished chunks are skipped.
import os, subprocess, sys

total, size, outdir = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
cmd = sys.argv[sys.argv.index("--") + 1:]
os.makedirs(outdir, exist_ok=True)

def frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return int(r) if r.isdigit() else -1

done = []
for a in range(0, total, size):
    b = min(a + size - 1, total - 1)
    out = os.path.join(outdir, f"chunk_{a:06d}-{b:06d}.mp4")
    if os.path.exists(out) and frames(out) == b - a + 1:
        done.append(out); continue                                 # finished in an earlier run
    part = out[:-4] + ".part.mp4"                                  # never give an unfinished file the real name
    r = subprocess.run([c.format(a=a, b=b, out=part) for c in cmd])
    n = frames(part) if os.path.exists(part) else -1
    if r.returncode != 0 or n != b - a + 1:
        print(f"chunk {a}-{b} failed ({n} of {b - a + 1} frames). Fix and run again; finished chunks are kept.")
        sys.exit(1)
    os.replace(part, out); done.append(out)
    print(f"chunk {a}-{b} ok")

lst = os.path.join(outdir, "list.txt")
open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in done))
joined = os.path.join(outdir, "joined.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined], check=True)
n = frames(joined)
print(f"joined {len(done)} chunks: {n} frames (expected {total})" + ("" if n == total else "  <-- MISMATCH"))
sys.exit(0 if n == total else 1)
```

Tested with a renderer that crashes on its third chunk the first time: the first run kept chunks 0–239 and stopped; the second run skipped them, rendered the rest, and the join had exactly 600 of 600 frames.

## Chunk sizes that worked

| Renderer | Chunk | Why |
|---|---|---|
| Blender Cycles (arena shot) | 6 frames per Blender process | Memory grows over a long run; a fresh process every few frames never got there. Each frame was its own file, so "chunk" here is how long one process lives |
| Remotion 4K layouts | 600 frames, 3 chunks in parallel, 3 tabs each | A crash or a dead battery costs at most 10 s of video |
| FFmpeg 4K talking pieces | one piece per kept line | Each piece is cached by its source span in the file name, so an edit only re-renders the lines that changed |

Name chunk files by what they contain (source in/out times, frame range), not by position in the list. Then a re-cut reuses every piece that didn't change, and a stale piece can never be picked up by mistake.

## Counting frames

```sh
ffprobe -v error -select_streams v:0 -count_packets -show_entries stream=nb_read_packets -of csv=p=0 chunk.mp4   # fast
ffprobe -v error -select_streams v:0 -count_frames  -show_entries stream=nb_read_frames  -of csv=p=0 chunk.mp4   # decodes: slow, certain
```

The container's `nb_frames` field can be missing or wrong. Count. For image sequences, list the expected file names and look for gaps. The arena shot's final script refused to encode if a single frame was missing, and printed which.

## Pops

A frame that changes much more than its neighbors is a visible glitch: a missing frame, a frame from the wrong shot, a crowd that reshuffled, a grade that jumped.

```python
# Find "pops": frames that change much more than their neighbors do (a missing frame, a crowd that reshuffles,
# a grade that jumps, a stray frame from another shot). Exits 1 if it finds any.
#   python pops.py shot.mov
import sys, numpy as np, cv2

cap = cv2.VideoCapture(sys.argv[1]); prev, steps = None, []
while True:
    ok, im = cap.read()
    if not ok: break
    s = cv2.GaussianBlur(cv2.resize(im, (480, 270), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 3)   # ignore grain
    if prev is not None: steps.append(float(np.abs(s - prev).mean()))
    prev = s
d = np.array(steps); pops = []
for i in range(len(d)):
    nb = np.concatenate([d[max(0, i - 8):i], d[i + 1:i + 9]])     # the 8 steps on each side
    if len(nb) and d[i] > 2.2 * np.median(nb) and d[i] - np.median(nb) > 0.6:
        pops.append((i + 1, round(d[i], 2), round(float(np.median(nb)), 2)))
for k, v, m in pops: print(f"  pop into frame {k}: change {v} vs neighbors {m}")
print(f"{'FAIL' if pops else 'OK'}: {len(pops)} pops in {len(d) + 1} frames")
sys.exit(1 if pops else 0)
```

On a test clip with one stray frame inserted, it flagged the two steps into and out of that frame; on clean footage it found nothing. In this project it caught a real problem: frames rendered on different cloud machines had different fans in the seats, because the crowd file was packed differently on each machine.

- The blur (sigma 3 at 480×270) removes render noise and grain, so only broad changes count.
- 2.2 × the median of the 8 neighbors on each side, and at least 0.6 levels above it: tuned on this footage. Fast camera moves raise the neighbors too, so they don't trip it. A real hard cut does; skip known cut points.

## Splitting the work across machines

The arena shot ran on three rented GPU machines at once:

- each machine took blocks of 4 frames, block `b` to machine `b mod n`, from the **end** of the shot backwards, because the camera-move frames at the end were the slowest and had to start first;
- a shared "done" list (pushed from the main machine) let every machine skip frames already finished anywhere;
- each machine checked every frame it rendered before marking it done;
- the person's footage stayed on the main machine: frames whose composite needed it were rendered in the cloud as raw 3D passes and composited locally.

Make every random choice from a fixed seed and build assets on one machine, then copy them. Otherwise the machines render slightly different worlds.

## Estimating time

Render three frames (start, middle, end) at final settings and time them. Multiply by the frame count, add half again for re-renders, and tell the person the number before they're counting on it. If it doesn't fit, the options are a lower resolution, fewer samples, a shorter shot, more machines, or a different look. Say which and what each costs.
