#!/usr/bin/env bash
# Purpose: provide one foreground startup entry for manual use and systemd.
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
task=without-radar
mode=work
lighting=light_able
task_selected=false
mode_selected=false
lighting_selected=false
check_args=()
test_args=()
while (( $# > 0 )); do
  case "$1" in
    object|coloritems|without-radar|with-radar|qr-test|disc-test)
      if "$task_selected"; then echo 'INVALID_TASK: specify one task' >&2; exit 2; fi
      task="$1"; task_selected=true ;;
    work|debug)
      if "$mode_selected"; then echo 'INVALID_MODE: specify work/debug once' >&2; exit 2; fi
      mode="$1"; mode_selected=true ;;
    light_enable|light_able|light_unable)
      if "$lighting_selected"; then echo 'INVALID_LIGHTING_MODE: specify lighting once' >&2; exit 2; fi
      lighting="$1"; lighting_selected=true ;;
    --mode|--lighting)
      option="$1"
      if (( $# < 2 )); then echo "MISSING_VALUE: $option" >&2; exit 2; fi
      shift
      if [[ "$option" == --mode ]]; then
        if "$mode_selected" || [[ "$1" != work && "$1" != debug ]]; then echo 'INVALID_MODE' >&2; exit 2; fi
        mode="$1"; mode_selected=true
      else
        if "$lighting_selected" || [[ "$1" != light_enable && "$1" != light_able && "$1" != light_unable ]]; then echo 'INVALID_LIGHTING_MODE' >&2; exit 2; fi
        lighting="$1"; lighting_selected=true
      fi ;;
    --check|--check-files) check_args+=("$1") ;;
    --config|--image|--output|--maximum-seconds)
      if (( $# < 2 )); then echo "MISSING_VALUE: $1" >&2; exit 2; fi
      test_args+=("$1" "$2"); shift ;;
    --help|-h)
      cat <<'HELP'
Usage: ./start.sh [task] [work|debug] [light_enable|light_unable] [--check|--check-files]
Tasks: without-radar (default, QR -> object), object, with-radar, qr-test, disc-test.
Defaults: without-radar work light_enable. light_able remains an alias of light_enable.
work: quiet diagnostics, no Web HMI. debug: console diagnostics and Web HMI.
work never records video from any camera, regardless of recording configuration.
Lighting selects object-camera parameters; it does not switch lamp power.
disc-test also accepts --config, --image, --output and --maximum-seconds.
qr-test uses only the QR camera; lighting does not affect that camera.
Startup automatically stops this project's other services and runtime nodes.
Checks, help and offline image processing do not stop running tasks. Ctrl+C stops manual runs.
systemd runs this same script in the foreground; manage it using systemctl.
HELP
      exit 0 ;;
    *) echo "INVALID_MODE_OR_ARGUMENT: $1; use --help" >&2; exit 2 ;;
  esac
  shift
done
if [[ "$lighting" == light_enable ]]; then lighting=light_able; fi
export PYTHONPATH="${project_root}/src/car26_system${PYTHONPATH:+:${PYTHONPATH}}"
export PYTHONDONTWRITEBYTECODE=1
# ***
# 函数名字：launch_runtime
# 函数作用：检查或离线处理直接执行；打开设备前由协调器停止旧运行实例。
# 参数意义与范围：所有参数为已解析的新应用命令及其参数，不接受任意shell表达式。
# ***
launch_runtime() {
  if (( ${#check_args[@]} )); then exec "$@"; fi
  for argument in "${test_args[@]}"; do
    if [[ "$argument" == --image ]]; then exec "$@"; fi
  done
  exec python3 -B "$project_root/scripts/start_guard.py" --mode "$mode" -- "$@"
}
case "$task" in
  qr-test)
    if (( ${#test_args[@]} )); then echo 'INVALID_ARGUMENT: disc options require disc-test' >&2; exit 2; fi
    launch_runtime python3 -B -u "$project_root/scripts/qr_preview_entry.py" --mode "$mode" "${check_args[@]}" ;;
  disc-test)
    for flag in "${check_args[@]}"; do
      if [[ "$flag" == --check-files ]]; then flag=--check; fi
      test_args+=("$flag")
    done
    launch_runtime python3 -B -u "$project_root/scripts/disc_preview.py" --mode "$mode" --lighting "$lighting" "${test_args[@]}" ;;
  object|coloritems) config="$project_root/config/board-object.json" ;;
  without-radar) config="$project_root/projects/without_radar/config/board.json" ;;
  with-radar) config="$project_root/projects/with_radar/config/board.json" ;;
esac
if (( ${#test_args[@]} )); then echo 'INVALID_ARGUMENT: disc options require disc-test' >&2; exit 2; fi
launch_runtime python3 -B -m car26 --config "$config" --mode "$mode" --lighting "$lighting" "${check_args[@]}"
