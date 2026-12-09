"""Pure scenario and geometry rules for the AquaClean pond.

This module contains no ROS imports, no message types, no file I/O, and no
network access. The architecture test enforces the boundary.
"""

SCENARIO_SCHEMA_VERSION = 1

# Placement policy. Tuned in M1 against the robot footprint and detector range.
MIN_ENTITY_SEPARATION_M = 0.45
DOCK_CLEARANCE_M = 1.50


def map_cells_from_size(size_m: tuple[float, float], resolution_m: float) -> tuple[int, int]:
    """Return the whole-cell map dimensions for a rectangular basin."""
    if resolution_m <= 0.0:
        raise ValueError("resolution_m must be positive")
    width_m, height_m = size_m
    if width_m <= 0.0 or height_m <= 0.0:
        raise ValueError("pond dimensions must be positive")
    return (
        int(round(width_m / resolution_m)),
        int(round(height_m / resolution_m)),
    )
