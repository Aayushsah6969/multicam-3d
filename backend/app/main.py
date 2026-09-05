import asyncio
import base64
import json
import logging
import time
from contextlib import asynccontextmanager

import cv2

from fastapi import (
    FastAPI,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import (
    FileResponse,
)

from .config import (
    CAMERA_CLIENT_DIR,
    CAMERA_CLIENT_PATH,
    MAX_CAMERAS,
    MONITOR_DIR,
    MONITOR_JPEG_QUALITY,
    MONITOR_PATH,
)
from .models import (
    CameraSessionRequest,
    CameraSessionResponse,
    WebRTCAnswer,
    WebRTCOffer,
)
from .state import multicam_state
from .webrtc import (
    close_all_peer_connections,
    close_peer_connection,
    create_peer_connection,
)


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),
)

logger = logging.getLogger("multicam")


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info(
        "MultiCam-3D server starting"
    )

    yield

    logger.info(
        "MultiCam-3D server shutting down"
    )

    await close_all_peer_connections()


app = FastAPI(
    title="MultiCam-3D Server",
    description=(
        "Multi-smartphone WebRTC "
        "capture infrastructure"
    ),
    version="0.3.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# BASIC ENDPOINTS
# --------------------------------------------------

@app.get("/")
async def root():

    return {
        "message": (
            "MultiCam-3D server is running"
        ),
        "version": "0.3.0",
        "max_cameras": MAX_CAMERAS,
    }


@app.get("/health")
async def health():

    return {
        "status": "healthy",
        "time": time.time(),
    }


@app.get("/api/status")
async def system_status():

    return {
        "status": "healthy",
        "max_cameras": MAX_CAMERAS,
        "cameras": multicam_state.get_status(),
    }


# --------------------------------------------------
# CAMERA SESSION ALLOCATION
# --------------------------------------------------

@app.post(
    "/api/cameras/connect",
    response_model=CameraSessionResponse,
)
async def connect_camera(
    request: CameraSessionRequest,
):

    camera = (
        await multicam_state.allocate_camera_slot()
    )

    if camera is None:

        raise HTTPException(
            status_code=503,
            detail=(
                f"Maximum of {MAX_CAMERAS} "
                "cameras already connected or reserved"
            ),
        )

    logger.info(
        "Camera slot assigned | %s",
        camera.camera_id,
    )

    return CameraSessionResponse(
        camera_id=camera.camera_id,
        session_id=camera.session_id,
    )


# --------------------------------------------------
# CAMERA DISCONNECT
# --------------------------------------------------

@app.post(
    "/api/cameras/{camera_id}/disconnect"
)
async def disconnect_camera(
    camera_id: str,
    session_id: str,
):

    if not multicam_state.validate_session(
        camera_id,
        session_id,
    ):

        raise HTTPException(
            status_code=403,
            detail=(
                "Invalid or expired camera session"
            ),
        )

    await close_peer_connection(
        camera_id,
        release_slot=True,
        expected_session_id=session_id,
    )

    return {
        "status": "disconnected",
        "camera_id": camera_id,
    }


# --------------------------------------------------
# FRONTEND - CAMERA CLIENT
# --------------------------------------------------

@app.get("/camera")
async def camera_client():

    return FileResponse(
        CAMERA_CLIENT_PATH
    )


@app.get("/app.js")
async def camera_javascript():

    return FileResponse(
        CAMERA_CLIENT_DIR / "app.js",
        media_type=(
            "application/javascript"
        ),
    )


# --------------------------------------------------
# MONITOR DASHBOARD
# --------------------------------------------------

@app.get("/monitor")
async def monitor_dashboard():

    return FileResponse(
        MONITOR_PATH
    )


@app.get("/monitor.js")
async def monitor_javascript():

    return FileResponse(
        MONITOR_DIR / "monitor.js",
        media_type="application/javascript",
    )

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
            **status[camera_id],
            "frame": frame_data,
        }

    return {
        "type": "monitor_update",
        "max_cameras": MAX_CAMERAS,
        "cameras": cameras_payload,
        "server_time": time.time(),
    }


