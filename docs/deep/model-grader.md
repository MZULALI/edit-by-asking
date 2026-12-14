# A second model as a grader

Asking another AI model to watch a render and judge it. In this project Gemini graded arena versions, chose between storyboards, and answered "can a first-time viewer follow this?" on finished stretches. It also showed how a grader goes wrong.

Related: [../tools/gemini.md](../tools/gemini.md) (key and API call).

## Who judges what

The project split judging three ways, and it worked better than asking a model everything:

| Kind of question | Who | Examples |
|---|---|---|
| Measurable | Code | Color casts, brightness jumps, jitter, speeds, seams, audio levels, clipping, sync, pops |
| Visible in a still | The agent itself, on full-resolution frames and contact sheets | Text overlapping, a face unblurred, a label wrong, something clipping through a body |
| Only a viewer watching can say | A second model, watching with sound | "Can a first-time viewer follow this?", "Does the CG look real?", "Does it show what he's saying, in step?" |

A grader asked a measurable question gives a vague answer to something a script could answer exactly. Keep it to the third row.

## What to send

- **The span plus a little before and after**, so it sees how the piece enters and leaves the real footage. Say which part to judge ("the middle 4.2 s").
- **The words said in that span, with times.** Without them it can't judge whether the picture shows what's being said.
- **What the piece is supposed to show**, in one line.
- **The person's past verdicts** as context: what they loved and what they rejected, in their words. The project sent a short paragraph of these with every call, so answers tracked one person's taste instead of a generic one.
- **Frame strips as images.** The grader samples video at about 1 frame per second, so motion problems (a stutter, a one-frame flash) are invisible to it. Strips at 12 fps with times burned in show them:

```python
# A review packet for a model grader: frame strips with times burned in, plus the words said in the span.
#   python packet.py render.mp4 T0 T1 words.json outdir [fps]
import json, os, subprocess, sys, numpy as np, cv2

src, t0, t1, words, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]
fps = float(sys.argv[6]) if len(sys.argv) > 6 else 12          # graders sample video at ~1 fps; strips show motion
os.makedirs(out, exist_ok=True)
W, H = 384, 216
raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0}", "-to", f"{t1}", "-i", src, "-vf", f"fps={fps},scale={W}:{H}",
                      "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
strips = []
for i in range(0, len(frames), 12):                             # one strip = 12 frames = 1 s at 12 fps, 4 x 3
    tiles = []
    for k in range(i, i + 12):
        f = frames[k].copy() if k < len(frames) else np.zeros((H, W, 3), np.uint8)
        if k < len(frames):
            cv2.putText(f, f"{t0 + k / fps:6.2f}s", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3)
            cv2.putText(f, f"{t0 + k / fps:6.2f}s", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
        tiles.append(f)
    sheet = np.vstack([np.hstack(tiles[r * 4:(r + 1) * 4]) for r in range(3)])
    path = os.path.join(out, f"strip_{len(strips):02d}.jpg"); cv2.imwrite(path, sheet, [cv2.IMWRITE_JPEG_QUALITY, 85]); strips.append(path)
said = [w for w in json.load(open(words))["words"] if t0 <= w["start"] < t1]
with open(os.path.join(out, "packet.md"), "w") as f:
    f.write(f"Span {t0:.2f}-{t1:.2f} s of {os.path.basename(src)}\n\nWords said (time: word):\n")
    f.write(" ".join(f"[{w['start']:.1f}] {w['word']}" for w in said) + "\n\nFiles:\n")
    f.write("".join(f"- {os.path.basename(p)}\n" for p in strips))
print(f"{len(frames)} frames in {len(strips)} strips, {len(said)} words -> {out}")
```

- **Video small:** 480p H.264 with sound. Inline requests have a size limit (100 MB on the API the project used).

## How to ask

- **Fixed questions with fixed answer scales**, not "what do you think?" The project's scales ran from 0 (nothing a viewer would notice) to 3 (worst), and it summarized "a viewer notices" as the probability of level 2 or higher.
- **All questions in one call.** Cheaper, faster, and consistent with each other.
- **The same brief every time** (a fixed grader prompt in a file), and **fresh graders that aren't told what changed**. A grader told "we fixed the jitter" finds the jitter fixed.
- A grader prompt that worked: a senior broadcast director and 3D artist, "paid to find what is wrong, not to encourage", scoring look, clarity, voice fit and pace 1–10, a verdict of ship / fix / scrap the idea, the biggest problems with timestamps, and one or two sentences on what a 10 would look like.
- **Rebuild, don't polish.** An idea that scored mediocre was rebuilt from the root, at most 3 rounds per piece (8 for the hardest shot). Polishing a mediocre idea moves its score a little.
- **Cache answers** by render file, span, brief and question version, so re-running a review doesn't re-pay for unchanged pieces.

## How it fails

- **It can't see what it doesn't sample.** One-frame glitches, a face visible for a frame: use code ([tracking.md](tracking.md), [chunked-rendering.md](chunked-rendering.md)).
- **It invents problems.** Answers are leads to verify by looking. A finding nobody can see on the frames isn't a finding.
- **It drifts from what the person asked for.** Late in this project, review rounds kept proposing "better ideas" that moved away from what the owner had asked for, and renders spent on them were wasted. He stopped all graders and reviewers. A grader checks execution against the ask; it doesn't get a vote on the ask.
- **It has its own taste.** Without the person's past verdicts as context it rewards busy, generic polish.
- **It agrees with framing.** "Is this much better than before?" gets "yes". Ask neutral questions about one version at a time, or compare two versions with their order randomized.
- **Free tiers rate-limit.** About 50k tokens per minute on the free tier the project used; retry with backoff on HTTP 429.

## When to use it at all

When the person isn't available and a judgment is needed to choose between options (three storyboards, two timings). When a long render is about to start and a cheap preview check could save it. Not as a substitute for showing the person the work.
