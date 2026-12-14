"""Check a render for the problems that kept coming back in this project, before a person watches it.

    python tools/check_cut.py renders/v3.mp4
    python tools/check_cut.py renders/v3.mp4 --words work/v3.words.json     # also repeats and stumbles

  silence     stretches at or below -45 dB for 0.5 s or more (a dead spot sounds like a mistake)
  flash cuts  shots shorter than 0.4 s between two cuts (a few frames of something, then gone)
  loudness    integrated loudness and true peak of the whole file (YouTube: about -14 LUFS, peak at most -1 dBTP)
  repeats     with a transcript of THIS render: the same word or phrase said twice within 4 s ("get you there,
              to there"), and leftover ums. Transcribe the render with tools/transcribe.py first

Prints each finding with its time in the render. It can't tell you whether the edit is good; it finds the
mechanical mistakes so the person's time goes on the parts only they can judge.
Needs: Python 3, ffmpeg (with the scdet filter, ffmpeg 5 or newer).
"""
import argparse
import json
import re
import subprocess
import sys

SMALL = {"the", "a", "and", "that", "is", "i", "to", "of", "so", "it", "you", "like", "really", "very", "know", "just", "we"}
FILLERS = {"um", "uh", "umm", "uhh", "uhm", "erm", "hmm"}


def fmt(t):
    m, s = divmod(max(t, 0), 60)
    return f"{int(m)}:{s:05.2f}"


def ff(*args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True).stderr


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--words", help="transcript JSON of this render (tools/transcribe.py)")
    ap.add_argument("--silence-db", type=float, default=-45)
    ap.add_argument("--silence-len", type=float, default=0.5)
    ap.add_argument("--min-shot", type=float, default=0.4)
    a = ap.parse_args()
    problems = 0

    # silence
    r = ff("-i", a.video, "-vn", "-af", f"silencedetect=n={a.silence_db}dB:d={a.silence_len}", "-f", "null", "-")
    sil = [(float(e) - float(d), float(d)) for e, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", r)]
    tail = re.findall(r"silence_start: ([\d.]+)", r)
    if len(tail) > len(sil):
        sil.append((float(tail[-1]), -1))
    print(f"\nSilence (<= {a.silence_db} dB for {a.silence_len} s or more): {len(sil)}")
    for s, d in sil:
        print(f"  {fmt(s)}  {'to the end' if d < 0 else f'{d:.2f} s'}")
    problems += len(sil)

    # flash cuts
    r = ff("-i", a.video, "-an", "-vf", "scale=480:-2,scdet=threshold=12", "-f", "null", "-")
    cuts = [float(x) for x in re.findall(r"lavfi\.scd\.time: ([\d.]+)", r)]
    if not cuts and "scdet" in r and "No such filter" in r:
        print("\nFlash cuts: skipped (this ffmpeg has no scdet filter)")
    else:
        flash = [(x, y - x) for x, y in zip(cuts, cuts[1:]) if y - x < a.min_shot]
        print(f"\nFlash cuts (shots under {a.min_shot} s): {len(flash)}   [{len(cuts)} cuts found in total]")
        for t, d in flash:
            print(f"  {fmt(t)}  a {d:.2f} s shot ({round(d * 60)} frames at 60 fps)")
        problems += len(flash)

    # loudness
    r = ff("-i", a.video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-")
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    if I:
        i, p = float(I[-1]), float(P[-1]) if P else None
        ok = -15 <= i <= -13 and (p is None or p <= -0.9)
        print(f"\nLoudness: {i:.1f} LUFS, true peak {p:.1f} dBTP  {'(fine for YouTube)' if ok else '(YouTube wants about -14 and peak <= -1: tools/loudness.sh)'}")
        problems += 0 if ok else 1

    # repeats and stumbles from the transcript
    if a.words:
        W = [(w["start"], re.sub(r"[^a-z0-9']", "", w["word"].lower()), w["word"]) for w in json.load(open(a.words))["words"]]
        W = [w for w in W if w[1]]
        reps, seen = [], set()
        for i in range(len(W)):
            for k in (1, 2, 3):
                x = [w[1] for w in W[i:i + k]]
                for gap in range(2 if k == 1 else 6):
                    y = [w[1] for w in W[i + k + gap:i + 2 * k + gap]]
                    if len(y) == k and x == y and W[i + k + gap][0] - W[i][0] < 4 and not (k == 1 and x[0] in SMALL):
                        if not seen or W[i][0] - max(seen) > 1.5:     # one report per spot
                            seen.add(W[i][0])
                            reps.append((W[i][0], " ".join(w[2] for w in W[max(0, i - 3):i + 2 * k + gap + 3])))
        fill = [(w[0], w[2]) for w in W if w[1] in FILLERS]
        print(f"\nRepeats within 4 s: {len(reps)}   (some may be on purpose)")
        for t, ctx in reps:
            print(f"  {fmt(t)}  ...{ctx}...")
        print(f"\nUms and uhs left in: {len(fill)}")
        for t, w in fill:
            print(f"  {fmt(t)}  {w}")
        problems += len(reps) + len(fill)

    print(f"\n{problems} thing{'s' if problems != 1 else ''} to look at." if problems else "\nNothing found. Now watch it.")


if __name__ == "__main__":
    main()
