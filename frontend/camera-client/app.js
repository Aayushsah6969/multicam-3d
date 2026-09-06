const localVideo =
    document.getElementById("localVideo");

const startButton =
    document.getElementById("startButton");

const stopButton =
    document.getElementById("stopButton");

const cameraIdElement =
    document.getElementById("cameraId");

const statusDot =
    document.getElementById("statusDot");

const statusText =
    document.getElementById("statusText");

const statusDetail =
    document.getElementById("statusDetail");

const previewLabel =
    document.getElementById("previewLabel");

const previewPlaceholder =
    document.getElementById(
        "previewPlaceholder"
    );

const serverConnection =
    document.getElementById(
        "serverConnection"
    );

const webrtcConnection =
    document.getElementById(
        "webrtcConnection"
    );


let localStream = null;
let peerConnection = null;
let controlSocket = null;

let cameraId = null;
let sessionId = null;

let heartbeatTimer = null;
let serverWatchdogTimer = null;

let lastServerActivity = null;

let isStopping = false;
let isStreaming = false;


// --------------------------------------------------
// CONFIGURATION
// --------------------------------------------------

const HEARTBEAT_INTERVAL = 5000;

// If no server activity is received within this
// duration, consider the server unreachable.
const SERVER_TIMEOUT = 15000;


const LATENCY_INTERVAL = 3000;

let latencyTimer = null;


// --------------------------------------------------
// STATUS UI
// --------------------------------------------------

function setStatus(
    text,
    detail,
    state = "idle",
) {

    statusText.textContent = text;
    statusDetail.textContent = detail;

    const colors = {
        idle: "bg-slate-400",
        connecting: "bg-yellow-400",
        connected: "bg-emerald-500",
        error: "bg-red-500",
    };

    statusDot.className =
        `h-3 w-3 rounded-full ${colors[state] ||
        colors.idle
        }`;

}


// --------------------------------------------------
// CONNECTION UI
// --------------------------------------------------

function setServerConnection(
    text,
    connected = false,
) {

    serverConnection.textContent = text;

    serverConnection.className =
        connected
            ? "font-medium text-emerald-600"
            : "font-medium text-red-600";

}


function setWebRTCConnection(
    text,
    connected = false,
) {

    webrtcConnection.textContent = text;

    if (connected) {

        webrtcConnection.className =
            "font-medium text-emerald-600";

        return;

    }

    if (text === "—") {

        webrtcConnection.className =
            "font-medium text-slate-500";

        return;

    }

    webrtcConnection.className =
        "font-medium text-slate-600";

}


// --------------------------------------------------
// PREVIEW UI
// --------------------------------------------------

function showPreview() {

    previewPlaceholder.classList.add(
        "hidden"
    );

    previewLabel.textContent =
        "LOCAL PREVIEW";

    previewLabel.className =
        (
            "rounded-full bg-emerald-50 " +
            "px-3 py-1 text-xs font-medium " +
            "text-emerald-600"
        );

}


function hidePreview() {

    previewPlaceholder.classList.remove(
        "hidden"
    );

    previewLabel.textContent =
        "IDLE";

    previewLabel.className =
        (
            "rounded-full bg-slate-100 " +
            "px-3 py-1 text-xs font-medium " +
            "text-slate-500"
        );

}


// --------------------------------------------------
// SERVER ACTIVITY
// --------------------------------------------------

function recordServerActivity() {

    lastServerActivity = Date.now();

}


// --------------------------------------------------
// SERVER WATCHDOG
// --------------------------------------------------

function startServerWatchdog() {

    stopServerWatchdog();

    lastServerActivity = Date.now();

    serverWatchdogTimer = setInterval(
        () => {

            if (!isStreaming) {
                return;
            }

            if (
                lastServerActivity === null
            ) {
                return;
            }

            const elapsed =
                Date.now() -
                lastServerActivity;

            if (
                elapsed >
                SERVER_TIMEOUT
            ) {

                console.error(
                    "Server activity timeout"
                );

                handleServerConnectionLost(
                    "No response from server."
                );

            }

        },
        1000,
    );

}


