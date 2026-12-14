"""Render a cut: keep the listed spans of a video, join them, and optionally speed the result up.

    python tools/cut.py footage/IMG_0001.MOV work/IMG_0001.cuts.json renders/v1.mp4
    python tools/cut.py footage/IMG_0001.MOV work/IMG_0001.cuts.json renders/v1.mp4 --speed 1.1 --proxy
    python tools/cut.py footage/IMG_0001.MOV --keep "3.2-9.8, 14-31.5" renders/test.mp4
    python tools/cut.py footage/IMG_0001.MOV work/IMG_0001.cuts.json renders/v1.mp4 --sdr     # iPhone HDR footage

The cut list is the JSON from tools/find_dead_air.py (it uses the "keep" spans), or --keep "a-b, c-d" in seconds.
  --speed S     play faster (or slower), pitch kept, e.g. 1.1 for someone who talks slowly on camera.
                Judge it by ear; docs/deep/speech-cutting.md has a words-per-minute way to pick it
  --proxy       720p and a fast encode, for a quick look. Make the full-size one once the cut is right
  --sdr         iPhone HDR (HLG) to normal colours with tools/luts/apple_hlg_to_sdr.cube (see docs/tools/iphone-hdr.md)

How it stays in sync: every span is snapped to whole frames, and its sound is trimmed or padded to exactly that
length, so sound and picture can't drift apart over many cuts. Each span gets a 20 ms fade in and out of its
sound, so cuts don't click. The original file is only read.
Needs: ffmpeg and ffprobe.
"""
import argparse
import json
import os
import subprocess
import sys
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
LUT = os.path.join(HERE, "luts", "apple_hlg_to_sdr.cube")


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,r_frame_rate,width,height",
                        "-of", "json", path], capture_output=True, text=True, check=True)
    st = json.loads(r.stdout)["streams"]
    v = next((s for s in st if s["codec_type"] == "video"), None)
    has_audio = any(s["codec_type"] == "audio" for s in st)
    if v is None:
        sys.exit(f"No video stream in {path}")
    return Fraction(v["r_frame_rate"]), has_audio


def parse_keep(text):
    spans = []
    for part in text.split(","):
        a, b = part.strip().split("-")
        spans.append((float(a), float(b)))
    return spans


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("cuts", nargs="?", help="cut list JSON from find_dead_air.py")
    ap.add_argument("out")
    ap.add_argument("--keep", help='spans to keep instead of a cut list, e.g. "3.2-9.8, 14-31.5"')
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--proxy", action="store_true")
    ap.add_argument("--sdr", action="store_true", help="convert iPhone HDR (HLG) to SDR with the repo's LUT")
    ap.add_argument("--fade", type=float, default=0.02, help="sound fade at each cut, seconds")
    a = ap.parse_args()

    if a.keep:
        spans = parse_keep(a.keep)
    elif a.cuts:
        spans = [(k["start"], k["end"]) for k in json.load(open(a.cuts))["keep"]]
    else:
        sys.exit("Give a cut list JSON or --keep")
    fps, has_audio = probe(a.video)
    if not 0.5 <= a.speed <= 2.0:
        sys.exit("--speed must be between 0.5 and 2.0")

    cmd = ["ffmpeg", "-v", "error", "-stats", "-y"]
    graph, labels, total = [], [], 0.0
    for n, (s, e) in enumerate(spans):
        f0, f1 = round(s * fps), round(e * fps)          # whole frames
        if f1 <= f0:
            continue
        nf = f1 - f0
        s_, d = float(f0 / fps), float(nf / fps)
        total += d
        cmd += ["-ss", f"{s_:.6f}", "-t", f"{d + 0.2:.6f}", "-i", a.video]
        vchain = f"[{n}:v]trim=end_frame={nf},setpts=PTS-STARTPTS"
        if a.sdr:
            vchain += (f",scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le,"
                       f"lut3d='{LUT}':interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv,"
                       "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
        graph.append(vchain + f"[v{n}]")
        if has_audio:
            fo = min(a.fade, d / 2)
            graph.append(f"[{n}:a]atrim=0:{d:.6f},asetpts=PTS-STARTPTS,apad=whole_dur={d:.6f},atrim=0:{d:.6f},"
                         f"afade=t=in:d={fo:.4f},afade=t=out:st={d - fo:.6f}:d={fo:.4f}[a{n}]")
            labels.append(f"[v{n}][a{n}]")
        else:
            labels.append(f"[v{n}]")
    if not labels:
        sys.exit("Nothing to keep.")

    graph.append("".join(labels) + f"concat=n={len(labels)}:v=1:a={1 if has_audio else 0}" + ("[vc][ac]" if has_audio else "[vc]"))
    post_v = []
    if a.speed != 1.0:
        post_v.append(f"setpts=PTS/{a.speed}")
        post_v.append(f"fps={fps}")
    if a.proxy:
        post_v.append("scale=-2:720")
    post_v.append("format=yuv420p")
    graph.append("[vc]" + ",".join(post_v) + "[vo]")
    if has_audio:
        graph.append("[ac]" + (f"atempo={a.speed}" if a.speed != 1.0 else "anull") + "[ao]")

    enc = ["-c:v", "libx264", "-preset", "veryfast" if a.proxy else "medium", "-crf", "23" if a.proxy else "17"]
    if a.sdr:
        enc += ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    maps = ["-map", "[vo]"] + (["-map", "[ao]", "-c:a", "aac", "-b:a", "256k"] if has_audio else [])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cmd += ["-filter_complex", ";".join(graph)] + maps + enc + ["-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    print(f"{a.out}: {len(labels)} pieces, {total:.1f} s of footage -> {total / a.speed:.1f} s at {a.speed}x")


if __name__ == "__main__":
    main()
