"""Verify shipped pure-Python modules parse under Python 3.7.

Can run on Python 3.7 directly, or on newer Python via ``ast.parse(..., feature_version=(3, 7))``.
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys
from typing import Iterator
from typing import List
from typing import Tuple

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCAN_ROOTS = (
    _REPO_ROOT / "pkg" / "dcc-mcp-core-semantic" / "python",
    _REPO_ROOT / "scripts",
    _REPO_ROOT / "tests",
)
_SKIP_DIR_PARTS = frozenset({"__pycache__", "wheels", "dist", "build", ".venv"})


def _iter_py_files() -> Iterator[Path]:
    for root in _SCAN_ROOTS:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.py")):
            if _SKIP_DIR_PARTS.intersection(path.relative_to(_REPO_ROOT).parts):
                continue
            yield path


def main() -> int:
    """Scan shipped Python modules and exit non-zero on Python 3.7 syntax errors."""
    failures: List[Tuple[Path, SyntaxError]] = []  # noqa: UP006
    count = 0
    for path in _iter_py_files():
        count += 1
        source = path.read_text(encoding="utf-8")
        try:
            if sys.version_info[:2] == (3, 7):
                compile(source, str(path), "exec")
            else:
                ast.parse(source, filename=str(path), feature_version=(3, 7))
        except SyntaxError as exc:
            failures.append((path, exc))

    if failures:
        for path, exc in failures:
            location = exc.lineno or 0
            sys.stderr.write("{}:{}: {}\n".format(path, location, exc.msg))
        sys.stderr.write("check_py37_syntax: {} file(s) failed Python 3.7 syntax check\n".format(len(failures)))
        return 1

    mode = "native-3.7" if sys.version_info[:2] == (3, 7) else "ast-feature-3.7"
    sys.stdout.write("check_py37_syntax: OK ({} files, {})\n".format(count, mode))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
