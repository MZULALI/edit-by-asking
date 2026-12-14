# Code-drawn layouts: Remotion and lighter options

Text, labels, split screens and cards drawn by code and timed to the words in the transcript. This project's layouts were built in Remotion. Everything here also works without it.

Related: [../tools/remotion.md](../tools/remotion.md), [chunked-rendering.md](chunked-rendering.md), [../problems/word-captions.md](../problems/word-captions.md).

## Timing comes from the transcript

Every timed element is a list of times in seconds, copied from Whisper's word times (on the cut, or mapped from source time through the cut list). A card that should be on screen before someone reads it gets its entrance scheduled to end before the first word's start time; if its sequence starts too late, the entrance is shortened (down to one frame) instead of building while they talk. Labels change on the word that names them.

Keep these times in data files (JSON) the layout code reads, so a re-cut regenerates them instead of someone editing numbers by hand.

## Option 1: Pillow frames into FFmpeg (no browser, no Node)

For a handful of cards, captions or labels, drawing each frame in Python and streaming it to FFmpeg as a transparent layer is simple and fast:

```python
# Code-drawn graphics without a browser: draw each frame with Pillow, stream it to FFmpeg as a transparent layer.
# A text card that is fully on screen before the first word, with each word sharpening as it's said.
#   python card_layer.py words.json START END "the exact text" out.mov [W H FPS]
import json, sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

words_json, t0, t1, text, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]
W, H, FPS = (int(x) for x in (sys.argv[6:9] if len(sys.argv) > 8 else (1920, 1080, 60)))
FONTS = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "C:/Windows/Fonts/arialbd.ttf"]
size = H // 18
font = next((ImageFont.truetype(f, size) for f in FONTS if os.path.exists(f)), None) or ImageFont.load_default(size)

# when each word of the card is said: the transcript's words inside [t0, t1], in order
said = [w for w in json.load(open(words_json))["words"] if t0 - 0.3 <= w["start"] <= t1]
tokens = text.split()
times = [said[i]["start"] if i < len(said) else t1 for i in range(len(tokens))]

# lay the words out once: wrap to 70% of the width
d = ImageDraw.Draw(Image.new("RGBA", (W, H)))
maxw, x, y, place = int(W * 0.7), 0, 0, []
space = d.textlength(" ", font=font)
for tok in tokens:
    w = d.textlength(tok, font=font)
    if x and x + w > maxw: x, y = 0, y + int(size * 1.3)
    place.append((x, y, tok)); x += w + space
box_w, box_h = maxw + 2 * size, y + int(size * 1.3) + size
bx, by = (W - box_w) // 2, int(H * 0.62)

def frame(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ease = min(1.0, max(0.0, (t - (t0 - 0.45)) / 0.4))       # the card finishes arriving 0.05 s before the first word
    ease = 1 - (1 - ease) ** 3                                 # ease out, no overshoot
    if ease <= 0: return img
    card = Image.new("RGBA", (box_w, box_h), (255, 255, 255, int(235 * ease)))
    nxt = next((i for i, ti in enumerate(times) if ti > t), len(times))
    for i, (x, y, tok) in enumerate(place):
        layer = Image.new("RGBA", card.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((size + x, size // 2 + y), tok, font=font, fill=(11, 27, 43, int(255 * ease)))
        ahead = 0 if i < nxt else i - nxt + 1                  # 0 = already said
        if ahead: layer = layer.filter(ImageFilter.GaussianBlur(min(1.5 + ahead * 1.5, 6)))
        card.alpha_composite(layer)
    img.alpha_composite(card, (bx, by + int((1 - ease) * 40)))
    return img

n = int(round((t1 + 0.5 - (t0 - 0.5)) * FPS))
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                       "-i", "-", "-c:v", "qtrle", out], stdin=subprocess.PIPE)        # QuickTime Animation keeps alpha
for k in range(n):
    ff.stdin.write(frame(t0 - 0.5 + k / FPS).tobytes())
ff.stdin.close(); ff.wait()
print(f"{out}: {n} frames, starts at {t0 - 0.5:.2f} s of the source")
```

Overlay it at the right time:

```sh
ffmpeg -i cut.mp4 -itsoffset 12.94 -i card.mov -filter_complex "[0:v][1:v]overlay=eof_action=pass,format=yuv420p" -c:a copy out.mp4
```

