# Voice: noise, matching mics, and room tone

Fixing a voice without making it sound processed. The rule that came out of this project: change as little of the recording as possible, and only where it's broken.

## Split first, then fix only the broken part

DeepFilterNet3 estimates the voice in a recording. The difference between the original and that estimate is "everything else": room, wind, footsteps, the ball, mic rub. Because `voice + rest == original`, sample for sample, you can fix the rest without touching the voice, and leave everything outside the problem moments exactly as recorded.

```python
# Split a recording into voice and everything else with DeepFilterNet3 (48 kHz).
#   python dfn_split.py in.wav voice.wav rest.wav
import sys, numpy as np, soundfile as sf, torch
from df.enhance import enhance, init_df
model, state, _ = init_df()
x, sr = sf.read(sys.argv[1], always_2d=True); assert sr == state.sr(), f"needs {state.sr()} Hz"
v = enhance(model, state, torch.from_numpy(x[:, :1].T.astype(np.float32))).squeeze(0).numpy()
sf.write(sys.argv[2], v, sr, subtype="PCM_24")
sf.write(sys.argv[3], x[:len(v), 0] - v, sr, subtype="PCM_24")     # voice + rest == original, sample for sample
```

Setup that worked: its own Python 3.11 environment with `torch==2.0.1 torchaudio==2.0.2 deepfilternet==0.5.6 "numpy<2" soundfile`. 25 s of audio took about 3 s on a laptop CPU. Input must be 48 kHz (`ffmpeg -i in.mov -vn -ac 1 -ar 48000 orig.wav`).

## Mic rub (clothing, a chain) without touching the voice

The lav mic in this project rubbed on a chain: crackly bursts whenever the speaker moved. Finding them in the original would also find "s" sounds, which are loud above 10 kHz too. Finding them in the non-voice part only can't.

What a scratch looked like, measured: loud above 10 kHz, lasting 0.17 to 0.5 s, and crackly (many sharp spikes). What it isn't: a ball bounce or rim hit (one click, 0.01 to 0.08 s), a shoe slide or a breath (a smooth hump).

```python
# Remove mic-rub scratches without touching the voice: find them in the NON-voice part only, turn that part down there.
#   python descratch.py orig.wav voice.wav out.wav        (voice.wav from dfn_split.py)
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, find_peaks

THRESH, GAP, MIN_ABOVE, MIN_SPIKES = -60.0, 0.10, 0.09, 3      # dB above 10 kHz; s; s; sharp spikes per burst
x, sr = sf.read(sys.argv[1]); v, _ = sf.read(sys.argv[2])
x = x.mean(1) if x.ndim > 1 else x; n = min(len(x), len(v)); x, v = x[:n], v[:n]
rest = x - v                                                   # everything that isn't voice
h = int(sr * 0.01); nf = n // h
hi = sosfiltfilt(butter(4, 10000, "hp", fs=sr, output="sos"), rest)
db = 20 * np.log10(np.sqrt((hi[:nf * h].reshape(nf, h) ** 2).mean(1) + 1e-12))
above = np.where(db > THRESH)[0]
bursts = []                                                    # crossings closer than GAP are one burst
for i in above:
    if bursts and (i - bursts[-1][1]) * 0.01 <= GAP: bursts[-1][1] = i
    else: bursts.append([i, i])
out = x.copy(); found = []
for a, b in bursts:
    seg = db[a:b + 1]
    if (seg > THRESH).sum() * 0.01 < MIN_ABOVE: continue      # a ball bounce or a click: too short
    spikes, _ = find_peaks(seg, prominence=8, height=-55)
    if len(spikes) < MIN_SPIKES: continue                      # a smooth hump (a slide, a breath), not a crackle
    i0, i1 = max(0, (a - 3) * h), min(n, (b + 5) * h)          # 25 ms before, 40 ms after
    bg = np.sqrt(np.mean(rest[max(0, i0 - sr // 2):i0] ** 2) + 1e-12)       # background level just before
    lvl = np.sqrt(np.mean(rest[i0:i1] ** 2) + 1e-12)
    g = min(1.0, bg / lvl)
    ramp = np.ones(i1 - i0); r = min(h, (i1 - i0) // 2)
    ramp[:r] = np.linspace(1, g, r); ramp[r:-r] = g; ramp[-r:] = np.linspace(g, 1, r)
    out[i0:i1] = v[i0:i1] + rest[i0:i1] * ramp                 # voice untouched, the rest turned down
    found.append((round(i0 / sr, 2), round(i1 / sr, 2), round(20 * np.log10(g), 1)))
sf.write(sys.argv[3], out, sr, subtype="PCM_24")
print(f"{len(found)} scratches fixed:", found)
```

