from setuptools import setup
import os
from glob import glob

package_name = 'rtsp_to_ros2'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Daniel Hert',
    maintainer_email='hert@fly4future.com',
    description='RTSP camera stream to ROS2 image topics',
    license='MIT',
    entry_points={
        'console_scripts': [
            'rtsp_to_ros2_node = rtsp_to_ros2.rtsp_to_ros2_node:main',
        ],
    },
)
