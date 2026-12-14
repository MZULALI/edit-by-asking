# Cutting speech

How to cut someone's talking so no word is clipped, no pause is dead, and the joins can't be heard. Everything here was worked out on one 23 minute phone take and checked by ear and by transcript. The numbers are starting points; measure your own footage.

Related: [ffmpeg-filtergraphs.md](ffmpeg-filtergraphs.md) (rendering the pieces), [timestamps-and-vfr.md](timestamps-and-vfr.md) (keeping them in sync), [loudness.md](loudness.md) (leveling lines).

## The pipeline

1. **Transcript with word times** (Whisper, `word_timestamps=True`, a disfluent prompt so stumbles are kept). See [../tools/whisper.md](../tools/whisper.md).
2. **Choose what to keep** as lines: spans of words. Retakes, false starts, fillers and notes-to-self are dropped. An agent can do this by reading; `tools/find_dead_air.py` is a mechanical first pass.
3. **Snap each line's edges to the real sound.** Whisper's times are not cut points.
4. **Split long pauses inside a line.**
5. **Remove overlaps** between neighboring pieces of the same take.
6. **Level each line** against the others.
7. **Render** each piece frame-exact, with short fades, at the chosen speed.

## Why Whisper's word times aren't cut points

- Word ends are often early by 50 to 150 ms. The tail of a word (a trailing "s", a falling vowel) is quiet and gets left outside the stamp.
- After a long pause, Whisper sometimes stamps the next word's start seconds early, at the end of the pause. The project's snapping looks up to 4 s ahead for the real onset because of this.
- Repeated words get merged. Three "GPT"s in a row came back as one.

Cutting on raw stamps clipped the ends of lines. The feedback on that version was that lines ended "a hair early", like hard cuts.

## Finding speech in the audio

Speech is found per 10 ms frame from the level, against a floor that moves with the background:

| Step | Value | Why |
|---|---|---|
| Frame size | 10 ms | Fine enough to land between words; coarse enough to be fast |
| Level | RMS in dBFS | `20·log10(rms)` |
| Smoothing | 3 frames (30 ms), averaged in power | One loud sample shouldn't flip a frame |
| Floor | 10th percentile over 400 frames (4 s) | The background changes (wind, a car, a crowd). A floor for the whole clip calls quiet speech "silence" in loud stretches and noise "speech" in quiet ones |
| Speech | level > max(floor + 9 dB, -50 dBFS) | 9 dB over the background was clearly speech on this footage; -50 dBFS stops a dead-quiet room from calling breaths speech |
| Onset | two loud frames in a row (20 ms) | A single click isn't a word |

```python
import json, numpy as np, soundfile as sf
from scipy.ndimage import uniform_filter1d, percentile_filter

HOP = 0.01                                  # 10 ms analysis frames
a, sr = sf.read("talk.wav"); m = a.mean(1) if a.ndim > 1 else a
h = int(sr * HOP); n = len(m) // h
db = 20 * np.log10(np.sqrt((m[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12))       # level per frame, dBFS
sm = 10 * np.log10(uniform_filter1d(10 ** (db / 10), 3) + 1e-12)                   # 30 ms power average
floor = percentile_filter(sm, 10, size=400)                                        # quietest 10% over ~4 s
S = sm > np.maximum(floor + 9, -50)                                                # speech: 9 dB over the local floor

def loud2(i): return 0 <= i < n - 1 and S[i] and S[i + 1]                          # 20 ms of sound, not a click

def onset_after(i, lim):
    return next((i + k for k in range(lim) if loud2(i + k)), None)

def offset_before(i, lim):
    return next((i - k for k in range(lim) if i - k >= 1 and S[i - k] and S[i - k - 1]), None)
```

## Snapping a line's edges

