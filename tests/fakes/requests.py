import cv2
from types import SimpleNamespace

from fake_log import log
from fake_scene import picture


class RequestException(Exception): pass


def post(url, json=None, **_): log("post", url, json)


def get(url, **_):
    if "cameras" not in url:
        return SimpleNamespace(status_code=200, json=lambda: {"result": [], "status": "Success"})
    return SimpleNamespace(status_code=200, content=cv2.imencode(".jpg", picture())[1].tobytes())
