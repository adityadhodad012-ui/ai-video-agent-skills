#!/usr/bin/env python3
"""Audit mixed Devanagari/Latin (Hinglish) text before TTS or captions.

Mixed-script text is normal for Hinglish creators, but *unplanned* mixing
breaks things: a TTS voice switches pronunciation mid-sentence, caption
search misses words written in the other script, and the same term appears
in Devanagari on one line and Latin on the next. This tool measures the
script mix per line, flags lines where a minority script sneaks in, finds
invisible zero-width characters pasted from chat apps, and lists the Latin
tokens inside mostly-Devanagari text (the usual transliteration candidates).

Stdlib only. Usage:
    python3 script_audit.py script.txt [--json] [--minority 0.1]
    cat script.txt | python3 script_audit.py --json

Exit code 1 when any line is flagged, 0 when the mix looks deliberate.
"""
import argparse
import collections
import json
import re
import sys

ZERO_WIDTH = "\u200b\u200c\u200d\u200e\u200f\ufeff"
LATIN_TOKEN = re.compile(r"[A-Za-z][A-Za-z'-]*")


def classify(ch):
    o = ord(ch)
    if 0x0900 <= o <= 0x097F:  # Devanagari block (incl. its digits/danda)
        return "devanagari"
    if ch.isascii() and ch.isalpha():
        return "latin"
    if 0x00C0 <= o <= 0x024F:  # Latin Extended
        return "latin"
    if ch.isdigit():
        return "digit"
    return "other"


def line_counts(line):
    counts = collections.Counter(classify(c) for c in line if not c.isspace())
    return {k: counts.get(k, 0) for k in ("devanagari", "latin", "digit", "other")}


def analyze(text, minority=0.10):
    """Return a report dict. A line is 'mixed' when both scripts appear and
    the minority script is at least `minority` of the letters and >= 2 chars
    (a single stray letter is reported as 'stray', not 'mixed')."""
    if not 0 < minority < 0.5:
        raise ValueError("minority must be between 0 and 0.5")
    totals = collections.Counter()
    flagged = []
    latin_tokens = collections.Counter()
    zero_width_lines = []
    for i, line in enumerate(text.splitlines(), 1):
        counts = line_counts(line)
        totals.update(counts)
        if any(c in ZERO_WIDTH for c in line):
            zero_width_lines.append(i)
        dev, lat = counts["devanagari"], counts["latin"]
        letters = dev + lat
        if letters == 0:
            continue
        if dev and lat:
            small = min(dev, lat)
            kind = "mixed" if small >= 2 and small / letters >= minority else "stray"
            flagged.append({
                "line": i, "kind": kind,
                "devanagari": dev, "latin": lat,
                "minority_ratio": round(small / letters, 3),
                "text": line.strip()[:120],
            })
        # Latin words inside a Devanagari-bearing line are the ones a Hindi
        # TTS voice will mispronounce and caption search will miss.
        if dev > 0:
            latin_tokens.update(t.lower() for t in LATIN_TOKEN.findall(line))
    letters = totals["devanagari"] + totals["latin"]
    return {
        "totals": {k: totals.get(k, 0)
                   for k in ("devanagari", "latin", "digit", "other")},
        "devanagari_ratio": round(totals["devanagari"] / letters, 3) if letters else 0.0,
        "latin_ratio": round(totals["latin"] / letters, 3) if letters else 0.0,
        "flagged_lines": flagged,
        "zero_width_lines": zero_width_lines,
        "latin_tokens_in_devanagari_lines": dict(latin_tokens.most_common()),
        "ok": not flagged and not zero_width_lines,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="*", help="text files (default: stdin)")
    p.add_argument("--json", action="store_true", help="print JSON report")
    p.add_argument("--minority", type=float, default=0.10,
                   help="minority-script ratio that counts as mixed (default 0.10)")
    args = p.parse_args(argv)
    if args.files:
        text = "\n".join(open(f, encoding="utf-8").read() for f in args.files)
    else:
        text = sys.stdin.read()
    report = analyze(text, minority=args.minority)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        t = report["totals"]
        print(f"devanagari {t['devanagari']} ({report['devanagari_ratio']:.0%}) · "
              f"latin {t['latin']} ({report['latin_ratio']:.0%}) · digits {t['digit']}")
        for f in report["flagged_lines"]:
            print(f"line {f['line']}: {f['kind']} "
                  f"(dev {f['devanagari']} / latin {f['latin']}) {f['text']}")
        for n in report["zero_width_lines"]:
            print(f"line {n}: zero-width characters (invisible paste junk)")
        if report["latin_tokens_in_devanagari_lines"]:
            toks = ", ".join(report["latin_tokens_in_devanagari_lines"])
            print(f"latin tokens in Devanagari lines: {toks}")
        print("OK — script mix looks deliberate" if report["ok"]
              else "FIX — review flagged lines before TTS/captions")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
