"""Compile the canonical pond geometry into Gazebo and Nav2 assets."""

from argparse import ArgumentParser
from dataclasses import dataclass
from math import isclose, isfinite
from pathlib import Path
from xml.etree import ElementTree as ET

import yaml

from aqua_world_gen.core import map_cells_from_size


@dataclass(frozen=True)
class Pose2D:
    x: float
    y: float
    yaw: float


@dataclass(frozen=True)
class PondGeometry:
    inner_width_m: float
    inner_height_m: float
    wall_thickness_m: float
    resolution_m: float
    origin: Pose2D
    dock_pose: Pose2D
    robot_start: Pose2D


@dataclass(frozen=True)
class GeometryArtifacts:
    pond_sdf: str
    map_pgm: bytes
    map_yaml: str


def load_geometry(path: Path) -> PondGeometry:
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    if config["schema_version"] != 1:
        raise ValueError("unsupported pond geometry schema")
    basin = config["basin"]
    mapping = config["map"]
    return PondGeometry(
        float(basin["width_m"]),
        float(basin["height_m"]),
        float(basin["wall_thickness_m"]),
        float(mapping["resolution_m"]),
        Pose2D(**mapping["origin"]),
        Pose2D(**config["dock_pose"]),
        Pose2D(**config["robot_start"]),
    )


def _numbers(*values: float) -> str:
    return " ".join(f"{value:.12g}" for value in values)


def _box(world, name, pose, size, color, *, solid=True):
    model = ET.SubElement(world, "model", name=name)
    ET.SubElement(model, "static").text = "true"
    ET.SubElement(model, "pose").text = _numbers(*pose)
    link = ET.SubElement(model, "link", name="body")
    if solid:
        collision = ET.SubElement(link, "collision", name="collision")
        box = ET.SubElement(ET.SubElement(collision, "geometry"), "box")
        ET.SubElement(box, "size").text = _numbers(*size)
    visual = ET.SubElement(link, "visual", name="visual")
    box = ET.SubElement(ET.SubElement(visual, "geometry"), "box")
    ET.SubElement(box, "size").text = _numbers(*size)
    material = ET.SubElement(visual, "material")
    ET.SubElement(material, "ambient").text = color
    ET.SubElement(material, "diffuse").text = color


def compile_geometry(geometry: PondGeometry) -> GeometryArtifacts:
    width, height = geometry.inner_width_m, geometry.inner_height_m
    resolution, thickness = geometry.resolution_m, geometry.wall_thickness_m
    x, y, yaw = geometry.origin.x, geometry.origin.y, geometry.origin.yaw
    if not all(isfinite(v) for v in (width, height, resolution, thickness, x, y, yaw)):
        raise ValueError("pond dimensions and origin must be finite")
    if thickness <= 0 or yaw != 0:
        raise ValueError("wall thickness must be positive and map origin axis-aligned")

    cols, rows = map_cells_from_size((width, height), resolution)
    if min(cols, rows) < 1 or not all(
        isclose(cells * resolution, length, rel_tol=0, abs_tol=1e-9)
        for cells, length in ((cols, width), (rows, height))
    ):
        raise ValueError("basin dimensions must span whole map cells")
    for pose in (geometry.dock_pose, geometry.robot_start):
        if not (x < pose.x < x + width and y < pose.y < y + height and isfinite(pose.yaw)):
            raise ValueError("dock and robot start must lie inside the basin")

    sdf = ET.Element("sdf", version="1.9")
    world = ET.SubElement(sdf, "world", name="pond")
    systems = {
        "Physics": "physics",
        "UserCommands": "user-commands",
        "SceneBroadcaster": "scene-broadcaster",
        "Sensors": "sensors",
    }
    for system, filename in systems.items():
        plugin = ET.SubElement(
            world, "plugin", filename=f"gz-sim-{filename}-system",
            name=f"gz::sim::systems::{system}",
        )
        if system == "Sensors":
            ET.SubElement(plugin, "render_engine").text = "ogre2"
    sun = ET.SubElement(world, "light", name="sun", type="directional")
    ET.SubElement(sun, "direction").text = "-0.5 0.2 -1"
    ET.SubElement(sun, "diffuse").text = "0.9 0.9 0.9 1"

    center_x, center_y = x + width / 2, y + height / 2
    _box(world, "basin", (center_x, center_y, -0.05, 0, 0, 0),
         (width, height, 0.1), "0.13 0.35 0.50 1")
    for name, wall_y in (("south", y - thickness / 2), ("north", y + height + thickness / 2)):
        _box(world, name, (center_x, wall_y, 0.5, 0, 0, 0),
             (width + 2 * thickness, thickness, 1), "0.45 0.45 0.45 1")
    for name, wall_x in (("west", x - thickness / 2), ("east", x + width + thickness / 2)):
        _box(world, name, (wall_x, center_y, 0.5, 0, 0, 0),
             (thickness, height, 1), "0.45 0.45 0.45 1")
    dock = geometry.dock_pose
    _box(world, "dock", (dock.x, dock.y, 0.005, 0, 0, dock.yaw),
         (1.2, 1.2, 0.01), "0.82 0.82 0.82 1", solid=False)
    ET.indent(sdf, space="  ")

    # The map covers the inner basin. Wall collisions begin outside its extent.
    pgm = f"P5\n{cols} {rows}\n255\n".encode("ascii") + bytes([254]) * (cols * rows)
    map_config = {
        "image": "pond_static.pgm",
        "mode": "trinary",
        "resolution": resolution,
        "origin": [x, y, yaw],
        "negate": 0,
        "occupied_thresh": 0.65,
        "free_thresh": 0.25,
    }
    return GeometryArtifacts(
        ET.tostring(sdf, encoding="unicode") + "\n",
        pgm,
        yaml.safe_dump(map_config, sort_keys=False),
    )


def main() -> int:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="workspace root")
    root = parser.parse_args().root
    assets = compile_geometry(load_geometry(root / "src/aqua_description/config/pond_geometry.yaml"))
    world = root / "src/aqua_gazebo/worlds/pond.sdf"
    maps = root / "src/aqua_navigation/maps"
    world.parent.mkdir(parents=True, exist_ok=True)
    maps.mkdir(parents=True, exist_ok=True)
    world.write_text(assets.pond_sdf, encoding="utf-8")
    (maps / "pond_static.pgm").write_bytes(assets.map_pgm)
    (maps / "pond_static.yaml").write_text(assets.map_yaml, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
