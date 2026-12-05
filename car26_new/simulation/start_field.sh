#!/usr/bin/env bash
# Purpose: open a selected plain field with grounded QR board geometry; parameter 1 is the layout basename.
set -eo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ws=/home/sim/gongchuang_gazebo_ws
layout="${1:-random_seeded}"
[[ "$layout" =~ ^[a-z0-9_]+$ ]] || exit 2
source /opt/ros/jazzy/setup.bash
source "$ws/install/setup.bash"
source "$here/graphics.sh"
pkg="$ws/src/gongchuang_gazebo_world"
python3 "$here/field_geometry.py" --world "$pkg/worlds/$layout.sdf" --output "$ws/field_grounded.sdf"
export GZ_SIM_RESOURCE_PATH="$pkg/models"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$ws/install/gongchuang_gazebo_world/lib"
export GZ_PARTITION=gongchuang_local
export QT_QPA_PLATFORM=xcb
exec gz sim -r -v 3 "$ws/field_grounded.sdf"
