# Versions

Keeping every version of the video, and what was asked for in each, so you can always go back.

## When it helps

From the first render on. People change their minds, and "the one from two versions ago was better" is a normal thing to say.

## Install

Two options. Either works.

- **v2.video.** A command-line tool and website made by my friend Riley Brown for exactly this. Not sponsored. It saves the code and text with git and the footage, music and renders in its own store, records the prompts behind each version, and shows any two versions side by side in the browser with timed comments. Get it from [v2.video](https://v2.video). It needs git and FFmpeg.
- **Numbered renders, plus git for the code.** `renders/v1.mp4`, `renders/v2.mp4`, … never overwritten, with a note of what was asked for in each. Git (`git-scm.com`; macOS `xcode-select --install`, Windows `winget install Git.Git`, Linux your package manager) can track the scripts and text, but not the footage: video files are too big for it.

## How it was used in my video

v2 saved every version and the prompts behind it, so I could flip back. The agent saved a version after each thing I asked for, with what changed and where in the video.

## Example

With v2, in the video's own folder:

```sh
v2 init                                        # once; also adds a section to AGENTS.md telling the agent how to use it
v2 save -m "dead air out, retakes out" --prompt "Clean the dead air or me repeating stuff."
v2 diff                                        # watch any version, compare two side by side, leave timed comments
v2 log                                         # every version and what changed
v2 restore v3                                  # go back to version 3 (saved as a new version, nothing is lost)
```

Without v2:

```sh
python tools/cut.py footage/IMG_0001.MOV work/IMG_0001.cuts.json renders/v2.mp4 --proxy
echo "v2: Clean the dead air or me repeating stuff." >> renders/NOTES.md
```

## Gotchas

- **Never overwrite a render.** The one you replace is the one they'll ask for.
- **Never change the original footage.** Every version can be remade from the originals plus the scripts.
- **Give each video its own folder** when using v2. `v2 init` tracks everything in the folder it runs in, and it refuses your home folder, Desktop, Documents and Downloads.
- **No keys in version notes.** Prompts and notes are uploaded to v2.video. If a message has a key or password in it, leave it out.
- `footage/`, `work/` and `renders/` are in this repo's `.gitignore`, so git never tries to store video.
