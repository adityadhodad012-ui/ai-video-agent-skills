---
name: audio-loudness-qc
description: Measure and fix loudness jumps between clips with ffmpeg loudnorm two-pass normalization to a platform target (-14 LUFS YouTube, -16 podcast), checking true-peak headroom before applying gain. Use when clips from different sources have uneven volume, audio is too quiet/loud after upload, or before stitching multi-source video.
---

# Audio Loudness QC

## The problem this prevents

Clips from different sources — camera, screen recording, AI voice, music
bed — land at wildly different volumes. Stitched raw, the viewer reaches
for the volume button at every cut. Agents make it worse by guessing a
`volume=` value, or by normalizing peaks instead of perceived loudness,
or by boosting a quiet clip until its peaks clip. Platforms also turn
loud uploads down to their own target, so "louder" never wins.

## Rules

- **Measure, never guess.** Loudness decisions come from a loudnorm
  measurement pass, not from waveform eyeballing or a fixed dB bump.
- **Normalize integrated loudness (LUFS), not peaks.** Peak-normalizing
  leaves a compressed clip sounding far louder than a dynamic one.
- **One target for the whole video:** -14 LUFS for YouTube/Spotify/social
  video, -16 LUFS for podcasts, -23 LUFS for broadcast (EBU R128).
- **True peak ceiling -1 dBTP.** If the gain a clip needs would push its
  true peak past -1 dBTP, plain `volume=` is wrong — use two-pass
  loudnorm (linear mode with measured values) or a limiter.
- **Two-pass beats one-pass.** One-pass loudnorm resamples and can pump;
  feeding the measured values back (`measured_I`, `measured_TP`, ...) in
  linear mode is transparent when headroom allows.
- **Check the spread, not just each clip.** A set of clips spanning more
  than ~2 LU integrated loudness will jump audibly at the cuts even if
  every clip is "fine" alone.
- **Silence is a red flag, not a gain target.** A measurement near
  -70 LUFS usually means the wrong/no audio stream, not a quiet clip.
- **Normalize before stitching**, per clip, then verify the stitched
  file once more. Never overwrite originals.

## Workflow

1. Measure each clip (measurement pass, writes JSON to stderr):

   ```bash
   ffmpeg -i clip.mp4 -vn -af loudnorm=print_format=json -f null - 2> clip.loud.log
   ```

2. Judge the set mechanically:

   ```bash
   python3 scripts/loudness.py clip1.loud.log clip2.loud.log --platform youtube --commands
   ```

   The report gives per-clip integrated loudness, gain to target,
   true-peak headroom after gain, an action (`ok` / `gain` / `limit`),
   the loudness spread across clips, and — with `--commands` — the exact
   second-pass loudnorm filter for clips that need work. Exit code 1
   means something needs fixing; 0 means the set is already consistent.

3. Apply per clip, e.g.:

   ```bash
   ffmpeg -i clip.mp4 -af "<loudnorm_filter from the report>" -c:v copy clip.norm.mp4
   ```

   For a `gain` action a plain `volume=<gain_db>dB` is also safe; for a
   `limit` action it is not — use the loudnorm filter.

4. Re-measure the normalized clips and re-run the report until it exits
   0, then stitch. Spot-check start/middle/end by ear — loudness numbers
   do not catch a wrong stream, swapped channels, or distortion that was
   already in the source.
