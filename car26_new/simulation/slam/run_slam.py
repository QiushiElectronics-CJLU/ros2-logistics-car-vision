# Purpose: own the local Cartographer/frontend/map/clock processes and use robot calibration without reading simulator ground truth.
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def main():
    """Read robot calibration and startup class from CLI; launch ROS children and stop only this run's process groups."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--robot', type=Path, required=True)
    parser.add_argument('--start-class', type=int, choices=[0, 1, 2], default=0)
    parser.add_argument('--without-clock-bridge', action='store_true', help='For independent ROS-clock replay only')
    parser.add_argument('--viewer', action='store_true', help='Open a separate read-only live map window')
    parser.add_argument('--view-config', type=Path, help='Display-only field/start preset; passed exclusively to the map window')
    parser.add_argument('--log-dir', type=Path, default=Path('/home/sim/gongchuang_gazebo_ws/slam_runtime'))
    args = parser.parse_args()
    robot = json.loads(args.robot.read_text(encoding='utf-8'))
    permitted = {'sensor_position_body_m', 'samples', 'self_ranges_m'}
    if set(robot) != permitted or len(robot['self_ranges_m']) != robot['samples']:
        raise ValueError('Expected only calibration/exact ray mask; world-pose/obstacle data is forbidden')
    args.log_dir.mkdir(parents=True, exist_ok=True)
    params = {'car26_planar_frontend': {'ros__parameters': {
        'use_sim_time': True, 'start_class': args.start_class,
        'anchor_geometry_confirmed': False, 'instantaneous_sim_scan': True,
        'laser_extrinsic': robot['sensor_position_body_m'],
        'self_ranges': [float(r) if r is not None else -1.0 for r in robot['self_ranges_m']]}}}
    params_path = args.log_dir / 'frontend.json'
    params_path.write_text(json.dumps(params, indent=2), encoding='utf-8')  # JSON is valid YAML; ROS requires .yaml extension on some versions.
    params_path = params_path.rename(args.log_dir / 'frontend.yaml')
    config = Path(__file__).parent / 'car26_slam' / 'config'
    extrinsic = [str(v) for v in robot['sensor_position_body_m']]
    commands = [
        ['ros2', 'run', 'tf2_ros', 'static_transform_publisher', '--x', extrinsic[0], '--y', extrinsic[1], '--z', extrinsic[2], '--frame-id', 'base_link', '--child-frame-id', 'laser', '--ros-args', '-p', 'use_sim_time:=true'],
        ['ros2', 'run', 'car26_slam', 'planar_frontend', '--ros-args', '--params-file', str(params_path)],
        ['ros2', 'run', 'cartographer_ros', 'cartographer_node', '-configuration_directory', str(config), '-configuration_basename', 'car26_2d.lua', '--ros-args', '-p', 'use_sim_time:=true', '-r', 'scan:=/slam/scan'],
        ['ros2', 'run', 'cartographer_ros', 'cartographer_occupancy_grid_node', '-resolution', '0.025', '-publish_period_sec', '0.5', '--ros-args', '-p', 'use_sim_time:=true'],
    ]
    if not args.without_clock_bridge:
        commands.insert(0, ['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge', '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'])
        commands.append(['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge', '/simulation/gyro/raw@sensor_msgs/msg/Imu[gz.msgs.IMU', '--ros-args', '-r', '/simulation/gyro/raw:=/gyro/sim_raw'])
        commands.append([sys.executable, str(Path(__file__).with_name('gyro_adapter.py')), '--ros-args', '-p', 'use_sim_time:=true'])
    children, handles = [], []

    def stop(signum, frame):
        """Convert termination signal signum/frame into normal unwinding so owned children are cleaned up."""
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        for index, command in enumerate(commands):
            log = (args.log_dir / f'node-{index}.log').open('w', encoding='utf-8')
            handles.append(log)
            children.append(subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True))
        core_count = len(children)
        if args.viewer:
            log = (args.log_dir / 'map-viewer.log').open('w', encoding='utf-8')
            handles.append(log)
            view_command = [sys.executable, str(Path(__file__).with_name('map_viewer.py'))]
            if args.view_config:
                view_command.extend(['--view-config', str(args.view_config)])
            children.append(subprocess.Popen(view_command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True))
        print(f'SLAM logs: {args.log_dir}; field x/y/yaw remains gated until verified initialization', flush=True)
        while True:
            for child in children[:core_count]:
                if child.poll() is not None:
                    raise RuntimeError(f'SLAM child exited ({child.returncode}); inspect {args.log_dir}')
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
        for handle in handles:
            handle.close()


if __name__ == '__main__':
    main()
