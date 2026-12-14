# Blender without the window

Building 3D shots entirely from Python scripts, lining them up with real phone footage, and compositing real people into rendered worlds. This is how the arena and space shots in this project were made. Every script below was run while writing this page.

Related: [lidar-scans.md](lidar-scans.md) (real dimensions), [pose.md](pose.md) (a body that moves like the person), [chunked-rendering.md](chunked-rendering.md) (long renders), [color-pipelines.md](color-pipelines.md) (matching render to footage).

## Running Blender from a script

```sh
blender -b -P scene.py -- --frames 0-599 --res 1920x1080 --samples 24 --out work/frames
```

- `-b` runs without the window; `-P` runs the script; everything after `--` is the script's own arguments (`sys.argv[sys.argv.index("--") + 1:]`).
- Start every script with `bpy.ops.wm.read_factory_settings(use_empty=True)` so the user's own Blender settings and startup scene can't leak in. Add-ons that need installing (the project used MPFB for MakeHuman fans) ran from a Blender config folder inside the project (`BLENDER_USER_RESOURCES=...`), never the user's own.
- Keep the scene, the camera path and the timing in separate files (a JSON plan the scene script reads), so "slower" or "start later" changes one number.
- Blender's API changes between versions. Scripts here ran on Blender 5; `Material.use_nodes` already prints a deprecation warning.

## Matching the real camera

A 3D world lines up with footage only if Blender's camera has the same position, direction and field of view as the phone.

**Solve it from the footage.** Pick points you can see in the frame and know in 3D (court corners, lane lines from a LiDAR scan), and let OpenCV find the camera (`cv2.calibrateCamera` or `solvePnP`; code in [lidar-scans.md](lidar-scans.md)). The project's solve for the tripod shot: focal length 1765.4 px at 1920 px wide (57.1° horizontal field of view), camera 1.89 m above the ground, median error under 1 px after refining against the painted lines.

**Put it into Blender.** OpenCV's camera looks along +Z with +Y pointing down the image; Blender's looks along -Z with +Y up. Flip Y and Z:

```python
# Put Blender's camera exactly where an OpenCV solve says the real camera was, and check it lines up.
#   blender -b -P solved_camera.py -- camera.json out.png
# camera.json: {"W", "H", "f_px", "rvec", "tvec"} (OpenCV: x_img = K [R|t] X_world, world in meters, Z up)
import bpy, sys, json, math
import numpy as np
from mathutils import Matrix

cam_json, out = sys.argv[sys.argv.index("--") + 1:][:2]
c = json.load(open(cam_json))
W, H, f = c["W"], c["H"], c["f_px"]

def rodrigues(r):
    r = np.asarray(r, float); th = np.linalg.norm(r)
    if th < 1e-12: return np.eye(3)
    k = r / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K

R = rodrigues(c["rvec"]); t = np.asarray(c["tvec"], float)
C = -R.T @ t                                         # camera position in the world
# OpenCV camera looks down +Z with Y down; Blender's looks down -Z with Y up: flip Y and Z
R_bl = R.T @ np.diag([1, -1, -1])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = W // 4, H // 4      # small test render, same aspect
sc.render.engine = "BLENDER_EEVEE"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36.0
cam.data.lens = f * 36.0 / W                         # focal length in pixels -> millimeters on a 36 mm sensor
cam.matrix_world = Matrix([[*R_bl[0], C[0]], [*R_bl[1], C[1]], [*R_bl[2], C[2]], [0, 0, 0, 1]])
print(f"lens {cam.data.lens:.2f} mm, horizontal field of view {math.degrees(2 * math.atan(W / 2 / f)):.1f} deg, camera at {np.round(C, 2)}")

# markers: small glowing spheres at known world points (here: points on the ground plane)
pts = [(0, 0, 0), (-5.7, 0, 0), (0, 1.9, 0), (0, -1.9, 0), (-5.7, 1.9, 0)]
mat = bpy.data.materials.new("glow"); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = 5.0
o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], o.inputs[0])
for p in pts:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=p)
    bpy.context.object.data.materials.append(mat)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)

# where OpenCV says each point should land (same scale as the render)
s = (W // 4) / W
for p in pts:
    x = R @ np.array(p) + t
    print(f"expect {p} at px ({f * x[0] / x[2] * s + W / 2 * s:.1f}, {f * x[1] / x[2] * s + H / 2 * s:.1f})")
```

Run on the project's solve, five glowing markers placed on court points rendered within 0.6 px of where OpenCV projected them. Do this check every time: a camera that's slightly off makes a world that slides under the person.

**From the phone's specs instead.** Without points to solve from, the field of view comes from the focal length: `f_px = (W / 2) / tan(hfov / 2)`, and Blender's `lens = f_px × sensor_width / W` with `sensor_fit = HORIZONTAL`. Phone specs quote a "35 mm equivalent" focal length for photos (the main iPhone camera is about 24–26 mm), but video uses a crop of the sensor and stabilization crops more, so the real video field of view is narrower than the spec suggests. The solve above found 33.1 mm on a 36 mm sensor. Measure; don't trust the spec sheet.

## Real person in a rendered world

The rule in this project: the person stays their own pixels. The world changes around them.

**1. A clean plate** (the place with nobody in it), from a tripod shot where people move around:

