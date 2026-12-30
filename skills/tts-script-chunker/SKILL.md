---
name: tts-script-chunker
description: Split a long narration script into sentence-aware chunks that fit TTS character limits, with per-chunk duration estimates. Use when a script is too long for one TTS request or naive splitting cuts mid-sentence.
---

# TTS Script Chunker

## The problem this prevents

TTS APIs cap each request (often 500-5000 characters). Splitting by raw
character count cuts mid-sentence and mid-word, so the voice changes
pace at every join and long-form narration sounds stitched. Splitting
by paragraph fails when one paragraph is longer than the limit.

## Rules

- **Never cut inside a sentence** unless the sentence alone exceeds the
  limit; then cut at a clause boundary (comma, semicolon, dash) first,
  and only at a word boundary as a last resort.
- **Hindi sentences end with the danda** as well as `.`, `!`, `?`.
  Decimals (`3.5`), abbreviations (`Dr.`, `e.g.`), and ellipses are not
  sentence ends.
- **Keep chunks near the limit, not tiny:** many small requests cost
  more and multiply the audible joins. Fill each chunk greedily.
- **Estimate duration before synthesis** (words per minute, default
  150; Hindi narration is often 130-150) so total runtime and cost are
  known before paying for synthesis.
- Preserve the original text exactly: joining the chunks with a single
  space must reproduce the script with whitespace normalized.

## Workflow

1. Run `scripts/chunk.py script.txt --limit 1000 --wpm 140` to print a
   JSON report: chunk count, per-chunk characters, words, estimated
   seconds, and the chunk texts.
2. Add `--out-dir chunks/` to also write `chunk_001.txt`, ... files
   ready to send one per TTS request, in order.
3. Synthesize chunks in order and concatenate the audio; joins land on
   sentence pauses, so no crossfade is needed.
