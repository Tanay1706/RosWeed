"""Generate the illustrative UI mock-ups used in the implementation chapter."""

from __future__ import annotations

import os

from svg import (AMBER, AMBER_SOFT, BLUE, BLUE_SOFT, GREEN, GREEN_SOFT, GREY, INK,
                 LIGHT, LINE, MUTED, PAPER, RED, RED_SOFT, TEAL, TEAL_SOFT,
                 circle, ellipse, line, multiline, rect, rect_text, svg, text)

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)


def save(name: str, content: str):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(content)


def window(title, w=1600, h=1000):
    b = [rect(0, 0, w, h, fill="#eceff2", stroke="#c7cdd4", rx=0, sw=0),
         rect(0, 0, w, 42, fill="#33383f", stroke="#33383f", rx=0, sw=0),
         text(22, 27, title, size=17, fill="#f2f4f6", weight="bold"),
         circle(w - 70, 21, 7, fill="#c9cfd6", stroke="#c9cfd6"),
         circle(w - 45, 21, 7, fill="#c9cfd6", stroke="#c9cfd6"),
         circle(w - 20, 21, 7, fill="#c9cfd6", stroke="#c9cfd6")]
    return "".join(b), b


def menubar(y=42, w=1600):
    b = [rect(0, y, w, 32, fill="#f7f8fa", stroke=LIGHT, rx=0, sw=0)]
    labels = ["File", "Edit", "View", "Insert", "Window", "Help"]
    x = 22
    for lab in labels:
        b.append(text(x, y + 21, lab, size=14, fill=INK))
        x += 58
    return "".join(b)


def toolbar(y=74, w=1600):
    b = [rect(0, y, w, 40, fill="#fbfcfd", stroke=LIGHT, rx=0, sw=0)]
    for i in range(9):
        x = 18 + i * 44
        b.append(rect(x, y + 8, 26, 24, fill="#eef1f4", stroke="#cfd5db", rx=4))
    return "".join(b)


def boat(cx, cy, scale=1.0, rot=-18):
    g = [f'<g transform="translate({cx} {cy}) rotate({rot}) scale({scale})">']
    # wake
    g.append('<path d="M -95 4 C -70 -2, -60 8, -30 4" fill="none" stroke="#ffffff" stroke-width="3" opacity="0.7"/>')
    g.append('<path d="M -95 -10 C -70 -16, -60 -6, -30 -10" fill="none" stroke="#ffffff" stroke-width="3" opacity="0.5"/>')
    # hulls
    g.append(rect(-62, -36, 124, 24, fill="#fbfcfd", stroke="#aeb8c2", rx=12, sw=2))
    g.append(rect(-62, 12, 124, 24, fill="#fbfcfd", stroke="#aeb8c2", rx=12, sw=2))
    # deck
    g.append(rect(-46, -14, 92, 28, fill="#e9edf1", stroke="#b7c0c9", rx=6, sw=1.6))
    # bin
    g.append(rect(-48, -10, 24, 20, fill="#c3ccd4", stroke="#9aa5af", rx=3, sw=1.2))
    # intake
    g.append(rect(36, -11, 22, 22, fill="#cbd4dc", stroke="#9aa5af", rx=3, sw=1.2))
    g.append(line(56, -6, 64, 0, stroke="#8f9aa4", sw=2))
    g.append(line(56, 6, 64, 0, stroke="#8f9aa4", sw=2))
    # mast and camera
    g.append(circle(-6, 0, 6, fill="#8d98a2", stroke="#6f7a84", sw=1.2))
    g.append(rect(-2, -16, 8, 8, fill="#6f7a84", stroke="#6f7a84", rx=1))
    # heading marker
    g.append('<path d="M 34 0 L 24 -7 L 24 7 Z" fill="#2f6fed"/>')
    g.append("</g>")
    return "".join(g)