```python
# A clean plate: the empty scene, from a locked-off (tripod) shot where people move around.
#   python clean_plate.py clip.mp4 plate.png [n_frames]
import subprocess, sys, json, numpy as np, cv2
src, out = sys.argv[1:3]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 31
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=width,height:format=duration", "-of", "json", src], capture_output=True, text=True).stdout)
W, H = info["streams"][0]["width"], info["streams"][0]["height"]; dur = float(info["format"]["duration"])
frames = []
for t in np.linspace(0, dur, n + 2)[1:-1]:                 # spread over the whole clip
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    if len(raw) == W * H * 3: frames.append(np.frombuffer(raw, np.uint8).reshape(H, W, 3))
plate = np.median(np.stack(frames), axis=0).astype(np.uint8)  # anything that moves gets voted out
cv2.imwrite(out, plate)
spread = np.std(np.stack(frames).astype(np.float32), axis=0).mean(-1)
print(f"{len(frames)} frames; pixels that never settled (std > 20): {(spread > 20).mean() * 100:.1f}%")
```

The project used the median of 31 frames at 4K, with the hoop and light pole painted out where 3D versions replaced them. A median only works where the person moves away at some point; a spot they never leave stays them.

**2. A matte** (the person's outline), per frame:

```python
# Cut a person out of a real frame and lay them over a rendered world.
#   python matte_comp.py frame.png world.png out.png [model]
import sys, numpy as np, cv2
from ultralytics import YOLO

frame, world, out = sys.argv[1:4]
img = cv2.imread(frame); H, W = img.shape[:2]
bg = cv2.resize(cv2.imread(world), (W, H))
r = YOLO(sys.argv[4] if len(sys.argv) > 4 else "yolo11n-seg.pt")(img, classes=[0], verbose=False)[0]   # class 0 = person
if r.masks is None: sys.exit("no person found")
m = (r.masks.data.cpu().numpy().max(0) > 0.5).astype(np.uint8) * 255
m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)              # masks come out at the model's size
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))   # fill pinholes
a = cv2.GaussianBlur(m, (0, 0), 1.5).astype(np.float32) / 255           # a soft edge, 1-2 px
a = a[..., None]
# mix in linear light, not in the encoded values, or edges get dark halos
lin = lambda x: (x.astype(np.float32) / 255) ** 2.2
comp = (lin(img) * a + lin(bg) * (1 - a)) ** (1 / 2.2)
cv2.imwrite(out, np.clip(comp * 255, 0, 255).astype(np.uint8))
print(f"person covers {a.mean() * 100:.1f}% of the frame -> {out}")
```

This is the quick version. The project's version for 4K: YOLO segmentation (`yolo11x-seg`) on a 1920 px frame, the ball added while it was in the person's hands, then refined at 4K with an edge-aware guided filter so the edge followed hair and hoodie, and the edge color "unmixed" from the background (closed-form matting, `pymatting`) so no court-colored fringe showed once they stood in the arena.

Compositing in linear light (decode the 2.2 gamma, mix, re-encode) avoids dark halos at soft edges.

**3. Light.** A person lit by the sun looks wrong under arena lights. The project took the sun off: each frame's color divided by the broad light falling on the person (their brightness blurred within their outline, at a 46 px scale at 4K: the scale of the light, not of cloth folds), then relit warmer and dimmer once the arena had formed around them.

**4. The world on the real surfaces.** For the arena growing out from the hoop, the real frame was projected through the solved camera onto simple stand-in geometry (ground, walls, fence, pole, backboard). Blender rendered both the arena and the stand-ins with a **Position pass** (the 3D point behind every pixel). The composite then decided per pixel which world it was in: arena where a sphere growing from the base of the hoop at 6 m/s had reached that 3D point, real court elsewhere, with a thin warm line where the front crossed a surface.

**5. The same camera look.** Blender's linear render through Blender's own view transform (AgX), then the iPhone's grain added, so the render sits in the same camera as the footage.

## Cycles or Eevee

| | Eevee | Cycles |
|---|---|---|
| How | Real-time style rasterizer | Path tracer |
| Use for | Previews, stylized shots, space scenes, top-down scan views | The final look of anything meant to be "hyper-real" |
| Project settings | 32 samples for the space flight | 24 samples at 1080p for previews, 96 at 4K for the final arena |

Time it before promising anything: render frames 0, the middle and the last at final settings, time each, multiply by the frame count, and add half again for re-renders. Tell the person the number. A Cycles arena with thousands of seated people is very slow on a laptop.

**GPU from a script:**

```python
# Cycles on whatever GPU this machine has, from a headless script
import bpy
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):          # first one that has a device wins
    try:
        prefs.compute_device_type = kind
    except TypeError:
        continue
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type == kind]
    if gpus:
        for d in prefs.devices: d.use = d.type == kind
        bpy.context.scene.cycles.device = "GPU"
        print("Cycles on", kind, [d.name for d in gpus]); break
else:
    print("no GPU found: Cycles on CPU")
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 96                       # the project's 4K final; 24 for 1080p previews
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True         # keep the scene in memory between frames of one run
```

On the test machine it picked Metal on the Apple GPU. On NVIDIA it picks OptiX.

## Memory and cloud rendering

- **Long Blender runs died as memory built up.** The fix: a fresh Blender process every few frames (6 per process in the project), skipping frames already on disk, so a stopped render resumes where it stopped ([chunked-rendering.md](chunked-rendering.md)).
- **Cloud GPUs.** The arena was rendered on three rented RTX 4090 machines (RunPod) to make the deadline. Each machine took blocks of frames from the end of the shot backwards (the slow camera-move frames first), skipped any frame listed as done, checked each frame it rendered, and the finished frames were pulled back. Costs money per hour: give the person the estimate and ask first.
- **Different machines, different results.** A crowd file packed on one machine placed different fans in the seats than on another, so frames from different machines didn't match. A check comparing each frame with its neighbors caught it. Build anything random from a fixed seed, and make the assets on one machine.

## Before calling it done

- Every frame exists (count them) and nothing pops between frames.
- Nothing clips: people through people, shapes through the real person's body.
- The shot plays to its end with its sound, at full speed, inside the cut. See [chunked-rendering.md](chunked-rendering.md) for the frame checks.
