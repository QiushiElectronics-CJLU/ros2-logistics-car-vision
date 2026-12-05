#!/usr/bin/env bash
# Purpose: verify actual wheel returns, frontend self filtering and physical wheel shadows in an isolated Gazebo/SLAM session.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws=/home/sim/gongchuang_gazebo_ws
source /opt/ros/jazzy/setup.bash
source "$ws/install/setup.bash"
source "$ws/slam_install/setup.bash"
source "$here/../graphics.sh"
export ROS_DOMAIN_ID=90
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export GZ_PARTITION=car26_wheel_visibility_acceptance
export GZ_SIM_RESOURCE_PATH="$ws/src/gongchuang_gazebo_world/models"
export SDF_PATH="$GZ_SIM_RESOURCE_PATH"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$ws/install/gongchuang_gazebo_world/lib"
export QT_QPA_PLATFORM=xcb
output="$here/../evidence/wheel-returns/isolated"
mkdir -p "$output"
python3 "$here/../create_car_world.py" --world "$ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf" --output "$output/blue1.sdf" --start-zone 1 --body-occlusion wheels
gz sdf -k "$output/blue1.sdf"
python3 "$here/test_gazebo.py" --world "$output/blue1.sdf" --output "$output" --check-wheels "$@"
