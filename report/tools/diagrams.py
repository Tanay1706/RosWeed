"""Generate the architecture, data-flow and UML figures for the report."""

from __future__ import annotations

import os

from svg import (AMBER, AMBER_SOFT, BLUE, BLUE_SOFT, GREEN, GREEN_SOFT, GREY, INK,
                 LIGHT, LINE, MUTED, PAPER, RED, RED_SOFT, TEAL, TEAL_SOFT, arrow,
                 circle, diamond, elbow, ellipse, label_arrow, line, multiline, path,
                 rect, rect_text, svg, text)

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)


def save(name: str, content: str):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(content)


def rot_text(x, y, value, size=18, fill=MUTED, weight="bold"):
    return (
        f'<text x="{x}" y="{y}" font-family="Liberation Sans, sans-serif" '
        f'font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'transform="rotate(-90 {x} {y})" text-anchor="middle">{value}</text>'
    )


def layer(x, y, w, h, title, color=LIGHT):
    body = [rect(x, y, w, h, fill=color, stroke=LINE, rx=14, sw=1.2)]
    body.append(rect(x, y, 34, h, fill=INK, stroke=INK, rx=14, sw=1))
    body.append(rot_text(x + 23, y + h / 2, title.upper(), size=15, fill=PAPER))
    return "".join(body)


# --------------------------------------------------------------------------- 3.1
def architecture():
    b = [layer(40, 30, 1520, 140, "Monitor")]
    b += [layer(40, 190, 1520, 210, "Autonomy")]
    b += [layer(40, 420, 1520, 160, "Perception")]
    b += [layer(40, 600, 1520, 120, "Middleware")]
    b += [layer(40, 740, 1520, 230, "Simulation")]

    # monitoring
    b.append(rect_text(110, 55, 330, 80, "Mission dashboard",
                       ["FastAPI + HTML/JS", "state, battery, bin, map"], fill=TEAL_SOFT, stroke=TEAL))
    b.append(rect_text(470, 55, 320, 80, "Batch evaluator",
                       ["N seeds × 3 difficulties", "headless missions"], fill=TEAL_SOFT, stroke=TEAL))
    b.append(rect_text(820, 55, 300, 80, "Metrics and logs",
                       ["CSV, JSONL, scenario YAML"], fill=PAPER, stroke=LINE))
    b.append(rect_text(1150, 55, 370, 80, "Report generator",
                       ["pandas + matplotlib", "tables, box plots, analysis"], fill=PAPER, stroke=LINE))

    # autonomy
    b.append(rect_text(110, 215, 400, 155, "Mission manager",
                       ["FSM · target scoring · 2-opt", "coverage fallback · recovery", "NavigateToPose client"],
                       fill=BLUE_SOFT, stroke=BLUE))
    b.append(rect_text(540, 215, 430, 155, "Nav2",
                       ["Smac planner · MPPI controller", "obstacle + weed costmap layers", "behaviour-tree recoveries"],
                       fill=BLUE_SOFT, stroke=BLUE))
    b.append(rect_text(1000, 215, 520, 155, "Collection controller",
                       ["intake joint · probabilistic success", "bin capacity · battery model", "return-to-dock and unload"],
                       fill=AMBER_SOFT, stroke=AMBER))

    # perception
    b.append(rect_text(110, 450, 320, 100, "OpenCV detector",
                       ["HSV green / light-grey", "contours + lidar range"], fill=GREEN_SOFT, stroke=GREEN))
    b.append(rect_text(460, 450, 320, 100, "YOLOv8n detector",
                       ["3 classes, ONNX, 5 Hz", "trained on sim frames"], fill=GREEN_SOFT, stroke=GREEN))
    b.append(rect_text(810, 450, 300, 100, "Detection fusion",
                       ["bbox + range + bearing", "/detections, debug image"], fill=PAPER, stroke=LINE))
    b.append(rect_text(1140, 450, 380, 100, "Weed costmap layer",
                       ["high-cost traversable cells", "feeds Nav2 inflation"], fill=PAPER, stroke=LINE))

    # bridge
    b.append(rect_text(110, 630, 350, 60, "", [], fill=PAPER, stroke=LINE))
    b.append(text(285, 667, "topics: /scan /camera /odom /cmd_vel", size=18, anchor="middle"))
    b.append(rect_text(490, 630, 310, 60, "", [], fill=PAPER, stroke=LINE))
    b.append(text(645, 667, "TF, /clock, sensor QoS", size=18, anchor="middle"))
    b.append(rect_text(830, 630, 340, 60, "", [], fill=PAPER, stroke=LINE))
    b.append(text(1000, 667, "services: create / remove / joint", size=18, anchor="middle"))
    b.append(rect_text(1200, 630, 320, 60, "", [], fill=PAPER, stroke=LINE))
    b.append(text(1360, 667, "DDS discovery, rosout", size=18, anchor="middle"))

    # simulation
    b.append(rect_text(110, 780, 300, 150, "Pond world",
                       ["30 × 30 m, grey walls", "flat water plane, no shadows", "125 Hz physics"],
                       fill=LIGHT, stroke=LINE))
    b.append(rect_text(440, 780, 370, 150, "Catamaran",
                       ["primitive hulls · intake · bin", "velocity control + odometry", "1.2 × 0.7 m"],
                       fill=LIGHT, stroke=LINE))
    b.append(rect_text(840, 780, 300, 150, "Sensors",
                       ["RGB 320 × 240 @ 10 Hz", "2D lidar 360 samples, 8 m", "IMU, GPS, odometry"],
                       fill=LIGHT, stroke=LINE))
    b.append(rect_text(1170, 780, 350, 150, "Entities",
                       ["water hyacinth discs", "waste boxes and bottles", "rocks, buoys, logs"],
                       fill=LIGHT, stroke=LINE))

    # flows
    b.append(arrow(300, 780, 300, 712, stroke=BLUE, marker="arrow-blue"))
    b.append(label_arrow(312, 752, "sensor streams", size=15, fill=BLUE))
    b.append(arrow(620, 712, 620, 550, stroke=BLUE, marker="arrow-blue"))
    b.append(label_arrow(632, 650, "ROS topics", size=15, fill=BLUE))
    b.append(arrow(650, 450, 650, 400, stroke=GREEN, marker="arrow-teal"))
    b.append(label_arrow(662, 432, "/detections", size=15, fill=TEAL))
    b.append(arrow(510, 290, 540, 290, stroke=INK))
    b.append(arrow(970, 290, 1000, 290, stroke=INK))
    b.append(arrow(1125, 370, 1125, 630, stroke=AMBER, marker="arrow"))
    b.append(label_arrow(1118, 590, "joint + remove", size=15, fill=AMBER, anchor="end"))
    b.append(arrow(800, 370, 800, 630, stroke=BLUE, marker="arrow-blue"))
    b.append(label_arrow(812, 585, "/cmd_vel", size=15, fill=BLUE))
    b.append(elbow([(310, 215), (310, 140)], stroke=TEAL, marker="arrow-teal"))
    b.append(label_arrow(322, 185, "/mission_status", size=15, fill=TEAL))
    b.append(elbow([(1260, 215), (1260, 175), (970, 175), (970, 140)],
                   stroke=AMBER, marker="arrow"))
    b.append(label_arrow(1100, 168, "/collection_events", size=15, fill=AMBER))
    save("fig_architecture.svg", svg(1600, 1000, "".join(b)))


