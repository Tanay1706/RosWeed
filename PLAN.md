# AquaClean implementation plan

**From the report specification to a running, evidence-producing ROS 2 project**

Status: implementation-ready · Baseline: 9 December 2026 · Target: 20 February 2027, with report buffer to 27 February

This plan is the build contract. The report remains the binding specification; this document decides **how** the specified system is built, tested, and turned into evidence. If implementation and this plan disagree, stop and reconcile the plan before writing more code.

## The decision in one line

Build a **pure-Python domain kernel** around the report's FSM, scoring, collection, resource, and metric rules; wrap it in **thin ROS 2 nodes**; keep scenario truth behind a **pose-bound simulator oracle**; prove behaviour with **headless integration tests**; and replace the report's mock-ups with captured artifacts only after an evidence manifest exists.

The architecture is deliberately boring where ROS is concerned and deliberately strict where evidence is concerned. That is the only shape that fits a three-student team, an eleven-week window, and a host with no native ROS 2 or Gazebo installation.

---

## 0. Scope, constraints, and definition of done

### 0.1 Binding inputs

- `report/AquaClean_Major_Project_Report.pdf` — the specification, especially Tables 3.2, 3.5, 4.1–4.4 and 5.1–5.3.
- `report/build_report.py` — report generator and the single list of figure captions (`FIGURES`).
- `.opencode/skills/verify-aquaclean-report/SKILL.md` and `scripts/assert_report.py` — report verification contract.
- `report/tools/diagrams.py` — the architecture and flow diagrams the implementation must match in responsibility, not literal box count.
- The Phase A grounding brief produced before the arena round.

### 0.2 Hard constraints

- **Platform pin:** Ubuntu 24.04 LTS, ROS 2 Jazzy, Gazebo Harmonic, `ros_gz`, Nav2. Exact apt and Python versions are an M0 output, not an assumption.
- **Delivery:** rootless Podman on the current Omarchy/Arch host. The host has no ROS 2, Gazebo, or colcon. Everything runs inside the pinned image; the repository is mounted at `/ws` with the host UID preserved.
- **Repository state:** not a git repository yet. M0 creates it, adds `.gitignore`, and makes the first commit. There is no remote and no CI service; `scripts/check.sh` is the local equivalent and can be reused by any CI later.
- **Team:** three students, part-time, eleven weeks. The plan assumes one primary owner per workstream and cross-review of every interface.
- **Report truth:** `report/` is untouched from M0 through M5. At M6, evidence is captured first, then captions and verifier policy are updated in one coordinated change. No report claim changes before its evidence exists.
- **Non-goals:** physical hardware, fluid dynamics, wave/current modelling, multi-robot coordination, water-quality sampling, and a production-grade web deployment. The report itself scopes these out.

### 0.3 Definition of done

The project is done when all of the following are true:

1. A fresh checkout reaches the demo with only the commands in `README.md` and `scripts/aqua`.
2. The full 60-run campaign (20 seeds × 3 difficulties) completes headlessly and writes `results/campaign_2027/summary.csv` with every run retained, including failures.
3. Every row of Table 5.3 has an archived artifact path.
4. The seven integration/system tests (`INT-01`–`INT-04`, `SYS-01`–`SYS-03`) pass repeatedly from a clean build.
5. Figures 4.1–4.5 and 5.1 are replaced by artifacts derived from real runs, with an `evidence_manifest.json` tying each asset to a run ID and SHA-256.
6. `report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build --isolate` exits 0 with zero failed checks after the coordinated M6 caption update.
7. No ground-truth entity ID appears in any ROS message or in `MissionManagerNode`/`PerceptionNode` code. The architecture test enforces this.

### 0.4 Team split

| Workstream | Primary owner | Packages / files | Gates |
|---|---|---|---|
| Platform and world | Developer 1 | `docker/`, `scripts/aqua`, `aqua_description`, `aqua_gazebo`, `aqua_world_gen`, `aqua_navigation` | M0–M3, then support |
| Autonomy and collection | Developer 2 | `aqua_perception`, `aqua_mission` core and nodes | M1–M4, then support |
| Evidence and interface | Developer 3 | `aqua_msgs`, `aqua_dashboard`, `aqua_eval`, `aqua_bringup`, report capture | M0–M6 |

All three review the message contracts, the FSM table, and the ownership table before M2. A workstream owns its tests; no workstream may edit another owner's state directly.

---

## 1. North-star usage

All commands run from the repository root. `scripts/aqua` is the only supported host entry point; it wraps Podman, sets the container workdir, and forwards the command. Direct `podman run` is for debugging only.

### 1.1 Operator and developer quickstart

```bash
# 0. One-time setup. M0 creates the git repo and the pinned image.
git init
./scripts/aqua image                         # podman build -t aquaclean:jazzy-harmonic .
./scripts/aqua env-lock > config/environment.lock.json
./scripts/aqua geometry                      # pond_geometry.yaml -> pond.sdf + pond_static.{pgm,yaml}
./scripts/aqua build                         # colcon build --symlink-install

# 1. Fast checks: pure domain tests, no Gazebo, no rclpy daemon.
./scripts/aqua check --fast

# 2. Interactive demo for a human: Gazebo GUI + RViz2 + dashboard on :8080.
./scripts/aqua demo --seed 7 --difficulty medium --detector hsv

# 3. One deterministic headless mission. Writes results/<run_id>/ and appends summary.csv.
./scripts/aqua mission \
  --seed 42 --difficulty medium --detector hsv \
  --max-sim-time-s 300 --run-id run_s042_medium_hsv --headless

# 4. Full campaign: 20 seeds x 3 difficulties = 60 headless runs.
./scripts/aqua eval-batch \
  --seeds 1..20 --difficulties easy,medium,hard \
  --detector hsv --workers 2 \
  --output-dir results/campaign_2027

# 5. Capture real report evidence and build the evidence manifest.
./scripts/aqua capture-evidence \
  --campaign-dir results/campaign_2027 --promote-assets

# 6. Prove the report still builds and paginates.
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py \
  --build --isolate
```

`./scripts/aqua check` runs the fast suite plus, with `--sim`, the integration suite. It is the command a contributor runs before every commit.

### 1.2 Call site 1: one seeded mission

`src/aqua_eval/aqua_eval/runner.py` exposes one deep function. It owns scenario preparation, launch orchestration, timeout handling, and post-run metric reconciliation.

```python
from pathlib import Path
from aqua_eval.core import Difficulty, DetectorKind, MissionRunConfig
from aqua_eval.runner import run_seeded_mission

result = run_seeded_mission(
    MissionRunConfig(
        run_id="run_s007_medium_hsv",
        seed=7,
        difficulty=Difficulty.MEDIUM,
        detector=DetectorKind.HSV,
        max_sim_duration_s=300.0,
        headless=True,
        results_root=Path("results"),
    )
)
assert result.terminal_phase == "DONE"
assert result.metrics.collection_rate_pct >= 0.0
assert (Path("results") / result.run_id / "events.jsonl").is_file()
assert (Path("results") / result.run_id / "manifest.json").is_file()
```

### 1.3 Call site 2: the pure mission step

The ROS node never interleaves `rclpy` calls with state transitions. It parses messages into domain inputs, calls `step_mission()`, and executes the returned effects.

```python
from aqua_mission.core import (
    MissionInput, MissionSnapshot, Pose2D, ResourceSnapshot, step_mission,
)

snapshot, effects = step_mission(
    snapshot=self._snapshot,
    event=MissionInput(
        sim_time_s=self._sim_now_s(),
        robot_pose=self._robot_pose,
        resources=ResourceSnapshot(
            battery_pct=self._latest_resources.battery_pct,
            bin_fill=self._latest_resources.bin_fill,
            bin_capacity=self._latest_resources.bin_capacity,
            intake_active=self._latest_resources.intake_active,
        ),
        observations=self._map_frame_observations,
        nav_status=self._nav_status,
        collection_result=self._last_collection_result,
        dock_result=self._last_dock_result,
        sensors_ok=self._sensors_healthy(),
        servers_ok=self._servers_ready(),
        control_command=self._pending_control,
    ),
    cfg=self._mission_cfg,
)
self._snapshot = snapshot
for effect in effects:
    self._dispatch(effect)          # ROS calls happen here, never inside step_mission
```

### 1.4 Call site 3: the evaluator over files

`aqua_eval` is offline. It reads only saved truth, event logs, and the pose trace. It never imports ROS or `aqua_mission`.

```python
from pathlib import Path
from aqua_eval.core import compute_run_metrics, load_run_artifacts

bundle = load_run_artifacts(
    scenario_path=Path("config/scenarios/scenario_007_medium.yaml"),
    run_dir=Path("results/run_s007_medium_hsv"),
)
metrics = compute_run_metrics(
    scenario=bundle.scenario,
    events=bundle.events,
    poses=bundle.poses,
    detections=bundle.detections,
    removals=bundle.removals,
    wall_elapsed_s=bundle.manifest.wall_elapsed_s,
    sim_elapsed_s=bundle.manifest.sim_elapsed_s,
)
assert metrics.collection_rate_pct == 100.0 * metrics.collected / metrics.collectable_total
```

### 1.5 Call site 4: dashboard consistency

The dashboard is a read-only projection plus explicit mission-control calls. It is never a second mission controller and never writes authoritative run data.

```python
from fastapi.testclient import TestClient
from aqua_dashboard.server import DashboardStore, create_dashboard_app

store = DashboardStore(run_id="run_s007_medium_hsv")
app = create_dashboard_app(store=store, command_sink=lambda command: True)
client = TestClient(app)

status = client.get("/api/v1/status").json()
assert status["state"] == "INIT"
assert status["battery_pct"] == 100.0

with client.websocket_connect("/ws/events") as ws:
    hello = ws.receive_json()
    assert hello["type"] == "snapshot"
    assert hello["data"]["run_id"] == "run_s007_medium_hsv"
```

---

## 2. Module map

Every ROS Python package separates a pure domain layer from a thin ROS boundary. `core.py` contains no `rclpy`, no `aqua_msgs`, and no file/network I/O. `node.py` (or `*_node.py`, `server.py`) is the only place that parses wire types or performs I/O. `test_architecture_rules.py` enforces both rules.

