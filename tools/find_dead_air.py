"""Turn a word-by-word transcript into a first cut list: drop dead air, retakes and stumbles, keep the rest.

This is the "clean the dead air or me repeating stuff" pass. It reads the JSON from tools/transcribe.py and writes
a cut list that tools/cut.py can render. Every cut lands in a gap between words, never inside one.

    python tools/find_dead_air.py work/IMG_0001.words.json
    python tools/find_dead_air.py work/IMG_0001.words.json --audio footage/IMG_0001.MOV    # snap cuts to real silence
    python tools/find_dead_air.py work/IMG_0001.words.json --max-pause 0.8 --keep-retakes

What it removes, and how it decides:
  pause    any gap between words longer than --max-pause seconds (default 0.5)
  retake   a phrase of 3+ words that gets started again after a pause within 15 s. The earlier try is cut and the
           last one is kept, since the last take is usually the good one
  stumble  a word said twice in a row ("the the"), and cut-off words Whisper writes with a dash ("I-")
  filler   um, uh, erm, hmm (--keep-fillers keeps them)

With --audio, each cut point is moved to where the sound actually stops and starts. Whisper's word times can be
off by a tenth of a second or more, and cutting on them alone clips the ends of words.

Writes work/<name>.cuts.json ({"source", "keep": [{start, end, text}], "removed": [{start, end, why, text}]})
and prints what it removed, with times, so a person can check it. It only suggests; read the list.
Needs: Python 3. ffmpeg only for --audio.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from array import array

PAD_IN = 0.08    # kept before the first sound of a word
PAD_OUT = 0.20   # kept after the last sound of a word. Less than this and lines sounded like hard cuts
FILLERS = {"um", "uh", "umm", "uhh", "uhm", "erm", "er", "hmm", "mm", "ah"}
SMALL = {"the", "a", "an", "and", "to", "of", "i", "it", "is", "in", "so", "that", "you", "like", "on", "my", "we"}


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def fmt(t):
    m, s = divmod(max(t, 0), 60)
    return f"{int(m)}:{s:05.2f}"


def levels(media, sr=16000, hop=0.01):
    """Loudness in dB for every 10 ms of the file's audio."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", media, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = array("h")
    a.frombytes(raw[: len(raw) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    h = int(sr * hop)
    out = []
    for i in range(0, len(a) - h + 1, h):
        seg = a[i:i + h]
        ms = sum(x * x for x in seg) / h
        out.append(10 * math.log10(ms / 32768.0 ** 2 + 1e-12))
    return out


class Snapper:
    """Moves cut points to where the voice really starts and stops."""

    def __init__(self, db, hop=0.01):
        self.db, self.hop = db, hop
        s = sorted(db)
        floor = s[int(len(s) * 0.10)] if s else -90
        self.thr = max(floor + 9, -50)     # "speech" = clearly above the quietest tenth of the clip

    def loud(self, t):
        i = int(t / self.hop)
        return 0 <= i < len(self.db) and self.db[i] > self.thr

    def end(self, t, limit):
        """last moment of sound for a word Whisper says ends at t; never past limit"""
        x = t
        if self.loud(x):
            while x + self.hop < limit and self.loud(x + self.hop) and x - t < 0.4:
                x += self.hop
        else:
            y = x
            while y > t - 0.3 and not self.loud(y):
                y -= self.hop
            x = y if self.loud(y) else t
        return min(x + self.hop, limit)

    def start(self, t, limit):
        """first moment of sound for a word Whisper says starts at t; never before limit"""
        x = t
        if self.loud(x):
            while x - self.hop > limit and self.loud(x - self.hop) and t - x < 0.4:
                x -= self.hop
        else:
            y = x
            while y < t + 0.3 and not self.loud(y):
                y += self.hop
            x = y if self.loud(y) else t
        return max(x, limit)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", help="JSON from tools/transcribe.py")
    ap.add_argument("-o", "--out", help="cut list path (default work/<name>.cuts.json)")
    ap.add_argument("--audio", help="the media file, to snap cuts to real silence (recommended)")
    ap.add_argument("--max-pause", type=float, default=0.5, help="cut pauses longer than this, in seconds")
    ap.add_argument("--keep-retakes", action="store_true")
    ap.add_argument("--keep-fillers", action="store_true")
    a = ap.parse_args()

    data = json.load(open(a.words))
    W = [dict(w, n=norm(w["word"])) for w in data["words"]]
    if not W:
        sys.exit("The transcript has no words.")
    drop = {}   # word index -> reason

    # retakes: the same 3+ word phrase started again, after a pause or a sentence end, within 15 s
    if not a.keep_retakes:
        k = 3
        for j in range(1, len(W) - k + 1):
            restart = (W[j]["start"] - W[j - 1]["end"] >= 0.25) or W[j - 1]["word"].endswith((".", "?", "!", ","))
            if not restart:
                continue
            gram = [w["n"] for w in W[j:j + k]]
            if all(g in SMALL for g in gram):
                continue
            for i in range(j - 1, -1, -1):
                if W[j]["start"] - W[i]["start"] > 15:
                    break
                if [w["n"] for w in W[i:i + k]] == gram:
                    for x in range(i, j):
                        drop.setdefault(x, "retake")
                    break

    for i, w in enumerate(W):
        if i in drop:
            continue
        if w["word"].rstrip(",.").endswith("-"):
            drop[i] = "stumble"
        elif i + 1 < len(W) and w["n"] and w["n"] == W[i + 1]["n"] and W[i + 1]["start"] - w["end"] < 1.0:
            drop[i] = "stumble"
        elif not a.keep_fillers and w["n"] in FILLERS:
            drop[i] = "filler"

    snap = None
    if a.audio:
        snap = Snapper(levels(a.audio))

    # runs of kept words, split wherever the pause between two kept words is too long
    runs, cur = [], []
    for i, w in enumerate(W):
        if i in drop:
            if cur:
                runs.append(cur)
                cur = []
            continue
        if cur and w["start"] - W[cur[-1]]["end"] > a.max_pause:
            runs.append(cur)
            cur = []
        cur.append(i)
    if cur:
        runs.append(cur)

    keep = []
    for r in runs:
        first, last = W[r[0]], W[r[-1]]
        prev_end = W[r[0] - 1]["end"] if r[0] > 0 else 0.0
        next_start = W[r[-1] + 1]["start"] if r[-1] + 1 < len(W) else last["end"] + 2.0
        s, e = first["start"], last["end"]
        if snap:
            s = snap.start(s, prev_end + 0.02)
            e = snap.end(e, next_start - 0.02)
        s = max(s - PAD_IN, (prev_end + s) / 2 if r[0] > 0 else 0.0)   # never reach into the word before
        e = min(e + PAD_OUT, (e + next_start) / 2)                       # or the word after
        keep.append({"start": round(s, 3), "end": round(e, 3), "text": " ".join(W[i]["word"] for i in r)})

    # merge spans that touch, so tools/cut.py makes as few cuts as possible
    merged = []
    for k_ in keep:
        if merged and k_["start"] - merged[-1]["end"] < 0.05:
            merged[-1]["end"] = k_["end"]
            merged[-1]["text"] += " " + k_["text"]
        else:
            merged.append(k_)

    removed, t = [], 0.0
    for k_ in merged + [{"start": None}]:
        s = k_["start"] if k_["start"] is not None else W[-1]["end"] + PAD_OUT
        if s - t > 0.05:
            inside = [i for i, w in enumerate(W) if w["start"] >= t - 0.01 and w["end"] <= s + 0.01]
            why = sorted({drop.get(i, "pause") for i in inside}) or ["pause"]
            removed.append({"start": round(t, 3), "end": round(s, 3), "why": "+".join(why),
                            "text": " ".join(W[i]["word"] for i in inside)})
        if k_["start"] is not None:
            t = k_["end"]

    out = a.out or os.path.join("work", re.sub(r"\.words$", "", os.path.splitext(os.path.basename(a.words))[0]) + ".cuts.json")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump({"source": data.get("source"), "keep": merged, "removed": removed,
               "settings": {"max_pause": a.max_pause, "pad_in": PAD_IN, "pad_out": PAD_OUT, "snapped_to_audio": bool(snap)}},
              open(out, "w"), indent=1)

    total = W[-1]["end"]
    kept = sum(k_["end"] - k_["start"] for k_ in merged)
    for r_ in removed:
        if r_["why"] != "pause" or r_["end"] - r_["start"] >= 2:
            print(f"  cut {fmt(r_['start'])}-{fmt(r_['end'])}  {r_['why']:<14} {r_['text'][:80]}")
    n_pause = sum(1 for r_ in removed if r_["why"] == "pause")
    print(f"{len(removed)} cuts ({n_pause} pauses). Kept {kept:.1f} s of {total:.1f} s in {len(merged)} pieces -> {out}")


if __name__ == "__main__":
    main()
