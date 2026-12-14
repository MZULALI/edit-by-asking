# Edit videos with AI, without knowing how to edit

I can't edit. For my last video I filmed a basketball tutorial on my phone, dropped the raw 12 minute clip into a folder, and gave that same folder to two AI agents: GPT-6.3 in Codex and Claude Opus 5.5 in Claude Code. I never opened editing software. I told them what I wanted, one message at a time, and pushed back when something was bad.

They cut it, cleaned up my audio, blurred my little brother's face, put a scoreboard on our game, and built 3D worlds in Blender around my real footage. My court turned into Madison Square Garden and my basketball turned into the Sun.

This repo is everything I learned doing that, set up so you can do the same with your own footage.

Video: (link coming)

## The easy way

1. Put everything you filmed into the `footage` folder in this repo. Don't cut or rename anything.
2. Open this folder in Codex or Claude Code.
3. Say: **"Help me edit my video."**

The agent reads [AGENTS.md](AGENTS.md). It looks through your footage, asks what you want the video to be, and shows you a rough first cut quickly. Then you watch it and tell it what's wrong, the way you'd text an editor: "at 0:52 I say 'get you there' twice."

If you've never tried this, copy the link to this page, paste it into your agent, and ask it to help you get set up.

## What you need

- **An agent on your computer.** Codex in the ChatGPT desktop app, or Claude Code in the Claude desktop app. ChatGPT.com and Claude.ai in the browser are chats and can't work on the files on your computer. Any model you already use is good enough.
- **A paid plan. Highly recommended.** The free tiers run out fast. $20 a month is fine for editing here and there. If you edit a lot, get the bigger plan.
- **Any camera.** I used my iPhone on a tripod.
- **One folder** with everything you shot, raw. I never cut or renamed anything.

You don't need editing software, and you don't need to install anything up front. The agent sets up what it needs as it goes and tells you what each thing is for.

## When you film

- Talk the way you normally talk. I never read a script. If you mess up a line, just say it again. The agent finds the retakes and keeps the good one.
- Say notes out loud while you're filming, like "use the second take." The agent gets a transcript of everything you say and reads it.
- Keep everything. Bad takes and long pauses are fine.

## How it went for me

I started small and asked for more as I went: first clean up the talking, then something simple on screen, then animations on top of the video, then animations in their own world, then one shot that combined both. Every message I sent is in [docs/prompts.md](docs/prompts.md), in order.

I watched every version and told the agent exactly what was wrong, with a timestamp. Each version was saved, so I could always go back. The best results came when I asked for something that pushed the limits of what the agent could do, it pushed back that maybe it wasn't possible, and I pushed through.

What went wrong along the way, and what fixed it, is in [docs/lessons.md](docs/lessons.md).

## Questions people asked me

**What software do you use?** None that I opened. The agents used free tools like FFmpeg, Whisper and Blender, and wrote small programs of their own to run them. I never touched any of it. [docs/tools/](docs/tools/) has a page on each one if you're curious, and [docs/deep/](docs/deep/) has how they really work, for your agent to read.

**Did you make the cuts first?** No. The agents got the raw 12 minute clip.

**Is it AI-generated video?** No. It's my real footage. The cuts and the animations are code and Blender scenes the agents wrote, so the same ask gives the same result.

## What's in here

| Folder | What |
|---|---|
| `footage/` | Where your raw footage goes. It's in `.gitignore`, so it never gets uploaded |
| [AGENTS.md](AGENTS.md) | What your agent reads first: how to start, how I worked, what to check before showing you anything |
| [docs/prompts.md](docs/prompts.md) | The real messages I sent, grouped the way my asks grew |
| [docs/lessons.md](docs/lessons.md) | What went wrong in my video and what fixed it |
| [docs/tools/](docs/tools/) | One short page per tool the agents used: what it did in my video and how to install it |
| [docs/deep/](docs/deep/) | For your agent: how everything in my video actually worked, down to the code and the numbers, so it can build its own fixes |
| [docs/problems/](docs/problems/) | For your agent: eight problems you're likely to hit filming on a phone (wind, shaky footage, a second camera, a vertical cut, captions, music, thumbnails, chapters), each with a tested approach |
| `tools/` | Small scripts the agent can use: transcribe, find dead air and retakes, cut, beep words, blur faces, check a render, set loudness, fix iPhone HDR colors |
| `.claude/skills/` | Step-by-step playbooks: the first edit, adding a Blender world, checking a render before you see it |

## Credits and license

The agents leaned on free tools made by other people: [FFmpeg](https://ffmpeg.org), [Whisper](https://github.com/openai/whisper) (OpenAI), [Blender](https://www.blender.org), [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet), [Ultralytics YOLO](https://docs.ultralytics.com) and [Remotion](https://www.remotion.dev). None of them are included here; each has its own license, listed on its page in [docs/tools/](docs/tools/). [v2.video](https://v2.video), which saved every version of my video, is made by my friend Riley Brown. Not sponsored.

The HDR color file in `tools/luts/` was made in this project from Apple's own HDR-to-SDR conversion of my footage.

This repo is MIT licensed. See [LICENSE](LICENSE).