```text
/home/ricky/Projects/rosweed/
├── docker/
│   ├── Containerfile                         # pinned Ubuntu 24.04 + Jazzy + Harmonic + Nav2
│   └── entrypoint.sh                         # sources ROS and /ws/install/setup.bash
├── scripts/
│   ├── aqua                                  # host wrapper: image, build, check, demo, mission, eval-batch
│   ├── check.sh                              # fast + sim test entry point, runnable locally or in CI
│   └── capture_report_figures.py             # evidence capture; writes results/.../evidence_manifest.json
├── config/
│   ├── environment.lock.json                 # M0 output: image digest, apt/Python/Gazebo/Nav2 versions
│   └── scenarios/                            # generated, committed only when used as test fixtures
│       ├── scenario_007_medium.yaml
│       └── empty.yaml                        # INT-01 fixture
├── results/
│   ├── summary.csv                           # append-only, one row per run, written by eval-batch only
│   └── <run_id>/
│       ├── manifest.json                     # immutable, written by runner before launch
│       ├── events.jsonl                      # single writer: RunRecorderNode
│       ├── detections.jsonl                  # single writer: RunRecorderNode (2 Hz sample)
│       ├── removals.jsonl                    # single writer: CollectionControllerNode (truth audit)
│       ├── detections_eval.json              # derived by aqua_eval after the run
│       └── frames/                           # sampled camera/debug frames for evidence
├── src/
│   ├── aqua_msgs/                            # CMake/rosidl interface package, zero logic
│   │   ├── msg/{Detection,DetectionArray,MissionStatus,CollectionEvent,ResourceState}.msg
│   │   ├── srv/{MissionControl,DockService,FaultInject}.srv
│   │   └── action/CollectTarget.action
│   ├── aqua_description/                     # robot model and canonical geometry spec
│   │   ├── config/pond_geometry.yaml         # SINGLE SOURCE for basin, walls, dock, resolution
│   │   ├── config/robot_calibration.yaml     # camera intrinsics/extrinsics, footprint, speeds
│   │   ├── urdf/aqua_cleaner.urdf.xacro      # catamaran, camera/lidar/intake links
│   │   └── rviz/aquaclean.rviz               # human demo layout only
│   ├── aqua_gazebo/
│   │   ├── worlds/pond.sdf                   # generated; committed; byte-checked
│   │   ├── models/                           # weed_disc, floating_waste, rock_obstacle, buoy
│   │   ├── config/ros_gz_bridge.yaml         # the only topic/service bridge mapping
│   │   └── launch/sim_pond.launch.py         # gz sim (GUI or headless), robot_state_publisher, bridge
│   ├── aqua_world_gen/
│   │   └── aqua_world_gen/
│   │       ├── core.py                       # placement, overlap, flood-fill, YAML round-trip
│   │       ├── geometry_cli.py               # pond_geometry.yaml -> pond.sdf + Nav2 map
│   │       └── spawner_node.py               # scenario YAML -> /world/pond/create
│   ├── aqua_perception/
│   │   └── aqua_perception/
│   │       ├── core.py                       # HSV detector, ONNX adapter, lidar fusion, scan masking
│   │       └── node.py                       # /camera/image_raw + /scan -> /detections + /scan_obstacles
│   ├── aqua_navigation/
│   │   ├── maps/pond_static.pgm              # generated; 0.10 m/cell, 300 x 300
│   │   ├── maps/pond_static.yaml
│   │   ├── config/nav2_params.yaml           # SmacPlanner2D, RegulatedPurePursuit, costmaps
│   │   └── launch/navigation.launch.py
│   ├── aqua_mission/
│   │   └── aqua_mission/
│   │       ├── core.py                       # FSM, TargetRegistry, scoring, collection model, resources
│   │       ├── manager_node.py               # owns snapshot + registry; Nav2/action client; status
│   │       ├── collection_node.py            # owns ResourceLedger + SimEntityOracle; action/server
│   │       └── fault_injector_node.py        # test-only fault translation; disabled by default
│   ├── aqua_dashboard/
│   │   └── aqua_dashboard/
│   │       ├── core.py                       # pure projection from status/events/resources
│   │       ├── server.py                     # FastAPI + WebSocket + static UI
│   │       └── node.py                       # ROS subscription bridge
│   ├── aqua_eval/
│   │   └── aqua_eval/
│   │       ├── core.py                       # metrics, schemas, reconciliation, CSV rows
│   │       ├── runner.py                     # run_seeded_mission, batch worker, timeout/cleanup
│   │       ├── recorder_node.py              # RunRecorderNode: sole events/detections writer
│   │       └── plots_real.py                 # Figure 4.5 and navigation-view renders
│   ├── aqua_bringup/
│   │   └── launch/aquaclean_system.launch.py # composes sim, nav, perception, mission, recorder
│   └── ...
├── report/                                   # existing; untouched until M6
└── PLAN.md                                   # this file
```

### 2.1 Files that carry the load-bearing decisions

| File | Decision it owns |
|---|---|
| `src/aqua_description/config/pond_geometry.yaml` | Basin dimensions, wall thickness, dock pose, map origin/resolution. |
| `src/aqua_world_gen/geometry_cli.py` | Compiles that YAML into `pond.sdf` and the Nav2 map. |
| `src/aqua_world_gen/core.py` | Seeded placement, validity, reachability, canonical scenario YAML. |
| `src/aqua_mission/core.py` | Mission FSM, target identity/history, scoring, collection probability, resource math. |
| `src/aqua_mission/manager_node.py` | The only owner of `MissionSnapshot`; translates effects into ROS calls. |
| `src/aqua_mission/collection_node.py` | The only owner of battery/bin and the only caller of `/world/pond/remove`. |
| `src/aqua_eval/recorder_node.py` | The only writer of `events.jsonl` and `detections.jsonl`. |
| `src/aqua_eval/runner.py` | The only supported way to produce an evidence run. |
| `src/aqua_gazebo/config/ros_gz_bridge.yaml` | The only bridge mapping; no second topic table in code. |
| `scripts/capture_report_figures.py` | The only path that promotes evidence into `report/assets/`. |

---

## 3. Contracts and types

Validation happens once, at the external boundary: YAML load, ROS deserialization, FastAPI parsing. Inside `core.py`, invariants are encoded in frozen types. Invalid states cannot be constructed, and no wire type crosses into the pure layer.

### 3.1 Custom ROS 2 interfaces (`src/aqua_msgs`)

The message field is `cls`, not `class`; `class` is a reserved keyword in rosidl code generation. `expected_class` uses the same constants.

```text
# aqua_msgs/msg/Detection.msg
uint8 CLASS_UNKNOWN=0
uint8 CLASS_WEED=1
uint8 CLASS_WASTE=2
uint8 CLASS_OBSTACLE=3

uint8 cls                    # one of the CLASS_* constants
float32 confidence           # [0.0, 1.0]
uint16 bbox_x_px             # top-left x in the source image
uint16 bbox_y_px             # top-left y in the source image
uint16 bbox_w_px
uint16 bbox_h_px
float32 range_m              # lidar-fused range in base_link, > 0.0
float32 bearing_rad          # [-pi, pi], +CCW, base_link
float32 size_est_m           # lateral width estimate, > 0.0
```

```text
# aqua_msgs/msg/DetectionArray.msg
std_msgs/Header header       # frame_id = base_link, stamp = camera sim time
string detector_mode         # "hsv" or "yolov8n"
aqua_msgs/Detection[] detections
```

```text
# aqua_msgs/msg/MissionStatus.msg
std_msgs/Header header       # frame_id = map
string run_id
string state                 # INIT|SCAN|COVERAGE|SELECT|NAVIGATE|ALIGN|COLLECT|UPDATE|RECOVERY|RETURN|DONE|ERROR
string active_track_id       # "trk_003" or ""
string active_target_class   # "weed", "waste", or ""
geometry_msgs/Pose2D active_target_pose
float32 battery_pct          # [0.0, 100.0]
uint16 bin_fill
uint16 bin_capacity
uint16 queue_len
uint16 collected_count
uint16 recovery_count
float32 coverage_pct
float32 sim_elapsed_s
float32 real_time_factor
string reason_code           # machine-readable; see the table below
string detail                # human-readable, never parsed by code
```

```text
# aqua_msgs/msg/CollectionEvent.msg
std_msgs/Header header
string run_id
string event_type            # COLLECTION_ATTEMPT | DOCK_COMPLETE
string track_id              # mission-local "trk_003"; never a truth ID
string target_class          # "weed" or "waste"
geometry_msgs/Pose2D target_pose  # mission belief at attempt time, map frame
bool success
string reason_code           # OK | PROB_MISS | OUT_OF_RANGE | HEADING_ERROR |
                             # BIN_FULL | INTAKE_DISABLED | NO_ENTITY | REMOVE_FAILED
uint8 attempt_index          # 1-based within this track
float32 range_m              # true intake-to-entity range at activation
float32 heading_error_rad
float32 probability_used
uint16 bin_fill_after
float32 battery_pct_after
```

```text
# aqua_msgs/msg/ResourceState.msg
std_msgs/Header header
float32 battery_pct
uint16 bin_fill
uint16 bin_capacity
bool intake_active
bool at_dock
```

```text
# aqua_msgs/action/CollectTarget.action
# goal
string track_id
uint8 expected_class
geometry_msgs/Pose2D target_map_pose
uint8 attempt_index
---
# result
bool success
string reason_code
float32 probability_used
aqua_msgs/ResourceState resources_after
---
# feedback
string phase                 # ALIGNING | CAPTURING | RETRACTING | DONE
float32 current_heading_error_rad
float32 current_range_m
float32 remaining_s
```

```text
# aqua_msgs/srv/MissionControl.srv
string command               # START | STOP | ABORT
string detail
---
bool accepted
string message
```

```text
# aqua_msgs/srv/DockService.srv
bool unload_bin
bool recharge_battery
---
bool success
aqua_msgs/ResourceState resources_after
string message
```

```text
# aqua_msgs/srv/FaultInject.srv
# Test-only. Server exists only when enable_fault_injection:=true.
string fault_kind            # tangled_weed|blocked_path|stale_detection|full_bin|low_battery|bridge_loss
bool active
string target_hint           # optional "trk_003" or entity hint
---
bool ok
string message
```

`MissionStatus.reason_code` is enumerated in code and checked by tests. The allowed values are:

`READY`, `INIT_TIMEOUT`, `NO_TARGETS`, `TARGET_SELECTED`, `NAV_BLOCKED`, `NAV_TIMEOUT`, `ATTEMPT_FAILED`, `TARGET_UNAVAILABLE`, `BIN_FULL`, `BATTERY_LOW`, `DOCK_COMPLETE`, `DOCK_FAILED`, `SENSOR_TIMEOUT`, `BRIDGE_LOST`, `ABORTED`, `DONE`.

`CollectionEvent` deliberately has **no** `resolved_entity_id`, no `sim_entity_id`, and no equivalent. The collection controller writes the truth ID only to the private `removals.jsonl` audit file, which the mission never reads.

### 3.2 Topic, action, and service table

| Interface | Type | QoS | Owner (publisher/server) | Consumers |
| --- | --- | --- | --- | --- |
| `/clock` | `rosgraph_msgs/Clock` | best effort, depth 10 | `ros_gz_bridge` | all nodes (`use_sim_time`) |
| `/camera/image_raw` | `sensor_msgs/Image` | SensorDataQoS | `ros_gz_bridge` | `PerceptionNode` |
| `/scan` | `sensor_msgs/LaserScan` | SensorDataQoS | `ros_gz_bridge` | `PerceptionNode`, evidence recorder |
| `/odom` | `nav_msgs/Odometry` | SensorDataQoS | `ros_gz_bridge` | Nav2, `MissionManagerNode`, `CollectionControllerNode` |
| `/imu/data` | `sensor_msgs/Imu` | SensorDataQoS | `ros_gz_bridge` | Nav2 |
| `/cmd_vel` | `geometry_msgs/Twist` | reliable, depth 10 | Nav2 controller | `ros_gz_bridge` |
| `/detections` | `aqua_msgs/DetectionArray` | reliable, depth 10 | `PerceptionNode` | mission, recorder, dashboard |
| `/detections/debug_image` | `sensor_msgs/Image` | best effort, depth 2 | `PerceptionNode` | dashboard, evidence capture |
| `/scan_obstacles` | `sensor_msgs/LaserScan` | SensorDataQoS | `PerceptionNode` | Nav2 obstacle layer |
| `/mission_status` | `aqua_msgs/MissionStatus` | reliable, transient-local, depth 10 | `MissionManagerNode` | dashboard, recorder |
| `/collection_events` | `aqua_msgs/CollectionEvent` | reliable, depth 50 | `CollectionControllerNode` | mission, dashboard, recorder |
| `/resources` | `aqua_msgs/ResourceState` | reliable, transient-local, depth 1 | `CollectionControllerNode` | mission, dashboard, recorder |
| `/navigate_to_pose` | `nav2_msgs/NavigateToPose` | action | Nav2 | `MissionManagerNode` |
| `/collection/attempt` | `aqua_msgs/CollectTarget` | action | `CollectionControllerNode` | `MissionManagerNode` |
| `/dock/service` | `aqua_msgs/DockService` | service | `CollectionControllerNode` | `MissionManagerNode` |
| `/mission/control` | `aqua_msgs/MissionControl` | service | `MissionManagerNode` | dashboard, CLI |
| `/faults/inject` | `aqua_msgs/FaultInject` | service | `FaultInjectorNode` | integration tests only |
| `/world/pond/create` | `ros_gz_interfaces/SpawnEntity` | service | `ros_gz_bridge` | `ScenarioSpawnerNode`, fault injector |
| `/world/pond/remove` | `ros_gz_interfaces/DeleteEntity` | service | `ros_gz_bridge` | `CollectionControllerNode` |
| `/map` | `nav_msgs/OccupancyGrid` | transient-local | Nav2 map server | Nav2, dashboard |
| `/plan` | `nav_msgs/Path` | reliable | Nav2 planner | dashboard, evidence capture |

**One deliberate deviation from the report:** there is no `/weed_costmap` consumed by Nav2. A standard Nav2 `StaticLayer` cannot apply non-lethal costs to an `OccupancyGrid`; using one as a weed layer would either be lethal or do nothing. The implementation instead:

1. removes weed/waste returns from `/scan_obstacles` with a **range-gated** mask, so Nav2 does not inflate collectable targets as obstacles; and
2. computes a safe approach pose and a final align pose in the mission, so Nav2 never drives into a target.

The report's custom costmap layer is therefore deferred, not faked. This is the one report element that is intentionally not built. If the supervisor requires the literal layer, it becomes a bounded M3 stretch: one C++ `CostmapLayer` plugin subscribing to a target grid. It is not on the critical path.

### 3.3 Domain types and pure function signatures

The following is the type sketch. It is the contract that implementation fills in; bodies start as `raise NotImplementedError` and are replaced behind these signatures.

