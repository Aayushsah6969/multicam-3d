import base64
import time

import cv2

from ..config import (
    MAX_CAMERAS,
    MONITOR_JPEG_QUALITY,
)
from ..state import multicam_state


def encode_frame_for_monitor(
    frame,
):

    success, encoded_frame = cv2.imencode(
        ".jpg",
        frame,
        [
            cv2.IMWRITE_JPEG_QUALITY,
            MONITOR_JPEG_QUALITY,
        ],
    )

    if not success:
        return None

    return base64.b64encode(
        encoded_frame.tobytes()
    ).decode("utf-8")


async def build_monitor_payload():

    cameras_payload = {}

    status = multicam_state.get_status()

    for index in range(
        1,
        MAX_CAMERAS + 1,
    ):

        camera_id = f"camera_{index}"

        camera = multicam_state.get_camera(
            camera_id
        )

        frame_data = None

        if (
            camera is not None
            and camera.reserved
        ):

            async with camera.frame_lock:

                if (
                    camera.latest_frame
                    is not None
                ):

                    frame_data = (
                        encode_frame_for_monitor(
                            camera.latest_frame
                        )
                    )

        cameras_payload[camera_id] = {
            **status.get(
                camera_id,
                {},
            ),
            "frame": frame_data,
        }

    return {
        "type": "monitor_update",
        "max_cameras": MAX_CAMERAS,
        "cameras": cameras_payload,
        "server_time": time.time(),
    }