# --------------------------------------------------------------------------- 3.2
def dfd0():
    b = [
        rect_text(60, 300, 230, 130, "Operator", ["seed, difficulty", "start / stop, monitor"],
                  fill=BLUE_SOFT, stroke=BLUE),
        rect_text(1110, 300, 230, 130, "Gazebo world", ["sensors, entity poses", "physics + services"],
                  fill=GREEN_SOFT, stroke=GREEN),
        rect(480, 280, 440, 220, fill=PAPER, stroke=INK, rx=110, sw=2),
        text(700, 370, "0", size=44, weight="bold", anchor="middle"),
        text(700, 415, "AquaClean system", size=26, weight="bold", anchor="middle"),
        text(700, 450, "perceive · plan · navigate · collect", size=18, fill=MUTED, anchor="middle"),
    ]
    b += [
        elbow([(290, 330), (390, 330), (390, 350), (480, 350)], stroke=BLUE, marker="arrow-blue"),
        label_arrow(300, 320, "mission request", size=16, fill=BLUE),
        elbow([(480, 450), (390, 450), (390, 410), (290, 410)], stroke=TEAL, marker="arrow-teal"),
        label_arrow(300, 438, "status, dashboard, reports", size=16, fill=TEAL),
        elbow([(1110, 350), (1020, 350), (1020, 330), (920, 330)], stroke=GREEN, marker="arrow-teal"),
        label_arrow(940, 320, "camera, lidar, odom, ground truth", size=16, fill=TEAL),
        elbow([(920, 450), (1020, 450), (1020, 410), (1110, 410)], stroke=AMBER, marker="arrow"),
        label_arrow(950, 438, "cmd_vel, spawn / remove", size=16, fill=AMBER),
    ]
    save("fig_dfd0.svg", svg(1400, 700, "".join(b)))


