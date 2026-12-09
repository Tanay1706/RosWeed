"""Pure mission policy: FSM, target identity, scoring, collection, resources.

This module contains no ROS imports, no message types, no scenario or
ground-truth imports, no file I/O, and no network access. The architecture
test enforces the boundary, including the ban on ``aqua_world_gen`` here.
"""

MISSION_STATES: tuple[str, ...] = (
    "INIT",
    "SCAN",
    "COVERAGE",
    "SELECT",
    "NAVIGATE",
    "ALIGN",
    "COLLECT",
    "UPDATE",
    "RECOVERY",
    "RETURN",
    "DONE",
    "ERROR",
)

TERMINAL_STATES = frozenset({"DONE", "ERROR"})

REASON_CODES = frozenset(
    {
        "READY",
        "INIT_TIMEOUT",
        "NO_TARGETS",
        "TARGET_SELECTED",
        "NAV_BLOCKED",
        "NAV_TIMEOUT",
        "ATTEMPT_FAILED",
        "TARGET_UNAVAILABLE",
        "BIN_FULL",
        "BATTERY_LOW",
        "DOCK_COMPLETE",
        "DOCK_FAILED",
        "SENSOR_TIMEOUT",
        "BRIDGE_LOST",
        "ABORTED",
        "DONE",
    }
)