function stopServerWatchdog() {

    if (
        serverWatchdogTimer !== null
    ) {

        clearInterval(
            serverWatchdogTimer
        );

        serverWatchdogTimer = null;

    }

    lastServerActivity = null;

}


// --------------------------------------------------
// SERVER CONNECTION FAILURE
// --------------------------------------------------

async function handleServerConnectionLost(
    reason,
) {

    if (
        isStopping ||
        !isStreaming
    ) {
        return;
    }

    console.error(
        "Server connection lost:",
        reason
    );

    isStopping = true;

    setStatus(
        "Server connection lost",
        reason,
        "error",
    );

    setServerConnection(
        "Disconnected",
        false,
    );

    setWebRTCConnection(
        "Disconnected",
        false,
    );

    await cleanupLocalResources();

    cameraId = null;
    sessionId = null;

    cameraIdElement.textContent =
        "Not connected";

    startButton.disabled = false;
    stopButton.disabled = true;

    isStreaming = false;
    isStopping = false;

}


// --------------------------------------------------
// CAMERA SLOT ALLOCATION
// --------------------------------------------------

async function requestCameraSlot() {

    const response = await fetch(
        "/api/cameras/connect",
        {
            method: "POST",

            headers: {
                "Content-Type":
                    "application/json",
            },

            body: JSON.stringify({}),
        },
    );

    const data =
        await response.json();

    if (!response.ok) {

        throw new Error(
            data.detail ||
            "Could not obtain a camera slot"
        );

    }

    cameraId = data.camera_id;
    sessionId = data.session_id;

    cameraIdElement.textContent =
        cameraId;

}


// --------------------------------------------------
// CAMERA ACCESS
// --------------------------------------------------

async function startLocalCamera() {

    localStream =
        await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: {
                    ideal: "environment",
                },
            },
            audio: false,
        });

    localVideo.srcObject =
        localStream;

    showPreview();

}


// --------------------------------------------------
// CONTROL WEBSOCKET
// --------------------------------------------------

function connectControlSocket() {

    return new Promise(
        (
            resolve,
            reject,
        ) => {

            const protocol =
                window.location.protocol ===
                    "https:"
                    ? "wss:"
                    : "ws:";


            const url =
                (
                    `${protocol}//` +
                    `${window.location.host}` +
                    `/ws/camera/${cameraId}` +
                    `/${sessionId}`
                );


            controlSocket =
                new WebSocket(url);


            controlSocket.onopen = () => {

                console.log(
                    "Control WebSocket connected"
                );

                recordServerActivity();

                startHeartbeat();

                startLatencyMeasurement();

                setServerConnection(
                    "Connected",
                    true,
                );

                resolve();

            };


            controlSocket.onerror =
                error => {

                    console.error(
                        "Control WebSocket error:",
                        error
                    );

                    // If the initial connection has not
                    // completed yet, reject start.
                    if (!isStreaming) {

                        reject(
                            new Error(
                                "Could not connect to server."
                            )
                        );

                    }

                };


            controlSocket.onmessage =
                event => {

                    recordServerActivity();

                    try {

                        const data =
                            JSON.parse(
                                event.data
                            );


                        if (
                            data.type === "ping"
                        ) {

                            sendHeartbeat();

                        }


                        else if (
                            data.type === "latency_pong"
                        ) {

                            const clientTime =
                                Number(
                                    data.client_time
                                );

                            if (
                                Number.isFinite(
                                    clientTime
                                )
                            ) {

                                const latencyMs =
                                    Date.now() -
                                    clientTime;

                                reportLatency(
                                    latencyMs
                                );

                            }

                        }

                    } catch (error) {

                        console.error(
                            "WebSocket message error:",
                            error
                        );

                    }

                };


            controlSocket.onclose =
                () => {

                    console.log(
                        "Control WebSocket closed"
                    );

                    stopHeartbeat();


                    if (
                        !isStopping &&
                        isStreaming
                    ) {

                        handleServerConnectionLost(
                            "Control connection to the server was closed."
                        );

                    }

                };

        }
    );

}


// --------------------------------------------------
// HEARTBEAT
// --------------------------------------------------

