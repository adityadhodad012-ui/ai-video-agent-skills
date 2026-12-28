#!/usr/bin/env python3
"""Flag Shorts-caption problems in an SRT file: long lines, overlaps, fast cues."""
import re, sys

TS = re.compile(r"(\d+):(\d+):(\d+),(\d+)\s+-->\s+(\d+):(\d+):(\d+),(\d+)")

def _secs(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

def parse(text):
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        m = next((TS.search(l) for l in lines if "-->" in l), None)
        if not m:
            continue
        body = [l for l in lines if "-->" not in l and not l.strip().isdigit()]
        cues.append((_secs(*m.groups()[:4]), _secs(*m.groups()[4:]), body))
    return cues

def check(text, max_chars=32, max_cps=17):
    problems, prev_end = [], None
    for i, (start, end, body) in enumerate(parse(text), 1):
        joined = " ".join(body)
        if not joined.strip():
            problems.append(f"cue {i}: empty")
        for line in body:
            if len(line) > max_chars:
                problems.append(f"cue {i}: line {len(line)} chars (max {max_chars}): {line!r}")
        if len(body) > 2:
            problems.append(f"cue {i}: {len(body)} lines (max 2)")
        if prev_end is not None and start < prev_end:
            problems.append(f"cue {i}: overlaps previous cue")
        dur = end - start
        if dur < 0.8:
            problems.append(f"cue {i}: duration {dur:.2f}s (min 0.8s)")
        elif len(joined) / dur > max_cps:
            problems.append(f"cue {i}: {len(joined)/dur:.0f} chars/sec (max {max_cps})")
        prev_end = end
    return problems

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: srt_check.py <captions.srt>")
    issues = check(open(sys.argv[1], encoding="utf-8").read())
    print("\n".join(issues) if issues else "OK: no caption problems found")
    sys.exit(1 if issues else 0)
