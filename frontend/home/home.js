async function loadNavbar() {

    const container =
        document.getElementById(
            "navbar-container"
        );

    try {

        const response =
            await fetch("/navbar");

        if (!response.ok) {

            throw new Error(
                "Could not load navbar"
            );

        }

        container.innerHTML =
            await response.text();

    } catch (error) {

        console.error(
            "Navbar loading failed:",
            error
        );

    }

}


async function loadSystemStatus() {

    const statusBadge =
        document.getElementById(
            "server-status"
        );

    try {

        const healthResponse =
            await fetch(
                "/health",
                {
                    cache: "no-store",
                }
            );

        if (!healthResponse.ok) {

            throw new Error(
                "Health check failed"
            );

        }

        const healthData =
            await healthResponse.json();


        statusBadge.textContent =
            "Server Online";

        statusBadge.className =
            (
                "rounded-full bg-green-100 " +
                "px-3 py-1 text-xs font-semibold " +
                "text-green-700"
            );


        document.getElementById(
            "info-server"
        ).textContent =
            healthData.status;


        const statusResponse =
            await fetch(
                "/api/status",
                {
                    cache: "no-store",
                }
            );

        if (!statusResponse.ok) {

            throw new Error(
                "Could not fetch API status"
            );

        }

        const data =
            await statusResponse.json();


        document.getElementById(
            "info-max-cameras"
        ).textContent =
            data.max_cameras;


        const cameras =
            Object.values(
                data.cameras
            );


        const connected =
            cameras.filter(
                camera =>
                    camera.connected
            ).length;


        document.getElementById(
            "info-connected"
        ).textContent =
            connected;


    } catch (error) {

        console.error(
            "Status loading failed:",
            error
        );

        statusBadge.textContent =
            "Server Offline";

        statusBadge.className =
            (
                "rounded-full bg-red-100 " +
                "px-3 py-1 text-xs font-semibold " +
                "text-red-700"
            );


        document.getElementById(
            "info-server"
        ).textContent =
            "Offline";

        document.getElementById(
            "info-max-cameras"
        ).textContent =
            "—";

        document.getElementById(
            "info-connected"
        ).textContent =
            "—";

    }

}


document.addEventListener(
    "DOMContentLoaded",
    async () => {

        await loadNavbar();

        await loadSystemStatus();

    }
);