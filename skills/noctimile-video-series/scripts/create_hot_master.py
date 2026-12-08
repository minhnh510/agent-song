#!/usr/bin/env python3
"""Create and measure a transparent, upload-safe Hot Master WAV."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, text=True, capture_output=True)


def measure(path: Path) -> dict[str, float]:
    result = run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-af", "loudnorm=I=-9:TP=-1:LRA=7:print_format=json", "-f", "null", "-",
    ])
    matches = re.findall(r"\{\s*\"input_i\".*?\}", result.stderr, flags=re.DOTALL)
    if not matches:
        raise SystemExit("Could not read FFmpeg loudnorm measurement")
    payload = json.loads(matches[-1])
    return {key: float(payload[key]) for key in ("input_i", "input_tp", "input_lra", "input_thresh")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--gain-db", type=float, help="Gain in dB. Defaults to matching the measured input to -9 LUFS.")
    parser.add_argument("--limit", type=float, default=0.84, help="Linear peak ceiling; 0.84 protects a -1 dBTP ceiling after ISP.")
    parser.add_argument("--sample-rate", type=int, default=48000)
    args = parser.parse_args()

    source = args.input.expanduser().resolve()
    output = args.output.expanduser().resolve()
    report = args.report.expanduser().resolve()
    if len({source, output, report}) != 3:
        raise SystemExit("Input, output and QA report must use distinct paths.")
    input_facts = measure(source)
    if not math.isfinite(input_facts["input_i"]):
        raise SystemExit("Source has no measurable integrated loudness.")
    gain = args.gain_db if args.gain_db is not None else -9.0 - input_facts["input_i"]
    output.parent.mkdir(parents=True, exist_ok=True)
    report.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".rendering.wav")
    run([
        "ffmpeg", "-y", "-v", "error", "-i", str(source),
        "-af", f"volume={gain:.2f}dB,alimiter=limit={args.limit:.4f}:attack=5:release=100:level=0",
        "-ar", str(args.sample_rate), "-ac", "2", "-c:a", "pcm_s24le", str(temporary),
    ])
    facts = measure(temporary)
    passed = -9.7 <= facts["input_i"] <= -8.3 and facts["input_tp"] <= -0.9
    payload = {
        "preset": "Hot Master",
        "source": str(source),
        "output": str(output),
        "inputMeasured": input_facts,
        "processing": {"gainDb": round(gain, 2), "limiterCeiling": args.limit, "sampleRate": args.sample_rate},
        "measured": {"integratedLufs": facts["input_i"], "truePeakDbtp": facts["input_tp"], "lra": facts["input_lra"]},
        "status": "pass" if passed else "fail",
        "acceptance": "-9 LUFS ±0.7 and <= -0.9 dBTP",
    }
    report.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if not passed:
        temporary.unlink(missing_ok=True)
        raise SystemExit(json.dumps(payload))
    os.replace(temporary, output)
    print(json.dumps(payload))


if __name__ == "__main__":
    main()
