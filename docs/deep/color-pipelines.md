# Color pipelines

Getting phone HDR, graphics, screen recordings and 3D renders into one consistent color space, and keeping it that way through every render. This project worked in **SDR, BT.709, 60 fps** throughout and converted everything into that first.

## What iPhone HDR is

| Tag (`ffprobe ... color_transfer`) | Meaning | Where it comes from |
|---|---|---|
| `arib-std-b67` | HLG (Hybrid Log-Gamma), BT.2020 primaries | iPhone HDR video (Dolby Vision profile 8.4 is HLG underneath) |
| `smpte2084` | PQ (HDR10), BT.2020 | Some Android phones, cameras, HDR exports |
| `bt709` or empty | SDR | Most other video, screen recordings, renders |

HLG decoded as if it were SDR looks flat and gray with blown highlights. Tools that read frames (OpenCV, YOLO, pose models) read it that way too, and anything they write back (a blurred face) carries the wrong colors.

## Four ways to convert

**1. Apple's converter (macOS only).**

```sh
avconvert --preset Preset1920x1080 --multiPass --source in.MOV --output out_sdr.mov
```

The look Apple intends, the same as Photos. Its 4K preset only writes 30 fps, and 1080p came out at 59.94 rather than 60 on a test clip. Fine for 1080p working copies.

**2. A LUT learned from Apple's converter.** What this project used for every 4K 60 fps piece. Convert one clip with `avconvert` at 1080p, then fit a 3D table mapping HDR pixel values to Apple's SDR values on matched frames:

```python
# Learn an HDR->SDR look as a 3D LUT from matched frames of the HDR original and an SDR conversion of it.
#   python fit_lut.py hdr.MOV sdr_from_apple.mov out.cube [n_frames]
import subprocess, sys
import numpy as np
from scipy.ndimage import distance_transform_edt, uniform_filter, map_coordinates

hdr, sdr, out = sys.argv[1:4]
nfr = int(sys.argv[4]) if len(sys.argv) > 4 else 60
N, W, H = 33, 480, 270

def grab(src, t, matrix):
    vf = f"scale={W}:{H}:in_color_matrix={matrix}:in_range=tv:out_range=pc:flags=area,format=rgb48le"
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint16).reshape(H, W, 3).astype(np.float64) / 65535

dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", hdr],
                           capture_output=True, text=True).stdout)
times = np.linspace(0.1 * dur, 0.9 * dur, nfr)
acc, cnt, test = np.zeros((N, N, N, 3)), np.zeros((N, N, N)), []
for k, t in enumerate(times):
    a, b = grab(hdr, t, "bt2020"), grab(sdr, t, "bt709")
    if k % 6 == 5:                                   # every 6th frame is held out to test the result
        test.append((a, b)); continue
    idx = np.clip(np.rint(a * (N - 1)).astype(int), 0, N - 1).reshape(-1, 3)
    np.add.at(acc, (idx[:, 0], idx[:, 1], idx[:, 2]), b.reshape(-1, 3))
    np.add.at(cnt, (idx[:, 0], idx[:, 1], idx[:, 2]), 1)

have = cnt > 3                                       # a cell needs a few pixels before it's trusted
lut = np.zeros_like(acc); lut[have] = acc[have] / cnt[have][:, None]
_, ind = distance_transform_edt(~have, return_indices=True)       # colors never seen: copy the nearest seen cell
lut = lut[ind[0], ind[1], ind[2]]
lut = np.stack([uniform_filter(lut[..., c], 3) for c in range(3)], -1)   # gentle smoothing, no steps between cells

def apply(a):
    co = (a * (N - 1)).reshape(-1, 3).T
    return np.stack([map_coordinates(lut[..., c], co, order=1, mode="nearest") for c in range(3)], -1).reshape(a.shape)

if test:
    err = [np.abs(apply(a) - b).mean() * 255 for a, b in test]
    print(f"held-out frames: mean error {np.mean(err):.2f} of 255; cells seen {have.mean() * 100:.1f}%")
with open(out, "w") as f:
    f.write(f"LUT_3D_SIZE {N}\n")                    # .cube order: red changes fastest
    for b_ in range(N):
        for g_ in range(N):
            for r_ in range(N):
                f.write("%.6f %.6f %.6f\n" % tuple(lut[r_, g_, b_]))
print("wrote", out)
```