# --------------------------------------------------------------------------- 3.3
def dfd1():
    canvas_w, canvas_h = 1400, 700
    b = [
        rect_text(40, 40, 200, 80, "Operator", ["seed, difficulty", "start / stop"],
                  fill=BLUE_SOFT, stroke=BLUE),
        rect_text(280, 40, 260, 90, "P1  Scenario generator",
                  ["seeded placement", "overlap + flood-fill"], fill=BLUE_SOFT, stroke=BLUE),
        rect_text(1160, 40, 200, 80, "Gazebo world", ["sensors, poses", "physics"],
                  fill=GREEN_SOFT, stroke=GREEN),
        rect_text(880, 40, 260, 90, "P2  Perception",
                  ["OpenCV / YOLOv8n", "range + bearing"], fill=GREEN_SOFT, stroke=GREEN),
        rect(280, 180, 260, 80, fill=LIGHT, stroke=LINE, rx=4),
        text(410, 210, "D1  scenario + ground truth", size=18, anchor="middle", weight="bold"),
        text(410, 238, "scenario_<seed>.yaml", size=16, fill=MUTED, anchor="middle"),
        rect_text(620, 180, 320, 100, "P3  Mission planner",
                  ["target scoring + 2-opt", "FSM and recovery"], fill=BLUE_SOFT, stroke=BLUE),
        rect(1000, 180, 240, 80, fill=LIGHT, stroke=LINE, rx=4),
        text(1120, 210, "D2  map + costmaps", size=18, anchor="middle", weight="bold"),
        text(1120, 238, "weed + obstacle layers", size=16, fill=MUTED, anchor="middle"),
        rect_text(560, 330, 300, 100, "P5  Collection controller",
                  ["intake, success model", "bin and battery"], fill=AMBER_SOFT, stroke=AMBER),
        rect_text(880, 330, 280, 100, "P4  Navigation",
                  ["Nav2 Smac + MPPI", "costmaps and BT"], fill=BLUE_SOFT, stroke=BLUE),
        rect_text(560, 480, 300, 100, "P6  Monitoring & evaluation",
                  ["dashboard, metrics", "CSV and report"], fill=TEAL_SOFT, stroke=TEAL),
        rect(980, 480, 240, 80, fill=LIGHT, stroke=LINE, rx=4),
        text(1100, 510, "D3  metrics + logs", size=18, anchor="middle", weight="bold"),
        text(1100, 538, "CSV, JSONL, plots", size=16, fill=MUTED, anchor="middle"),
    ]

    # operator -> scenario generator
    b += [arrow(240, 80, 280, 80, stroke=BLUE, marker="arrow-blue"),
          label_arrow(250, 34, "configure", size=14, fill=BLUE)]
    # scenario generator -> gazebo (spawn), routed above the top row
    b += [elbow([(350, 40), (350, 26), (1200, 26), (1200, 40)], stroke=AMBER, marker="arrow"),
          label_arrow(700, 20, "spawn entities", size=14, fill=AMBER, anchor="middle")]
    # gazebo -> perception
    b += [arrow(1160, 80, 1140, 80, stroke=GREEN, marker="arrow-teal")]
    # scenario -> store -> planner
    b += [arrow(380, 130, 380, 180, stroke=BLUE, marker="arrow-blue"),
          label_arrow(390, 162, "scenario YAML", size=14, fill=BLUE)]
    b += [arrow(540, 220, 620, 220, stroke=INK),
          label_arrow(580, 170, "ground truth", size=14, anchor="middle")]
    # perception -> planner
    b += [elbow([(1010, 130), (1010, 150), (850, 150), (850, 180)],
                stroke=GREEN, marker="arrow-teal"),
          label_arrow(858, 145, "/detections", size=14, fill=TEAL)]
    # planner -> navigation
    b += [elbow([(850, 280), (850, 300), (1000, 300), (1000, 330)],
                stroke=BLUE, marker="arrow-blue"),
          label_arrow(858, 295, "NavigateToPose", size=14, fill=BLUE)]
    # planner -> costmap store -> navigation
    b += [arrow(940, 220, 1000, 220, stroke=INK),
          label_arrow(970, 170, "weed layer", size=14, anchor="middle")]
    b += [elbow([(1120, 260), (1120, 300), (1080, 300), (1080, 330)],
                stroke=INK, marker="arrow"),
          label_arrow(1130, 286, "costmap", size=14)]
    # planner -> collection
    b += [arrow(700, 280, 700, 330, stroke=AMBER, marker="arrow"),
          label_arrow(710, 312, "target pose", size=14, fill=AMBER)]
    # collection -> monitoring
    b += [arrow(700, 430, 700, 480, stroke=AMBER, marker="arrow"),
          label_arrow(710, 462, "collection events", size=14, fill=AMBER)]
    # planner -> monitoring (status), routed left of the collection column
    b += [elbow([(620, 260), (555, 260), (555, 530), (560, 530)],
                stroke=BLUE, marker="arrow-blue"),
          label_arrow(548, 400, "mission status", size=14, fill=BLUE, anchor="end")]
    # collection -> gazebo (services), routed below and around the right side
    b += [elbow([(610, 430), (610, 660), (1320, 660), (1320, 120)],
                stroke=AMBER, marker="arrow"),
          label_arrow(1310, 420, "joint + remove", size=14, fill=AMBER, anchor="end")]
    # monitoring -> metrics store
    b += [arrow(860, 520, 980, 520, stroke=TEAL, marker="arrow-teal"),
          label_arrow(920, 512, "metrics", size=14, fill=TEAL, anchor="middle")]
    # monitoring -> operator (reports), routed down and around the left side
    b += [elbow([(610, 580), (610, 640), (140, 640), (140, 120)],
                stroke=TEAL, marker="arrow-teal"),
          label_arrow(300, 632, "reports / dashboard", size=14, fill=TEAL)]
    # navigation -> gazebo (cmd_vel / odom)
    b += [elbow([(1160, 380), (1260, 380), (1260, 120)],
                stroke=BLUE, marker="arrow-blue"),
          label_arrow(1250, 300, "cmd_vel / odom", size=14, fill=BLUE, anchor="end")]

    save("fig_dfd1.svg", svg(canvas_w, canvas_h, "".join(b)))