```python
# src/aqua_world_gen/aqua_world_gen/core.py
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
import numpy as np

class EntityClass(str, Enum):
    WEED = "weed"
    WASTE = "waste"
    OBSTACLE = "obstacle"

class Difficulty(str, Enum):
    EASY = "easy"      # 6 weeds, 3 waste, 2 obstacles
    MEDIUM = "medium"  # 12 weeds, 6 waste, 4 obstacles
    HARD = "hard"      # 18 weeds, 8 waste, 7 obstacles

@dataclass(frozen=True)
class Pose2D:
    x_m: float
    y_m: float
    yaw_rad: float = 0.0

@dataclass(frozen=True)
class SpawnedEntitySpec:
    entity_id: str              # "weed_01", "waste_02", "obstacle_01"
    cls: EntityClass
    pose: Pose2D
    radius_m: float
    collectable: bool

    def __post_init__(self) -> None:
        if self.radius_m <= 0.0:
            raise ValueError("radius_m must be positive")
        if self.collectable != (self.cls in (EntityClass.WEED, EntityClass.WASTE)):
            raise ValueError("collectable must match class")

@dataclass(frozen=True)
class OccupancyGrid2D:
    resolution_m: float
    width_cells: int
    height_cells: int
    origin: Pose2D
    occupied_mask: np.ndarray       # read-only bool[height, width]

@dataclass(frozen=True)
class ReachabilityReport:
    start_cell: tuple[int, int]
    reachable_free_cells: int
    total_free_cells: int
    unreachable_entity_ids: tuple[str, ...]
    is_valid: bool

@dataclass(frozen=True)
class ScenarioManifest:
    schema_version: int             # == 1
    seed: int
    difficulty: Difficulty
    config_hash: str
    bounds_m: tuple[float, float, float, float]
    grid_resolution_m: float
    robot_start: Pose2D
    dock_pose: Pose2D
    entities: tuple[SpawnedEntitySpec, ...]
    reachability: ReachabilityReport

def generate_scenario(
    seed: int,
    difficulty: Difficulty,
    geometry: "PondGeometry",
    dock_pose: Pose2D,
    robot_start: Pose2D,
) -> ScenarioManifest:
    """Deterministic placement with np.random.default_rng(seed).
    Reject bounds/overlap violations. Flood-fill from start over the inflated
    free grid. Raise ScenarioGenerationError after a bounded retry budget.
    """
    raise NotImplementedError

def validate_reachability(
    grid: OccupancyGrid2D,
    start: Pose2D,
    entities: tuple[SpawnedEntitySpec, ...],
    safety_margin_m: float,
    capture_range_m: float,
) -> ReachabilityReport:
    """8-connected BFS. A collectable is reachable iff at least one free cell
    in [radius + safety_margin, radius + capture_range] is in the visited set.
    """
    raise NotImplementedError

def to_yaml(scenario: ScenarioManifest) -> str: ...
def from_yaml(text: str) -> ScenarioManifest: ...
```

```python
# src/aqua_world_gen/aqua_world_gen/geometry_cli.py
@dataclass(frozen=True)
class PondGeometry:
    inner_width_m: float      # 30.0
    inner_height_m: float     # 30.0
    wall_thickness_m: float   # 0.4
    resolution_m: float       # 0.10
    origin: Pose2D            # (-15.0, -15.0, 0.0)
    dock_pose: Pose2D         # (-13.0, -13.0, 0.0)
    robot_start: Pose2D       # (-12.0, -12.0, 0.0)

@dataclass(frozen=True)
class GeometryArtifacts:
    pond_sdf: str
    map_pgm: bytes
    map_yaml: str

def load_geometry(path: Path) -> PondGeometry: ...
def compile_geometry(geometry: PondGeometry) -> GeometryArtifacts: ...
```

`compile_geometry()` is deterministic. The SDF and PGM contain no timestamps. `test_geometry_sync.py` re-runs it in memory and fails if the checked-in bytes differ.

```python
# src/aqua_perception/aqua_perception/core.py
from typing import Protocol

@dataclass(frozen=True)
class CameraIntrinsics:
    width_px: int       # 320
    height_px: int      # 240
    fx_px: float        # 277.13
    fy_px: float        # 277.13
    cx_px: float        # 160.0
    cy_px: float        # 120.0

@dataclass(frozen=True)
class RawBBoxDetection:
    cls: EntityClass
    confidence: float
    bbox_xywh_px: tuple[int, int, int, int]

@dataclass(frozen=True)
class FusedDetection:
    cls: EntityClass
    confidence: float
    bbox_xywh_px: tuple[int, int, int, int]
    range_m: float
    bearing_rad: float
    size_est_m: float

class ImageDetector(Protocol):
    def detect(self, bgr_image: np.ndarray) -> tuple[RawBBoxDetection, ...]: ...

def fuse_detections_with_lidar(
    raw_detections: tuple[RawBBoxDetection, ...],
    scan_ranges_m: np.ndarray,
    scan_angle_min_rad: float,
    scan_angle_increment_rad: float,
    intrinsics: CameraIntrinsics,
    window_half_angle_rad: float = 0.087,
    min_range_m: float = 0.20,
    max_range_m: float = 8.00,
    range_gate_m: float = 0.35,
) -> tuple[tuple[FusedDetection, ...], np.ndarray]:
    """Return (valid fused detections, obstacle-only scan).

    Bearing is -atan2(u_center - cx, fx), with +CCW base_link yaw.
    The lidar window is bearing +/- max(window_half_angle_rad,
    bbox_halfwidth_px/fx + 0.05). Range is the interquartile median of valid
    returns. A return is masked from the obstacle scan only when its angle is in
    the window AND its range is in [range_m - range_gate_m, range_m + range_gate_m].
    This prevents a wall behind a weed at the same bearing from disappearing.
    """
    raise NotImplementedError
```

The range gate is a hard invariant and a named unit test. Masking an entire angular sector would blind Nav2 to walls behind a target.

```python
# src/aqua_mission/aqua_mission/core.py
class MissionPhase(str, Enum):
    INIT = "INIT"; SCAN = "SCAN"; COVERAGE = "COVERAGE"; SELECT = "SELECT"
    NAVIGATE = "NAVIGATE"; ALIGN = "ALIGN"; COLLECT = "COLLECT"
    UPDATE = "UPDATE"; RECOVERY = "RECOVERY"; RETURN = "RETURN"
    DONE = "DONE"; ERROR = "ERROR"

class TrackStatus(str, Enum):
    TENTATIVE = "TENTATIVE"
    CANDIDATE = "CANDIDATE"
    COLLECTED = "COLLECTED"
    UNAVAILABLE = "UNAVAILABLE"

@dataclass(frozen=True)
class TrackedTarget:
    track_id: str
    cls: EntityClass
    map_pose: Pose2D
    confidence: float
    size_est_m: float
    hit_count: int
    retries_used: int
    last_seen_s: float
    status: TrackStatus

@dataclass(frozen=True)
class TargetObservation:
    cls: EntityClass
    map_pose: Pose2D
    confidence: float
    size_est_m: float
    stamp_s: float

@dataclass(frozen=True)
class TargetRegistry:
    targets: tuple[TrackedTarget, ...] = ()
    next_seq: int = 1

    def ingest(self, observations: tuple[TargetObservation, ...],
               now_s: float, cfg: "MissionConfig") -> "TargetRegistry": ...
    def mark_attempt_failed(self, track_id: str, now_s: float) -> "TargetRegistry": ...
    def mark_collected(self, track_id: str) -> "TargetRegistry": ...
    def mark_unavailable(self, track_id: str, reason: str) -> "TargetRegistry": ...
    def candidates(self, now_s: float, cfg: "MissionConfig") -> tuple[TrackedTarget, ...]: ...
    def get(self, track_id: str) -> TrackedTarget | None: ...
```

Association is greedy nearest-neighbour at 0.75 m in map frame, same class only. A track becomes `CANDIDATE` at `hit_count == 2`; single-frame noise never enters the tour. EMA position update uses `alpha=0.35`. `retries_used` is owned here and nowhere else.

```python
@dataclass(frozen=True)
class ScoringWeights:
    confidence: float = 0.45
    size: float = 0.15
    type_priority: float = 0.25
    distance: float = 0.10
    recent_failure: float = 0.20

def score_and_order_targets(
    candidates: tuple[TrackedTarget, ...],
    robot_pose: Pose2D,
    weights: ScoringWeights,
    max_2opt_passes: int = 4,
) -> tuple[str, ...]:
    """Algorithm 1. Filter to CANDIDATE. Score:
    w_c*confidence + w_s*min(size/1m,1) + w_t*priority
    - w_r*distance - w_f*retries_used.
    Seed the tour with the highest score, then greedily add the best
    (score - distance) target. Refine with at most K 2-opt passes, accepting only
    strictly decreasing tour length.
    """
    raise NotImplementedError
```

```python
@dataclass(frozen=True)
class CollectionModelParams:
    p0_weed: float = 0.85
    p0_waste: float = 0.75
    alpha_per_m: float = 0.25
    beta: float = 2.0
    p_min: float = 0.05
    p_max: float = 0.95

@dataclass(frozen=True)
class ResourceSnapshot:
    battery_pct: float
    bin_fill: int
    bin_capacity: int = 12
    intake_active: bool = False
    at_dock: bool = False

    def __post_init__(self) -> None:
        if not 0.0 <= self.battery_pct <= 100.0: raise ValueError(...)
        if not 0 <= self.bin_fill <= self.bin_capacity: raise ValueError(...)

@dataclass(frozen=True)
class CollectionOutcome:
    success: bool
    reason_code: str
    probability: float
    resources_after: ResourceSnapshot

def evaluate_collection_attempt(
    rng: np.random.Generator,
    cls: EntityClass,
    range_m: float,
    heading_error_rad: float,
    retry_count: int,
    resources: ResourceSnapshot,
    params: CollectionModelParams,
) -> CollectionOutcome:
    """Algorithm 3. Validate intake, capture range/angle, and bin capacity
    (WEED=1 unit, WASTE=2 units). Compute
    p = clamp(p0[cls] * exp(-alpha*r) * max(0, cos|e|)**beta * 0.5**k,
              p_min, p_max). Draw u ~ U(0,1). Success is u < p.
    Bin changes only after a confirmed simulator removal; this function computes
    the proposed post-state, and the node commits it only after /world/pond/remove
    returns true.
    """
    raise NotImplementedError
```

```python
@dataclass(frozen=True)
class MissionConfig:
    map_grid: OccupancyGrid2D
    dock_pose: Pose2D
    weights: ScoringWeights
    collection: CollectionModelParams
    max_retries: int = 3
    battery_return_pct: float = 20.0
    bin_capacity: int = 12
    detection_ttl_s: float = 1.0
    init_timeout_s: float = 30.0
    nav_timeout_s: float = 90.0
    align_timeout_s: float = 20.0
    coverage_timeout_s: float = 60.0
    approach_distance_m: float = 1.2
    align_heading_tol_rad: float = 0.12

class NavStatus(str, Enum):
    IDLE = "IDLE"; ACTIVE = "ACTIVE"; SUCCEEDED = "SUCCEEDED"
    BLOCKED = "BLOCKED"; TIMEOUT = "TIMEOUT"; CANCELED = "CANCELED"

@dataclass(frozen=True)
class MissionSnapshot:
    phase: MissionPhase
    registry: TargetRegistry
    active_track_id: str | None
    tour: tuple[str, ...]
    nav: NavStatus
    nav_goal: Pose2D | None
    nav_started_s: float | None
    visited_cells: frozenset[tuple[int, int]]
    recovery_count: int
    started_s: float
    last_reason_code: str
    last_detail: str

@dataclass(frozen=True)
class MissionInput:
    sim_time_s: float
    robot_pose: Pose2D
    resources: ResourceSnapshot
    observations: tuple[TargetObservation, ...]
    nav_status: NavStatus
    collection_result: CollectionResult | None
    dock_result: DockResult | None
    sensors_ok: bool
    servers_ok: bool
    control_command: str | None

@dataclass(frozen=True)
class NavigateTo:
    pose: Pose2D
    reason: str

@dataclass(frozen=True)
class CancelNavigation:
    reason: str

@dataclass(frozen=True)
class StartCollection:
    track_id: str
    expected_class: EntityClass
    target_pose: Pose2D
    attempt_index: int

@dataclass(frozen=True)
class RequestDock:
    unload_bin: bool
    recharge_battery: bool

@dataclass(frozen=True)
class MarkTarget:
    track_id: str
    status: TrackStatus
    reason_code: str

@dataclass(frozen=True)
class PublishStatus:
    reason_code: str
    detail: str = ""

MissionEffect = NavigateTo | CancelNavigation | StartCollection | RequestDock | MarkTarget | PublishStatus

def step_mission(
    snapshot: MissionSnapshot,
    event: MissionInput,
    cfg: MissionConfig,
) -> tuple[MissionSnapshot, tuple[MissionEffect, ...]]:
    """Pure, deterministic, idempotent transition function implementing the
    table in 3.4. Never performs I/O, never reads wall clock, never imports ROS.
    """
    raise NotImplementedError

def approach_pose(target: Pose2D, robot: Pose2D, distance_m: float) -> Pose2D: ...
def align_pose(target: Pose2D, robot: Pose2D, distance_m: float) -> Pose2D: ...
def coverage_next_waypoint(grid: OccupancyGrid2D,
                           visited: frozenset[tuple[int, int]],
                           robot: Pose2D) -> Pose2D | None: ...
```

