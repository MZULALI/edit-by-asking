# Music under a voice

**The problem.** Background music makes a video feel finished, but music at one level either drowns the voice or disappears in the gaps. And music you don't have the rights to gets the video muted, blocked, or its money sent to someone else.

## Rights first

- **Safe:** YouTube's Audio Library (free, cleared for YouTube; some tracks need a credit line in the description), music you made, music you've licensed for this use (Epidemic Sound, Artlist and similar, under their terms), and sound effect libraries with clear licenses. This project's sound effects came from Mixkit (Sound Effects Free License) and Pixabay (Content License), neither needing attribution, with sources written down in the project.
- **Not safe:** commercial songs, "no copyright" uploads of unclear origin, music ripped from another video. Content ID matches even a few seconds.
- Write down every track's source and license in the project as you add it, and put required credit lines in the description.

On the previous video by the person behind this project, the viewer complaints were about the music. Ask what they want before adding any, and keep it quiet.

## Ducking: music down while someone talks

**From the transcript** (predictable; ducks for words, not for coughs or wind):

```python
# Music under a voice: turn the music down while words are being said, back up in the gaps.
# Driven by the transcript, so it ducks for words and not for coughs, bumps or wind.
#   python duck.py words.json music.wav voice.wav out.wav [duck_db] [music_gap_db]
import json, sys, numpy as np, soundfile as sf
from scipy.ndimage import uniform_filter1d

words, mus, voi, out = sys.argv[1:5]
duck_db = float(sys.argv[5]) if len(sys.argv) > 5 else -14      # music level while talking, relative to the voice
gap_db = float(sys.argv[6]) if len(sys.argv) > 6 else -6        # music level in gaps, relative to the voice
m, sr = sf.read(mus, always_2d=True); v, sr2 = sf.read(voi, always_2d=True); assert sr == sr2
n = len(v); m = np.resize(m, (n, m.shape[1])) if len(m) < n else m[:n]   # loop or trim the music to the voice
talk = np.zeros(n)
for w in json.load(open(words))["words"]:
    talk[int(max(0, w["start"] - 0.15) * sr):int((w["end"] + 0.35) * sr)] = 1     # lead in a little, hang on after
rms = lambda x: np.sqrt(np.mean(x ** 2) + 1e-12)
v_lvl = 20 * np.log10(rms(v[talk > 0]))
m_lvl = 20 * np.log10(rms(m))
g_talk = 10 ** ((v_lvl + duck_db - m_lvl) / 20)                    # music sits duck_db under the voice while talking
g_gap = 10 ** ((v_lvl + gap_db - m_lvl) / 20)                      # and comes up in the gaps
gain = np.where(talk > 0, g_talk, g_gap)
gain = uniform_filter1d(gain, int(0.25 * sr))                      # 250 ms ramps: audible as "the music backs off", not as pumping
mix = v + m * gain[:, None]
peak = np.abs(mix).max(); mix = mix / peak * 0.89 if peak > 0.89 else mix
sf.write(out, mix, sr, subtype="PCM_24")
lv = lambda sel: 20 * np.log10(rms((m * gain[:, None])[sel]))
print(f"voice {v_lvl:.1f} dBFS; music while talking {lv(talk > 0):.1f}, in gaps {lv(talk == 0):.1f}")
```

Tested with 25 s of real speech and a synthetic music bed: voice at -35.2 dBFS, music while talking -48.8 (about 14 dB under), in gaps -41.4 (about 6 dB under).

- **Lead in 0.15 s before a word and hang on 0.35 s after,** so the music doesn't bounce up between words of the same sentence.
- **250 ms ramps.** Faster sounds like pumping; slower lets music cover the first word.
- **How far under:** 12–18 dB under the voice while talking is a common range for speech over music. Lyrics compete with words much more than instrumentals do; use instrumentals under talking.

**With FFmpeg's sidechain compressor** (reacts to the voice's level, no transcript needed):

```sh
ffmpeg -i music.wav -i voice.wav -filter_complex \
 "[0:a]volume=0.12[m];[m][1:a]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=400:makeup=1[d];\
  [d][1:a]amix=inputs=2:normalize=0[out]" -map "[out]" mix.wav
```

- `volume=0.12` sets the music's level in gaps; the compressor only ever turns it down from there.
- `threshold=0.02` (about -34 dBFS): how loud the voice must be before the music ducks. Set it just above the voice track's background noise, or noise alone will duck the music.
- `ratio=8`, `attack=20` ms, `release=400` ms: a strong, quick duck and a slow return.
- `amix=normalize=0` stops amix from halving both inputs.

## Mixing it in

- Duck first, then master the whole mix to -14 LUFS ([../deep/loudness.md](../deep/loudness.md)). Check that the voice still sits at least 10 dB over the music during words.
- Fade music in and out (1–2 s) at the start and end, and at any hard cut in the video where the music should stop. A track that ends mid-phrase on a cut sounds like a mistake.
- Cut music on its beats: find beat times with `librosa.beat.beat_track` and move the music's start so a downbeat lands on the cut.