# --------------------------------------------------------------------------- 3.4
def actor(x, y, name):
    b = [
        circle(x, y - 38, 12, fill=PAPER, stroke=INK, sw=2),
        line(x, y - 26, x, y + 14, stroke=INK, sw=2),
        line(x - 20, y - 10, x + 20, y - 10, stroke=INK, sw=2),
        line(x, y + 14, x - 16, y + 48, stroke=INK, sw=2),
        line(x, y + 14, x + 16, y + 48, stroke=INK, sw=2),
        text(x, y + 78, name, size=20, anchor="middle", weight="bold"),
    ]
    return "".join(b)


def usecase():
    b = [rect(380, 60, 840, 880, fill="#fbfcfd", stroke=INK, rx=18, sw=1.6, dash="8 6"),
         text(800, 100, "AquaClean mission system", size=22, anchor="middle", weight="bold", fill=MUTED)]
    b.append(actor(150, 380, "Operator"))
    b.append(actor(1450, 380, "Gazebo"))
    left = [
        (580, 190, "Configure scenario"),
        (580, 300, "Start / stop mission"),
        (580, 410, "Monitor status"),
        (580, 520, "Review evaluation"),
    ]
    right = [
        (1020, 190, "Generate scenario"),
        (1020, 300, "Detect weeds / waste"),
        (1020, 410, "Plan route"),
        (1020, 520, "Navigate to target"),
        (1020, 630, "Collect target"),
        (1020, 740, "Recover from fault"),
        (800, 830, "Return to dock"),
    ]
    for cx, cy, label in left + right:
        rx = 155 if len(label) < 20 else 185
        b.append(ellipse(cx, cy, rx, 42, fill=PAPER, stroke=BLUE, sw=1.4))
        b.append(text(cx, cy + 7, label, size=18, anchor="middle"))
    # operator associations
    for cy in (190, 300, 410, 520):
        b.append(line(172, 380, 425, cy, stroke=GREY, sw=1.4))
    # gazebo associations
    b.append(line(1428, 380, 1150, 190, stroke=GREY, sw=1.4))
    b.append(line(1428, 380, 1175, 300, stroke=GREY, sw=1.4))
    b.append(line(1428, 380, 1175, 520, stroke=GREY, sw=1.4))
    b.append(line(1428, 380, 1175, 630, stroke=GREY, sw=1.4))
    # internal relations
    b.append(arrow(1020, 232, 1020, 258, stroke=INK, sw=1.3))
    b.append(arrow(1020, 342, 1020, 368, stroke=INK, sw=1.3))
    b.append(arrow(1020, 452, 1020, 478, stroke=INK, sw=1.3))
    b.append(arrow(1020, 562, 1020, 588, stroke=INK, sw=1.3))
    b.append(arrow(835, 630, 720, 815, stroke=INK, sw=1.3))
    b.append(line(1020, 698, 1020, 672, stroke=GREY, sw=1.3, dash="6 5", marker="arrow"))
    b.append(label_arrow(1032, 690, "«extend»", size=13, fill=MUTED))
    save("fig_usecase.svg", svg(1600, 980, "".join(b)))


