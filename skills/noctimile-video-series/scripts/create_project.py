#!/usr/bin/env python3
"""Create a self-contained NOCTIMILE renderer project for one track."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = SKILL_ROOT / "assets" / "renderer-template"


def audio_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return round(float(result.stdout.strip()), 3)


def image_dimensions(path: Path) -> tuple[int, int]:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    streams = json.loads(result.stdout).get("streams", [])
    if not streams:
        raise SystemExit(f"Could not read image dimensions: {path}")
    return int(streams[0]["width"]), int(streams[0]["height"])


def background_kind(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return "still"
    if suffix in {".mp4", ".mov", ".m4v", ".webm"}:
        return "video"
    raise SystemExit(f"Unsupported background media: {path}")


def split_title(title: str) -> list[str]:
    words = title.upper().split()
    if len(words) <= 1:
        return words
    return [" ".join(words[:-1]), words[-1]]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument(
        "--mux-audio",
        type=Path,
        help="Optional original encoded audio stream to preserve when the lossless source is unavailable",
    )
    parser.add_argument("--title", required=True)
    parser.add_argument("--city", required=True, help='Example: "New York Night Drive"')
    parser.add_argument(
        "--official-label",
        choices=("OFFICIAL AUDIO", "OFFICIAL LYRICS"),
        default="OFFICIAL AUDIO",
    )
    parser.add_argument("--genre", action="append", dest="genres")
    parser.add_argument("--title-line", action="append", dest="title_lines")
    parser.add_argument("--background-landscape", required=True, type=Path)
    parser.add_argument("--background-portrait", required=True, type=Path)
    parser.add_argument("--brand", default="ARTIST")
    parser.add_argument("--watermark", type=Path, help="Optional artist watermark image")
    parser.add_argument("--qr-signature", type=Path, help="Optional landscape outro QR image")
    parser.add_argument("--youtube-url", help="Expected HTTPS URL encoded in --qr-signature")
    parser.add_argument(
        "--center-logo",
        type=Path,
        required=True,
        help="Square artist logo, at least 720x720, for the central Neon Energy Ring",
    )
    parser.add_argument("--fps", type=int, choices=(30, 60), default=30)
    parser.add_argument("--out", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not shutil.which("ffprobe"):
        raise SystemExit("ffprobe not found; install FFmpeg or expose ffprobe in PATH")
    audio = args.audio.expanduser().resolve()
    out = args.out.expanduser().resolve()
    if not audio.is_file():
        raise SystemExit(f"Audio not found: {audio}")
    mux_audio = args.mux_audio.expanduser().resolve() if args.mux_audio else None
    if mux_audio and not mux_audio.is_file():
        raise SystemExit(f"Mux audio not found: {mux_audio}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"Output project must be new or empty: {out}")

    landscape = args.background_landscape.expanduser().resolve()
    portrait = args.background_portrait.expanduser().resolve()
    if bool(args.qr_signature) != bool(args.youtube_url):
        raise SystemExit("Use --qr-signature and --youtube-url together.")
    if args.youtube_url and not args.youtube_url.startswith("https://"):
        raise SystemExit("QR URL must use HTTPS.")
    for optional_image in (args.watermark, args.qr_signature):
        if optional_image and not optional_image.expanduser().is_file():
            raise SystemExit(f"Branding image not found: {optional_image}")
    for background in (landscape, portrait):
        if not background.is_file():
            raise SystemExit(f"Background not found: {background}")
    center_logo = args.center_logo.expanduser().resolve()
    if not center_logo.is_file():
        raise SystemExit(f"Center logo not found: {center_logo}")
    logo_width, logo_height = image_dimensions(center_logo)
    if min(logo_width, logo_height) < 720:
        raise SystemExit(
            f"Center logo is too small: {logo_width}x{logo_height}; use at least 720x720 to avoid blur"
        )
    if abs(logo_width - logo_height) > max(logo_width, logo_height) * 0.05:
        raise SystemExit(f"Center logo must be square: {logo_width}x{logo_height}")

    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE, out, dirs_exist_ok=True)
    assets = out / "assets"
    assets.mkdir(exist_ok=True)
    shutil.copy2(audio, assets / "source.wav")
    if mux_audio:
        mux_target = assets / f"source-audio{mux_audio.suffix.lower()}"
        shutil.copy2(mux_audio, mux_target)
    landscape_target = assets / f"background-landscape{landscape.suffix.lower()}"
    portrait_target = assets / f"background-portrait{portrait.suffix.lower()}"
    shutil.copy2(landscape, landscape_target)
    shutil.copy2(portrait, portrait_target)
    def copy_image(source: Path | None, stem: str) -> str:
        if not source:
            return f"assets/{stem}.png"
        source = source.expanduser()
        if source.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise SystemExit(f"Unsupported image format: {source}")
        target = assets / f"{stem}{source.suffix.lower()}"
        shutil.copy2(source, target)
        return f"assets/{target.name}"

    watermark = copy_image(args.watermark, "watermark")
    qr = copy_image(args.qr_signature, "qr-signature")
    logo = copy_image(center_logo, "center-logo")

    config = {
        "schemaVersion": "3.4",
        "contentMode": "noctimile-night-drive",
        "designRevision": "V4-readable-telemetry",
        "brand": args.brand.strip() or "ARTIST",
        "officialLabel": args.official_label,
        "trackTitle": args.title.strip(),
        "titleLines": [line.upper() for line in (args.title_lines or split_title(args.title))],
        "cityLine": args.city.strip(),
        "genres": args.genres or ["Synthwave", "Electronic", "City Lights"],
        "duration": audio_duration(audio),
        "fps": args.fps,
        "render": {
            "engine": "browser-frame-fft",
            "analysisFps": 30,
            "renderFps": args.fps,
            "frameGeneration": "minterpolate-blend" if args.fps == 60 else "none",
            "dynamicRenderScale": 1.0,
            "interpolation": args.fps == 60,
        },
        "backgrounds": {
            "landscape": f"assets/{landscape_target.name}",
            "portrait": f"assets/{portrait_target.name}",
            "landscapeKind": background_kind(landscape),
            "portraitKind": background_kind(portrait),
            "pipeline": (
                "fusion-live2d-footage-plate"
                if "video" in {background_kind(landscape), background_kind(portrait)}
                else "browser-still"
            ),
        },
        "branding": {
            "watermark": watermark,
            "centerLogo": logo,
            "qrSignature": qr,
            "youtubeUrl": args.youtube_url,
            "qrOutroSeconds": 15 if args.qr_signature else 0,
        },
        "title": {
            "style": "two-tier",
            "heroWord": "last",
            "glow": "single-blurred-mask",
            "preset": "brush-glitch-neon-readable-demi-italic",
            "weight": 700,
            "italic": True,
            "glitch": "accent-only",
        },
        "analyzer": {
            "preset": "neon-energy-ring-strong-cinematic",
            "bands": 192,
            "frequencyHz": {
                "bass": [35, 180],
                "main": [120, 6500],
                "treble": [3500, 15000],
            },
            "temporalBlendFrames": 3,
            "spatialAverageBands": 4,
            "logoGapPx": [12, 16],
            "horizontalPeakPx": [90, 105],
            "verticalPeakPx": [55, 65],
            "bassScale": [1.0, 1.08],
            "layers": ["core", "hot-edge", "trail", "shockwave"],
        },
        "motion": {
            "roadLights": False,
            "backgroundDrift": 0.002,
            "backgroundScale": 1.006,
        },
        "lyrics": {
            "sectionLabels": "removed",
            "maxSimultaneousLines": 1,
            "preRollSeconds": 0.04,
            "postRollSeconds": 0.16,
            "nextRawStartGapSeconds": 0.06,
        },
        "progress": {
            "preset": "neon-telemetry-label-free",
            "showLiteralLabels": False,
            "showStartTime": True,
            "showCurrentTotalChip": True,
            "showEndTime": True,
            "marker": "diamond",
        },
        "workflow": {
            "approvalGated": True,
            "audioPreviewRequired": True,
            "visualPreviewRequired": ["landscape", "portrait"],
            "fullRenderRequiresExplicitApproval": True,
        },
    }
    if mux_audio:
        config["muxAudio"] = f"assets/{mux_target.name}"
    (out / "series.config.json").write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    approval_manifest = {
        "schemaVersion": "1.0",
        "status": "awaiting-approval",
        "approvalPolicy": "explicit-only",
        "trackTitle": config["trackTitle"],
        "deliverables": {
            "youtube": "full-landscape-16x9",
            "vertical": "full-portrait-9x16",
        },
        "gates": {
            "audio": {
                "status": "pending",
                "artifact": None,
                "sha256": None,
                "approvedAt": None,
                "approvedBy": None,
                "note": None,
            },
            "lyrics": {
                "status": "pending" if args.official_label == "OFFICIAL LYRICS" else "not-required",
                "artifact": None,
                "sha256": None,
                "approvedAt": None,
                "approvedBy": None,
                "note": None,
            },
            "visualLandscape": {
                "status": "pending",
                "artifact": None,
                "sha256": None,
                "approvedAt": None,
                "approvedBy": None,
                "note": None,
            },
            "visualPortrait": {
                "status": "pending",
                "artifact": None,
                "sha256": None,
                "approvedAt": None,
                "approvedBy": None,
                "note": None,
            },
        },
    }
    (out / "approval-manifest.json").write_text(
        json.dumps(approval_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Project created: {out}")
    print(f"Duration: {config['duration']:.3f}s")
    print(f"Approval manifest: {out / 'approval-manifest.json'}")


if __name__ == "__main__":
    main()
