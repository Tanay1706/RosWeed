# AquaClean

An autonomous surface-cleaning system for floating aquatic weeds and waste, built as specified by the AquaClean major-project report.

The binding design and build contract is [PLAN.md](PLAN.md). The report in `report/` remains the specification and is not edited until milestone M6.

## Status

Milestone M1 is underway. The generated pond runs in headless Gazebo, and HSV detection and lidar fusion have unit coverage. The interactive demo collects green debris and shapes placed with the Gazebo toolbar. Live perception integration is pending. See [the progress log](docs/progress.md) for milestone verification.

## Platform

Everything runs inside a pinned rootless-Podman image: Ubuntu 24.04 LTS, ROS 2 Jazzy, Gazebo Harmonic (via `ros_gz` vendor packages), and Nav2. The host needs Podman, Git, and a checkout; it does not need ROS 2 or Gazebo installed natively.

## Quickstart

```bash
./scripts/aqua image          # build the pinned image
./scripts/aqua env-lock > config/environment.lock.json
./scripts/aqua geometry       # regenerate the pond world and Nav2 map
./scripts/aqua build          # colcon build all ten packages
./scripts/aqua check --fast   # pure-domain tests and architecture rules
./scripts/aqua check --sim --filter sim_smoke
```

## Collect debris in Gazebo

From a desktop terminal with X11 or XWayland, launch the demo:

```bash
./scripts/aqua demo
```

The demo opens Gazebo and a **Pond Debris** window. Set **Objects to add** to
any count from 1 to 25, then click **Add** to spawn that many green weeds in
open cells of the visible Gazebo grid.
You can add a batch while the simulation is paused or running.

Press **Play** in Gazebo. The catamaran approaches each target and removes it
when it reaches the intake. Boxes, spheres, cones, cylinders, capsules, and
ellipsoids placed inside the pond using the Gazebo toolbar can also be
collected. The robot waits for more debris after clearing the pond. Close
Gazebo to end the demo.

Use `./scripts/aqua demo --headless` to verify collection of the sample weed
from the terminal. The demo uses Gazebo pose feedback to guide the robot.

The report verifier is independent of the build:

```bash
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --doctor
```

## Repository layout

| Path | Purpose |
|---|---|
| `PLAN.md` | Build contract, interfaces, milestones, evidence policy |
| `docker/` | Pinned Containerfile and entrypoint |
| `scripts/aqua` | Host entry point; every command runs in the pinned image |
| `scripts/check.sh` | Fast and simulation test entry points |
| `src/aqua_msgs` | Frozen ROS 2 messages, services, and actions |
| `src/aqua_description` | Robot model and canonical pond geometry |
| `src/aqua_gazebo` | Generated world, models, and the single `ros_gz` bridge map |
| `src/aqua_world_gen` | Seeded placement and geometry compilation |
| `src/aqua_perception` | HSV/ONNX detection and lidar range fusion |
| `src/aqua_mission` | Mission FSM, collection controller, and resources |
| `src/aqua_navigation` | Nav2 configuration and static map |
| `src/aqua_dashboard` | Read-only operator dashboard |
| `src/aqua_eval` | Runner, recorder, metrics, and evidence plots |
| `src/aqua_bringup` | System composition |
| `results/` | Generated runs; ignored except fixtures and the frozen corpus |
| `report/` | Binding report; untouched until M6 |

## Rules

- `core.py` is pure: no `rclpy`, no `aqua_msgs`, no scenario package imports, no file or network I/O.
- One writer per artifact. `RunRecorderNode` alone writes `events.jsonl` and `detections.jsonl`.
- No ground-truth entity ID appears on a ROS topic.
- `report/` is byte-identical from M0 through M5.
