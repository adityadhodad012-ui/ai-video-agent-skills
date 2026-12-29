---
name: hindi-tts-script-prep
description: Prepare Hindi or Hinglish narration text for text-to-speech — numbers, punctuation, abbreviations, and mixed-script cleanup so the voice pronounces it naturally. Use when preparing any Hindi/Hinglish script before sending it to a TTS engine.
---

# Hindi TTS Script Prep

## The problem this prevents

TTS engines read exactly what is written. Digits get read in English or
skipped, missing punctuation removes every pause, abbreviations are
spelled out letter by letter, and stray Latin words inside Devanagari
sentences switch the voice mid-line. The fix is text prep, not a new voice.

## Rules

- **Numbers:** write small numbers as Hindi words (पाँच, दस, सौ). Keep
  years and large round figures consistent with how a person would say them.
- **Punctuation is breathing:** end sentences with । or `.`, put commas
  where the narrator should pause. One idea per sentence.
- **Expand symbols:** `%` → प्रतिशत, `₹` → रुपये, `&` → और, `+` → प्लस.
- **Abbreviations:** spell out or write the spoken form (e.g. `Dr.` → डॉक्टर).
- **One script per sentence** where possible. If an English term must stay
  (product names, technical terms), keep it — but check the voice handles it.
- Remove stage directions, brackets, emojis, and markdown before synthesis.
- Keep sentences under ~25 words; long sentences flatten delivery.

## Workflow

1. Run `scripts/normalize.py script.txt > script.tts.txt`
   (expands symbols, fixes punctuation spacing, converts small numbers).
2. Read the output once aloud or scan for mixed-script lines.
3. Send to TTS in paragraph-sized chunks, not one giant block.
