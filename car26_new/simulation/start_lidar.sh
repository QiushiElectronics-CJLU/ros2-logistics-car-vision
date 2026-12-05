# Purpose: start the simplified static car and lidar by default, with detailed CAD and fixed-lidar options.
# Parameters: x y height yaw-degrees; all describe provisional sensor placement in meters/degrees.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws=/home/sim/gongchuang_gazebo_ws
source /opt/ros/jazzy/setup.bash
source "$ws/install/setup.bash"
if [ "${GC_CAR_MODEL:-1}" = 1 ]; then
  zone_args=()
  if [ "${GC_START_ZONE:-1}" != 0 ]; then zone_args=(--start-zone "${GC_START_ZONE:-1}"); fi
  occlusion="${GC_BODY_OCCLUSION:-model}"
  if [ -z "${GC_BODY_OCCLUSION:-}" ] && [ "${GC_WITH_SLAM:-0}" = 1 ] && [ "${GC_CAR_GEOMETRY:-simple}" = simple ]; then occlusion=wheels; fi
  python3 "$here/create_car_world.py" --world "$ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf" --output "$ws/lidar_test.sdf" --geometry "${GC_CAR_GEOMETRY:-simple}" --body-occlusion "$occlusion" --x "${1:-0.3}" --y "${2:-1.2}" --yaw-deg "${4:-0}" "${zone_args[@]}"
else
  python3 "$here/create_lidar_world.py" --world "$ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf" --output "$ws/lidar_test.sdf" --x "${1:-0.3}" --y "${2:-1.2}" --height "${3:-0.05}" --yaw-deg "${4:-0}"
fi
export GZ_SIM_RESOURCE_PATH="$ws/src/gongchuang_gazebo_world/models"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$ws/install/gongchuang_gazebo_world/lib"
export GZ_PARTITION=gongchuang_lidar_development
export ROS_DOMAIN_ID=83
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export QT_QPA_PLATFORM=xcb
source "$here/graphics.sh"
setsid ros2 run ros_gz_bridge parameter_bridge '/simulation/lidar/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan' --ros-args -r /simulation/lidar/scan:=/scan_raw &
bridge_pid=$!
setsid python3 "$here/c1_scan_bridge.py" --world "$ws/lidar_test.sdf" &
timing_pid=$!
owned_pids=("$bridge_pid" "$timing_pid")
# Install cleanup before any optional SLAM setup can fail.
trap 'for pid in "${owned_pids[@]}"; do kill -TERM -- -"$pid" 2>/dev/null || true; done; wait "${owned_pids[@]}" 2>/dev/null || true' EXIT
if [ "${GC_WITH_SLAM:-0}" = 1 ]; then
  test -f "$ws/slam_install/setup.bash" || { echo 'Build SLAM first: bash simulation/slam/build.sh' >&2; exit 1; }
  source "$ws/slam_install/setup.bash"
  setsid python3 "$here/slam/run_slam.py" --robot "$ws/lidar_test.robot.json" --start-class "${GC_START_CLASS:-0}" --viewer --view-config "$ws/lidar_test.view.json" &
  owned_pids+=("$!")
fi
# Each auxiliary starts its own group; never stop unrelated Gazebo or ROS nodes.
gz sim -r -v 3 "$ws/lidar_test.sdf"
