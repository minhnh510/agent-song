#!/usr/bin/env python3
"""Render, encode, cut, and validate a complete NOCTIMILE video pack."""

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
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    video = next((stream for stream in data["streams"] if stream["codec_type"] == "video"), None)
    audio = next((stream for stream in data["streams"] if stream["codec_type"] == "audio"), None)
    return {
        "duration": round(float(data["format"]["duration"]), 3),
        "size": int(data["format"]["size"]),
        "videoCodec": video.get("codec_name") if video else None,
        "width": int(video.get("width", 0)) if video else 0,
        "height": int(video.get("height", 0)) if video else 0,
        "pixelFormat": video.get("pix_fmt") if video else None,
        "frameRate": video.get("avg_frame_rate") if video else None,
        "audioCodec": audio.get("codec_name") if audio else None,
        "sampleRate": int(audio.get("sample_rate", 0)) if audio else 0,
        "channels": int(audio.get("channels", 0)) if audio else 0,
    }


def validate(
    path: Path,
    width: int,
    height: int,
    duration: float,
    fps: int,
    tolerance: float = 0.05,
) -> dict:
    facts = probe(path)
    expected = {
        "videoCodec": "h264",
        "audioCodec": "aac",
        "width": width,
        "height": height,
        "pixelFormat": "yuv420p",
        "frameRate": f"{fps}/1",
        "sampleRate": 48000,
        "channels": 2,
    }
    failures = [f"{key}: {facts.get(key)} != {value}" for key, value in expected.items() if facts.get(key) != value]
    if abs(facts["duration"] - duration) > tolerance:
        failures.append(f"duration: {facts['duration']} != {duration}")
    if failures:
        raise RuntimeError(f"QA failed for {path.name}: " + "; ".join(failures))
    run(["ffmpeg", "-hide_banner", "-v", "error", "-i", str(path), "-f", "null", "-"])
    return facts


def decode_qr_frame(path: Path) -> str:
    try:
        import cv2
    except ImportError as error:
        raise RuntimeError("OpenCV Python module is required for QR verification") from error
    image = cv2.imread(str(path))
    decoded, _, _ = cv2.QRCodeDetector().detectAndDecode(image)
    return decoded


def validate_qr_frame(path: Path, expected_url: str) -> None:
    decoded = decode_qr_frame(path)
    if decoded != expected_url:
        raise RuntimeError(f"QR QA failed for {path.name}: {decoded!r} != {expected_url!r}")


def validate_no_qr_frame(path: Path) -> None:
    decoded = decode_qr_frame(path)
    if decoded:
        raise RuntimeError(f"Unexpected QR in {path.name}: {decoded!r}")


def safe_name(value: str) -> str:
    return " ".join(value.replace("/", "-").replace(":", "-").split())


def with_ass(base_filter: str, ass_path: Path | None) -> str:
    if not ass_path:
        return base_filter
    escaped = (
        str(ass_path)
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )
    return f"{base_filter},ass=filename='{escaped}'"


