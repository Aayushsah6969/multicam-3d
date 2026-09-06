const cameraGrid =
    document.getElementById("cameraGrid");

const connectedCountElement =
    document.getElementById("connectedCount");

const totalFramesElement =
    document.getElementById("totalFrames");

const maxCamerasElement =
    document.getElementById("maxCameras");

const monitorIndicator =
    document.getElementById(
        "monitorIndicator"
    );

const monitorStatus =
    document.getElementById(
        "monitorStatus"
    );

const lastUpdate =
    document.getElementById(
        "lastUpdate"
    );


let monitorSocket = null;


// --------------------------------------------------
// CAMERA CARD
// --------------------------------------------------

function createCameraCard(
    cameraId,
) {

    const cameraNumber =
        cameraId.replace(
            "camera_",
            ""
        );

    return `
        <article
            id="${cameraId}-card"
            class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
        >

            <div
                class="flex items-center justify-between border-b border-slate-200 px-4 py-4"
            >

                <div>

                    <h2 class="font-semibold">
                        Camera ${cameraNumber}
                    </h2>

                    <p
                        id="${cameraId}-connection"
                        class="mt-1 text-xs text-slate-500"
                    >
                        Available
                    </p>

                </div>


                <span
                    id="${cameraId}-badge"
                    class="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-500"
                >
                    AVAILABLE
                </span>

            </div>


            <div
                class="relative aspect-video bg-slate-900"
            >

                <img
                    id="${cameraId}-frame"
                    class="hidden h-full w-full object-contain"
                    alt="Camera ${cameraNumber}"
                >


                <div
                    id="${cameraId}-empty"
                    class="absolute inset-0 flex flex-col items-center justify-center text-sm text-slate-400"
                >

                    <p class="font-medium">
                        No live frame
                    </p>

                    <p
                        class="mt-1 text-xs text-slate-500"
                    >
                        Waiting for camera connection
                    </p>

                </div>

            </div>


            <div
                class="grid grid-cols-2 border-t border-slate-200 sm:grid-cols-4"
            >

                <div class="p-3">

                    <p
                        class="text-xs font-medium text-slate-500"
                    >
                        FPS
                    </p>

                    <p
                        id="${cameraId}-fps"
                        class="mt-1 font-semibold"
                    >
                        —
                    </p>

                </div>


                <div
                    class="border-l border-slate-200 p-3"
                >

                    <p
                        class="text-xs font-medium text-slate-500"
                    >
                        LATENCY
                    </p>

                    <p
                        id="${cameraId}-latency"
                        class="mt-1 font-semibold"
                    >
                        —
                    </p>

                </div>


                <div
                    class="border-t border-slate-200 p-3 sm:border-l sm:border-t-0"
                >

                    <p
                        class="text-xs font-medium text-slate-500"
                    >
                        FRAMES
                    </p>

                    <p
                        id="${cameraId}-frames"
                        class="mt-1 font-semibold"
                    >
                        0
                    </p>

                </div>


                <div
                    class="border-l border-t border-slate-200 p-3 sm:border-t-0"
                >

                    <p
                        class="text-xs font-medium text-slate-500"
                    >
                        WEBRTC
                    </p>

                    <p
                        id="${cameraId}-webrtc"
                        class="mt-1 truncate font-semibold text-slate-600"
                    >
                        —
                    </p>

                </div>

            </div>

        </article>
    `;

}


// --------------------------------------------------
// CREATE DYNAMIC GRID
// --------------------------------------------------

function initializeCameraGrid(
    maxCameras,
) {

    cameraGrid.innerHTML = "";


    for (
        let index = 1;
        index <= maxCameras;
        index++
    ) {

        const cameraId =
            `camera_${index}`;


        cameraGrid.insertAdjacentHTML(
            "beforeend",
            createCameraCard(
                cameraId
            )
        );

    }

}


// --------------------------------------------------
// MONITOR CONNECTION UI
// --------------------------------------------------

function setMonitorConnected(
    connected,
) {

    if (connected) {

        monitorIndicator.className =
            "h-3 w-3 rounded-full bg-emerald-400";

        monitorStatus.textContent =
            "Connected";

    } else {

        monitorIndicator.className =
            "h-3 w-3 rounded-full bg-red-500";

        monitorStatus.textContent =
            "Disconnected";

    }

}


// --------------------------------------------------
// UPDATE CAMERA
// --------------------------------------------------

