import time

from fastapi import APIRouter
from fastapi.responses import FileResponse

from ..config import (
    HOME_DIR,
    HOME_PATH,
    MAX_CAMERAS,
    SHARED_DIR,
)
from ..state import multicam_state


router = APIRouter()


# --------------------------------------------------
# HOME
# --------------------------------------------------

@router.get("/")
async def home():

    return FileResponse(
        HOME_PATH
    )


@router.get("/home.js")
async def home_javascript():

    return FileResponse(
        HOME_DIR / "home.js",
        media_type=(
            "application/javascript"
        ),
    )


# --------------------------------------------------
# SHARED FRONTEND COMPONENTS
# --------------------------------------------------

@router.get("/navbar")
async def navbar():

    return FileResponse(
        SHARED_DIR / "navbar.html",
        media_type="text/html",
    )


# --------------------------------------------------
# SYSTEM ENDPOINTS
# --------------------------------------------------

@router.get("/health")
async def health():

    return {
        "status": "healthy",
        "time": time.time(),
    }


@router.get("/api/status")
async def system_status():

    return {
        "status": "healthy",
        "max_cameras": MAX_CAMERAS,
        "cameras": multicam_state.get_status(),
    }