# Purpose: start the simplified static car and lidar by default, with detailed CAD and fixed-lidar options.
# Parameters: x y height yaw-degrees; all describe provisional sensor placement in meters/degrees.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws=/home/sim/gongchuang_gazebo_ws
source /opt/ros/jazzy/setup.bash
source "$ws/install/setup.bash"
if [ "${GC_CAR_MODEL:-1}" = 1 ]; then
  python3 "$here/create_car_world.py" --world "$ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf" --output "$ws/lidar_test.sdf" --geometry "${GC_CAR_GEOMETRY:-simple}" --x "${1:-0.3}" --y "${2:-1.2}" --yaw-deg "${4:-0}"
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
trap 'kill -TERM -- -"$bridge_pid" -"$timing_pid" 2>/dev/null || true; wait "$bridge_pid" "$timing_pid" 2>/dev/null || true' EXIT
gz sim -r -v 3 "$ws/lidar_test.sdf"
