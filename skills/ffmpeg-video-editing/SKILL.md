---
name: ffmpeg-video-editing
description: Edit video with ffmpeg safely — probe media first, then trim, concat, compress, extract thumbnails, normalize loudness, or reframe to vertical without breaking audio sync or aspect ratio. Use when editing, trimming, converting, or probing any video/audio file with ffmpeg.
---

# ffmpeg Video Editing

## Rules (in order)

1. **Probe before you edit.** Never guess resolution, fps, codecs, or
   duration. Run `scripts/probe.py <file>` (ffprobe wrapper) first.
2. **Never overwrite the input.** Write to a new filename; compare after.
3. **No shell strings.** Build commands as argument lists; quote paths.
4. **Verify the output** by probing it again: duration, streams, size.

## Recipes

Trim (accurate, re-encode — use when sync matters):

```bash
ffmpeg -i input.mp4 -ss 00:00:05 -to 00:00:35 -c:v libx264 -c:a aac output.mp4
```

Fast trim (keyframe cut, may start slightly early — say so to the user):

```bash
ffmpeg -ss 00:00:05 -to 00:00:35 -i input.mp4 -c copy output.mp4
```

Compress for upload (CRF 23 is a sane default; lower = bigger/better):

```bash
ffmpeg -i input.mp4 -c:v libx264 -crf 23 -preset medium -c:a aac -b:a 128k output.mp4
```

Normalize loudness (YouTube-style target, single pass):

```bash
ffmpeg -i input.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11 -c:v copy output.mp4
```

Vertical 9:16 without stretching (pad, never distort):

```bash
ffmpeg -i input.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1" -c:a copy output.mp4
```

Extract a thumbnail frame:

```bash
ffmpeg -ss 00:00:03 -i input.mp4 -frames:v 1 -q:v 2 thumb.jpg
```

Concat same-codec clips (list file, one `file 'path'` per line):

```bash
ffmpeg -f concat -safe 0 -i list.txt -c copy output.mp4
```

## QC checklist before reporting done

- [ ] Output duration matches the request (±0.5s)
- [ ] Audio stream present (unless removal was requested)
- [ ] Aspect ratio unchanged unless reframing was requested
- [ ] File size sane (not 0 bytes, not 10x the input without reason)
