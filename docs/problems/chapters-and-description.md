# Chapters, description and title

**The problem.** The video is finished and needs to go up: a title, a description with the right credits and links, and chapters so viewers can jump around. The person doesn't know the rules, and the times in their notes refer to the raw footage, not the final video.

## Chapters

YouTube's rules: the first chapter at 0:00, at least three chapters, each at least 10 seconds long, times in ascending order, one per line in the description (`2:15 Title`).

The agent reads the transcript and picks where topics change. Those moments are times in the **source**; the final video was cut and maybe sped up, so map them through the cut list:

```python
# YouTube chapters from moments in the SOURCE footage, mapped through the cut list onto the final video's clock,
# and checked against YouTube's rules.
#   python chapters.py cuts.json chapters_src.json [speed]
# chapters_src.json: [[source_seconds, "Title"], ...]  (the agent picks these by reading the transcript)
import json, sys

cuts = json.load(open(sys.argv[1]))["keep"]
marks = json.load(open(sys.argv[2]))
speed = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0

def src_to_out(t):
    """time in the final video for a source time; a moment that was cut maps to where the next kept piece starts"""
    acc = 0.0
    for k in cuts:
        if t < k["start"]: return acc / speed
        if t <= k["end"]: return (acc + t - k["start"]) / speed
        acc += k["end"] - k["start"]
    return acc / speed

def fmt(t):
    t = int(t); h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

total = sum(k["end"] - k["start"] for k in cuts) / speed
ch = sorted((src_to_out(t), title) for t, title in marks)
ch[0] = (0.0, ch[0][1])                                         # YouTube: the first chapter starts at 0:00
problems = []
if len(ch) < 3: problems.append("YouTube needs at least 3 chapters")
for (a, ta), (b, tb) in zip(ch, ch[1:] + [(total, None)]):
    if b - a < 10: problems.append(f"'{ta}' is {b - a:.1f} s long; each chapter needs 10 s or more")
for t, title in ch: print(f"{fmt(t)} {title}")
for p in problems: print("PROBLEM:", p)
```

Tested two ways: a short cut list at 1.2x, where it mapped the times and correctly reported that every chapter was shorter than 10 s; and a long uncut list, where 100 s and 300 s came out as 1:40 and 5:00.

A moment that was cut maps to the start of the next kept piece. If the video has inserts (b-roll, 3D shots) that add time, the cut list has to include them, or transcribe the final render and pick chapters from that transcript directly. That is often simpler.

Chapter titles: short, specific, in the person's own words where possible ("Cleaning up the audio", not "Audio Processing Pipeline").

## Description

- **First two lines** show before "more": say what the video is, plainly.
- **Credits that licenses require.** This project's needed credit lines for CC BY images (player photos from Wikimedia Commons, Earth textures from Solar System Scope, CC BY 4.0). Keep a credits file in the project as assets are added, and paste from it. CC0 and Pixabay/Mixkit sound effects need none, but crediting doesn't hurt.
- **Links** the video mentions (this video promised a GitHub repo "in the description").
- **Sponsorship:** say when something is not sponsored if it looks like it could be (this video said so about v2.video), and always disclose when it is.
- **Chapters** at the end, as above.

## Title

Ask the person; offer three options in their voice, from what the video actually shows. On the channel behind this project, the videos that did best had titles naming a specific, physical thing and what happened to it, not how-to phrasing. Check each option against the thumbnail: together they should make one clear promise the video keeps.

## Before publishing

- Upload as private or unlisted first. Watch it on a phone: captions, text sizes, the first 5 seconds, loudness against another video.
- Check the chapters appear (YouTube silently ignores the whole list if one rule is broken).
- Publishing is the person's decision and their click.
