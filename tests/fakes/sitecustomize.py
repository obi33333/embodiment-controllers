import os

if os.environ.get("FAKE_CAMERA"):
    import cv2_camera  # noqa: F401
