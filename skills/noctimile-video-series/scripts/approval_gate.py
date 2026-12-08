#!/usr/bin/env python3
"""Record and verify explicit user approvals for a NOCTIMILE release."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


REQUIRED_GATES = ("audio", "lyrics", "visualLandscape", "visualPortrait")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path) -> dict:
    if not path.is_file():
        raise SystemExit(f"Approval manifest not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data: dict) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def blockers(data: dict) -> list[str]:
    gates = data.get("gates", {})
    blocked = []
    for gate in REQUIRED_GATES:
        status = gates.get(gate, {}).get("status")
        if status not in {"approved", "not-required"}:
            blocked.append(f"{gate}={status or 'missing'}")
    return blocked


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status")
    subparsers.add_parser("check")
    approve = subparsers.add_parser("approve")
    approve.add_argument("--gate", required=True, choices=REQUIRED_GATES)
    approve.add_argument("--artifact", required=True, type=Path)
    approve.add_argument("--note", required=True, help="Quote or concise record of the user's explicit approval")
    approve.add_argument("--approved-by", default="user")
    revoke = subparsers.add_parser("revoke")
    revoke.add_argument("--gate", required=True, choices=REQUIRED_GATES)
    revoke.add_argument("--note", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    manifest_path = args.manifest.expanduser().resolve()
    data = load(manifest_path)
    gates = data.setdefault("gates", {})

    if args.command == "approve":
        artifact = args.artifact.expanduser().resolve()
        if not artifact.is_file():
            raise SystemExit(f"Approval artifact not found: {artifact}")
        gates[args.gate] = {
            "status": "approved",
            "artifact": str(artifact),
            "sha256": sha256(artifact),
            "approvedAt": datetime.now(timezone.utc).isoformat(),
            "approvedBy": args.approved_by,
            "note": args.note.strip(),
        }
        data["status"] = "ready-for-full-render" if not blockers(data) else "awaiting-approval"
        save(manifest_path, data)
    elif args.command == "revoke":
        gates[args.gate] = {
            "status": "pending",
            "artifact": None,
            "sha256": None,
            "approvedAt": None,
            "approvedBy": None,
            "note": args.note.strip(),
        }
        data["status"] = "awaiting-approval"
        save(manifest_path, data)

    blocked = blockers(data)
    print(json.dumps({"status": data.get("status"), "blockers": blocked, "gates": gates}, ensure_ascii=False, indent=2))
    if args.command == "check" and blocked:
        raise SystemExit("Full render blocked: " + ", ".join(blocked))


if __name__ == "__main__":
    main()
