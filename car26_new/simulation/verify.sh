# Purpose: verify the installed graphics, field and default fixed-lidar data pipeline.
# Optional parameter 1: --gui also opens and checks the Gazebo window for this bounded run.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws=/home/sim/gongchuang_gazebo_ws
test "$(id -un)" = sim
source /opt/ros/jazzy/setup.bash
source "$ws/install/setup.bash"
export GZ_SIM_RESOURCE_PATH="$ws/src/gongchuang_gazebo_world/models"
export SDF_PATH="$GZ_SIM_RESOURCE_PATH"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$ws/install/gongchuang_gazebo_world/lib"
export GZ_PARTITION="gongchuang_environment_check_$$"
export ROS_DOMAIN_ID=84
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export QT_QPA_PLATFORM=xcb
source "$here/graphics.sh"
evidence="${GC_EVIDENCE_DIR:-$here/evidence}"
mkdir -p "$evidence"
glxinfo -B > "$evidence/graphics.txt" 2>&1
dpkg-query -W ros-jazzy-ros-base ros-jazzy-ros-gz ros-jazzy-gz-sim-vendor > "$evidence/packages.txt"
if [ "${GC_CAR_MODEL:-0}" = 1 ]; then
  generator=create_car_world.py
else
  generator=create_lidar_world.py
fi
# Keep validation worlds separate from the user's running interactive world.
check_world="$evidence/check_world.sdf"
geometry_args=()
if [ "$generator" = create_car_world.py ]; then
  geometry_args=(--geometry "${GC_CAR_GEOMETRY:-simple}")
fi
python3 "$here/$generator" --world "$ws/src/gongchuang_gazebo_world/worlds/random_seeded.sdf" --output "$check_world" "${geometry_args[@]}"
gz sdf -k "$check_world" > "$evidence/lidar_sdf_check.txt" 2>&1
python3 "$here/check_lidar.py" --world "$check_world" --output "$evidence/lidar" "$@"