@app.websocket("/ws/monitor")
async def monitor_websocket(
    websocket: WebSocket,
):

    await websocket.accept()

    logger.info(
        "Monitor WebSocket connected"
    )

    try:

        # Send initial state once.
        payload = (
            await build_monitor_payload()
        )

        await websocket.send_json(
            payload
        )

        while True:

            # Wait for a real state/frame event.
            await (
                multicam_state
                .monitor_update_event
                .wait()
            )

            multicam_state.consume_monitor_update()

            payload = (
                await build_monitor_payload()
            )

            await websocket.send_json(
                payload
            )

    except WebSocketDisconnect:

        logger.info(
            "Monitor WebSocket disconnected"
        )

    except Exception as error:

        logger.exception(
            "Monitor WebSocket error: %s",
            error,
        )


# --------------------------------------------------
# WEBRTC SIGNALING
# --------------------------------------------------

@app.post(
    "/api/webrtc/offer",
    response_model=WebRTCAnswer,
)
async def webrtc_offer(
    offer: WebRTCOffer,
):

    if not multicam_state.validate_session(
        offer.camera_id,
        offer.session_id,
    ):

        raise HTTPException(
            status_code=403,
            detail=(
                "Invalid or expired camera session"
            ),
        )

    logger.info(
        "Received WebRTC offer from %s",
        offer.camera_id,
    )

    try:

        answer = await create_peer_connection(
            camera_id=offer.camera_id,
            session_id=offer.session_id,
            offer_sdp=offer.sdp,
            offer_type=offer.type,
        )

        return answer

    except Exception as error:

        logger.exception(
            "WebRTC negotiation failed for %s",
            offer.camera_id,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "WebRTC negotiation failed: "
                f"{str(error)}"
            ),
        )


# --------------------------------------------------
# CAMERA WEBSOCKET
# --------------------------------------------------

@app.websocket(
    "/ws/camera/{camera_id}/{session_id}"
)
async def camera_websocket(
    websocket: WebSocket,
    camera_id: str,
    session_id: str,
):

    if not multicam_state.validate_session(
        camera_id,
        session_id,
    ):

        await websocket.close(
            code=1008
        )

        return

    await websocket.accept()

    multicam_state.mark_websocket_connected(
        camera_id,
        session_id,
        True,
    )

    logger.info(
        "Camera WebSocket connected: %s",
        camera_id,
    )

    try:

        await websocket.send_json({
            "type": "connected",
            "camera_id": camera_id,
            "session_id": session_id,
            "message": (
                "Control channel connected"
            ),
        })

        while True:

            try:

                message = (
                    await asyncio.wait_for(
                        websocket.receive_text(),
                        timeout=15,
                    )
                )

            except asyncio.TimeoutError:

                await websocket.send_json({
                    "type": "ping",
                    "server_time": time.time(),
                })

                continue

            if not multicam_state.validate_session(
                camera_id,
                session_id,
            ):
                break

            multicam_state.update_heartbeat(
                camera_id,
                session_id,
            )

            try:

                data = json.loads(message)

            except json.JSONDecodeError:

                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON",
                })

                continue

            message_type = data.get("type")

            if message_type == "heartbeat":

                await websocket.send_json({
                    "type": "heartbeat_ack",
                    "server_time": time.time(),
                })

            elif message_type == "status_request":

                await websocket.send_json({
                    "type": "status",
                    "camera_id": camera_id,
                    "data": (
                        multicam_state
                        .get_status()
                        .get(
                            camera_id,
                            {},
                        )
                    ),
                })

            else:

                await websocket.send_json({
                    "type": "error",
                    "message": (
                        "Unknown message type: "
                        f"{message_type}"
                    ),
                })

    except WebSocketDisconnect:

        logger.info(
            "Camera WebSocket disconnected: %s",
            camera_id,
        )

    except Exception as error:

        logger.exception(
            "WebSocket error for %s: %s",
            camera_id,
            error,
        )

    finally:

        # Only mark this socket disconnected if the
        # same session still owns the slot.
        multicam_state.mark_websocket_connected(
            camera_id,
            session_id,
            False,
        )

        logger.info(
            "Camera WebSocket cleanup: %s",
            camera_id,
        )