# dcc-mcp-core-semantic

Native Rust semantic embeddings for [dcc-mcp-core](https://github.com/dcc-mcp/dcc-mcp-core),
shipped as a separate PyPI wheel so the main `dcc-mcp-core` install stays
free of ONNX Runtime and the ~25-40 MB wheel size that comes with it.

## When to install this

Only when you need dense semantic recall for skill / capability search.
The default `pip install dcc-mcp-core` install ships with a
`HashedEmbedder` (zero-dep, hashing-trick + character n-grams) which is
enough for smaller skill catalogues and tolerates morphology variants
like `render` / `rendering`.

## How to install

```bash
pip install 'dcc-mcp-core[semantic]'
```

This pulls in `dcc-mcp-core-semantic` (this package) plus `fastembed` as a
Python-side fallback on Python 3.8+ platforms where a native wheel is not
available.

To install only the native Rust backend:

```bash
pip install dcc-mcp-core dcc-mcp-core-semantic
```

## Usage

Once installed, `dcc_mcp_core.OnnxEmbedder()` prefers this Rust extension:

```python
from dcc_mcp_core import OnnxEmbedder, VectorSkillIndex

# Loads BAAI/bge-small-en-v1.5 on first use, cached under ~/.cache/fastembed/
# (or wherever DCC_MCP_EMBED_MODEL_DIR points).
emb = OnnxEmbedder()
idx = VectorSkillIndex(embedder=emb)
```

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `DCC_MCP_EMBED_MODEL` | `BAAI/bge-small-en-v1.5` | HuggingFace model name. Must be in `dcc_mcp_core_semantic.native.SUPPORTED_MODELS`. |
| `DCC_MCP_EMBED_MODEL_DIR` | unset (fastembed default) | On-disk cache directory for ONNX model files (offline / firewalled studios). |

## Build from source

```bash
python scripts/release/generate_third_party_licenses.py --output THIRD_PARTY_LICENSES.txt
python scripts/release/stage_package_notices.py
cd pkg/dcc-mcp-core-semantic
maturin build --release --features python-bindings,ext-module,abi3-py38 --out wheels
```

For Python 3.7 (`cp37-cp37m`, non-abi3), omit `abi3-py38` and pass `-i python3.7`.

## License

MIT, extracted from `dcc-mcp-core`. See `LICENSE`, `NOTICE`, and `THIRD_PARTY_NOTICES.txt`.
