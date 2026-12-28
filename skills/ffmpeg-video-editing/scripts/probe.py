#!/usr/bin/env python3
"""Probe a media file with ffprobe and print a short summary."""
import json, subprocess, sys

def probe(path):
    cmd = ["ffprobe", "-v", "quiet", "-print_format", "json",
           "-show_format", "-show_streams", path]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)

def summarize(data):
    fmt = data.get("format", {})
    lines = [f"duration: {float(fmt.get('duration', 0)):.2f}s",
             f"size: {int(fmt.get('size', 0)) / 1e6:.2f} MB"]
    for s in data.get("streams", []):
        if s.get("codec_type") == "video":
            lines.append(f"video: {s.get('codec_name')} {s.get('width')}x{s.get('height')}")
        elif s.get("codec_type") == "audio":
            lines.append(f"audio: {s.get('codec_name')} {s.get('channels')}ch {s.get('sample_rate')}Hz")
    return "\n".join(lines)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: probe.py <media-file>")
    print(summarize(probe(sys.argv[1])))
