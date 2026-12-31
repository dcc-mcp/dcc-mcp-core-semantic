#!/usr/bin/env bash
# Build the `dcc-mcp-core-semantic` wheel inside a manylinux maturin container.
#
# Modes:
#   abi3  -> cp38-abi3 wheel for CPython 3.8+ (forces abi3-py38 feature)
#   py37  -> cp37-cp37m non-abi3 wheel for embedded Python 3.7 DCC hosts
#
# Why manylinux_2_28?
#   fastembed-rs pulls `ort` (ONNX Runtime), which requires glibc >= 2.27.
#   The maturin v1.13.3 image is based on manylinux2014 (glibc 2.17) and
#   `--manylinux 2_28` forward-tags the produced wheel while glibc 2.17
#   remains a strict subset of 2.28. Both transports use pure-Rust rustls
#   (`hf-hub-rustls-tls`, `ort-download-binaries-rustls-tls`), so no
#   OpenSSL headers are required inside the container.
#
# Override builder image via SEMANTIC_BUILDER_IMAGE (abi3) or
# SEMANTIC_PY37_BUILDER_IMAGE (py37) once an alternate image is published.
set -euo pipefail

mode="${1:-abi3}"
default_image="ghcr.io/pyo3/maturin:v1.13.3"

case "$mode" in
  abi3)
    builder_image="${SEMANTIC_BUILDER_IMAGE:-$default_image}"
    maturin_args=(--features python-bindings,ext-module,abi3-py38)
    ;;
  py37)
    builder_image="${SEMANTIC_PY37_BUILDER_IMAGE:-$default_image}"
    maturin_args=(--features python-bindings,ext-module -i python3.7)
    ;;
  *)
    echo "::error::unknown mode '$mode' (expected abi3|py37)" >&2
    exit 1
    ;;
esac

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$repo_root"

maturin_args_str="${maturin_args[*]}"
# Override entrypoint to `/bin/sh` because `ghcr.io/pyo3/maturin` declares
# `maturin` as its ENTRYPOINT.
docker run --rm \
  --entrypoint /bin/sh \
  -v "$PWD:/io" \
  -e CARGO_TARGET_DIR=/io/target-manylinux-semantic \
  -w /io/pkg/dcc-mcp-core-semantic \
  "$builder_image" \
  -c "maturin build --release --locked --manylinux 2_28 --out wheels ${maturin_args_str}"

if command -v sudo >/dev/null 2>&1; then
  sudo chown -R "$(id -u):$(id -g)" pkg/dcc-mcp-core-semantic/wheels
fi
