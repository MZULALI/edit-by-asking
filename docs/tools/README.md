# Tools the agents used in my video

You don't need to know any of these. Your agent picks what fits its setup, and different agents reach for different things. These are the ones that showed up, so you (or your agent) know what's out there. Each page says what the tool did in my video, how to install it, a short example, and what went wrong with it.

| Tool | What it did in the video | Cost |
|---|---|---|
| [FFmpeg](ffmpeg.md) | Cutting, speed, color, audio levels, joining clips, exporting. Almost everything that touches video goes through it. | Free |
| [Whisper](whisper.md) | Word-by-word transcripts of my talking, so the cuts land between words and catch retakes, stumbles and swear words. | Free |
| [DeepFilterNet](deepfilternet.md) | Removed the scratching from my mic rubbing on my chain without changing my voice. The agent found this one without me asking. | Free |
| [YOLO](yolo.md) | Found my little brother in every frame so his face could be blurred. | Free |
| [Blender](blender.md) | Every 3D world: the arena forming around my real hoop, the basketball turning into the Sun, the shot flying into space. The agents wrote Python scripts that built and rendered the scenes. | Free |
| [Apple Vision](apple-vision.md) | Pulled my skeleton out of the video on a Mac, which became a 3D player. | Built into macOS |
| [Polycam](polycam.md) | A LiDAR scan of the real court on my phone, so the Blender arena had the court's real dimensions. | Free tier |
| [Gemini API](gemini.md) | A second AI that graded the arena versions and picked the best one. Free key from Google AI Studio. | Free tier |
| [Remotion](remotion.md) | Built this video's layouts, labels and on-screen text as code, timed to my words. | Free for individuals |
| [iPhone HDR](iphone-hdr.md) | Turned my iPhone's HDR footage into normal colors so it matched everything else. | Free |
| [Loudness](loudness.md) | Set the final mix to YouTube's loudness, with my voice above the clips. | Free |
| [Versions](versions.md) | v2.video saved every version and the prompts behind it, so I could flip back. Made by my friend Riley Brown. Not sponsored. | Free |

How things work underneath, with tested code and the numbers from this project, is in [../deep/](../deep/). Problems a phone filmmaker may hit that this project didn't are in [../problems/](../problems/). The scripts in [`tools/`](../../tools/) are small working versions of the most common jobs. The agents in this project wrote most of their tools from scratch, and yours can too.
