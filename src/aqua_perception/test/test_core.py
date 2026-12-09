import numpy as np

from aqua_perception import core


def test_class_map_is_total_and_named():
    assert core.CLASS_NAMES == {
        0: "unknown",
        1: "weed",
        2: "waste",
        3: "obstacle",
    }
    assert core.CLASS_NAMES[core.CLASS_WEED] == "weed"


def test_detector_modes_are_frozen():
    assert core.DETECTOR_MODES == ("hsv", "yolov8n")


def test_mask_is_a_narrow_band_not_a_sector():
    assert core.MASK_HALF_WIDTH_M == 0.35


def test_weed_mask_preserves_far_wall_and_adjacent_obstacle():
    scan = np.array([2.0, 2.1, 2.1, 2.2, 5.0, 2.1, 2.0])
    raw = core.RawBBoxDetection(core.CLASS_WEED, 1.0, (155, 100, 10, 10))
    fused, obstacle_scan = core.fuse_detections_with_lidar(
        (raw,), scan, -0.12, 0.04, core.CameraIntrinsics()
    )

    assert len(fused) == 1
    assert fused[0].bearing_rad == 0
    assert fused[0].range_m == 2.1
    np.testing.assert_array_equal(obstacle_scan, [2.0, np.inf, np.inf, np.inf, 5.0, np.inf, 2.0])
    np.testing.assert_array_equal(scan, [2.0, 2.1, 2.1, 2.2, 5.0, 2.1, 2.0])


def test_invalid_ranges_do_not_create_a_detection():
    scan = np.array([np.nan, np.inf, 0.0, 9.0])
    raw = core.RawBBoxDetection(core.CLASS_WEED, 1.0, (155, 100, 10, 10))
    fused, obstacle_scan = core.fuse_detections_with_lidar(
        (raw,), scan, -0.06, 0.04, core.CameraIntrinsics()
    )

    assert fused == ()
    np.testing.assert_array_equal(obstacle_scan, scan)


def test_hsv_detector_finds_green_and_orange_without_classifying_water():
    image = np.full((40, 60, 3), (180, 90, 25), dtype=np.uint8)
    image[5:15, 5:15] = (0, 255, 0)
    image[20:30, 20:30] = (0, 128, 255)
    detections = core.HSVDetector().detect(image)

    assert [(d.cls, d.bbox_xywh_px) for d in detections] == [
        (core.CLASS_WEED, (5, 5, 10, 10)),
        (core.CLASS_WASTE, (20, 20, 10, 10)),
    ]
