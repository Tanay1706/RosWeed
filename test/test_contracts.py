"""Pin the M0 package and interface contract."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CMAKE_PACKAGES = {
    "aqua_msgs",
    "aqua_description",
    "aqua_gazebo",
    "aqua_navigation",
    "aqua_bringup",
}
PYTHON_PACKAGES = {
    "aqua_world_gen",
    "aqua_perception",
    "aqua_mission",
    "aqua_dashboard",
    "aqua_eval",
}
MISSION_STATES = (
    "INIT",
    "SCAN",
    "COVERAGE",
    "SELECT",
    "NAVIGATE",
    "ALIGN",
    "COLLECT",
    "UPDATE",
    "RECOVERY",
    "RETURN",
    "DONE",
    "ERROR",
)


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_all_ten_packages_exist():
    packages = {path.parent.name for path in ROOT.glob("src/*/package.xml")}
    assert packages == CMAKE_PACKAGES | PYTHON_PACKAGES
    assert len(packages) == 10


def test_build_types_match_the_package_kind():
    for package in CMAKE_PACKAGES:
        assert "<build_type>ament_cmake</build_type>" in read(f"src/{package}/package.xml")
    for package in PYTHON_PACKAGES:
        assert "<build_type>ament_python</build_type>" in read(f"src/{package}/package.xml")


def test_every_interface_file_exists():
    expected = {
        "msg/Detection.msg",
        "msg/DetectionArray.msg",
        "msg/MissionStatus.msg",
        "msg/CollectionEvent.msg",
        "msg/ResourceState.msg",
        "srv/MissionControl.srv",
        "srv/DockService.srv",
        "srv/FaultInject.srv",
        "action/CollectTarget.action",
    }
    found = {
        str(path.relative_to(ROOT / "src/aqua_msgs"))
        for path in (ROOT / "src/aqua_msgs").glob("*/*")
    }
    assert expected <= found


def test_collection_event_never_carries_a_truth_identifier():
    text = read("src/aqua_msgs/msg/CollectionEvent.msg")
    for field in ("resolved_entity_id", "sim_entity_id", "entity_id"):
        assert field not in text


def test_detection_uses_cls_not_the_reserved_keyword():
    text = read("src/aqua_msgs/msg/Detection.msg")
    assert "uint8 cls" in text
    assert "uint8 class " not in text


def test_mission_status_advertises_every_state():
    text = read("src/aqua_msgs/msg/MissionStatus.msg")
    for state in MISSION_STATES:
        assert state in text


def test_mission_control_has_request_before_response():
    request, response = read("src/aqua_msgs/srv/MissionControl.srv").split("---", 1)
    assert "string command" in request
    assert "bool accepted" in response


def test_dock_service_returns_resource_state():
    request, response = read("src/aqua_msgs/srv/DockService.srv").split("---", 1)
    assert "bool unload_bin" in request
    assert "aqua_msgs/ResourceState resources_after" in response


def test_collect_target_has_goal_result_and_feedback_sections():
    sections = read("src/aqua_msgs/action/CollectTarget.action").split("---")
    assert len(sections) == 3
    assert "string track_id" in sections[0]
    assert "bool success" in sections[1]
    assert "string phase" in sections[2]
