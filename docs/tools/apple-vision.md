# Apple Vision body pose

Deep dive: [pose](../deep/pose.md) (2D to 3D, smoothing, foot locking).

A body tracker built into macOS. It finds a person's skeleton in an image, in 3D, with joint positions in meters.

## When it helps

When a 3D character or a drawing has to move the way the real person moved: a twin that copies a shot, a diagram that follows an arm.

## Install

- **macOS 14 (Sonoma) or newer:** nothing to install. It needs the Swift compiler, which comes with Xcode's command line tools: `xcode-select --install`.
- **Windows / Linux:** not available. YOLO pose models ([yolo.md](yolo.md)) give a 2D skeleton on any system.

## How it was used in my video

The agent pulled my skeleton out of my "french fry elbow" shot, frame by frame. That skeleton drove a 3D twin standing on the court beside me in Blender, which bent down and shot the way I did, and an anatomy figure (Blender Studio's Human Base Meshes, CC0) rigged to my motion.

## Example

A small Swift program over a folder of frames (adapted from the project's `vpose3d.swift`). Make the frames, build it, run it:

```sh
mkdir frames && ffmpeg -ss 186.6 -t 3 -i clip.mov -vf "crop=1400:1400:1200:500" -q:v 2 frames/s_%04d.jpg
swiftc -O vpose3d.swift -o vpose3d
./vpose3d frames pose.json
```

```swift
import Foundation
import Vision

let inDir = CommandLine.arguments[1], outPath = CommandLine.arguments[2]
let files = try FileManager.default.contentsOfDirectory(atPath: inDir).filter { $0.hasSuffix(".jpg") }.sorted()
var frames: [[String: Any]] = []
for f in files {
    let req = VNDetectHumanBodyPose3DRequest()
    try? VNImageRequestHandler(url: URL(fileURLWithPath: inDir + "/" + f), options: [:]).perform([req])
    var entry: [String: Any] = ["file": f]
    if let obs = req.results?.first {
        var joints: [String: [Float]] = [:]
        for name in obs.availableJointNames {
            if let p = try? obs.recognizedPoint(name) {
                let m = p.position
                joints[name.rawValue.rawValue] = [m.columns.3.x, m.columns.3.y, m.columns.3.z]   // meters, hips at 0
            }
        }
        entry["joints"] = joints
        entry["height"] = obs.bodyHeight
    }
    frames.append(entry)
}
let data = try JSONSerialization.data(withJSONObject: ["frames": frames], options: [])
try data.write(to: URL(fileURLWithPath: outPath))
print("\(frames.count) frames -> \(outPath)")
```

## Gotchas

- The project ran it on a steady square crop around me, found with YOLO and smoothed over time so the crop itself never moved jerkily, on every frame at 60 fps, from the 4K original converted to SDR first.
- The joints are relative to the hips, not to the court. The project measured the same frames with a YOLO pose model too, for where each joint sits in the picture.
- The measurements were kept raw and smoothed in the scripts that drive the 3D figure. A figure that jitters or shakes was one of the things I specifically didn't want.
- Frames where it finds nobody come back empty. Fill them from their neighbors and check that they look right.

License: part of macOS.
