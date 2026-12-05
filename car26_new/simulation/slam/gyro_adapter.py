# Purpose: expose only relative body-Z yaw and Z rate from the Gazebo sensor; never pass simulator world position into SLAM.
import math
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu
from car26_slam.msg import GyroSample


def main():
    """Bridge /gyro/sim_raw to normalized /gyro/z using a startup-relative yaw; real hardware needs its own calibrated adapter."""
    rclpy.init()
    node = rclpy.create_node('simulated_hwt101_axis_adapter')
    publisher = node.create_publisher(GyroSample, '/gyro/z', qos_profile_sensor_data)
    first_yaw = None

    def sample(raw):
        """Discard unavailable channels of Imu raw and publish its timestamped, normalized single-Z observations."""
        nonlocal first_yaw
        q = raw.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        if first_yaw is None:
            first_yaw = yaw
        message = GyroSample()
        message.header.stamp = raw.header.stamp
        message.header.frame_id = 'base_link'
        message.yaw_rad = math.atan2(math.sin(yaw - first_yaw), math.cos(yaw - first_yaw))
        message.angular_velocity_rad_s = raw.angular_velocity.z
        message.yaw_valid = math.isfinite(message.yaw_rad)
        message.rate_valid = math.isfinite(message.angular_velocity_rad_s)
        publisher.publish(message)

    subscription = node.create_subscription(Imu, '/gyro/sim_raw', sample, qos_profile_sensor_data)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_subscription(subscription)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