def weed(cx, cy, r=26, scale=1.0):
    b = [f'<g transform="translate({cx} {cy}) scale({scale})">']
    b.append(circle(0, 0, r, fill="#5fa45f", stroke="#3f7f3f", sw=1.5))
    b.append(circle(0, 0, r * 0.72, fill="#6fb56a", stroke="#4c8d4c", sw=1))
    b.append(circle(0, 0, r * 0.42, fill="#8ac47e", stroke="#5c9b58", sw=1))
    for ang in range(0, 360, 60):
        b.append(f'<circle cx="{r*0.55:.1f}" cy="0" r="{r*0.22:.1f}" fill="#7fbd76" stroke="#4c8d4c" stroke-width="0.8" transform="rotate({ang})"/>')
    b.append("</g>")
    return "".join(b)


def gazebo():
    w, h = 1600, 1000
    body, b = window("Gazebo Harmonic — pond.sdf", w, h)
    body += menubar()
    body += toolbar()
    # left panels
    body += rect(0, 114, 306, 886, fill="#f6f8fa", stroke="#d6dbe0", rx=0)
    body += text(18, 142, "World", size=16, weight="bold")
    tree = [
        (0, "pond", True), (1, "sun", False), (1, "ground_plane", False),
        (1, "water", False), (1, "aqua_cleaner", True), (2, "base_link", False),
        (2, "lidar_link", False), (2, "camera_link", False), (2, "intake_joint", False),
        (1, "weed_1 .. weed_6", False), (1, "waste_1 .. waste_4", False),
        (1, "rock_1", False), (1, "buoy_1", False), (1, "dock", False),
    ]
    y = 172
    for depth, label, expanded in tree:
        x = 18 + depth * 18
        if expanded:
            body += text(x, y, "▾", size=12, fill=MUTED)
        else:
            body += text(x, y, "•", size=11, fill="#b3bcc5")
        body += text(x + 14, y, label, size=13, fill=INK)
        if label == "aqua_cleaner":
            body += rect(x - 4, y - 15, 274, 22, fill=BLUE_SOFT, stroke=BLUE_SOFT, rx=3)
            body += text(x + 14, y, label, size=13, fill=BLUE, weight="bold")
        y += 26
    body += line(0, 590, 306, 590, stroke="#d6dbe0")
    body += text(18, 618, "Component inspector", size=16, weight="bold")
    body += text(18, 648, "aqua_cleaner", size=14, fill=INK, weight="bold")
    rows = [("Pose", "x 0.00  y 0.00  z 0.05"), ("Linear vel", "0.42 m/s"),
            ("Angular vel", "-0.08 rad/s"), ("Mass", "6.4 kg")]
    yy = 678
    for key, val in rows:
        body += text(18, yy, key, size=13, fill=MUTED)
        body += text(120, yy, val, size=13, fill=INK)
        yy += 26
    body += rect(18, 790, 270, 54, fill=PAPER, stroke=LINE, rx=6)
    body += text(32, 814, "Simulation", size=13, weight="bold")
    body += text(32, 834, "Running · 125 Hz · RTF 0.94", size=12, fill=MUTED)
    # viewport
    vx, vy, vw, vh = 306, 114, 1294, 786
    body += rect(vx, vy, vw, vh, fill="#eef3f6", stroke="#cfd6dd", rx=0, sw=0)
    body += rect(vx, vy, vw, 90, fill="#e7eef2", stroke="#e7eef2", rx=0, sw=0)
    # water
    body += '<path d="M 306 260 L 1600 214 L 1600 900 L 306 900 Z" fill="#dbe8ee"/>'
    body += '<path d="M 306 300 L 1600 254" stroke="#cbdee7" stroke-width="2"/>'
    body += '<path d="M 306 360 L 1600 320" stroke="#d3e3eb" stroke-width="1"/>'
    body += '<path d="M 306 470 L 1600 440" stroke="#d3e3eb" stroke-width="1"/>'
    body += '<path d="M 306 640 L 1600 620" stroke="#d3e3eb" stroke-width="1"/>'
    # pond walls / dock
    body += '<path d="M 300 226 L 1600 180 L 1600 202 L 300 248 Z" fill="#b9c2ca"/>'
    body += '<path d="M 300 880 L 1600 880 L 1600 900 L 300 900 Z" fill="#b9c2ca"/>'
    body += rect(360, 700, 120, 54, fill="#c9d1d8", stroke="#9aa5af", rx=4)
    body += text(420, 732, "dock", size=13, fill=MUTED, anchor="middle")
    # weeds (clusters), positioned in the water
    weeds = [(520, 470, 38), (600, 520, 24), (900, 390, 30), (960, 450, 18),
             (1180, 610, 34), (1250, 580, 22), (760, 720, 26)]
    for x, y, r in weeds:
        body += weed(x, y, r)
    # waste
    body += rect(700, 430, 34, 26, fill="#aeb7bf", stroke="#7f8a94", rx=3)
    body += rect(742, 446, 20, 18, fill="#c2cbd2", stroke="#8a949e", rx=2)
    body += ellipse(1080, 520, 18, 9, fill="#b9c2ca", stroke="#7f8a94")
    body += rect(1062, 502, 36, 18, fill="#c9d1d8", stroke="#8a949e", rx=4)
    body += text(1090, 552, "bottle", size=12, fill="#6f7a84")
    # rocks and buoy
    body += '<path d="M 1010 700 L 1035 676 L 1064 688 L 1068 716 L 1038 728 Z" fill="#8a949e" stroke="#6f7a84"/>'
    body += '<path d="M 520 620 L 545 606 L 566 620 L 558 644 L 530 646 Z" fill="#9aa5af" stroke="#6f7a84"/>'
    body += circle(1340, 460, 16, fill="#e8a24a", stroke="#b9781f", sw=2)
    body += rect(1328, 452, 24, 6, fill="#f7f8fa", stroke="none", rx=1)
    # boat
    body += boat(760, 840, scale=1.15, rot=-12)
    # selected bounding box around boat
    body += rect(660, 772, 210, 120, fill="none", stroke=BLUE, rx=4, sw=1.4, dash="6 4")
    # overlay chips
    body += rect(326, 130, 380, 42, fill="#ffffff", stroke="#cfd6dd", rx=6, opacity=0.95)
    body += text(340, 156, "RTF 0.94   |   sim 00:03:42   |   125 Hz", size=14, fill=INK)
    body += rect(1320, 130, 254, 42, fill="#ffffff", stroke="#cfd6dd", rx=6, opacity=0.95)
    body += text(1340, 156, "Perspective · 30 × 30 m", size=14, fill=MUTED)
    # bottom status
    body += rect(0, 950, w, 50, fill="#f7f8fa", stroke="#d6dbe0", rx=0)
    body += text(20, 980, "Entities 14   ·   physics 8 ms   ·   render 21 ms   ·   RTF 0.94   ·   ogre2 / llvmpipe",
                 size=14, fill=MUTED)
    save("fig_gazebo.svg", svg(w, h, body))


