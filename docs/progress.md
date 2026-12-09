# Progress log

Milestone verification and supporting evidence are recorded here.

## M0 — Platform pin and compiling skeleton

Status: verified on the development host. Clean-host image reproduction is pending.

### Checklist

- [ ] Rebuild the image on a separate clean rootless Podman host. The development host built it using cached layers.
- [x] `colcon build` compiles all ten packages.
- [x] `ros2 interface show aqua_msgs/msg/MissionStatus` works in the container.
- [x] `./scripts/aqua check --fast` passes, including the architecture test.
- [x] The architecture test rejects a deliberate `import aqua_world_gen` in `aqua_mission/core.py`.
- [x] `config/environment.lock.json` records the image and tool versions.
- [x] Report `--doctor` and the isolated build match the saved baseline.

### Gate commands

```bash
./scripts/aqua image
./scripts/aqua env-lock > config/environment.lock.json
./scripts/aqua build
./scripts/aqua check --fast
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --doctor
```

### Evidence

Report source hash before M0 (excluding `.venv`, `.verify`, and `__pycache__`):
`4a4dad5feccac27ba026b3ffa0fc38c046fbd83cb234881fcaa4b049f09dee35`.

Report verifier baseline: `--doctor` 8/8 passed; `--build --isolate` 34 passed, 0 failed, 47 pages. The source hash after the build is identical.

Architecture-rule negative test: appending `import aqua_world_gen` to
`src/aqua_mission/aqua_mission/core.py` produced:

```text
assert ["/home/ricky/Projects/rosweed/src/aqua_mission/aqua_mission/core.py: cross-package import 'aqua_world_gen'"] == []
```

The line was reverted and the suite returned to green.

The clean-workspace container build compiled all ten packages. The isolated
report verification again passed 34 checks across 47 pages.

## M1 — World, robot, and perception loop

Status: in progress.

- `./scripts/aqua geometry` generates the Gazebo world and Nav2 map from the
  canonical YAML. The fast suite checks all three generated files byte for byte.
- `./scripts/aqua check --sim --filter sim_smoke` validates the SDF and advances
  the empty pond for ten iterations in headless Gazebo.
- Fast tests cover HSV classification, invalid lidar returns, and weed masking
  that preserves nearby obstacles and returns outside the range gate.
- The interactive demo spawns the catamaran and one weed by the dock, drives
  with Gazebo pose feedback, and verifies that the weed disappears from the scene.
- Seeded placement, ROS sensor and detector wiring, timestamp validation,
  recording, and camera evidence remain open.
