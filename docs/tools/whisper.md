# Whisper

Deep dive: [speech-cutting](../deep/speech-cutting.md) (turning word times into clean cuts).

OpenAI's free speech-to-text model. It runs on your own computer and gives the time of every word.

## When it helps

Any time there's talking. The transcript is how an agent "watches" a long clip: it reads what was said and when. Word times let cuts land between words. It finds retakes, stumbles, swear words to beep, and notes you said out loud while filming.

## Install

Needs FFmpeg first ([ffmpeg.md](ffmpeg.md)).

- **macOS:** `brew install openai-whisper`, or `pip install -U openai-whisper`
- **Windows / Linux:** `pip install -U openai-whisper` (Python 3.9 or newer)

The first run downloads the model you pick (`turbo` is about 1.5 GB). It runs on the CPU if there's no GPU; slower, but it works.

## How it was used in my video

My 12 minute clip was transcribed with word timestamps, and the agents planned every cut from it. They said so in the video: they "used Whisper, which transcribes the video for them so they can read at what point in the video I said what, so they knew exactly where to cut." Before showing a cut, the render was transcribed again to find repeats that slipped through. Whisper was also run on the sound left over after subtracting my voice, to catch speech from clips leaking under it.

## Example

The project's command, with a prompt that makes Whisper keep stumbles ([`tools/transcribe.py`](../../tools/transcribe.py) does the same and writes a readable `.txt` too):

```sh
whisper talk.wav --model large-v3-turbo --language en --word_timestamps True \
  --condition_on_previous_text False --output_format json --fp16 False \
  --initial_prompt "Umm, so, uh, I- I was like, the the, you know, um, it- it went"
```

In Python:

```python
import whisper
r = whisper.load_model("turbo").transcribe("talk.wav", word_timestamps=True, condition_on_previous_text=False,
                                           initial_prompt="Umm, so, uh, I- I was like, the the, you know, um")
for s in r["segments"]:
    for w in s["words"]:
        print(f'{w["start"]:7.2f} {w["end"]:7.2f} {w["word"]}')
```

## Gotchas

- **Whisper tidies up speech by default.** I said "GPT" three times fumbling a line and the transcript had it once. The prompt above (fillers, restarts, repeated words) makes it write them down. Whisper copies the style of its prompt.
- **Word times can be off.** Ends of words are often a little early, and a word after a long pause can be stamped seconds before it's said. Snap cuts to the actual sound (`tools/find_dead_air.py --audio`).
- `--condition_on_previous_text False` stops it from repeating a line over and over on long files.
- Names and product words come out wrong ("chat GBT"). Put them in the prompt to fix the spelling.
- `turbo` (large-v3-turbo) is what the project used. `small` is much faster for a first look.

License: MIT.