def rviz():
    w, h = 1600, 1000
    body, b = window("RViz2 — aqua_navigation", w, h)
    body += menubar()
    body += toolbar()
    body += rect(0, 114, 330, 886, fill="#f6f8fa", stroke="#d6dbe0", rx=0)
    body += text(18, 142, "Displays", size=16, weight="bold")
    items = [
        ("Global Options", "Fixed Frame: map", True),
        ("Map", "/map · occupancy", True),
        ("Global Costmap", "weed + obstacle layer", True),
        ("Local Costmap", "3 m rolling window", True),
        ("LaserScan", "/scan", True),
        ("Path", "/plan", True),
        ("RobotModel", "aqua_cleaner", True),
        ("TF", "map → base_link", False),
        ("Detections", "/detections", True),
        ("Mission markers", "/mission_markers", True),
    ]
    y = 176
    for name, sub, on in items:
        body += rect(18, y - 15, 292, 38, fill=PAPER if not name == "Global Costmap" else BLUE_SOFT,
                     stroke=LINE if not name == "Global Costmap" else BLUE, rx=5, sw=1)
        body += rect(28, y - 7, 12, 12, fill=GREEN if on else PAPER, stroke=GREY, rx=2)
        body += text(50, y + 2, name, size=13, weight="bold" if name == "Global Costmap" else "normal")
        body += text(50, y + 18, sub, size=11, fill=MUTED)
        y += 48
    # map viewport
    vx, vy, vw, vh = 330, 114, 1270, 786
    body += rect(vx, vy, vw, vh, fill="#f3f4f6", stroke="#cfd6dd", rx=0, sw=0)
    # grid
    for gx in range(vx + 40, vx + vw, 52):
        body += line(gx, vy, gx, vy + vh, stroke="#e4e7ea", sw=1)
    for gy in range(vy + 40, vy + vh, 52):
        body += line(vx, gy, vx + vw, gy, stroke="#e4e7ea", sw=1)
    # pond boundary
    body += rect(vx + 90, vy + 70, vw - 190, vh - 160, fill="#fbfcfd", stroke="#9aa5af", rx=6, sw=2)
    body += text(vx + 108, vy + 98, "pond", size=14, fill=MUTED)
    # weed patches: costmap inflation rings
    patches = [(520, 330, 46), (720, 250, 32), (980, 410, 54), (1180, 300, 36),
               (700, 590, 38), (430, 560, 28), (1050, 650, 42)]
    for x, y, r in patches:
        body += circle(x, y, r + 24, fill="#fae6c8", stroke="none")
        body += circle(x, y, r + 12, fill="#f2cf9a", stroke="none")
        body += circle(x, y, r, fill="#7cbd6e", stroke="#4c8d4c", sw=1.5)
    # rocks / obstacles
    for x, y, s in [(860, 520, 20), (1250, 540, 24), (600, 700, 16)]:
        body += rect(x, y, s, s, fill="#4d565f", stroke="#33383f", rx=2)
    # planned path
    pts = [(400, 700), (480, 620), (520, 520), (610, 470), (700, 400), (760, 350),
           (860, 340), (960, 390), (1020, 470), (1000, 560), (900, 610), (800, 640),
           (700, 660), (600, 690)]
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    body += f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="5" stroke-linejoin="round"/>'
    for i, (x, y) in enumerate(pts[1:-1]):
        body += circle(x, y, 5, fill=PAPER, stroke=BLUE, sw=2)
    # boustrophedon coverage path in lower left
    cov = "M 380 470 L 380 380 L 560 380 L 560 470 L 380 470"
    body += f'<path d="{cov}" fill="none" stroke="#9dbcf5" stroke-width="2" stroke-dasharray="7 5"/>'
    # goals
    for x, y, label in [(980, 410, "weed_3"), (720, 250, "weed_2"), (1050, 650, "waste_4")]:
        body += circle(x, y, 12, fill="none", stroke=RED, sw=2.5)
        body += line(x - 18, y, x + 18, y, stroke=RED, sw=1.5)
        body += line(x, y - 18, x, y + 18, stroke=RED, sw=1.5)
        body += text(x + 18, y - 14, label, size=12, fill=RED)
    # robot
    body += rect(360, 676, 44, 26, fill="#f3b46a", stroke="#b9781f", rx=5, sw=1.5)
    body += '<path d="M 404 689 L 394 682 L 394 696 Z" fill="#b9781f"/>'
    body += text(366, 720, "aqua_cleaner", size=12, fill="#8a5a16")
    # dock
    body += rect(350, 730, 70, 36, fill="#c9d1d8", stroke="#8a949e", rx=4)
    body += text(385, 752, "dock", size=12, fill=MUTED, anchor="middle")
    # overlay
    body += rect(vx + 18, vy + 16, 300, 36, fill="#ffffff", stroke="#cfd6dd", rx=5)
    body += text(vx + 32, vy + 40, "TopDownOrtho · target: weed_3", size=13, fill=INK)
    body += rect(vx + vw - 190, vy + 16, 170, 36, fill="#ffffff", stroke="#cfd6dd", rx=5)
    body += text(vx + vw - 176, vy + 40, "North ↑   1 grid = 1 m", size=12, fill=MUTED)
    # bottom status
    body += rect(0, 950, w, 50, fill="#f7f8fa", stroke="#d6dbe0", rx=0)
    body += text(20, 980, "Fixed Frame: map   ·   10 Hz   ·   Nav2 active   ·   costmaps 4 / 4   ·   /detections 4",
                 size=14, fill=MUTED)
    save("fig_rviz.svg", svg(w, h, body))


