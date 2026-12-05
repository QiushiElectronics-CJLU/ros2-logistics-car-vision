#!/usr/bin/env bash
# Purpose: open a read-only map window for the running daily simulation; forward optional evidence/duration arguments.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
export ROS_DOMAIN_ID=83
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
view_args=()
if [ -f /home/sim/gongchuang_gazebo_ws/lidar_test.view.json ]; then
  view_args=(--view-config /home/sim/gongchuang_gazebo_ws/lidar_test.view.json)
fi
exec python3 "$here/map_viewer.py" "${view_args[@]}" "$@"