### 3.4 The FSM transition table

`step_mission()` is the implementation of this table. The table is the spec; every row is a unit test. Effects are declarative; the node executes them in order after the pure function returns.

| # | Phase | Condition | Next | Effects |
|---|---|---|---|---|
| 1 | INIT | `sensors_ok and servers_ok` | SCAN | Publish status `READY` |
| 2 | INIT | `now - started_s > init_timeout_s` | ERROR | Publish `INIT_TIMEOUT` |
| 3 | SCAN | registry has non-stale candidates | SELECT | Publish `TARGET_SELECTED` or `READY` |
| 4 | SCAN | no candidates, coverage incomplete | COVERAGE | `NavigateTo(coverage_next_waypoint(...))` |
| 5 | SCAN | no candidates, coverage complete | DONE | Publish `NO_TARGETS` |
| 6 | COVERAGE | a new candidate appears | SELECT | `CancelNavigation`; publish |
| 7 | COVERAGE | nav `SUCCEEDED` or `TIMEOUT` | SCAN | Publish `READY` |
| 8 | COVERAGE | nav `BLOCKED` | RECOVERY | `CancelNavigation`; publish `NAV_BLOCKED` |
| 9 | SELECT | tour non-empty | NAVIGATE | `NavigateTo(approach_pose(tour[0]))` |
| 10 | SELECT | tour empty | SCAN | Publish `READY` |
| 11 | NAVIGATE | nav `SUCCEEDED` | ALIGN | `NavigateTo(align_pose(target))` |
| 12 | NAVIGATE | nav `BLOCKED` or `TIMEOUT` | RECOVERY | `CancelNavigation`; publish `NAV_BLOCKED`/`NAV_TIMEOUT` |
| 13 | NAVIGATE | active target stale or moved > 0.30 m | NAVIGATE | `CancelNavigation`; `NavigateTo(new approach)` |
| 14 | NAVIGATE | bin full or battery <= threshold | RETURN | `CancelNavigation`; `NavigateTo(dock)` |
| 15 | ALIGN | heading error <= tolerance and range <= capture | COLLECT | `StartCollection(track, class, pose, attempt)` |
| 16 | ALIGN | align timeout or target stale | RECOVERY | `CancelNavigation`; publish `ATTEMPT_FAILED` |
| 17 | COLLECT | collection result success | UPDATE | Mark target COLLECTED; publish `DONE`-ready update |
| 18 | COLLECT | failure, `retries_used < max_retries` | RECOVERY | Increment retry; publish `ATTEMPT_FAILED` |
| 19 | COLLECT | failure, retries exhausted | UPDATE | `MarkTarget(UNAVAILABLE)`; publish `TARGET_UNAVAILABLE` |
| 20 | UPDATE | bin full or battery <= threshold | RETURN | `NavigateTo(dock)`; publish reason |
| 21 | UPDATE | any target remains or coverage incomplete | SELECT | Publish `TARGET_SELECTED`/`READY` |
| 22 | UPDATE | no targets and coverage complete | DONE | Publish `NO_TARGETS` |
| 23 | RECOVERY | retry budget available for the cause | NAVIGATE | `NavigateTo(adjusted_approach)`; publish reason |
| 24 | RECOVERY | retry budget exhausted | UPDATE | `MarkTarget(UNAVAILABLE)`; publish `TARGET_UNAVAILABLE` |
| 25 | RETURN | nav `SUCCEEDED` and within dock radius | SCAN or DONE | `RequestDock(unload=True, recharge=True)` |
| 26 | RETURN | dock result success | SCAN or DONE | Publish `DOCK_COMPLETE`; reset local active track |
| 27 | RETURN | nav `BLOCKED`/`TIMEOUT` or dock failure | ERROR | Publish `DOCK_FAILED`/`NAV_BLOCKED` |
| 28 | any | operator `STOP` | DONE | `CancelNavigation`; publish `ABORTED`/`DONE` |
| 29 | any | operator `ABORT` | ERROR | `CancelNavigation`; publish `ABORTED` |

The table encodes these invariants:

- No unbounded retry: every failure increments `retries_used`; at `max_retries` the target becomes `UNAVAILABLE`.
- A target leaves the queue only with a reason: `COLLECTED` or `UNAVAILABLE`.
- `RETURN` is reached only from `NAVIGATE`, `ALIGN`, `COLLECT`, or `UPDATE` when a resource threshold is crossed.
- `DONE` and `ERROR` are terminal except for an operator `STOP`/`ABORT`.
- `TENTATIVE` targets are never selected; only `CANDIDATE` targets enter `score_and_order_targets`.
- No transition reads scenario truth or a ground-truth entity ID.

Rows 13 and 23 use the *latest* target estimate, not the pose captured at selection time. That is how a moving or re-observed target is handled without restarting the mission.

### 3.5 Artifact schemas

All runtime artifacts are append-only JSON Lines or one-shot JSON. One writer per file.

```jsonl
# results/<run_id>/events.jsonl — written only by RunRecorderNode
{"schema_version":1,"run_id":"run_s007_medium_hsv","t":0.0,"type":"run_start","seed":7,"difficulty":"medium"}
{"schema_version":1,"run_id":"run_s007_medium_hsv","t":1.2,"type":"mission_status","state":"SCAN","reason_code":"READY","active_track_id":null}
{"schema_version":1,"run_id":"run_s007_medium_hsv","t":12.0,"type":"nav_goal","pose":{"x":3.1,"y":2.7,"yaw":0.3},"reason":"approach"}
{"schema_version":1,"run_id":"run_s007_medium_hsv","t":40.2,"type":"collection","track_id":"trk_003","target_class":"weed","target_pose":{"x":8.0,"y":5.2,"yaw":0.0},"success":true,"reason_code":"OK","attempt_index":1,"probability_used":0.61}
{"schema_version":1,"run_id":"run_s007_medium_hsv","t":40.2,"type":"resource","battery_pct":91.0,"bin_fill":1,"bin_capacity":12}
{"schema_version":1,"run_id":"run_s007_medium_hsv","t":182.3,"type":"mission_status","state":"DONE","reason_code":"NO_TARGETS","active_track_id":null}
```

```jsonl
# results/<run_id>/detections.jsonl — 2 Hz sample, written only by RunRecorderNode
{"schema_version":1,"t":12.5,"detector":"hsv","detections":[{"cls":"weed","confidence":0.88,"x":8.0,"y":5.2,"range_m":6.1,"bearing_rad":0.04}]}
```

```jsonl
# results/<run_id>/removals.jsonl — written only by CollectionControllerNode
# This is the private truth audit. It never appears on a ROS topic.
{"schema_version":1,"t":40.2,"track_id":"trk_003","attempt_index":1,"entity_id":"weed_03"}
```

```csv
# results/summary.csv — appended only by aqua_eval; one row per run, including failures
run_id,seed,difficulty,detector,scenario_sha256,config_sha256,git_sha,ros_distro,gz_version,started_utc,ended_utc,wall_s,sim_s,rtf,coverage_pct,collection_rate_pct,weed_collection_rate_pct,waste_collection_rate_pct,detection_precision,detection_recall,path_efficiency,recovery_count,completed,terminal_phase,failure_reason
```

`manifest.json` is written once by the runner before launch and never rewritten:

```json
{
  "run_id": "run_s007_medium_hsv",
  "seed": 7,
  "difficulty": "medium",
  "detector": "hsv",
  "scenario_path": "config/scenarios/scenario_007_medium.yaml",
  "scenario_sha256": "...",
  "config_sha256": "...",
  "environment_lock_sha256": "...",
  "git_sha": "...",
  "ros_distro": "jazzy",
  "gz_version": "harmonic",
  "launch_args": ["--headless", "--seed", "7"],
  "started_utc": "2026-12-15T10:00:00Z",
  "wall_elapsed_s": 213.4,
  "sim_elapsed_s": 180.0
}
```

`detections_eval.json` is derived by `aqua_eval` after the run, not by a runtime node. It contains per-class TP/FP/FN and the matching radius. `evidence_manifest.json` is created by `capture_report_figures.py` and lists every report asset, its source run, command, and SHA-256.

---

## 4. Ownership and invariants

Each stateful fact has exactly one writer. Readers may cache or project it, but only the owner mutates it. This is enforced by construction and by `test_architecture_rules.py`.

| Stateful fact | Single owner (writer) | Readers | Enforcement |
| --- | --- | --- | --- |
| Pond geometry, walls, dock pose, map grid | `aqua_description/config/pond_geometry.yaml` → `geometry_cli.py` | `aqua_gazebo`, `aqua_navigation`, `aqua_world_gen`, `aqua_eval` | Checked-in SDF/PGM are generated; `test_geometry_sync` compares bytes. |
| Scenario ground truth | `aqua_world_gen` (`ScenarioManifest` / YAML) | `ScenarioSpawnerNode`, `CollectionControllerNode` oracle, `aqua_eval` | Mission and perception never import `aqua_world_gen` and never open `config/scenarios/`. AST test. |
| Online target identity and retry history | `MissionManagerNode` (`TargetRegistry` in `MissionSnapshot`) | Dashboard via `/mission_status`; evaluator via events | Perception is stateless. Only the registry assigns `trk_NNN` and `retries_used`. |
| Battery and bin state | `CollectionControllerNode` (`ResourceLedger`) | mission, dashboard, recorder, evaluator | Only the controller mutates resources; all other access is through `/resources`. |
| Simulator entity deletion | `CollectionControllerNode` (`SimEntityOracle`) | Gazebo (`/world/pond/remove`) | Deleted only after a successful draw and confirmed capture envelope; the mission never names an entity. |
| Runtime event log | `RunRecorderNode` | evaluator, dashboard (read-only) | One process, one file, append + flush. No other node writes `events.jsonl`. |
| Detection samples | `RunRecorderNode` | evaluator | One writer, 2 Hz, from `/detections`. |
| Truth removal audit | `CollectionControllerNode` | evaluator | One writer, `removals.jsonl`, never published on a ROS topic. |
| Run metrics and `summary.csv` | `aqua_eval` (offline) | report, plots, operator | Computed only after the run terminates; dashboard never writes metrics. |
| Dashboard projection | `aqua_dashboard` (in memory) | operator | Not authoritative; rebuilt from topics; no control of motion. |
| Report assets | `capture_report_figures.py` (M6 only) | report builder | Assets promoted only after `evidence_manifest.json` is complete. |

### 4.1 Detection → stable target identity

`PerceptionNode` is **stateless across frames**. It publishes instantaneous observations in `base_link` with no target ID. `MissionManagerNode` transforms each detection into map coordinates with `tf2` (`map <- base_link` at `header.stamp`) and rejects frames older than `detection_ttl_s` (1.0 s).

`TargetRegistry.ingest()`:

- greedily matches each observation, highest confidence first, to the nearest same-class track within `0.75 m`;
- updates the track's EMA map pose with `alpha = 0.35`, refreshes `last_seen_s`, and increments `hit_count`;
- promotes `TENTATIVE` to `CANDIDATE` at `hit_count == 2`;
- allocates `trk_<seq:03d>` for unmatched observations;
- owns `retries_used` and transitions a track to `UNAVAILABLE` at the retry budget.

The mission manager never sees a truth ID. If a target is lost for longer than the TTL and reappears, it may become a new track; that is acceptable and explicit. The retry budget and blacklist are per mission anyway.

### 4.2 Correct entity removal without truth leakage

The mission sends `CollectTarget` with `track_id`, `expected_class`, and `target_map_pose`. It never sends an entity name.

`CollectionControllerNode` owns `SimEntityOracle`. On an attempt it:

