from __future__ import annotations

import math
from typing import Optional

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Joy

from .drivebase import XDrive


class XDriveNode(Node):
    def __init__(self) -> None:
        super().__init__('xdrive')
        # Parameters
        self.declare_parameter('pwm_frequency_hz', 1000)
        self.declare_parameter('enable_hw', True)
        self.declare_parameter('max_percent', 40)
        self.declare_parameter('deadband', 2)
        self.declare_parameter('i2c_bus', 1)
        self.declare_parameter('topic_cmd_vel', '/cmd_vel')
        self.declare_parameter('topic_joy', '/joy')
        self.declare_parameter('use_joy', False)
        self.declare_parameter('joy_axis_linear_x', 1)    # Left stick Y
        self.declare_parameter('joy_axis_linear_y', 0)    # Left stick X
        self.declare_parameter('joy_axis_angular_z', 2)   # Right stick X
        self.declare_parameter('joy_scale_linear', 100.0)
        self.declare_parameter('joy_scale_angular', 100.0)

        pwm_freq = int(self.get_parameter('pwm_frequency_hz').value)
        enable_hw = bool(self.get_parameter('enable_hw').value)
        max_percent = int(self.get_parameter('max_percent').value)
        deadband = int(self.get_parameter('deadband').value)
        i2c_bus = int(self.get_parameter('i2c_bus').value)

        try:
            self.drive = XDrive(
                initialize_hw=enable_hw,
                pwm_frequency_hz=pwm_freq,
                i2c_bus=i2c_bus,
                max_percent=max_percent,
                deadband=deadband,
            )
        except Exception as e:
            self.get_logger().error(f"Failed to init XDrive: {e}")
            raise

        topic_cmd_vel = self.get_parameter('topic_cmd_vel').value
        self.cmd_vel_sub = self.create_subscription(Twist, topic_cmd_vel, self.on_cmd_vel, 10)

        self.use_joy = bool(self.get_parameter('use_joy').value)
        if self.use_joy:
            topic_joy = self.get_parameter('topic_joy').value
            self.joy_axis_linear_x = int(self.get_parameter('joy_axis_linear_x').value)
            self.joy_axis_linear_y = int(self.get_parameter('joy_axis_linear_y').value)
            self.joy_axis_angular_z = int(self.get_parameter('joy_axis_angular_z').value)
            self.joy_scale_linear = float(self.get_parameter('joy_scale_linear').value)
            self.joy_scale_angular = float(self.get_parameter('joy_scale_angular').value)
            self.joy_sub = self.create_subscription(Joy, topic_joy, self.on_joy, 10)
        else:
            self.joy_sub = None

        # Safety: stop if no command for some time
        self.timeout_sec = 0.5
        self.last_cmd_time = self.get_clock().now()
        self.timer = self.create_timer(0.05, self.on_timer)

        self.get_logger().info('xdrive node initialized')

    def on_timer(self) -> None:
        if (self.get_clock().now() - self.last_cmd_time).nanoseconds > self.timeout_sec * 1e9:
            self.drive.all_stop()

    def on_cmd_vel(self, msg: Twist) -> None:
        # Map geometry_msgs/Twist to percentage [-100..100]
        # Assuming linear.x forward/back, linear.y left/right (strafe), angular.z yaw
        # Scale meters/sec and rad/sec into percentages via params or simple clamp
        # Here we assume msg values already in [-1..1] and scale to percent.
        x = max(-1.0, min(1.0, msg.linear.y)) * 100.0  # strafe
        y = max(-1.0, min(1.0, msg.linear.x)) * 100.0  # forward
        heading = max(-1.0, min(1.0, msg.angular.z)) * 100.0
        self.drive.drive(x, y, heading)
        self.last_cmd_time = self.get_clock().now()

    def on_joy(self, msg: Joy) -> None:
        def get_axis(axes, idx, default=0.0):
            try:
                return float(axes[idx])
            except Exception:
                return default

        lx = get_axis(msg.axes, self.joy_axis_linear_x)
        ly = get_axis(msg.axes, self.joy_axis_linear_y)
        az = get_axis(msg.axes, self.joy_axis_angular_z)

        # Log raw joystick inputs
        self.get_logger().info(f'Joy Input - X axis: {lx:.2f}, Y axis: {ly:.2f}, Angular Z: {az:.2f}')

        x = max(-1.0, min(1.0, -ly)) * self.joy_scale_linear  # strafe on left stick horizontal (inverted)
        y = max(-1.0, min(1.0, lx)) * self.joy_scale_linear    # forward on left stick vertical
        heading = max(-1.0, min(1.0, az)) * self.joy_scale_angular

        # Log calculated drive commands
        self.get_logger().info(f'Drive Commands - Strafe: {x:.2f}%, Forward: {y:.2f}%, Rotation: {heading:.2f}%')
        self.drive.drive(x, y, heading)
        self.last_cmd_time = self.get_clock().now()

    def destroy_node(self) -> bool:
        try:
            self.drive.all_stop()
            self.drive.cleanup()
        except Exception as e:
            self.get_logger().warn(f"cleanup error: {e}")
        return super().destroy_node()


def main(args: Optional[list[str]] = None) -> None:
    rclpy.init(args=args)
    node = XDriveNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
