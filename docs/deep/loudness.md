# Loudness

How loud a video is, measured the way platforms measure it, and how to get a voice to sit clearly over everything else.

## The units

- **LUFS** (integrated loudness): the average loudness of the whole thing, weighted the way ears hear and ignoring silence. YouTube plays louder videos quieter, to about -14 LUFS. It doesn't turn quiet ones up.
- **dBTP** (true peak): the highest point of the waveform including between samples, which is where clipping happens after AAC encoding. Keep it at -1 dBTP or lower.
- **LRA** (loudness range): how much the loudness moves around, in LU. Talking videos are usually under 10.
- **Short-term loudness**: loudness over a 3 s window, every 0.1 s. Good for "does the voice stay even?"

## The levels used in this project

| What | Level | Why |
|---|---|---|
| Each line of voice | within ±4 dB of the median line | Lines filmed closer or louder jump at cuts. Same gain for every piece of a line, so nothing jumps mid-sentence |
| Voice track | about -16 LUFS | Leaves room for the final master and keeps clips under it |
| Clips under the voice | muted | Their own speech under the voice was the most common mistake |
| Clips in gaps (no voice) | their real level, never louder than the voice | A ball bounce at full level next to a quiet voice sounds like a jump scare |
| Background bed in gaps | the location's own background level | Gaps sound like a place, not like a dropout |
| Final master | -14 LUFS, true peak ≤ -1 dBTP | YouTube's normalization target |

## Two-pass loudnorm

One pass of `loudnorm` adjusts gain as it goes, which pumps on speech. Two passes measure first, then apply:

```python
import json, re, subprocess

def measure(path, target=-14.0, tp=-1.0, lra=11.0):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                          f"loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return json.loads(err[err.rindex("{"):err.rindex("}") + 1])

def normalize(src, dst, target=-14.0, tp=-1.0, lra=11.0):
    m = measure(src, target, tp, lra)
    af = (f"loudnorm=I={target}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ar", "48000", "-c:a", "pcm_s24le", dst], check=True)
    after = measure(dst, target, tp, lra)
    # linear only holds if the gain fits under the peak ceiling; otherwise loudnorm switched to dynamic mode
    fits = float(m["input_tp"]) + (target - float(m["input_i"])) <= tp
    print(f"{m['input_i']} LUFS / {m['input_tp']} dBTP -> {after['input_i']} LUFS / {after['input_tp']} dBTP"
          f" ({'linear' if fits else 'dynamic: peaks too high for one gain'})")
```

`linear=true` asks for one steady gain. It only gets it when `measured peak + gain` stays under the ceiling. Otherwise loudnorm silently switches to dynamic mode. On a 25 s test of raw phone voice (-29.66 LUFS, peak -12.76 dBTP), a -16 target needed +13.66 dB, which would have put the peak at +0.9 dBTP, so it went dynamic and landed at **-15.59** instead of -16.

## Gain plus a limiter

When the peaks are too high for one gain, a limiter on only those peaks keeps the gain steady everywhere else:

```python
def gain_and_limit(src, dst, target=-14.0, ceiling_db=-1.5):
    """one steady gain to the target, with a limiter catching only the few peaks that would go over"""
    i, tp = measure_i_tp(src)
    g = target - i
    lim = 10 ** (ceiling_db / 20)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af",
                    f"volume={g:.2f}dB,alimiter=limit={lim:.4f}:attack=5:release=60:level=disabled",
                    "-ar", "48000", "-c:a", "pcm_s24le", dst], check=True)

def measure_i_tp(path):
    m = measure(path)
    return float(m["input_i"]), float(m["input_tp"])
```

Same test clip: -29.66 → **-16.22 LUFS, -1.47 dBTP**. A very quiet clip (-41.66, +27.66 dB of gain) came out at -14.76: limiting that much takes loudness off the top. Run it twice (measure the output, add the difference) when it lands more than about 0.3 LU off.

- `limit=0.84` is -1.5 dBFS. The limiter works on sample peaks; the extra 0.5 dB under the -1 dBTP target covers the peaks between samples.
- `attack=5:release=60` (ms): fast enough to catch a plosive, slow enough not to distort a vowel.
- `level=disabled` stops `alimiter` from turning everything up to the limit.

## Leveling lines before mastering

Mastering a mix where the voice is too quiet makes everything louder, including clips that were already too loud. Level the voice first ([speech-cutting.md](speech-cutting.md#leveling-lines)), set it to about -16 LUFS, mix, then master to -14.

Per-phrase leveling within one take (for a re-recorded line or a take where the person moved around): find phrases (speech separated by more than 0.35 s), take each phrase's 80th-percentile frame level, set each toward the median by at most ±5 dB, and glide between gains over 80 ms. A step in gain is audible; an 80 ms glide isn't.

## Checking

```sh
ffmpeg -i final.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I:|LRA:|Peak:)"
```

The project's check also measured:

- how much the voice varies line to line while talking (short-term loudness during words, from the transcript): within about ±3 LU;
- seconds where a clip was louder than the voice under it (render the mix minus the voice track, compare levels per 0.1 s): zero.

## Gotchas

- `loudnorm` resamples to 192 kHz inside. Always set `-ar 48000` on the output.
- Measure the final file, after AAC encoding. Encoding can raise true peaks by a fraction of a dB.
- Short files (a few seconds) measure unreliably; integrated loudness needs several seconds of sound.
- Platforms differ: YouTube about -14, Spotify podcasts -14 to -16, Apple Podcasts -16. TikTok and Instagram don't publish a target; -14 works.
