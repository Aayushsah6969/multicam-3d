from pydantic import BaseModel


# --------------------------------------------------
# CAMERA SESSION
# --------------------------------------------------

class CameraSessionRequest(BaseModel):
    pass


class CameraSessionResponse(BaseModel):

    camera_id: str
    session_id: str


# --------------------------------------------------
# WEBRTC SIGNALING
# --------------------------------------------------

class WebRTCOffer(BaseModel):

    camera_id: str
    session_id: str

    sdp: str
    type: str


class WebRTCAnswer(BaseModel):

    sdp: str
    type: str