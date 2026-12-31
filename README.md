# dcc-mcp-core-semantic

Standalone native Rust semantic embedding backend (`fastembed-rs` + ONNX Runtime)
for [`dcc-mcp-core`](https://github.com/dcc-mcp/dcc-mcp-core).

> **Extraction status (Stage 1 preview):** This repository is extracted from
> `dcc-mcp-core` commit `a84ea09a6ed7f01ba38499345ad9a7cf1ba829f0` as a
> non-publishing preview candidate. PyPI publishing remains owned by
> `dcc-mcp/dcc-mcp-core` until cross-repo compatibility testing and cutover
> approval complete. The baseline version `0.22.7` mirrors the upstream
> extraction snapshot and is never republished from this repository.

## Why a standalone repository?

`crates/dcc-mcp-semantic` has zero runtime dependencies on any `dcc-mcp-*`
crate. It only wraps `fastembed-rs` (with pure-Rust `rustls` TLS transports)
and exposes a single PyO3 class `dcc_mcp_core_semantic._native.NativeEmbedder`.
Extracting it lets the heavy ONNX Runtime build and `manylinux_2_28` wheel
matrix evolve independently without triggering `dcc-mcp-core` ABI rebuilds.

## Compatibility contract

- **PyPI distribution:** `dcc-mcp-core-semantic` (`dependencies = []`)
- **Python import:** `dcc_mcp_core_semantic._native` (`NativeEmbedder`,
  `DEFAULT_MODEL`, `SUPPORTED_MODELS`, `__version__`); top-level re-exports
  `NativeEmbedder`, `OnnxEmbedder` (alias), and `native`
- **Core integration:** consumed by `dcc-mcp-core[semantic]` via
  `OnnxEmbedder._load_backend` (tier 1: native Rust -> tier 2: Python
  `fastembed` -> tier 3: `EmbedderError` with install hint)
- **Python versions:** `>=3.7` (LTS policy through 2028-12-31)
  - `cp37-cp37m` (non-abi3): `manylinux_2_28_x86_64`, `win_amd64`
  - `cp38-abi3` (Python 3.8+): `manylinux_2_28_x86_64`, `win_amd64`,
    `macosx_*_arm64` (Apple Silicon; Intel macOS uses the Python `fastembed`
    fallback because `ort-sys 2.0.0-rc.12` does not publish `x86_64-apple-darwin`
    prebuilt binaries)
- **TLS transport:** pure-Rust `rustls` only (`hf-hub-rustls-tls`,
  `ort-download-binaries-rustls-tls`); `native-tls` and `openssl-sys` are
  banned by `deny.toml`
- **Offline / model cache:** honours `cache_dir` argument and
  `DCC_MCP_EMBED_MODEL_DIR` / `DCC_MCP_EMBED_MODEL` (via `dcc-mcp-core`)

## Supported models

`BAAI/bge-small-en-v1.5` (default, 384-dim), `BAAI/bge-base-en-v1.5`,
`BAAI/bge-large-en-v1.5`, `BAAI/bge-small-zh-v1.5`,
`sentence-transformers/all-MiniLM-L6-v2`,
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`,
`nomic-ai/nomic-embed-text-v1.5`, `intfloat/multilingual-e5-small`.

## Local development (via `vx`)

```bash
vx just fmt-check
vx just lint
vx just test-rust
vx just test-python
vx just deny
vx just build-wheel
vx just receipt
```

Linux wheels target manylinux_2_28. The build verifies the SHA-256 of the
upstream ONNX Runtime 1.24.4 CPU archive, then bundles its shared library
and redistribution notices in the wheel. The static archive previously
required newer glibc and C++ symbols even when the wheel tag check passed.
Recheck both Python ABIs on a clean runtime when updating the archive.

Linux builds require Docker and include license generation and notice staging.

```bash
vx just build-linux abi3
vx just build-linux py37
```

## Consumer verification

Each preview builds with the committed Cargo lockfile. Before uploading the
wheel, CI installs it alongside the native Core 0.22.6 and 0.22.7 wheels in
turn. This tests the actual Core loader, native exports, unknown-model
fallback, missing dependencies and fatal model errors. Core is a test-only
consumer. No runtime dependency on Core is added.

To repeat with an installed pair, run `python -I tests/test_core_compat.py`.
Set `DCC_MCP_EMBED_MODEL_DIR` to a pre-staged default model cache to also
exercise native inference, normalization and repeatability. The default
CI job does not download model weights.

## License

MIT — see [LICENSE](LICENSE), [NOTICE](NOTICE), and [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).
