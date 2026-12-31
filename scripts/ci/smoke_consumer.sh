#!/usr/bin/env bash
# Test the exact local wheel against the last two published native Core wheels.
set -euo pipefail
shopt -s nullglob
wheels=(pkg/dcc-mcp-core-semantic/wheels/*.whl)
if [[ ${#wheels[@]} -ne 1 ]]; then
  echo "Expected exactly one Semantic wheel" >&2
  exit 1
fi

case "$1" in
  linux-py37)
    # A glibc >= 2.28 runtime is required even though the build image is older.
    docker run --rm --volume "$PWD:/work:ro" --workdir /work \
      python:3.7.17-slim-bullseye bash scripts/ci/smoke_consumer.sh in-container
    exit 0
    ;;
  windows-py37) interpreter="${PYTHON37_EXE:?Windows Python 3.7 is required}" ;;
  linux-abi3|windows-abi3|macos-abi3|in-container) interpreter=python ;;
  *) echo "Unsupported wheel target: $1" >&2; exit 1 ;;
esac

# --no-deps keeps the optional model stack and Server out of this consumer test.
"$interpreter" -m pip install --no-index --no-deps --force-reinstall "${wheels[0]}"
for version in 0.22.6 0.22.7; do
  "$interpreter" -m pip install --only-binary=:all: --no-deps "dcc-mcp-core==$version"
  "$interpreter" -I tests/test_core_compat.py "$version"
done
