"""Tests for the semantic wheel contract validator."""

from __future__ import annotations

from pathlib import Path
import sys
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))

from check_python_wheel import validate_wheel
from check_release_notices import REQUIRED_FILES, validate_wheel_notices
from python_support_contract import load_contract


def _build_synthetic_wheel(
    path: Path,
    *,
    tag: str,
    ext_name: str,
    requires_python: str = ">=3.7",
    root_is_purelib: str = "false",
) -> None:
    dist_info = "dcc_mcp_core_semantic-0.22.7.dist-info"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("dcc_mcp_core_semantic/__init__.py", "__version__ = '0.22.7'\n")
        archive.writestr(ext_name, b"binary")
        archive.writestr(
            f"{dist_info}/METADATA",
            f"Metadata-Version: 2.1\nName: dcc-mcp-core-semantic\nVersion: 0.22.7\nRequires-Python: {requires_python}\n",
        )
        archive.writestr(
            f"{dist_info}/WHEEL",
            f"Wheel-Version: 1.0\nGenerator: maturin\nRoot-Is-Purelib: {root_is_purelib}\nTag: {tag}\n",
        )


def test_accepts_valid_abi3_linux_wheel(tmp_path: Path) -> None:
    wheel = tmp_path / "dcc_mcp_core_semantic-0.22.7-cp38-abi3-manylinux_2_28_x86_64.whl"
    _build_synthetic_wheel(
        wheel,
        tag="cp38-abi3-manylinux_2_28_x86_64",
        ext_name="dcc_mcp_core_semantic/_native.abi3.so",
    )
    assert validate_wheel(wheel, "semantic_abi3", "linux-x86_64", load_contract(REPO_ROOT)) == []


def test_accepts_valid_cp37_windows_wheel(tmp_path: Path) -> None:
    wheel = tmp_path / "dcc_mcp_core_semantic-0.22.7-cp37-cp37m-win_amd64.whl"
    _build_synthetic_wheel(
        wheel,
        tag="cp37-cp37m-win_amd64",
        ext_name="dcc_mcp_core_semantic/_native.cp37-win_amd64.pyd",
    )
    assert validate_wheel(wheel, "semantic_native_py37", "windows-x86_64", load_contract(REPO_ROOT)) == []


def test_rejects_manylinux2014_platform_tag(tmp_path: Path) -> None:
    wheel = tmp_path / "dcc_mcp_core_semantic-0.22.7-cp38-abi3-manylinux2014_x86_64.whl"
    _build_synthetic_wheel(
        wheel,
        tag="cp38-abi3-manylinux2014_x86_64",
        ext_name="dcc_mcp_core_semantic/_native.abi3.so",
    )
    errors = validate_wheel(wheel, "semantic_abi3", "linux-x86_64", load_contract(REPO_ROOT))
    assert any("not allowed" in err for err in errors)


def test_rejects_missing_requires_python_37(tmp_path: Path) -> None:
    wheel = tmp_path / "dcc_mcp_core_semantic-0.22.7-cp38-abi3-win_amd64.whl"
    _build_synthetic_wheel(
        wheel,
        tag="cp38-abi3-win_amd64",
        ext_name="dcc_mcp_core_semantic/_native.pyd",
        requires_python=">=3.8",
    )
    errors = validate_wheel(wheel, "semantic_abi3", "windows-x86_64", load_contract(REPO_ROOT))
    assert any("Requires-Python" in err for err in errors)


def test_rejects_nested_spoofed_extension_path(tmp_path: Path) -> None:
    wheel = tmp_path / "dcc_mcp_core_semantic-0.22.7-cp38-abi3-manylinux_2_28_x86_64.whl"
    _build_synthetic_wheel(
        wheel,
        tag="cp38-abi3-manylinux_2_28_x86_64",
        ext_name="unexpected/dcc_mcp_core_semantic/_native.abi3.so",
    )
    errors = validate_wheel(wheel, "semantic_abi3", "linux-x86_64", load_contract(REPO_ROOT))
    assert any("presence is False" in err for err in errors)


def test_linux_requires_private_onnx_runtime_and_redistribution_notices(tmp_path: Path) -> None:
    wheel = tmp_path / "dcc_mcp_core_semantic-0.22.7-cp37-cp37m-manylinux_2_28_x86_64.whl"
    notices = {name: b"notice" for name in REQUIRED_FILES}
    with zipfile.ZipFile(wheel, "w") as archive:
        for name, data in notices.items():
            archive.writestr(f"dcc_mcp_core_semantic/{name}", data)
    errors = validate_wheel_notices(wheel, notices)
    assert len(errors) == 3
    assert any("ONNX Runtime shared library" in error for error in errors)
    with zipfile.ZipFile(wheel, "a") as archive:
        archive.writestr("dcc_mcp_core_semantic.libs/libonnxruntime-12345678.so.1", b"runtime")
        archive.writestr("dcc_mcp_core_semantic/ONNXRUNTIME-LICENSE.txt", b"license")
        archive.writestr("dcc_mcp_core_semantic/ONNXRUNTIME-NOTICES.txt", b"attributions")
    assert validate_wheel_notices(wheel, notices) == []
