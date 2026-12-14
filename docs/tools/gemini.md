# Gemini API

Deep dive: [model-grader](../deep/model-grader.md) (what to ask a grader and how it fails).

Google's models, called from a script. They can watch a video with its sound and answer questions about it.

## When it helps

A second pair of eyes on things a script can't measure: which of three versions reads best, whether a casual viewer can follow a shot, whether something looks fake. Things that can be measured (colors, loudness, frame pops, sync) are faster and more reliable to measure directly.

## Install

Nothing to install for the example below; it uses plain Python. You need a key:

1. Go to [Google AI Studio](https://aistudio.google.com) and sign in with a Google account.
2. Create an API key. The free tier was enough for this project.
3. Put it in a file called `.env` in the project: `GEMINI_API_KEY=...`

`.env` is in `.gitignore`. Never paste a key into a chat, a commit, a script or a version note.

## How it was used in my video

The agents asked Gemini to grade the versions of the Madison Square Garden shot and pick the best one. Three ideas for the arena were storyboarded (four still frames each), and Gemini chose between them; the first one won. Later, finished stretches of the video went to Gemini at full speed with sound, with what I say at that moment, and it answered viewer questions: can you tell what changed, is anything confusing, does anything look sloppy. Its answers were treated as leads to check by looking, not as a verdict.

## Example

Ask a question about a short clip and get a probability back (adapted from the project's `gemini_judge.py`, which called Google's `gemini-decision-1` model). Google's API changes; if this endpoint or model name has moved, any Gemini model that accepts video can answer the same question through [ai.google.dev](https://ai.google.dev).

```python
import base64, json, os, subprocess, urllib.request

key = next(l.split("=", 1)[1].strip() for l in open(".env") if l.startswith("GEMINI_API_KEY="))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "60", "-t", "20", "-i", "renders/v5.mp4",
                "-vf", "scale=-2:480", "-c:v", "libx264", "-crf", "27", "-c:a", "aac", "-b:a", "96k", "work/clip.mp4"], check=True)
body = {
    "model": "gemini-decision-1",
    "input": [{"type": "text", "text": "A man films himself on a basketball court; a 3D arena forms around him."},
              {"type": "video", "mime_type": "video/mp4",
               "data": base64.b64encode(open("work/clip.mp4", "rb").read()).decode()}],
    "questions": {"follow": {"type": "noul", "instructions": "Can a first-time viewer tell what happened to the court?"},
                  "fake": {"type": "score", "instructions": "How fake does the crowd look?",
                           "criteria": ["not at all", "slightly", "clearly", "very"]}},
}
req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/decisions", data=json.dumps(body).encode(),
                             headers={"x-goog-api-key": key, "Content-Type": "application/json"})
print(json.dumps(json.loads(urllib.request.urlopen(req, timeout=600).read())["answers"], indent=1))
```

## Gotchas

- **It samples video at about one frame a second.** A one-frame glitch is invisible to it. For frame-level detail, send still frames as images, or measure it yourself.
- **Keep clips small.** Re-encode to 480p with sound before sending. The request has a size limit.
- **The free tier has a per-minute limit.** Wait and retry when it says "429."
- **A grader is a second opinion.** In this project, rounds of reviewers and graders started pushing away from what I'd asked for, and I stopped them. The person's words decide.
- Batch questions into one call instead of many small ones.

License: Google's API terms. Check the current free-tier limits in AI Studio.
