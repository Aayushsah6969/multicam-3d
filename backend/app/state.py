import asyncio
import time
import uuid

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .config import MAX_CAMERAS


@dataclass
class CameraState:

    # Permanent slot name while occupied.
    camera_id: str

    # Unique identity for this particular connection.
    session_id: str

    # Slot state.
    reserved: bool = True

    # Connection state.
    connected: bool = False
    connection_state: str = "new"
    websocket_connected: bool = False

    # Statistics.
    frames_received: int = 0
    estimated_fps: float = 0.0

    # Control-channel latency.
    latency_ms: float | None = None
    last_latency_time: float | None = None

    # Keep recent samples for a stable rolling average.
    latency_samples: list[float] = field(
        default_factory=list
    )

    last_frame_time: float | None = None
    last_heartbeat: float | None = None

    # Latest received frame only.
    latest_frame: np.ndarray | None = None

    frame_lock: asyncio.Lock = field(
        default_factory=asyncio.Lock
    )

    # Used for FPS calculation.
    fps_window_start: float | None = None
    fps_window_frames: int = 0


class MultiCamState:

    def __init__(self):

        self.cameras: dict[str, CameraState] = {}

        # Prevent two simultaneous connection requests
        # from receiving the same camera slot.
        self.slot_lock = asyncio.Lock()

        # Notifies monitor clients that something changed.
        self.monitor_update_event = asyncio.Event()


    # --------------------------------------------------
    # CAMERA SLOT MANAGEMENT
    # --------------------------------------------------

    async def allocate_camera_slot(
        self,
    ) -> CameraState | None:

        async with self.slot_lock:

            for index in range(
                1,
                MAX_CAMERAS + 1,
            ):

                camera_id = f"camera_{index}"

                camera = self.cameras.get(
                    camera_id
                )

                # Slot does not exist yet.
                if camera is None:

                    new_camera = CameraState(
                        camera_id=camera_id,
                        session_id=str(
                            uuid.uuid4()
                        ),
                    )

                    self.cameras[
                        camera_id
                    ] = new_camera

                    self.notify_monitor_update()

                    return new_camera

                # Existing slot is not reserved.
                if not camera.reserved:

                    new_camera = CameraState(
                        camera_id=camera_id,
                        session_id=str(
                            uuid.uuid4()
                        ),
                    )

                    self.cameras[
                        camera_id
                    ] = new_camera

                    self.notify_monitor_update()

                    return new_camera

            return None


    def get_camera(
        self,
        camera_id: str,
    ) -> CameraState | None:

        return self.cameras.get(
            camera_id
        )


    def validate_session(
        self,
        camera_id: str,
        session_id: str,
    ) -> bool:

        camera = self.cameras.get(
            camera_id
        )

        if camera is None:
            return False

        if not camera.reserved:
            return False

        return (
            camera.session_id == session_id
        )


    async def release_camera_slot(
        self,
        camera_id: str,
        session_id: str | None = None,
    ) -> bool:

        async with self.slot_lock:

            camera = self.cameras.get(
                camera_id
            )

            if camera is None:
                return False

            # Prevent an old connection from releasing
            # a newly reused slot.
            if (
                session_id is not None
                and camera.session_id != session_id
            ):
                return False

            camera.reserved = False
            camera.connected = False
            camera.connection_state = (
                "disconnected"
            )
            camera.websocket_connected = False

            camera.latest_frame = None

            # Clear latency data.
            camera.latency_ms = None
            camera.last_latency_time = None
            camera.latency_samples.clear()

            self.notify_monitor_update()

            return True


    # --------------------------------------------------
    # CONNECTION / FRAME STATE
    # --------------------------------------------------

    def mark_connected(
        self,
        camera_id: str,
        session_id: str,
    ):

        if not self.validate_session(
            camera_id,
            session_id,
        ):
            return False

        camera = self.cameras[camera_id]

        camera.connected = True
        camera.connection_state = "connected"

        self.notify_monitor_update()

        return True


    def mark_connection_state(
        self,
        camera_id: str,
        session_id: str,
        connection_state: str,
    ):

        if not self.validate_session(
            camera_id,
            session_id,
        ):
            return False

        camera = self.cameras[camera_id]

        camera.connection_state = (
            connection_state
        )

        camera.connected = (
            connection_state == "connected"
        )

        self.notify_monitor_update()

        return True


    def mark_websocket_connected(
        self,
        camera_id: str,
        session_id: str,
        connected: bool,
    ):

        if not self.validate_session(
            camera_id,
            session_id,
        ):
            return False

        camera = self.cameras[camera_id]

        camera.websocket_connected = connected
        camera.last_heartbeat = time.time()

        if not connected:

            camera.latency_ms = None
            camera.last_latency_time = None
            camera.latency_samples.clear()

        self.notify_monitor_update()

        return True


    def update_heartbeat(
        self,
        camera_id: str,
        session_id: str,
    ):

        if not self.validate_session(
            camera_id,
            session_id,
        ):
            return False

        camera = self.cameras[camera_id]

        camera.last_heartbeat = time.time()

        return True


    # --------------------------------------------------
    # LATENCY
    # --------------------------------------------------

    def update_latency(
        self,
        camera_id: str,
        session_id: str,
        latency_ms: float,
    ) -> bool:

        if not self.validate_session(
            camera_id,
            session_id,
        ):
            return False

        if latency_ms < 0:
            return False

        camera = self.cameras[camera_id]

        # Ignore obviously invalid measurements.
        if latency_ms > 60_000:
            return False

        camera.latency_samples.append(
            latency_ms
        )

        # Keep only the latest 10 samples.
        if len(
            camera.latency_samples
        ) > 10:

            camera.latency_samples.pop(0)

        camera.latency_ms = (
            sum(camera.latency_samples) /
            len(camera.latency_samples)
        )

        camera.last_latency_time = time.time()

        self.notify_monitor_update()

        return True


    async def update_frame(
        self,
        camera_id: str,
        session_id: str,
        frame: np.ndarray,
    ) -> bool:

        if not self.validate_session(
            camera_id,
            session_id,
        ):
            return False

        camera = self.cameras[camera_id]

        now = time.time()

        async with camera.frame_lock:

            camera.latest_frame = frame

            camera.frames_received += 1
            camera.last_frame_time = now

            # FPS calculated over approximately
            # one-second windows.
            if camera.fps_window_start is None:

                camera.fps_window_start = now
                camera.fps_window_frames = 0

            camera.fps_window_frames += 1

            elapsed = (
                now -
                camera.fps_window_start
            )

            if elapsed >= 1.0:

                camera.estimated_fps = (
                    camera.fps_window_frames /
                    elapsed
                )

                camera.fps_window_start = now
                camera.fps_window_frames = 0

        self.notify_monitor_update()

        return True


    # --------------------------------------------------
    # STATUS
    # --------------------------------------------------

    def get_status(
        self,
    ) -> dict[str, dict[str, Any]]:

        result = {}

        for index in range(
            1,
            MAX_CAMERAS + 1,
        ):

            camera_id = f"camera_{index}"

            camera = self.cameras.get(
                camera_id
            )

            if (
                camera is None
                or not camera.reserved
            ):

                result[camera_id] = {
                    "available": True,
                    "connected": False,
                    "connection_state": (
                        "available"
                    ),
                    "websocket_connected": False,
                    "frames_received": 0,
                    "estimated_fps": 0.0,
                    "latency_ms": None,
                    "last_latency_time": None,
                    "last_frame_time": None,
                    "last_heartbeat": None,
                }

                continue

            result[camera_id] = {
                "available": False,
                "connected": camera.connected,
                "connection_state": (
                    camera.connection_state
                ),
                "websocket_connected": (
                    camera.websocket_connected
                ),
                "frames_received": (
                    camera.frames_received
                ),
                "estimated_fps": (
                    camera.estimated_fps
                ),
                "latency_ms": (
                    camera.latency_ms
                ),
                "last_latency_time": (
                    camera.last_latency_time
                ),
                "last_frame_time": (
                    camera.last_frame_time
                ),
                "last_heartbeat": (
                    camera.last_heartbeat
                ),
            }

        return result


    # --------------------------------------------------
    # MONITOR NOTIFICATION
    # --------------------------------------------------

    def notify_monitor_update(self):

        self.monitor_update_event.set()


    def consume_monitor_update(self):

        self.monitor_update_event.clear()


multicam_state = MultiCamState()