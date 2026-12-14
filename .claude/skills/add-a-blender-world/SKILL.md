---
name: add-a-blender-world
description: Build a 3D world in Blender for a moment in someone's video, either a shot in its own world that the video cuts to, or a world that forms around their real footage. Use when they ask for something "in its own world", something hyper-real, or an effect that animations on top of the video can't do.
---

# Add a Blender world

In the original video this was the top of the escalation: the ball turning into the Sun in its own world, and Madison Square Garden forming around the real court. It's also where vague asks went worst and exact feedback helped most. Read [docs/deep/blender-headless.md](../../../docs/deep/blender-headless.md) first; it has tested scripts for every step below, and [lidar-scans.md](../../../docs/deep/lidar-scans.md), [pose.md](../../../docs/deep/pose.md) and [chunked-rendering.md](../../../docs/deep/chunked-rendering.md) cover the rest.

## 1. Pin down the moment

Find it in the transcript and the frames: the words they say and the exact seconds. "When I say the ball is like a sun" is a time in the video. Grab a few frames of it.

## 2. Say the idea back in one or two sentences

Before building anything: "From 'the yellow in the sky', the real ball starts to glow, we push into it, and it's the Sun, with the Earth going around it. On 'when you're shooting', it settles back into the ball in your hands." If they gave a vague ask ("make it epic"), make one real attempt instead of asking a list of questions, then ask one specific question about what they saw.

Two kinds:

- **Its own world:** the video cuts or pushes into a fully 3D scene, then back to the footage.
- **Combined:** the world grows out of the real footage (the arena radiating out from the real hoop). This needs the real camera solved and the real person kept as their own pixels.

## 3. Know the cost before starting

Render a few frames at final quality, time them, multiply by the shot's frame count, and tell them the number. A Cycles shot at 4K can run for hours. If it won't fit before their deadline, say so now and offer options: lower resolution, a shorter shot, Eevee, or rented cloud GPUs (the Garden shot used three on RunPod; that costs money, so ask first).

## 4. Build it as scripts

Every scene is a Python script Blender runs in the background (`blender -b -P scene.py -- args`), so each change is an edit and a re-render. Keep the scene, the camera path and the timing in separate files, so "slower" or "start later" is a one-number change.

For a combined shot:

- **Real size and position:** a LiDAR scan of the place (Polycam on an iPhone Pro, exported as GLB, [docs/tools/polycam.md](../../../docs/tools/polycam.md)), imported into Blender.
- **The real camera:** solved from points visible in both the video and the scan (court lines, corners, the base of a pole). Under a pixel or two of error is good.
- **The real person:** cut out of each frame against a clean plate of the empty place, and laid over the world. Their face and body stay their own pixels.
- **A body that moves like them:** their skeleton from [Apple Vision](../../../docs/tools/apple-vision.md) on a Mac, or a YOLO pose model elsewhere.

## 5. Preview small, show it, then render

Eevee, 480p, maybe every second frame. Show them the preview inside the cut, with sound, at full speed. Get their feedback on the preview, not the final.

## 6. The final render

Cycles, in chunks of a few hundred frames, each to its own file. Before joining:

- every frame exists (count them)
- no frame changes much more than its neighbors (a pop). When the Garden was rendered on several machines, the fans in the seats changed between frames; a neighbor-difference check caught it.
- nothing clips through anything else (people through people, shapes through the person's body)

## 7. Sound

A world with no sound feels dead. Real recordings, quiet under the voice: embers and a hum for the Sun (one version used NASA's "Sounds of the Sun"), crowd and arena sound for the Garden, a whoosh for the move. Free libraries (Mixkit, Pixabay) needed no credit; anything CC BY needs a credit line in the description.

## 8. Show it in full

Let the shot play to its end with its sound. Show the first try and the fix long enough for a viewer to see what changed. Then run [check-before-showing](../check-before-showing/SKILL.md).
