# LiDAR scans: real size for 3D worlds

A phone scan of the real place gives a 3D world true dimensions, and lets the tripod camera be solved against it. In this project a Polycam scan of the court is why the arena grew out of the real hoop at the right size.

Related: [../tools/polycam.md](../tools/polycam.md), [blender-headless.md](blender-headless.md).

## What you get

Polycam on an iPhone Pro exports a textured mesh as GLB (glTF binary). Units are meters. glTF is Y-up; Blender's importer converts to Z-up. The project's scan of a half court:

- 72,774 vertices, 10.98 × 22.00 × 4.40 m;
- the origin wasn't on the floor: the floor sat 1.89 m below it (the scan starts where the phone was);
- the floor was tilted 1.38° in the file.

So before measuring anything: find the floor, and either level the scan or measure relative to the fitted plane.

## Import, fit the floor, render a measurable top view

```python
# Import a phone LiDAR scan (GLB), check its size, fit the floor, and render a top-down view with a known
# pixels-per-meter scale, for measuring.   blender -b -P scan_topdown.py -- scan.glb out_prefix 100
import bpy, sys, json, math
import numpy as np

glb, pre, ppm = sys.argv[sys.argv.index("--") + 1:][:3]; ppm = float(ppm)       # pixels per meter in the render
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)                   # glTF is Y-up; the importer converts to Blender's Z-up
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in objs])
mn, mx = V.min(0), V.max(0)
print(f"{len(V)} vertices; size {mx[0] - mn[0]:.2f} x {mx[1] - mn[1]:.2f} x {mx[2] - mn[2]:.2f} m")

# floor: least-squares plane z = a x + b y + c on points near the median height, refit 5 times dropping outliers
sel = V[np.abs(V[:, 2] - np.median(V[:, 2])) < 0.3]
for _ in range(5):
    A = np.c_[sel[:, 0], sel[:, 1], np.ones(len(sel))]
    co, *_ = np.linalg.lstsq(A, sel[:, 2], rcond=None)
    sel = sel[np.abs(sel[:, 2] - A @ co) < 0.05]          # keep points within 5 cm of the plane
tilt = math.degrees(math.atan(math.hypot(co[0], co[1])))
print(f"floor: z = {co[0]:.5f} x + {co[1]:.5f} y + {co[2]:.4f}  ({len(sel)} points, tilted {tilt:.2f} deg)")

sc = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
c = (mn + mx) / 2; S = float(max(mx[0] - mn[0], mx[1] - mn[1]) * 1.02)
cam.data.type = "ORTHO"; cam.data.ortho_scale = S; cam.data.clip_end = 1000
cam.location = (c[0], c[1], mx[2] + 10)                   # straight down
res = int(S * ppm)
sc.render.engine = "BLENDER_EEVEE"; sc.render.resolution_x = sc.render.resolution_y = res
sc.view_settings.view_transform = "Standard"
for m in bpy.data.materials:                              # show the scan's photo texture flat, no lights needed
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    outn = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf and outn and bsdf.inputs["Base Color"].is_linked:
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket, em.inputs[0]); nt.links.new(em.outputs[0], outn.inputs[0])
sc.render.filepath = pre + ".png"
bpy.ops.render.render(write_still=True)
# pixel (u, v) -> world (x, y): x = cx + (u/res - 0.5) S, y = cy - (v/res - 0.5) S, z from the floor plane
json.dump({"cx": float(c[0]), "cy": float(c[1]), "S": S, "res": res, "plane": [float(x) for x in co]}, open(pre + ".json", "w"), indent=1)
print(f"{pre}.png: {res} px square, {ppm:g} px per meter")
```

- **Robust plane fit.** Start with points within 30 cm of the median height (mostly floor), fit, keep only points within 5 cm of the fit, refit, five times. Walls, the pole and benches fall away.
- **Orthographic camera, known scale.** An orthographic camera straight down has no perspective, so every pixel is the same size: at 100 px per meter, 1 px is 1 cm. The JSON maps any pixel back to world coordinates.
- **Emission instead of lighting.** The scan's photo texture is shown as it was captured; no lamps to place, no shading to confuse the lines.

## Measuring

Read the court lines off the top view: by eye on the image (an agent can look at it), or by thresholding the white paint and fitting lines (`cv2.inRange` on bright low-saturation pixels, then `cv2.HoughLinesP`). Convert pixel coordinates with the JSON:

```python
import json
M = json.load(open("top.json"))
def px_to_world(u, v):
    x = M["cx"] + (u / M["res"] - 0.5) * M["S"]
    y = M["cy"] - (v / M["res"] - 0.5) * M["S"]
    a, b, c = M["plane"]
    return x, y, a * x + b * y + c            # z on the fitted floor
```

The project's measurements (at 100 px per meter): lane 3.80 m wide, free-throw line 5.70 m out, circle radius 1.80 m, the far sideline corner 7.54 m from the lane center. A regulation lane is 4.90 m (FIBA) or 4.88 m (NBA). Building the arena from a rulebook would have put its lines more than a meter off the real paint. Measure the real place.

## Solving the tripod camera against the scan

Points you can see in the video frame and find on the scan (lane corners, line ends, the base of a pole) pin down where the camera was. The basic solve is in [../tools/polycam.md](../tools/polycam.md) (`cv2.calibrateCamera` with one unknown focal length). The project then refined it:

1. Five landmarks picked on a clean plate of the court (lane corners and the far baseline/sideline corner) gave pose and focal length by PnP.
2. That was refined against **every painted line**: draw the court's lines from the measured dimensions, project them through the camera, and minimize the distance from the projected lines to the paint detected in the frame (chamfer distance, `scipy.optimize.least_squares`). Many line pixels constrain the camera far better than five clicked points.
3. Result: focal length 1765.4 px at 1920 wide, camera 1.89 m above the floor, median error under 1 px.

Check it by drawing the projected court lines over the frame. If they sit on the paint everywhere, including the far corners, the solve is good.

## Using the scan in the shot

- **As measurement**, not as the picture. The scan's texture is blurry; what you see in the final shot is the real footage. The project projected the real tripod frame through the solved camera onto simple stand-in shapes built from the scan's measurements (ground, walls, fence, pole, backboard), so the real court could move with a 3D camera.
- **As a collision and shadow surface**: the 3D twin's shadow fell on the real court because the ground plane was known.
- **Hide it in the final render** (`hide_render = True`) unless you want its look.

## Gotchas

- Shiny or wet floors and glass scan badly; the floor fit will drop those points, but walls near them may be wrong.
- A scan doesn't know where north or "the baseline" is. Define your own world: the project set X along the court with 0 at the baseline under the hoop, Y along the baseline with 0 at the lane center, Z up. Write it down in the code; every later script depends on it.
- Screen recordings of the scanning app can catch notifications. The project skipped a stretch of the recording that had one.
