# Purpose: bounded independent moving-room replay, verifying actual Cartographer mapping and withheld uninitialized MCU output.
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import numpy as np
import rclpy
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import PoseStamped, Vector3
from nav_msgs.msg import OccupancyGrid
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from car26_slam.msg import GyroSample


def trajectory(t):
    """Return independent body ground truth at relative seconds t; remain still for DDS startup then move in a 12-second loop."""
    phase = max(0, min(12, t - 3)) * 2 * math.pi / 12
    return (1.20 + 0.32 * math.sin(phase), 1.10 + 0.18 * (1 - math.cos(phase)), 0.30 * math.sin(phase))


def ranges_for(pose, extrinsic):
    """Raycast 500 lidar rays against independent asymmetric test-room segments using body pose and laser extrinsic."""
    x, y, yaw = pose
    lx = x + math.cos(yaw) * extrinsic[0] - math.sin(yaw) * extrinsic[1]
    ly = y + math.sin(yaw) * extrinsic[0] + math.cos(yaw) * extrinsic[1]
    segments = np.asarray([[[0, 0], [3, 0]], [[3, 0], [3, 2.7]], [[3, 2.7], [0, 2.7]], [[0, 2.7], [0, 0]],
                           [[.5, 1.9], [1.1, 1.9]], [[2, .3], [2, .7]]])
    start = segments[:, 0] - [lx, ly]
    edges = segments[:, 1] - segments[:, 0]
    result = []
    for angle in -math.pi + np.arange(500) * 2 * math.pi / 500 + yaw:
        dx, dy = math.cos(angle), math.sin(angle)
        den = dx * edges[:, 1] - dy * edges[:, 0]
        den = np.where(np.abs(den) < 1e-12, np.nan, den)
        distance = (start[:, 0] * edges[:, 1] - start[:, 1] * edges[:, 0]) / den
        u = (start[:, 0] * dy - start[:, 1] * dx) / den
        valid = distance[(distance >= .05) & (u >= 0) & (u <= 1)]
        result.append(float(valid.min()) if len(valid) else float('inf'))
    return result


def main():
    """Launch isolated SLAM and publish sensor-only replay; save trajectory errors and mapping/output counts then clean up."""
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    extrinsic = [.1058135619, -.0232093486, .0176185261]
    robot = output / 'test.robot.json'
    robot.write_text(json.dumps(dict(sensor_position_body_m=extrinsic, samples=500, self_ranges_m=[None] * 500)))
    log = (output / 'runner.log').open('w')
    process = subprocess.Popen([sys.executable, str(Path(__file__).with_name('run_slam.py')), '--robot', str(robot), '--without-clock-bridge', '--log-dir', str(output / 'nodes')], stdout=log, stderr=log, start_new_session=True)
    rclpy.init()
    node = rclpy.create_node('slam_independent_replay')
    scan_pub = node.create_publisher(LaserScan, '/scan', qos_profile_sensor_data)
    gyro_pub = node.create_publisher(GyroSample, '/gyro/z', qos_profile_sensor_data)
    clock_pub = node.create_publisher(Clock, '/clock', 10)
    poses, maps, packets = [], [], []
    subscriptions = [node.create_subscription(PoseStamped, '/slam/local_pose', poses.append, 10),
                     node.create_subscription(OccupancyGrid, '/map', maps.append, 10),
                     node.create_subscription(Vector3, '/car26/pose_xy_yaw', packets.append, 10)]
    try:
        # Let all child ROS participants discover each other before advancing simulated time.
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.05)
        for step in range(1600):
            if process.poll() is not None:
                raise RuntimeError('SLAM child exited; inspect node logs')
            t = step * .01
            stamp = node.get_clock().now().to_msg()
            stamp.sec = 10 + step // 100
            stamp.nanosec = (step % 100) * 10000000
            clock = Clock(); clock.clock = stamp; clock_pub.publish(clock)
            p = trajectory(t)
            gyro = GyroSample(); gyro.header.stamp = stamp; gyro.header.frame_id = 'base_link'
            gyro.yaw_rad = p[2]; gyro.yaw_valid = True
            gyro.angular_velocity_rad_s = .30 * 2 * math.pi / 12 * math.cos(max(0, min(12, t - 3)) * 2 * math.pi / 12) if 3 < t < 15 else 0.
            gyro.rate_valid = True; gyro_pub.publish(gyro)
            if step % 10 == 0:
                scan = LaserScan(); scan.header.stamp = stamp; scan.header.frame_id = 'laser'
                scan.angle_min = -math.pi; scan.angle_max = math.pi - 2 * math.pi / 500
                scan.angle_increment = 2 * math.pi / 500; scan.range_min = .05; scan.range_max = 12.
                scan.scan_time = .1; scan.time_increment = 0.; scan.ranges = ranges_for(p, extrinsic)
                scan_pub.publish(scan)
            rclpy.spin_once(node, timeout_sec=.001)
            time.sleep(.009)
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.05)
        errors, yaw_errors = [], []
        for m in poses:
            t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9 - 10
            x, y, yaw = trajectory(t)
            q = m.pose.orientation
            estimated_yaw = math.atan2(2 * q.w * q.z, 1 - 2 * q.z * q.z)
            errors.append(math.hypot(m.pose.position.x - (x - 1.2), m.pose.position.y - (y - 1.1)))
            yaw_errors.append(abs(math.atan2(math.sin(estimated_yaw - yaw), math.cos(estimated_yaw - yaw))) * 180 / math.pi)
        occupied = max((sum(v >= 50 for v in m.data) for m in maps), default=0)
        result = dict(test='synthetic_room_not_competition_field_or_hardware', local_pose_count=len(poses), map_count=len(maps), occupied_cells=occupied,
                      mcu_packet_count=len(packets), position_rmse_m=float(np.sqrt(np.mean(np.square(errors)))) if errors else None,
                      max_position_error_m=max(errors, default=None), max_yaw_error_deg=max(yaw_errors, default=None))
        result['passed'] = len(poses) >= 80 and occupied >= 50 and not packets and result['max_position_error_m'] < .12 and result['max_yaw_error_deg'] < 6
        (output / 'result.json').write_text(json.dumps(result, indent=2))
        if maps:
            grid = maps[-1]
            (output / 'map.json').write_text(json.dumps(dict(width=grid.info.width, height=grid.info.height,
                resolution=grid.info.resolution, origin=[grid.info.origin.position.x, grid.info.origin.position.y], data=list(grid.data))))
        (output / 'local_poses.json').write_text(json.dumps([dict(t=m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, x=m.pose.position.x, y=m.pose.position.y) for m in poses]))
        print(json.dumps(result, indent=2), flush=True)
        if not result['passed']:
            raise RuntimeError('SLAM replay failed acceptance criteria')
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=12)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL); process.wait()
        log.close()
        for subscription in subscriptions:
            node.destroy_subscription(subscription)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
