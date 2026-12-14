# Thumbnails from real frames

**The problem.** The video needs a thumbnail, the person isn't a designer, and a generated image of them looks fake and can mislead viewers. Their own footage almost always has a good frame in it; finding it in thousands of frames is the hard part.

## Find candidates

Score frames on things that make a thumbnail work, then let the person pick from a short list:

- **Sharp** (variance of the Laplacian on the face): motion blur ruins a thumbnail at any size.
- **A clear face, big in the frame.**
- **A lively moment:** loudness around the frame as a hint (a laugh, a shout, a cheer, a ball hitting the rim).
- **Spread out:** no two picks within 2 s of each other, or the list is twelve copies of one moment.

```python
# Find thumbnail candidates among the real frames: sharp, a clear face, and from a lively moment.
#   python thumb_candidates.py video.mp4 outdir [every_seconds] [top_n]
import os, subprocess, sys, numpy as np, cv2

src, out = sys.argv[1:3]
every = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
top = int(sys.argv[4]) if len(sys.argv) > 4 else 12
os.makedirs(out, exist_ok=True)
face_det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# sound: loudness per sample point, as a hint for lively moments (a laugh, a shout, a cheer)
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vn", "-ac", "1", "-ar", "8000", "-f", "f32le", "-"], capture_output=True).stdout
a = np.frombuffer(raw, np.float32)
def loud(t, w=0.5):
    s = a[int(max(0, t - w) * 8000):int((t + w) * 8000)]
    return 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9) if len(s) else -90

cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
cands = []
for k in range(0, n, max(1, int(every * fps))):
    cap.set(cv2.CAP_PROP_POS_FRAMES, k); ok, f = cap.read()
    if not ok: continue
    t = k / fps; g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    faces = face_det.detectMultiScale(g, 1.1, 5, minSize=(g.shape[0] // 10,) * 2)
    if len(faces):
        x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
        sharp = cv2.Laplacian(g[y:y + h, x:x + w], cv2.CV_64F).var()       # motion blur kills thumbnails
        size = w * h / (g.shape[0] * g.shape[1])
    else:
        sharp, size = cv2.Laplacian(g, cv2.CV_64F).var() * 0.3, 0.0
    cands.append(dict(t=round(t, 2), sharp=sharp, face=size, loud=loud(t), frame=f))
S = lambda key: np.array([c[key] for c in cands], float)
z = lambda x: (x - x.mean()) / (x.std() + 1e-9)
score = z(np.log1p(S("sharp"))) + 1.5 * z(S("face")) + 0.7 * z(S("loud"))
order = np.argsort(-score)
picked = []
for i in order:                                   # spread them out: no two picks within 2 s
    if all(abs(cands[i]["t"] - cands[j]["t"]) >= 2 for j in picked): picked.append(i)
    if len(picked) == top: break
tiles = []
for r, i in enumerate(picked):
    c = cands[i]; path = os.path.join(out, f"cand_{r:02d}_{c['t']:.2f}s.png"); cv2.imwrite(path, c["frame"])
    tile = cv2.resize(c["frame"], (320, int(320 * c["frame"].shape[0] / c["frame"].shape[1])))
    cv2.putText(tile, f"#{r} {c['t']:.1f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    tiles.append(tile)
while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(os.path.join(out, "sheet.jpg"), np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]))
print(f"{len(cands)} frames looked at; best {len(picked)} saved full size in {out}, overview in {out}/sheet.jpg")
```

Tested on a 20 s talking clip: 42 frames scored, the best 8 saved full size with an overview sheet. The face detector is OpenCV's built-in Haar cascade, which needs nothing extra installed; a YOLO pose model ([../deep/tracking.md](../deep/tracking.md)) also tells you whether eyes and nose are visible, which helps reject blinks and turned heads. Run it on the original footage, not the compressed render, so the saved frames are full quality.

Show the person the sheet. Which face looks like them is their call.

## Compose it

```python
# Compose a 1280x720 thumbnail from a real frame: crop around the subject, big short text, and a check at phone size.
#   python thumb_make.py frame.png "THREE WORDS MAX" out.png [focus_x 0..1]
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

src, text, out = sys.argv[1:4]; fx = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
im = Image.open(src).convert("RGB")
W, H = 1280, 720
s = max(W / im.width, H / im.height) * 1.15                           # fill the frame and push in a little
im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
x0 = int(min(max(fx * im.width - W * 0.35, 0), im.width - W))         # subject on the left third, text on the right
y0 = (im.height - H) // 2
im = im.crop((x0, y0, x0 + W, y0 + H))
im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.15)).enhance(1.08)   # a touch punchier, still real
FONTS = ["/System/Library/Fonts/Supplemental/Arial Black.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/ariblk.ttf"]
path = next((f for f in FONTS if os.path.exists(f)), None)
d = ImageDraw.Draw(im)
words = text.split(); lines = [" ".join(words[i:i + 2]) for i in range(0, len(words), 2)]
size = 140
while True:
    font = ImageFont.truetype(path, size) if path else ImageFont.load_default(size)
    if max(d.textlength(l, font=font) for l in lines) < W * 0.5 or size < 60: break
    size -= 6
y = (H - len(lines) * size * 1.05) / 2
for l in lines:
    d.text((W * 0.96 - d.textlength(l, font=font), y), l, font=font, fill="white", stroke_width=size // 10, stroke_fill="black")
    y += size * 1.05
im.save(out)
im.resize((168, 94), Image.LANCZOS).save(out[:-4] + "_small.png")    # how it looks in a phone's suggestion list
print(f"{out} and {out[:-4]}_small.png (text {size} px)")
```

- 1280×720 (YouTube's recommended size, 16:9), under 2 MB.
- Subject on one third, text on the other. Big text, at most about four words, thick outline. Text that repeats the title wastes the space; say something the title doesn't.
- A little more color and contrast than the video (15% and 8% here). More than that and skin turns orange.
- **Look at it small.** The script also writes a 168×94 version, about the size it shows in a phone's suggestions. If the face or the words can't be read there, they're too small.

## Keep it honest

Use a real frame, and show something that happens in the video. Viewers who click for a moment that isn't there leave, and the platform notices. A thumbnail of a 3D shot from the video is fine; it's in the video.
