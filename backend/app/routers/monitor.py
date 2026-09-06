import logging

from fastapi import (
    APIRouter,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse

from ..config import (
    MONITOR_DIR,
    MONITOR_PATH,
)
from ..services.monitor_service import (
    build_monitor_payload,
)
from ..state import multicam_state


router = APIRouter()

logger = logging.getLogger("multicam.monitor")


# --------------------------------------------------
# MONITOR FRONTEND
# --------------------------------------------------

@router.get("/monitor")
async def monitor_dashboard():

    return FileResponse(
        MONITOR_PATH
    )


@router.get("/monitor.js")
async def monitor_javascript():

    return FileResponse(
        MONITOR_DIR / "monitor.js",
        media_type="application/javascript",
    )


# --------------------------------------------------
# MONITOR WEBSOCKET
# --------------------------------------------------

@router.websocket("/ws/monitor")
async def monitor_websocket(
    websocket: WebSocket,
):

    await websocket.accept()

    logger.info(
        "Monitor WebSocket connected"
    )

    try:

        # Send the current state immediately.
        payload = (
            await build_monitor_payload()
        )

        await websocket.send_json(
            payload
        )

        while True:

            # Wait until a new frame or relevant
            # state update is available.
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