```python
def snap_in(t, pad=0.08, back=40):
    i = round(t / HOP)
    if S[i]:                                   # landed inside sound: walk back to the gap before it
        j = i
        while j > max(0, i - back) and S[j - 1]: j -= 1
        on = j
    else:                                      # landed in silence: Whisper can stamp a word up to seconds early
        on = onset_after(i, 400) or i
    prev = offset_before(on - 1, 60)           # never reach back into the previous word
    lo = prev + 2 if prev is not None else 0
    return max(on - round(pad / HOP), lo) * HOP

def snap_out(t, pad=0.20, fwd=40):
    i = round(t / HOP)
    if S[i]:
        j = i
        while j < min(n - 1, i + fwd) and S[j + 1]: j += 1
        off = j
    else:
        off = offset_before(i, 400) or i
    nxt = onset_after(off + 1, 60)             # never run into the next word
    hi = nxt - 2 if nxt is not None else n - 1
    return min(off + 1 + round(pad / HOP), hi) * HOP
```

Run on a test clip, a line Whisper stamped 2.90 to 4.78 s snapped to 3.01 to 5.05 s: the start moved later (Whisper was early), the end moved later (the tail of "app" plus the 0.2 s pad).

Choices behind the numbers:

- **Pads: 0.08 s before, 0.20 s after.** A breath in before a line sounds natural; a clipped breath doesn't. The tail pad is longer because word endings decay slowly and the ear notices a chopped tail more than a tight start.
- **Search windows:** 40 frames (0.4 s) inside sound for a normal edge, 12 frames for a "hard" edge where the agent chose the exact cut on purpose (mid-sentence joins). 400 frames (4 s) forward from silence for the early-stamp case. 60 frames (0.6 s) to look for the neighboring word.
- **Guards:** the start never goes earlier than 20 ms after the previous word's last sound, and the end never later than 20 ms before the next word's first. Without these, a pad on a tight join plays a sliver of a word that was cut.

## Pauses inside a line

A line kept whole can still hold a long pause (thinking, looking at notes). Inside each kept line:

- silences longer than **0.35 s** are cut, keeping **0.10 s** of silence on each side, so the rhythm stays human;
- pieces shorter than **0.25 s**, or with fewer than **12 frames (120 ms)** of speech in them, are dropped. They are stutters and noise blips.

How much pause to keep depends on the person. A fast talker with 0.1 s pauses sounds rushed; a slow one with 0.35 s left in sounds deliberate. Listen to a minute of the result before doing the whole thing.

## Overlaps between pieces

When two kept pieces come from the same take and the second starts before the first ends (snapping and pads can cause this), the overlap plays twice. In the project that produced "get you there, to there". Split every overlap at its quietest frame:

```python
for a, b in zip(pieces, pieces[1:]):
    if a["src"] == b["src"] and a["in"] < b["in"] < a["out"]:
        lo, hi = round(b["in"] / HOP), round(a["out"] / HOP)
        cut = (lo + int(np.argmin(sm[lo:hi]))) * HOP if hi > lo else b["in"]
        a["out"] = b["in"] = round(cut, 3)
pieces = [p for p in pieces if p["out"] - p["in"] >= 0.08]     # an overlap can leave a sliver
```

## Joins: fades, crossfades and clicks

A cut in the middle of a waveform is a jump from one sample value to another. The ear hears that jump as a click, and it is broadband, so EQ can't hide it.

- **Fade every piece in and out.** 20 ms linear ramps at both ends of every piece removed every click in the project. Shorter than about 5 ms can still click on low voices; longer than about 30 ms starts to swallow consonants.
- **Fade the audio of the piece, not the mix.** Fading after mixing also fades the background under the cut, which is audible as a dip.
- **Crossfade background, not voice.** Where two pieces of room sound meet with no voice (gaps, ambience beds), overlap them by 50 to 80 ms. For two unrelated stretches of noise use an equal-power curve (`qsin` in FFmpeg) so the level doesn't dip in the middle; for the same signal continuing, a linear curve (`tri`).

```sh
# two room-tone pieces, equal-power crossfade of 80 ms
ffmpeg -i tone_a.wav -i tone_b.wav -filter_complex "[0][1]acrossfade=d=0.08:c1=qsin:c2=qsin" bed.wav
```

