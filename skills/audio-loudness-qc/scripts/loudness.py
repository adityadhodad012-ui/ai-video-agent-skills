#!/usr/bin/env python3
"""Loudness QC for multi-clip video/audio (stdlib only).

Problem: clips from different sources (camera, screen recording, AI voice,
music bed) land at wildly different volumes. Viewers reach for the volume
button at every cut, and platforms turn loud uploads down anyway.

This tool works on the JSON that ffmpeg's loudnorm filter prints in its
measurement pass, so the numbers come from a real measurement, not a guess:

    ffmpeg -i clip.mp4 -vn -af loudnorm=print_format=json -f null - 2> loud.log

Save the trailing JSON block per clip, then:

    python3 loudness.py clip1.json clip2.json --target -14

It reports, per clip: integrated loudness, gain needed to hit the target,
true-peak headroom after that gain, and whether plain gain is safe or a
limiter / two-pass loudnorm is required. With several clips it also reports
the loudness spread across the set -- the jump a viewer actually hears.

Targets: YouTube / Spotify / most social video normalize near -14 LUFS;
podcasts commonly use -16 LUFS (stereo). True peak ceiling: -1 dBTP.
"""
import argparse, json, pathlib, re, sys

TARGETS = {"youtube": -14.0, "spotify": -14.0, "podcast": -16.0,
           "broadcast": -23.0}
TRUE_PEAK_CEILING = -1.0  # dBTP
TOLERANCE = 0.5            # LU; inside this, leave the clip alone
SPREAD_WARN = 2.0          # LU between quietest and loudest clip


def parse_measurement(text):
    """Extract a loudnorm measurement dict from JSON or an ffmpeg log.

    Accepts a bare JSON object, or a full ffmpeg stderr log whose last
    JSON block is the loudnorm report. Raises ValueError otherwise.
    """
    candidates = []
    stripped = text.strip()
    if stripped.startswith("{"):
        candidates.append(stripped)
    # Every {...} block in a log; the loudnorm report is the last one
    # that carries input_i.
    for m in re.finditer(r"\{[^{}]*\}", text, re.S):
        candidates.append(m.group(0))
    for cand in reversed(candidates):
        try:
            data = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "input_i" in data:
            return data
    raise ValueError("no loudnorm measurement (input_i) found")


def _f(data, key):
    try:
        return float(data[key])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"measurement missing numeric '{key}'")


def assess(name, data, target=-14.0):
    """Judge one measured clip against a loudness target."""
    integrated = _f(data, "input_i")
    true_peak = _f(data, "input_tp")
    lra = float(data.get("input_lra", 0) or 0)
    gain = round(target - integrated, 2)
    peak_after = round(true_peak + gain, 2)
    problems = []
    if integrated <= -70:
        problems.append("silence or near-silence measured; check the "
                        "audio stream before normalizing")
    if abs(gain) <= TOLERANCE:
        action = "ok"
    elif peak_after <= TRUE_PEAK_CEILING:
        action = "gain"
    else:
        action = "limit"
        problems.append(
            f"plain gain of {gain:+.1f} dB would push true peak to "
            f"{peak_after:.1f} dBTP (ceiling {TRUE_PEAK_CEILING:.0f}); "
            "use two-pass loudnorm or a limiter, not volume alone")
    if true_peak > TRUE_PEAK_CEILING:
        problems.append(
            f"true peak already {true_peak:.1f} dBTP, above the "
            f"{TRUE_PEAK_CEILING:.0f} dBTP ceiling; expect clipping on "
            "lossy re-encode")
    if lra > 20:
        problems.append(
            f"loudness range {lra:.1f} LU is very wide; quiet parts will "
            "stay hard to hear after normalization -- consider compression")
    return {"clip": name, "integrated_lufs": integrated,
            "true_peak_dbtp": true_peak, "lra_lu": lra,
            "gain_db": gain, "peak_after_gain_dbtp": peak_after,
            "action": action, "problems": problems}


def two_pass_command(clip, data, target=-14.0):
    """Second-pass ffmpeg loudnorm filter using measured values."""
    return ("loudnorm=I={t}:TP={tp}:LRA=11"
            ":measured_I={i}:measured_TP={mtp}:measured_LRA={lra}"
            ":measured_thresh={th}:offset={off}:linear=true").format(
        t=target, tp=TRUE_PEAK_CEILING, i=data["input_i"],
        mtp=data["input_tp"], lra=data.get("input_lra", 0),
        th=data.get("input_thresh", -70),
        off=data.get("target_offset", 0))


def report(items, target=-14.0):
    """items: list of (name, measurement dict). Returns a report dict."""
    clips = [assess(name, data, target) for name, data in items]
    levels = [c["integrated_lufs"] for c in clips
              if c["integrated_lufs"] > -70]
    spread = round(max(levels) - min(levels), 2) if len(levels) > 1 else 0.0
    warnings = []
    if spread > SPREAD_WARN:
        warnings.append(
            f"loudness spread across clips is {spread:.1f} LU "
            f"(> {SPREAD_WARN:.0f}); viewers will hear a volume jump "
            "at the cuts unless every clip is normalized to one target")
    return {"target_lufs": target, "spread_lu": spread,
            "clips": clips, "warnings": warnings,
            "ok": not warnings and all(
                c["action"] == "ok" and not c["problems"] for c in clips)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("measurements", nargs="+",
                    help="loudnorm JSON files or ffmpeg logs, one per clip")
    ap.add_argument("--target", type=float, default=None,
                    help="target integrated loudness in LUFS (default -14)")
    ap.add_argument("--platform", choices=sorted(TARGETS),
                    help="preset target instead of --target")
    ap.add_argument("--commands", action="store_true",
                    help="also print the second-pass loudnorm filter "
                         "for each clip that needs work")
    args = ap.parse_args(argv)
    target = (args.target if args.target is not None
              else TARGETS.get(args.platform, -14.0))
    items = []
    for path in args.measurements:
        text = pathlib.Path(path).read_text(encoding="utf-8",
                                            errors="replace")
        try:
            items.append((path, parse_measurement(text)))
        except ValueError as e:
            print(f"{path}: {e}", file=sys.stderr)
            return 2
    rep = report(items, target)
    if args.commands:
        for (name, data), clip in zip(items, rep["clips"]):
            if clip["action"] != "ok":
                clip["loudnorm_filter"] = two_pass_command(
                    name, data, target)
    print(json.dumps(rep, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
