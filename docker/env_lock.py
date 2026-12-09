#!/usr/bin/env python3
"""Print the pinned environment as JSON.

Runs inside the AquaClean image. The host wrapper supplies the image identity;
everything else is read from the container itself.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def command(*args: str, timeout: float = 15.0) -> str | None:
    try:
        result = subprocess.run(
            args,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    text = (result.stdout or result.stderr or "").strip()
    return text or None


def package_version(name: str) -> str | None:
    return command("dpkg-query", "-W", "-f=${Version}", name)


def os_release() -> dict[str, str]:
    values: dict[str, str] = {}
    path = Path("/etc/os-release")
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value.strip().strip('"')
    return values


def gazebo_versions() -> dict[str, str | None]:
    return {
        "cli_package": package_version("ros-jazzy-gz-tools-vendor"),
        "sim": command("gz", "sim", "--versions"),
        "sim_package": package_version("ros-jazzy-gz-sim-vendor"),
    }


def main() -> int:
    release = os_release()
    packages = {
        name: package_version(name)
        for name in (
            "ros-jazzy-ros-base",
            "ros-jazzy-ros-gz",
            "ros-jazzy-navigation2",
            "ros-jazzy-nav2-bringup",
            "ros-jazzy-rosidl-default-generators",
            "ros-jazzy-rosidl-default-runtime",
            "ros-jazzy-rviz2",
            "python3-colcon-common-extensions",
            "python3-opencv",
            "python3-pytest",
            "cmake",
            "build-essential",
        )
    }
    lock = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "image": {
            "name": os.environ.get("AQUA_IMAGE_NAME"),
            "id": os.environ.get("AQUA_IMAGE_ID"),
            "base": "ubuntu:24.04",
            "base_digest": os.environ.get("AQUA_BASE_DIGEST") or None,
        },
        "os": {
            "pretty_name": release.get("PRETTY_NAME"),
            "version_id": release.get("VERSION_ID"),
            "codename": release.get("VERSION_CODENAME"),
        },
        "ros": {
            "distro": os.environ.get("ROS_DISTRO"),
            "rmw": os.environ.get("RMW_IMPLEMENTATION"),
            "base_version": packages["ros-jazzy-ros-base"],
            "ros_gz_version": packages["ros-jazzy-ros-gz"],
            "nav2_version": packages["ros-jazzy-navigation2"],
        },
        "gazebo": gazebo_versions(),
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "executable": sys.executable,
        },
        "packages": packages,
        "apt": {
            "ros_repository": "http://packages.ros.org/ros2/ubuntu",
            "ros_suite": "noble",
            "gazebo_source": "ros_gz vendor packages (Harmonic)",
        },
    }
    json.dump(lock, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