# --------------------------------------------------------------------------- 3.5
def class_box(x, y, w, name, attrs, methods, fill=PAPER, stroke=LINE):
    head = 38
    b = [rect(x, y, w, 44 + len(attrs) * 22 + len(methods) * 22, fill=fill, stroke=stroke, rx=6),
         line(x, y + head, x + w, y + head, stroke=stroke, sw=1.2),
         text(x + 12, y + 26, name, size=18, weight="bold")]
    yy = y + 60
    for a in attrs:
        b.append(text(x + 12, yy, a, size=14, fill=MUTED))
        yy += 22
    b.append(line(x, yy - 14, x + w, yy - 14, stroke=stroke, sw=0.8, dash="3 3"))
    yy += 4
    for m in methods:
        b.append(text(x + 12, yy, m, size=14, fill=INK))
        yy += 22
    return "".join(b)


def klass():
    b = [
        class_box(40, 50, 300, "MissionManager",
                  ["- state: MissionState", "- queue: list[Target]", "- failures: dict"],
                  ["+ tick()", "+ select_target()", "+ publish_status()"],
                  fill=BLUE_SOFT, stroke=BLUE),
        class_box(370, 50, 250, "MissionState",
                  ["INIT, SCAN, SELECT", "NAVIGATE, COLLECT", "RECOVERY, DONE"],
                  ["+ next()"], fill=AMBER_SOFT, stroke=AMBER),
        class_box(650, 50, 270, "TargetSelector",
                  ["- w_size, w_distance", "- w_type, w_failure"],
                  ["+ score(target)", "+ order_2opt(tour)"], fill=BLUE_SOFT, stroke=BLUE),
        class_box(950, 50, 260, "Nav2Client",
                  ["- action: NavigateToPose"],
                  ["+ go(pose)", "+ cancel()"], fill=BLUE_SOFT, stroke=BLUE),
        class_box(1240, 50, 320, "DashboardServer",
                  ["- app: FastAPI", "- clients: set"],
                  ["+ status_route()", "+ websocket()"], fill=TEAL_SOFT, stroke=TEAL),
        class_box(40, 300, 300, "ScenarioGenerator",
                  ["- seed: int", "- difficulty: str", "- entities: list"],
                  ["+ generate()", "+ validate_path()", "+ save_yaml()"],
                  fill=PAPER, stroke=LINE),
        class_box(370, 300, 250, "Detection",
                  ["+ cls: str", "+ bbox: float[4]", "+ range, bearing", "+ confidence: float"],
                  ["+ to_msg()"], fill=GREEN_SOFT, stroke=GREEN),
        class_box(650, 300, 270, "DetectionFusion",
                  ["- lidar: LaserScan"],
                  ["+ fuse(bbox, scan)", "+ publish()"], fill=GREEN_SOFT, stroke=GREEN),
        class_box(950, 300, 260, "CollectionController",
                  ["- bin_fill: int", "- battery: float"],
                  ["+ attempt(target)", "+ unload()"], fill=AMBER_SOFT, stroke=AMBER),
        class_box(1240, 300, 320, "Evaluator",
                  ["- seeds: list[int]", "- difficulties: list[str]"],
                  ["+ run_batch()", "+ metrics()", "+ write_csv()"], fill=TEAL_SOFT, stroke=TEAL),
        class_box(370, 560, 420, "Detector", ["<<interface>>"], ["+ detect(frame)"],
                  fill=LIGHT, stroke=GREY),
        class_box(300, 760, 280, "OpenCVDetector",
                  ["- hsv_low, hsv_high"], ["+ detect(frame)"], fill=GREEN_SOFT, stroke=GREEN),
        class_box(620, 760, 250, "YoloDetector",
                  ["- session: ort", "- conf: float"], ["+ detect(frame)"], fill=GREEN_SOFT, stroke=GREEN),
        class_box(920, 560, 260, "MissionStatus",
                  ["+ state, target", "+ battery, bin", "+ queue_len"],
                  ["+ to_msg()"], fill=PAPER, stroke=LINE),
        class_box(1230, 560, 300, "CollectionEvent",
                  ["+ target_id, cls", "+ success: bool", "+ reason: str"],
                  ["+ to_msg()"], fill=PAPER, stroke=LINE),
    ]
    links = [
        arrow(340, 130, 370, 130, stroke=INK, sw=1.4),
        elbow([(250, 226), (250, 250), (785, 250), (785, 182)], stroke=INK, sw=1.4),
        elbow([(250, 226), (250, 270), (1080, 270), (1080, 160)], stroke=INK, sw=1.4),
        elbow([(250, 226), (250, 290), (1400, 290), (1400, 182)], stroke=INK, sw=1.4),
        arrow(1150, 290, 1150, 300, stroke=INK, sw=1.4),
        arrow(190, 300, 190, 226, stroke=INK, sw=1.4),
        arrow(650, 390, 620, 390, stroke=INK, sw=1.4),
        arrow(440, 760, 440, 648, stroke=INK, sw=1.4),
        arrow(745, 760, 745, 648, stroke=INK, sw=1.4),
        elbow([(1370, 454), (1370, 520), (1050, 520), (1050, 560)],
              stroke=TEAL, sw=1.4, marker="arrow-teal", dash="6 5"),
        arrow(1450, 454, 1450, 560, stroke=TEAL, sw=1.4, marker="arrow-teal", dash="6 5"),
        elbow([(1080, 454), (1080, 540), (1300, 540), (1300, 560)],
              stroke=TEAL, sw=1.4, marker="arrow-teal", dash="6 5"),
    ]
    b += links
    save("fig_class.svg", svg(1600, 940, "".join(b)))


