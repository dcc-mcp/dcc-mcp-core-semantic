"""Public API smoke tests for dcc_mcp_core_semantic."""

from __future__ import annotations

import pytest


def test_semantic_public_api() -> None:
    """Ensure the expected public API is exported when the native wheel is installed."""
    try:
        import dcc_mcp_core_semantic
        from dcc_mcp_core_semantic import _native
    except ImportError:
        pytest.skip("dcc-mcp-core-semantic native extension not installed")

    assert hasattr(dcc_mcp_core_semantic, "NativeEmbedder")
    assert hasattr(dcc_mcp_core_semantic, "OnnxEmbedder")
    assert dcc_mcp_core_semantic.NativeEmbedder is dcc_mcp_core_semantic.OnnxEmbedder
    assert dcc_mcp_core_semantic.NativeEmbedder is _native.NativeEmbedder
    assert dcc_mcp_core_semantic.native is _native
    assert dcc_mcp_core_semantic.__version__ == _native.__version__
    assert _native.DEFAULT_MODEL == "BAAI/bge-small-en-v1.5"
    assert _native.DEFAULT_MODEL in _native.SUPPORTED_MODELS


def test_unknown_model_raises_runtime_error_with_supported_list() -> None:
    """Unknown model names must surface the exact error fragment Core matches on."""
    try:
        import dcc_mcp_core_semantic
    except ImportError:
        pytest.skip("dcc-mcp-core-semantic native extension not installed")

    with pytest.raises(RuntimeError, match="unknown embedding model"):
        dcc_mcp_core_semantic.NativeEmbedder(model_name="does-not-exist/model")
