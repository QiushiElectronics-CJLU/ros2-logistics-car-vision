#!/usr/bin/env bash
# Purpose: build the official hbDNN inference backend and fused INT32 decoder on the RDK X5.
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$project_root/native/lib"
g++ -std=c++17 -O3 -shared -fPIC "$project_root/native/yolo_bpu_backend.cpp" \
  -o "$project_root/native/lib/libcar26_bpu.so" -ldnn -lpthread
