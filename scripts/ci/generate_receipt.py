#!/usr/bin/env python3
"""Generate SHA-256 checksums and provenance receipt JSON for preview wheels."""

from __future__ import annotations

import argparse
from datetime import datetime
from datetime import timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_sha(root: Path) -> str:
    env_sha = os.environ.get("GITHUB_SHA", "").strip()
    if env_sha:
        return env_sha
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        return completed.stdout.strip() or "unknown"
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _cargo_lock_sha(root: Path) -> str:
    lock_path = root / "Cargo.lock"
    if not lock_path.is_file():
        return "missing"
    return _sha256_file(lock_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("dist/preview-receipt.json"))
    parser.add_argument("--checksums", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("target", nargs="+", help="Wheel files or directories containing .whl files")
    args = parser.parse_args(argv)

    wheels: list[Path] = []
    for raw in args.target:
        path = Path(raw)
        if path.is_dir():
            wheels.extend(sorted(path.glob("*.whl")))
        elif path.is_file() and path.suffix == ".whl":
            wheels.append(path)

    if not wheels:
        print("error: no wheel files found", file=sys.stderr)
        return 1

    root = args.root.resolve()
    artifacts = []
    checksum_lines = []
    for wheel in sorted(wheels, key=lambda p: p.name):
        digest = _sha256_file(wheel)
        size = wheel.stat().st_size
        artifacts.append(
            {
                "filename": wheel.name,
                "size_bytes": size,
                "sha256": digest,
            }
        )
        checksum_lines.append(f"{digest}  {wheel.name}")

    receipt = {
        "schema_version": 1,
        "package": "dcc-mcp-core-semantic",
        "publish_mode": "non_publishing_preview_only",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_sha": _git_sha(root),
        "cargo_lock_sha256": _cargo_lock_sha(root),
        "workflow_run_id": os.environ.get("GITHUB_RUN_ID") or None,
        "repository": os.environ.get("GITHUB_REPOSITORY", "dcc-mcp/dcc-mcp-core-semantic"),
        "artifacts": artifacts,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    checksum_path = args.checksums or args.output.with_name("SHA256SUMS.txt")
    checksum_path.parent.mkdir(parents=True, exist_ok=True)
    checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    print(f"wrote receipt ({len(artifacts)} wheel(s)) to {args.output} and {checksum_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
