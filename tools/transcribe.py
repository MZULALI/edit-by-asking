"""Transcribe the talking in a video or audio file with Whisper, word by word, with start and end times.

The word times are what let cuts land between words, and the transcript is how an agent "watches" a long clip:
it reads what was said and when. By default Whisper is nudged to keep stumbles ("um", "I- I", "the the"),
because those are exactly what a first cut needs to find. Use --clean for a tidy transcript instead.

    python tools/transcribe.py footage/IMG_0001.MOV
    python tools/transcribe.py footage/IMG_0001.MOV --model small      # faster, less accurate
    python tools/transcribe.py renders/v3.mp4 -o work/v3.words.json    # transcribe a render to check it

Writes <out>.json (words and segments) and <out>.txt (one line per sentence with its time, easy to read).
Default output: work/<file name>.words.json. The original file is only read.

Needs: ffmpeg, and Whisper (pip install -U openai-whisper). The first run downloads the model.
"""
import argparse
import json
import os
import sys

# The same kind of prompt the project used. Whisper copies the style of its prompt, so a prompt full of
# fillers and restarts makes it write them down instead of smoothing them away.
DISFLUENT = "Umm, so, uh, I- I was like, the the, you know, um, it- it went, like, uh, okay so"


def fmt(t):
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:05.2f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", help="video or audio file")
    ap.add_argument("-o", "--out", help="output .json path (default work/<name>.words.json)")
    ap.add_argument("--model", default="turbo", help="whisper model: tiny, base, small, medium, turbo, large (default turbo)")
    ap.add_argument("--language", default=None, help="e.g. en. Default: detect")
    ap.add_argument("--clean", action="store_true", help="don't push Whisper to keep ums and restarts")
    ap.add_argument("--prompt", default=None, help="your own prompt (names, slang, product names it should spell right)")
    a = ap.parse_args()

    try:
        import whisper
    except ImportError:
        sys.exit("Whisper isn't installed. Install it with: pip install -U openai-whisper  (it also needs ffmpeg)")

    out = a.out or os.path.join("work", os.path.splitext(os.path.basename(a.media))[0] + ".words.json")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)

    prompt = a.prompt if a.prompt is not None else (None if a.clean else DISFLUENT)
    model = whisper.load_model(a.model)
    r = model.transcribe(a.media, word_timestamps=True, initial_prompt=prompt, language=a.language,
                         condition_on_previous_text=False, fp16=False, verbose=False)

    words, segments = [], []
    for s in r["segments"]:
        segments.append({"start": round(s["start"], 3), "end": round(s["end"], 3), "text": s["text"].strip()})
        for w in s.get("words", []):
            words.append({"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3),
                          "prob": round(w.get("probability", 0.0), 3)})

    data = {"source": os.path.abspath(a.media), "model": a.model, "language": r.get("language"),
            "words": words, "segments": segments}
    with open(out, "w") as f:
        json.dump(data, f, indent=1)
    # the readable version: one line per sentence, or a new line after a pause of a second or more
    lines, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        gap = words[i + 1]["start"] - w["end"] if i + 1 < len(words) else 99
        if w["word"].endswith((".", "?", "!")) or gap >= 1.0:
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    txt = os.path.splitext(out)[0] + ".txt"
    with open(txt, "w") as f:
        for ln in lines:
            f.write(f"{fmt(ln[0]['start'])}-{fmt(ln[-1]['end'])}  {' '.join(w['word'] for w in ln)}\n")
    print(f"{len(words)} words, {len(lines)} lines -> {out} and {txt}")


if __name__ == "__main__":
    main()