- `qtrle` (QuickTime Animation) keeps the alpha channel and is lossless; ProRes 4444 (`-c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le`) is smaller at 4K.
- `-itsoffset` shifts the layer to where it belongs in the cut; `eof_action=pass` shows the video underneath after the layer ends.
- 73 frames of a 640×360 card took under a second. Blur is the slow part; at 4K, blur a cached image of each word once instead of every frame.

## Option 2: Remotion (React, rendered in a headless browser)

Worth it when there are many layouts that share a design system: colors, type, motion rules, components reused across a long video. Each frame is a web page at a point in time; Chromium screenshots it and FFmpeg encodes the result.

What the project learned about its cost:

- **Concurrency is memory.** Each concurrent frame is a browser tab holding the page and its media. The default was 6; long 4K renders ran at 3, with JPEG frames instead of PNG (faster to capture, smaller in memory) and x264 `medium`.
- **Chunks.** The vertical cut's renderer bundled once, then rendered the picture in chunks of at most 600 frames, one chunk at a time, skipping any chunk already complete on disk. The sound rendered once for the whole cut (no seams at chunk joins), then chunks were joined by stream copy and the sound muxed in. See [chunked-rendering.md](chunked-rendering.md).
- **Bundling copies the public folder.** `npx remotion bundle --out-dir` copied every file in it; with raw 4K footage inside, that was tens of GB. Bundle once in code with the media folder linked, and reuse the bundle for every render.
- **Clear the cache** (`node_modules/.cache/webpack`) before a fresh full run, or old code can render.
- **GPU in headless Chrome.** Shader backgrounds needed `chromiumOptions: {gl: 'angle'}` (set in both the config and the render script) or they rendered black or slowly.
- **One color space.** Everything at SDR BT.709, 60 fps, like the footage; renders tagged BT.709. Raw phone HDR clips converted first ([color-pipelines.md](color-pipelines.md)).
- **Time it.** Render 300 frames at final size, time it, multiply. Hours for a long 4K video is normal.

The project's render script, in outline (not run while writing this page; check option names against your Remotion version):

```js
const fs = require('node:fs');
const {bundle} = require('@remotion/bundler');
const {selectComposition, renderMedia} = require('@remotion/renderer');
const serveUrl = await bundle({entryPoint: 'src/index.ts', publicDir: 'assets', symlinkPublicDir: true});   // once, media linked not copied
const composition = await selectComposition({serveUrl, id: 'Main', chromiumOptions: {gl: 'angle'}});
for (let a = 0; a < composition.durationInFrames; a += 600) {
  const b = Math.min(a + 599, composition.durationInFrames - 1);
  const out = `work/chunks/${String(a).padStart(6, '0')}.mp4`;
  if (fs.existsSync(out)) continue;                                  // finished earlier: skip
  await renderMedia({composition, serveUrl, codec: 'h264', frameRange: [a, b], concurrency: 3,
                     imageFormat: 'jpeg', chromiumOptions: {gl: 'angle'}, muted: true,
                     outputLocation: out + '.part.mp4'});
  fs.renameSync(out + '.part.mp4', out);                             // only complete chunks get the real name
}
```

## Option 3: other renderers

| | Good for | Cost |
|---|---|---|
| FFmpeg `drawtext` / `subtitles` (libass) | Plain captions and labels | Needs FFmpeg built with freetype/libass; check `ffmpeg -filters` |
| Blender (text objects, compositor) | Text in 3D space, text that has to sit in a 3D scene | Slow; heavy setup |
| Motion Canvas, Revideo | Code animation in TypeScript, similar to Remotion | Same browser-render costs |
| HTML + Playwright screenshots | One-off designed cards | You write the frame loop |

## Design rules that came from feedback on this video

These were one person's notes; they're here as examples of what viewers notice.

- Text appears before it's read, not while.
- Words not yet said are blurred, the next few less so, each sharpening as it's spoken. It pulls the eye along.
- No springy overshoot; ease in, ease out.
- Text stays up long enough to read: about (words ÷ 3.5) + 0.5 seconds.
- On a phone screen, bigger: the vertical cut used 58 px prompt text and 75 px labels at 1080 wide, nothing in the bottom 20% or the right-edge button column.
- Nothing overlaps: two cards colliding was flagged as sloppy more than once.
