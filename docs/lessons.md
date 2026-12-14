# What went wrong, and what fixed it

Everything here happened while making the video. Most of it came from watching a version and writing down what was off. If you're an agent, these are the mistakes worth checking for before the person has to point them out.

## Cutting the talking

**Words got clipped at the cuts.** Whisper's word times can be off by a tenth of a second, and sometimes a word "starts" seconds before it's said. Cuts made on those times alone cut off the ends of words, and lines sounded like hard cuts. What fixed it: move each cut to where the sound really stops (the audio level, not the transcript), then keep a little air: about 0.08 s before the first word of a line and 0.2 s after the last. `tools/find_dead_air.py --audio` does this.

**Repeats survived.** I said "GPT" three times in a row while fumbling a line, and the transcript only had it once. By default Whisper cleans up stumbles. Giving it a prompt full of "um", "I- I" and "the the" makes it write them down. Some I still had to catch by ear, like saying "get you there" twice and "flip back" twice. Checking the render's own transcript for the same words twice within a few seconds (`tools/check_cut.py --words`) finds these before the person has to.

**Two cut pieces overlapped and replayed a word.** When two kept pieces from the same take overlap, a word plays twice. Split any overlap at its quietest point.

**Speed.** I talk slowly on camera, so my talking played at 1.2x, with the pitch kept the same. That number was right for me. Someone else might need 1.05x, or nothing; viewers of my previous video complained about speed-ups. How to judge it is in [deep/speech-cutting.md](deep/speech-cutting.md#speed-control-for-slow-talkers).

## Sound

**Clip audio played under my voice.** When a clip went under my talking, its own sound came with it: my voice from the clip saying a different line, under the line I was saying. It sounds like a mistake, because it is one. Clips under talking are muted. To check, take the finished mix, subtract the voice track, and listen to (or transcribe) what's left while I'm talking. Anything that's speech is a leak.

**Silence sounded broken.** Title screens and transitions with no sound at all felt dead. The fix was the court's own background sound, cut from the pauses in my footage and looped quietly under the gaps.

**My voice was quieter than the clips.** Each line was leveled against the others (gently, a few dB at most, the same gain for a whole line so nothing jumps mid-sentence), the voice track set to about -16 LUFS, and the final mix to -14 LUFS for YouTube. Clips never play louder than the voice.

**DeepFilterNet was great on one problem and bad on another.** It removed the scratching from my mic rubbing on my chain while leaving my voice alone. On a re-recorded line from my phone indoors, it made me sound tinny, "like a tin can." For that line a light touch worked better: matching the phone recording's tone to the outdoor mic, at about half strength, plus the court's background sound under it.

**Beeps at the word's own loudness.** A beep at a fixed volume either blasts or disappears. Measured from the word itself, it sits where the word was.

## What's on screen

**Show the problem before the fix.** The video said the agents added bad zooms, but never showed the zooms long enough to see why they were bad. A viewer can't care about a fix to something they didn't see.

**Let things finish.** Animations were cut before they landed, clips ended early, and my lines got cut while I was still talking. Clips I showed as examples play in full with their real sound (ball bounces, my voice in them), unless I'm talking over them.

**One thing at a time.** Animations shuffled past too fast to see any of them. Each one gets enough time to be understood once.

**Text follows what's being said.** Labels and text on screen match what I'm saying at that moment. A prompt I read out loud is fully on screen before I start reading it, with the words I haven't said yet blurred and each word sharpening as I say it.

**No face-down reading.** Shots of me looking down at my phone to read a prompt looked like reading a script. Those got covered by the prompt itself and what it made.

**Lazy visuals get cut, not polished.** Circles drawn through my body, a cheesy zoom, a crowd where people clip through each other. If it isn't clean, take it out.

**Don't add what wasn't asked for.** An agent put slow zooms on every shot. I never asked for them, and they came out.

**Flash cuts.** A cut to me for five frames and straight back was "super super jarring." Any shot under about 0.4 s between two cuts gets a look.

## Faces and privacy

**A blur missed a frame.** My little brother's face was blurred everywhere, except for about one frame at a cut where the detector lost him, and the back of his head on another cut. Checking stills would never catch it. What caught it was checking the blur against his tracked head on every one of the 3,173 tracked frames, then looking at the flagged ones. Anything that must be blurred is checked on every frame, especially where a person enters, leaves, turns away, or a cut happens. `tools/blur_faces.py` fills gaps and lists every frame it had to guess.

**Screen recordings show private things.** Chat names in a recording of the Claude app were blurred line by line. One recording had a personal notification in it, and that stretch was never used.

## Asking

**Vague asks gave weak first tries.** "The magnum opus that rivals Pixar" with no direction got one of the worst results in the project. Saying exactly what was wrong ("the ball goes backwards in the air… it should follow the arc, slow down, go straight up on a trail, off frame") got exactly that. A vague ask is a fine start. The exact feedback after it is what makes it good.

**Push past "maybe it's not possible."** The best shots came from asks that seemed past what the agent could do. It said so, I pushed, and it found a way.

**Feedback written down beats feedback remembered.** Halfway through, I asked for my raw notes to be written into a file and turned into a checklist, with the patterns (clip audio, early cuts, silence, flash cuts, loudness) checked over the whole video every time, not only at the times I mentioned.

**Reviewers can pull away from what you asked for.** A second model grading versions helped catch mistakes and pick between options. Later, review rounds started suggesting changes I didn't want, and I stopped them. The person's words come first.

## Rendering

**4K takes hours.** On a laptop, a 4K render of the full video took hours, and the 3D shots far longer. The Madison Square Garden shot was rendered on three rented cloud GPUs to make it in time. Knowing the render time early is what keeps a deadline.

**Long renders crashed.** Big renders ran out of memory partway through. Rendering in chunks of about 600 frames, each saved as its own finished file, meant a crash or a dead battery only cost one chunk. Each chunk's frame count was checked before joining.

**Sound drifted from picture.** Over many cuts, tiny differences between a piece's picture length and sound length added up; one render was 5 frames off by 2:16. Every piece is snapped to whole frames and its sound trimmed to exactly that length.

**Colors broke when joining pieces.** Pieces encoded with different settings were joined without re-encoding, and the colors went wrong: a violet sky and a yellow ball. Every piece of a join is made with the same encoder settings.

**iPhone HDR looks wrong next to everything else.** iPhone video is HDR (HLG). Treated as normal video it looks flat and gray, and it doesn't match graphics made in normal colors. Everything was converted to SDR first, with a color table learned from Apple's own conversion ([tools/iphone-hdr.md](tools/iphone-hdr.md)).

**3D renders changed between frames.** When a shot was rendered on several machines, the fans in the seats were different from one frame to the next. A check that compares each frame with its neighbors caught it.
