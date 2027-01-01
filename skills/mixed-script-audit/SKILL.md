---
name: mixed-script-audit
description: Audit Hinglish text that mixes Devanagari and Latin script before TTS narration or caption burn-in — per-line script ratios, stray minority-script words, invisible zero-width paste junk, and Latin tokens hiding inside Devanagari lines. Use when a Hindi/Hinglish script, subtitle file, or description mixes scripts and TTS pronunciation or caption search must stay consistent.
---

# Mixed-Script Audit

## The problem this prevents

Hinglish creators mix Devanagari and Latin on purpose — but unplanned
mixing is what breaks production. A Hindi TTS voice reads a Latin word
with English pronunciation mid-sentence. Caption search misses a term
written in Devanagari on one line and Latin on the next. Text pasted from
chat apps carries invisible zero-width characters that survive into
subtitles and filenames. Eyeballing a long script catches none of this
reliably; counting does.

## Rules

- **Pick one home script per deliverable.** TTS narration script: the
  script the voice reads best (usually Devanagari for Hindi voices).
  Captions/descriptions: whichever the audience searches in. Mixing is a
  decision, not an accident.
- **Proper nouns and tech terms may stay Latin** (YouTube, iPhone, AI) —
  but the same term must be spelled the same way every time. One spelling
  per term across the whole script.
- **A minority-script word inside a line is a flag, not always an error.**
  Review each flagged line: deliberate term, or paste accident?
- **Zero-width characters are always junk.** Strip them; they break
  search, sorting, and some TTS engines, and nobody typed them on purpose.
- **Audit before TTS and before caption burn-in**, not after. Fixing text
  is free; regenerating voice or re-rendering video is not.
- **Numbers are their own axis** — digit style (500 vs ५०० vs words) is
  handled by the hindi-tts-script-prep skill; this audit only reports
  digit counts so you notice a mix.

## Workflow

1. Run the audit on the script/subtitle text:

   ```bash
   python3 scripts/script_audit.py script.txt
   ```

   It reports total Devanagari/Latin counts and ratios, every mixed or
   stray line with its counts, lines containing zero-width characters,
   and the Latin tokens found inside mostly-Devanagari lines (the usual
   transliteration candidates). Exit code 1 means review needed.

2. For machine-readable output (CI, agent pipelines):

   ```bash
   python3 scripts/script_audit.py script.txt --json
   ```

3. Fix flagged lines deliberately: transliterate stray Latin words into
   the home script, or whitelist a term by using it consistently.
   `--minority 0.2` raises the bar so only heavily mixed lines flag —
   useful for intentionally Hinglish captions.

4. Re-run until exit 0, or until every remaining flag is a term you chose
   on purpose. Then hand the text to TTS prep / caption styling.
