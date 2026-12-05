# Purpose: bounded real field/GUI SLAM smoke test; verify lidar, simulated 100-Hz Z gyro, mapping and withheld MCU packets.
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import rclpy
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import PoseStamped, Vector3
from nav_msgs.msg import OccupancyGrid
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
from car26_slam.msg import GyroSample
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_lidar import stop_process
from inspect_field_scan import object_return_counts, self_return_count, unblocked_obstacle_beams


def main():
    """Read world/output and optional GUI flag, inspect actual ROS topics and stop only the processes owned by this test."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gui', action='store_true')
    parser.add_argument('--check-visibility', action='store_true', help='Require both cylinders and no scoring-area returns in this SLAM test scene')
    parser.add_argument('--check-wheels', action='store_true', help='Require raw wheel returns, filtered self returns, and physically occluded obstacle results')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = [
        ('gazebo', ['gz', 'sim', '-s', '-r', '-v', '3', str(args.world)]),
        ('lidar_bridge', ['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge', '/simulation/lidar/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan', '--ros-args', '-r', '/simulation/lidar/scan:=/scan_raw']),
        ('timing', [sys.executable, str(here.parent / 'c1_scan_bridge.py'), '--world', str(args.world)]),
        ('slam', [sys.executable, str(here / 'run_slam.py'), '--robot', str(args.world.with_suffix('.robot.json')), '--log-dir', str(args.output / 'nodes')]),
    ]
    if args.gui:
        commands.append(('gui', ['gz', 'sim', '-g', '-v', '3']))
    processes, handles = [], []
    scans, gyros, poses, maps, packets, states = [], [], [], [], [], []
    raw_scans = []
    rclpy.init()
    node = rclpy.create_node('car26_gazebo_slam_acceptance')
    subscriptions = [node.create_subscription(LaserScan, '/slam/scan', scans.append, qos_profile_sensor_data),
                     node.create_subscription(LaserScan, '/scan', raw_scans.append, qos_profile_sensor_data),
                     node.create_subscription(GyroSample, '/gyro/z', gyros.append, qos_profile_sensor_data),
                     node.create_subscription(PoseStamped, '/slam/local_pose', poses.append, 10),
                     node.create_subscription(OccupancyGrid, '/map', maps.append, 10),
                     node.create_subscription(Vector3, '/car26/pose_xy_yaw', packets.append, 10),
                     node.create_subscription(String, '/slam/status', states.append, 10)]
    started = time.monotonic()
    try:
        for name, command in commands:
            handle = (args.output / f'{name}.log').open('w')
            handles.append(handle)
            processes.append(subprocess.Popen(command, stdout=handle, stderr=handle, start_new_session=True))
        while time.monotonic() - started < 75:
            if any(p.poll() is not None for p in processes):
                raise RuntimeError('Gazebo/SLAM process exited; inspect logs')
            rclpy.spin_once(node, timeout_sec=.1)
            if time.monotonic() - started >= 30 and len(scans) >= 30 and len(gyros) >= 200 and len(poses) >= 15 and maps:
                break
        screenshot = None
        if args.gui:
            pictures = args.output.resolve() / f'screenshot_{time.monotonic_ns()}'
            pictures.mkdir()
            request = subprocess.run(['gz', 'service', '-s', '/gui/screenshot', '--reqtype', 'gz.msgs.StringMsg', '--reptype', 'gz.msgs.Boolean', '--timeout', '5000', '--req', 'data: ' + json.dumps(str(pictures))], capture_output=True, text=True, timeout=8)
            (args.output / 'screenshot.log').write_text(request.stdout + request.stderr)
            deadline = time.monotonic() + 8
            while not list(pictures.glob('*.png')) and time.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=.1)
            files = list(pictures.glob('*.png'))
            if request.returncode != 0 or not files:
                raise RuntimeError('No rendered screenshot')
            shutil.copyfile(files[0], args.output / 'scene.png')
            screenshot = 'scene.png'
        gyro_hz = None
        if len(gyros) > 1:
            span = (gyros[-1].header.stamp.sec - gyros[0].header.stamp.sec) + (gyros[-1].header.stamp.nanosec - gyros[0].header.stamp.nanosec) * 1e-9
            gyro_hz = (len(gyros) - 1) / span if span else None
        result = dict(wall_seconds=time.monotonic() - started, scan_count=len(scans), gyro_count=len(gyros), gyro_sim_time_hz=gyro_hz,
                      local_pose_count=len(poses), map_count=len(maps), mcu_packet_count=len(packets), screenshot=screenshot,
                      latest_status=json.loads(states[-1].data) if states else None,
                      limitation='static blue-zone fixture; no moving-field accuracy or physical acceptance')
        result['passed'] = len(scans) >= 30 and len(poses) >= 15 and bool(maps) and gyro_hz is not None and abs(gyro_hz - 100) < 5 and not packets
        if scans:
            (args.output/'last_scan.json').write_text(json.dumps(dict(angle_min=scans[-1].angle_min,
                angle_increment=scans[-1].angle_increment, ranges=[v if math.isfinite(v) else None for v in scans[-1].ranges])))
            result['instantaneous_scan_time_increment'] = scans[-1].time_increment
            result['range_count'] = len(scans[-1].ranges)
            result['remaining_finite_returns'] = sum(math.isfinite(v) for v in scans[-1].ranges)
            if args.check_visibility:
                truth = json.loads(args.world.with_suffix('.truth.json').read_text())
                visibility = object_return_counts(scans[-1], truth)
                result['scan_visibility'] = visibility
                result['passed'] = result['passed'] and all(v >= 2 for v in visibility['obstacles'].values()) and not any(visibility['stations'].values())
            if args.check_wheels:
                truth = json.loads(args.world.with_suffix('.truth.json').read_text())
                observed = object_return_counts(scans[-1], truth)
                expected = unblocked_obstacle_beams(truth)
                wheel_check = {'mode': truth['car_model']['self_occlusion_mode'],
                    'raw_self_returns': self_return_count(raw_scans[-1], truth) if raw_scans else 0,
                    'filtered_self_returns': self_return_count(scans[-1], truth),
                    'expected_unblocked_cylinder_beams': expected, 'observed': observed}
                result['wheel_visibility'] = wheel_check
                valid = wheel_check['mode'] == 'wheels' and wheel_check['raw_self_returns'] > 0 and wheel_check['filtered_self_returns'] == 0
                valid = valid and not any(observed['stations'].values())
                valid = valid and all((observed['obstacles'][name] == 0 if beams == 0 else observed['obstacles'][name] > 0) for name, beams in expected.items())
                result['passed'] = result['passed'] and valid
        (args.output / 'result.json').write_text(json.dumps(result, indent=2))
        if maps:
            grid = maps[-1]
            (args.output / 'map.json').write_text(json.dumps(dict(width=grid.info.width, height=grid.info.height,
                resolution=grid.info.resolution, origin=[grid.info.origin.position.x, grid.info.origin.position.y], data=list(grid.data))))
        print(json.dumps(result, indent=2), flush=True)
        if not result['passed']:
            raise RuntimeError('Gazebo SLAM acceptance failed')
    finally:
        for process in reversed(processes):
            stop_process(process)
        for handle in handles:
            handle.close()
        for subscription in subscriptions:
            node.destroy_subscription(subscription)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
