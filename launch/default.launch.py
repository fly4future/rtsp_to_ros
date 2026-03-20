from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node, PushRosNamespace


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('camera_name', default_value='rtsp_camera'),
        DeclareLaunchArgument('camera_frame', default_value='rtsp_camera_link'),
        DeclareLaunchArgument('image_raw_topic', default_value='image_raw'),
        DeclareLaunchArgument('camera_info_topic', default_value='camera_info'),

        DeclareLaunchArgument('hostname', description='hostname or IP of the rtsp camera'),
        DeclareLaunchArgument('username', description='username for the rtsp camera'),
        DeclareLaunchArgument('password', description='password for the rtsp camera'),
        DeclareLaunchArgument('port', default_value='554'),
        DeclareLaunchArgument('stream', description='name of the video stream'),

        GroupAction([
            PushRosNamespace(LaunchConfiguration('camera_name')),
            Node(
                package='rtsp_to_ros2',
                executable='rtsp_to_ros2_node',
                name='rtsp_to_ros2',
                output='screen',
                parameters=[{
                    'rtsp_resource': PythonExpression([
                        "'rtsp://'", " + ",
                        "str('", LaunchConfiguration('username'), "') + ':' + ",
                        "str('", LaunchConfiguration('password'), "') + '@' + ",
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
