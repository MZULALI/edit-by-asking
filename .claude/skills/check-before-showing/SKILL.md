---
name: check-before-showing
description: Check a render for the mistakes that kept coming back in the original video (clipped words, clip audio under the voice, silence, flash cuts, labels that don't match the words, missed face blurs, loudness) before the person watches it. Use before showing any new version.
---

# Check before showing

Every item here went wrong at least once in the original video. Finding them yourself means their time goes on what only they can judge: whether it's good.

How each check works underneath, if one needs adapting: [speech-cutting](../../../docs/deep/speech-cutting.md), [tracking](../../../docs/deep/tracking.md), [loudness](../../../docs/deep/loudness.md), [chunked-rendering](../../../docs/deep/chunked-rendering.md) (pops and frame counts), [model-grader](../../../docs/deep/model-grader.md).

Run what applies to this version. A first rough cut needs 1, 3 and 4. A finished video needs all of it.

## 1. Every cut lands between words

```sh
python tools/transcribe.py renders/vN.mp4 -o work/vN.words.json
```

Compare the render's transcript with the text the cut list meant to keep (the `text` of each `keep` span). A word that's missing, cut short or changed at a join was clipped. Listen to the half second around a few joins at normal speed. Cuts made by `tools/find_dead_air.py --audio` keep 0.08 s before and 0.2 s after each line; less than that sounded like a hard cut.

## 2. Repeats and stumbles

```sh
python tools/check_cut.py renders/vN.mp4 --words work/vN.words.json
```

It lists the same word or phrase twice within 4 s and leftover ums. Whisper hides stumbles unless prompted for them (`tools/transcribe.py` does this by default). Some repeats are on purpose; look at each.

## 3. Nothing silent, no flash cuts, loudness

The same command reports stretches at or below -45 dB for 0.5 s or more, shots shorter than 0.4 s between two cuts, and the loudness. Silence on a title or transition sounded broken in the original video; a quiet bed of the location's own background sound (cut from pauses in their footage) fixed it. For a finished video, `tools/loudness.sh` sets -14 LUFS.

## 4. No clip audio under their voice

When a clip or b-roll plays under their talking, its own sound is muted (its own speech under their voice was the most common leak). To check a mix where you have the voice track on its own: line the voice up with the mix, subtract it, and transcribe what's left. Any words there while they're talking are a leak. Without a separate voice track, transcribe the render and look for words they didn't say.

## 5. Text on screen matches what's being said

List every piece of text, label and caption with its time, and read the transcript at that time. A label names what they're saying at that moment. A prompt or quote they read out is fully on screen before the first word. Text stays up long enough to read: about (words ÷ 3.5) + 0.5 seconds.

## 6. Faces that must be blurred are blurred on every frame

Stills are not enough. In the original video a model's blur missed a face for about one frame at a cut. With `tools/blur_faces.py`:

- read the summary and `*.coverage.json`, and look at `*.check.jpg` (the frames where the blur was guessed)
- act on every "CHECK" line: a person who got a new id after being hidden goes unblurred
- step through every frame around each cut and each moment the person enters, leaves or turns away:

```sh
ffmpeg -ss <t-0.2> -t 0.4 -i renders/vN_blur.mp4 -vf "scale=480:-2,tile=6x4" -frames:v 1 work/around_<t>.jpg
```

Then look at those sheets. For a finished video, render all of it through the same checks again; a re-cut can move a cut onto an unblurred frame.

## 7. Things play to their end

Every clip shown as an example, and every animation, reaches its end or a deliberate hold. Lines aren't cut while they're still talking. A frame difference over the last half second of each layer shows whether it was still moving when it was cut.

## 8. Watch it

Look at a frame sheet of the whole thing, and watch the parts that changed. For viewer-level questions ("can a first-time viewer follow this?"), a second model that can watch video helps ([docs/tools/gemini.md](../../../docs/tools/gemini.md)); batch the questions, and treat the answers as leads to check, not a verdict. The person's words outrank it.

## Then show it

Say in one line what you checked and anything you couldn't fix, so they know what's left to look at.
