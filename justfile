set shell := ["bash", "-euo", "pipefail", "-c"]
set windows-shell := ["pwsh", "-NoLogo", "-Command"]

# Check formatting across the Rust workspace.
fmt-check:
    cargo fmt --all -- --check

# Format Rust sources in place.
fmt:
    cargo fmt --all

# Run clippy for default and python-bindings features.
lint:
    cargo clippy --locked --workspace --all-targets -- -D warnings
    cargo clippy --locked --workspace --features python-bindings --all-targets -- -D warnings

# Run Rust unit tests (fastembed-backend enabled for registry & error tests).
test-rust:
    cargo test --locked --workspace --features fastembed-backend --lib

# Run Python unit and contract tests.
test-python:
    pytest tests/

# Run cargo-deny security, license, ban, and source checks.
deny:
    cargo deny check

# Verify pure-Python files parse under Python 3.7.
py37-check:
    python3.7 scripts/check_py37_syntax.py

# Generate THIRD_PARTY_LICENSES.txt from Cargo.lock and SPDX corpus.
licenses:
    python scripts/release/generate_third_party_licenses.py --output THIRD_PARTY_LICENSES.txt

# Stage THIRD_PARTY_NOTICES.txt and THIRD_PARTY_LICENSES.txt into package roots.
stage-notices:
    python scripts/release/stage_package_notices.py

# Build the abi3 release wheel for the current host platform.
build-wheel: licenses stage-notices
    cd pkg/dcc-mcp-core-semantic && maturin build --release --locked --features python-bindings,ext-module,abi3-py38 --out wheels

# Build Linux manylinux_2_28 wheels via Docker (mode: abi3 or py37).
build-linux mode="abi3": licenses stage-notices
    bash scripts/release/build_manylinux_semantic_wheel.sh {{mode}}

# Validate built wheels and emit SHA-256 + provenance receipt JSON.
receipt wheel_dir="pkg/dcc-mcp-core-semantic/wheels" output="dist/preview-receipt.json":
    python scripts/ci/generate_receipt.py --output {{output}} {{wheel_dir}}