function sendHeartbeat() {

    if (
        controlSocket === null ||
        controlSocket.readyState !==
        WebSocket.OPEN
    ) {
        return;
    }


    controlSocket.send(
        JSON.stringify({
            type: "heartbeat",
            client_time: Date.now(),
        })
    );

}


function startHeartbeat() {

    stopHeartbeat();

    heartbeatTimer =
        setInterval(
            sendHeartbeat,
            HEARTBEAT_INTERVAL,
        );

}


function stopHeartbeat() {

    if (
        heartbeatTimer !== null
    ) {

        clearInterval(
            heartbeatTimer
        );

        heartbeatTimer = null;

    }

}


// --------------------------------------------------
// LATENCY MEASUREMENT
// --------------------------------------------------

function sendLatencyPing() {

    if (
        controlSocket === null ||
        controlSocket.readyState !==
        WebSocket.OPEN
    ) {
        return;
    }


    controlSocket.send(
        JSON.stringify({
            type: "latency_ping",
            client_time: Date.now(),
        })
    );

}


function reportLatency(
    latencyMs,
) {

    if (
        controlSocket === null ||
        controlSocket.readyState !==
        WebSocket.OPEN
    ) {
        return;
    }


    controlSocket.send(
        JSON.stringify({
            type: "latency_report",
            latency_ms: latencyMs,
            measured_at: Date.now(),
        })
    );

}


function startLatencyMeasurement() {

    stopLatencyMeasurement();


    // Take one measurement immediately.
    sendLatencyPing();


    latencyTimer =
        setInterval(
            sendLatencyPing,
            LATENCY_INTERVAL,
        );

}


function stopLatencyMeasurement() {

    if (
        latencyTimer !== null
    ) {

        clearInterval(
            latencyTimer
        );

        latencyTimer = null;

    }

}

// --------------------------------------------------
// WEBRTC
// --------------------------------------------------

async function createWebRTCConnection() {

    peerConnection =
        new RTCPeerConnection({
            iceServers: [],
        });


    localStream
        .getTracks()
        .forEach(
            track => {

                peerConnection.addTrack(
                    track,
                    localStream,
                );

            }
        );


    peerConnection.onconnectionstatechange =
        () => {

            const state =
                peerConnection.connectionState;

            console.log(
                "WebRTC state:",
                state
            );


            setWebRTCConnection(
                state,
                state === "connected",
            );


            if (
                state === "connected"
            ) {

                recordServerActivity();

                setStatus(
                    "Streaming",
                    `${cameraId} is connected and streaming.`,
                    "connected",
                );

            }


            if (
                state === "failed"
            ) {

                if (
                    !isStopping &&
                    isStreaming
                ) {

                    handleServerConnectionLost(
                        "WebRTC connection failed."
                    );

                }

            }


            if (
                state === "closed"
            ) {

                if (
                    !isStopping &&
                    isStreaming
                ) {

                    handleServerConnectionLost(
                        "WebRTC connection was closed."
                    );

                }

            }

        };


    const offer =
        await peerConnection.createOffer();


    await peerConnection.setLocalDescription(
        offer
    );


    await waitForIceGatheringComplete(
        peerConnection
    );


    const response = await fetch(
        "/api/webrtc/offer",
        {
            method: "POST",

            headers: {
                "Content-Type":
                    "application/json",
            },

            body: JSON.stringify({
                camera_id: cameraId,
                session_id: sessionId,
                sdp:
                    peerConnection
                        .localDescription
                        .sdp,
                type:
                    peerConnection
                        .localDescription
                        .type,
            }),
        }
    );


    const answer =
        await response.json();


    if (!response.ok) {

        throw new Error(
            answer.detail ||
            "WebRTC negotiation failed"
        );

    }


    recordServerActivity();


    await peerConnection.setRemoteDescription(
        new RTCSessionDescription({
            sdp: answer.sdp,
            type: answer.type,
        })
    );

}


// --------------------------------------------------
// ICE WAIT
// --------------------------------------------------

