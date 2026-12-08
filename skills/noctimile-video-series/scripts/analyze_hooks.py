#!/usr/bin/env python3
"""Suggest energetic, onset-aligned discovery clips from a PCM16 WAV track."""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import wave
from array import array
from pathlib import Path


def percentile(values: list[float], ratio: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * ratio
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def extract_envelope(audio: Path, hop: int = 2048) -> tuple[list[float], float, float]:
    with wave.open(str(audio), "rb") as wav:
        channels = wav.getnchannels()
        rate = wav.getframerate()
        width = wav.getsampwidth()
        frames = wav.getnframes()
        if width != 2:
            raise SystemExit("analyze_hooks.py requires a 16-bit PCM WAV")
        raw_db: list[float] = []
        while True:
            chunk = wav.readframes(hop)
            if not chunk:
                break
            samples = array("h")
            samples.frombytes(chunk)
            if sys.byteorder != "little":
                samples.byteswap()
            if not samples:
                continue
            mean_square = sum(sample * sample for sample in samples) / len(samples)
            rms = math.sqrt(mean_square) / 32768.0
            raw_db.append(20 * math.log10(max(rms, 1e-7)))

    low = percentile(raw_db, 0.08)
    high = percentile(raw_db, 0.96)
    span = max(1e-6, high - low)
    envelope = [max(0.0, min(1.0, (value - low) / span)) for value in raw_db]
    return envelope, hop / rate, frames / rate


def onset_envelope(energy: list[float], lookback: int = 12) -> list[float]:
    onset: list[float] = []
    for index, value in enumerate(energy):
        previous = energy[max(0, index - lookback) : index]
        baseline = statistics.fmean(previous) if previous else value
        onset.append(max(0.0, value - baseline))
    return onset


def estimate_bpm(onset: list[float], step: float) -> float | None:
    best: tuple[float, int] | None = None
    min_lag = max(1, round(60 / 180 / step))
    max_lag = max(min_lag + 1, round(60 / 70 / step))
    for lag in range(min_lag, max_lag + 1):
        score = sum(onset[index] * onset[index - lag] for index in range(lag, len(onset)))
        if best is None or score > best[0]:
            best = (score, lag)
    return round(60 / (best[1] * step), 2) if best else None


def select_hooks(
    energy: list[float],
    onset: list[float],
    step: float,
    duration: float,
    count: int,
    length: float,
) -> list[dict[str, float | int]]:
    window = max(1, round(length / step))
    lead = round(5 / step)
    last = min(len(energy) - window, round((duration - length - 3) / step))
    candidates: dict[float, float] = {}

    for start_index in range(lead, max(lead + 1, last), 3):
        segment = energy[start_index : start_index + window]
        attacks = onset[start_index : start_index + window]
        if not segment:
            continue
        early = onset[start_index : min(len(onset), start_index + round(2 / step))]
        mean_energy = statistics.fmean(segment)
        variation = statistics.pstdev(segment) if len(segment) > 1 else 0.0
        score = (
            mean_energy * 0.58
            + max(attacks, default=0.0) * 0.18
            + max(early, default=0.0) * 0.16
            + variation * 0.08
        )

        search_radius = round(0.9 / step)
        left = max(lead, start_index - search_radius)
        right = min(last, start_index + search_radius)
        aligned_index = max(range(left, right + 1), key=lambda index: onset[index])
        aligned = max(0.0, min(duration - length, aligned_index * step))
        candidates[round(aligned, 3)] = max(score, candidates.get(round(aligned, 3), 0.0))

    chosen: list[tuple[float, float]] = []
    # Keep discovery clips meaningfully distinct; allow a small gap between them.
    min_gap = max(15.0, length * 1.1)
    for start, score in sorted(candidates.items(), key=lambda item: item[1], reverse=True):
        if all(abs(start - existing[0]) >= min_gap for existing in chosen):
            chosen.append((start, score))
        if len(chosen) == count:
            break

    if len(chosen) < count:
        spacing = max(length, (duration - length - 10) / max(1, count - 1))
        for index in range(count):
            start = round(min(duration - length, 5 + index * spacing), 3)
            if all(abs(start - existing[0]) >= min_gap * 0.75 for existing in chosen):
                chosen.append((start, 0.0))
            if len(chosen) == count:
                break

    chosen.sort(key=lambda item: item[0])
    return [
        {
            "index": index + 1,
            "start": round(start, 3),
            "end": round(start + length, 3),
            "score": round(score, 4),
        }
        for index, (start, score) in enumerate(chosen[:count])
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", required=True, type=Path)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--length", type=float, default=20.0)
    parser.add_argument("--json", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audio = args.audio.expanduser().resolve()
    if not audio.is_file():
        raise SystemExit(f"Audio not found: {audio}")
    energy, step, duration = extract_envelope(audio)
    onset = onset_envelope(energy)
    hooks = select_hooks(energy, onset, step, duration, args.count, args.length)
    result = {
        "audio": str(audio),
        "duration": round(duration, 3),
        "clipLength": args.length,
        "estimatedBpm": estimate_bpm(onset, step),
        "hooks": hooks,
    }
    destination = args.json.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Estimated BPM: {result['estimatedBpm']}")
    for hook in hooks:
        print(f"Short {hook['index']:02d}: {hook['start']:.3f}s - {hook['end']:.3f}s (score {hook['score']:.4f})")
    print(f"Hook manifest: {destination}")


if __name__ == "__main__":
    main()
