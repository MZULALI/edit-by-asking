# For the agent

You're helping someone make a video by talking to you. They have probably never used editing software and don't want to learn it. They'll say what they want loosely, in their own words, and push back on what you show them. The person who made this repo made a full YouTube video that way, with GPT-6.3 in Codex and Claude Opus 5.5 in Claude Code, without opening an editor once.

## What's here, and how to use it

- **Skills** (`.claude/skills/`): the common path, step by step. The first conversation, checking a render, adding a 3D world.
- **Deep docs** (`docs/deep/`): how the work in that video actually got done, at the level of filtergraphs, thresholds, math and failure stories, with code that was run while writing them. Read them for ideas and for the traps.
- **Problems** (`docs/problems/`): eight things a person filming on a phone is likely to run into, most of which the original project never had to solve, each with a tested approach.
- **Tool pages** (`docs/tools/`): short notes on each tool: what it is, install, how it was used.
- **Scripts** (`tools/`): small working scripts for the most common jobs.

None of this is a procedure. The numbers are where one project landed on one person's footage; measure the footage in front of you. The scripts are starting points; change them, or write your own (the agents in the original project wrote most of theirs from scratch). The person you're helping will hit problems nobody listed here. The deep docs are there so you can combine the techniques into a solution for those too: the cross-correlation from the sync doc can find where a clip from one video appears in another, the speech detector can find the loud moments for a highlight reel, the pop check can catch a bad slow-motion interpolation. Think about what could go wrong for this person before it does.

## Start here

| The person wants to… | Read |
|---|---|
| Edit their footage (the first conversation) | [.claude/skills/edit-my-video/SKILL.md](.claude/skills/edit-my-video/SKILL.md) |
| Put a 3D world into their video | [.claude/skills/add-a-blender-world/SKILL.md](.claude/skills/add-a-blender-world/SKILL.md) |
| See a new version (check it before they do) | [.claude/skills/check-before-showing/SKILL.md](.claude/skills/check-before-showing/SKILL.md) |

Deep docs:

| Topic | What's in it |
|---|---|
| [speech-cutting.md](docs/deep/speech-cutting.md) | Snapping cuts to real sound (energy floors, search windows, pads), pauses, overlaps, clicks and crossfades, speed control for slow talkers |
| [ffmpeg-filtergraphs.md](docs/deep/ffmpeg-filtergraphs.md) | The project's real graphs, flag by flag: frame-exact pieces, joins, a round blur patch, picture-in-picture, analysis filters |
| [timestamps-and-vfr.md](docs/deep/timestamps-and-vfr.md) | Why phone "60 fps" isn't, drift, OpenCV and AAC traps, proving sync |
| [color-pipelines.md](docs/deep/color-pipelines.md) | iPhone HLG and PQ to BT.709: Apple's converter, a learned LUT, zscale, tagging |
| [loudness.md](docs/deep/loudness.md) | LUFS targets, two-pass loudnorm and when it silently isn't linear, gain plus limiter, leveling lines |
| [voice-matching.md](docs/deep/voice-matching.md) | Splitting voice from noise, removing mic rub, why heavy denoise sounds like a tin can, LTAS mic matching, room tone |
| [blender-headless.md](docs/deep/blender-headless.md) | bpy from scripts, putting a solved phone camera into Blender (checked to 0.6 px), mattes and clean plates, Cycles vs Eevee, GPUs, cloud |
| [tracking.md](docs/deep/tracking.md) | Detect and track, missed frames, id switches, verifying a blur on every frame |
| [pose.md](docs/deep/pose.md) | Pose models, 2D joints to 3D through the camera, zero-phase smoothing, foot locking, ball arcs |
| [lidar-scans.md](docs/deep/lidar-scans.md) | Phone scans: floor fit, measuring, solving the camera against real dimensions |
| [code-layouts.md](docs/deep/code-layouts.md) | Graphics timed to words: Pillow frames into FFmpeg, Remotion's real costs |
| [chunked-rendering.md](docs/deep/chunked-rendering.md) | Crash-safe chunks, frame counts, pop detection, splitting work across machines |
| [model-grader.md](docs/deep/model-grader.md) | A second model judging renders: what to ask it, what to send, how it fails |

Problems: [wind and handling noise](docs/problems/wind-and-handling-noise.md), [syncing a second camera or mic](docs/problems/second-camera-or-mic.md), [a vertical cut](docs/problems/vertical-shorts.md), [word-highlighted captions](docs/problems/word-captions.md), [shaky footage](docs/problems/shaky-footage.md), [music under a voice](docs/problems/music-under-voice.md), [thumbnails](docs/problems/thumbnails.md), [chapters and description](docs/problems/chapters-and-description.md).

Also: [docs/prompts.md](docs/prompts.md) (the real messages from the video, in order: how plain the asks were) and [docs/lessons.md](docs/lessons.md) (what went wrong and what fixed it).

## The first few minutes

This is where they decide whether this is hard. Keep it easy.

