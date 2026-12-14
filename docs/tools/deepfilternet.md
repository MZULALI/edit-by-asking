# DeepFilterNet

Deep dive: [voice-matching](../deep/voice-matching.md) (splitting voice from noise, mic rub, matching mics).

A free model that separates a voice from the noise around it, at 48 kHz.

## When it helps

Noise you can't film around: a mic rubbing on clothing, wind, traffic, hum. It's also a clean way to split a recording into "voice" and "everything else," so each can be fixed on its own.

## Install

Python package, needs PyTorch. The project gave it its own environment with these versions, which worked:

```sh
python3.11 -m venv .venv-dfn
.venv-dfn/bin/pip install torch==2.0.1 torchaudio==2.0.2 deepfilternet==0.5.6 "numpy<2" soundfile
```

Same on macOS, Windows (`.venv-dfn\Scripts\pip`) and Linux. It downloads its model weights on first use. It also installs a `deepFilter` command: `deepFilter noisy.wav -o outdir/`.

## How it was used in my video

My mic was clipped onto my shirt and rubbed on my chain, so every big movement left a scratchy spike. I asked: "Can you get rid of that without changing how my voice sounds?" The agent found DeepFilterNet on its own.

It didn't just play DeepFilterNet's output. It used it to split the audio into my voice and everything else. It found the scratches in the "everything else" part only (loud above 10 kHz, lasting 0.17 to 0.5 s, crackly), so my own "s" sounds couldn't trigger it. Inside each scratch it turned the non-voice part down to the court's background level. Ball bounces and rim hits are single clicks, so they stayed. Everywhere else the audio is the original.

## Example

Split a recording into voice and the rest (adapted from the project's `dfn_enhance.py`):

```python
import numpy as np, soundfile as sf, torch
from df.enhance import enhance, init_df

model, state, _ = init_df()                                  # DeepFilterNet3
x, sr = sf.read("orig.wav", always_2d=True)                  # must be 48 kHz
assert sr == state.sr()
voice = enhance(model, state, torch.from_numpy(x[:, :1].T.astype(np.float32))).squeeze(0).numpy()
rest = x[:len(voice), 0] - voice                             # everything that isn't voice
sf.write("voice.wav", voice, sr)
sf.write("rest.wav", rest, sr)
```

Make the input with `ffmpeg -i in.mov -vn -ac 1 -ar 48000 orig.wav`.

## Gotchas

- **It can change how a voice sounds.** On the chain noise it worked. On a line I re-recorded on my phone indoors, it made me sound "like a tin can." That line sounded better with almost no processing.
- Using it to split, then fixing only the bad moments, keeps everything else exactly as recorded. Running a whole file through it changes all of it.
- 48 kHz in, or it refuses.
- If it won't install or import, use the pinned versions above in their own environment.

License: MIT / Apache-2.0.
