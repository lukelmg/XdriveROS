from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='xdrive_control',
            executable='xdrive_node',
            name='xdrive',
            output='screen',
            parameters=[{
                'pwm_frequency_hz': 1000,
                'enable_hw': True,
                'max_percent': 40,
                'deadband': 2,
                'topic_cmd_vel': '/cmd_vel',
                'topic_joy': '/joy',
                'use_joy': False,
                'joy_axis_linear_x': 1,   # left stick vertical
                'joy_axis_linear_y': 0,   # left stick horizontal (strafe)
                'joy_axis_angular_z': 3,  # right stick horizontal
                'joy_scale_linear': 100.0,
                'joy_scale_angular': 100.0,
            }]
        )
    ])
