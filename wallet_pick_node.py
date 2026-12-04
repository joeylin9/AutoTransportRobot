
import rospy
import cv2
import os
import base64
import requests

from sensor_msgs.msg import Image
from cv_bridge import CvBridge


WORKSPACE = "joeys-workspace-bcwtv"

WORKFLOW = (
    "wallet-u2wtf-1-rfdetr-nas-pecoret-t1-a2201b-"
    "vwallet-u2wtf-1-rfdetr-nas-pecoret-t1-a2201b-logic"
)

API_KEY = os.environ["ROBOFLOW_API_KEY"]

CAMERA_TOPIC = "/usb_cam/image_raw"
CONFIDENCE_THRESHOLD = 0.5


def capture_image():
    print("Waiting for camera image...")

    msg = rospy.wait_for_message(
        CAMERA_TOPIC,
        Image,
        timeout=15
    )

    bridge = CvBridge()
    image = bridge.imgmsg_to_cv2(msg, "bgr8")

    cv2.imwrite("wallet_capture.jpg", image)

    print("Image captured!")
    return image


def detect_wallet(image):
    success, encoded = cv2.imencode(".jpg", image)

    if not success:
        raise RuntimeError("Failed to encode image")

    image_base64 = base64.b64encode(
        encoded.tobytes()
    ).decode("utf-8")

    url = (
        "https://serverless.roboflow.com/"
        + WORKSPACE + "/workflows/" + WORKFLOW
    )

    payload = {
        "api_key": API_KEY,
        "inputs": {
            "image": {
                "type": "base64",
                "value": image_base64
            }
        }
    }

    print("Sending image to Roboflow...")

    response = requests.post(
        url,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    return response.json()


def extract_predictions(data):
    if isinstance(data, list):
        for item in data:
            for prediction in extract_predictions(item):
                yield prediction

    elif isinstance(data, dict):
        if all(k in data for k in
               ("class", "confidence", "x", "y", "width", "height")):
            yield data
            return

        for value in data.values():
            for prediction in extract_predictions(value):
                yield prediction


def main():
    rospy.init_node("wallet_pick_node")

    # Capture one image from the robot
    image = capture_image()

    # Run Roboflow inference
    response = detect_wallet(image)

    # Find wallet predictions
    wallets = [
        p for p in extract_predictions(response)
        if p["class"].lower() == "wallet"
        and p["confidence"] >= CONFIDENCE_THRESHOLD
    ]

    if not wallets:
        print("No wallet detected.")
        return

    # Select wallet with highest confidence
    wallet = max(
        wallets,
        key=lambda p: p["confidence"]
    )

    x = wallet["x"]
    y = wallet["y"]
    w = wallet["width"]
    h = wallet["height"]

    print("Wallet detected!")
    print("Confidence: {}".format(wallet["confidence"]))
    print("Center X: {} pixels".format(x))
    print("Center Y: {} pixels".format(y))
    print("Width: {} pixels".format(w))
    print("Height: {} pixels".format(h))

    # Draw bounding box
    cv2.rectangle(
        image,
        (int(x - w / 2), int(y - h / 2)),
        (int(x + w / 2), int(y + h / 2)),
        (0, 255, 0),
        2
    )

    # Draw center point
    cv2.circle(
        image,
        (int(x), int(y)),
        5,
        (0, 0, 255),
        -1
    )

    cv2.imwrite("wallet_result.jpg", image)

    print("Result saved to wallet_result.jpg")


if __name__ == "__main__":
    main()
