#!/usr/bin/env python3
"""Check a thumbnail: dimensions (PNG/JPEG header), format, file size."""
import os, struct, sys

def png_size(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return struct.unpack(">II", data[16:24])
    return None

def jpeg_size(data):
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1; continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return (w, h)
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + length
    return None

def check(path, want=(1280, 720), max_mb=2.0):
    data = open(path, "rb").read()
    size = png_size(data) or jpeg_size(data)
    problems = []
    if size is None:
        problems.append("not a readable PNG or JPEG")
    elif size != want:
        problems.append(f"dimensions {size[0]}x{size[1]} (want {want[0]}x{want[1]})")
    mb = len(data) / 1e6
    if mb > max_mb:
        problems.append(f"file {mb:.2f} MB (max {max_mb} MB)")
    return problems

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: thumbnail_check.py <thumb.jpg|thumb.png>")
    issues = check(sys.argv[1])
    print("\n".join(issues) if issues else "OK: thumbnail passes mechanical checks")
    sys.exit(1 if issues else 0)
