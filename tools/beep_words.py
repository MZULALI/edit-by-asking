"""Beep out words (swears, names) at the same loudness as the word itself.

    python tools/beep_words.py renders/v3.mp4 renders/v3_beeped.mp4 --words work/v3.words.json --list "damn,shit"
    python tools/beep_words.py renders/v3.mp4 renders/v3_beeped.mp4 --at 12.30-12.62 --at 40.10-40.48

Give the words to find in a transcript of THIS file (run tools/transcribe.py on the render first), or give the times
yourself with --at. For each one, the sound is muted for the length of the word and a 1 kHz tone takes its place.
The tone is set to the loudness of the spoken part of that word, so a shouted word gets a loud beep and a mumbled
one a quiet beep. Short fades at both ends stop it clicking. The picture is copied untouched.

Prints every beep with its time and level, so you can check them. Writes a new file; the input is only read.
Needs: Python 3, ffmpeg.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave
from array import array

SR = 48000


def read_pcm(path):
    """the file's audio as 16-bit stereo at 48 kHz"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array("h")
    a.frombytes(raw[: len(raw) // 4 * 4])
    if sys.byteorder == "big":
        a.byteswap()
    return a


def word_level(a, i0, i1):
    """RMS of the loud part of the word: 10 ms frames within 10 dB of its loudest frame"""
    h = SR // 100
    frames = []
    for i in range(i0, i1 - h + 1, h):
        seg = a[2 * i:2 * (i + h)]
        frames.append(sum(x * x for x in seg) / len(seg))
    if not frames:
        return 0.0
    top = max(frames)
    loud = [f for f in frames if f >= top / 10]
    return math.sqrt(sum(loud) / len(loud))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--words", help="transcript JSON of this same file, from tools/transcribe.py")
    ap.add_argument("--list", help="comma-separated words to beep (matched without case or punctuation)")
    ap.add_argument("--at", action="append", default=[], help="a span to beep, start-end in seconds (repeatable)")
    ap.add_argument("--pad", type=float, default=0.03, help="extra seconds beeped on each side of a word")
    ap.add_argument("--freq", type=float, default=1000.0)
    a = ap.parse_args()

    spans = []
    for s in a.at:
        x, y = s.split("-")
        spans.append((float(x), float(y), "(by time)"))
    if a.words and a.list:
        want = {re.sub(r"[^a-z0-9']", "", w.lower()) for w in a.list.split(",") if w.strip()}
        for w in json.load(open(a.words))["words"]:
            n = re.sub(r"[^a-z0-9']", "", w["word"].lower())
            if n in want or any(n.startswith(x) and len(x) >= 4 for x in want):
                spans.append((w["start"] - a.pad, w["end"] + a.pad, w["word"]))
    if not spans:
        sys.exit("Nothing to beep. Give --at times, or --words with --list.")

    pcm = read_pcm(a.inp)
    n_frames = len(pcm) // 2
    fade = int(0.008 * SR)
    for s, e, label in sorted(spans):
        i0, i1 = max(0, int(s * SR)), min(n_frames, int(e * SR))
        if i1 - i0 < 2 * fade:
            continue
        rms = word_level(pcm, i0, i1)
        amp = math.sqrt(2) * rms                       # a sine with this peak has the word's RMS
        n = i1 - i0
        for k in range(n):
            g = min(1.0, k / fade, (n - 1 - k) / fade)  # 0 at the edges, 1 inside
            tone = amp * math.sin(2 * math.pi * a.freq * k / SR) * g
            for c in (0, 1):
                j = 2 * (i0 + k) + c
                v = pcm[j] * (1 - g) + tone
                pcm[j] = int(max(-32768, min(32767, v)))
        db = 20 * math.log10(rms / 32768 + 1e-12)
        print(f"  beep {s:8.2f}-{e:.2f}  {label:<14} {db:6.1f} dBFS")

    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, "beeped.wav")
        with wave.open(wav, "wb") as f:
            f.setnchannels(2)
            f.setsampwidth(2)
            f.setframerate(SR)
            if sys.byteorder == "big":
                pcm.byteswap()
            f.writeframes(pcm.tobytes())
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        has_video = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=index",
                                    "-of", "csv=p=0", a.inp], capture_output=True, text=True).stdout.strip()
        if a.out.lower().endswith(".wav") or not has_video:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-c:a", "pcm_s16le", a.out], check=True)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.inp, "-i", wav, "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", a.out], check=True)
    print(f"{len(spans)} beeps -> {a.out}")


if __name__ == "__main__":
    main()
