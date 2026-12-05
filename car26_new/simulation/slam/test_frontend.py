# Purpose: ROS boundary test with an explicitly injected pose stub, checking class mismatch, verified anchor packets and stale-pose shutdown.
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
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Int8


def board_scan(with_board=True):
    """Generate independent stationary room rays; with_board controls whether the close reference board is observable."""
    body = [2.12, 2.13, math.pi]
    sensor = [body[0] - .1058135619, body[1] + .0232093486]
    segments = np.asarray([[[0, 0], [3, 0]], [[3, 0], [3, 3]], [[3, 3], [0, 3]], [[0, 3], [0, 0]],
                           [[2.3985, 1.0515], [2.3985, 1.3485]]])
    if not with_board:
        segments = segments[:-1]
    start = segments[:, 0] - sensor
    edges = segments[:, 1] - segments[:, 0]
    ranges = []
    for angle in -math.pi + np.arange(500) * 2 * math.pi / 500 + body[2]:
        dx, dy = math.cos(angle), math.sin(angle)
        den = dx * edges[:, 1] - dy * edges[:, 0]
        den = np.where(np.abs(den) < 1e-12, np.nan, den)
        distance = (start[:, 0] * edges[:, 1] - start[:, 1] * edges[:, 0]) / den
        u = (start[:, 0] * dy - start[:, 1] * dx) / den
        valid = distance[(distance >= .05) & (u >= 0) & (u <= 1)]
        ranges.append(float(valid.min()) if len(valid) else float('inf'))
    return ranges


def main():
    """Start only the frontend in isolated domain 87 with test-verified geometry; save assertions and clean up the injected test session."""
    output = Path(sys.argv[1]); output.mkdir(parents=True, exist_ok=True)
    parameters = output / 'test-only.yaml'
    parameters.write_text(json.dumps({'car26_planar_frontend': {'ros__parameters': {
        'use_sim_time': False, 'start_class': 2, 'anchor_geometry_confirmed': True,
        'laser_extrinsic': [.1058135619, -.0232093486, .0176185261], 'self_ranges': [-1.] * 500}}}))
    handle = (output / 'frontend.log').open('w')
    process = subprocess.Popen(['ros2', 'run', 'car26_slam', 'planar_frontend', '--ros-args', '--params-file', str(parameters)], stdout=handle, stderr=handle, start_new_session=True)
    rclpy.init(); node = rclpy.create_node('frontend_injected_pose_boundary_test')
    scan_pub = node.create_publisher(LaserScan, '/scan', qos_profile_sensor_data)
    pose_pub = node.create_publisher(PoseStamped, '/tracked_pose', 10)
    start_pub = node.create_publisher(Int8, '/car26/start_class', 10)
    packets = []
    subscription = node.create_subscription(Vector3, '/car26/pose_xy_yaw', packets.append, 10)
    ranges, no_board_ranges = board_scan(), board_scan(False)

    def feed(seconds, poses=True, see_board=True, pose_x=0.):
        """Publish for seconds; poses and see_board control valid inputs, and pose_x injects a local-map correction for jump rejection."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            stamp = node.get_clock().now().to_msg()
            scan = LaserScan();scan.header.stamp = stamp;scan.header.frame_id = 'laser'
            scan.angle_min = -math.pi;scan.angle_max = math.pi - 2 * math.pi / 500;scan.angle_increment = 2 * math.pi / 500
            scan.range_min = .05;scan.range_max = 12.;scan.scan_time = .1;scan.ranges = ranges if see_board else no_board_ranges
            scan_pub.publish(scan)
            end = time.monotonic() + .025
            while time.monotonic() < end:
                rclpy.spin_once(node, timeout_sec=.005)
            if poses:
                pose = PoseStamped();pose.header.stamp = stamp;pose.header.frame_id = 'slam_map';pose.pose.orientation.w = 1.
                pose.pose.position.x = pose_x
                pose_pub.publish(pose)
            end = time.monotonic() + .075
            while time.monotonic() < end:
                rclpy.spin_once(node, timeout_sec=.005)
            if process.poll() is not None:
                raise RuntimeError('Frontend exited')

    try:
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.05)
        feed(1.5)
        mismatch_count = len(packets)
        message = Int8();message.data = 1;start_pub.publish(message)
        feed(2.5)
        verified_count = len(packets)
        feed(.4, pose_x=.3)
        after_jump_grace = len(packets)
        feed(.5, pose_x=.3)
        jump_extra = len(packets) - after_jump_grace
        feed(.8)
        feed(.8, see_board=False)
        after_reference_grace = len(packets)
        feed(.6, see_board=False)
        reference_loss_extra = len(packets) - after_reference_grace
        feed(.8)
        recovered_count = len(packets) - after_reference_grace
        feed(.8, poses=False)
        after_grace = len(packets)
        feed(.6, poses=False)
        stale_extra = len(packets) - after_grace
        error = max((math.hypot(p.x - 2.12, p.y - 2.13) for p in packets), default=None)
        yaw_error = max((abs(math.atan2(math.sin(math.radians(p.z) - math.pi), math.cos(math.radians(p.z) - math.pi))) * 180 / math.pi for p in packets), default=None)
        result = dict(test='frontend_only_injected_pose_stub_not_SLAM_accuracy', mismatch_packet_count=mismatch_count,
                      verified_packet_count=verified_count, packets_after_reference_loss=reference_loss_extra,
                      packets_after_inconsistent_pose_jump=jump_extra,
                      recovered_packet_count=recovered_count, packets_after_stale=stale_extra, maximum_anchor_position_error_m=error,
                      maximum_anchor_yaw_error_deg=yaw_error, packet_fields=['x_m', 'y_m', 'yaw_deg_ccw'])
        result['passed'] = mismatch_count == 0 and verified_count >= 5 and jump_extra == 0 and reference_loss_extra == 0 and recovered_count >= 5 and stale_extra == 0 and error < .03 and yaw_error < 3
        (output / 'result.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2), flush=True)
        if not result['passed']:
            raise RuntimeError('Frontend boundary test failed')
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=8)
        handle.close();node.destroy_subscription(subscription);node.destroy_node();rclpy.shutdown()


if __name__ == '__main__':
    main()