# --------------------------------------------------------------------------- 3.6
def sequence():
    lifelines = [
        (110, "Operator", BLUE),
        (320, "MissionManager", BLUE),
        (540, "ScenarioGenerator", AMBER),
        (760, "Perception", GREEN),
        (980, "Nav2", BLUE),
        (1200, "Gazebo", TEAL),
        (1430, "Dashboard", TEAL),
    ]
    b = []
    for x, name, color in lifelines:
        b.append(rect(x - 78, 40, 156, 56, fill=PAPER, stroke=color, rx=8, sw=1.6))
        b.append(text(x, 76, name, size=17, anchor="middle", weight="bold"))
        b.append(line(x, 96, x, 820, stroke=LINE, sw=1.4, dash="7 6"))
    msgs = [
        (150, 110, 320, "start(seed, difficulty)", BLUE),
        (190, 320, 540, "generate()", BLUE),
        (230, 540, 1200, "spawn entities", AMBER),
        (270, 540, 320, "ground truth", AMBER),
        (310, 320, 980, "NavigateToPose(target)", BLUE),
        (350, 980, 1200, "/cmd_vel", BLUE),
        (390, 1200, 760, "camera + /scan", TEAL),
        (430, 760, 320, "/detections", GREEN),
        (470, 980, 320, "goal reached", BLUE),
        (510, 320, 1200, "intake + remove", AMBER),
        (550, 1200, 320, "collection event", TEAL),
        (590, 320, 1430, "mission status", TEAL),
        (630, 320, 980, "next target", BLUE),
        (670, 1200, 320, "bin / battery update", TEAL),
        (710, 320, 1430, "summary + metrics", TEAL),
    ]
    for y, x1, x2, label, color in msgs:
        b.append(arrow(x1, y, x2, y, stroke=color, sw=1.8,
                       marker="arrow-blue" if color == BLUE else ("arrow-teal" if color == TEAL else "arrow")))
        b.append(line(x1, y, x1, y + 34, stroke=color, sw=4, dash=None))
        b.append(line(x2, y, x2, y + 34, stroke=color, sw=4))
        mid = (x1 + x2) / 2
        b.append(label_arrow(mid, y - 9, label, size=15, fill=color, anchor="middle"))
    b.append(rect(110, 820, 1500, 40, fill=LIGHT, stroke=LINE, rx=8))
    b.append(text(860, 846, "one collection cycle; the loop repeats until the bin is full, the battery is low, or no targets remain",
                  size=15, fill=MUTED, anchor="middle"))
    save("fig_sequence.svg", svg(1600, 900, "".join(b)))