def validate_approval_manifest(project: Path, config: dict) -> dict | None:
    if not config.get("workflow", {}).get("approvalGated"):
        return None
    manifest_path = project / "approval-manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"Approval-gated project is missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    gates = manifest.get("gates", {})
    blockers = []
    for gate in ("audio", "lyrics", "visualLandscape", "visualPortrait"):
        status = gates.get(gate, {}).get("status")
        if status not in {"approved", "not-required"}:
            blockers.append(f"{gate}={status or 'missing'}")
    if blockers:
        raise SystemExit("Full render blocked until explicit approval: " + ", ".join(blockers))
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--hooks", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--fps", type=int, choices=(30, 60))
    parser.add_argument("--full-portrait", action="store_true", help="Deliver the complete 9:16 track")
    parser.add_argument("--no-shorts", action="store_true", help="Skip the five 20-second discovery Shorts")
    parser.add_argument(
        "--short-count",
        type=int,
        default=5,
        help="Expected number of 20-second discovery Shorts (default: 5)",
    )
    parser.add_argument("--lyrics-landscape", type=Path)
    parser.add_argument("--lyrics-portrait", type=Path)
    parser.add_argument("--lyrics-report", type=Path, help="QA JSON produced by build_lyrics.py")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.short_count < 1:
        raise SystemExit("--short-count must be at least 1")
    project = args.project.expanduser().resolve()
    hooks_path = args.hooks.expanduser().resolve() if args.hooks else None
    destination = args.out.expanduser().resolve()
    for executable in ("node", "npm", "ffmpeg", "ffprobe"):
        if not shutil.which(executable):
            raise SystemExit(f"Required executable not found: {executable}")
    required_files = [project / "render.mjs", project / "series.config.json", project / "assets/source.wav"]
    if not args.no_shorts:
        if not hooks_path:
            raise SystemExit("--hooks is required unless --no-shorts is used")
        required_files.append(hooks_path)
    lyrics_landscape = args.lyrics_landscape.expanduser().resolve() if args.lyrics_landscape else None
    lyrics_portrait = args.lyrics_portrait.expanduser().resolve() if args.lyrics_portrait else None
    lyrics_report_path = args.lyrics_report.expanduser().resolve() if args.lyrics_report else None
    required_files.extend(path for path in (lyrics_landscape, lyrics_portrait, lyrics_report_path) if path)
    for required in required_files:
        if not required.is_file():
            raise SystemExit(f"Required file not found: {required}")

    config = json.loads((project / "series.config.json").read_text(encoding="utf-8"))
    approval_manifest = validate_approval_manifest(project, config)
    fps = int(args.fps or config.get("fps", 30))
    browser_fps = 30
    delivery_filter = (
        "tpad=stop_mode=clone:stop_duration=3.000,"
        "minterpolate=fps=60:mi_mode=blend,setpts=N/(60*TB)"
        if fps == 60
        else "fps=30,setpts=N/(30*TB)"
    )
    delivery_filter += ",scale=in_range=auto:out_range=tv"
    mux_audio = project / config.get("muxAudio", "assets/source.wav")
    if not mux_audio.is_file():
        raise SystemExit(f"Mux audio not found: {mux_audio}")
    preserve_aac = mux_audio.suffix.lower() in {".m4a", ".aac", ".mp4"}
    audio_output_args = ["-c:a", "copy"] if preserve_aac else ["-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    hooks: list[dict] = []
    clip_length = 20.0
    if not args.no_shorts:
        assert hooks_path is not None
        hook_data = json.loads(hooks_path.read_text(encoding="utf-8"))
        hooks = hook_data.get("hooks", [])
        if len(hooks) != args.short_count:
            raise SystemExit(f"Expected exactly {args.short_count} hooks, got {len(hooks)}")
        clip_length = float(hook_data.get("clipLength", 20.0))
        if abs(clip_length - 20.0) > 0.001:
            raise SystemExit("NOCTIMILE Shorts must be 20 seconds")
    lyrics_qa = json.loads(lyrics_report_path.read_text(encoding="utf-8")) if lyrics_report_path else None
    if lyrics_qa and (lyrics_qa.get("overlapCount") != 0 or lyrics_qa.get("maxSimultaneousLines") != 1):
        raise SystemExit("Lyrics report does not satisfy overlapCount=0 and maxSimultaneousLines=1")

    destination.mkdir(parents=True, exist_ok=True)
    render_output = project / "output"
    qa_dir = render_output / "qa"
    render_output.mkdir(exist_ok=True)
    qa_dir.mkdir(exist_ok=True)
    if not (project / "node_modules/audiomotion-analyzer").is_dir():
        run(["npm", "install", "--no-audit", "--no-fund"], cwd=project)

    landscape_webm = render_output / "full-landscape.webm"
    portrait_webm = render_output / "portrait-master.webm"
    portrait_mp4 = render_output / "portrait-master.mp4"
    audio = project / "assets/source.wav"
    title = safe_name(config["trackTitle"])
    city = safe_name(config["cityLine"])
    brand = safe_name(config.get("brand", "ARTIST"))
    full_mp4 = destination / f"{title} - {city} - {brand} - Full 16x9.mp4"
    track_duration = float(config["duration"])
    full_frame_count = round(track_duration * fps)

    run(
        [
            "node", "render.mjs", "--format", "landscape", "--fps", str(browser_fps),
            "--out", landscape_webm.name,
        ],
        cwd=project,
    )
    run(
        [
            "ffmpeg", "-hide_banner", "-y", "-fflags", "+genpts",
            "-i", str(landscape_webm), "-i", str(mux_audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", with_ass(delivery_filter, lyrics_landscape),
            "-frames:v", str(full_frame_count),
            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-profile:v", "high", "-level:v", "4.2",
            *audio_output_args,
            "-movflags", "+faststart", "-r", str(fps), "-t", f"{float(config['duration']):.3f}", str(full_mp4),
        ]
    )

    need_portrait = args.full_portrait or not args.no_shorts
    if need_portrait:
        run(
            [
                "node", "render.mjs", "--format", "portrait", "--fps", str(browser_fps),
                "--out", portrait_webm.name,
            ],
            cwd=project,
        )
        run(
            [
                "ffmpeg", "-hide_banner", "-y", "-fflags", "+genpts",
                "-i", str(portrait_webm), "-i", str(mux_audio),
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", with_ass(delivery_filter, lyrics_portrait),
                "-frames:v", str(full_frame_count),
                "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-profile:v", "high", "-level:v", "4.2",
                *audio_output_args,
                "-movflags", "+faststart", "-r", str(fps), "-t", f"{float(config['duration']):.3f}", str(portrait_mp4),
            ]
        )

    output_files: list[dict] = []
    output_files.append(
        {"role": "full-landscape", "path": str(full_mp4), "qa": validate(full_mp4, 1920, 1080, track_duration, fps)}
    )
    portrait_full = None
    if args.full_portrait:
        portrait_full = destination / f"{title} - {city} - {brand} - Full 9x16.mp4"
        shutil.copy2(portrait_mp4, portrait_full)
        output_files.append(
            {"role": "full-portrait", "path": str(portrait_full), "qa": validate(portrait_full, 1080, 1920, track_duration, fps)}
        )
    short_entries: list[dict] = []
    for hook in hooks:
        number = int(hook["index"])
        start = float(hook["start"])
        short_path = destination / f"{title} - {brand} - Short {number:02d} - {start:07.3f}s.mp4"
        run(
            [
                "ffmpeg", "-hide_banner", "-y", "-ss", f"{start:.3f}", "-i", str(portrait_mp4),
                "-t", f"{clip_length:.3f}",
                "-vf", (
                    f"fade=t=in:st=0:d=0.08,fade=t=out:st=19.70:d=0.30,"
                    f"fps={fps},tpad=stop_mode=clone:stop_duration=0.100"
                ),
                "-frames:v", str(round(clip_length * fps)),
                "-af", "afade=t=in:st=0:d=0.08,afade=t=out:st=19.70:d=0.30",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-color_range", "tv", "-profile:v", "high", "-level:v", "4.2",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-movflags", "+faststart", "-r", str(fps), str(short_path),
            ]
        )
        facts = validate(short_path, 1080, 1920, clip_length, fps)
        entry = {"role": f"short-{number:02d}", "start": start, "path": str(short_path), "qa": facts}
        output_files.append(entry)
        short_entries.append(entry)

    full_qa = qa_dir / "full-mid-no-qr.png"
    full_outro_qa = qa_dir / "full-outro-qr.png"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{track_duration / 2:.3f}", "-i", str(full_mp4), "-frames:v", "1", str(full_qa)])
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{max(0, track_duration - 5):.3f}", "-i", str(full_mp4), "-frames:v", "1", str(full_outro_qa)])
    qa_frames = [full_qa, full_outro_qa]
    portrait_qa = None
    if portrait_full:
        portrait_qa = qa_dir / "full-portrait-mid-no-qr.png"
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{track_duration / 2:.3f}", "-i", str(portrait_full), "-frames:v", "1", str(portrait_qa)])
        qa_frames.append(portrait_qa)
    short_qa_frames = []
    for item in short_entries:
        qa_frame = qa_dir / f"{item['role']}.png"
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "10", "-i", item["path"], "-frames:v", "1", str(qa_frame)])
        qa_frames.append(qa_frame)
        short_qa_frames.append(qa_frame)

    branding = config.get("branding", {})
    expected_url = branding.get("youtubeUrl") if branding.get("qrOutroSeconds", 0) > 0 else None
    if expected_url:
        outro_seconds = float(branding["qrOutroSeconds"])
        if track_duration / 2 < track_duration - outro_seconds:
            validate_no_qr_frame(full_qa)
        validate_qr_frame(full_outro_qa, expected_url)
        if portrait_qa:
            validate_no_qr_frame(portrait_qa)
        for qa_frame in short_qa_frames:
            validate_no_qr_frame(qa_frame)

    manifest = {
        "schemaVersion": "3.4",
        "status": "pass",
        "contentMode": "noctimile-night-drive",
        "designRevision": config.get("designRevision", "V4-readable-telemetry"),
        "brand": config.get("brand", "ARTIST"),
        "trackTitle": config["trackTitle"],
        "cityLine": config["cityLine"],
        "fps": fps,
        "render": {
            "engine": "browser-frame-fft",
            "analysisFps": browser_fps,
            "renderFps": fps,
            "frameGeneration": "minterpolate-blend" if fps == 60 else "none",
            "dynamicRenderScale": 1.0,
            "interpolation": fps == 60,
            "analyzerPreset": "Neon Energy Ring - Strong Cinematic",
            "titlePreset": "Brush Glitch Neon - Readable Demi Italic",
            "progressPreset": "Neon Telemetry - Label Free",
            "backgroundPipeline": config.get("backgrounds", {}).get("pipeline", "browser-still"),
        },
        "hooks": hooks,
        "lyricsQa": lyrics_qa,
        "approvals": approval_manifest,
        "files": output_files,
        "visualQaFrames": [str(path) for path in qa_frames],
        "qrPolicy": {
            "landscapeFullTrack": "outro-only" if expected_url else "disabled",
            "portraitFullTrack": "removed",
            "shorts": "removed",
            "outroSeconds": float(branding.get("qrOutroSeconds", 0)),
            "verifiedUrl": expected_url,
        },
    }
    manifest_path = destination / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Pack complete: {destination}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
