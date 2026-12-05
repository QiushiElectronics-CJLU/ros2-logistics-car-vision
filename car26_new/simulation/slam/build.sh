#!/usr/bin/env bash
# Purpose: build and test only the local SLAM ROS package in native Linux storage; takes no arguments.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws=/home/sim/gongchuang_gazebo_ws
source /opt/ros/jazzy/setup.bash
mkdir -p "$ws/slam_logs"
colcon --log-base "$ws/slam_logs" build --base-paths "$here/car26_slam" --build-base "$ws/slam_build" --install-base "$ws/slam_install" --cmake-args -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
ctest --test-dir "$ws/slam_build/car26_slam" --output-on-failure