def perception():
    w, h = 1600, 900
    body, b = window("AquaClean perception — /detections", w, h)
    body += menubar()
    body += toolbar()
    # image panel
    body += rect(30, 134, 1080, 680, fill="#cfdfe7", stroke="#b4c4ce", rx=4)
    # water surface
    body += rect(30, 134, 1080, 680, fill="#d9e7ee", stroke="none", rx=4)
    for i in range(8):
        body += line(30, 200 + i * 72, 1110, 180 + i * 72, stroke="#c9dde8", sw=1)
    # target objects
    body += weed(380, 300, 74)
    body += weed(650, 470, 54)
    body += weed(860, 300, 40)
    body += rect(520, 620, 84, 58, fill="#aeb7bf", stroke="#6f7a84", rx=4)
    body += rect(700, 250, 48, 72, fill="#c2cbd2", stroke="#7f8a94", rx=2)
    body += rect(880, 600, 70, 50, fill="#8a949e", stroke="#5c666f", rx=3)
    # bounding boxes
    boxes = [(292, 220, 180, 160, "weed", 0.94, "2.4 m", GREEN),
             (560, 400, 180, 140, "weed", 0.91, "3.6 m", GREEN),
             (824, 260, 74, 80, "weed", 0.87, "5.1 m", GREEN),
             (512, 612, 100, 74, "waste", 0.88, "4.2 m", BLUE),
             (690, 240, 68, 92, "waste", 0.83, "6.0 m", BLUE),
             (872, 590, 86, 70, "obstacle", 0.80, "4.8 m", RED)]
    for x, y, ww, hh, cls, conf, rng, col in boxes:
        body += rect(x, y, ww, hh, fill="none", stroke=col, rx=2, sw=3)
        lab = f"{cls} {conf:.2f} · {rng}"
        body += rect(x, y - 26, 8 + len(lab) * 9, 24, fill=col, stroke=col, rx=2)
        body += text(x + 6, y - 9, lab, size=14, fill=PAPER, weight="bold")
    # crosshair
    body += line(570, 470, 610, 470, stroke=PAPER, sw=1.5)
    body += line(590, 450, 590, 490, stroke=PAPER, sw=1.5)
    # right panel
    body += rect(1130, 134, 440, 680, fill="#f7f8fa", stroke="#d6dbe0", rx=6)
    body += text(1152, 168, "Detections", size=18, weight="bold")
    body += rect(1152, 184, 110, 30, fill=BLUE, stroke=BLUE, rx=15)
    body += text(1207, 204, "YOLOv8n", size=13, fill=PAPER, anchor="middle", weight="bold")
    body += rect(1272, 184, 110, 30, fill=PAPER, stroke=LINE, rx=15)
    body += text(1327, 204, "OpenCV", size=13, fill=MUTED, anchor="middle")
    rows = [
        ("weed", "0.94", "2.4 m", "-6°", GREEN),
        ("weed", "0.91", "3.6 m", "12°", GREEN),
        ("weed", "0.87", "5.1 m", "28°", GREEN),
        ("waste", "0.88", "4.2 m", "-18°", BLUE),
        ("waste", "0.83", "6.0 m", "34°", BLUE),
        ("obstacle", "0.80", "4.8 m", "-31°", RED),
    ]
    y = 244
    for cls, conf, rng, bearing, col in rows:
        body += rect(1152, y, 396, 58, fill=PAPER, stroke=LINE, rx=5)
        body += rect(1152, y, 6, 58, fill=col, stroke=col, rx=3)
        body += text(1170, y + 24, cls, size=15, weight="bold")
        body += text(1170, y + 45, f"range {rng}   bearing {bearing}", size=12, fill=MUTED)
        body += text(1516, y + 34, conf, size=18, fill=col, anchor="end", weight="bold")
        y += 68
    body += text(1152, 680, "Latency 8.4 ms   ·   28 FPS", size=13, fill=MUTED)
    body += text(1152, 704, "Mode switch: parameter detect_mode", size=13, fill=MUTED)
    body += rect(1152, 730, 396, 64, fill=PAPER, stroke=LINE, rx=6)
    body += text(1168, 754, "Fusion", size=14, weight="bold")
    body += text(1168, 776, "range: 2D lidar window · bearing: pinhole model", size=11, fill=MUTED)
    # bottom bar
    body += rect(0, 830, w, 70, fill="#f7f8fa", stroke="#d6dbe0", rx=0)
    body += text(30, 858, "320 × 240 @ 10 Hz   ·   HSV fallback ready   ·   6 detections   ·   /detections published",
                 size=14, fill=MUTED)
    body += text(30, 880, "debug image: /detections/debug_image   ·   overlay: bbox + range + bearing",
                 size=13, fill=MUTED)
    save("fig_perception.svg", svg(w, h, body))


