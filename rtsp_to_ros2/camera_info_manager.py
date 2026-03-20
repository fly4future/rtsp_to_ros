# Software License Agreement (BSD License)
#
# Copyright (C) 2012, Jack O'Quin
# All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions
# are met:
#
#  * Redistributions of source code must retain the above copyright
#    notice, this list of conditions and the following disclaimer.
#  * Redistributions in binary form must reproduce the above
#    copyright notice, this list of conditions and the following
#    disclaimer in the documentation and/or other materials provided
#    with the distribution.
#  * Neither the name of the author nor of other contributors may be
#    used to endorse or promote products derived from this software
#    without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS
# FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
# COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT,
# INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING,
# BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
# LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
# CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
# LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN
# ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

"""
Python camera_info_manager interface for ROS2, providing CameraInfo support
for drivers written in Python. Ported from the ROS1 camera_info_manager_py package.
"""

import os
import errno
import yaml

from ament_index_python.packages import get_package_share_directory
from sensor_msgs.msg import CameraInfo
from sensor_msgs.srv import SetCameraInfo

default_camera_info_url = "file://${ROS_HOME}/camera_info/${NAME}.yaml"

# parseURL() type codes:
URL_empty = 0
URL_file = 1
URL_package = 2
URL_invalid = 3


class CameraInfoError(Exception):
    pass


class CameraInfoMissingError(CameraInfoError):
    pass


class CameraInfoManager():
    """Manages CameraInfo for a camera device in ROS2.

    Handles SetCameraInfo service requests, saving and restoring CameraInfo data.
    """

    def __init__(self, node, cname='camera', url='', namespace=''):
        self.node = node
        self.cname = cname
        self.url = url
        self.camera_info = None

        svc_name = namespace + 'set_camera_info' if namespace else 'set_camera_info'
        self.svc = node.create_service(SetCameraInfo, svc_name, self.set_camera_info_callback)
        node.get_logger().debug('set_camera_info service declared')

    def getCameraInfo(self):
        if self.camera_info is None:
            raise CameraInfoMissingError('Calibration missing, loadCameraInfo() needed.')
        return self.camera_info

    def getCameraName(self):
        return self.cname

    def getURL(self):
        return self.url

    def isCalibrated(self):
        if self.camera_info is None:
            raise CameraInfoMissingError('Calibration missing, loadCameraInfo() needed.')
        return self.camera_info.k[0] != 0.0

    def _loadCalibration(self, url, cname):
        resolved_url = resolveURL(url, cname)
        url_type = parseURL(resolved_url)

        if url_type == URL_empty:
            self._loadCalibration(default_camera_info_url, cname)
            return

        self.node.get_logger().info('camera calibration URL: ' + resolved_url)

        if url_type == URL_file:
            self.camera_info = loadCalibrationFile(resolved_url[7:], cname, self.node)

        elif url_type == URL_package:
            filename = getPackageFileName(resolved_url, self.node)
            if filename == '':
                raise CameraInfoMissingError('Calibration package missing.')
            self.camera_info = loadCalibrationFile(filename, cname, self.node)

        else:
            self.node.get_logger().error("Invalid camera calibration URL: " + resolved_url)
            self.camera_info = CameraInfo()

    def loadCameraInfo(self):
        self._loadCalibration(self.url, self.cname)

    def set_camera_info_callback(self, request, response):
        self.node.get_logger().debug('SetCameraInfo received for ' + self.cname)
        self.camera_info = request.camera_info
        response.success = saveCalibration(
            request.camera_info, self.url, self.cname, self.node)
        if not response.success:
            response.status_message = "Error storing camera calibration."
        return response

    def setCameraName(self, cname):
        if cname == '':
            return False
        for ch in cname:
            if not ch.isalnum() and ch != '_':
                return False

        if self.cname != cname:
            self.cname = cname
            self.camera_info = None
        return True

    def setURL(self, url):
        if parseURL(resolveURL(url, self.cname)) >= URL_invalid:
            return False

        if self.url != url:
            self.url = url
            self.camera_info = None
        return True


# Utility functions

def getPackageFileName(url, node=None):
    prefix_len = len("package://")
    rest = url.find('/', prefix_len)
    package = url[prefix_len:rest]

    pkg_path = ""
    try:
        pkg_path = get_package_share_directory(package)
        pkg_path += url[rest:]
    except Exception:
        if node:
            node.get_logger().warn("unknown package: " + package + " (ignored)")

    return pkg_path


