# Purpose: normalized single Z-axis gyro data; no unavailable acceleration/roll/pitch are invented.
std_msgs/Header header
float64 yaw_rad
float64 angular_velocity_rad_s
bool yaw_valid
bool rate_valid
