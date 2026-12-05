# Purpose: copy a selected field repository into the Linux workspace and build it.
# Parameter 1: absolute Linux path to the upstream repository checkout.
set -eo pipefail
repo="${1:?Pass the upstream repository path}"
test -f "$repo/gongchuang_gazebo_ws/src/gongchuang_gazebo_world/package.xml"
test "$(id -un)" = sim
ws=/home/sim/gongchuang_gazebo_ws
mkdir -p "$ws/src"
rsync -a --no-perms --no-owner --no-group "$repo/gongchuang_gazebo_ws/src/" "$ws/src/"
source /opt/ros/jazzy/setup.bash
cd "$ws"
export GC_WORKSPACE="$ws"
python3 -m pip install --target "$ws/.python_deps" -r src/gongchuang_gazebo_world/requirements-build.txt
export PYTHONPATH="$ws/.python_deps${PYTHONPATH:+:$PYTHONPATH}"
colcon build --symlink-install --parallel-workers 2
source install/setup.bash
python3 -m unittest discover -s src/gongchuang_gazebo_world/test -p 'test_*.py' -v
colcon test --event-handlers console_direct+
colcon test-result --verbose
