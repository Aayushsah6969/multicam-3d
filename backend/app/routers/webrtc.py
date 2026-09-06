import logging

from fastapi import (
    APIRouter,
    HTTPException,
)

from ..models import (
    WebRTCAnswer,
    WebRTCOffer,
)
from ..state import multicam_state
from ..webrtc import create_peer_connection


router = APIRouter()

logger = logging.getLogger("multicam.webrtc.router")


# --------------------------------------------------
# WEBRTC SIGNALING
# --------------------------------------------------

@router.post(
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