# --------------------------------------------------------------------------- 3.7
def activity():
    b = [
        circle(530, 50, 18, fill=INK, stroke=INK),
        text(530, 56, "start", size=13, fill=PAPER, anchor="middle"),
        rect_text(350, 90, 360, 64, "Generate scenario", [], fill=BLUE_SOFT, stroke=BLUE, title_size=19),
        arrow(530, 68, 530, 90, stroke=INK),
        rect_text(350, 190, 360, 64, "Perceive environment", [], fill=GREEN_SOFT, stroke=GREEN, title_size=19),
        arrow(530, 154, 530, 190, stroke=INK),
        diamond(530, 310, 300, 80),
        text(530, 316, "targets visible?", size=17, anchor="middle"),
        arrow(530, 254, 530, 270, stroke=INK),

        rect_text(820, 278, 280, 64, "Coverage fallback", [], fill=BLUE_SOFT, stroke=BLUE, title_size=17),
        arrow(680, 310, 820, 310, stroke=INK),
        label_arrow(752, 302, "no", size=15, fill=MUTED, anchor="middle"),
        elbow([(1100, 310), (1340, 310), (1340, 1180), (950, 1180), (950, 1208)],
              stroke=INK, marker="arrow"),
        label_arrow(1332, 700, "coverage done", size=14, fill=MUTED, anchor="end"),

        rect_text(350, 380, 360, 64, "Score and order targets", ["greedy + 2-opt"],
                  fill=BLUE_SOFT, stroke=BLUE, title_size=18),
        label_arrow(540, 368, "yes", size=15, fill=MUTED),
        arrow(530, 350, 530, 380, stroke=INK),
        rect_text(350, 480, 360, 64, "Select next target", [], fill=BLUE_SOFT, stroke=BLUE, title_size=19),
        arrow(530, 444, 530, 480, stroke=INK),
        rect_text(350, 580, 360, 64, "Navigate with Nav2", [], fill=BLUE_SOFT, stroke=BLUE, title_size=19),
        arrow(530, 544, 530, 580, stroke=INK),
        diamond(530, 700, 320, 80),
        text(530, 706, "path blocked?", size=17, anchor="middle"),
        arrow(530, 644, 530, 660, stroke=INK),

        rect_text(820, 668, 280, 64, "Replan / mark blocked", [], fill=RED_SOFT, stroke=RED, title_size=15),
        arrow(690, 700, 820, 700, stroke=INK),
        label_arrow(756, 692, "yes", size=15, fill=MUTED, anchor="middle"),
        elbow([(1100, 700), (1240, 700), (1240, 512), (710, 512)],
              stroke=INK, marker="arrow"),
        label_arrow(1248, 600, "retry", size=14, fill=MUTED),

        diamond(530, 820, 330, 84),
        text(530, 826, "in intake range?", size=17, anchor="middle"),
        arrow(530, 740, 530, 778, stroke=INK),
        rect_text(820, 788, 280, 64, "Approach and align", [], fill=BLUE_SOFT, stroke=BLUE, title_size=17),
        arrow(695, 820, 820, 820, stroke=INK),
        label_arrow(760, 812, "no", size=15, fill=MUTED, anchor="middle"),
        elbow([(1100, 820), (1180, 820), (1180, 620), (710, 620)],
              stroke=INK, marker="arrow"),

        rect_text(350, 900, 360, 64, "Activate intake, attempt collection", [],
                  fill=AMBER_SOFT, stroke=AMBER, title_size=16),
        label_arrow(540, 878, "yes", size=15, fill=MUTED),
        arrow(530, 862, 530, 900, stroke=INK),
        diamond(530, 1020, 320, 84),
        text(530, 1026, "collection success?", size=17, anchor="middle"),
        arrow(530, 964, 530, 978, stroke=INK),
        rect_text(820, 988, 280, 64, "Retry with new angle", [], fill=RED_SOFT, stroke=RED, title_size=16),
        arrow(690, 1020, 820, 1020, stroke=INK),
        label_arrow(756, 1012, "no", size=15, fill=MUTED, anchor="middle"),
        elbow([(1100, 1020), (1300, 1020), (1300, 636), (710, 636)],
              stroke=INK, marker="arrow"),

        rect_text(350, 1120, 360, 64, "Update bin and battery", [], fill=TEAL_SOFT, stroke=TEAL, title_size=19),
        label_arrow(540, 1082, "yes", size=15, fill=MUTED),
        arrow(530, 1062, 530, 1120, stroke=INK),
        diamond(530, 1240, 380, 88),
        text(530, 1246, "bin full or battery low?", size=17, anchor="middle"),
        arrow(530, 1184, 530, 1196, stroke=INK),
        rect_text(820, 1208, 280, 64, "Return, unload or charge", [], fill=AMBER_SOFT, stroke=AMBER, title_size=16),
        arrow(720, 1240, 820, 1240, stroke=INK),
        label_arrow(778, 1232, "yes", size=15, fill=MUTED, anchor="middle"),
        elbow([(960, 1272), (960, 1440), (530, 1440)], stroke=INK, marker="arrow"),

        diamond(530, 1380, 300, 80),
        text(530, 1386, "more targets?", size=17, anchor="middle"),
        label_arrow(540, 1300, "no", size=15, fill=MUTED),
        arrow(530, 1284, 530, 1340, stroke=INK),
        elbow([(380, 1380), (250, 1380), (250, 512), (350, 512)],
              stroke=INK, marker="arrow"),
        label_arrow(258, 900, "yes", size=15, fill=MUTED),
        elbow([(530, 1420), (530, 1440)], stroke=INK, marker="arrow"),
        circle(530, 1440, 18, fill=INK, stroke=INK),
        text(530, 1446, "end", size=13, fill=PAPER, anchor="middle"),
    ]
    save("fig_activity.svg", svg(1400, 1480, "".join(b)))


