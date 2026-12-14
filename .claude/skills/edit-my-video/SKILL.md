---
name: edit-my-video
description: First conversation with someone who wants their raw footage edited and has never edited before. Find the footage, learn what they want in their own words, and show them a rough first cut quickly. Use when they say "help me edit my video", drop footage in, or don't know where to start.
---

# Edit my video

The goal of the first session is that they watch a version of their own video and think "I can do this." Go one step at a time, say what you're doing in plain words, and get something on their screen early. Every tool below is optional; use what's on this machine and what fits.

## 1. Find the footage

Look in `footage/`. If it's empty, ask where their clips are. They can drag the folder into the chat, or say where it is. Don't ask them to move, rename or trim anything. Their files are only ever read.

## 2. See what's installed

```sh
ffmpeg -version | head -1
python3 --version
python3 -c "import whisper" 2>/dev/null && echo whisper ok || echo "no whisper"
```

FFmpeg is the one thing the first cut can't do without. Whisper is what lets you read their footage. If either is missing, say what it is and why in one sentence ("FFmpeg is a free program that cuts video. Can I install it?"), and install just that ([docs/tools/ffmpeg.md](../../../docs/tools/ffmpeg.md), [docs/tools/whisper.md](../../../docs/tools/whisper.md)). Nothing else yet.

## 3. Look at what they shot

```sh
for f in footage/*; do ffprobe -v error -show_entries format=duration:stream=width,height,r_frame_rate,color_transfer -of compact "$f"; done
python tools/transcribe.py footage/<clip>          # reads as work/<clip>.words.txt
ffmpeg -i footage/<clip> -vf "fps=1/15,scale=320:-2,tile=6x5" -frames:v 1 work/<clip>_sheet.jpg
```

Read the transcript and look at the frame sheet. Notice:

- notes they said out loud while filming ("use the second take", "cut that")
- lines they said more than once
- where the talking stops and other things happen (a game, b-roll)
- `color_transfer=arib-std-b67` means iPhone HDR; use `--sdr` when cutting ([docs/tools/iphone-hdr.md](../../../docs/tools/iphone-hdr.md))

Then tell them what's there in two or three sentences, in their terms, with times: "One clip, 12 minutes. You talk to the camera for the first 8 minutes, with a few restarts, then play a game with someone."

## 4. Ask what they want

If they've already said, skip this. Otherwise, one question, for example: "What do you want this video to be? Say it however it comes out." Loose answers are fine. Don't hand them a menu of styles or a form.

## 5. Make the first cut

The same first ask as in the video: keep the best take of each line, take out dead air and repeats, simple cuts.

```sh
python tools/find_dead_air.py work/<clip>.words.json --audio footage/<clip>
python tools/cut.py footage/<clip> work/<clip>.cuts.json renders/v1.mp4 --proxy        # add --sdr for iPhone HDR
```

Read the list `find_dead_air.py` prints. It guesses at retakes from repeated phrases, and some repeats are on purpose. Adjust the cut list where it's wrong; it's plain JSON.

Leave out what they didn't ask for: no zooms, music, captions or effects yet. If you think one would help, mention it after they've seen the cut.

## 6. Check it before they see it

At least: `python tools/check_cut.py renders/v1.mp4`, and listen to a few of the cuts. The full list is in [check-before-showing](../check-before-showing/SKILL.md).

## 7. Show it

Open it for them (`open renders/v1.mp4` on a Mac, `start` on Windows, `xdg-open` on Linux). Then, in a few lines:

- what you did, with numbers ("12:04 down to 7:51. Took out 9 restarts and the long pauses.")
- one thing you weren't sure about ("At 3:10 you said the intro twice and I kept the second one.")
- how to give feedback: "Tell me what's wrong the way you'd text an editor: the time and what's off."

## 8. From here

One ask at a time. Each new version is a new file (`renders/v2.mp4`, …); never overwrite one. Write their feedback down in their words in `work/FEEDBACK.md` as it comes, and check the whole video for anything that comes up twice.

If they ask what's possible, [docs/prompts.md](../../../docs/prompts.md) shows how the asks grew in the original video: clean it up, then something simple on screen, then animations on top, then animations in their own world, then a shot that combines both.

If they sound slow on camera, offer once to speed the talking up a little, with a short sample at two speeds so they can hear it (`--speed`). How to pick the number is in [docs/deep/speech-cutting.md](../../../docs/deep/speech-cutting.md#speed-control-for-slow-talkers). Leave it at normal speed if they don't want it.
