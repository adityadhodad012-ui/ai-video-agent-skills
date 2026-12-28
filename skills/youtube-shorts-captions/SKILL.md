---
name: youtube-shorts-captions
description: Create and fix captions/subtitles for YouTube Shorts and other 9:16 vertical video — timing, line length, reading speed, and safe-area placement. Use when writing, converting, or cleaning SRT/VTT captions for vertical video.
---

# YouTube Shorts Captions

## The problem this prevents

Captions made for landscape video fail on a phone: lines run off-screen,
text sits under the Shorts UI (title, buttons), and cues flash faster
than anyone can read. Viewers watch muted — bad captions = skipped video.

## Rules

- **Max 32 characters per line, max 2 lines per cue.** Shorter is better.
- **Minimum cue duration 0.8s**; reading speed under ~17 characters/second.
- **No overlapping cues.** A cue ends before the next one starts.
- **Safe area:** keep captions in the middle-lower third, never the bottom
  15% (Shorts title/buttons live there) and never the right edge (action rail).
- One idea per cue. Break on phrase boundaries, not mid-phrase.
- Numbers as digits in captions (`500`, not `five hundred`) — faster to scan.
- Hindi/Hinglish: keep the script the audience reads; do not mix
  Devanagari and Latin inside one cue unless the speaker code-switches.

## Workflow

1. Get or draft the transcript with timestamps (SRT).
2. Run `scripts/srt_check.py captions.srt` — it flags long lines,
   overlaps, too-fast cues, and empty cues.
3. Fix every flag; re-run until clean.
4. Burn in only if asked; otherwise deliver the `.srt` sidecar.
   Burn-in example (bottom margin raised for the Shorts UI):

```bash
ffmpeg -i short.mp4 -vf "subtitles=captions.srt:force_style='FontSize=18,MarginV=120,Alignment=2'" -c:a copy out.mp4
```
