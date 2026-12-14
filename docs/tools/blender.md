# Blender

Deep dive: [blender-headless](../deep/blender-headless.md) (scripts, solved cameras, compositing real people); [chunked-rendering](../deep/chunked-rendering.md) (long renders).

A free 3D program. An agent can drive it entirely through Python scripts, without anyone opening the window.

## When it helps

When the ask is for something in its own world, or a world that forms around real footage: an arena, space, a 3D copy of a person, a model of a hoop. The scenes are code, so a change is an edit to a script and a re-render.

## Install

- **macOS:** `brew install --cask blender`, or download from [blender.org](https://www.blender.org/download/)
- **Windows:** `winget install BlenderFoundation.Blender`, or download from blender.org
- **Linux:** `sudo snap install blender --classic`, or download from blender.org

Agents run it without the window: `blender -b -P scene.py -- <args for the script>`.

## How it was used in my video

Every 3D shot:

- **The ball as the Sun.** "When I say the ball is like a sun, I want that in its own world and not an animation on top of my video." The real ball in my hands starts to glow, the shot pushes into it, and it becomes the Sun, with the Earth swinging around it and out to the whole galaxy, then settles back into the ball in my hands. One version used NASA's "Sounds of the Sun" recording as its hum.
- **Madison Square Garden.** "A hyper-realistic Madison Square Garden will form starting from the base of the hoop and radiate outward." The arena (floor, seats, suites, about 2,150 fans built from 28 MakeHuman people) grows out from the real hoop across the real court. I stay my own pixels the whole time. The court's real size came from a LiDAR scan ([polycam.md](polycam.md)), and the camera was solved from the court lines so the 3D world lines up with the tripod shot.
- **A 3D twin of me** that bends and shoots the way I do, driven by my skeleton from [Apple Vision](apple-vision.md).
- **The shot into space**, over the night side of the Earth and back down onto the real ball.

## Example

Every scene was a script Blender runs in the background, with its own arguments after `--`:

```sh
blender -b -P scene.py -- --frames 0-599 --res 1920x1080 --samples 24 --out work/frames
```

Tested scripts for a top-down view of a scan, a camera placed from a solve, GPU setup and compositing a real person over a render are in [../deep/blender-headless.md](../deep/blender-headless.md) and [../deep/lidar-scans.md](../deep/lidar-scans.md).

## Gotchas

- A first try with no direction was weak ("the magnum opus that rivals Pixar" with nothing else). Exact feedback fixed it.
- Renders are slow and long runs ran out of memory. Preview in Eevee, render the final in Cycles in chunks, check every frame. The arena used three rented cloud GPUs.
- Keep the real person as their own pixels; build the world around them.
- Credit what you use: Earth textures from Solar System Scope (CC BY 4.0) needed a credit line; Blender Studio's Human Base Meshes are CC0.

All of it in detail, with tested scripts: [../deep/blender-headless.md](../deep/blender-headless.md).

License: GPL (the program). What you make with it is yours.
