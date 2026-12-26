"""Shared loader and invariants for the dcc-mcp-core-semantic Python support contract."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONTRACT_RELATIVE_PATH = Path("compatibility") / "python.json"


class ContractError(ValueError):
    """Raised when the Python support contract is malformed."""


def repository_root() -> Path:
    """Return the repository root for scripts executed from any directory."""
    return Path(__file__).resolve().parents[2]


def load_contract(root: Path | None = None) -> dict[str, Any]:
    """Load and validate the machine-readable Python support contract."""
    repo_root = Path(root) if root is not None else repository_root()
    path = repo_root / CONTRACT_RELATIVE_PATH
    try:
        contract = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ContractError(f"cannot load {path}: {exc}") from exc
    validate_contract(contract)
    return contract


def minimum_python_spec(contract: dict[str, Any]) -> str:
    """Return the PEP 440 Requires-Python specifier implied by the contract."""
    return f">={contract['support']['minimum_python']}"


def validate_contract(contract: dict[str, Any]) -> None:
    """Validate internal relationships before consumers use the contract."""
    if contract.get("schema_version") != 2:
        raise ContractError("schema_version must be 2")

    support = contract["support"]
    build = contract["build"]
    distributions = contract["distributions"]
    wheel_profiles = contract["wheel_profiles"]

    if support.get("policy") != "long_term_support":
        raise ContractError("support.policy must be long_term_support")
    if support.get("minimum_python") != "3.7":
        raise ContractError("schema_version 2 requires Python 3.7 as the LTS baseline")

    deprecation = support.get("deprecation", {})
    if deprecation.get("automatic_calendar_expiry") is not False:
        raise ContractError("Python 3.7 LTS must not have an automatic calendar expiry")
    if not deprecation.get("requires_major_release") or not deprecation.get("requires_accepted_adr"):
        raise ContractError("Python 3.7 deprecation must require a major release and accepted ADR")
    if int(deprecation.get("minimum_notice_days", 0)) < 180:
        raise ContractError("Python 3.7 deprecation notice must be at least 180 days")

    native = build.get("native_py37", {})
    abi3 = build.get("abi3", {})
    if native.get("python") != "3.7" or native.get("wheel_profile") != "semantic_native_py37":
        raise ContractError("native_py37 must target Python 3.7 with semantic_native_py37 profile")
    if abi3.get("minimum_python") != "3.8" or abi3.get("feature") != "abi3-py38":
        raise ContractError("abi3 must target Python 3.8+ with abi3-py38 feature")

    dist = distributions.get("dcc-mcp-core-semantic")
    if not isinstance(dist, dict):
        raise ContractError("distribution dcc-mcp-core-semantic must be declared")
    if dist.get("pyproject") != "pkg/dcc-mcp-core-semantic/pyproject.toml":
        raise ContractError("dcc-mcp-core-semantic pyproject path mismatch")

    for profile_name in ("semantic_native_py37", "semantic_abi3"):
        profile = wheel_profiles.get(profile_name)
        if not isinstance(profile, dict):
            raise ContractError(f"missing wheel profile {profile_name}")
        if profile.get("distribution") != "dcc-mcp-core-semantic":
            raise ContractError(f"wheel profile {profile_name} must target dcc-mcp-core-semantic")
        if profile.get("extension_module") != "dcc_mcp_core_semantic/_native":
            raise ContractError(f"wheel profile {profile_name} must contain dcc_mcp_core_semantic/_native")
        if profile.get("expects_extension") is not True or profile.get("root_is_purelib") is not False:
            raise ContractError(f"wheel profile {profile_name} must be a non-purelib native wheel")
