# Purpose: verify bounded Gazebo-to-ROS scan delivery and save evidence, then stop its processes.
import argparse
import json
import math
import os
from pathlib import Path
import signal
import shutil
import subprocess
import time
import sys
from c1_profile import evaluate_scan

import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


def stop_process(process):
    """Stop the process group created for process, escalating only within that group."""
    if process.poll() is not None:
        return
    for sig, seconds in [(signal.SIGINT, 8), (signal.SIGTERM, 4), (signal.SIGKILL, 4)]:
        try:
            os.killpg(process.pid, sig)
            process.wait(timeout=seconds)
            return
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            continue


def main():
    """Read world/evidence paths; require valid scan delivery and check the known center ray."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--world', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--gui', action='store_true', help='Also require the Gazebo window to stay alive')
    parser.add_argument('--duration', type=float, default=30, help='Minimum observation time in wall seconds')
    args = parser.parse_args()
    if not math.isfinite(args.duration) or not 1 <= args.duration <= 120:
        parser.error('Duration must be between 1 and 120 seconds')
    args.output.mkdir(parents=True, exist_ok=True)
    truth = json.loads(args.world.with_suffix('.truth.json').read_text())
    profile = truth['sensor_profile']
    processes = []
    logs = []
    received = []
    arrival_times = []
    node = None
    rclpy.init()
    try:
        commands = [
            ('gazebo', ['gz', 'sim', '-s', '-r', '-v', '3', str(args.world)]),
            ('bridge', ['ros2', 'run', 'ros_gz_bridge', 'parameter_bridge',
                        '/simulation/lidar/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
                        '--ros-args', '-r', '/simulation/lidar/scan:=/scan_raw']),
            ('c1_timing', [sys.executable, str(Path(__file__).with_name('c1_scan_bridge.py')),
                           '--world', str(args.world)])]
        if args.gui:
            commands.append(('gui', ['gz', 'sim', '-g', '-v', '3']))
        for name, command in commands:
            log = (args.output / f'{name}.log').open('w')
            logs.append(log)
            processes.append(subprocess.Popen(command, stdout=log, stderr=log, start_new_session=True))
        node = rclpy.create_node('gongchuang_lidar_environment_check')
        def record_scan(message):
            """Record one LaserScan message and its local monotonic arrival time for throughput measurement."""
            received.append(message)
            arrival_times.append(time.monotonic())

        subscription = node.create_subscription(LaserScan, '/scan', record_scan, qos_profile_sensor_data)
        started = time.monotonic()
        deadline = started + args.duration + 60
        while time.monotonic() < deadline:
            if any(process.poll() is not None for process in processes):
                raise RuntimeError('Gazebo or bridge exited; inspect evidence logs')
            rclpy.spin_once(node, timeout_sec=0.2)
            if len(received) >= 20 and time.monotonic() - started >= args.duration:
                break
        if len(received) < 20:
            raise RuntimeError(f'Expected 20 scans; received {len(received)}')
        fatal_graphics = ['Failed to create OpenGL context', 'D3D12: Removing Device',
                          'Failed to create dummy context', 'RenderingAPIException']
        if args.gui:
            gui_text = (args.output / 'gui.log').read_text(errors='replace')
            if any(message in gui_text for message in fatal_graphics):
                raise RuntimeError('GUI graphics failure detected; inspect gui.log')
        screenshot = None
        if args.gui:
            screenshot_dir = args.output.resolve() / f'screenshot_{time.monotonic_ns()}'
            screenshot_dir.mkdir()
            request = subprocess.run([
                'gz', 'service', '-s', '/gui/screenshot', '--reqtype', 'gz.msgs.StringMsg',
                '--reptype', 'gz.msgs.Boolean', '--timeout', '5000',
                '--req', 'data: ' + json.dumps(str(screenshot_dir))],
                capture_output=True, text=True, timeout=8)
            (args.output / 'screenshot_request.log').write_text(request.stdout + request.stderr)
            deadline = time.monotonic() + 10
            while not list(screenshot_dir.glob('*.png')) and time.monotonic() < deadline:
                rclpy.spin_once(node, timeout_sec=0.2)
            pictures = list(screenshot_dir.glob('*.png'))
            if request.returncode != 0 or not pictures:
                raise RuntimeError('GUI did not save a rendered scene screenshot')
            # Normalize the timestamp filename for convenient Windows links.
            screenshot_path = args.output.resolve() / 'scene.png'
            shutil.copyfile(pictures[0], screenshot_path)
            screenshot = str(screenshot_path)
        scan = received[-1]
        finite = [value for value in scan.ranges if math.isfinite(value)]
        if len(scan.ranges) != profile['samples'] or not finite:
            raise RuntimeError('Scan sample count or finite returns invalid')
        if not math.isclose(scan.angle_increment, profile['angle_increment_rad'], rel_tol=1e-5):
            raise RuntimeError('C1 angular sampling mismatch')
        if not math.isclose(scan.scan_time, 1 / profile['rate_hz'], rel_tol=1e-5):
            raise RuntimeError('C1 scan period mismatch')
        if not math.isclose(scan.time_increment, 1 / profile['sample_rate_hz'], rel_tol=1e-5):
            raise RuntimeError('C1 point period mismatch')
        # Default fixture: lidar at (0.3,1.2), a 25 mm-radius cylinder at (1.2,1.2).
        index = round(-scan.angle_min / scan.angle_increment)
        center_ray = scan.ranges[index]
        if not math.isfinite(center_ray) or abs(center_ray - 0.875) > 0.01:
            raise RuntimeError(f'Default fixture center ray {center_ray} differs from 0.875 m')
        first = received[0].header.stamp
        last = received[-1].header.stamp
        elapsed = (last.sec - first.sec) + (last.nanosec - first.nanosec) / 1e9
        if elapsed <= 0:
            raise RuntimeError('Scan simulation timestamps did not advance')
        wall_elapsed = arrival_times[-1] - arrival_times[0]
        algorithm = evaluate_scan(scan.ranges, scan.angle_min, scan.angle_increment, profile)
        if (algorithm['protocol_nodes'] != profile['samples']
                or algorithm['protocol_dropped_bytes'] != 0
                or algorithm['revolution_start_flags'] != 1):
            raise RuntimeError('Project C1 Standard parser compatibility failed')
        expected_obstacle = [item for item in algorithm['obstacles']
                             if abs(item['x_m'] - 0.875) < 0.04 and abs(item['y_m']) < 0.04]
        if not expected_obstacle:
            raise RuntimeError('Project clustering did not detect the known forward cylinder')
        car_check = None
        if 'car_model' in truth:
            predicted = truth['car_model']['expected_self_ranges_m']
            selected = [(actual, expected) for actual, expected in zip(scan.ranges, predicted)
                        if expected is not None and expected < 0.5]
            matches = sum(math.isfinite(actual) and abs(actual - expected) <= 0.015
                          for actual, expected in selected)
            car_check = {'expected_blocked_rays': len(selected), 'matching_rays': matches,
                         'match_fraction': matches / len(selected) if selected else 0,
                         'tolerance_m': 0.015,
                         'pose_status': truth['car_model']['sensor_pose_status']}
            if len(selected) < 10 or car_check['match_fraction'] < 0.9:
                raise RuntimeError(f'Vehicle occlusion check failed: {car_check}')
        result = {'status': 'pass', 'scans_received': len(received),
                  'samples_per_scan': len(scan.ranges), 'frame_id': scan.header.frame_id,
                  'simulated_rate_hz': (len(received) - 1) / elapsed,
                  'wall_receive_rate_hz': (len(received) - 1) / wall_elapsed,
                  'scan_timestamp_to_wall_ratio': elapsed / wall_elapsed,
                  'performance_interval_wall_s': wall_elapsed,
                  'finite_returns': len(finite), 'center_ray_m': center_ray,
                  'expected_center_ray_m': 0.875,
                  'sensor_profile': profile,
                  'scan_time_s': scan.scan_time, 'time_increment_s': scan.time_increment,
                  'angle_increment_deg': math.degrees(scan.angle_increment),
                  'project_parser_and_clustering': algorithm,
                  'car_occlusion_check': car_check,
                  'gui_requested': args.gui,
                  'observation_seconds': time.monotonic() - started,
                  'graphics_driver': os.environ.get('GALLIUM_DRIVER', 'auto'),
                  'screenshot': screenshot,
                  'algorithm_status': 'Standard_parser_and_clustering_fixture_passed_mapping_not_evaluated'}
        (args.output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        (args.output / 'scan.json').write_text(json.dumps({
            'angle_min': scan.angle_min, 'angle_increment': scan.angle_increment,
            'angle_max': scan.angle_max, 'scan_time': scan.scan_time,
            'time_increment': scan.time_increment,
            'range_min': scan.range_min, 'range_max': scan.range_max,
            'ranges_m': [value if math.isfinite(value) else None for value in scan.ranges]}, indent=2) + '\n')
        print(json.dumps(result), flush=True)
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.shutdown()
        for process in reversed(processes):
            stop_process(process)
        for log in logs:
            log.close()


if __name__ == '__main__':
    main()
