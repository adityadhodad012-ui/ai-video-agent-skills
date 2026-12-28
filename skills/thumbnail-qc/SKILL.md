---
name: thumbnail-qc
description: Quality-check a YouTube thumbnail image before upload — dimensions, file size, format, and legibility at small sizes. Use when a thumbnail is created, resized, or about to be uploaded.
---

# Thumbnail QC

## The problem this prevents

Thumbnails are judged at postage-stamp size on a phone feed, but they are
usually reviewed full-screen on a monitor. Text that looks fine large is
unreadable small, and a wrong-size or overweight file gets rejected or
mangled by the upload.

## Mechanical checks (run the script)

```bash
python3 scripts/thumbnail_check.py thumb.jpg
```

- Size exactly 1280x720 (16:9) for standard videos
- File under 2 MB, JPG or PNG
- Not accidentally a screenshot with letterbox bars

## Human/agent visual checks

- [ ] Readable at 10% zoom — simulate the phone feed, not the monitor
- [ ] Maximum 3-4 words of text; one clear subject/focal point
- [ ] High contrast between subject, text, and background
- [ ] Nothing important in the bottom-right corner (duration badge sits there)
- [ ] Spelling checked character by character — generated text often is not
- [ ] Face/subject not distorted; hands and eyes look natural

## Fix recipes

Resize/crop to 1280x720 without stretching:

```bash
ffmpeg -i in.png -vf "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720" -q:v 2 thumb.jpg
```
