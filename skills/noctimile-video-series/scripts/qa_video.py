#!/usr/bin/env python3
"""Validate NOCTIMILE delivery metadata, decode health, and native-motion claims."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path


def command(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, check=True, capture_output=True, text=True)


def ratio(value: str) -> float:
    numerator, denominator = value.split("/", 1)
    return float(numerator) / float(denominator)


def probe(path: Path) -> dict:
    result = command(
        [
            "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format",
            "-of", "json", str(path),
        ]
    )
    payload = json.loads(result.stdout)
    video = next((stream for stream in payload["streams"] if stream.get("codec_type") == "video"), None)
    audio = next((stream for stream in payload["streams"] if stream.get("codec_type") == "audio"), None)
    if not video:
        raise SystemExit("Video stream not found")
    return {
        "duration": float(payload["format"]["duration"]),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "codec": video.get("codec_name"),
        "pixelFormat": video.get("pix_fmt"),
        "frameRateText": video.get("avg_frame_rate"),
        "frameRate": ratio(video.get("avg_frame_rate", "0/1")),
        "frameCount": int(video.get("nb_read_frames") or video.get("nb_frames") or 0),
        "audioCodec": audio.get("codec_name") if audio else None,
        "sampleRate": int(audio.get("sample_rate", 0)) if audio else 0,
        "channels": int(audio.get("channels", 0)) if audio else 0,
    }


def adjacent_repeats(path: Path) -> tuple[int, int]:
    result = command(
        [
            "ffmpeg", "-hide_banner", "-v", "error", "-i", str(path), "-map", "0:v:0",
            "-vf", "scale=160:-2:flags=area,format=gray", "-f", "framemd5", "-",
        ]
    )
    previous = None
    repeats = 0
    frames = 0
    for raw in result.stdout.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 6:
            continue
        digest = parts[-1]
        if digest == previous:
            repeats += 1
        previous = digest
        frames += 1
    return frames, repeats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--fps", type=float)
    parser.add_argument("--duration", type=float)
    parser.add_argument("--duration-tolerance", type=float, default=0.06)
    parser.add_argument("--frame-tolerance", type=int, default=1)
    parser.add_argument("--require-native-motion", action="store_true")
    parser.add_argument("--skip-repeat-scan", action="store_true")
    parser.add_argument("--json", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    for executable in ("ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            raise SystemExit(f"Required executable not found: {executable}")
    video = args.video.expanduser().resolve()
    if not video.is_file():
        raise SystemExit(f"Video not found: {video}")
    facts = probe(video)
    failures: list[str] = []
    for key, expected in (("width", args.width), ("height", args.height)):
        if expected is not None and facts[key] != expected:
            failures.append(f"{key}: {facts[key]} != {expected}")
    if args.fps is not None and not math.isclose(facts["frameRate"], args.fps, abs_tol=0.001):
        failures.append(f"fps: {facts['frameRateText']} != {args.fps}")
    if args.duration is not None and abs(facts["duration"] - args.duration) > args.duration_tolerance:
        failures.append(f"duration: {facts['duration']:.3f} != {args.duration:.3f}")
    expected_frames = None
    if args.duration is not None and args.fps is not None:
        expected_frames = round(args.duration * args.fps)
        if abs(facts["frameCount"] - expected_frames) > args.frame_tolerance:
            failures.append(f"frameCount: {facts['frameCount']} != {expected_frames} ± {args.frame_tolerance}")
    if facts["codec"] != "h264":
        failures.append(f"codec: {facts['codec']} != h264")
    if facts["pixelFormat"] != "yuv420p":
        failures.append(f"pixelFormat: {facts['pixelFormat']} != yuv420p")
    if facts["audioCodec"] != "aac" or facts["sampleRate"] != 48000 or facts["channels"] != 2:
        failures.append(
            f"audio: {facts['audioCodec']} {facts['sampleRate']}Hz {facts['channels']}ch != AAC 48000Hz stereo"
        )

    # Full decode is a separate invariant from container metadata.
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-v", "error", "-i", str(video), "-f", "null", "-"],
        check=True,
    )
    repeat_frames = 0
    repeats = None
    if not args.skip_repeat_scan:
        repeat_frames, repeats = adjacent_repeats(video)
        if repeat_frames != facts["frameCount"]:
            failures.append(f"repeat scan frames: {repeat_frames} != decoded {facts['frameCount']}")
    if args.require_native_motion:
        if not math.isclose(facts["frameRate"], 60.0, abs_tol=0.001):
            failures.append("native motion claim requires 60/1 FPS")
        if repeats is None:
            failures.append("native motion claim requires adjacent-repeat scan")
        elif repeats:
            failures.append(f"native motion claim failed: {repeats} adjacent repeated frames")

    report = {
        "schemaVersion": "1.0",
        "video": str(video),
        "facts": facts,
        "expectedFrameCount": expected_frames,
        "adjacentRepeatScan": {
            "frames": repeat_frames,
            "adjacentRepeatCount": repeats,
        },
        "nativeMotionRequired": args.require_native_motion,
        "status": "fail" if failures else "pass",
        "failures": failures,
    }
    if args.json:
        output = args.json.expanduser().resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