def loadCalibrationFile(filename, cname, node=None):
    ci = CameraInfo()
    try:
        with open(filename) as f:
            calib = yaml.safe_load(f)
            if calib is not None:
                if calib['camera_name'] != cname:
                    if node:
                        node.get_logger().warn(
                            "[" + cname + "] does not match name " +
                            calib['camera_name'] + " in file " + filename)

                ci.width = calib['image_width']
                ci.height = calib['image_height']
                ci.distortion_model = calib['distortion_model']
                ci.d = calib['distortion_coefficients']['data']
                ci.k = calib['camera_matrix']['data']
                ci.r = calib['rectification_matrix']['data']
                ci.p = calib['projection_matrix']['data']

    except IOError:
        pass

    return ci


def parseURL(url):
    if url == "":
        return URL_empty

    if url[0:8].upper() == "FILE:///":
        return URL_file

    if url[0:10].upper() == "PACKAGE://":
        rest = url.find('/', 10)
        if rest < len(url) - 1 and rest >= 0:
            return URL_package

    return URL_invalid


def resolveURL(url, cname):
    resolved = ''
    rest = 0

    while True:
        dollar = url.find('$', rest)

        if dollar == -1:
            resolved += url[rest:]
            return resolved

        resolved += url[rest:dollar]

        if url[dollar + 1:dollar + 2] != '{':
            resolved += '$'

        elif url[dollar + 1:dollar + 7] == '{NAME}':
            resolved += cname
            dollar += 6

        elif url[dollar + 1:dollar + 11] == '{ROS_HOME}':
            ros_home = os.environ.get('ROS_HOME')
            if ros_home is None:
                ros_home = os.environ.get('HOME')
                if ros_home is None:
                    ros_home = '${ROS_HOME}'
                else:
                    ros_home += '/.ros'
            resolved += ros_home
            dollar += 10

        else:
            resolved += "$"

        rest = dollar + 1


def saveCalibration(new_info, url, cname, node=None):
    success = False
    resolved_url = resolveURL(url, cname)
    url_type = parseURL(resolved_url)

    if url_type == URL_empty:
        return saveCalibration(new_info, default_camera_info_url, cname, node)

    if node:
        node.get_logger().info('writing calibration data to URL: ' + resolved_url)

    if url_type == URL_file:
        success = saveCalibrationFile(new_info, resolved_url[7:], cname, node)

    elif url_type == URL_package:
        filename = getPackageFileName(resolved_url, node)
        if filename == '':
            if node:
                node.get_logger().error(
                    'Calibration package missing: ' + resolved_url + ' (ignored)')
            success = saveCalibration(new_info, default_camera_info_url, cname, node)
        else:
            success = saveCalibrationFile(new_info, filename, cname, node)

    else:
        if node:
            node.get_logger().error("Invalid camera calibration URL: " + resolved_url)
        success = saveCalibration(new_info, default_camera_info_url, cname, node)

    return success


def saveCalibrationFile(ci, filename, cname, node=None):
    f = None
    try:
        f = open(filename, 'w')
    except IOError as e:
        if e.errno in {errno.EACCES, errno.EPERM}:
            pass
        elif e.errno in {errno.ENOENT}:
            last_slash = filename.rfind('/')
            if last_slash < 0:
                if node:
                    node.get_logger().error("filename [" + filename + "] has no '/'")
                return False

            dirname = filename[0:last_slash + 1]
            try:
                os.makedirs(dirname)
            except OSError:
                if node:
                    node.get_logger().error(
                        "unable to create path to directory [" + dirname + "]")
                return False

            try:
                f = open(filename, 'w')
            except IOError:
                pass

    if f is None:
        if node:
            node.get_logger().error("file [" + filename + "] not accessible")
        return False

    calib = {
        'image_width': ci.width,
        'image_height': ci.height,
        'camera_name': cname,
        'distortion_model': ci.distortion_model,
        'distortion_coefficients': {'data': list(ci.d)},
        'camera_matrix': {'data': list(ci.k)},
        'rectification_matrix': {'data': list(ci.r)},
        'projection_matrix': {'data': list(ci.p)},
    }

    try:
        yaml.dump(calib, f)
        return True
    except IOError:
        return False
