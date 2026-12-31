#!/usr/bin/env bash
# Build a self-contained manylinux_2_28 wheel for CPython 3.7 or the 3.8+ stable ABI.
set -euo pipefail

default_image="ghcr.io/pyo3/maturin:v1.13.3"
case "${1:-abi3}" in
  abi3)
    builder_image="${SEMANTIC_BUILDER_IMAGE:-$default_image}"
    maturin_args=(--features python-bindings,ext-module,abi3-py38)
    ;;
  py37)
    builder_image="${SEMANTIC_PY37_BUILDER_IMAGE:-$default_image}"
    maturin_args=(--features python-bindings,ext-module -i python3.7)
    ;;
  *)
    echo "::error::unknown mode '$1' (expected abi3 or py37)" >&2
    exit 1
    ;;
esac

cd "$(dirname "${BASH_SOURCE[0]}")/../.."

# The static archive selected by ort-sys uses newer unversioned glibc and
# libstdc++ symbols. Auditwheel cannot infer their required runtime versions.
# Use the upstream CPU build matching fastembed's ORT API 24, verify the
# archive before extraction and let maturin bundle the shared library.
ort_version=1.24.4
ort_sha256=3a211fbea252c1e66290658f1b735b772056149f28321e71c308942cdb54b747
ort_name="onnxruntime-linux-x64-$ort_version"
runtime="$(mktemp -d)"
trap 'rm -rf -- "$runtime"' EXIT
curl --proto '=https' --proto-redir '=https' --fail --show-error --silent --location --retry 3 \
  "https://github.com/microsoft/onnxruntime/releases/download/v$ort_version/$ort_name.tgz" \
  --output "$runtime/runtime.tgz"
printf '%s  %s\n' "$ort_sha256" "$runtime/runtime.tgz" | sha256sum --check -
tar -xzf "$runtime/runtime.tgz" -C "$runtime" --strip-components=1

# Stage the additional runtime notices only in this isolated packaging tree.
mkdir -p pkg/dcc-mcp-core-semantic/wheels
docker run --rm \
  --entrypoint /bin/bash \
  -v "$PWD:/io:ro" \
  -v "$runtime:/opt/runtime:ro" \
  -v "$PWD/pkg/dcc-mcp-core-semantic/wheels:/out" \
  -e ORT_LIB_PATH=/opt/runtime/lib \
  -e ORT_PREFER_DYNAMIC_LINK=1 \
  -e ORT_SKIP_DOWNLOAD=1 \
  -e LD_LIBRARY_PATH=/opt/runtime/lib \
  "$builder_image" -c '
    set -euo pipefail
    mkdir /build
    cp -r /io/{.cargo,Cargo.toml,Cargo.lock,crates,pkg,rust-toolchain.toml,LICENSE,NOTICE,README.md,THIRD_PARTY*} /build
    cd /build/pkg/dcc-mcp-core-semantic
    cp /opt/runtime/LICENSE python/dcc_mcp_core_semantic/ONNXRUNTIME-LICENSE.txt
    cp /opt/runtime/ThirdPartyNotices.txt python/dcc_mcp_core_semantic/ONNXRUNTIME-NOTICES.txt
    maturin build --release --locked --manylinux 2_28 --auditwheel repair --out /out "$@"
  ' build "${maturin_args[@]}"

if command -v sudo >/dev/null 2>&1; then
  sudo chown -R "$(id -u):$(id -g)" pkg/dcc-mcp-core-semantic/wheels
fi
