#!/usr/bin/env python3
"""Validate legal notice files in dcc-mcp-core-semantic release/preview wheels."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import zipfile

REQUIRED_FILES = ("LICENSE", "NOTICE", "THIRD_PARTY_NOTICES.txt", "THIRD_PARTY_LICENSES.txt")
WHEEL_NOTICE_FILES = REQUIRED_FILES


def _expected_files(root: Path) -> dict[str, bytes]:
    expected: dict[str, bytes] = {}
    for name in REQUIRED_FILES:
        path = root / name
        if not path.is_file():
            raise ValueError(f"repository is missing required notice file {name!r}")
        expected[name] = path.read_bytes()
    return expected


def _member_basename(name: str) -> str:
    return Path(name.replace("\\", "/")).name


def validate_wheel_notices(path: Path, expected: dict[str, bytes]) -> list[str]:
    """Return notice errors for one wheel archive."""
    errors: list[str] = []
    try:
        with zipfile.ZipFile(path) as archive:
            corrupt = archive.testzip()
            if corrupt is not None:
                return [f"{path.name}: corrupt ZIP member {corrupt!r}"]
            members = {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        return [f"{path.name}: cannot inspect wheel: {exc}"]

    if "-manylinux" in path.name:
        runtimes = [
            name
            for name in members
            if name.startswith("dcc_mcp_core_semantic.libs/libonnxruntime-") and name.endswith(".so.1")
        ]
        if len(runtimes) != 1 or not members[runtimes[0]]:
            errors.append(f"{path.name}: expected one bundled ONNX Runtime shared library")
        for notice in ("ONNXRUNTIME-LICENSE.txt", "ONNXRUNTIME-NOTICES.txt"):
            if not members.get(f"dcc_mcp_core_semantic/{notice}", b"").strip():
                errors.append(f"{path.name}: missing {notice}")

    for required_name in WHEEL_NOTICE_FILES:
        matches = [name for name in members if _member_basename(name).lower() == required_name.lower()]
        if not matches:
            errors.append(f"{path.name}: missing {required_name}")
            continue
        expected_bytes = expected[required_name]
        mismatches = [name for name in matches if members[name] != expected_bytes]
        if mismatches:
            errors.append(f"{path.name}: {required_name} mismatch in {mismatches}")
    return errors


def main() -> int:
    """Run the release/preview wheel notice gate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        expected = _expected_files(args.root.resolve())
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    errors: list[str] = []
    for archive in args.archives:
        errors.extend(validate_wheel_notices(archive, expected))
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"release notice gate passed for {len(args.archives)} wheel(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