1. computes the current `intake_link` pose in map frame from TF;
2. finds the nearest uncollected truth collectable of the requested class inside the physical capture envelope (`range <= 0.65 m`, `|heading_error| <= 0.45 rad`);
3. if none is inside, returns `NO_ENTITY` or `OUT_OF_RANGE` and publishes a failure event; a false-positive detection can never remove a real entity;
4. if one is inside, evaluates Algorithm 3 using the true intake-to-entity range and heading error;
5. on success, calls `/world/pond/remove` for that entity's Gazebo name, then appends the private audit line to `removals.jsonl`, updates the ledger, and publishes `CollectionEvent(success=true)`.

If the draw succeeds but the remove service fails, the controller publishes `REMOVE_FAILED`, does **not** change the bin, and leaves the entity in the world. The mission retries within budget. This is the crash-halfway story; it is unit-tested.

The entity name is the YAML ID by construction. `ScenarioSpawnerNode` spawns each entity with `name = entity_id`; there is no mapping table.

### 4.3 Battery and bin state

`CollectionControllerNode` is the sole writer of `ResourceLedger`:

- battery drains at 10 Hz from `/odom` twist and intake state: `(0.04 + 0.12|v| + 0.08|ω| + 0.15·intake) %/s` of sim time;
- `bin_fill` increments by 1 for weed and 2 for waste **only after** `/world/pond/remove` confirms deletion;
- `DockService` resets `bin_fill = 0` and recharges to `100.0` only when the robot is within `0.8 m` of the dock; it is idempotent;
- `MissionManagerNode` reads `/resources` and triggers `RETURN` at `bin_fill >= bin_capacity` or `battery_pct <= 20.0`.

The ledger is a frozen value object inside the controller. There is no shared mutable battery object, no second writer, and no dashboard write path.

### 4.4 Scenario truth stays out of the online mission path

Truth flows only through files and the simulator boundary:

- `aqua_world_gen` writes `config/scenarios/scenario_<seed>_<difficulty>.yaml` offline.
- `ScenarioSpawnerNode` reads that YAML at launch to spawn entities; it is a launch-time adapter.
- `CollectionControllerNode` reads the same YAML to resolve the physical entity at intake; that is the oracle.
- `aqua_eval` reads it after the run for metrics and reconciliation.

`MissionManagerNode`, `PerceptionNode`, and all of `aqua_navigation` do not receive the scenario path as a parameter or open the file. `test_architecture_rules.py` parses their ASTs and fails on imports from `aqua_world_gen`, `config/scenarios`, or any `entity_id` field in mission/perception source.

The event log carries no truth ID. Exact accounting is achieved by joining `events.jsonl` (track, attempt, pose) with `removals.jsonl` (track, attempt, entity ID) and the scenario YAML. The join is offline and auditable.

### 4.5 Static geometry consistency

`pond_geometry.yaml` is the only source for the 30 m × 30 m inner basin, 0.4 m perimeter walls, dock pose, robot start, 0.10 m/cell resolution, and map origin. `geometry_cli.py` emits:

- `src/aqua_gazebo/worlds/pond.sdf`;
- `src/aqua_navigation/maps/pond_static.pgm`;
- `src/aqua_navigation/maps/pond_static.yaml`.

`test_geometry_sync.py` re-runs the compiler in memory and fails if the checked-in bytes differ. Nav2 never receives geometry from another source. Scenario entities are runtime spawns and appear only through sensor/costmap data, not the static map.

### 4.6 Ownership audit

The two-writer candidates were checked explicitly:

- battery/bin: single writer, the collection controller;
- `/cmd_vel`: single writer, Nav2; the mission never publishes velocity;
- `events.jsonl`: single writer, the recorder;
- `detections.jsonl`: single writer, the recorder;
- `removals.jsonl`: single writer, the collection controller;
- scenario YAML: written once offline, read-only at runtime;
- static geometry artifacts: generated once, byte-checked;
- report assets: promoted only by the M6 capture script.

## 5. Milestones

Six milestones plus a one-week buffer. Each ends in a demoable capability, a recorded gate, and a tagged commit. A milestone starts only when its predecessor's exit criteria are written into `docs/progress.md`; partial credit is not a milestone. The dates assume a three-person, part-time team and a frozen report specification.

The report's Table 3.5 is written in relative academic phases beginning in August 2026. The build remaps those phases into the actual December–February window:

| Report Table 3.5 phase | Report period | Build window | Milestones |
|---|---|---|---|
| Requirements and literature | Aug–Sep 2026 | Complete before 9 Dec 2026 | Report, verifier, grounding brief |
| Workspace and world | Sep–Oct 2026 | 9–24 Dec 2026 | M0, M1 |
| Perception and navigation | Oct–Nov 2026 | 17 Dec 2026–16 Jan 2027 | M1–M3 |
| Mission and collection | Nov–Dec 2026 | 25 Dec 2026–16 Jan 2027 | M2–M3 |
| Dashboard and evaluation | Dec 2026–Jan 2027 | 17 Jan–5 Feb 2027 | M4–M5 |
| Integration and report | Jan–Feb 2027 | 6–27 Feb 2027 | M6 + buffer |

### M0 — Platform pin and compiling skeleton (9–16 December 2026)

**Goal.** A fresh host can build the pinned container, compile every interface, and run the fast check target. No simulation behaviour is expected yet.

**Work.**

1. `git init`, add `.gitignore` (`build/`, `install/`, `log/`, `__pycache__/`, generated results), a README stub, and the plan-of-record link.
2. Write `docker/Containerfile` for Ubuntu 24.04 with ROS 2 Jazzy, Gazebo Harmonic, `ros_gz`, Nav2, and the Python test toolchain. Pin apt sources and the final image digest. Write `docker/entrypoint.sh` to source ROS and `/ws/install/setup.bash`.
3. Write `scripts/aqua` with subcommands `image`, `build`, `check`, `demo`, `mission`, `eval-batch`, `geometry`, and `env-lock`. Every command runs through Podman with the host UID and the repository mounted at `/ws`.
4. Create all ten package skeletons. Each Python package gets `core.py` (pure), a node/server module (I/O only), `test/`, `package.xml`, and `setup.py`.
5. Define every message, service, and action in Section 3.1 and compile them. Field layouts are frozen after this milestone; later changes require a schema bump and a plan amendment.
6. Add `test_architecture_rules.py` (AST checks for `rclpy`/`aqua_msgs`/scenario imports in `core.py`), `test_geometry_sync.py` stub, and `scripts/check.sh` with `--fast` and `--sim` modes.
7. Run the report verifier baseline and record its output. `report/` is not edited.

**Commands.**

```bash
./scripts/aqua image
./scripts/aqua env-lock > config/environment.lock.json
./scripts/aqua build
./scripts/aqua check --fast
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --doctor
```

**Exit criteria.**

- [ ] A clean host with rootless Podman builds the image without manual steps.
- [ ] `colcon build` compiles all ten packages, and `ros2 interface show aqua_msgs/msg/MissionStatus` works inside the container.
- [ ] `scripts/aqua check --fast` passes, including the architecture test.
- [ ] The architecture test fails when a deliberate `import aqua_world_gen` is added to `aqua_mission/core.py`; the failure is demonstrated and then reverted.
- [ ] `config/environment.lock.json` records the image digest and exact ROS, Gazebo, Nav2, and Python versions.
- [ ] The report verifier's `--doctor` check passes and the baseline `--build --isolate` result is unchanged.

**Deferred.** Gazebo world, robot model, detectors, Nav2 configuration, any runtime node.

**Report gate.** None. `report/` must be byte-identical; store a directory hash before and after the milestone.

### M1 — World, robot, and perception loop (17–24 December 2026)

**Goal.** A headless pond launches, the robot spawns at the dock, a seeded scenario places entities, and the detector publishes `DetectionArray` messages. No navigation or mission logic yet.

**Work.**

1. Author `pond_geometry.yaml` and `geometry_cli.py`; generate `pond.sdf` and the Nav2 map. `test_geometry_sync.py` fails if checked-in bytes differ from a fresh compile.
2. Implement seeded placement in `aqua_world_gen/core.py`: bounds, overlap rejection, flood-fill reachability from the dock, canonical YAML output, and a manifest SHA-256. Reject invalid placements with a reason.
3. Build the catamaran URDF with camera, lidar, intake, and dock-start pose. Add the single `ros_gz_bridge.yaml` mapping. Launch Gazebo headless or GUI from `sim_pond.launch.py`.
4. Implement the HSV detector, camera-to-bearing projection, lidar range fusion, and stale/invalid range rejection in `aqua_perception/core.py`. Publish `/detections`; publish `/scan_obstacles` from a range-gated mask.
5. Range-gate the mask to `[range−0.35 m, range+0.35 m]` around each weed ray. Never mask a whole angular sector. Add tests for adjacent obstacles and out-of-window returns.
6. Add the first `RunRecorderNode` slice: subscribe to `/detections`, sample at 2 Hz into `detections.jsonl`, and write `run_start` into `events.jsonl`.
7. Save one raw overhead camera frame per run for later evidence. Do not promote it into `report/assets/`.
8. Implement `ScenarioSpawnerNode` against `/world/pond/create`; test that a spawned weed appears in camera and lidar data.

**Commands.**

```bash
./scripts/aqua geometry
./scripts/aqua build
./scripts/aqua check --fast
./scripts/aqua mission --seed 42 --difficulty medium --detector hsv --headless --max-sim-time-s 60
./scripts/aqua check --sim --filter "sim_smoke or perception"
```

**Exit criteria.**

- [ ] The same seed produces byte-identical scenario YAML on two runs; a different seed differs.
- [ ] An invalid overlapping placement is rejected with a machine-readable reason.
- [ ] The empty-pond smoke run produces zero detections and no false obstacle masks.
- [ ] One spawned weed produces exactly one `weed` detection within the configured range and bearing tolerance.
- [ ] `detections.jsonl` and `events.jsonl` are written by the recorder only; no other node opens them.
- [ ] The overhead frame is non-empty, at least 1280×720, and shows the robot and pond.

**Deferred.** Nav2, mission FSM, collection, resource limits, dashboard.

**Report gate.** None. Raw frames live in `results/` only.

### M2 — Navigation and first end-to-end collection (25 December 2026–5 January 2027)

**Goal.** One detected weed is approached, aligned to, collected, removed from Gazebo, and accounted for in `removals.jsonl`. The mission FSM is live and the event log is coherent.

**Work.**

1. Configure Nav2 on the static map: SmacPlanner2D, RegulatedPurePursuit, footprint and speed limits from `robot_calibration.yaml`, and a local costmap fed by `/scan` and `/scan_obstacles`.
2. Implement `step_mission()` in `aqua_mission/core.py` for FSM rows 1–17 of Table 3.4. Encode effects as data; no ROS calls in the core.
3. Implement `MissionManagerNode` as the only owner of `MissionSnapshot` and `TargetRegistry`. It executes effects, owns the Nav2 action client, and publishes `/mission_status`.
4. Implement `approach_pose()` and `align_pose()` from geometry and the latest target estimate. This replaces a weed costmap: stand off at the configured range, align heading, and re-plan when the target moves more than 0.30 m.
5. Implement `CollectionControllerNode` with `ResourceLedger`, seeded collection probability, the pose-bound `SimEntityOracle`, `/world/pond/remove`, and the single-writer `removals.jsonl`.
6. Add `MissionControl.srv` for start/stop/abort. No fault injection yet.
7. Wire `aquaclean_system.launch.py` and run the first headless end-to-end mission.

**Commands.**

```bash
./scripts/aqua check --fast
./scripts/aqua mission --seed 7 --difficulty medium --detector hsv --headless --max-sim-time-s 300
./scripts/aqua check --sim --filter "int01 or int02"
```

**Exit criteria.**

- [ ] `INT-01` passes: empty pond reaches `DONE`/`NO_TARGETS` cleanly with zero collection events.
- [ ] `INT-02` passes: one weed produces one detection, one navigation goal, one successful collection, and one removal.
- [ ] The join of `events.jsonl`, `removals.jsonl`, and the scenario YAML resolves exactly to the spawned entity.
- [ ] No `entity_id` appears in any ROS topic; a recorded-topic audit and the architecture test both pass.
- [ ] FSM rows 1–17 have unit tests, including timeout, stale target, and cancel paths.
- [ ] Battery stays in `[0, 100]` and bin fill never exceeds capacity in the resource tests.
- [ ] Nav2 respects the configured footprint and speed limits in the test scene.

**Deferred.** Fault injection, retries beyond the first recovery, moving targets, operator UI, batch evaluation.