def dashboard():
    w, h = 1600, 1000
    body = rect(0, 0, w, h, fill="#f2f4f6", stroke="#dfe3e7", rx=0, sw=0)
    # browser chrome
    body += rect(0, 0, w, 46, fill="#e7eaee", stroke="#d6dbe0", rx=0)
    body += circle(24, 23, 7, fill="#c94f4f", stroke="#c94f4f")
    body += circle(46, 23, 7, fill="#e0a63a", stroke="#e0a63a")
    body += circle(68, 23, 7, fill="#5cae5c", stroke="#5cae5c")
    body += rect(120, 10, 760, 26, fill=PAPER, stroke="#cfd6dd", rx=13)
    body += text(138, 28, "http://localhost:8080", size=13, fill=MUTED)
    body += text(1480, 29, "AquaClean", size=14, fill=MUTED, weight="bold")
    # header
    body += text(40, 96, "AquaClean Mission Control", size=30, weight="bold")
    body += text(40, 124, "ROS 2 Jazzy · pond_1 · seed 7 · difficulty medium", size=14, fill=MUTED)
    body += rect(1320, 78, 110, 34, fill=GREEN_SOFT, stroke=GREEN, rx=17)
    body += text(1375, 100, "● connected", size=14, fill=GREEN, anchor="middle", weight="bold")
    body += rect(1444, 78, 116, 34, fill=PAPER, stroke=LINE, rx=17)
    body += text(1502, 100, "12:42:08", size=13, fill=MUTED, anchor="middle")
    # cards
    cards = [("STATE", "NAVIGATE", BLUE, "target weed_3"),
             ("BATTERY", "68 %", AMBER, "≈ 24 min remaining"),
             ("BIN", "7 / 12", TEAL, "58 % capacity"),
             ("PROGRESS", "64 %", GREEN, "16 of 25 targets"),
             ("RTF", "0.92", MUTED, "125 Hz physics")]
    x = 40
    for label, value, col, sub in cards:
        body += rect(x, 150, 288, 110, fill=PAPER, stroke=LINE, rx=8)
        body += text(x + 20, 178, label, size=12, fill=MUTED, weight="bold")
        body += text(x + 20, 218, value, size=30, fill=col, weight="bold")
        body += text(x + 20, 244, sub, size=12, fill=MUTED)
        x += 304
    # charts
    body += rect(40, 288, 740, 300, fill=PAPER, stroke=LINE, rx=8)
    body += text(62, 318, "Distance travelled and collection rate", size=16, weight="bold")
    body += text(62, 340, "last 30 minutes", size=12, fill=MUTED)
    # axes
    body += line(80, 540, 740, 540, stroke="#d6dbe0", sw=1.2)
    body += line(80, 360, 80, 540, stroke="#d6dbe0", sw=1.2)
    for yy in (400, 440, 480, 520):
        body += line(80, yy, 740, yy, stroke="#eef1f4", sw=1)
    dist = [(80, 520), (170, 480), (260, 470), (350, 420), (440, 430), (530, 390), (620, 380), (710, 400)]
    coll = [(80, 530), (170, 510), (260, 490), (350, 500), (440, 460), (530, 450), (620, 430), (710, 440)]
    body += '<path d="M ' + " L ".join(f"{a} {b}" for a, b in dist) + '" fill="none" stroke="' + BLUE + '" stroke-width="3"/>'
    body += '<path d="M ' + " L ".join(f"{a} {b}" for a, b in coll) + '" fill="none" stroke="' + GREEN + '" stroke-width="3" stroke-dasharray="8 5"/>'
    body += text(740, 566, "distance", size=12, fill=BLUE, anchor="end")
    body += text(740, 585, "collections", size=12, fill=GREEN, anchor="end")
    # mini map
    body += rect(810, 288, 750, 300, fill=PAPER, stroke=LINE, rx=8)
    body += text(832, 318, "Live map", size=16, weight="bold")
    body += rect(832, 336, 490, 224, fill="#f4f6f8", stroke="#d6dbe0", rx=4)
    for gx in range(842, 1320, 32):
        body += line(gx, 336, gx, 560, stroke="#e6e9ec", sw=1)
    for gy in range(346, 560, 32):
        body += line(832, gy, 1322, gy, stroke="#e6e9ec", sw=1)
    body += rect(862, 356, 430, 184, fill="#fbfcfd", stroke="#9aa5af", rx=4)
    for x, y, r in [(920, 410, 16), (1040, 390, 12), (1130, 470, 18), (980, 500, 10)]:
        body += circle(x, y, r, fill="#7cbd6e", stroke="#4c8d4c", sw=1)
    path_pts = [(900, 520), (940, 480), (980, 460), (1020, 430), (1060, 440), (1100, 470), (1140, 480)]
    body += '<path d="M ' + " L ".join(f"{a} {b}" for a, b in path_pts) + '" fill="none" stroke="' + BLUE + '" stroke-width="3"/>'
    body += circle(900, 520, 5, fill=BLUE, stroke=BLUE)
    body += rect(1140, 474, 16, 10, fill="#f3b46a", stroke="#b9781f", rx=2)
    body += text(1340, 360, "targets: 25", size=13, fill=MUTED)
    body += text(1340, 386, "collected: 16", size=13, fill=MUTED)
    body += text(1340, 412, "area: 64 %", size=13, fill=MUTED)
    body += text(1340, 438, "recoveries: 2", size=13, fill=MUTED)
    # event log
    body += rect(40, 612, 1520, 330, fill=PAPER, stroke=LINE, rx=8)
    body += text(62, 644, "Event log", size=16, weight="bold")
    headers = ["time", "event", "target", "result"]
    xs = [64, 200, 900, 1180]
    for hx, hname in zip(xs, headers):
        body += text(hx, 674, hname.upper(), size=11, fill=MUTED, weight="bold")
    body += line(40, 688, 1560, 688, stroke="#e4e7ea")
    events = [
        ("12:41:52", "target selected", "weed_3", "score 0.82", GREEN),
        ("12:41:36", "collection success", "waste_6", "bin 7/12", GREEN),
        ("12:40:58", "path blocked", "weed_5", "replanned", AMBER),
        ("12:40:31", "avoided obstacle", "rock_1", "recovery 1/3", AMBER),
        ("12:39:54", "detection", "5 objects", "P 0.94 / R 0.90", BLUE),
        ("12:39:20", "collection failed", "weed_2", "retry angle", RED),
        ("12:38:44", "unloaded at dock", "bin", "12 → 0", GREEN),
    ]
    y = 712
    for tm, ev, tgt, res, col in events:
        body += circle(64, y - 5, 4, fill=col, stroke=col)
        body += text(78, y, tm, size=13, fill=MUTED)
        body += text(200, y, ev, size=13)
        body += text(900, y, tgt, size=13, fill=MUTED)
        body += text(1180, y, res, size=13, fill=col)
        body += line(40, y + 12, 1560, y + 12, stroke="#f0f2f4")
        y += 32
    save("fig_dashboard.svg", svg(w, h, body))


if __name__ == "__main__":
    gazebo()
    rviz()
    perception()
    dashboard()
    print("mock-ups written to", os.path.abspath(OUT))
