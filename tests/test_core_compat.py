"""Compatibility tests mirroring dcc-mcp-core's OnnxEmbedder._load_backend contract."""

from __future__ import annotations

import importlib
import sys
import types

import pytest


def _make_fake_native_module(behavior):
    mod = types.ModuleType("dcc_mcp_core_semantic")
    native = types.ModuleType("dcc_mcp_core_semantic._native")
    native.__version__ = "0.22.7"
    native.DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
    native.SUPPORTED_MODELS = ["BAAI/bge-small-en-v1.5"]
    native.NativeEmbedder = behavior
    mod._native = native
    mod.native = native
    mod.NativeEmbedder = behavior
    mod.OnnxEmbedder = behavior
    return mod, native


def _load_backend_like_core(model_name: str, cache_dir: str | None) -> tuple[str, object]:
    """Mirror OnnxEmbedder._load_backend's three-tier selection contract."""
    try:
        from dcc_mcp_core_semantic import native as _native
    except ImportError:
        _native = None
    if _native is not None:
        try:
            backend = _native.NativeEmbedder(model_name=model_name, cache_dir=cache_dir)
        except Exception as exc:
            if "unknown embedding model" not in str(exc):
                raise RuntimeError(
                    f"dcc-mcp-core-semantic native backend failed for {model_name!r}: {exc}"
                ) from exc
        else:
            return "native", backend

    try:
        from fastembed import TextEmbedding
    except ImportError as exc:
        raise RuntimeError(
            "OnnxEmbedder requires the 'semantic' extra. Install with: pip install 'dcc-mcp-core[semantic]'"
        ) from exc
    return "python-fastembed", TextEmbedding(model_name=model_name, cache_dir=cache_dir)


def test_tier1_native_selected_when_available(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str | None, str | None]] = []

    class _StubNative:
        def __init__(self, model_name=None, cache_dir=None) -> None:
            calls.append((model_name, cache_dir))

    mod, native = _make_fake_native_module(_StubNative)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic", mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic._native", native)
    tier, backend = _load_backend_like_core("BAAI/bge-small-en-v1.5", "/shared/cache")
    assert tier == "native"
    assert isinstance(backend, _StubNative)
    assert calls == [("BAAI/bge-small-en-v1.5", "/shared/cache")]


def test_unknown_model_falls_through_to_python_fastembed(monkeypatch: pytest.MonkeyPatch) -> None:
    def _reject(model_name=None, cache_dir=None):
        raise RuntimeError(f"unknown embedding model {model_name!r}; supported models: BAAI/bge-small-en-v1.5")

    mod, native = _make_fake_native_module(_reject)
    fake_fastembed = types.ModuleType("fastembed")
    fake_fastembed.TextEmbedding = lambda model_name=None, cache_dir=None: ("py", model_name, cache_dir)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic", mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic._native", native)
    monkeypatch.setitem(sys.modules, "fastembed", fake_fastembed)

    tier, backend = _load_backend_like_core("custom/unsupported", None)
    assert tier == "python-fastembed"
    assert backend == ("py", "custom/unsupported", None)


def test_offline_load_failure_surfaces_fatal_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail(model_name=None, cache_dir=None):
        raise RuntimeError("fastembed load failed for 'BAAI/bge-small-en-v1.5': offline")

    mod, native = _make_fake_native_module(_fail)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic", mod)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic._native", native)

    with pytest.raises(RuntimeError, match="dcc-mcp-core-semantic native backend failed"):
        _load_backend_like_core("BAAI/bge-small-en-v1.5", "/empty/offline/cache")


def test_missing_backends_raise_install_hint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic", None)
    monkeypatch.setitem(sys.modules, "dcc_mcp_core_semantic._native", None)
    monkeypatch.setitem(sys.modules, "fastembed", None)

    with pytest.raises(RuntimeError, match="pip install 'dcc-mcp-core\\[semantic\\]'"):
        _load_backend_like_core("BAAI/bge-small-en-v1.5", None)


def test_real_core_onnx_embedder_integration_if_installed() -> None:
    """When both dcc-mcp-core and dcc-mcp-core-semantic are installed, verify real integration."""
    try:
        core_ve = importlib.import_module("dcc_mcp_core.vector_embedder")
        importlib.import_module("dcc_mcp_core_semantic._native")
    except ImportError:
        pytest.skip("dcc-mcp-core and/or dcc-mcp-core-semantic native wheel not installed")

    # Verify config resolution still works alongside native backend
    name, cache = core_ve.OnnxEmbedder._resolve_config(None, None, env={})
    assert name == "BAAI/bge-small-en-v1.5"
    assert cache is None