**Report gate.** None. Record the first raw overhead and debug frames; do not touch the report.

### M3 — Robustness, faults, and operator path (6–16 January 2027)

**Goal.** Failures are bounded, observable, and recoverable within policy. Fault injection exists but is off by default.

**Work.**

1. Implement `FaultInject.srv` and `fault_injector_node.py` behind an explicit `enable_faults` parameter. The node is absent from the default launch graph.
2. Implement FSM rows 18–29: failure retries, retry exhaustion, recovery, return-to-dock, unload, recharge, operator stop/abort, and terminal states.
3. Implement the six Table 4.3 injections: tangled weed, blocked path, stale detection, full bin, low battery, bridge/service loss.
4. Add moving/re-observed target handling and the 0.30 m re-plan rule.
5. Implement the `DockService` server and verify bin unload and battery recharge reset the ledger.
6. Add degraded-sensor handling: stale scan or missing bridge causes a safe stop and a terminal `ERROR` with a reason, never motion on stale state.
7. Add the operator `MissionControl` command path and a test that STOP/ABORT cancels navigation.

**Commands.**

```bash
./scripts/aqua check --fast
./scripts/aqua check --sim --filter "int03 or int04 or sys01 or sys03"
./scripts/aqua mission --seed 11 --difficulty hard --detector hsv --headless --enable-faults --fault tangled_weed
```

**Exit criteria.**

- [ ] `INT-03` passes: waste behind a non-collectable obstacle is not selected; the planner either finds a feasible approach or reports a blocked reason.
- [ ] `INT-04` passes: a forced first-attempt failure logs two attempts and removes the entity only after the successful attempt.
- [ ] `SYS-01` passes: full bin and low battery each trigger `RETURN`, unload/recharge, and a clean resume or terminal state.
- [ ] `SYS-03` passes: a suppressed sensor stream produces `ERROR` with a reason and no stale-state motion.
- [ ] FSM rows 18–29 have unit tests, including retry exhaustion and double-fault cases.
- [ ] `enable_faults` defaults to false, and a test asserts the fault node is not launched by default.
- [ ] The source of every failure reason is one enum, used by both the FSM and the event schema.

**Deferred.** Full campaign, dashboard polish, evidence promotion, performance tuning.

**Report gate.** None.

### M4 — Evaluation, dashboard, and determinism (17–26 January 2027)

**Goal.** One command produces a complete run directory, one `summary.csv` row, and a dashboard view that agrees with the event stream. Two runs with the same seed produce the same manifest.

**Work.**

1. Finish `aqua_eval/runner.py`: scenario preparation, launch, timeout, cleanup, manifest before launch, metrics after termination.
2. Implement the Table 4.4 metrics with explicit denominators: coverage, collection rate by class, detection precision/recall with matching radius, path efficiency, recovery count.
3. Append one `summary.csv` row per run, including failures and timeouts. Never rewrite a previous row.
4. Implement `detections_eval.json` and the ground-truth reconciliation report from `events.jsonl` + `removals.jsonl` + scenario YAML.
5. Implement the dashboard projection and WebSocket bridge. Add a consistency test comparing the latest `/mission_status` and the latest event with the rendered state.
6. Add repeatability checks: same seed and config produce identical scenario and launch manifests; document that trajectories need not be bit-identical.
7. Render Figure 4.5 charts and the Figure 4.2 navigation view from recorded data; keep both in `results/` for M6.
8. Run a six-run smoke campaign (two seeds × three difficulties) and inspect every artifact.

**Commands.**

```bash
./scripts/aqua check --fast
./scripts/aqua check --sim --filter "sys02 or dashboard or repeatability"
./scripts/aqua eval-batch --seeds 101..102 --difficulties easy,medium,hard --detector hsv --workers 2 --output-dir results/smoke_2027
./scripts/aqua demo --seed 7 --difficulty medium --detector hsv
```

**Exit criteria.**

- [ ] A failed or timed-out run still writes a `summary.csv` row with `completed=false` and a reason.
- [ ] Hand-computed metric fixtures match the evaluator exactly; malformed records are flagged, not silently dropped.
- [ ] `SYS-02` passes on the smoke set: every run ID appears, including an injected timeout.
- [ ] Dashboard state agrees with the latest status and event in a timestamped comparison.
- [ ] Two runs of the same seed have identical `scenario_sha256` and `manifest.json` entity lists.
- [ ] Figure 4.2 and Figure 4.5 render from real run data and are visibly traceable to run IDs.
- [ ] The report verifier still passes with the untouched report.

**Deferred.** Full 60-run campaign, final evidence promotion, prose changes.

**Report gate.** None.

### M5 — Campaign, hardening, and acceptance evidence (27 January–5 February 2027)

**Goal.** The full 60-run campaign completes; every Table 5.3 acceptance row has an archived artifact; a fresh checkout reaches the demo.

**Work.**

1. Run the full campaign: 20 seeds × 3 difficulties, `hsv`, two workers. Retain every failure. Do not delete or overwrite run directories.
2. Measure real-time factor, wall time, and disk use. Tune only configuration and launch hygiene, not the domain rules.
3. Run the fresh-checkout test in a temporary directory: clone, build image, build workspace, run `INT-02`, run one batch worker.
4. Collect acceptance evidence for Table 5.3: repeatability manifests, detector schema samples, safety event logs, reconciliation reports, navigation pose/velocity records, evaluation manifest and plots, dashboard topic/UI comparison.
5. Write the README/runbook: prerequisites, first build, demo, campaign, known limitations, troubleshooting.
6. Freeze feature code after the campaign. Only defect fixes and evidence captures are allowed afterward.

**Commands.**

```bash
./scripts/aqua eval-batch --seeds 1..20 --difficulties easy,medium,hard --detector hsv --workers 2 --output-dir results/campaign_2027
./scripts/aqua check --sim
./scripts/aqua demo --seed 7 --difficulty medium --detector hsv   # fresh-checkout rehearsal
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --doctor
```

**Exit criteria.**

- [ ] `results/campaign_2027/summary.csv` has 60 rows, one per seed/difficulty pair, with no duplicates and no missing pair.
- [ ] Every failed or timed-out run is retained with a terminal phase and reason.
- [ ] All seven Table 5.3 criteria have a concrete artifact path recorded in `docs/acceptance.md`.
- [ ] The fresh-checkout rehearsal reaches the demo using only the README commands.
- [ ] `scripts/aqua check --sim` passes from a clean build.
- [ ] The report verifier still passes and `report/` is still untouched.
- [ ] Code is tagged `campaign-v1`; subsequent changes are fixes only.

**Deferred.** Report captions, asset promotion, and prose updates; those belong to M6.

**Report gate.** None. The report still shows mock-ups.

### M6 — Evidence capture and report integration (6–20 February 2027)

**Goal.** Replace the mock-ups with captured artifacts, make every caption and limitation statement truthful, and pass the full report verifier.

**Work, in this order.**

1. Freeze code at `campaign-v1`. Capture from the archived campaign, not from a fresh ad-hoc run.
2. Capture Figure 4.1 (overhead Gazebo frame), Figure 4.2 (navigation view rendered from recorded pose/path/map data), Figure 4.3 (detection overlay debug image), Figure 4.4 (Playwright screenshot of the live dashboard with run ID visible), Figure 4.5 (charts from `summary.csv`), and Figure 5.1 (real terminal transcript of `check --sim` plus a fault run).
3. Write `evidence_manifest.json` before touching the report. Each entry records figure label, asset path, source run ID, source artifact, producing command, capture time, git SHA, and SHA-256.
4. Run `capture_report_figures.py --check`: every asset exists, is at least 10 KB, has the expected dimensions, and its hash matches the manifest.
5. Only after the manifest is complete, edit `report/assets/` and `report/build_report.py`:
   - `FIGURES` captions at lines 58–63 lose “illustrative mock-up” and “synthetic example data”;
   - the figure prose at lines 1122–1128, 1160–1171, 1174, and 1185–1186 stops calling replaced figures mock-ups;
   - the Chapter 5 limitation paragraph at line 1225 and the abstract at line 788 are rewritten to say simulation evidence exists but no field trial exists;
   - Figure 4.5's caption states the campaign size, seeds, and date.
6. Update `assert_report.py` in the same commit:
   - `DISCLAIMER` (line 38) becomes the new simulation-only disclaimer;
   - the `figures.mockup_labels` check (lines 358–367) requires “captured” for Figures 4.1–4.4 and 5.1, rejects “mock-up”/“illustrative” there, and requires “measured” for Figure 4.5 instead of “synthetic”.
7. Rebuild the report and run the full verifier. Fix pagination, contents, and list-of-figures references until clean.
8. Tag `evidence-v1` and archive the manifest, assets, and verifier output.

**Commands.**

```bash
./scripts/aqua capture-evidence --campaign-dir results/campaign_2027 --promote-assets
./scripts/aqua check-evidence --manifest results/campaign_2027/evidence_manifest.json
report/.venv/bin/python .opencode/skills/verify-aquaclean-report/scripts/assert_report.py --build --isolate
```

**Exit criteria.**

- [ ] Every report asset has a manifest entry with a source run ID and matching SHA-256.
- [ ] No replaced figure is described as a mock-up, illustrative, or synthetic anywhere in the report text.
- [ ] Figure 4.4 shows the dashboard for a named run; Figure 5.1 shows real test counts and durations.
- [ ] `assert_report.py --build --isolate` exits 0 with zero failed checks, including `figures.mockup_labels`, `figures.assets`, and page-reference checks.
- [ ] The rebuilt PDF's contents and list of figures resolve to the correct pages.
- [ ] `evidence-v1` is tagged and the manifest is committed next to the assets.

**Deferred.** Nothing. If an asset cannot be captured truthfully, leave the original mock-up and its label in place; a missing replacement is acceptable, a mislabeled one is not.

**Report gate.** This is the only milestone allowed to modify `report/`, `build_report.py`, or `assert_report.py`.

### Buffer and cut order (21–27 February 2027)

The buffer exists for verifier pagination fixes, a failed capture, and demonstration rehearsal. It is not feature time.

If the schedule slips, cut in this order:

1. the optional C++ costmap layer, which is already outside the critical path;
2. the YOLOv8n/ONNX detector mode, keeping HSV as the measured mode and documenting the adapter as untested;
3. dashboard polish beyond the consistency check;
4. the hard-difficulty campaign seeds, only with an explicit reduction recorded in the report.

Never cut the evidence manifest, the truth audit, the architecture tests, the FSM row tests, or the final verifier run.

---

## 6. Verification and evidence

The report's Tables 5.1–5.3 are the verification contract. This section maps each row to a test, a command, and an artifact. A test that is not automated is not evidence; an artifact that cannot be reproduced from a named command is not evidence either.

### 6.1 Test layers

| Layer | What it proves | Tooling | Command | Budget |
|---|---|---|---|---|
| Unit | Pure domain rules: scenario, fusion, scoring, FSM, collection, metrics | `pytest`, no `rclpy`, no Gazebo | `./scripts/aqua check --fast` | < 60 s |
| Component | Node translation: wire types in/out, parameters, service validation | `pytest` + `rclpy` with fake publishers, no simulator | `./scripts/aqua check --component` | < 5 min |
| Integration | Launch graphs, topics, actions, services, Nav2, Gazebo | `launch_testing`, headless Gazebo | `./scripts/aqua check --sim --filter <ID>` | < 30 min |
| System | Repeated seeds, batch metrics, dashboard consistency, acceptance | `aqua_eval` runner + pytest markers | `./scripts/aqua check --sim` | < 90 min |
| Evidence | Report assets and manifest integrity | capture/verify scripts | `./scripts/aqua verify-evidence` | < 2 min |

Rules that apply to every layer:

- Seeded RNG only. No `random.` call in `core.py`; randomness is injected as a `Random` instance or a `SeedSequence`.
- Every run writes `manifest.json` before launch, including git SHA, environment lock hash, scenario hash, and config hash.
- Tests read runtime files only through the documented schemas, never by parsing log text.
- Flaky tests are quarantined with an issue and a failing marker. They are never retried until green in CI.
- A test that needs a GUI is invalid. The evidence path is headless by construction.

### 6.2 Unit-test inventory (Table 5.1)

