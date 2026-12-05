#!/usr/bin/env bash
# Purpose: run the frontend-only injected-pose boundary test in isolated domain 87; takes no arguments.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source /home/sim/gongchuang_gazebo_ws/slam_install/setup.bash
export ROS_DOMAIN_ID=87
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 "$here/test_frontend.py" "$here/../evidence/slam-v1-frontend"
