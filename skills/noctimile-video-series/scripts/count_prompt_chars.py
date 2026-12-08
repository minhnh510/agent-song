#!/usr/bin/env python3
"""Count a Suno style prompt exactly as submitted, including spaces and punctuation."""

from __future__ import annotations

import argparse
import json
import sys


LIMIT = 1000
TARGET_MIN = 550
TARGET_MAX = 950


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", help="Prompt text; omit to read stdin verbatim")
    args = parser.parse_args()
    prompt = args.text if args.text is not None else sys.stdin.read()
    count = len(prompt)
    print(
        json.dumps(
            {
                "characters": count,
                "limit": LIMIT,
                "withinLimit": count <= LIMIT,
                "targetRange": [TARGET_MIN, TARGET_MAX],
                "withinTargetRange": TARGET_MIN <= count <= TARGET_MAX,
            }
        )
    )
    if count > LIMIT:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
