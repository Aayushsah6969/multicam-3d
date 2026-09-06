import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .routers.cameras import router as cameras_router
from .routers.monitor import router as monitor_router
from .routers.system import router as system_router
from .routers.webrtc import router as webrtc_router
from .webrtc import close_all_peer_connections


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
# ROUTERS
# --------------------------------------------------

app.include_router(system_router)

app.include_router(cameras_router)

app.include_router(webrtc_router)

app.include_router(monitor_router)