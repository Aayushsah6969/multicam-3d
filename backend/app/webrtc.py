import asyncio
import logging

from aiortc import (
    RTCPeerConnection,
    RTCSessionDescription,
)
from aiortc.contrib.media import MediaBlackhole

from .config import ICE_SERVERS
from .models import WebRTCAnswer
from .state import multicam_state


logger = logging.getLogger("multicam.webrtc")


peer_connections: dict[
    str,
    RTCPeerConnection,
] = {}

peer_connection_sessions: dict[
    str,
    str,
] = {}

frame_tasks: dict[
    str,
    asyncio.Task,
] = {}


async def receive_video_frames(
    camera_id: str,
    session_id: str,
    track,
):

    logger.info(
        "Frame receiver started: %s",
        camera_id,
    )

    try:

        while True:

            frame = await track.recv()

            image = frame.to_ndarray(
                format="bgr24"
            )

            updated = (
                await multicam_state.update_frame(
                    camera_id=camera_id,
                    session_id=session_id,
                    frame=image,
                )
            )

            # Session is no longer valid.
            if not updated:

                logger.info(
                    "Stopping old frame receiver: %s",
                    camera_id,
                )

                break

    except asyncio.CancelledError:

        logger.info(
            "Frame receiver cancelled: %s",
            camera_id,
        )

        raise

    except Exception as error:

        logger.exception(
            "Frame receiver failed for %s: %s",
            camera_id,
            error,
        )


async def create_peer_connection(
    camera_id: str,
    session_id: str,
    offer_sdp: str,
    offer_type: str,
) -> WebRTCAnswer:

    if not multicam_state.validate_session(
        camera_id,
        session_id,
    ):

        raise ValueError(
            "Invalid or expired camera session"
        )

    # Remove any old connection for the same slot.
    await close_peer_connection(
        camera_id,
        release_slot=False,
    )

    pc = RTCPeerConnection()

    peer_connections[camera_id] = pc

    peer_connection_sessions[
        camera_id
    ] = session_id

    multicam_state.mark_connection_state(
        camera_id,
        session_id,
        "connecting",
    )


    @pc.on("connectionstatechange")
    async def on_connection_state_change():

        state = pc.connectionState

        logger.info(
            "WebRTC state | %s | %s",
            camera_id,
            state,
        )

        # Ignore callbacks from an old session.
        if (
            peer_connection_sessions.get(
                camera_id
            ) != session_id
        ):
            return

        multicam_state.mark_connection_state(
            camera_id,
            session_id,
            state,
        )

        if state == "connected":

            multicam_state.mark_connected(
                camera_id,
                session_id,
            )

        elif state in (
            "failed",
            "closed",
        ):

            await close_peer_connection(
                camera_id,
                release_slot=True,
                expected_session_id=session_id,
            )


    @pc.on("track")
    def on_track(track):

        logger.info(
            "Track received | %s | %s",
            camera_id,
            track.kind,
        )

        if track.kind != "video":
            return

        task = asyncio.create_task(
            receive_video_frames(
                camera_id,
                session_id,
                track,
            )
        )

        frame_tasks[camera_id] = task


    offer = RTCSessionDescription(
        sdp=offer_sdp,
        type=offer_type,
    )

    await pc.setRemoteDescription(
        offer
    )

    answer = await pc.createAnswer()

    await pc.setLocalDescription(
        answer
    )

    return WebRTCAnswer(
        sdp=pc.localDescription.sdp,
        type=pc.localDescription.type,
    )


async def close_peer_connection(
    camera_id: str,
    release_slot: bool = True,
    expected_session_id: str | None = None,
):

    current_session_id = (
        peer_connection_sessions.get(
            camera_id
        )
    )

    # Do not allow an old callback to close a
    # newer connection occupying the same slot.
    if (
        expected_session_id is not None
        and current_session_id != expected_session_id
    ):
        return

    task = frame_tasks.pop(
        camera_id,
        None,
    )

    if task is not None:

        task.cancel()

        try:
            await task

        except asyncio.CancelledError:
            pass


    pc = peer_connections.pop(
        camera_id,
        None,
    )

    session_id = peer_connection_sessions.pop(
        camera_id,
        None,
    )

    if pc is not None:

        try:

            await pc.close()

        except Exception as error:

            logger.exception(
                "Error closing %s: %s",
                camera_id,
                error,
            )


    if (
        release_slot
        and session_id is not None
    ):

        await multicam_state.release_camera_slot(
            camera_id,
            session_id,
        )


async def close_all_peer_connections():

    camera_ids = list(
        peer_connections.keys()
    )

    for camera_id in camera_ids:

        await close_peer_connection(
            camera_id,
            release_slot=False,
        )

    logger.info(
        "All WebRTC peer connections closed"
    )