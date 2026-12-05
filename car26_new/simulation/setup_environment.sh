# Purpose: install the isolated Ubuntu 24.04 Gazebo / ROS environment; run as root.
set -eo pipefail
. /etc/os-release
test "$VERSION_ID" = 24.04
test "$(id -u)" = 0
export DEBIAN_FRONTEND=noninteractive
if ! test -f /root/ubuntu.sources.before-gongchuang; then
  cp /etc/apt/sources.list.d/ubuntu.sources /root/ubuntu.sources.before-gongchuang
fi
sed -i -E 's@https?://(archive|security).ubuntu.com/ubuntu/?@https://mirrors.tuna.tsinghua.edu.cn/ubuntu/@g' /etc/apt/sources.list.d/ubuntu.sources
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl gnupg locales software-properties-common
locale-gen en_US.UTF-8
export LANG=en_US.UTF-8
add-apt-repository -y universe
curl --fail --location --retry 3 https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
printf 'deb [arch=amd64 signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] https://mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu noble main\n' > /etc/apt/sources.list.d/ros2.list
apt-get update
apt-get install -y --no-install-recommends build-essential cmake git rsync python3-pip python3-venv python3-yaml python3-pil python3-numpy python3-serial python3-colcon-common-extensions mesa-utils libgl1-mesa-dri ros-jazzy-ros-base ros-jazzy-ros-gz ros-jazzy-gz-sim-vendor ros-jazzy-gz-plugin-vendor ros-jazzy-ament-cmake-test
if ! id sim >/dev/null 2>&1; then useradd --create-home --shell /bin/bash sim; fi
install -d -o sim -g sim /home/sim/gongchuang_gazebo_ws
