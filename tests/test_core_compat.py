"""Exercise the published Core loader with the installed Semantic wheel."""

from __future__ import annotations

import math
import os
import sys
import types
import unittest
from importlib.util import find_spec
from unittest.mock import patch

try:
    from dcc_mcp_core.vector_embedder import EmbedderError, OnnxEmbedder
except ModuleNotFoundError as exc:
    if __name__ == "__main__" or exc.name != "dcc_mcp_core":
        raise
    raise unittest.SkipTest("install the Core test dependency for loader tests") from exc


class CoreConsumerTests(unittest.TestCase):
    """Verify fallback and fatal errors using the consumer's actual loader."""

    def test_absent_backends_explain_install(self) -> None:
        with patch.dict(sys.modules, {"dcc_mcp_core_semantic": None, "fastembed": None}):
            self.assertRaisesRegex(EmbedderError, r"dcc-mcp-core\[semantic\]", OnnxEmbedder)

    def test_offline_load_failure_is_fatal(self) -> None:
        # The native loader reports model download errors as RuntimeError.
        # Core must preserve that error even if another backend is available.
        def offline(**kwargs):
            raise RuntimeError("model unavailable offline")

        companion = types.ModuleType("dcc_mcp_core_semantic")
        companion.native = types.SimpleNamespace(NativeEmbedder=offline)
        with patch.dict(sys.modules, {"dcc_mcp_core_semantic": companion}):
            self.assertRaisesRegex(EmbedderError, "model unavailable offline", OnnxEmbedder)


@unittest.skipUnless(find_spec("dcc_mcp_core_semantic"), "requires installed Semantic wheel")
class InstalledWheelTests(unittest.TestCase):
    """Exercise the native binding without network-dependent model downloads."""

    def test_native_exports_and_unknown_model_fallback(self) -> None:
        import dcc_mcp_core_semantic as semantic
        from dcc_mcp_core_semantic import _native

        self.assertIs(semantic.native, _native)
        self.assertIs(semantic.NativeEmbedder, _native.NativeEmbedder)
        self.assertIs(semantic.OnnxEmbedder, semantic.NativeEmbedder)
        self.assertEqual(semantic.__version__, _native.__version__)
        self.assertEqual(_native.DEFAULT_MODEL, OnnxEmbedder.DEFAULT_MODEL)
        self.assertIn(_native.DEFAULT_MODEL, _native.SUPPORTED_MODELS)
        unknown = "custom/unsupported"
        with self.assertRaisesRegex(RuntimeError, "unknown embedding model"):
            semantic.NativeEmbedder(model_name=unknown)

        calls = []

        class PythonBackend:
            def __init__(self, model_name, cache_dir):
                calls.append((model_name, cache_dir))

            def embed(self, texts):
                return [[3.0, 4.0] for _ in texts]

        fallback = types.ModuleType("fastembed")
        fallback.TextEmbedding = PythonBackend
        with patch.dict(sys.modules, {"fastembed": fallback}):
            embedder = OnnxEmbedder(model_name=unknown, cache_dir="model-cache")
            self.assertEqual(embedder.backend_name, "python-fastembed")
            self.assertEqual(calls, [(unknown, "model-cache")])
            self.assertEqual(embedder.dim, 2)
            self.assertAlmostEqual(embedder.embed("mesh")[0], 0.6)

    @unittest.skipUnless(os.environ.get("DCC_MCP_EMBED_MODEL_DIR"), "requires pre-staged default model")
    def test_cached_native_embeddings(self) -> None:
        model = OnnxEmbedder(model_name="BAAI/bge-small-en-v1.5")
        self.assertEqual(model.backend_name, "native")
        self.assertEqual(model.dim, 384)
        a, b, blank = model.embed_batch(["freeze transforms", "bake lighting", ""])
        self.assertEqual(len(a), 384)
        self.assertEqual(len(b), 384)
        self.assertAlmostEqual(sum(v * v for v in a), 1.0)
        self.assertTrue(all(math.isfinite(v) for v in a))
        self.assertNotEqual(a, b)
        self.assertEqual(list(blank), [0.0] * 384)
        repeated = model.embed("freeze transforms")
        self.assertEqual(len(repeated), len(a))
        for left, right in zip(a, repeated):
            self.assertAlmostEqual(left, right, places=5)


if __name__ == "__main__":
    # The smoke job must fail if pip selected the pure Python Core fallback.
    from dcc_mcp_core import _core
    from dcc_mcp_core_semantic import _native

    print(f"Python {sys.version.split()[0]} Core {_core.__version__} Semantic {_native.__version__}")
    if len(sys.argv) == 2:
        expected = sys.argv.pop()
        if _core.__version__ != expected:
            raise RuntimeError("unexpected Core version, expected " + expected)
    unittest.main(verbosity=2)
