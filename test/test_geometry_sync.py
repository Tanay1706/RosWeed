"""Verify that Gazebo and Nav2 use the canonical pond geometry."""

from pathlib import Path

from aqua_world_gen.geometry_cli import compile_geometry, load_geometry

ROOT = Path(__file__).resolve().parents[1]


def test_generated_pond_assets_match_canonical_geometry():
    geometry = load_geometry(ROOT / "src/aqua_description/config/pond_geometry.yaml")
    artifacts = compile_geometry(geometry)
    assert (ROOT / "src/aqua_gazebo/worlds/pond.sdf").read_bytes() == artifacts.pond_sdf.encode()
    maps = ROOT / "src/aqua_navigation/maps"
    assert (maps / "pond_static.pgm").read_bytes() == artifacts.map_pgm
    assert (maps / "pond_static.yaml").read_bytes() == artifacts.map_yaml.encode()
