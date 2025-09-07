from setuptools import setup

package_name = 'xdrive_control'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/xdrive_node.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='user',
    maintainer_email='user@example.com',
    description='ROS 2 node to control an X-drive base using a PCA9685 over I2C.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'xdrive_node = xdrive_control.xdrive_node:main',
        ],
    },
)