- **A bed under everything hides the joins.** The project built a 120 s loop of the location's own background sound from the pauses in the take (each pause trimmed 0.25 s at both ends, typical level only, crossfaded with 80 ms) and laid it under the talking at the take's own background level. Gaps then sound like the place instead of digital silence. See [voice-matching.md](voice-matching.md).

## Speed control for slow talkers

Some people talk slower on camera than in conversation. A small speed-up makes them sound like themselves. In this project the talking played at 1.2x; that was right for one person and one take, not a default.

**How to judge it.** Measure speaking rate the same way on the person's footage and on a reference they think sounds right (a video they like, or themselves in a relaxed clip):

```python
import json
W = json.load(open("work/clip.words.json"))["words"]
talk = 0.0
for a, b in zip(W, W[1:] + [None]):
    gap = (b["start"] - a["end"]) if b else 0
    talk += (a["end"] - a["start"]) + (gap if gap <= 1.0 else 0)   # pauses up to 1 s count as talking; longer ones are dead air
print(f"{len(W)} words in {talk:.1f} s of speaking = {len(W) / talk * 60:.0f} words per minute")
for s in (1.0, 1.1, 1.15, 1.2, 1.25):
    print(f"  at {s}x: {len(W) / talk * 60 * s:.0f} wpm")
```

Pick the speed that brings them close to the reference, then listen. Viewers notice too much: on the previous video by the person behind this project, viewer complaints included audio jump cuts and speed-ups. Between 1.05x and 1.25x speech still sounds natural; past about 1.3x most voices start to sound hurried. Offer it as a choice with a short sample at two speeds, and let them pick.

**How to stretch the sound.**

| Method | Quality | Notes |
|---|---|---|
| FFmpeg `atempo` | Good for speech at 0.8 to 1.3x | Always available. Keeps pitch. Output length is off by a few ms (20.831 s instead of 20.833 s for 25 s at 1.2x), so trim or pad to the exact length afterwards |
| `rubberband` (CLI or FFmpeg's `rubberband` filter) | Better on music and breathy voices; fewer "phasey" artifacts | `rubberband -T1.2 -3 in.wav out.wav` (`-3` is the finer R3 engine). The FFmpeg filter only exists if FFmpeg was built with librubberband; check `ffmpeg -filters \| grep rubberband` |
| Re-speaking | Best | Sometimes the honest fix is to film the line again |

**Keeping picture in sync.** The picture speeds up by retiming frames: `setpts=(PTS-STARTPTS)/1.2,fps=60` drops every sixth frame of 60 fps video, evenly. Then, for every piece:

```python
nf = max(1, round(duration_in_source / SPEED * FPS))      # output frames for this piece
want = round(nf / FPS * sr)                                 # output samples: exactly the picture's length
s2 = stretched[:want] if len(stretched) >= want else np.pad(stretched, ((0, want - len(stretched)),) + ((0, 0),) * (stretched.ndim - 1))
```

Every piece's sound is cut or padded to exactly its picture length, so tiny per-piece differences can't add up over hundreds of cuts. The picture is rendered with `-frames:v nf` for the same reason.

## Leveling lines

Lines recorded at different distances or energy jump in level at cuts. Per line: the 75th percentile of the frame levels above that line's own 40th percentile (the voiced part, ignoring gaps). Gain = median of all lines minus this line, clipped to ±4 dB, the same gain for every piece of a line so nothing jumps mid-sentence. Then one gain for the whole voice track to about -16 LUFS. Details in [loudness.md](loudness.md).

## Checking

- Transcribe the render and compare it with the text you meant to keep. Missing or changed words at a join are clips.
- Repeated words within 4 s are leftover stumbles or overlaps (`tools/check_cut.py --words`).
- Listen to a few joins at normal speed with headphones. Clicks and swallowed consonants are easy to hear there and hard to see anywhere else.