function updateCamera(
    cameraId,
    camera,
) {

    const badge =
        document.getElementById(
            `${cameraId}-badge`
        );

    const connection =
        document.getElementById(
            `${cameraId}-connection`
        );

    const fps =
        document.getElementById(
            `${cameraId}-fps`
        );

    const latency =
        document.getElementById(
            `${cameraId}-latency`
        );

    const frames =
        document.getElementById(
            `${cameraId}-frames`
        );

    const webrtc =
        document.getElementById(
            `${cameraId}-webrtc`
        );

    const image =
        document.getElementById(
            `${cameraId}-frame`
        );

    const empty =
        document.getElementById(
            `${cameraId}-empty`
        );


    if (!camera) {

        return;

    }


    const connected =
        camera.connected === true;

    const available =
        camera.available === true;


    if (available) {

        badge.textContent =
            "AVAILABLE";

        badge.className =
            (
                "rounded-full bg-slate-100 " +
                "px-3 py-1 text-xs font-semibold " +
                "text-slate-500"
            );

        connection.textContent =
            "Camera slot available";

    } else if (connected) {

        badge.textContent =
            "ONLINE";

        badge.className =
            (
                "rounded-full bg-emerald-100 " +
                "px-3 py-1 text-xs font-semibold " +
                "text-emerald-700"
            );

        connection.textContent =
            "Receiving stream";

    } else {

        badge.textContent =
            "CONNECTING";

        badge.className =
            (
                "rounded-full bg-yellow-100 " +
                "px-3 py-1 text-xs font-semibold " +
                "text-yellow-700"
            );

        connection.textContent =
            camera.connection_state ||
            "Connecting";

    }


    const fpsValue =
        camera.estimated_fps || 0;

    fps.textContent =
        fpsValue > 0
            ? `${fpsValue.toFixed(1)}`
            : "—";


    const latencyValue =
        camera.latency_ms;

    latency.textContent =
        Number.isFinite(
            latencyValue
        )
            ? `${latencyValue.toFixed(1)} ms`
            : "—";


    frames.textContent =
        (
            camera.frames_received || 0
        ).toLocaleString();


    webrtc.textContent =
        camera.connection_state || "—";


    if (camera.frame) {

        image.src =
            (
                "data:image/jpeg;base64," +
                camera.frame
            );

        image.classList.remove(
            "hidden"
        );

        empty.classList.add(
            "hidden"
        );

    } else {

        image.classList.add(
            "hidden"
        );

        empty.classList.remove(
            "hidden"
        );

    }

}


// --------------------------------------------------
// DASHBOARD UPDATE
// --------------------------------------------------

function updateDashboard(
    data,
) {

    const maxCameras =
        data.max_cameras;


    if (
        cameraGrid.children.length !==
        maxCameras
    ) {

        initializeCameraGrid(
            maxCameras
        );

    }


    let connectedCount = 0;
    let totalFrames = 0;


    for (
        let index = 1;
        index <= maxCameras;
        index++
    ) {

        const cameraId =
            `camera_${index}`;

        const camera =
            data.cameras[cameraId];


        updateCamera(
            cameraId,
            camera,
        );


        if (
            camera?.connected === true
        ) {

            connectedCount++;

        }


        totalFrames +=
            camera?.frames_received || 0;

    }


    connectedCountElement.textContent =
        `${connectedCount} / ${maxCameras}`;


    totalFramesElement.textContent =
        totalFrames.toLocaleString();


    maxCamerasElement.textContent =
        maxCameras;


    lastUpdate.textContent =
        new Date().toLocaleTimeString();

}


// --------------------------------------------------
// WEBSOCKET
// --------------------------------------------------

function connectMonitor() {

    const protocol =
        window.location.protocol === "https:"
            ? "wss:"
            : "ws:";


    const socketUrl =
        (
            `${protocol}//` +
            `${window.location.host}` +
            "/ws/monitor"
        );


    monitorSocket =
        new WebSocket(socketUrl);


    monitorSocket.onopen = () => {

        console.log(
            "Monitor WebSocket connected"
        );

        setMonitorConnected(
            true
        );

    };


    monitorSocket.onmessage =
        event => {

            try {

                const data =
                    JSON.parse(
                        event.data
                    );


                if (
                    data.type ===
                    "monitor_update"
                ) {

                    updateDashboard(
                        data
                    );

                }

            } catch (error) {

                console.error(
                    "Monitor message error:",
                    error
                );

            }

        };


    monitorSocket.onerror =
        error => {

            console.error(
                "Monitor WebSocket error:",
                error
            );

        };


    monitorSocket.onclose = () => {

        console.warn(
            "Monitor WebSocket disconnected"
        );

        setMonitorConnected(
            false
        );

        handleServerDisconnected();

    };

}


function handleServerDisconnected() {

    console.warn(
        "Monitor lost connection to server"
    );


    connectedCountElement.textContent =
        "0 / —";

    totalFramesElement.textContent =
        "0";

    maxCamerasElement.textContent =
        "—";

    lastUpdate.textContent =
        "Server disconnected";


    const cameraCards =
        cameraGrid.querySelectorAll(
            "article"
        );


    cameraCards.forEach(
        card => {

            const cameraId =
                card.id.replace(
                    "-card",
                    ""
                );


            const frame =
                document.getElementById(
                    `${cameraId}-frame`
                );

            const emptyState =
                document.getElementById(
                    `${cameraId}-empty`
                );

            const badge =
                document.getElementById(
                    `${cameraId}-badge`
                );

            const connection =
                document.getElementById(
                    `${cameraId}-connection`
                );

            const fps =
                document.getElementById(
                    `${cameraId}-fps`
                );

            const latency =
                document.getElementById(
                    `${cameraId}-latency`
                );

            const frames =
                document.getElementById(
                    `${cameraId}-frames`
                );

            const webrtc =
                document.getElementById(
                    `${cameraId}-webrtc`
                );


            frame.removeAttribute(
                "src"
            );

            frame.classList.add(
                "hidden"
            );

            emptyState.classList.remove(
                "hidden"
            );


            badge.textContent =
                "OFFLINE";

            badge.className =
                (
                    "rounded-full bg-red-100 " +
                    "px-3 py-1 text-xs font-semibold " +
                    "text-red-700"
                );


            connection.textContent =
                "Server unavailable";


            fps.textContent =
                "—";

            latency.textContent =
                "—";

            frames.textContent =
                "0";

            webrtc.textContent =
                "—";

        }
    );

}


connectMonitor();