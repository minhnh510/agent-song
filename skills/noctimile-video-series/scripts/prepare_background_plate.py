#!/usr/bin/env python3
"""Normalize a Fusion/Live2D/footage composite into a browser-ready NOCTIMILE background plate."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path


def probe(path: Path, count_frames: bool = False) -> dict:
    command = ["ffprobe", "-v", "error"]
    if count_frames:
        command.append("-count_frames")
    command.extend(["-show_streams", "-show_format", "-of", "json", str(path)])
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)
    video = next((stream for stream in data["streams"] if stream["codec_type"] == "video"), None)
    if not video:
        raise SystemExit(f"No video stream found: {path}")
    rate_text = video.get("avg_frame_rate") or "0/1"
    rate = float(Fraction(rate_text)) if rate_text != "0/0" else 0.0
    return {
        "duration": float(data["format"]["duration"]),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "frameRate": rate,
        "frameRateText": rate_text,
        "frameCount": int(video.get("nb_read_frames") or video.get("nb_frames") or 0),
        "codec": video.get("codec_name"),
        "pixelFormat": video.get("pix_fmt"),
        "hasAudio": any(stream["codec_type"] == "audio" for stream in data["streams"]),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--width", required=True, type=int)
    parser.add_argument("--height", required=True, type=int)
    parser.add_argument("--fps", required=True, type=int, choices=(30, 60))
    parser.add_argument("--duration", type=float, help="Optional exact loop/master duration")
    parser.add_argument(
        "--seam-approved",
        action="store_true",
        help="Required when repeating a shorter source; confirms its end-to-start seam was visually approved",
    )
    parser.add_argument(
        "--interpolate",
        choices=("none", "minterpolate"),
        default="none",
        help="Explicitly allow optical-flow conversion when source FPS is below target",
    )
    parser.add_argument("--crf", type=int, default=15)
    parser.add_argument("--report", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise SystemExit("FFmpeg and ffprobe are required")
    source = args.input.expanduser().resolve()
    output = args.out.expanduser().resolve()
    report_path = args.report.expanduser().resolve() if args.report else output.with_suffix(".qa.json")
    if not source.is_file():
        raise SystemExit(f"Input not found: {source}")
    if output.exists():
        raise SystemExit(f"Refusing to overwrite existing plate: {output}")
    if args.width < 2 or args.height < 2 or args.width % 2 or args.height % 2:
        raise SystemExit("Width and height must be positive even numbers")
    if not 0 <= args.crf <= 51:
        raise SystemExit("--crf must be between 0 and 51")

    source_facts = probe(source)
    duration = float(args.duration or source_facts["duration"])
    if duration <= 0:
        raise SystemExit("Duration must be positive")
    repeats_source = duration > source_facts["duration"] + 1 / max(args.fps, 1)
    if repeats_source and not args.seam_approved:
        raise SystemExit("Looping a shorter source requires --seam-approved after visual seam review")
    needs_interpolation = source_facts["frameRate"] + 0.1 < args.fps
    if needs_interpolation and args.interpolate == "none":
        raise SystemExit(
            f"Source is {source_facts['frameRate']:.3f} FPS but target is {args.fps}; "
            "export target FPS from Fusion or pass --interpolate minterpolate and label it honestly"
        )

    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(f"{output.stem}.rendering{output.suffix}")
    filters = [
        f"scale={args.width}:{args.height}:force_original_aspect_ratio=increase:flags=lanczos",
        f"crop={args.width}:{args.height}",
    ]
    frame_generation = "native-cfr"
    if needs_interpolation:
        filters.append(
            f"minterpolate=fps={args.fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
        )
        frame_generation = "minterpolate-motion-compensated"
    else:
        filters.append(f"fps={args.fps}")
    filters.extend(["setsar=1", "format=yuv420p"])

    command = ["ffmpeg", "-hide_banner", "-y"]
    if repeats_source:
        command.extend(["-stream_loop", "-1"])
    command.extend(
        [
            "-i", str(source), "-map", "0:v:0", "-an", "-vf", ",".join(filters),
            "-frames:v", str(round(duration * args.fps)), "-r", str(args.fps),
            "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf),
            "-profile:v", "high", "-level:v", "4.2", "-g", str(args.fps * 2),
            "-keyint_min", str(args.fps), "-sc_threshold", "0", "-movflags", "+faststart",
            str(temporary),
        ]
    )
    try:
        subprocess.run(command, check=True)
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()

    output_facts = probe(output, count_frames=True)
    expected_frames = round(duration * args.fps)
    failures = []
    if (output_facts["width"], output_facts["height"]) != (args.width, args.height):
        failures.append("resolution")
    if abs(output_facts["frameRate"] - args.fps) > 0.001:
        failures.append("fps")
    if output_facts["frameCount"] != expected_frames:
        failures.append(f"frameCount={output_facts['frameCount']} expected={expected_frames}")
    if output_facts["hasAudio"]:
        failures.append("unexpected-audio")
    if output_facts["pixelFormat"] != "yuv420p":
        failures.append(f"pixelFormat={output_facts['pixelFormat']}")
    report = {
        "schemaVersion": "1.0",
        "status": "fail" if failures else "pass",
        "source": {"path": str(source), **source_facts},
        "output": {"path": str(output), **output_facts},
        "target": {
            "width": args.width,
            "height": args.height,
            "fps": args.fps,
            "duration": round(duration, 3),
            "frameCount": expected_frames,
        },
        "frameGeneration": frame_generation,
        "sourceRepeated": repeats_source,
        "seamApprovalClaimed": args.seam_approved,
        "failures": failures,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if failures:
        raise SystemExit("Background plate QA failed: " + ", ".join(failures))
    print(f"Background plate ready: {output}")
    print(f"QA report: {report_path}")


if __name__ == "__main__":
    main()
