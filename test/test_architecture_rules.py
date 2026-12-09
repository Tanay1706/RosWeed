"""Enforce the package boundary: core.py is pure domain code."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PYTHON_PACKAGES = frozenset(
    {
        "aqua_world_gen",
        "aqua_perception",
        "aqua_mission",
        "aqua_dashboard",
        "aqua_eval",
    }
)

# Direct transport, server, and process/network imports are never domain code.
GENERIC_FORBIDDEN = frozenset(
    {
        "rclpy",
        "aqua_msgs",
        "rosidl_runtime_py",
        "fastapi",
        "flask",
        "uvicorn",
        "requests",
        "httpx",
        "socket",
        "subprocess",
    }
)


def _import_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".", 1)[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            if node.module:
                roots.add(node.module.split(".", 1)[0])
    return roots


def scan_core(path: Path, package: str) -> list[str]:
    """Return human-readable boundary violations for one core module."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        return [f"{path}: syntax error: {exc}"]

    violations: list[str] = []
    for root in sorted(_import_roots(tree)):
        if root in GENERIC_FORBIDDEN:
            violations.append(f"{path}: forbidden import {root!r}")
        elif root.startswith("aqua_") and root != package:
            violations.append(f"{path}: cross-package import {root!r}")
    return violations


def collect_violations(root: Path = ROOT) -> list[str]:
    violations: list[str] = []
    for path in sorted(root.glob("src/*/*/core.py")):
        violations.extend(scan_core(path, path.parent.name))
    return violations


def test_every_domain_core_is_pure():
    assert collect_violations() == []


def test_every_python_package_has_a_core():
    found = {path.parent.name for path in ROOT.glob("src/*/*/core.py")}
    assert found == set(PYTHON_PACKAGES)


def test_scenario_import_is_rejected(tmp_path: Path):
    core = tmp_path / "aqua_mission" / "core.py"
    core.parent.mkdir(parents=True)
    core.write_text("import aqua_world_gen\n", encoding="utf-8")
    violations = scan_core(core, "aqua_mission")
    assert violations
    assert "aqua_world_gen" in violations[0]


def test_ros_import_is_rejected(tmp_path: Path):
    core = tmp_path / "aqua_perception" / "core.py"
    core.parent.mkdir(parents=True)
    core.write_text("from rclpy.node import Node\n", encoding="utf-8")
    violations = scan_core(core, "aqua_perception")
    assert violations
    assert "rclpy" in violations[0]
