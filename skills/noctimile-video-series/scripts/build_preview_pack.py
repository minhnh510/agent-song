#!/usr/bin/env python3
"""Build approval-ready audio and 16:9/9:16 video previews without rendering full masters."""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
from pathlib import Path


def run(command: list[str], cwd: Path | None = None) -> None:
    print(f"$ {shlex.join(command)}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def probe(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    video = next((stream for stream in data["streams"] if stream["codec_type"] == "video"), None)
    audio = next((stream for stream in data["streams"] if stream["codec_type"] == "audio"), None)
    return {
        "duration": round(float(data["format"]["duration"]), 3),
        "videoCodec": video.get("codec_name") if video else None,
        "width": int(video.get("width", 0)) if video else 0,
        "height": int(video.get("height", 0)) if video else 0,
        "frameRate": video.get("avg_frame_rate") if video else None,
        "frameCount": int(video.get("nb_read_frames") or video.get("nb_frames") or 0) if video else 0,
        "audioCodec": audio.get("codec_name") if audio else None,
        "sampleRate": int(audio.get("sample_rate", 0)) if audio else 0,
        "channels": int(audio.get("channels", 0)) if audio else 0,
    }


def escaped_ass(path: Path) -> str:
    return (
        str(path)
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--start", required=True, type=float, help="Approved representative hook start in seconds")
    parser.add_argument("--video-duration", type=float, default=15.0)
    parser.add_argument("--audio-duration", type=float, default=45.0)
    parser.add_argument("--fps", type=int, choices=(30, 60))
    parser.add_argument("--lyrics-landscape", type=Path)
    parser.add_argument("--lyrics-portrait", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project = args.project.expanduser().resolve()
    destination = args.out.expanduser().resolve()
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit(f"Preview output must be new or empty: {destination}")
    for executable in ("node", "npm", "ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            raise SystemExit(f"Required executable not found: {executable}")
    config_path = project / "series.config.json"
    source_audio = project / "assets/source.wav"
    for required in (project / "render.mjs", config_path, source_audio):
        if not required.is_file():
            raise SystemExit(f"Required project file not found: {required}")

    config = json.loads(config_path.read_text(encoding="utf-8"))
    fps = int(args.fps or config.get("fps", 30))
    track_duration = float(config["duration"])
    start = max(0.0, args.start)
    if start >= track_duration:
        raise SystemExit(f"--start {start} must be before track duration {track_duration}")
    video_duration = min(args.video_duration, track_duration - start)
    audio_duration = min(args.audio_duration, track_duration - start)
    if video_duration < 3:
        raise SystemExit("Video preview must be at least 3 seconds")
    destination.mkdir(parents=True, exist_ok=True)

    if not (project / "node_modules/audiomotion-analyzer").is_dir():
        run(["npm", "install", "--no-audit", "--no-fund"], cwd=project)

    audio_preview = destination / "audio-preview.m4a"
    run(
        [
            "ffmpeg", "-hide_banner", "-y", "-ss", f"{start:.3f}", "-i", str(source_audio),
            "-t", f"{audio_duration:.3f}", "-af",
            f"afade=t=in:st=0:d=0.08,afade=t=out:st={max(0, audio_duration - 0.35):.3f}:d=0.35",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(audio_preview),
        ]
    )

    outputs = []
    for format_name, dimensions, ass_arg, label in (
        ("landscape", (1920, 1080), args.lyrics_landscape, "16x9"),
        ("portrait", (1080, 1920), args.lyrics_portrait, "9x16"),
    ):
        webm_name = f"approval-preview-{format_name}.webm"
        run(
            [
                "node", "render.mjs", "--format", format_name, "--fps", str(fps),
                "--start", f"{start:.3f}", "--seconds", f"{video_duration:.3f}", "--out", webm_name,
            ],
            cwd=project,
        )
        webm = project / "output" / webm_name
        if not webm.is_file():
            raise SystemExit(f"Renderer output missing: {webm}")
        output = destination / f"video-preview-{label}.mp4"
        filters = [f"setpts=PTS+{start:.3f}/TB"]
        if ass_arg:
            ass = ass_arg.expanduser().resolve()
            if not ass.is_file():
                raise SystemExit(f"Lyrics ASS not found: {ass}")
            filters.append(f"ass=filename='{escaped_ass(ass)}'")
        filters.extend(["setpts=PTS-STARTPTS", f"fps={fps}", "tpad=stop_mode=clone:stop_duration=1"])
        run(
            [
                "ffmpeg", "-hide_banner", "-y", "-i", str(webm),
                "-ss", f"{start:.3f}", "-i", str(source_audio),
                "-map", "0:v:0", "-map", "1:a:0", "-vf", ",".join(filters),
                "-frames:v", str(round(video_duration * fps)), "-t", f"{video_duration:.3f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-r", str(fps), str(output),
            ]
        )
        poster = destination / f"poster-{label}.jpg"
        contact = destination / f"contact-sheet-{label}.jpg"
        run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-ss", f"{min(5, video_duration / 2):.3f}", "-i", str(output),
                "-frames:v", "1", "-q:v", "2", str(poster),
            ]
        )
        run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(output),
                "-vf", f"fps=3/{video_duration:.6f},scale={dimensions[0] // 3}:-2,tile=3x1",
                "-frames:v", "1", "-q:v", "2", str(contact),
            ]
        )
        facts = probe(output)
        expected_frames = round(video_duration * fps)
        if (
            facts["width"] != dimensions[0]
            or facts["height"] != dimensions[1]
            or facts["frameRate"] != f"{fps}/1"
            or facts["frameCount"] != expected_frames
            or abs(facts["duration"] - video_duration) > 0.05
        ):
            raise SystemExit(
                f"Preview QA failed for {output.name}: {facts}; expected "
                f"{dimensions[0]}x{dimensions[1]}, {fps} FPS, {expected_frames} frames"
            )
        outputs.append({"role": f"visual-preview-{format_name}", "path": str(output), "qa": facts})

    report = {
        "schemaVersion": "1.0",
        "status": "awaiting-explicit-approval",
        "trackTitle": config["trackTitle"],
        "previewStart": round(start, 3),
        "videoDuration": round(video_duration, 3),
        "audioDuration": round(audio_duration, 3),
        "fps": fps,
        "audio": {"path": str(audio_preview), "qa": probe(audio_preview)},
        "videos": outputs,
        "approvalRule": "Audio and both visual previews require separate explicit user approval before full render.",
    }
    report_path = destination / "preview-qa.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Preview pack complete: {destination}")
    print(f"QA report: {report_path}")


if __name__ == "__main__":
    main()
