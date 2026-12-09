"""Drive the catamaran to collect debris in Gazebo."""

import argparse
from math import atan2, cos, hypot, pi, sin
from os import environ
from pathlib import Path
import re
import subprocess
from time import monotonic, sleep
from uuid import uuid4

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.empty_pb2 import Empty
from gz.msgs10.entity_factory_pb2 import EntityFactory
from gz.msgs10.entity_factory_v_pb2 import EntityFactory_V
from gz.msgs10.entity_pb2 import Entity
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.msgs10.scene_pb2 import Scene
from gz.msgs10.twist_pb2 import Twist
from gz.msgs10.world_stats_pb2 import WorldStatistics
from gz.transport13 import Node

from aqua_world_gen.geometry_cli import load_geometry

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION = ROOT / "src/aqua_description"
WORLD = ROOT / "src/aqua_gazebo/worlds/pond.sdf"
ROBOT = "aqua_cleaner"
TARGET = "demo_weed"
WEED_PREFIX = "pond_weed_"
TOOLBAR_SHAPE = re.compile(r"(box|sphere|cone|cylinder|capsule|ellipsoid)(_[0-9]+)?")
INTAKE_REACH_M = 0.75
APPROACH_TIMEOUT_SIM_S = 35
STATS_TIMEOUT_S = 15
MAX_BATCH_SIZE = 25
SPAWN_CLEARANCE_M = 1.5
# Gazebo Harmonic draws a 20 × 20 grid of one-metre cells centred at (0, 0).
# Use every other cell for room between weeds.
GRID_SPAWN_COORDINATES = tuple(cell + 0.5 for cell in range(-10, 10, 2))

TARGET_SDF = """<sdf version="1.9">
  <model name="demo_weed">
    <static>true</static>
    <link name="patch">
      <visual name="leaves">
        <geometry><ellipsoid><radii>0.16 0.28 0.11</radii></ellipsoid></geometry>
        <material><ambient>0.12 0.85 0.12 1</ambient>
        <diffuse>0.12 0.85 0.12 1</diffuse></material>
      </visual>
    </link>
  </model>
</sdf>"""


def make_factory(name, sdf, x, y, z, yaw=0.0):
    factory = EntityFactory(name=name, sdf=sdf, allow_renaming=False)
    factory.pose.position.x = x
    factory.pose.position.y = y
    factory.pose.position.z = z
    factory.pose.orientation.w = cos(yaw / 2)
    factory.pose.orientation.z = sin(yaw / 2)
    return factory


def is_debris(name):
    return name == TARGET or name.startswith(WEED_PREFIX) or TOOLBAR_SHAPE.fullmatch(name) is not None


def distance(a, b):
    return hypot(a.x - b.x, a.y - b.y)


