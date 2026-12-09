#!/usr/bin/env bash
# Source the ROS 2 environment and the workspace overlay, then run the command.
set -e

if [ -f /opt/ros/jazzy/setup.bash ]; then
    # shellcheck disable=SC1091
    source /opt/ros/jazzy/setup.bash
fi

if [ -f /ws/install/setup.bash ]; then
    # shellcheck disable=SC1091
    source /ws/install/setup.bash
fi

exec "$@"
