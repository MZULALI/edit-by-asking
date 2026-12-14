# Remotion

Deep dive: [code-layouts](../deep/code-layouts.md) (timed graphics with or without Remotion); [chunked-rendering](../deep/chunked-rendering.md) (long renders).

A free framework for making video with code (React). Every frame is a web page drawn at a point in time.

## When it helps

Layouts, labels, captions, split screens and on-screen text that have to be timed to words. Because it's code, "make the label come in when I say GPT" becomes a time in a file, and the same input renders the same video every time. You don't need it to edit a video; FFmpeg alone does cuts, text and overlays. It earns its place when there are a lot of graphics.

## Install

Needs [Node.js](https://nodejs.org) (macOS: `brew install node`; Windows: `winget install OpenJS.NodeJS.LTS`; Linux: your package manager or nodejs.org). Then, in a new folder:

```sh
npx create-video@latest        # pick the blank template
npx remotion studio            # preview in the browser
npx remotion render <CompositionId> out.mp4
```

Free for individuals and small companies; larger companies need a license ([remotion.dev/license](https://www.remotion.dev/license)).

## How it was used in my video

This video's layouts, labels and on-screen text were built in Remotion and timed to my words from the Whisper transcript: the split view of the two agents' edits with the original between them, the scoreboard-style clock counting the clip down from 12 minutes, the tool cards, and the message cards for every prompt I read out. Each prompt card is fully on screen before I start reading. Words I haven't said yet are blurred, the next few are a little less blurred, and each word sharpens as I say it.

## Example

A caption where each word sharpens when it's said (a cut-down version of the project's message card). `wordTimes` are seconds from the start of the sequence, from the transcript:

```tsx
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';

export const SaidWords: React.FC<{text: string; wordTimes: number[]}> = ({text, wordTimes}) => {
  const t = useCurrentFrame() / useVideoConfig().fps;
  const words = text.split(/\s+/);
  const next = wordTimes.findIndex((w) => w > t);            // first word not said yet
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <div style={{maxWidth: 1600, fontSize: 80, fontWeight: 700, color: 'white', lineHeight: 1.25}}>
        {words.map((w, i) => {
          const ahead = next === -1 || i < next ? 0 : i - next + 1;   // 0 = said
          const blur = ahead === 0 ? 0 : Math.min(2 + ahead * 2, 10);  // the next few words are less blurred
          return <span key={i} style={{filter: `blur(${blur}px)`, opacity: ahead === 0 ? 1 : 0.75}}>{w} </span>;
        })}
      </div>
    </AbsoluteFill>
  );
};
```

## Gotchas

- 4K renders are slow and memory-hungry. Render in chunks with lower concurrency.
- `npx remotion bundle --out-dir` copies the whole media folder (tens of GB here). Bundle once with the media linked.
- Text that appears while it's being read looks late.

Costs, settings and a lighter way to draw timed graphics without a browser: [../deep/code-layouts.md](../deep/code-layouts.md).

License: Remotion License (free for individuals and small teams).
