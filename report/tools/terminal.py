"""Terminal-style mock-up of a test and fault-injection run."""

from __future__ import annotations

import os

from svg import MONO, circle, rect, svg, text

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


def terminal():
    w, h = 1600, 820
    bg = "#1e2227"
    body = [rect(0, 0, w, h, fill=bg, stroke=bg, rx=0, sw=0),
            rect(0, 0, w, 42, fill="#33383f", stroke="#33383f", rx=0, sw=0),
            text(22, 27, "ros2-test — aqua_ws", size=16, fill="#f2f4f6", weight="bold"),
            circle(w - 70, 21, 7, fill="#c9cfd6", stroke="#c9cfd6"),
            circle(w - 45, 21, 7, fill="#c9cfd6", stroke="#c9cfd6"),
            circle(w - 20, 21, 7, fill="#c9cfd6", stroke="#c9cfd6")]
    green = "#7cc47c"
    amber = "#e0b56a"
    blue = "#7fa8f8"
    grey = "#aab3bd"
    white = "#eef1f4"
    lines = [
        (72, "$ ", blue, "colcon test --packages-select aqua_msgs aqua_world_gen aqua_perception aqua_mission", white),
        (106, "Starting >>> ", grey, "aqua_msgs", white),
        (140, "Starting >>> ", grey, "aqua_world_gen", white),
        (174, "Starting >>> ", grey, "aqua_perception", white),
        (208, "Starting >>> ", grey, "aqua_mission", white),
        (242, "Finished <<< ", grey, "aqua_msgs                    [1.84s]", green),
        (276, "Finished <<< ", grey, "aqua_world_gen               [2.10s]", green),
        (310, "Finished <<< ", grey, "aqua_perception              [2.42s]", green),
        (344, "Finished <<< ", grey, "aqua_mission                 [3.07s]", green),
        (388, "Summary: ", grey, "42 tests, 0 errors, 0 failures", green),
        (440, "$ ", blue, "pytest -q tests/test_recovery.py", white),
        (474, "", grey, "........................................                                  [100%]", green),
        (508, "", grey, "40 passed in 3.42s", green),
        (560, "$ ", blue, "ros2 run aqua_mission fault_injector --scenario tangled_weed --target weed_3", white),
        (594, "[INFO] 12:40:58  ", grey, "fault injected      tangled_weed on weed_3", amber),
        (628, "[INFO] 12:41:02  ", grey, "recovery handler    reverse 0.6 m", grey),
        (662, "[INFO] 12:41:05  ", grey, "recovery handler    rotate 35 deg", grey),
        (696, "[INFO] 12:41:09  ", grey, "retry 1/3           velocity limit 0.25 m/s", amber),
        (730, "[INFO] 12:41:18  ", grey, "collection success  event logged (angle offset 9 deg)", green),
    ]
    for y, prefix, pcol, rest, rcol in lines:
        x = 24
        if prefix:
            body.append(text(x, y, prefix, size=19, fill=pcol, font=MONO))
            x += len(prefix) * 11.5
        body.append(text(x, y, rest, size=19, fill=rcol, font=MONO))
    # status badge
    body.append(rect(1290, 56, 272, 38, fill="#24352a", stroke="#3f6b48", rx=19))
    body.append(text(1426, 81, "● ALL TESTS PASSED", size=15, fill=green, anchor="middle", weight="bold"))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "fig_test_output.svg"), "w", encoding="utf-8") as fh:
        fh.write(svg(w, h, "".join(body)))


if __name__ == "__main__":
    terminal()
    print("terminal mock-up written")
