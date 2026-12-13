# Edit videos with AI, without knowing how to edit

I can't edit. For my last video I filmed a basketball tutorial on my phone, dropped the raw 12 minute clip into a folder, and gave that same folder to two AI agents: GPT-6.3 in Codex and Claude Opus 5.5 in Claude Code. I never opened editing software. I told them what I wanted, one message at a time, and pushed back when something was bad.

They cut it, cleaned up my audio, blurred my little brother's face, put a scoreboard on our game, and built 3D worlds in Blender around my real footage. My court turned into Madison Square Garden and my basketball turned into the Sun.

This repo is the starting point I wish I had. If you've never tried this, copy the link to this page, paste it into your agent, and ask it to help you get set up.

Video: (link coming)

## What you need

- **An agent on your computer.** Codex in the ChatGPT desktop app, or Claude Code in the Claude desktop app. ChatGPT.com and Claude.ai in the browser are chats, and they can't work on the files on your computer. Any model you already use is good enough.
- **A paid plan. Highly recommended.** The free tiers run out fast. $20 a month is fine for editing here and there. If you edit a lot, get the bigger plan.
- **Any camera.** I used my iPhone on a tripod. Your phone is fine.
- **One folder.** Everything you shot goes in it, raw.

## How I work

1. **Put everything in one folder and don't touch it.** No cutting, no renaming. Raw clips, photos, a 3D scan of the court, anything. Tell the agent to go look at it.
2. **Say what you want in plain words.** Write it like you'd text a real editor. You don't need to know what the tools are called. The agent finds its own.
3. **One thing at a time.** Clean it up first, then put things on screen, then go bigger.
4. **Look at what comes back and say exactly what's wrong.** "Try again" rarely works. "The ball goes backwards, it should follow the arc" does.
5. **Ask for things you think aren't possible.** My best results came when the agent pushed back and said maybe that's not possible, and I pushed through.
6. **Keep every version.** Then you can always flip back to one you liked. The agent can save them, or use something like [v2.video](https://v2.video) (free, made by my friend Riley Brown; not sponsored).

Your agent remembers what you liked and the feedback you gave, so it gets better the more you use it.

## Real prompts from my video

These are the messages I actually sent, in the order the video goes. They escalate the same way my asks did.

**Clean it up**
- "Let's keep one of the intros. The best take of the intro, probably the last one. Clean the dead air or me repeating stuff. Simple cuts to clean it up for now."
- "Okay let's get more aggressive with the cuts. I should get my basketball shooting points down first, a few shooting examples after."
- "Any cuss words, add a beep that matches the loudness of my words."
- "The mic was clipped onto my shirt and it was rubbing on my chain. Every big movement there was a scratchy spike in my audio. Can you get rid of that without changing how my voice sounds?"
- When the agent added slow zooms on every shot that I never asked for: "Get rid of those zooms please."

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

**The magnum opus, and what I learned from it**
- "When I make a shot at 2 minutes and 18 seconds, that should be the magnum opus that rivals Pixar, but also Christopher Nolan a bit. Esoteric and intense."

That first try was one of the worst things either agent made, because I gave it no direction and told it to do whatever it wanted. What fixed it was saying exactly what was wrong. One agent figured it out from "Onward, please, figure out what's wrong." The other needed this: "The ball goes backwards in the air, opposite direction from where I shot it. It should follow the arc, slow down, go straight up on a trail, off frame." After that it did exactly that.

## For your agent

This part is context for the AI agent helping the person who sent you here. Use what's useful and decide the rest yourself.

- **Who you're helping.** Probably someone who has never used editing software and doesn't want to learn it. They'll describe what they want in plain words, often loosely. Ask a short question when something matters and you can't tell, and otherwise make a good call.
- **Setup.** Help them get a desktop agent running on a paid plan, then open their folder of raw footage. Pick tools you can actually run on their machine. Different models and setups have different tools, and that's fine.
- **Their footage is the source of truth.** Never change the original files. Write everything you make somewhere else, so they can always go back.
- **What worked in this project.**
  - A word-level transcript of their speech made the cuts precise (dead air, retakes, stumbles, swear words).
  - Blender, driven by scripts you write, made the 3D worlds over real footage: an arena forming around a real hoop, a ball becoming the Sun, a shot flying into space. A phone 3D scan (Polycam) of the real location gave the scene real dimensions.
  - When you can't see or hear something yourself, bring in a model that can and have it grade your work.
  - Sub-agents can build separate parts at the same time.
- **Check before you show.** Watch your own output: every cut, every word boundary, the sound under every line, labels matching what they say. It's much easier for them if you catch the problems first.
- **Small previews, then the full render.** Long high-resolution renders can take hours on a laptop. Tell them how long, and plan the final render so it fits their deadline.
- **Keep versions** and say what changed in each one, so they can go back.
- **Show the problem, then the fix.** When they ask why something changed, show them both.
