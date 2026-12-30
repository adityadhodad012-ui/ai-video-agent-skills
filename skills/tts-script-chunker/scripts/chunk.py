#!/usr/bin/env python3
"""Sentence-aware TTS script chunker (stdlib only).

Splits a narration script into chunks under a character limit without
cutting mid-sentence. Handles Hindi danda, decimals, common
abbreviations, and ellipses. A single sentence longer than the limit
is cut at clause boundaries, then word boundaries.

Usage:
    python3 chunk.py script.txt --limit 1000 --wpm 140 [--out-dir chunks/]
"""
import argparse, json, pathlib, re, sys

ABBREV = {"dr", "mr", "mrs", "ms", "st", "prof", "sr", "jr", "vs",
          "etc", "e.g", "i.e", "approx", "fig", "no"}
ENDERS = ".!?\u0964"  # . ! ? and Hindi danda

def split_sentences(text):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    sentences, start, i, n = [], 0, 0, len(text)
    while i < n:
        ch = text[i]
        if ch in ENDERS:
            # Ellipsis: consume the run, it is a pause not an end.
            if ch == "." and text[i:i+3] == "...":
                i += 3
                continue
            # Decimal point between digits.
            if ch == "." and 0 < i < n - 1 and text[i-1].isdigit() and text[i+1].isdigit():
                i += 1
                continue
            # Abbreviation before the dot.
            if ch == ".":
                word = re.search(r"([A-Za-z]+(?:\.[A-Za-z]+)?)$", text[:i])
                if word and word.group(1).lower() in ABBREV:
                    i += 1
                    continue
            # End only if followed by space/end (closing quotes allowed).
            j = i + 1
            while j < n and text[j] in "\"'\u201d\u2019)":
                j += 1
            if j >= n or text[j] == " ":
                sentences.append(text[start:j].strip())
                start = j
                i = j
                continue
        i += 1
    tail = text[start:].strip()
    if tail:
        sentences.append(tail)
    return [s for s in sentences if s]

def _cut_long(sentence, limit):
    """Cut one over-limit sentence at clause, then word, boundaries."""
    parts = []
    rest = sentence
    while len(rest) > limit:
        window = rest[:limit + 1]
        cut = max(window.rfind(c) for c in ",;:\u2014-")
        if cut < limit // 3:  # clause too early; fall back to words
            cut = window.rfind(" ")
        if cut <= 0:
            cut = limit
            parts.append(rest[:cut].strip())
            rest = rest[cut:].strip()
        else:
            parts.append(rest[:cut + 1].strip())
            rest = rest[cut + 1:].strip()
    if rest:
        parts.append(rest)
    return parts

def chunk_text(text, limit=1000, wpm=150):
    if limit < 20:
        raise ValueError("limit must be at least 20 characters")
    if wpm <= 0:
        raise ValueError("wpm must be positive")
    units = []
    for s in split_sentences(text):
        units.extend(_cut_long(s, limit) if len(s) > limit else [s])
    chunks, current = [], ""
    for unit in units:
        candidate = unit if not current else current + " " + unit
        if len(candidate) <= limit:
            current = candidate
        else:
            chunks.append(current)
            current = unit
    if current:
        chunks.append(current)
    return [{
        "index": i + 1,
        "chars": len(c),
        "words": len(c.split()),
        "est_seconds": round(len(c.split()) / wpm * 60, 1),
        "text": c,
    } for i, c in enumerate(chunks)]

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("script", help="UTF-8 script file, or - for stdin")
    p.add_argument("--limit", type=int, default=1000)
    p.add_argument("--wpm", type=float, default=150)
    p.add_argument("--out-dir", default=None)
    a = p.parse_args(argv)
    text = sys.stdin.read() if a.script == "-" else pathlib.Path(a.script).read_text(encoding="utf-8")
    chunks = chunk_text(text, a.limit, a.wpm)
    if a.out_dir:
        out = pathlib.Path(a.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        for c in chunks:
            (out / f"chunk_{c['index']:03d}.txt").write_text(c["text"] + "\n", encoding="utf-8")
    print(json.dumps({
        "chunks": len(chunks),
        "total_chars": sum(c["chars"] for c in chunks),
        "total_est_seconds": round(sum(c["est_seconds"] for c in chunks), 1),
        "limit": a.limit, "wpm": a.wpm, "items": chunks,
    }, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
