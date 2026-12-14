# Syncing a second camera or a separate mic

**The problem.** Two phones filming the same moment from different angles, or a phone filming while a separate recorder (or a second phone in a pocket) records better sound. They start at different times, and their clocks run at slightly different speeds, so even once lined up they slowly drift apart.

## Line them up by their sound

Both recordings heard the same thing. Cross-correlation slides one recording's sound along the other and finds where they match best. It doesn't need a clap; ordinary talking works, though a clap at the start makes it certain.

```python
# Line up two recordings of the same moment (two cameras, or a camera and a separate mic) by their sound.
#   python sync.py a.(wav|mp4|mov) b.(wav|mp4|mov)   -> how far B starts after A, and whether B's clock drifts
import subprocess, sys, numpy as np
from scipy.signal import fftconvolve

SR = 16000                                            # 1 sample = 0.06 ms: plenty for lining up, still fast
def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(np.float64)
    return (x - x.mean()) / (x.std() + 1e-12)

def offset(a, b, a0, dur, search):
    """where a's window [a0, a0+dur] appears in b, searching +-search s around a0. Returns (seconds into b, peak quality)"""
    w = a[int(a0 * SR):int((a0 + dur) * SR)]
    lo = max(0, int((a0 - search) * SR)); seg = b[lo:lo + len(w) + int(2 * search * SR)]
    c = fftconvolve(seg, w[::-1], mode="valid")
    k = int(np.argmax(c)); top = c[k]
    c2 = c.copy(); c2[max(0, k - SR // 10):k + SR // 10] = 0        # second-best peak, at least 0.1 s away
    return (lo + k) / SR, top / (np.max(c2) + 1e-9)

a, b = load(sys.argv[1]), load(sys.argv[2])
# 1. rough: the whole of b against the first part of a, wide search
t_b, q = offset(a, b, 5.0, 10.0, 5.0)
lag = 5.0 - t_b                                       # b starts `lag` seconds after a
print(f"B starts {lag:.4f} s after A (peak {q:.1f}x the next best; under ~1.5 means unsure)")
# 2. drift: measure again near the end. B time = A time - lag, so the two measurements give B's rate against A
end = min(len(a) / SR, len(b) / SR + lag) - 6.0
t_b2, q2 = offset(a, b, end, 4.0, 0.5 + abs(lag))
lag2 = end - t_b2
ratio = (t_b2 - t_b) / (end - 5.0)                    # seconds of B per second of A
print(f"near the end B is {lag2:.4f} s behind; B runs {(ratio - 1) * 100:+.3f}% long over {end - 5.0:.0f} s")
if abs(lag2 - lag) > 0.5 / 60:                        # more than half a frame apart by the end: fix it
    print(f"  B on A's timeline: ffmpeg -i B -af \"atempo={ratio:.6f},adelay={lag * 1000:.0f}:all=1\" B_on_A.wav")
else:
    print(f"  B on A's timeline: ffmpeg -i B -af \"adelay={lag * 1000:.0f}:all=1\" B_on_A.wav")
```

How it was tested: 75 s of real speech, and a "second mic" made from it that starts 1.234 s later, runs 0.05% slow, has a different EQ (200 Hz–7 kHz) and added noise. The script found the offset and the drift:

```
B starts 1.2281 s after A (peak 2.2x the next best; under ~1.5 means unsure)
near the end B is 1.1991 s behind; B runs +0.045% long over 64 s
  B on A's timeline: ffmpeg -i B -af "atempo=1.000452,adelay=1228:all=1" B_on_A.wav
```

After applying that line, measuring again gave 0.0001 s at the start and 6 ms at the end: under half a frame at 60 fps.

Details that matter:

- **Normalize both** (zero mean, unit variance) so a quiet and a loud recording still match.
- **8–16 kHz mono is enough** and makes it fast. FFT convolution makes even long searches quick.
- **Check the peak.** If the best match isn't clearly better than the second best (the script prints the ratio), the match is unreliable: repeated phrases, music, or very different sound. Try another window, or find a clap by eye.
- **Measure twice, far apart,** for drift. Phone and recorder clocks commonly differ by tens of parts per million; over 20 minutes that's tens of milliseconds, enough to see lips out of sync.

## Fixing drift

- **Stretch the sound:** `atempo=<ratio>` on the second recording, as printed. Pitch stays the same; at ratios this close to 1 it's inaudible.
- **Or resample by the ratio** if you want sample-exact: `asetrate=48000*<ratio>,aresample=48000` (this changes pitch by the same tiny amount, which nobody can hear at 0.05%).
- **For a second camera,** retime the picture: `setpts=PTS/<ratio>`, then `fps=60`.

## Using two cameras in one cut

- Put both on one timeline: camera A's time is the master; every cut list entry says which camera and which A-time span. Render each piece from the right file at `A_time - offset` (scaled for drift).
- Use the better microphone for the whole video, not whichever camera is on screen. Switching sound at every camera cut changes the tone at every cut.
- Match the cameras' colors before cutting between them ([../deep/color-pipelines.md](../deep/color-pipelines.md), last section).

## Next time

A loud clap on camera at the start (and ideally at the end) of every take, with every device recording. Same frame rate on both cameras.