class PondDemo:
    def __init__(self):
        self.geometry = load_geometry(DESCRIPTION / "config/pond_geometry.yaml")
        self.poses = {}
        self.stats_update = None
        self.models = {}
        self.collected = 0
        self.node = Node()
        if not self.node.subscribe(Pose_V, "/world/pond/pose/info", self.on_pose):
            raise RuntimeError("Could not subscribe to Gazebo pose updates")
        if not self.node.subscribe(WorldStatistics, "/world/pond/stats", self.on_stats):
            raise RuntimeError("Could not subscribe to Gazebo world statistics")
        self.velocity = self.node.advertise(f"/model/{ROBOT}/cmd_vel", Twist)

    def on_stats(self, stats):
        self.stats_update = (stats, monotonic())

    def on_pose(self, poses):
        self.poses = {pose.id: pose for pose in poses.pose}

    def request(self, operation, message):
        return self.node.request(f"/world/pond/{operation}", message, type(message), Boolean, 1000)

    def refresh_models(self):
        ok, scene = self.node.request("/world/pond/scene/info", Empty(), Empty, Scene, 500)
        if ok:
            self.models = {model.id: model for model in scene.model}
        return ok

    def wait_for_scene(self, predicate):
        deadline = monotonic() + 3
        while monotonic() < deadline:
            if self.refresh_models() and predicate():
                return True
            sleep(0.05)
        return False

    def spawn(self, factory):
        deadline = monotonic() + 20
        while monotonic() < deadline:
            ok, reply = self.request("create", factory)
            if ok:
                if not reply.data:
                    raise RuntimeError(f"Gazebo rejected spawning {factory.name}")
                return
        raise RuntimeError(f"Gazebo create service timed out while spawning {factory.name}")

    def open_grid_cells(self, reference, occupied):
        origin = self.geometry.origin
        cells = [
            (x, y)
            for x in GRID_SPAWN_COORDINATES
            for y in GRID_SPAWN_COORDINATES
            if origin.x + 0.5 <= x <= origin.x + self.geometry.inner_width_m - 0.5
            and origin.y + 0.5 <= y <= origin.y + self.geometry.inner_height_m - 0.5
            and all(hypot(x - ox, y - oy) >= SPAWN_CLEARANCE_M for ox, oy in occupied)
        ]
        return sorted(cells, key=lambda point: hypot(point[0] - reference.x, point[1] - reference.y))

    def add_debris(self, count):
        if not 1 <= count <= MAX_BATCH_SIZE:
            raise ValueError(f"Enter a count between 1 and {MAX_BATCH_SIZE}.")
        if not self.refresh_models():
            raise RuntimeError("Could not read the pond from Gazebo.")

        poses = self.poses
        robot = next((model for model in self.models.values() if model.name == ROBOT), None)
        if robot is None:
            raise RuntimeError("The robot is missing from the pond.")
        position = poses.get(robot.id, robot.pose).position
        dock = self.geometry.dock_pose
        occupied = [(position.x, position.y), (dock.x, dock.y)]
        pond_structure = {"basin", "south", "north", "east", "west", "dock", ROBOT}
        for model_id, model in self.models.items():
            if model.name not in pond_structure:
                point = poses.get(model_id, model.pose).position
                occupied.append((point.x, point.y))

        available = self.open_grid_cells(position, occupied)
        if len(available) < count:
            raise RuntimeError(f"Only {len(available)} open grid spots. Try a smaller count.")

        batch = EntityFactory_V()
        names = set()
        for x, y in available[:count]:
            name = f"{WEED_PREFIX}{uuid4().hex[:10]}"
            names.add(name)
            batch.data.append(make_factory(name, TARGET_SDF, x, y, 0.11))
        ok, reply = self.request("create_multiple", batch)
        if not ok or not reply.data:
            raise RuntimeError("Gazebo did not accept the debris batch.")
        if not self.wait_for_scene(lambda: names <= {model.name for model in self.models.values()}):
            raise RuntimeError("Could not confirm the full debris batch in Gazebo.")

    def debris_positions(self, poses):
        geometry = self.geometry
        xmin, ymin = geometry.origin.x, geometry.origin.y
        xmax, ymax = xmin + geometry.inner_width_m, ymin + geometry.inner_height_m
        targets = {}
        for model_id, model in self.models.items():
            if is_debris(model.name) and model_id in poses:
                point = poses[model_id].position
                if xmin < point.x < xmax and ymin < point.y < ymax and -0.1 <= point.z <= 1.0:
                    targets[model_id] = point
        return targets

    def collect(self, server, headless, panel):
        startup_deadline = monotonic() + STATS_TIMEOUT_S
        next_scene_update = 0.0
        target_id = None
        previous_sim_time = 0.0
        skipped = {}
        while server.poll() is None:
            if panel is not None:
                panel.process_events()
            sleep(0.05)
            update = self.stats_update
            now = monotonic()
            if update is None:
                if now >= startup_deadline:
                    raise RuntimeError("Gazebo did not send world statistics")
                continue

            stats, received_at = update
            if now - received_at >= STATS_TIMEOUT_S:
                raise RuntimeError("Gazebo stopped sending world statistics")
            if now >= next_scene_update:
                self.refresh_models()
                next_scene_update = now + 0.5

            poses = self.poses
            targets = self.debris_positions(poses)
            robot = next((poses.get(i) for i, model in self.models.items() if model.name == ROBOT), None)
            if panel is not None:
                panel.update_status(stats.paused, len(targets), self.collected)
            if stats.paused:
                continue
            if headless and robot is None and now >= startup_deadline:
                raise RuntimeError("Gazebo did not send the robot pose")
            if robot is None:
                continue

            sim_time = stats.sim_time.sec + stats.sim_time.nsec / 1_000_000_000
            if sim_time < previous_sim_time:
                if headless:
                    raise RuntimeError("The simulation was reset during the approach")
                target_id = None
                skipped.clear()
            previous_sim_time = sim_time
            available = {
                i: point for i, point in targets.items()
                if i not in skipped or distance(point, skipped[i]) >= 0.5
            }
            if target_id not in available:
                if not available:
                    if headless and now >= startup_deadline:
                        raise RuntimeError("The sample weed is missing from the pond")
                    self.velocity.publish(Twist())
                    continue
                start = robot.position
                target_id = min(available, key=lambda i: distance(start, available[i]))
                approach_deadline = sim_time + APPROACH_TIMEOUT_SIM_S + distance(start, available[target_id]) / 0.4
                print(f"Approaching {self.models[target_id].name}.", flush=True)

            point = available[target_id]
            if sim_time >= approach_deadline:
                message = f"Approach timed out for {self.models[target_id].name}."
                if headless:
                    raise RuntimeError(message)
                print(message, flush=True)
                self.velocity.publish(Twist())
                skipped[target_id] = point
                target_id = None
                continue

            dx, dy = point.x - robot.position.x, point.y - robot.position.y
            remaining = hypot(dx, dy)
            q = robot.orientation
            yaw = atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y**2 + q.z**2))
            error = (atan2(dy, dx) - yaw + pi) % (2 * pi) - pi

            if remaining <= INTAKE_REACH_M and abs(error) < 0.15:
                self.velocity.publish(Twist())
                name = self.models[target_id].name
                ok, reply = self.request("remove", Entity(id=target_id, type=Entity.MODEL))
                removed = ok and reply.data and self.wait_for_scene(lambda: target_id not in self.models)
                if not removed:
                    message = f"Could not confirm removal of {name}."
                    if headless:
                        raise RuntimeError(message)
                    print(message, flush=True)
                    skipped[target_id] = point
                else:
                    self.collected += 1
                    label = "Weed" if name == TARGET or name.startswith(WEED_PREFIX) else name
                    print(f"{label} collected after {distance(robot.position, start):.2f} m of robot travel.", flush=True)
                    if headless:
                        return
                target_id = None
                continue

            command = Twist()
            command.angular.z = max(-0.9, min(0.9, 2 * error))
            if abs(error) < 0.25:
                command.linear.x = min(0.55, max(0.12, remaining - INTAKE_REACH_M))
            self.velocity.publish(command)

        if headless:
            raise RuntimeError("Gazebo exited before the weed was collected")

    def run(self, server, headless):
        start = self.geometry.robot_start
        robot_urdf = subprocess.check_output(
            ["xacro", str(DESCRIPTION / "urdf/aqua_cleaner.urdf.xacro")], text=True
        )
        dock = self.geometry.dock_pose
        cells = self.open_grid_cells(start, [(start.x, start.y), (dock.x, dock.y)])
        if not cells:
            raise RuntimeError("There is no open grid spot for the sample weed")
        target_x, target_y = cells[0]
        self.spawn(make_factory(ROBOT, robot_urdf, start.x, start.y, 0.15, start.yaw))
        self.spawn(make_factory(TARGET, TARGET_SDF, target_x, target_y, 0.11))
        if not self.wait_for_scene(lambda: {ROBOT, TARGET} <= {m.name for m in self.models.values()}):
            raise RuntimeError("Could not confirm the robot and sample weed in Gazebo")
        panel = None
        if not headless:
            from pond_demo_ui import DebrisPanel

            panel = DebrisPanel(self.add_debris, MAX_BATCH_SIZE)
            print("Use Pond Debris to add weeds. Press Play in Gazebo to start collecting.", flush=True)
        try:
            self.collect(server, headless, panel)
        finally:
            self.velocity.publish(Twist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true", help="exit after collecting the sample weed")
    args = parser.parse_args()
    environ["GZ_PARTITION"] = f"aquaclean-demo-{uuid4().hex}"
    command = ["gz", "sim"]
    if args.headless:
        command.extend(("-s", "-r"))
    server = subprocess.Popen([*command, str(WORLD)])
    try:
        PondDemo().run(server, args.headless)
        return 0 if args.headless else server.wait()
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Demo failed: {error}", flush=True)
        return 1
    except KeyboardInterrupt:
        return 130
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    raise SystemExit(main())