On a 1.5 s test clip with 12 frames, the held-out error was 1.75 of 255. The project's table (60 frames over a 12 minute clip) is `tools/luts/apple_hlg_to_sdr.cube`, and pieces made through it matched the finished edit within one or two code values.

Why the details:
- **Matched by time, not frame number.** `avconvert`'s output wasn't frame-for-frame the same count as the original (91 frames for 90), so grabbing by frame index would compare different moments.
- **480×270 with area scaling** averages away noise and slight misalignment; color mapping doesn't need detail.
- **Only 3.5% of the 33³ cells** get real data from one scene. The rest are filled from the nearest seen color, which is safe for footage like the training clip and a guess for anything else (neon, night, skin under colored light). Train on footage that looks like what you'll convert, or check a frame against `avconvert` first.
- **Held-out frames** are the honest error. Error on training frames always looks good.

Applying it (both `tools/hdr_to_sdr.sh` and `tools/cut.py --sdr` do this):

```
scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=rgb48le,
lut3d=tools/luts/apple_hlg_to_sdr.cube:interp=tetrahedral,
scale=out_color_matrix=bt709:out_range=tv,format=yuv420p10le,
setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv
```

**3. Tone mapping with zscale.** No training, works on HLG and PQ, but it's a generic curve, not Apple's look. Needs FFmpeg built with libzimg (`ffmpeg -filters | grep zscale`). The FFmpeg used for this project didn't have it, so this chain wasn't run here:

```
zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,
zscale=t=bt709:m=bt709:r=tv,format=yuv420p
```

`npl` (nominal peak luminance) controls brightness: around 100 for PQ, often higher (200 or so) for HLG to avoid a dark result. `hable` keeps highlight detail; `mobius` keeps more contrast; `desat=0` stops it from graying out bright colors. Compare a frame against Apple's conversion and adjust.

**4. libplacebo.** `libplacebo=tonemapping=bt.2390:colorspace=bt709:color_primaries=bt709:color_trc=bt709` on the GPU, if your FFmpeg has it (Vulkan). Highest quality of the generic options.

## Tags: the file has to say what it is

- Write the tags into the frames with `setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv`. On a test with the hardware HEVC encoder, the `-color_primaries/-color_trc/-colorspace` output flags alone left the file tagged as HLG.
- Check every output: `ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer,color_primaries,color_space -of compact out.mp4`.
- **RGB to YUV without a matrix uses BT.601.** PNG graphics and Blender renders turned into video default to it, and their colors shift slightly next to BT.709 footage. Use `scale=out_color_matrix=bt709` when converting RGB frames, and read files with the matrix they were written with.
- **Limited vs full range.** Video is normally "tv" (16–235). Phone screen recordings and some renders are full ("pc"). Getting this wrong crushes blacks or washes them out. `in_range` / `out_range` on `scale` make it explicit.

## Keeping it consistent

- **Pieces joined without re-encoding must be encoded identically.** A stream-copy join of pieces made with different color settings came out with a violet sky and a yellow ball: the decoder used the first piece's settings for all of them.
- **3D renders.** Blender renders linear light and applies a view transform (AgX by default in recent versions). The project composited Blender's linear passes in its own code, then applied Blender's AgX transform as a lookup table (`src/msg/agx_lut.npy`, built from Blender itself) so the arena matched a straight Blender render.
- **Grain.** A clean render next to phone footage looks pasted on. The arena got the iPhone's grain added so it sat "in the same camera".
- **Compare numbers, not impressions.** Mean absolute difference in code values on the same frame, measured in a script, settles "does this match?" faster than eyes on two monitors. The project used it to confirm pulls from different sources matched within 1–2 code values.

## Matching two different cameras

The LUT-fitting code above works for this too. Film the same scene on both cameras at the same time, line the clips up in time ([../problems/second-camera-or-mic.md](../problems/second-camera-or-mic.md)), and fit camera B's frames onto camera A's (both read as BT.709 if both are SDR). Crop to the area both cameras see, or the table learns from different parts of the scene.
