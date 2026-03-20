import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.substitutions import LaunchConfiguration, PythonExpression, EnvironmentVariable
from launch_ros.actions import Node, PushRosNamespace


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            'uav_name',
            default_value=EnvironmentVariable('UAV_NAME', default_value=''),
        ),
        DeclareLaunchArgument('camera_name', default_value='siyi_a8'),
        DeclareLaunchArgument('camera_frame', default_value='rtsp_camera_link'),
        DeclareLaunchArgument('image_raw_topic', default_value='image_raw'),
        DeclareLaunchArgument('camera_info_topic', default_value='camera_info'),

        DeclareLaunchArgument('hostname', default_value='192.168.144.25'),
        DeclareLaunchArgument('port', default_value='8554'),
        DeclareLaunchArgument('stream', default_value='main.264'),

        GroupAction([
            PushRosNamespace(LaunchConfiguration('uav_name')),
            PushRosNamespace(LaunchConfiguration('camera_name')),
            Node(
                package='rtsp_to_ros2',
                executable='rtsp_to_ros2_node',
                name='siyi_a8',
                output='screen',
                parameters=[{
                    'rtsp_resource': PythonExpression([
                        "'rtsp://'",  " + ",
                        "str('", LaunchConfiguration('hostname'), "') + ':' + ",
                        "str('", LaunchConfiguration('port'), "') + '/' + ",
                        "str('", LaunchConfiguration('stream'), "')",
                    ]),
                    'camera_name': LaunchConfiguration('camera_name'),
                    'camera_frame': LaunchConfiguration('camera_frame'),
                    'image_raw_topic': LaunchConfiguration('image_raw_topic'),
                    'camera_info_topic': LaunchConfiguration('camera_info_topic'),
                }],
            ),
        ]),
    ])
