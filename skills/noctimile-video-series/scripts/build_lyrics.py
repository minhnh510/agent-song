#!/usr/bin/env python3
"""Validate timed lyrics and build non-overlapping NOCTIMILE ASS tracks."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Line:
    start: float
    end: float
    text: str
    kind: str


@dataclass(frozen=True)
class Event:
    start_cs: int
    end_cs: int
    text: str
    kind: str


def load_lines(path: Path) -> tuple[list[Line], int]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        source: Any = payload.get("lines", payload.get("lyrics"))
    else:
        source = payload
    if not isinstance(source, list):
        raise SystemExit("Timing JSON must be an array or contain a lines/lyrics array")

    lines: list[Line] = []
    removed = 0
    for index, item in enumerate(source):
        if not isinstance(item, dict):
            raise SystemExit(f"Line {index + 1} is not an object")
        text = " ".join(str(item.get("text", "")).split())
        kind = str(item.get("type", item.get("kind", "lyric"))).lower()
        if kind in {"section", "header", "direction"} or (text.startswith("[") and text.endswith("]")):
            removed += 1
            continue
        if kind not in {"lyric", "signature"}:
            kind = "lyric"
        try:
            start = float(item["start"])
            end = float(item["end"])
        except (KeyError, TypeError, ValueError) as error:
            raise SystemExit(f"Line {index + 1} has invalid start/end") from error
        if not text:
            raise SystemExit(f"Line {index + 1} has empty text")
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or start >= end:
            raise SystemExit(f"Line {index + 1} has invalid range: {start}..{end}")
        lines.append(Line(start, end, text, kind))

    lines.sort(key=lambda line: (line.start, line.end))
    for previous, current in zip(lines, lines[1:]):
        if current.start < previous.end - 1e-9:
            raise SystemExit(
                f"Source lyric overlap: {previous.text!r} ({previous.start:.3f}..{previous.end:.3f}) and "
                f"{current.text!r} ({current.start:.3f}..{current.end:.3f})"
            )
    if not lines:
        raise SystemExit("No lyric lines remain after removing section labels")
    return lines, removed


def to_events(lines: list[Line], pre_roll: float, post_roll: float, next_gap: float) -> list[Event]:
    events: list[Event] = []
    for index, line in enumerate(lines):
        display_start = max(0.0, line.start - pre_roll)
        display_end = line.end + post_roll
        if index + 1 < len(lines):
            display_end = min(display_end, lines[index + 1].start - next_gap)
        start_cs = max(0, int(round(display_start * 100)))
        end_cs = int(round(display_end * 100))
        if end_cs <= start_cs:
            raise SystemExit(f"Display window collapsed after padding: {line.text!r}")
        events.append(Event(start_cs, end_cs, line.text, line.kind))
    return events


def overlap_report(events: list[Event]) -> tuple[int, int]:
    points: list[tuple[int, int]] = []
    overlaps = 0
    for event in events:
        points.append((event.start_cs, 1))
        points.append((event.end_cs, -1))
    # End before start at the same centisecond means touching events do not overlap.
    points.sort(key=lambda item: (item[0], item[1]))
    active = 0
    maximum = 0
    for _, delta in points:
        active += delta
        maximum = max(maximum, active)
    for previous, current in zip(events, events[1:]):
        if current.start_cs < previous.end_cs:
            overlaps += 1
    return overlaps, maximum


def ass_time(centiseconds: int) -> str:
    hours, remainder = divmod(centiseconds, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    seconds, cs = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{seconds:02d}.{cs:02d}"


def escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def make_ass(events: list[Event], width: int, height: int, title: str, output: Path) -> None:
    vertical = height > width
    lyric_size = 61 if vertical else 62
    lyric_margin = 330 if vertical else 170
    font = "Helvetica Neue"
    header = f"""[Script Info]
Title: {title}
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Lyric,{font},{lyric_size},&H00FFFFFF,&H00FFFFFF,&H581A050D,&H98020718,1,0,0,0,100,100,1,0,1,2.6,2.2,2,80,80,{lyric_margin},1
Style: Signature,{font},{lyric_size + 6},&H00FFFFFF,&H00FFFFFF,&H681A050D,&H98020718,1,0,0,0,100,100,7,0,1,2.8,2.4,2,80,80,{lyric_margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    dialogue = []
    for event in events:
        style = "Signature" if event.kind == "signature" else "Lyric"
        fade = "{\\fad(100,150)}" if event.kind == "signature" else "{\\fad(60,100)}"
        dialogue.append(
            f"Dialogue: 2,{ass_time(event.start_cs)},{ass_time(event.end_cs)},{style},,0,0,0,,{fade}{escape_ass(event.text)}"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(header + "\n".join(dialogue) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing-json", required=True, type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--landscape-out", type=Path)
    parser.add_argument("--portrait-out", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--duration", type=float)
    parser.add_argument("--pre-roll", type=float, default=0.04)
    parser.add_argument("--post-roll", type=float, default=0.16)
    parser.add_argument("--next-gap", type=float, default=0.06)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.landscape_out and not args.portrait_out:
        raise SystemExit("Pass --landscape-out and/or --portrait-out")
    if min(args.pre_roll, args.post_roll, args.next_gap) < 0:
        raise SystemExit("Padding/gap values must be non-negative")
    timing_path = args.timing_json.expanduser().resolve()
    lines, removed = load_lines(timing_path)
    if args.duration is not None and lines[-1].end > args.duration + 0.01:
        raise SystemExit(f"Last lyric ends at {lines[-1].end:.3f}s after duration {args.duration:.3f}s")
    events = to_events(lines, args.pre_roll, args.post_roll, args.next_gap)
    overlaps, maximum = overlap_report(events)
    if overlaps or maximum > 1:
        raise SystemExit(f"Lyric QA failed after centisecond quantization: overlaps={overlaps}, max={maximum}")
    if args.landscape_out:
        make_ass(events, 1920, 1080, args.title, args.landscape_out.expanduser().resolve())
    if args.portrait_out:
        make_ass(events, 1080, 1920, args.title, args.portrait_out.expanduser().resolve())
    report = {
        "schemaVersion": "1.0",
        "source": str(timing_path),
        "lineCount": len(events),
        "sectionLabelsRemoved": removed,
        "overlapCount": overlaps,
        "maxSimultaneousLines": maximum,
        "displayPaddingSeconds": {
            "preRoll": args.pre_roll,
            "postRoll": args.post_roll,
            "nextRawStartGap": args.next_gap,
        },
    }
    if args.report:
        report_path = args.report.expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
