cmake_minimum_required(VERSION 3.8)
project(aqua_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/Detection.msg"
  "msg/DetectionArray.msg"
  "msg/MissionStatus.msg"
  "msg/CollectionEvent.msg"
  "msg/ResourceState.msg"
  "srv/MissionControl.srv"
  "srv/DockService.srv"
  "srv/FaultInject.srv"
  "action/CollectTarget.action"
  DEPENDENCIES
    std_msgs
    geometry_msgs
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
