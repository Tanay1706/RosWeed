"""Pure evaluation schemas, metrics, and reconciliation rules.

This module contains no ROS imports, no message types, no file I/O, and no
network access. The runner and recorder are the I/O boundary.
"""

EVENT_SCHEMA_VERSION = 1
DETECTION_SCHEMA_VERSION = 1
REMOVAL_SCHEMA_VERSION = 1

# Exactly one row per run, including failures. Appended only by aqua_eval.
SUMMARY_COLUMNS: tuple[str, ...] = (
    "run_id",
    "seed",
    "difficulty",
    "detector",
    "scenario_sha256",
    "config_sha256",
    "git_sha",
    "ros_distro",
    "gz_version",
    "started_utc",
    "ended_utc",
    "wall_s",
    "sim_s",
    "rtf",
    "coverage_pct",
    "collection_rate_pct",
    "weed_collection_rate_pct",
    "waste_collection_rate_pct",
    "detection_precision",
    "detection_recall",
    "path_efficiency",
    "recovery_count",
    "completed",
    "terminal_phase",
    "failure_reason",
)
