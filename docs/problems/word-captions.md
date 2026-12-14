# Burned-in captions with the spoken word highlighted

**The problem.** Many people start a video with the sound off, especially on a phone. Captions burned into the picture, with the word being said highlighted, keep them watching. Auto-captions from the platform can't be styled or placed, and they get names wrong.

## Start from a transcript of the final cut

Transcribe the render, not the raw footage (`tools/transcribe.py renders/vN.mp4`). Times then match the video directly, after every cut and speed change. Then **fix the words**: Whisper hears names and product words wrong. On this project's test clip it wrote "chat GBT", "codecs" for Codex and "collod" for Claude. Correct the text in the JSON and keep the times. Swear words that were beeped should be captioned the same way they sound.

## Group words into lines

Captions read best as short phrases that break where the speaker breaks:

- a new line at a sentence end, or a pause longer than 0.45 s;
- at most 22 characters per line on a vertical screen (38 on a wide one);
- at most 2.5 s per line;
- each line stays up until the next one starts (no flicker in short gaps), but not more than 0.7 s past its last word.

## Two ways to render

```python
# Burned-in captions with the current word highlighted, from a transcript of the FINAL cut.
#   python captions.py words.json out.ass  [W H]        -> an ASS subtitle file (burn with FFmpeg's subtitles filter)
#   python captions.py words.json out.mov  [W H FPS]    -> a transparent caption layer drawn with Pillow (no libass needed)
import json, os, subprocess, sys

src, out = sys.argv[1], sys.argv[2]
W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (1080, 1920)
FPS = int(sys.argv[5]) if len(sys.argv) > 5 else 30
MAX_CHARS, MAX_DUR, BREAK_GAP = 22 if H > W else 38, 2.5, 0.45      # shorter lines on a vertical screen

words = [w for w in json.load(open(src))["words"] if w["word"].strip()]
# 1. group words into caption lines: break at sentence ends, pauses, length and duration
lines, cur = [], []
for i, w in enumerate(words):
    cur.append(w)
    text = " ".join(x["word"] for x in cur)
    nxt = words[i + 1] if i + 1 < len(words) else None
    if (nxt is None or w["word"].endswith((".", "?", "!")) or nxt["start"] - w["end"] > BREAK_GAP
            or len(text + " " + nxt["word"]) > MAX_CHARS or nxt["end"] - cur[0]["start"] > MAX_DUR):
        lines.append(cur); cur = []
# each line stays up until the next one starts (no flicker in short gaps), at most 0.7 s past its last word
for k, ln in enumerate(lines):
    end = ln[-1]["end"] + 0.7
    if k + 1 < len(lines): end = min(end, lines[k + 1][0]["start"])
    ln[-1]["hold"] = max(end, ln[-1]["end"])

def ts(t):
    h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"

if out.endswith(".ass"):
    size = int(H * (0.05 if H > W else 0.06))
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            # karaoke: SecondaryColour (white) until a word is said, then PrimaryColour (yellow). Colours are &HAABBGGRR
            f"Style: Cap,Arial,{size},&H0000D7FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,{size // 12},0,2,60,60,{int(H * 0.28) if H > W else int(H * 0.08)},1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ev = []
    for ln in lines:
        parts, t = [], ln[0]["start"]
        for w in ln:
            cs = max(1, round((w["end"] - t) * 100)); t = w["end"]            # \k is in centiseconds
            parts.append(f"{{\\k{cs}}}{w['word']} ")
        ev.append(f"Dialogue: 0,{ts(ln[0]['start'])},{ts(ln[-1]['hold'])},Cap,,0,0,0,,{''.join(parts).strip()}")
    open(out, "w").write(head + "\n".join(ev) + "\n")
    print(f"{len(lines)} lines -> {out}.  Burn in: ffmpeg -i cut.mp4 -vf \"subtitles={out}\" -c:a copy captioned.mp4")
    sys.exit()

from PIL import Image, ImageDraw, ImageFont
FONTS = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
size = int(H * (0.05 if H > W else 0.06))
font = next((ImageFont.truetype(f, size) for f in FONTS if os.path.exists(f)), None) or ImageFont.load_default(size)
y = int(H * 0.68) if H > W else int(H * 0.85)                            # above the bottom 20% that apps cover
dur = lines[-1][-1]["hold"] + 0.5; n = int(dur * FPS)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                       "-i", "-", "-c:v", "qtrle", out], stdin=subprocess.PIPE)
for k in range(n):
    t = k / FPS; img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ln = next((l for l in lines if l[0]["start"] <= t < l[-1]["hold"]), None)
    if ln:
        d = ImageDraw.Draw(img)
        toks = [w["word"] for w in ln]; widths = [d.textlength(x + " ", font=font) for x in toks]
        x = (W - sum(widths)) / 2
        for w, tw in zip(ln, widths):
            col = (255, 215, 0, 255) if w["start"] <= t < max(w["end"], w["start"] + 0.12) else (255, 255, 255, 255)
            d.text((x, y), w["word"], font=font, fill=col, stroke_width=max(2, size // 12), stroke_fill=(0, 0, 0, 255))
            x += tw
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
print(f"{len(lines)} lines, {n} frames -> {out}. Lay it over the cut: ffmpeg -i cut.mp4 -i {out} -filter_complex overlay -c:a copy captioned.mp4")
```

**ASS subtitles with karaoke timing** (`out.ass`). Each word gets a `\k` duration in centiseconds; libass draws words in the secondary color until their time, then the primary color. Burn in with `ffmpeg -i cut.mp4 -vf "subtitles=caps.ass" ...`. That filter only exists if FFmpeg was built with libass (`ffmpeg -filters | grep subtitles`). The FFmpeg used for this project didn't have it, so the ASS file was generated and checked but not burned in here.

**A transparent caption layer drawn with Pillow** (`out.mov`). Works with any FFmpeg. Tested on a 10 s cut at 540×960: 14 lines, 333 frames, laid over a vertical crop with `overlay`.

## Style choices that hold up on a phone

- Bold sans-serif, white with a thick black outline (about 1/12 of the font size) so it reads over any background. No box needed.
- The current word in one accent color. Don't animate size or bounce every word; it's tiring over a whole video.
- Font about 5% of the frame height on vertical video.
- Position: above the bottom 20% of a vertical frame (the app's own caption, buttons and progress bar cover it), and out of the right-edge button column. On 16:9, the lower part of the frame, but off faces.
- Never over the speaker's mouth or over other on-screen text. If a card or label is up, move the captions or drop them for those seconds.

## Checks

- Every caption line's text matches what's said (read the corrected transcript against the render once, start to end).
- No line on screen shorter than about 0.6 s (unreadable), none longer than 2.5 s.
- Captions inside the safe area on the target platform. Upload a private test and look at it on a phone.
