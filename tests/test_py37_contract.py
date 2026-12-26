"""Tests verifying Python 3.7 LTS contract and Cargo/pyproject invariants."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "ci"))

from python_support_contract import load_contract


def test_python_support_contract_is_valid() -> None:
    contract = load_contract(REPO_ROOT)
    assert contract["support"]["minimum_python"] == "3.7"
    assert contract["distributions"]["dcc-mcp-core-semantic"]["pyproject"] == "pkg/dcc-mcp-core-semantic/pyproject.toml"


def test_pyproject_preserves_pypi_name_and_py37_floor() -> None:
    text = (REPO_ROOT / "pkg" / "dcc-mcp-core-semantic" / "pyproject.toml").read_text(encoding="utf-8")
    assert 'name = "dcc-mcp-core-semantic"' in text
    assert 'requires-python = ">=3.7"' in text
    assert "dependencies = []" in text
    assert 'module-name = "dcc_mcp_core_semantic._native"' in text


def test_crate_has_no_workspace_hack_or_core_dependency() -> None:
    text = (REPO_ROOT / "crates" / "dcc-mcp-semantic" / "Cargo.toml").read_text(encoding="utf-8")
    deps_section = text.split("[dependencies]", 1)[1].split("[features]", 1)[0]
    dep_lines = [line.strip() for line in deps_section.splitlines() if line.strip() and not line.strip().startswith("#")]
    assert not any(line.startswith("workspace-hack") for line in dep_lines)
    assert not any(line.startswith("openssl-sys") for line in dep_lines)
    assert not any(line.startswith("native-tls") for line in dep_lines)
    assert not any(line.startswith("dcc-mcp-") for line in dep_lines)


def test_root_cargo_uses_rustls_fastembed_features() -> None:
    text = (REPO_ROOT / "Cargo.toml").read_text(encoding="utf-8")
    assert "hf-hub-rustls-tls" in text
    assert "ort-download-binaries-rustls-tls" in text
    assert "image-models" in text
    assert "workspace-hack" not in text
