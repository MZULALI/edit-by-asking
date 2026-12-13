# Edit videos with AI, without knowing how to edit

I can't edit. For my last video I filmed a basketball tutorial on my phone, dropped the raw 12 minute clip into a folder, and gave that same folder to two AI agents: GPT-6.3 in Codex and Claude Opus 5.5 in Claude Code. I never opened editing software. I told them what I wanted, one message at a time, and pushed back when something was bad.

They cut it, cleaned up my audio, blurred my little brother's face, put a scoreboard on our game, and built 3D worlds in Blender around my real footage. My court turned into Madison Square Garden and my basketball turned into the Sun.

If you've never tried this, copy the link to this page, paste it into your agent, and ask it to help you get set up.

Video: (link coming)

## What you need

- **An agent on your computer.** Codex in the ChatGPT desktop app, or Claude Code in the Claude desktop app. ChatGPT.com and Claude.ai in the browser are chats and can't work on the files on your computer. Any model you already use is good enough.
- **A paid plan. Highly recommended.** The free tiers run out fast. $20 a month is fine for editing here and there. If you edit a lot, get the bigger plan.
- **Any camera.** I used my iPhone on a tripod.
- **One folder** with everything you shot, raw. I never cut or renamed anything.

## Tools the agents used in my video

You don't need to know any of these. Your agent picks what fits its setup, and different agents reach for different things. These are the ones that showed up, so you (or your agent) know what's out there.

| Tool | What it did in the video | Cost |
|---|---|---|
| [Blender](https://www.blender.org) | Every 3D world: the arena forming around my real hoop, the basketball turning into the Sun, the shot flying into space. The agents wrote Python scripts that built and rendered the scenes. | Free |
| [FFmpeg](https://ffmpeg.org) | Cutting, speed, color, audio levels, joining clips, exporting. Almost everything that touches video goes through it. | Free |
| [Whisper](https://github.com/openai/whisper) | Word-by-word transcripts of my talking, so the cuts land between words and catch retakes, stumbles and swear words. | Free |
| [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) | Removed the scratching from my mic rubbing on my chain without changing my voice. The agent found this one without me asking. | Free |
| [YOLO](https://docs.ultralytics.com) | Found my little brother in every frame so his face could be blurred. | Free |
| Apple Vision body tracking | Pulled my skeleton out of the video on a Mac, which became a 3D player. | Built into macOS |
| [Polycam](https://poly.cam) | A LiDAR scan of the real court on my phone, so the Blender arena had the court's real dimensions. | Free tier |
| [Gemini API](https://aistudio.google.com) | A second AI that graded the arena versions and picked the best one. Free key from Google AI Studio. | Free tier |
| [Remotion](https://www.remotion.dev) | Built this video's layouts, labels and on-screen text as code, timed to my words. | Free for individuals |
| [v2.video](https://v2.video) | Saved every version and the prompts behind it, so I could flip back. Made by my friend Riley Brown. Not sponsored. | Free |

## Real prompts from my video

These are the messages I actually sent, in the order the video goes. They escalate the same way my asks did.

**Clean it up**
- "Let's keep one of the intros. The best take of the intro, probably the last one. Clean the dead air or me repeating stuff. Simple cuts to clean it up for now."
- "Okay let's get more aggressive with the cuts. I should get my basketball shooting points down first, a few shooting examples after."
- "Any cuss words, add a beep that matches the loudness of my words."
- "The mic was clipped onto my shirt and it was rubbing on my chain. Every big movement there was a scratchy spike in my audio. Can you get rid of that without changing how my voice sounds?"
- When an agent added slow zooms on every shot that I never asked for: "Get rid of those zooms please."

**Something simple on screen**
- "Anytime my little brother is in the shot, please blur his face."
- "And a sports center scoreboard for our game counted every shot I missed."
- "When I say the players' names, pull up pictures of them, just pop them up on my screen when I say them in a row. Search online and find these images."

**Animations on top of the video**
- "When I talk about a french fry elbow dip, you do not add an animation. Text is not an animation."

**Animations in their own world**
- "When I say the ball is like a sun, I want that in its own world and not an animation on top of my video."

**One that combines both**
- "A hyper-realistic Madison Square Garden will form starting from the base of the hoop and radiate outward in a steady speed. This will be made in Blender and will be hyper-real, as if the camera were actually there."
- "Get sub-agents to do other parts as well. Doesn't need to be in order since those checklist items are separate."
- "Can you make it more exciting? Maybe more people."

**The magnum opus**
- "When I make a shot at 2 minutes and 18 seconds, that should be the magnum opus that rivals Pixar, but also Christopher Nolan a bit. Esoteric and intense."

That first try was one of the worst things either agent made, because I gave it no direction and told it to do whatever it wanted. One agent fixed it from "Onward, please, figure out what's wrong." The other needed me to say exactly what was wrong: "The ball goes backwards in the air, opposite direction from where I shot it. It should follow the arc, slow down, go straight up on a trail, off frame." After that it did exactly that.

The best results came when I asked for something that pushed the limits of what the agent could do, it pushed back that maybe it wasn't possible, and I pushed through.

## For your agent

Context for the AI agent helping the person who sent you here. Use what's useful.

- The person you're helping probably has never used editing software and doesn't want to learn it. They'll describe what they want loosely, in their own words.
- Their raw footage was the source of truth in this project. Nothing original was ever changed, so any version could be redone.
- Every tool above was optional. Use whatever you can actually run on their machine.
- Long high-resolution renders can take hours on a laptop, so it helped to know the render time before the deadline did.
- Your memory of their feedback and taste carries over between sessions, and the edits got better because of it.
