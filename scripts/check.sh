#!/usr/bin/env bash
# Fast and simulation test entry points. Run inside the pinned image through
# `scripts/aqua check`, or directly after sourcing the workspace overlay.
set -eo pipefail

MODE="fast"
FILTER=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --fast)
            MODE="fast"
            ;;
        --sim)
            MODE="sim"
            ;;
        --filter)
            [ "$#" -ge 2 ] || { echo "check: --filter needs a value" >&2; exit 2; }
            FILTER="$2"
            shift
            ;;
        -h|--help)
            cat <<'EOF'
Usage: scripts/check.sh [--fast|--sim] [--filter EXPRESSION]

  --fast   Pure-domain tests and architecture rules; no simulator
  --sim    Integration and system tests; requires Gazebo and ROS 2
EOF
            exit 0
            ;;
        *)
            echo "check: unknown argument: $1" >&2
            exit 2
            ;;
    esac
    shift
done

if [ -f /opt/ros/jazzy/setup.bash ]; then
    # shellcheck disable=SC1091
    source /opt/ros/jazzy/setup.bash
fi

if [ -f install/setup.bash ]; then
    # shellcheck disable=SC1091
    source install/setup.bash
fi

set -u

pytest_args=(-q --import-mode=importlib)
case "${MODE}" in
    fast) pytest_args+=(-m "not sim") ;;
    sim)  pytest_args+=(-m sim) ;;
esac
if [ -n "${FILTER}" ]; then
    pytest_args+=(-k "${FILTER}")
fi
python3 -m pytest "${pytest_args[@]}" test src