On a test with three synthetic 0.3 s crackle bursts laid over real speech, it found all three and turned them down 14 to 23 dB, with the voice untouched. The project's version also ran a gentler pass for single ticks (turned down above 1.5 kHz only, so footsteps keep their thump) and protected ball and rim hits, found by their low thump.

Numbers to tune on new footage: `THRESH` (look at the high band's level in a quiet stretch and in a scratch), `MIN_ABOVE`, `MIN_SPIKES`.

## Why heavy denoising sounds like a tin can

A model like DeepFilterNet keeps what it thinks is voice and removes the rest. On a clean lav recording the rest is mostly noise, so it sounds fine. On a phone recorded indoors, a lot of what makes a voice sound full is low-level: the chest resonance under 200 Hz that a small mic barely picks up, and the room's reflections that fill in between words. The model treats much of that as "not voice" and removes it, and what's left is thin and boxy.

In this project a line was re-recorded on a phone indoors to replace one from the outdoor lav. Five versions were ranked by ear (a second model listened to each one spliced into the real take):

- DeepFilterNet, then a full spectrum match, then EQ fixes: ranked low, and the owner heard it as "like a tin can."
- **The raw phone recording, half-strength spectrum match, one gentle 2 dB dip at 2.2 kHz, the location's background under it: the best.**

Use denoising to split, or on genuinely noisy audio. Don't use it to make a quiet recording "cleaner".

## Matching one mic to another

Two recordings of the same voice on different mics differ mostly in their long-term average spectrum (LTAS): how much energy sits at each frequency over many seconds of speech. Matching that with an EQ gets most of the way.

```python
# Make recording X sound like reference R: match their long-term speech spectrum with a linear-phase EQ.
#   python ltas_match.py phone.wav ref.wav out.wav [strength 0..1]
import sys, numpy as np, soundfile as sf
from scipy.signal import welch, firwin2, fftconvolve

x, sr = sf.read(sys.argv[1]); r, sr2 = sf.read(sys.argv[2]); assert sr == sr2
x = x.mean(1) if x.ndim > 1 else x; r = r.mean(1) if r.ndim > 1 else r
strength = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
h = int(sr * 0.01)

def voiced(m):
    """only the loudest 30% of 10 ms frames: vowels, not pauses or room noise"""
    n = len(m) // h
    db = 20 * np.log10(np.sqrt((m[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12))
    keep = np.where(db > np.percentile(db, 70))[0]
    return np.concatenate([m[i * h:(i + 1) * h] for i in keep])

def ltas(m):
    f, p = welch(voiced(m), sr, nperseg=8192)
    return f, p

def third_octave(f, p):
    out = np.empty_like(p)
    for i, fi in enumerate(f):
        sel = (f >= fi / 2 ** (1 / 6)) & (f <= fi * 2 ** (1 / 6))
        out[i] = p[sel].mean() if sel.any() else p[i]
    return out

f, pr = ltas(r)
_, px = ltas(x)
g = 10 * np.log10(third_octave(f, pr) + 1e-20) - 10 * np.log10(third_octave(f, px) + 1e-20)
g -= np.median(g[(f > 500) & (f < 3000)])                  # shape only; loudness is matched separately
band = (f > 70) & (f < 14000)                               # outside this, hold the edge values
g[f <= 70] = g[band][0]; g[f >= 14000] = g[band][-1]
g = np.clip(g * strength, -12, 12)
fir = firwin2(4097, f / (sr / 2), 10 ** (g / 20))          # linear phase: no smearing of consonants
y = fftconvolve(x, fir, mode="same")
y *= np.sqrt(np.mean(voiced(r) ** 2) / np.mean(voiced(y) ** 2))    # match speech loudness
sf.write(sys.argv[3], y, sr, subtype="PCM_24")

def dist(a):                                                # how far a recording's shape is from the reference
    _, pa = ltas(a)
    d = 10 * np.log10(third_octave(f, pa) + 1e-20) - 10 * np.log10(third_octave(f, pr) + 1e-20)
    sel = (f > 100) & (f < 10000)
    return np.std(d[sel] - np.median(d[sel]))
print(f"spectral distance to reference: before {dist(x):.1f} dB, after {dist(y):.1f} dB (strength {strength})")
```

Tested on a "phone" version of real speech (high-pass 250 Hz, low-pass 6 kHz, +6 dB at 2.5 kHz): the spectral distance to the original went from 3.6 dB to 3.0 dB at half strength and to 1.7 dB at full strength.

Why each step:

- **Voiced frames only** (loudest 30%). Pauses are room noise, and they'd pull the EQ toward matching the room instead of the voice.
- **1/3-octave smoothing.** Without it the EQ follows individual harmonics of one person's pitch, which ring.
- **Level-neutral** (median gain between 500 Hz and 3 kHz set to 0). Loudness is matched separately; mixing the two makes the EQ boost everything.
- **Linear-phase FIR, 4097 taps.** Same delay at every frequency, so consonants don't smear. 4097 taps at 48 kHz resolve down to about 12 Hz.
- **Clipped to ±12 dB.** A phone has almost nothing under 150 Hz; asking for +20 dB there just raises noise.
- **Half strength.** Full strength measured closer and sounded worse by ear on the real re-record. Let the listener decide between 0.5 and 1.0.

The project's version also iterated the match three times when the input had been through DeepFilterNet (its output isn't linear, so one measurement isn't enough), and leveled each phrase toward the take's median by at most ±5 dB with an 80 ms glide, because the speaker moved closer and farther from the phone.

## Room tone

Digital silence between lines sounds like a mistake, and a re-recorded line with no background sounds pasted in. A bed of the location's own background sound fixes both.

```python
# A loop of a location's own background sound, built from the pauses in a take, for gaps and under re-recorded lines.
#   python bed.py take.wav bed.wav [seconds]
import sys, numpy as np, soundfile as sf
from scipy.ndimage import uniform_filter1d, percentile_filter

a, sr = sf.read(sys.argv[1]); m = a.mean(1) if a.ndim > 1 else a
want = float(sys.argv[3]) if len(sys.argv) > 3 else 120
h = int(sr * 0.01); n = len(m) // h
db = 20 * np.log10(np.sqrt((m[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12))
sm = 10 * np.log10(uniform_filter1d(10 ** (db / 10), 3) + 1e-12)
S = sm > np.maximum(percentile_filter(sm, 10, size=400) + 9, -50)      # same speech test as for cutting

runs, st = [], None                       # pauses longer than 1.5 s, trimmed 0.25 s at each end (breaths, word tails)
for i, s in enumerate(S):
    if not s and st is None: st = i
    if s and st is not None:
        if i - st > 150: runs.append((st + 25, i - 25))
        st = None
if not runs: sys.exit("no pauses of 1.5 s or more to build from")
lv = np.array([np.median(sm[x:y]) for x, y in runs]); med = np.median(lv)
spread = np.array([np.percentile(sm[x:y], 95) - np.percentile(sm[x:y], 10) for x, y in runs])
good = [r for r, l, s in zip(runs, lv, spread) if abs(l - med) < 2.5 and s <= np.percentile(spread, 60)]   # typical and steady

xf = int(0.08 * sr); bed = np.zeros(0)
for x, y in good:
    seg = m[x * h:y * h].copy()
    if len(bed) == 0: bed = seg; continue
    r = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2                     # 80 ms crossfade
    bed = np.concatenate([bed[:-xf], bed[-xf:] * (1 - r) + seg[:xf] * r, seg[xf:]])
while len(bed) < sr * want: bed = np.concatenate([bed, bed[::-1]])    # reversed copies hide the loop point
bed = bed[:int(sr * want)]
sf.write(sys.argv[2], np.stack([bed, bed], 1), sr, subtype="PCM_24")
print(f"{len(good)} of {len(runs)} pauses used, bed level {20 * np.log10(np.sqrt(np.mean(bed ** 2)) + 1e-12):.1f} dBFS")
```

- Only typical, steady pauses: a pause with a car or a shout in it makes a bed with a car in it, every time it loops.
- Trim 0.25 s off each end of a pause; the edges hold breaths and word tails.
- Equal-power crossfades (80 ms) between pieces of noise keep the level steady.
- To loop, append the bed reversed. Noise played backwards sounds the same, and the join has no jump.
- Under a re-recorded line, set the bed so the background-to-speech ratio matches the original take: measure the original's pause level and speech level, and subtract the new recording's own noise floor (in power) from the target.

## Checking by ear

These are judgments a number can't settle. What worked: splice the candidate into the real take (a sentence before and after), make several versions, and have them compared blind in one sitting. A model that can listen to audio can do the first pass ([model-grader.md](model-grader.md)); the person decides.