function waitForIceGatheringComplete(
    pc,
) {

    return new Promise(
        resolve => {

            if (
                pc.iceGatheringState ===
                "complete"
            ) {

                resolve();

                return;

            }


            const timeout =
                setTimeout(
                    resolve,
                    3000,
                );


            pc.addEventListener(
                "icegatheringstatechange",
                function handler() {

                    if (
                        pc.iceGatheringState ===
                        "complete"
                    ) {

                        clearTimeout(
                            timeout
                        );

                        pc.removeEventListener(
                            "icegatheringstatechange",
                            handler,
                        );

                        resolve();

                    }

                }
            );

        }
    );

}


// --------------------------------------------------
// START CAMERA
// --------------------------------------------------

async function startCamera() {

    try {

        isStopping = false;

        startButton.disabled = true;

        setStatus(
            "Starting",
            "Requesting camera slot...",
            "connecting",
        );

        setServerConnection(
            "Connecting",
            false,
        );


        await requestCameraSlot();


        setStatus(
            "Starting",
            `${cameraId} assigned. Opening camera...`,
            "connecting",
        );


        await startLocalCamera();


        setStatus(
            "Starting",
            "Connecting to server...",
            "connecting",
        );


        await connectControlSocket();


        setStatus(
            "Starting",
            "Negotiating WebRTC...",
            "connecting",
        );


        await createWebRTCConnection();


        isStreaming = true;

        stopButton.disabled = false;

        startServerWatchdog();

    } catch (error) {

        console.error(
            "Start camera error:",
            error
        );


        setStatus(
            "Error",
            error.message,
            "error",
        );


        await cleanupLocalResources();


        cameraId = null;
        sessionId = null;

        cameraIdElement.textContent =
            "Not connected";

        setServerConnection(
            "Disconnected",
            false,
        );

        setWebRTCConnection(
            "—"
        );

        startButton.disabled = false;
        stopButton.disabled = true;

        isStreaming = false;

    }

}


// --------------------------------------------------
// STOP CAMERA
// --------------------------------------------------

async function stopCamera() {

    if (!isStreaming) {
        return;
    }


    isStopping = true;

    stopButton.disabled = true;

    setStatus(
        "Stopping",
        "Closing camera connection...",
        "connecting",
    );


    stopServerWatchdog();


    // Attempt server-side cleanup.
    if (
        cameraId !== null &&
        sessionId !== null
    ) {

        try {

            await fetch(
                (
                    `/api/cameras/${cameraId}` +
                    `/disconnect?session_id=` +
                    encodeURIComponent(
                        sessionId
                    )
                ),
                {
                    method: "POST",
                }
            );

        } catch (error) {

            // Server may already be unavailable.
            console.warn(
                "Server disconnect request failed:",
                error
            );

        }

    }


    await cleanupLocalResources();


    cameraId = null;
    sessionId = null;

    isStreaming = false;

    cameraIdElement.textContent =
        "Not connected";

    setServerConnection(
        "Offline",
        false,
    );

    setWebRTCConnection(
        "—"
    );

    hidePreview();


    setStatus(
        "Ready",
        "Camera is not streaming.",
        "idle",
    );


    startButton.disabled = false;
    stopButton.disabled = true;

    isStopping = false;

}


// --------------------------------------------------
// CLEANUP
// --------------------------------------------------

async function cleanupLocalResources() {

    stopHeartbeat();
stopLatencyMeasurement();
stopServerWatchdog();


    if (
        controlSocket !== null
    ) {

        controlSocket.onclose = null;

        controlSocket.close();

        controlSocket = null;

    }


    if (
        peerConnection !== null
    ) {

        peerConnection.onconnectionstatechange =
            null;

        peerConnection.close();

        peerConnection = null;

    }


    if (
        localStream !== null
    ) {

        localStream
            .getTracks()
            .forEach(
                track => track.stop()
            );

        localStream = null;

        localVideo.srcObject = null;

    }


    hidePreview();

}


// --------------------------------------------------
// BUTTON EVENTS
// --------------------------------------------------

startButton.addEventListener(
    "click",
    startCamera,
);


stopButton.addEventListener(
    "click",
    stopCamera,
);