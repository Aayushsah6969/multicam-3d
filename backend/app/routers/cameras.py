import asyncio
import json
import logging
import time

from fastapi import (
    APIRouter,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse

from ..config import (
    CAMERA_CLIENT_DIR,
    CAMERA_CLIENT_PATH,
    MAX_CAMERAS,
)
from ..models import (
    CameraSessionRequest,
    CameraSessionResponse,
)
from ..state import multicam_state
from ..webrtc import close_peer_connection


router = APIRouter()

logger = logging.getLogger("multicam.cameras")


# --------------------------------------------------
# CAMERA SESSION ALLOCATION
# --------------------------------------------------

@router.post(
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

@router.post(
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
# CAMERA CLIENT FRONTEND
# --------------------------------------------------

@router.get("/camera")
async def camera_client():

    return FileResponse(
        CAMERA_CLIENT_PATH
    )


@router.get("/app.js")
async def camera_javascript():

    return FileResponse(
        CAMERA_CLIENT_DIR / "app.js",
        media_type=(
            "application/javascript"
        ),
    )


# --------------------------------------------------
# CAMERA WEBSOCKET
# --------------------------------------------------

@router.websocket(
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


            # ------------------------------------------
            # HEARTBEAT
            # ------------------------------------------

            if message_type == "heartbeat":

                await websocket.send_json({
                    "type": "heartbeat_ack",
                    "server_time": time.time(),
                })


            # ------------------------------------------
            # LATENCY PING
            # ------------------------------------------

            elif message_type == "latency_ping":

                client_time = data.get(
                    "client_time"
                )

                await websocket.send_json({
                    "type": "latency_pong",
                    "client_time": client_time,
                    "server_time": time.time(),
                })


            # ------------------------------------------
            # LATENCY RESULT
            # ------------------------------------------

            elif message_type == "latency_report":

                latency_ms = data.get(
                    "latency_ms"
                )

                if not isinstance(
                    latency_ms,
                    (int, float),
                ):

                    await websocket.send_json({
                        "type": "error",
                        "message": (
                            "latency_ms must be numeric"
                        ),
                    })

                    continue

                multicam_state.update_latency(
                    camera_id,
                    session_id,
                    float(latency_ms),
                )


            # ------------------------------------------
            # STATUS REQUEST
            # ------------------------------------------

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


            # ------------------------------------------
            # UNKNOWN
            # ------------------------------------------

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

        multicam_state.mark_websocket_connected(
            camera_id,
            session_id,
            False,
        )

        logger.info(
            "Camera WebSocket cleanup: %s",
            camera_id,
        )