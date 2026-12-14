# Wind and handling noise

**The problem.** Filming outside on a phone: wind hits the mic and roars in low bursts. Handheld, fingers and clothing rub the phone or the mic and leave thumps and crackle. These are the most common audio problems for someone filming on a phone, and the easiest to make worse by over-cleaning.

The footage in this project had a close relative of it: a lav mic rubbing on a chain. The approach that worked there carries over. See [../deep/voice-matching.md](../deep/voice-matching.md) for that story.

## What wind looks like in the signal

- Mostly under 300 Hz, often under 150 Hz. Speech has little that matters below 80 Hz.
- Bursts (gusts) lasting a second or more, rising and falling, unrelated to the words.
- In bad cases the mic overloads: the waveform clips flat, and that can't be undone, only hidden.

Handling noise: short thumps (low, under 0.1 s) and rubbing crackle (broadband, sustained, crackly). Clicks: single sharp spikes.

## The approach

1. **High-pass at 80 Hz.** Free, and removes the worst rumble without changing how a voice sounds. In FFmpeg: `highpass=f=80`.
2. **Split voice from everything else** with DeepFilterNet ([../deep/voice-matching.md](../deep/voice-matching.md), `dfn_split.py`). The split adds back up to the original exactly.
3. **Turn down only the low band of the non-voice part, only during gusts.** Gusts are found as the non-voice low band rising more than 6 dB over its calm level (the quietest second in a 4 s neighborhood).
4. **Leave everything else alone.** Outside gusts the audio is the original.

```python
# Wind and handling noise: high-pass the rumble, then turn down only the low band, only during gusts,
# only in the non-voice part (voice from DeepFilterNet, see dfn_split.py).
#   python dewind.py windy.wav voice.wav out.wav
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
from scipy.ndimage import uniform_filter1d, minimum_filter1d

x, sr = sf.read(sys.argv[1]); v, _ = sf.read(sys.argv[2])
x = x.mean(1) if x.ndim > 1 else x; n = min(len(x), len(v)); x, v = x[:n], v[:n]
hp = lambda s, f: sosfiltfilt(butter(2, f, "hp", fs=sr, output="sos"), s)
lp = lambda s, f: sosfiltfilt(butter(4, f, "lp", fs=sr, output="sos"), s)
x, v = hp(x, 80), hp(v, 80)                      # 1. nothing a voice needs lives under 80 Hz; wind lives there
rest = x - v
low, high = lp(rest, 300), rest - lp(rest, 300)  # 2. wind energy is in the low band of the non-voice part
h = sr // 100
lv = lambda s: 20 * np.log10(np.sqrt(uniform_filter1d(s ** 2, h)) + 1e-9)
L = lv(low)
floor = minimum_filter1d(uniform_filter1d(L, sr), sr * 4)       # the calm level, from the quietest second nearby
over = np.clip(L - floor - 6, 0, None)                         # dB above calm + 6 dB = gust
gain = 10 ** (-uniform_filter1d(over, sr // 10) / 20)          # take it back down to calm, 100 ms glides
out = v + high + low * gain
sf.write(sys.argv[3], out, sr, subtype="PCM_24")
print(f"low-band gain: median {20 * np.log10(np.median(gain)):.1f} dB, deepest {20 * np.log10(gain.min()):.1f} dB")
```

Tested on real speech with three synthetic gusts (low-passed noise at 150 Hz, rising and falling over 2.5–4 s): in the worst gust the low band went from -22.2 dBFS back to -43.0 (the clean recording had -40.5 there); between gusts the output was identical to the high-passed original (correlation 0.9998).

## Other tools, and when

| Tool | Good for | Watch out |
|---|---|---|
| `highpass=f=80` | Always, for voice | Higher than ~120 Hz thins deep voices |
| `afftdn=nr=12:nf=-30` (FFmpeg) | Steady hiss or hum | Not gusts: it learns a noise floor that wind keeps changing |
| `adeclick` (FFmpeg) | Clicks and pops | Leaves thumps |
| `arnndn=m=model.rnnn` (FFmpeg) | A lighter speech denoiser | Needs a model file; artifacts on music and effects |
| DeepFilterNet on the whole file | Very noisy recordings where the voice is buried | Changes the voice. On a phone recording indoors it made the voice "like a tin can" |

## When it can't be fixed

If the mic overloaded (flat-topped waveform, harsh distortion in the gust), the words under it are damaged. Options, best first: re-record the line ([../deep/voice-matching.md](../deep/voice-matching.md) on matching it), cut the line, or cover the gust with music or captions. Say so plainly instead of over-processing.

## Next time

A foam or furry windscreen on the mic, the phone's mic turned away from the wind, or a lav under the shirt collar. Ten seconds of filming the place with nobody talking gives a clean background bed for later.