# --------------------------------------------------------------------------- 3.8
def deployment():
    b = [
        rect(40, 40, 1100, 840, fill="#fbfcfd", stroke=INK, rx=16, sw=1.6),
        text(590, 78, "«device»  Developer laptop / target host", size=22, anchor="middle", weight="bold"),
        rect(70, 110, 1040, 740, fill=PAPER, stroke=BLUE, rx=12, sw=1.4, dash="8 6"),
        text(590, 145, "«execution environment»  Ubuntu 24.04 — WSL2, native, or Podman container",
             size=15, anchor="middle", fill=BLUE),
        rect_text(110, 180, 300, 150, "Gazebo Harmonic", ["world, physics, sensors", "entities + services"],
                  fill=TEAL_SOFT, stroke=TEAL),
        rect_text(460, 180, 260, 150, "ros_gz bridge", ["topics + services", "clock and TF"],
                  fill=GREEN_SOFT, stroke=GREEN),
        rect_text(770, 180, 280, 150, "Perception", ["OpenCV / YOLOv8n", "/detections"],
                  fill=GREEN_SOFT, stroke=GREEN),
        rect_text(110, 410, 300, 150, "Nav2 stack", ["Smac + MPPI", "costmaps + BT"],
                  fill=BLUE_SOFT, stroke=BLUE),
        rect_text(460, 410, 260, 150, "Mission manager", ["FSM + target selection", "action clients"],
                  fill=BLUE_SOFT, stroke=BLUE),
        rect_text(770, 410, 280, 150, "Collection controller", ["intake + bin + battery", "collection events"],
                  fill=AMBER_SOFT, stroke=AMBER),
        rect_text(110, 640, 300, 140, "Dashboard server", ["FastAPI, WebSocket", "/status, /events"],
                  fill=TEAL_SOFT, stroke=TEAL),
        rect_text(460, 640, 260, 140, "Evaluator", ["batch runner", "metrics CSV"],
                  fill=TEAL_SOFT, stroke=TEAL),
        rect_text(770, 640, 280, 140, "Logs and maps", ["scenario YAML", "JSONL + csv"],
                  fill=LIGHT, stroke=LINE),
        # external clients
        rect_text(1200, 120, 340, 140, "Gazebo GUI", ["gz sim client", "X11 / Wayland"],
                  fill=LIGHT, stroke=LINE),
        rect_text(1200, 320, 340, 140, "RViz2", ["map, costmaps, path", "TF and LaserScan"],
                  fill=LIGHT, stroke=LINE),
        rect_text(1200, 520, 340, 140, "Browser", ["dashboard UI", "HTTP + WebSocket"],
                  fill=LIGHT, stroke=LINE),
        text(1370, 700, "«client devices»", size=16, fill=MUTED, anchor="middle", italic=True),
    ]
    b += [
        line(410, 255, 460, 255, stroke=TEAL, sw=2, marker="arrow-teal"),
        line(720, 255, 770, 255, stroke=GREEN, sw=2, marker="arrow-teal"),
        elbow([(910, 330), (910, 370), (590, 370), (590, 410)], stroke=GREEN, sw=2,
              marker="arrow-teal"),
        label_arrow(700, 362, "/detections", size=14, fill=MUTED),
        line(410, 485, 460, 485, stroke=BLUE, sw=2, marker="arrow-blue"),
        line(720, 485, 770, 485, stroke=AMBER, sw=2, marker="arrow"),
        elbow([(630, 640), (630, 560)], stroke=BLUE, sw=2, marker="arrow-blue"),
        line(355, 710, 460, 710, stroke=TEAL, sw=2, marker="arrow-teal"),
        line(1110, 250, 1200, 200, stroke=GREY, sw=1.6, dash="5 4"),
        line(1110, 485, 1200, 390, stroke=GREY, sw=1.6, dash="5 4"),
        line(1110, 710, 1200, 590, stroke=GREY, sw=1.6, dash="5 4"),
        label_arrow(1120, 690, "HTTP / WS", size=14, fill=MUTED),
        label_arrow(1120, 460, "DDS", size=14, fill=MUTED),
        label_arrow(1120, 235, "gz-transport", size=14, fill=MUTED),
    ]
    save("fig_deployment.svg", svg(1600, 920, "".join(b)))


if __name__ == "__main__":
    architecture()
    dfd0()
    dfd1()
    usecase()
    klass()
    sequence()
    activity()
    deployment()
    print("diagrams written to", os.path.abspath(OUT))
