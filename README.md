Forked from: https://github.com/afdaniele/rtsp-ros-driver
Modified for MRS_UAV_System (ROS2 port)

# rtsp_to_ros2

A ROS2 package that reads frames from an RTSP video stream (e.g., IP Camera) and publishes them as [sensor_msgs/Image](https://docs.ros2.org/latest/api/sensor_msgs/msg/Image.html) ROS2 messages.

## Dependencies

- `rclpy`
- `sensor_msgs`
- `cv_bridge`
- `python3-opencv`
- `python3-yaml`

## Installation

Clone into your ROS2 workspace and build:

```bash
cd ~/ros2_ws/src
git clone <repo_url> -b ros2
cd ~/ros2_ws
colcon build --packages-select rtsp_to_ros2
source install/setup.bash
```

## Configuration

`rtsp_to_ros2` implements a camera info manager that can handle camera calibration files. Calibration files are stored in `$ROS_HOME/camera_info/` (defaults to `~/.ros/camera_info/`).

## Usage

### Default launch (with authentication)

```bash
ros2 launch rtsp_to_ros2 default.launch.py hostname:=<IP> username:=<user> password:=<pass> stream:=<stream_name>
```

### SIYI A8 camera

```bash
ros2 launch rtsp_to_ros2 siyi_a8.launch.py
```

This uses preconfigured defaults for the SIYI A8 (`192.168.144.25:8554/main.264`). It also supports a `uav_name` argument (defaults to `$UAV_NAME` env variable) for namespacing.

## Launch Arguments

### default.launch.py

| Argument | Type | Default | Description |
|---|---|---|---|
| `hostname` | string | *required* | Hostname or IP of the RTSP camera |
| `username` | string | *required* | Username for the RTSP camera |
| `password` | string | *required* | Password for the RTSP camera |
| `stream` | string | *required* | Name of the video stream |
| `port` | int | `554` | Port of the RTSP camera |
| `camera_name` | string | `rtsp_camera` | Namespace of the camera |
| `camera_frame` | string | `rtsp_camera_link` | Name of the camera reference frame |
| `image_raw_topic` | string | `image_raw` | Output image topic name |
| `camera_info_topic` | string | `camera_info` | Output camera info topic name |

### siyi_a8.launch.py

| Argument | Type | Default | Description |
|---|---|---|---|
| `uav_name` | string | `$UAV_NAME` | UAV namespace |
| `hostname` | string | `192.168.144.25` | Camera IP |
| `port` | int | `8554` | Camera port |
| `stream` | string | `main.264` | Stream name |
| `camera_name` | string | `siyi_a8` | Namespace of the camera |
| `camera_frame` | string | `rtsp_camera_link` | Camera reference frame |
| `image_raw_topic` | string | `image_raw` | Output image topic name |
| `camera_info_topic` | string | `camera_info` | Output camera info topic name |

## Node: rtsp_to_ros2_node

### Published Topics

| Topic | Type | Description |
|---|---|---|
| `<camera_name>/image_raw` | `sensor_msgs/msg/Image` | Raw image stream |
| `<camera_name>/camera_info` | `sensor_msgs/msg/CameraInfo` | Camera metadata |

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `rtsp_resource` | string | *required* | Full RTSP URL |
| `camera_name` | string | `rtsp_camera` | Namespace of the camera |
| `camera_frame` | string | `rtsp_camera_link` | Camera reference frame |
| `image_raw_topic` | string | `image_raw` | Output image topic name |
| `camera_info_topic` | string | `camera_info` | Output camera info topic name |
| `verbose` | bool | `false` | Print streaming frequency |
| `async_info_publisher` | bool | `false` | Publish camera info on a separate timer |
| `async_info_publisher_freq` | float | `30.0` | Frequency (Hz) for async camera info publishing |
