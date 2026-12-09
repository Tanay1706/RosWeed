"""Check that the generated pond loads and advances in headless Gazebo."""

from pathlib import Path
import subprocess

import pytest


@pytest.mark.sim
def test_sim_smoke_pond_advances():
    world = Path(__file__).resolve().parents[1] / "src/aqua_gazebo/worlds/pond.sdf"
    commands = [
        ["gz", "sdf", "-k", str(world)],
        ["gz", "sim", "-s", "-r", "--headless-rendering", "--iterations", "10", str(world)],
    ]
    for command in commands:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.sim
def test_sim_smoke_demo_drives_and_removes_weed():
    import os
    import sys

    root = Path(__file__).resolve().parents[1]
    python_path = [str(root / "src/aqua_world_gen")]
    if os.environ.get("PYTHONPATH"):
        python_path.append(os.environ["PYTHONPATH"])
    result = subprocess.run(
        [sys.executable, str(root / "scripts/pond_demo.py"), "--headless"],
        env={**os.environ, "PYTHONPATH": os.pathsep.join(python_path)},
        capture_output=True, text=True, timeout=65,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Weed collected after" in result.stdout
