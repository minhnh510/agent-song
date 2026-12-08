#!/usr/bin/env python3
"""Run multilingual whisper.cpp transcription for NOCTIMILE lyric timing evidence."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path


MODEL_BASE_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main"
MODEL_SIZES = ("tiny", "base", "small", "medium")
WHISPER_CANDIDATES = (
    Path("/opt/homebrew/opt/whisper-cpp/bin/whisper-cli"),
    Path("/usr/local/bin/whisper-cli"),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, type=Path, help="WAV, FLAC, MP3, or OGG input")
    parser.add_argument("--out-prefix", required=True, type=Path, help="Output path without extension")
    parser.add_argument("--language", default="auto", help="ISO language code such as vi, ja, ko, zh, or en")
    parser.add_argument("--model", type=Path, help="Explicit multilingual whisper.cpp model")
    parser.add_argument("--model-size", choices=MODEL_SIZES, default="small")
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--offset", type=float, default=0.0, help="Start position in seconds")
    parser.add_argument("--duration", type=float, default=0.0, help="Duration in seconds; 0 means remainder")
    parser.add_argument("--prompt", help="Canonical lyric excerpt for a difficult section")
    parser.add_argument(
        "--download-model",
        action="store_true",
        help="Download a missing multilingual model into ~/.cache/whisper.cpp",
    )
    return parser.parse_args()


def find_whisper_cli() -> Path:
    discovered = shutil.which("whisper-cli")
    if discovered:
        return Path(discovered)
    for candidate in WHISPER_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise SystemExit("whisper-cli not found. Install it with: brew install whisper-cpp")


def default_model_path(size: str) -> Path:
    return Path.home() / ".cache" / "whisper.cpp" / f"ggml-{size}.bin"


def download_model(model: Path, size: str) -> None:
    model.parent.mkdir(parents=True, exist_ok=True)
    url = f"{MODEL_BASE_URL}/ggml-{size}.bin"
    print(f"Downloading multilingual model: {url}", flush=True)
    with tempfile.NamedTemporaryFile(
        prefix=f".{model.name}.",
        suffix=".part",
        dir=model.parent,
        delete=False,
    ) as temp_file:
        temp_path = Path(temp_file.name)
    try:
        with urllib.request.urlopen(url) as response, temp_path.open("wb") as output:
            shutil.copyfileobj(response, output)
        if temp_path.stat().st_size < 1_000_000:
            raise RuntimeError("downloaded model is unexpectedly small")
        temp_path.replace(model)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise


def validate_args(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    audio = args.audio.expanduser().resolve()
    if not audio.is_file():
        raise SystemExit(f"Audio input not found: {audio}")
    if args.threads < 1:
        raise SystemExit("--threads must be at least 1")
    if args.offset < 0 or args.duration < 0:
        raise SystemExit("--offset and --duration must be non-negative")

    if args.model:
        model = args.model.expanduser().resolve()
        if args.download_model and not model.exists():
            raise SystemExit("--download-model only supports the default --model-size cache path")
    else:
        model = default_model_path(args.model_size)
        if not model.exists() and args.download_model:
            download_model(model, args.model_size)
    if not model.is_file():
        raise SystemExit(
            f"Whisper model not found: {model}\n"
            f"Re-run with --download-model or pass --model /absolute/model.bin"
        )
    if model.name.endswith(".en.bin") and args.language not in {"en", "auto"}:
        raise SystemExit("Do not use an English-only .en model for multilingual lyrics")

    out_prefix = args.out_prefix.expanduser().resolve()
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    return audio, model, out_prefix


def run_transcription(args: argparse.Namespace, audio: Path, model: Path, out_prefix: Path) -> Path:
    command = [
        str(find_whisper_cli()),
        "-m",
        str(model),
        "-f",
        str(audio),
        "-l",
        args.language,
        "-t",
        str(args.threads),
        "-bs",
        "5",
        "-bo",
        "5",
        "-sow",
        "-ojf",
        "-of",
        str(out_prefix),
        "-np",
    ]
    if args.offset:
        command.extend(("-ot", str(round(args.offset * 1000))))
    if args.duration:
        command.extend(("-d", str(round(args.duration * 1000))))
    if args.prompt:
        command.extend(("--prompt", args.prompt))

    subprocess.run(command, check=True)
    output = Path(f"{out_prefix}.json")
    if not output.is_file():
        raise SystemExit(f"whisper-cli completed without producing JSON: {output}")
    return output


def summarize(output: Path, audio: Path, model: Path, args: argparse.Namespace) -> None:
    payload = json.loads(output.read_text(encoding="utf-8"))
    segments = payload.get("transcription")
    if not isinstance(segments, list) or not segments:
        raise SystemExit(f"Whisper JSON has no transcription segments: {output}")
    nonempty = [segment for segment in segments if str(segment.get("text", "")).strip()]
    summary = {
        "status": "asr-evidence-only",
        "audio": str(audio),
        "model": str(model),
        "language": args.language,
        "offsetSeconds": args.offset,
        "durationSeconds": args.duration,
        "segmentCount": len(nonempty),
        "output": str(output),
        "canonicalLyricsModified": False,
        "next": "Map reviewed timestamps onto canonical lyrics; reject hallucinations before build_lyrics.py.",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main() -> None:
    args = parse_args()
    audio, model, out_prefix = validate_args(args)
    output = run_transcription(args, audio, model, out_prefix)
    summarize(output, audio, model, args)


if __name__ == "__main__":
    main()