| Table 5.1 group | Test module | Cases | Assertion |
|---|---|---|---|
| Scenario generator | `aqua_world_gen/test/test_core.py` | Seed determinism, bounds, overlap, flood-fill reachability | Same seed yields the same manifest; invalid placement is rejected with a stable reason. |
| Perception fusion | `aqua_perception/test/test_core.py` | Bearing projection, lidar window, invalid ranges, stale frame, range gate | Range and bearing are within tolerance; invalid or stale data is excluded; adjacent obstacles survive the mask. |
| Target selector | `aqua_mission/test/test_selector.py` | Score ordering, type priority, blocked target, 2-opt | Ordering is stable for fixed input; an accepted swap never increases tour cost; blocked targets are excluded. |
| Mission FSM | `aqua_mission/test/test_fsm.py` | Every Table 3.4 row, timeout, cancel, retry exhaustion, operator commands | Only allowed transitions occur; illegal transitions raise; exhausted targets are marked and skipped. |
| Collection and resource model | `aqua_mission/test/test_collection.py` | Capacity, seeded probability, battery threshold, unload, capture envelope | Bin never exceeds capacity; fixed seed reproduces outcomes; the ledger update is atomic. |
| Metric evaluator | `aqua_eval/test/test_metrics.py` | Coverage denominator, class counts, matching radius, missing fields | Hand-computed fixtures match; malformed records are flagged. |
| Geometry consistency | `aqua_world_gen/test/test_geometry_sync.py` | Recompile SDF/PGM/YAML | Checked-in bytes equal a fresh compile. |
| Architecture rules | `test/test_architecture_rules.py` | `core.py` imports, `entity_id` fields, one writer per file | The build fails on a truth leak or a transport import in a pure module. |
| Artifact schemas | `aqua_eval/test/test_schemas.py` | JSONL/CSV fields, versions, required keys | Writers produce schema-valid rows; readers reject unknown versions. |

The FSM table is the single test matrix: one test per row, plus the illegal-transition sweep. If a row changes, its test changes in the same commit.

### 6.3 Integration and system tests (Tables 5.2 and 5.3)

| ID | Setup and action | Expected outcome | Automated test | Evidence |
|---|---|---|---|---|
| INT-01 | Launch empty valid pond and start mission | Nodes active; status reaches `SCAN`; mission terminates cleanly with no target | `test_int_01_empty_pond.py` | `results/int01/events.jsonl`, `summary.csv` row |
| INT-02 | Spawn one visible weed in a free corridor | Detection published, goal sent, one successful collection, one removal | `test_int_02_single_weed.py` | events, removals, overhead and debug frames |
| INT-03 | Place waste behind a non-collectable obstacle | Obstacle not selected for intake; planner finds a feasible approach or reports blocked | `test_int_03_obstacle.py` | events with `BLOCKED`/`UNAVAILABLE`, nav path |
| INT-04 | Force one collection failure, then permit retry | Failure and retry logged; target removed only after success | `test_int_04_retry.py` | two collection events, one removal |
| SYS-01 | Fill bin or lower battery during a multi-target mission | New targets paused; robot enters return/unload workflow | `test_sys_01_resources.py` | resource and status events, dock events |
| SYS-02 | Run fixed seeds at easy, medium, and hard density | Metrics include all run IDs; failure and timeout runs retained | `test_sys_02_batch.py` + campaign | `summary.csv`, manifests, charts |
| SYS-03 | Stop bridge or suppress a required sensor stream | Mission reports degraded input and stops safely, never using stale state | `test_sys_03_sensor_loss.py` | terminal `ERROR` event with reason |
| DET-01 | Launch the same seed twice | Identical scenario manifest and hashes; no duplicate run IDs | `test_det_01_repeatability.py` | two manifests, hash comparison |
| DASH-01 | Run a mission with the dashboard attached | Displayed state, track, battery, bin, and last event agree with ROS at sampled times | `test_dash_01_consistency.py` | timestamped topic/UI capture |

`DET-01` and `DASH-01` are the implementation tests behind the Table 5.3 repeatability and dashboard-consistency rows. They do not replace the report row IDs.

### 6.4 Fault matrix (Table 4.3)

| Fault | Injection | Expected safe behaviour | Test assertion |
|---|---|---|---|
| Tangled weed | Force first collection attempt to fail or lower probability | Log failure, adjust approach angle, retry within budget | Two attempts, adjusted approach, success or reasoned `UNAVAILABLE` |
| Blocked path | Spawn a rock in the planned corridor after the goal is sent | Cancel stale goal, replan or mark target temporarily unreachable | No collision; `BLOCKED` reason; target leaves queue with a reason |
| Stale detection | Delay or suppress active-target updates | Stop approach, rescan, do not use expired pose | No collection on a pose older than the stale threshold |
| Full bin | Set bin fill to capacity before an attempt | Reject collection and transition to `RETURN`/unload | `BIN_FULL` event, dock call, no overflow |
| Low battery | Drain below the return threshold | Cancel new targets and return to dock by a feasible route | `RETURN` before the next goal, no negative battery |
| Bridge/service loss | Stop a required Gazebo service or bridge topic | Report degraded state, pause safely, fail with a reason | `ERROR` terminal state, no `/cmd_vel` after loss |

Fault injection is a test tool:

- `FaultInject.srv` exists only in `aqua_mission/fault_injector_node.py`.
- The injector requires `enable_fault_injection:=true` and is absent from the default launch graph.
- Faults change inputs and simulator state, never mission truth or the event schema.
- Every injected fault is named in the run manifest so a result can be excluded from the clean campaign.

### 6.5 Determinism and repeatability

Three separate contracts, often confused:

1. **Scenario determinism.** `(seed, difficulty, generator_version)` produces byte-identical scenario YAML and an identical entity manifest. This is the report's repeatability criterion and is tested by `DET-01`.
2. **Domain-outcome determinism.** A fixed `(run_seed, track_id, attempt_index)` produces the same collection draw. The RNG is keyed by run, track, and attempt; no shared global stream. Given identical inputs, the FSM and resource ledger produce identical outputs.
3. **Run-level repeatability.** Two runs of the same seed need not have bit-identical trajectories, because Nav2 and physics use wall-clock scheduling. The claim is limited to identical manifests, identical scenario hashes, and metrics inside a documented tolerance. The report must not claim more.

Implementation rules:

- All nodes use `/clock` and sim time. Wall-clock timestamps exist only in `manifest.json`.
- The collection draw uses a hash of `(run_seed, track_id, attempt_index)` to seed a local RNG, so adding a new target cannot shift an earlier target's outcome.
- The evaluator records `scenario_sha256` and `config_sha256` in every row; a mismatch invalidates the comparison.
- A determinism failure blocks the milestone; it is not waived as simulator noise.

### 6.6 Artifact and figure evidence

| Figure | Captured source | Producer | Minimum check |
|---|---|---|---|
| 4.1 | Overhead Gazebo camera frame from a campaign run | `capture_report_figures.py` from `frames/overhead.png` | Non-blank, ≥ 1280×720, run ID and seed recorded |
| 4.2 | Navigation view rendered from recorded pose, path, map, and targets | `plots_real.py` from a run directory | Correct map bounds, path visible, target markers match events |
| 4.3 | Perception debug overlay on a real frame | `capture_report_figures.py` from `frames/debug.png` | Boxes, class labels, ranges, and timestamp visible |
| 4.4 | Playwright screenshot of the live dashboard | `capture_report_figures.py` against `:8080` | Run ID, state, battery, bin, and last event legible |
| 4.5 | Charts from `summary.csv` | `plots_real.py` over the campaign | Axes labelled, n=60, no synthetic values |
| 5.1 | Terminal transcript of `check --sim` plus a fault run | `script`/`tee` wrapper | Real counts, durations, pass/fail lines; only paths redacted |

`evidence_manifest.json` is the only bridge between a run and the report. It is written before any caption changes:

```json
{
  "schema_version": 1,
  "campaign": "campaign_2027",
  "created_utc": "2027-02-10T14:05:00Z",
  "git_sha": "<40 hex>",
  "environment_lock_sha256": "<64 hex>",
  "assets": [
    {
      "figure": "Figure 4.1",
      "path": "report/assets/fig_gazebo.png",
      "source_run": "run_s007_medium_hsv",
      "source_artifact": "results/campaign_2027/run_s007_medium_hsv/frames/overhead.png",
      "command": "./scripts/aqua capture-evidence --campaign-dir results/campaign_2027 --promote-assets",
      "captured_utc": "2027-02-10T13:40:00Z",
      "width": 1280,
      "height": 720,
      "sha256": "<64 hex>"
    }
  ]
}
```

Rules:

- Assets are copied, never symlinked. A report checkout must contain the bytes it displays.
- Hashes are recomputed after promotion and compared to the manifest.
- A missing entry blocks the report edit; a mismatched hash blocks the verifier.
- Figures 4.2 and 4.4 are the only renderable/screenshot exceptions; both must show a named run, and both captions say how they were produced.

### 6.7 Report verification procedure

The report verifier is a gate, not a formality. The current baseline is 47 PDF pages, captions for every figure, mock-up labels for Figures 4.1–4.4/5.1, “synthetic” for Figure 4.5, an abstract disclaimer, assets ≥ 10 KB, and correct contents/list-of-figures page references.

M6 order:

1. Capture and promote assets; build and hash the manifest.
2. Run `verify-evidence`; fix any missing or blank asset before touching text.
3. Update `report/build_report.py` `FIGURES` captions (lines 58–63). Replace “illustrative mock-up” with “captured simulation” and similar truthful wording; replace “synthetic example data” with “measured campaign data” for Figure 4.5.
4. Update the figure prose at lines 1122–1128, 1160–1171, 1174, and 1185–1186, the abstract at line 788, and the Chapter 5 limitations paragraph at line 1225 so no sentence claims that no captured evidence exists.
5. Update `assert_report.py` in the same commit: `DISCLAIMER` (line 38) must match the new abstract, and `figures.mockup_labels` (lines 358–367) must require captured/measured labels and reject mock-up/synthetic labels for the replaced figures.
6. Run `assert_report.py --build --isolate`. Fix pagination, contents, and list-of-figures references. Inspect the rendered PDF for blank pages and broken captions.
7. Commit assets, manifest, captions, prose, and verifier change together. Tag `evidence-v1` (the code stays at `campaign-v1`).

This is the one place where the verifier policy changes. The change is legitimate only because the evidence exists first and the new policy is stricter about what the report may claim.

### 6.8 Acceptance mapping (Table 5.3)

| Criterion | Implementation proof | Archived artifact |
|---|---|---|
| Repeatability | `DET-01` + `SYS-02` manifest comparison | Two manifests with identical scenario hashes |
| Perception interface | Unit schema tests + `INT-02` for HSV and the ONNX fixture mode | `detections.jsonl` sample and per-class validation report |
| Mission safety | FSM row tests + `SYS-01` + `SYS-03` | State/event log for injected resource and sensor faults |
| Collection accounting | `INT-02`/`INT-04` + reconciliation | Ground-truth-to-event reconciliation report |
| Navigation | `INT-03` + footprint/speed checks | Pose, `/cmd_vel`, and costmap sample for representative runs |
| Evaluation integrity | Runner manifest + metrics + `SYS-02` | Manifest, event files, metric script version, plots |
| Dashboard consistency | `DASH-01` | Timestamped topic/UI comparison |

The ONNX detector path is tested for the agreed `DetectionArray` schema with a pinned fixture model. Detection accuracy is reported for the HSV mode only unless a labelled dataset and trained weights are produced; the report must say which mode was measured.

---

## 7. Rationale

### Problem

The repository contains a 47-page specification, a report generator, and a verifier, but no ROS 2 code. The specification fixes the packages (Table 4.1), the interfaces (Table 3.2), the 29-row mission FSM (Table 4.2), the six fault scenarios (Table 4.3), the metrics (Table 4.4), and the acceptance tests (Tables 5.1–5.3). It also requires captured evidence to replace six mock-ups without breaking the verifier.

What makes the shape non-obvious is not ROS. It is the combination of constraints:

- Three students, part-time, eleven weeks, with no native ROS 2 or Gazebo on the host.
- A report that treats ground truth as a design hazard: scenario truth must not leak into the online mission, yet collection accounting must be exact.
- A verifier that currently requires every evidence figure to be labelled as a mock-up or synthetic, and page references that move whenever a caption changes.
- A simulator whose physics and Nav2 timing are not bit-deterministic, while the report's repeatability criterion is about scenario manifests.

Those constraints rule out the two shapes students usually reach for: one big ROS node with logic in callbacks, and a behavior-tree mission that hides the state table in XML. They also make "we will capture screenshots later" a schedule risk rather than a finishing task.

### Usage (caller's view)

Section 1 is the usage spec; the types in Section 3 are derived from it. The public surfaces are deliberately small:

- An operator runs `./scripts/aqua` (`demo`, `mission`, `eval-batch`, `capture-evidence`).
- A test calls `step_mission(snapshot, input) -> (snapshot, effects)` with a fabricated domain snapshot; no `rclpy`, no Gazebo, no mocks of transport.
- An evaluator calls `run_seeded_mission(MissionRunConfig(...))` and reads `RunResult`; files are an implementation detail behind it.
- A dashboard reads `/mission_status`, `/resources`, and events through a pure projection; it never controls motion.
- An evidence script calls one capture function per figure and writes a manifest; the report builder consumes the promoted bytes.

The call sites drove the types, not the reverse. `MissionInput` carries a status snapshot, latest detections, a navigation result, a collection result, and a clock; `MissionEffects` carries navigation, collection, docking, and status intent. Neither contains a ROS message, a Gazebo entity name, or a file handle.

### Shape

**Data structures first.** Five frozen structures carry the system:

- `ScenarioManifest`: offline truth, entity IDs, classes, poses, seed, difficulty. Written once, read by the spawner, the oracle, and the evaluator.
- `TargetRegistry` / `TargetRecord`: online identity, class, latest pose and covariance, status (`TENTATIVE`, `CANDIDATE`, `COLLECTED`, `UNAVAILABLE`), retry count, and history.
- `MissionSnapshot`: phase, active track, queue, coverage state, resource view, recovery state, and terminal reason.
- `ResourceLedger`: battery, bin fill/capacity, intake state, dock state; single writer.
- `RunManifest` / `MetricRow`: provenance and evaluation, written outside the runtime graph.

**Flow.** A timer samples the nodes into a `MissionInput`; `step_mission()` returns a new snapshot and a list of effects; `MissionManagerNode` executes the effects and publishes status. Perception is stateless: it converts camera and scan into domain detections. The collection controller owns the only truth lookup: it resolves the nearest scenario entity inside the intake envelope, evaluates the seeded draw, removes the entity, and records the private audit. The recorder is the only writer of the public event stream. The evaluator joins the public log, the private audit, and the scenario offline.

**Load-bearing decisions.**

1. **Pure kernel, thin shell** (per boundary discipline). All policy lives in `step_mission`, scoring, collection probability, and metric functions. Nodes parse, publish, and execute; they do not decide.
2. **One writer per fact** (per split ownership). The manager owns mission identity, the controller owns resources and removal, the recorder owns `events.jsonl`/`detections.jsonl`, the controller owns `removals.jsonl`, and the evaluator owns `summary.csv`.
3. **Pose-bound oracle** (per information hiding). The mission never sees an entity ID. The controller resolves truth only at the physical intake boundary, where the simulator itself must be addressed.
4. **A single geometry source** (per derive-instead-of-sync). `pond_geometry.yaml` compiles to the SDF, the Nav2 map, and the coverage grid; a byte-sync test makes divergence fail the build.
5. **Range-gated obstacle masking instead of a weed costmap** (per the one deliberate deviation). Nav2 receives a scan with weed rays removed only in a narrow band around the fused range; approach and align poses are computed by the mission. The report's C++ costmap layer is deferred, not faked.
6. **Evidence before captions** (per evidence integrity). An asset exists, has a run ID, and has a SHA-256 before any report sentence changes. The verifier policy is updated in the same commit as the captions it checks.

**Validation and invariants.** Validation happens once, at the boundary: YAML load, ROS deserialization, FastAPI parsing. Inside the kernel, constructors reject invalid states: bin fill outside capacity, battery outside `[0, 100]`, an unknown phase, a target without a reason, a removal without a capture envelope. Wire types never cross into `core.py`. The architecture test enforces the import boundary and the absence of truth IDs.

**What the surface hides.** `step_mission` hides the entire state table, coverage fallback, resource returns, recovery, and retry accounting behind one function. `run_seeded_mission` hides launch orchestration, timeouts, cleanup, manifests, and metric reconciliation. The collection action hides camera geometry, lidar fusion, the probability draw, entity resolution, and simulator removal. The capture script hides figure composition and hashing.

**What it deliberately does not do.** No SLAM, no fluid dynamics, no C++ costmap plugin, no dashboard authority over motion, no trained-detector accuracy claim without a model card, and no field-trial claim. Those are scope decisions, not omissions.

### Synthesis decision

The arena produced two structurally distinct whole-shape candidates:

- **Candidate A**: pure-domain functional kernel + thin ROS 2 shell + pose-bound simulator oracle.
- **Candidate B**: pure-FSM, headless-evidence architecture with a compressed milestone plan.

The cross-judge scored **Candidate A at 26/30** and **Candidate B at 25/30**. Candidate A became the base because its separation of domain policy, ROS translation, and truth resolution was the cleanest fit for the test and evidence constraints. Its kernel can be tested without a simulator, its truth boundary is structural rather than a convention, and its evidence plan uses the simulator's own frames for Figure 4.1 rather than a rendered substitute.

The synthesis adopted these pieces from Candidate B:

- the `/resources` `ResourceState` topic, so battery and bin have one observable owner;
- removal of `resolved_entity_id` from `CollectionEvent.msg`, so the event stream cannot leak truth;
- single-writer artifact schemas for `events.jsonl`, `detections.jsonl`, `removals.jsonl`, and `summary.csv`;
- the explicit FSM transition table as the test matrix;
- the headless-first evidence strategy;
- the coordinated M6 caption-and-verifier change.

It rejected Candidate B's use of matplotlib renders for Figures 4.1 and 4.2. A rendered chart is not a captured simulator view; the report's evidence requirement is better served by the actual overhead frame and a navigation view built from recorded run data, with the caption saying so. It also rejected Candidate B's compressed five-milestone calendar, which left no room for the report gate and the campaign.

The synthesis also makes one deliberate deviation from Candidate A's original shape and from the report: **no `/weed_costmap` consumed by Nav2**. Publishing a Python `OccupancyGrid` that Nav2 cannot interpret as non-lethal cost would be a fake integration. The implementation removes weed rays from `/scan_obstacles` in a narrow band and computes approach/align poses in the mission. This is the one report element intentionally deferred; the optional C++ `CostmapLayer` is a bounded stretch, not critical path. Section 3.2 records the deviation and its rationale.

### Tradeoffs accepted

- **We accept up to 100 ms of FSM reaction latency** in exchange for a pure, exhaustively testable transition function. Nav2 handles real-time control.
- **We accept mission-local target identity with spatial association** in exchange for one identity owner and a stateless perception node. A long occlusion can re-identify a target; the history records it.
- **We accept 2 Hz detection sampling in the recorder** in exchange for a compact, single-writer evidence log. Detection accuracy is computed from the same samples, with the limitation stated.
- **We accept a private `removals.jsonl` containing truth IDs** in exchange for exact accounting without putting truth on ROS. The file is written by the only node that may touch truth, and the evaluator joins it offline.
- **We accept no `/weed_costmap`** in exchange for no custom C++ layer and a shippable schedule. Dense weed patches may be treated as obstacles; the approach pose and re-plan rule mitigate it.
- **We accept a generated navigation view for Figure 4.2** in exchange for headless reproducibility. The caption says it is rendered from recorded data, not a live RViz screenshot.
- **We accept Python performance and one pinned image** in exchange for developer velocity and a host that needs only Podman.
- **We accept timestamped run IDs** in exchange for an auditable corpus, and scope the repeatability claim to scenario manifests, exactly as the report words it.
- **We accept simulation-only evidence** in exchange for truthful claims. Replacing mock-ups does not make the system field-ready.

### Alternatives considered

1. **Candidate B's pure-FSM, headless-evidence shape.** It lost by one point because it treated rendered figures as equivalent to captured simulator views and compressed the schedule past the report gate. Its resource topic, single-writer schemas, FSM table, and evidence discipline were grafted in. Interface depth was comparable; evidence fidelity and schedule realism were not.
2. **A monolithic ROS 2 autonomy node** combining perception, mission, collection, and truth lookup. It would start fastest, but it puts all state behind one callback soup, makes truth leakage likely, and cannot be unit-tested without `rclpy`. Rejected on interface depth and split ownership.
3. **A Nav2 behavior-tree mission** with custom BT nodes. It is expressive for navigation recovery, but it hides the report's explicit 29-row state table in XML and C++ nodes, and it moves the most-tested logic outside plain pytest. Rejected on testability and information leakage.
4. **A heavy C++ plugin stack** with a custom `CostmapLayer`, C++ BT nodes, and contact-based grasping. It would match the report's most literal reading, but the toolchain and physics risk are out of proportion to a three-student, eleven-week project. Rejected on schedule and interface depth.

### Open questions and risks

- **Does the report owner accept the no-`/weed_costmap` deviation?** If not, a C++ `CostmapLayer` must be scheduled in M3 or M5, and the schedule needs roughly five more days.
- **Is a generated navigation view acceptable for Figure 4.2**, or must it be a live RViz screenshot under Xvfb? The generated view is more reproducible; the alternative is possible but adds a rendering stack.
- **Is the ONNX detector path required to produce measured accuracy**, or is schema conformance with a fixture model sufficient for Table 5.3? The report calls YOLOv8n optional, but the acceptance table says both modes publish the agreed schema.
- **Will rootless Podman and Gazebo Harmonic render reliably on the host?** Software rendering may cut RTF below 0.5 and push the 60-run campaign past the compute budget. Measure in M1; if RTF is too low, reduce workers or resolution, not seeds.
- **How much report prose may M6 change?** The plan assumes a truth-only sweep: captions, figure introductions, abstract disclaimer, limitations, and conclusion claims. It does not rewrite the design chapters.
- **Is `removals.jsonl` acceptable as a private truth audit**, given the report's rule that truth stays out of the online path? The file never appears on ROS and is read only after the run.
- **Does the course require a specific ROS distro image or a GPU?** The plan pins Jazzy/Harmonic; a different image changes M0 and the evidence environment.
- **What is the acceptable wall-clock budget for the 60-run campaign?** The plan assumes two workers and a few hours; if the host is slower, the campaign window expands before M6.

### Next implementation step

Create the pinned container, `scripts/aqua`, and `aqua_msgs`, then make `./scripts/aqua check --fast` green; that is M0.

---

## Appendix A. Design red-flag screen

Every candidate and the synthesis were screened against the eight red flags before implementation. The verdict is **no blocking red flag**; two residual risks are controlled by tests and review.

| Red flag | Candidate A | Candidate B | Final synthesis |
|---|---|---|---|
| Shallow module | Pass: `step_mission`, `run_seeded_mission`, and the collection action hide substantial policy. | Pass: the FSM is one deep function. | Pass: the four public call sites hide the launch graph, truth, probability, and metrics. |
| Information leakage | Pass: transport types stop at `node.py`; truth stays in the oracle. | Pass after removing `resolved_entity_id`. | Pass: `CollectionEvent` carries no truth ID; `removals.jsonl` is private. |
| Temporal decomposition | Pass: modules group by knowledge, not launch order. | Pass. | Pass: the runner orchestrates stages but owns no domain rule. |
| Pass-through method | Pass: nodes translate and add policy; effects are not forwarded arguments. | Pass. | Pass: no service exists only to forward another service. |
| Split ownership | Pass: one writer per stateful fact. | Pass. | Pass: the ownership table in Section 4.6 is exhaustive; the dashboard is read-only. |
| Two ways to do one task | Pass: one spawn path, one removal path, one event path. | Pass. | Pass: `scripts/aqua` is the only host entry point and one recorder writes the public log. |
| Importable internals | Partial: Python cannot enforce privacy. | Partial. | Partial: package boundaries and the AST architecture test forbid cross-package internals; `core.py` is intentionally public. |
| Hand-synced list | Partial: the report FSM and the code table can drift. | Partial. | Partial: the transition table is one parameterized data structure and its tests; geometry derives from one YAML. The report table is reconciled once at M6. |

**Residual risks and controls.**

- **Python import privacy.** Python has no enforced private modules. The mitigation is the architecture test, package layout, and review; a caller can still import an internal module, but the build fails on the documented violations.
- **Report-versus-code FSM drift.** The report's Table 4.2 and the code's transition table are two representations. The code table is the test matrix; the report table is the specification. The M6 truth sweep includes a row-by-row reconciliation.

**Candidate screen note.** Candidate B was not rejected for a red flag; it lost on evidence fidelity and schedule realism. Candidate A's one red-flag-adjacent choice was the missing `/weed_costmap`; it is disclosed as a deviation rather than hidden behind a fake integration.

---

*End of plan. The report remains the binding specification; this document is the build contract. Update it before changing an interface, a schema, the FSM table, or the evidence policy.*

