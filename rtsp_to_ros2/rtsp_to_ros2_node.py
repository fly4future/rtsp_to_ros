#!/usr/bin/env python3

import sys
import time

import rclpy
from rclpy.node import Node
import cv2
from cv_bridge import CvBridge
from sensor_msgs.msg import Image, CameraInfo

from rtsp_to_ros2.camera_info_manager import CameraInfoManager


class RtspToRos2Node(Node):

    def __init__(self):
        super().__init__('rtsp_to_ros2')

        # Declare parameters
        self.declare_parameter('rtsp_resource', '')
        self.declare_parameter('camera_name', 'rtsp_camera')
        self.declare_parameter('camera_frame', 'rtsp_camera_link')
        self.declare_parameter('image_raw_topic', 'image_raw')
        self.declare_parameter('camera_info_topic', 'camera_info')
        self.declare_parameter('verbose', False)
        self.declare_parameter('async_info_publisher', False)
        self.declare_parameter('async_info_publisher_freq', 30.0)

        # Get parameters
        self.resource = self.get_parameter('rtsp_resource').value
        self.camera_name = self.get_parameter('camera_name').value
        self.camera_frame = self.get_parameter('camera_frame').value
        image_raw_topic = self.get_parameter('image_raw_topic').value
        camera_info_topic = self.get_parameter('camera_info_topic').value
        self.verbose = self.get_parameter('verbose').value
        self.async_info_publisher = self.get_parameter('async_info_publisher').value
        self.async_info_publisher_freq = self.get_parameter('async_info_publisher_freq').value

        if not self.resource:
            self.get_logger().error('rtsp_resource parameter is required')
            sys.exit(1)

        # Open RTSP stream
        self.get_logger().info(f'Trying to open RTSP resource: {self.resource}')
        self.cap = cv2.VideoCapture(self.resource)
        if not self.cap.isOpened():
            self.get_logger().error(f'Error opening resource `{self.resource}`. Please check.')
            sys.exit(1)
        self.get_logger().info('Resource successfully opened')

        # Create publishers
        self.image_pub = self.create_publisher(Image, image_raw_topic, 1)
        self.camera_info_pub = self.create_publisher(CameraInfo, camera_info_topic, 1)

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Initialize Camera Info Manager
        self.camera_info_manager = CameraInfoManager(
            node=self, cname=self.camera_name, namespace=self.camera_name + '/')
        self.camera_info_manager.loadCameraInfo()
        if not self.camera_info_manager.isCalibrated():
            self.get_logger().warn('No calibration found for the current camera')

        # If async_info_publisher, create a timer for it
        if self.async_info_publisher:
            period = 1.0 / self.async_info_publisher_freq
            self.create_timer(period, self.async_camera_info_callback)

        # Frequency tracking
        self.last_t = time.time()
        self.last_print_t = time.time()
        self.t_buffer = []

        # Create timer for frame capture (run as fast as possible)
        self.create_timer(0.001, self.capture_frame)
        self.get_logger().info('Correctly opened resource, starting to publish feed.')

    def async_camera_info_callback(self):
        camera_info_msg = self.camera_info_manager.getCameraInfo()
        camera_info_msg.header.frame_id = self.camera_frame
        camera_info_msg.header.stamp = self.get_clock().now().to_msg()
        self.camera_info_pub.publish(camera_info_msg)

    def capture_frame(self):
        rval, cv_image = self.cap.read()
        if not rval:
            self.get_logger().warn('Failed to read frame from RTSP stream')
            return

        now = self.get_clock().now().to_msg()

        # Convert and publish image
        image_msg = self.bridge.cv2_to_imgmsg(cv_image, encoding='bgr8')
        image_msg.header.frame_id = self.camera_frame
        image_msg.header.stamp = now
        self.image_pub.publish(image_msg)

        # Publish camera info synchronously
        if not self.async_info_publisher:
            camera_info_msg = self.camera_info_manager.getCameraInfo()
            camera_info_msg.header.frame_id = self.camera_frame
            camera_info_msg.header.stamp = now
            self.camera_info_pub.publish(camera_info_msg)

        # Compute frequency
        cur_t = time.time()
        self.t_buffer.append(cur_t - self.last_t)

        if cur_t - self.last_print_t > 1:
            wait_avg_sec = sum(self.t_buffer) / len(self.t_buffer)
            hz = 1.0 / wait_avg_sec
            if self.verbose:
                self.get_logger().info(f'Streaming @ {hz:.1f} Hz')
            self.t_buffer = []
            self.last_print_t = cur_t
        self.last_t = cur_t

    def destroy_node(self):
        if self.cap.isOpened():
            self.cap.release()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = RtspToRos2Node()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
