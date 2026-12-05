# Purpose: publish C1 nominal acquisition timing while retaining ROS counterclockwise scan angles.
import argparse
import json
from pathlib import Path

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


def main():
    """Read --world's generated profile; normalize /scan_raw timing and publish /scan."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--world', type=Path, required=True)
    args = parser.parse_args()
    profile = json.loads(args.world.with_suffix('.truth.json').read_text())['sensor_profile']
    rclpy.init()
    node = rclpy.create_node('c1_simulated_scan_timing')
    publisher = node.create_publisher(LaserScan, '/scan', qos_profile_sensor_data)

    def publish(scan):
        """Set nominal C1 scan/point periods on scan; retain the original ranges and timestamps."""
        if len(scan.ranges) != profile['samples']:
            node.get_logger().error('Unexpected beam count; rejecting scan')
            return
        scan.scan_time = 1 / profile['rate_hz']
        scan.time_increment = 1 / profile['sample_rate_hz']
        scan.header.frame_id = 'laser'
        publisher.publish(scan)

    subscription = node.create_subscription(LaserScan, '/scan_raw', publish, qos_profile_sensor_data)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
