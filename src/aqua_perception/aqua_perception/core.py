"""Pure detection, projection, and lidar-fusion rules.

This module contains no ROS imports, no message types, no file I/O, and no
network access. The architecture test enforces the boundary.
"""

from dataclasses import dataclass
from math import atan2
from typing import Protocol

import cv2
import numpy as np

CLASS_UNKNOWN = 0
CLASS_WEED = 1
CLASS_WASTE = 2
CLASS_OBSTACLE = 3

CLASS_NAMES = {
    CLASS_UNKNOWN: "unknown",
    CLASS_WEED: "weed",
    CLASS_WASTE: "waste",
    CLASS_OBSTACLE: "obstacle",
}

DETECTOR_MODES = ("hsv", "yolov8n")

# The mask is a narrow band around each weed return, never a whole sector.
MASK_HALF_WIDTH_M = 0.35


@dataclass(frozen=True)
class CameraIntrinsics:
    width_px: int = 320
    height_px: int = 240
    fx_px: float = 277.13
    fy_px: float = 277.13
    cx_px: float = 160.0
    cy_px: float = 120.0


@dataclass(frozen=True)
class RawBBoxDetection:
    cls: int
    confidence: float
    bbox_xywh_px: tuple[int, int, int, int]


@dataclass(frozen=True)
class FusedDetection:
    cls: int
    confidence: float
    bbox_xywh_px: tuple[int, int, int, int]
    range_m: float
    bearing_rad: float
    size_est_m: float


class ImageDetector(Protocol):
    def detect(self, bgr_image: np.ndarray) -> tuple[RawBBoxDetection, ...]: ...


@dataclass(frozen=True)
class HSVDetector:
    """Detect green weeds and orange waste under the simulator lighting."""

    min_area_px: float = 12.0

    def detect(self, bgr_image: np.ndarray) -> tuple[RawBBoxDetection, ...]:
        hsv = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)
        detections = []
        for entity_class, lower, upper in (
            (CLASS_WEED, (35, 85, 45), (85, 255, 255)),
            (CLASS_WASTE, (5, 110, 75), (25, 255, 255)),
        ):
            mask = cv2.inRange(hsv, lower, upper)
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for contour in contours:
                area = cv2.contourArea(contour)
                if area < self.min_area_px:
                    continue
                x, y, width, height = cv2.boundingRect(contour)
                confidence = area / (width * height)
                detections.append(RawBBoxDetection(entity_class, confidence, (x, y, width, height)))
        return tuple(sorted(detections, key=lambda detection: (detection.cls, detection.bbox_xywh_px)))


def fuse_detections_with_lidar(
    raw_detections: tuple[RawBBoxDetection, ...],
    scan_ranges_m: np.ndarray,
    scan_angle_min_rad: float,
    scan_angle_increment_rad: float,
    intrinsics: CameraIntrinsics,
    window_half_angle_rad: float = 0.087,
    min_range_m: float = 0.20,
    max_range_m: float = 8.00,
    range_gate_m: float = MASK_HALF_WIDTH_M,
) -> tuple[tuple[FusedDetection, ...], np.ndarray]:
    """Fuse camera boxes with lidar and mask only the returns near fused weeds."""
    ranges = np.asarray(scan_ranges_m, dtype=float)
    obstacle_scan = ranges.copy()
    angles = scan_angle_min_rad + scan_angle_increment_rad * np.arange(ranges.size)
    valid = np.isfinite(ranges) & (ranges >= min_range_m) & (ranges <= max_range_m)
    fused = []
    for detection in raw_detections:
        x, _, width, _ = detection.bbox_xywh_px
        bearing = -atan2(x + width / 2 - intrinsics.cx_px, intrinsics.fx_px)
        angular_error = (angles - bearing + np.pi) % (2 * np.pi) - np.pi
        window = max(window_half_angle_rad, width / (2 * intrinsics.fx_px) + 0.05)
        candidates = valid & (np.abs(angular_error) <= window)
        if not np.any(candidates):
            continue
        window_ranges = ranges[candidates]
        lower, upper = np.percentile(window_ranges, (25, 75))
        middle = window_ranges[(window_ranges >= lower) & (window_ranges <= upper)]
        distance = float(np.median(middle if middle.size else window_ranges))
        fused.append(FusedDetection(
            detection.cls, detection.confidence, detection.bbox_xywh_px,
            distance, bearing, distance * width / intrinsics.fx_px,
        ))
        if detection.cls == CLASS_WEED:
            mask = candidates & (np.abs(ranges - distance) <= range_gate_m)
            obstacle_scan[mask] = np.inf
    return tuple(fused), obstacle_scan
