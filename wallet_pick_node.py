"""Safe first-stage wallet-picking coordinator for JetAuto Pro.

This node performs perception and 3-D localization. It defaults to dry-run mode:
no arm or gripper command is sent until a JetAuto-specific ArmController is added.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image
from tf2_geometry_msgs import do_transform_point
from tf2_ros import Buffer, TransformListener

from inference_sdk import InferenceConfiguration, InferenceHTTPClient


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    x: float
    y: float
    width: float
    height: float


def extract_detections(response: Any) -> list[Detection]:
    """Extract Roboflow predictions from the workflow response shape."""
    if isinstance(response, list):
        for item in response:
            detections = extract_detections(item)
            if detections:
                return detections
    if isinstance(response, dict):
        predictions = response.get("predictions")
        if isinstance(predictions, list):
            result = []
            for item in predictions:
                if not isinstance(item, dict):
                    continue
                try:
                    result.append(
                        Detection(
                            label=str(item.get("class", "")),
                            confidence=float(item["confidence"]),
                            x=float(item["x"]),
                            y=float(item["y"]),
                            width=float(item["width"]),
                            height=float(item["height"]),
                        )
                    )
                except (KeyError, TypeError, ValueError):
                    continue
            return result
        for child in response.values():
            detections = extract_detections(child)
            if detections:
                return detections
    return []


def depth_at_detection(depth_image: np.ndarray, detection: Detection) -> float | None:
    """Return a robust depth in metres from the center region of a box."""
    height, width = depth_image.shape[:2]
    cx = int(round(detection.x))
    cy = int(round(detection.y))
    half_w = max(2, int(detection.width * 0.10))
    half_h = max(2, int(detection.height * 0.10))
    x0, x1 = max(0, cx - half_w), min(width, cx + half_w + 1)
    y0, y1 = max(0, cy - half_h), min(height, cy + half_h + 1)
    values = depth_image[y0:y1, x0:x1].astype(np.float32)
    values = values[np.isfinite(values) & (values > 0)]
    if values.size == 0:
        return None
    # Most ROS depth cameras publish uint16 millimetres; float images are often metres.
    depth_m = float(np.median(values))
    if depth_image.dtype == np.uint16:
        depth_m /= 1000.0
    return depth_m


def pixel_to_camera(detection: Detection, depth_m: float, info: CameraInfo) -> PointStamped:
    """Deproject the detection center using the RGB camera intrinsics."""
    point = PointStamped()
    point.header.frame_id = info.header.frame_id
    point.header.stamp = info.header.stamp
    point.point.z = depth_m
    point.point.x = (detection.x - info.k[2]) * depth_m / info.k[0]
    point.point.y = (detection.y - info.k[5]) * depth_m / info.k[4]
    return point


class ArmController:
    """Hardware boundary; replace these methods with JetAuto MoveIt/SDK calls."""

    def move_above(self, x: float, y: float, z: float) -> None:
        raise NotImplementedError("Connect JetAuto MoveIt/arm SDK before enabling motion")

    def lower(self, z: float) -> None:
        raise NotImplementedError

    def open_gripper(self) -> None:
        raise NotImplementedError

    def close_gripper(self) -> None:
        raise NotImplementedError

    def lift(self, z: float) -> None:
        raise NotImplementedError


class WalletPickNode(Node):
    def __init__(self) -> None:
        super().__init__("wallet_pick_node")
        self.declare_parameter("dry_run", True)
        self.declare_parameter("confidence_threshold", 0.80)
        self.declare_parameter("rgb_topic", "/depth_cam/rgb/image_raw")
        self.declare_parameter("depth_topic", "/depth_cam/depth/image_raw")
        self.declare_parameter("camera_info_topic", "/depth_cam/rgb/camera_info")
        self.declare_parameter("base_frame", "base_link")

        self.bridge = CvBridge()
        self.latest_rgb: Image | None = None
        self.latest_depth: Image | None = None
        self.camera_info: CameraInfo | None = None
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.arm = ArmController()
        self.client = self._create_client()

        qos = 10
        self.create_subscription(Image, self.get_parameter("rgb_topic").value, self.rgb_callback, qos)
        self.create_subscription(Image, self.get_parameter("depth_topic").value, self.depth_callback, qos)
        self.create_subscription(CameraInfo, self.get_parameter("camera_info_topic").value, self.info_callback, qos)
        self.create_timer(1.0, self.process_latest_frame)
        self.get_logger().info("Wallet pick node started in dry-run mode")

    def _create_client(self) -> InferenceHTTPClient:
        api_key = os.environ.get("ROBOFLOW_API_KEY")
        if not api_key:
            raise RuntimeError("Set ROBOFLOW_API_KEY on the JetAuto before starting this node")
        return InferenceHTTPClient(
            api_url="https://serverless.roboflow.com",
            api_key=api_key,
        ).configure(InferenceConfiguration(api_key_transport="header"))

    def rgb_callback(self, message: Image) -> None:
        self.latest_rgb = message

    def depth_callback(self, message: Image) -> None:
        self.latest_depth = message

    def info_callback(self, message: CameraInfo) -> None:
        self.camera_info = message

    def process_latest_frame(self) -> None:
        if not self.latest_rgb or not self.latest_depth or not self.camera_info:
            return

        rgb = self.bridge.imgmsg_to_cv2(self.latest_rgb, desired_encoding="bgr8")
        depth = self.bridge.imgmsg_to_cv2(self.latest_depth, desired_encoding="passthrough")
        with tempfile.NamedTemporaryFile(suffix=".jpg") as image_file:
            if not cv2.imwrite(image_file.name, rgb):
                self.get_logger().error("Could not encode camera frame")
                return
            response = self.client.run_workflow(
                workspace_name="joeys-workspace-bcwtv",
                workflow_id=(
                    "wallet-u2wtf-1-rfdetr-nas-pecoret-t1-a2201b-"
                    "vwallet-u2wtf-1-rfdetr-nas-pecoret-t1-a2201b-logic"
                ),
                images={"image": image_file.name},
                use_cache=False,
            )

        detections = [
            item
            for item in extract_detections(response)
            if item.label.lower() == "wallet"
            and item.confidence >= float(self.get_parameter("confidence_threshold").value)
        ]
        if not detections:
            self.get_logger().info("No wallet above confidence threshold")
            return

        detection = max(detections, key=lambda item: item.confidence)
        depth_m = depth_at_detection(depth, detection)
        if depth_m is None:
            self.get_logger().warn("Wallet detected, but depth at its center is invalid")
            return

        camera_point = pixel_to_camera(detection, depth_m, self.camera_info)
        transform = self.tf_buffer.lookup_transform(
            self.get_parameter("base_frame").value,
            camera_point.header.frame_id,
            rclpy.time.Time(),
        )
        base_point = do_transform_point(camera_point, transform)
        self.get_logger().info(
            "Wallet %.1f%% at camera (%.3f, %.3f, %.3f)m; base (%.3f, %.3f, %.3f)m"
            % (
                detection.confidence * 100,
                camera_point.point.x,
                camera_point.point.y,
                camera_point.point.z,
                base_point.point.x,
                base_point.point.y,
                base_point.point.z,
            )
        )

        if bool(self.get_parameter("dry_run").value):
            return
        raise RuntimeError("Motion is intentionally disabled until ArmController is implemented")


def main() -> None:
    rclpy.init()
    node = WalletPickNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