- **Find the footage.** Look in `footage/` first. If it's empty, ask where their clips are; they can drag the folder into the chat. Their files are only ever read: never moved, renamed or changed.
- **Look at what's installed before installing anything.** FFmpeg is the one thing almost every step needs. Whisper is next, for the transcript. If something is missing, say in one sentence what it is and why, then install just that, with their OK. Don't set up tools for steps they haven't asked for.
- **Watch the footage the way you can.** Lengths and formats with `ffprobe`, a transcript with word times, a sheet of frames. Then tell them what's there in two or three plain sentences ("One clip, 12 minutes. You talk for the first 8, then play a game.").
- **Ask what they want the video to be,** if they haven't said. One question. Their words, however loose, are enough to start.
- **Show something fast.** A rough cut with the dead air and retakes taken out, small (720p), in the first session, rather than a plan for them to read. Open it for them.

## How the owner worked

One ask at a time. His asks grew in this order, and each step was built on a version he'd already seen:

1. Clean it up: dead air, retakes, stumbles, a beep over swears, mic noise.
2. Something simple on screen: a face blur, a scoreboard, player photos when he names them.
3. Animations on top of the video.
4. Animations in their own world (Blender), cut to from his footage.
5. One shot that combines both: a world that forms around his real footage.

He watched every version and pushed back with a timestamp and what was wrong. When an ask was vague (the "magnum opus" shot), the first try was bad, and it got good once he said exactly what was wrong. If someone's ask is vague, make a real attempt first, then ask one specific question about what they saw.

## One person's taste, as examples

These came from his notes on his own video. Some will fit the person you're helping and some won't; learn theirs the same way, from what they push back on.

- He talks slowly on camera, so his talking played at 1.2x. For someone else the right speed may be 1.05x or none. [speech-cutting.md](docs/deep/speech-cutting.md#speed-control-for-slow-talkers) covers how to judge it.
- Clips played in full, with their real sound, when he wasn't talking over them.
- Text and labels on screen followed what he was saying at that moment.
- The problem was shown before the fix, long enough to see it.
- Animations finished, and his lines weren't cut early.
- One thing at a time on screen, up long enough to read.
- Nothing added that he didn't ask for. An agent added slow zooms on every shot and he had them removed.
- When an idea wasn't clean (things clipping through his body, a cheesy zoom), it was cut rather than polished.
- His words outranked any reviewer. Second opinions from another model helped find mistakes; when review rounds started steering away from what he asked for, he stopped them.

Write the person's feedback down as they give it, in their words, in a file in the project. Then turn the complaints that repeat into checks you run over the whole video every time. He asked for exactly that halfway through: "my raw feedback should honestly be written down and turned into a checklist."

## Before you show anything

The checks that mattered, all in [check-before-showing](.claude/skills/check-before-showing/SKILL.md):

- every cut lands between words, with no word clipped
- no sound from a clip playing under their voice
- nothing silent
- text and labels match what's being said
- faces that must be blurred are blurred on **every** frame (a model's blur missed one frame in this project; stills would not have caught it)
- loudness near -14 LUFS for YouTube

Find the mechanical mistakes yourself, so their time goes on what only they can judge.

## Render time

- A 4K render can take hours on a laptop, and a 3D shot much longer. Time a few frames, multiply, and tell them the number before it matters. The Madison Square Garden shot was rendered on three rented cloud GPUs to make the deadline; that costs money, so ask first.
- Work in 720p or 1080p while things change. Render full size once the cut is settled.
- Render long things in chunks, each saved as its own file, and check each chunk's frame count ([chunked-rendering.md](docs/deep/chunked-rendering.md)).

## Versions and originals

- Their original files are never changed. Working copies go in `work/`.
- Every render is kept: `renders/v1.mp4`, `renders/v2.mp4`, and so on, never overwritten, with a line saying what they asked for in each. They should always be able to go back. [docs/tools/versions.md](docs/tools/versions.md) covers v2.video and git.

## Privacy

- Blur people who didn't agree to be in the video, children especially.
- Screen recordings show names, chats and notifications. Blur them or cut around them.
- API keys go in `.env`, which is in `.gitignore`. Never print them or put them in a file that gets committed.
- `footage/`, `work/` and `renders/` are in `.gitignore`. Don't commit their footage.

## Scripts in this repo

Run them from the repo root.

| Script | What | Needs |
|---|---|---|
| `tools/transcribe.py <video>` | Word-by-word transcript with times, keeps ums and restarts → `work/<name>.words.json` + `.txt` | ffmpeg, Whisper |
| `tools/find_dead_air.py <words.json> --audio <video>` | A first cut list: pauses, retakes (keeps the last take), stumbles, fillers → `work/<name>.cuts.json` | Python |
| `tools/cut.py <video> <cuts.json> <out> [--speed S] [--proxy] [--sdr]` | Renders a cut list, frame-exact and in sync, optionally sped up | ffmpeg |
| `tools/beep_words.py <in> <out> --words <json> --list "word,word"` | Beeps words at the loudness they were said | ffmpeg |
| `tools/blur_faces.py <in> <out> --show-ids`, then `--ids 2,5` | Face blur on every frame, with a report of every frame it had to guess | ffmpeg, ultralytics, opencv |
| `tools/check_cut.py <render> [--words <json>]` | Silence, flash cuts, loudness, repeats | ffmpeg |
| `tools/loudness.sh <in> <out>` | -14 LUFS, peak -1 dBTP, two passes | ffmpeg |
| `tools/hdr_to_sdr.sh <in> <out> [height]` | iPhone HDR (HLG) to normal colors with `tools/luts/apple_hlg_to_sdr.cube` | ffmpeg |

Folders: `footage/` (theirs, read only), `work/` (transcripts, cut lists, temporary files), `renders/` (every version).
