#!/usr/bin/env bash
# Purpose: build only the radar geometry library without opening hardware.
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$project_root/native/lib"
g++ -std=c++17 -O2 -fPIC -shared "$project_root/native/radar_geometry.cpp" -o "$project_root/native/lib/libcar26_radar_geometry.so"
