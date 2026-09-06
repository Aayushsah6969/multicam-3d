from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent.parent

FRONTEND_DIR = BASE_DIR / "frontend"

CAMERA_CLIENT_DIR = FRONTEND_DIR / "camera-client"
CAMERA_CLIENT_PATH = CAMERA_CLIENT_DIR / "index.html"

MONITOR_DIR = FRONTEND_DIR / "monitor"
MONITOR_PATH = MONITOR_DIR / "index.html"

SHARED_DIR = FRONTEND_DIR / "shared"
NAVBAR_PATH = SHARED_DIR / "navbar.html"

HOME_DIR = FRONTEND_DIR / "home"
HOME_PATH = HOME_DIR / "index.html"


# --------------------------------------------------
# CAMERA CONFIGURATION
# --------------------------------------------------

MAX_CAMERAS = 3


# --------------------------------------------------
# WEBRTC CONFIGURATION
# --------------------------------------------------

ICE_SERVERS = []


# --------------------------------------------------
# MONITOR CONFIGURATION
# --------------------------------------------------

MONITOR_PREVIEW_FPS = 10
MONITOR_JPEG_QUALITY = 75