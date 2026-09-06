
# MultiCam-3D

> Semester Project — Phase 1 Complete  
> Multi-smartphone camera streaming infrastructure for a future 3D reconstruction system.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Project Goal](#project-goal)
- [Long-Term Vision](#long-term-vision)
- [Phase 1 Objective](#phase-1-objective)
- [Phase 1 Final Status](#phase-1-final-status)
- [What Was Built](#what-was-built)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Technology Stack](#technology-stack)
- [How the System Works](#how-the-system-works)
- [Multi-Camera Management](#multi-camera-management)
- [Automatic Camera ID Assignment](#automatic-camera-id-assignment)
- [MAX_CAMERAS Configuration](#max_cameras-configuration)
- [WebRTC Video Streaming](#webrtc-video-streaming)
- [WebSocket Control Channel](#websocket-control-channel)
- [HTTPS and Browser Camera Access](#https-and-browser-camera-access)
- [SSL Certificates](#ssl-certificates)
- [Why HTTP Did Not Work](#why-http-did-not-work)
- [Frame Handling](#frame-handling)
- [Is the Server Storing the Video?](#is-the-server-storing-the-video)
- [Monitor Dashboard](#monitor-dashboard)
- [Home Page and Navigation](#home-page-and-navigation)
- [Latency Measurement](#latency-measurement)
- [Browser-Specific Latency Observation](#browser-specific-latency-observation)
- [Server Shutdown Detection](#server-shutdown-detection)
- [Continuous Request Bug and Its Resolution](#continuous-request-bug-and-its-resolution)
- [Backend Refactoring](#backend-refactoring)
- [Why `asyncio` Is Used](#why-asyncio-is-used)
- [Important API Routes](#important-api-routes)
- [Server Startup](#server-startup)
- [How to Run the Project](#how-to-run-the-project)
- [Phase 1 Testing](#phase-1-testing)
- [Problems Encountered and Solutions](#problems-encountered-and-solutions)
- [What Was Intentionally Not Built Yet](#what-was-intentionally-not-built-yet)
- [Current Limitations](#current-limitations)
- [Phase 1 Deliverables](#phase-1-deliverables)
- [Phase 2 Direction](#phase-2-direction)
- [Conclusion](#conclusion)

---

# Project Overview

MultiCam-3D is a semester project focused on building a multi-smartphone camera system that can eventually be used as the input infrastructure for a larger 3D reconstruction pipeline.

The long-term idea is to allow multiple smartphones to act as cameras, stream their video to a central laptop/server, manage those cameras dynamically, monitor their status, collect synchronized visual information, and later use the captured data for 3D processing and reconstruction.

Phase 1 does **not** perform 3D reconstruction.

Phase 1 focuses on building a reliable foundation for the rest of the project.

The main result of Phase 1 is a working multi-camera streaming infrastructure where multiple phones can connect to a laptop server, receive automatically assigned camera identities, stream video through WebRTC, maintain a WebSocket control channel, and be monitored through a real-time dashboard.

---

# Project Goal

The complete project aims to progressively build a system like this:

```text
Multiple Smartphones
        │
        │ Camera Capture
        ▼
┌───────────────────────┐
│  Multi-Camera System  │
│                       │
│  Camera 1             │
│  Camera 2             │
│  Camera 3             │
│  ...                  │
└───────────┬───────────┘
            │
            │ WebRTC Video Streams
            │
            ▼
┌───────────────────────┐
│    Laptop Server      │
│                       │
│ Camera Management     │
│ Stream Reception      │
│ Frame Processing      │
│ Monitoring            │
│ Synchronization       │
└───────────┬───────────┘
            │
            ▼
 Future Processing Pipeline
            │
            ├── Camera Calibration
            ├── Synchronization
            ├── Feature Extraction
            ├── Feature Matching
            ├── Depth / Geometry
            ├── Point Cloud
            └── 3D Reconstruction
````

---

# Long-Term Vision

The project is being developed sequentially rather than trying to build the complete 3D system at once.

The overall development approach is:

```text
Phase 1
Multi-Camera Streaming Infrastructure
        ↓
Phase 2
Camera Calibration and Multi-Camera Geometry
        ↓
Phase 3
Synchronization and Data Preparation
        ↓
Phase 4+
3D Reconstruction / Advanced Processing
```

The exact later phases may evolve as the project develops, but Phase 1 provides the reusable infrastructure required before reliable multi-camera computer vision work can begin.

---

# Phase 1 Objective

The objective of Phase 1 was to answer the following practical questions:

* Can multiple smartphones connect to one laptop server?
* Can each smartphone receive a unique camera identity automatically?
* Can the number of supported cameras be controlled from one configuration value?
* Can the phones stream live camera video to the server?
* Can the server receive frames reliably?
* Can each camera's connection state be monitored?
* Can FPS and received frame counts be tracked?
* Can latency information be measured and exposed?
* Can the browser detect when the server disappears?
* Can the streaming process stop when the server is shut down?
* Can the monitor dashboard dynamically support additional cameras?
* Can the system avoid unnecessary frame requests when cameras are disconnected?
* Can the backend be organized cleanly enough to support later phases?

All major Phase 1 objectives were achieved.

---

# Phase 1 Final Status

## Phase 1 Status: COMPLETE

The final Phase 1 system supports:

* HTTPS access from smartphones.
* Browser camera access from phones.
* Multiple smartphone camera connections.
* Configurable maximum number of cameras.
* Automatic camera ID assignment.
* Stable camera IDs during an active connection.
* WebRTC-based video streaming.
* WebSocket-based control and heartbeat communication.
* Server-side frame reception.
* Latest-frame preview in the monitor.
* Frame count tracking.
* FPS estimation.
* Latency data tracking.
* Dynamic monitor cards based on configured camera capacity.
* Connection status monitoring.
* Automatic server shutdown detection on the phone side.
* Automatic stopping of the phone streaming process when the server becomes unavailable.
* Light-mode camera and monitor interfaces.
* Shared frontend navigation.
* Backend route/business-logic refactoring.
* No persistent recording of all received frames by default.

Phase 1 is therefore the completed **multi-camera communication and live streaming infrastructure milestone**.

---

# What Was Built

The following components were implemented.

## 1. FastAPI Server

A Python FastAPI application acts as the central server.

Its responsibilities include:

* Serving frontend pages.
* Managing API endpoints.
* Handling WebRTC signaling.
* Managing WebSocket connections.
* Managing camera state.
* Enforcing the maximum camera limit.
* Receiving video streams.
* Receiving and processing frames.
* Exposing camera status.
* Providing latest-frame access to the monitor.
* Managing peer connection cleanup.
* Cleaning up connections during server shutdown.

---

## 2. Smartphone Camera Client

A browser-based camera client is served through:

```text
/camera
```

A smartphone can open this page and use its browser camera functionality.

The client:

* Accesses the smartphone camera.
* Displays a local camera preview.
* Establishes a WebRTC connection.
* Communicates with the server.
* Receives an automatically assigned camera identity.
* Maintains a WebSocket control connection.
* Sends heartbeat-related communication.
* Detects server failure/disconnection.
* Stops the streaming process when the server is no longer available.

The camera interface was also redesigned to provide:

* Light mode.
* More space for the camera preview.
* A larger preview area.
* Simpler minimal styling.
* Tailwind-based styling without maintaining an additional CSS file.

---

## 3. Multi-Camera State Management

A centralized state system manages the current camera slots and their runtime information.

Each camera can maintain information such as:

```text
Camera ID
Connection state
WebSocket state
Frame count
Estimated FPS
Latest frame
Latency
Last latency time
Last frame time
Last heartbeat time
```

Conceptually:

```text
multicam_state
    │
    ├── camera_1
    │     ├── connected
    │     ├── websocket_connected
    │     ├── frames_received
    │     ├── estimated_fps
    │     ├── latest_frame
    │     └── latency_ms
    │
    ├── camera_2
    │     └── ...
    │
    └── camera_N
          └── ...
```

---

# Key Features

## Multi-Camera Support

The system is designed from the beginning to support more than two cameras.

The maximum number of cameras is controlled through configuration.

For example:

```python
MAX_CAMERAS = 3
```

Changing it to:

```python
MAX_CAMERAS = 4
```

or:

```python
MAX_CAMERAS = 5
```

allows the system architecture and frontend logic to work with the increased camera capacity without manually rewriting hardcoded `Camera 1`, `Camera 2`, `Camera 3` logic throughout the application.

The design goal was to avoid repeated manual changes later.

---

## Dynamic Camera Slots

Camera slots are generated according to the configured capacity.

For example:

```python
MAX_CAMERAS = 3
```

results conceptually in:

```text
camera_1
camera_2
camera_3
```

A monitor may therefore display:

```text
Connected Cameras: 1 / 3
```

and still show available slots for:

```text
Camera 2
Camera 3
```

When the value changes later, the system should adapt around the configuration rather than requiring multiple hardcoded changes.

---

# System Architecture

The Phase 1 architecture can be represented as:

```text
                    ┌────────────────────┐
                    │    Smartphone 1    │
                    │                    │
                    │ Browser Camera     │
                    └─────────┬──────────┘
                              │
                         HTTPS / WSS
                              │
                         WebRTC Media
                              │
                    ┌─────────▼──────────┐
                    │                    │
                    │   FastAPI Server   │
                    │                    │
                    │  ┌──────────────┐  │
                    │  │ API Routes   │  │
                    │  └──────────────┘  │
                    │                    │
                    │  ┌──────────────┐  │
                    │  │ WebRTC       │  │
                    │  │ Management   │  │
                    │  └──────────────┘  │
                    │                    │
                    │  ┌──────────────┐  │
                    │  │ WebSocket    │  │
                    │  │ Control      │  │
                    │  └──────────────┘  │
                    │                    │
                    │  ┌──────────────┐  │
                    │  │ Camera State │  │
                    │  └──────────────┘  │
                    │                    │
                    └─────────┬──────────┘
                              │
             ┌────────────────┼────────────────┐
             │                │                │
             ▼                ▼                ▼
        Latest Frames      API Status       Monitor
             │                │                │
             └────────────────┴────────────────┘
                              │
                              ▼
                     Browser Monitor UI
```

The same architecture supports additional smartphone clients:

```text
Phone 1 ─┐
Phone 2 ─┤
Phone 3 ─┤──────► FastAPI Server ──────► Monitor
Phone N ─┘
```

subject to:

```text
Number of connected cameras <= MAX_CAMERAS
```

---

# Project Structure

The project is organized approximately as follows:

```text
Sem-Project/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── models.py
│   │   ├── state.py
│   │   ├── webrtc.py
│   │   └── ...
│   │
│   └── requirements.txt
│
├── certificates/
│   ├── cert.pem
│   └── key.pem
│
├── data/
│   └── frames/
│
├── frontend/
│   ├── camera-client/
│   │   ├── index.html
│   │   └── app.js
│   │
│   ├── monitor/
│   │   ├── index.html
│   │   └── monitor.js
│   │
│   ├── shared/
│   │   └── navbar.html
│   │
│   └── home/
│       └── ...
│
├── scripts/
├── tests/
│
├── .gitignore
├── README.md
└── MultiCam-3D Project Development Plan.pdf
```

The exact directory structure may continue evolving in future phases.

---

# Technology Stack

## Backend

* Python
* FastAPI
* Uvicorn
* asyncio
* aiortc
* OpenCV

## Communication

* HTTPS
* WebRTC
* WebSocket

## Frontend

* HTML
* JavaScript
* Tailwind CSS

## Development

* VS Code
* Python Virtual Environment
* Git
* GitHub

---

# How the System Works

The basic runtime flow is:

```text
1. Start FastAPI server
        │
        ▼
2. Server starts with HTTPS certificates
        │
        ▼
3. Smartphone opens /camera
        │
        ▼
4. Browser receives camera permission
        │
        ▼
5. Smartphone begins connection process
        │
        ▼
6. Server checks available camera capacity
        │
        ├── Slot available ──► Assign camera ID
        │
        └── No slot available ──► Reject additional connection
        │
        ▼
7. WebRTC negotiation
        │
        ▼
8. Video stream reaches server
        │
        ▼
9. Server receives frames
        │
        ├── Update latest frame
        ├── Increment frame count
        ├── Estimate FPS
        └── Update timing / latency information
        │
        ▼
10. WebSocket maintains control/status communication
        │
        ▼
11. Monitor reads active camera status
        │
        ▼
12. Monitor displays connected cameras and latest frames
```

---

# Multi-Camera Management

A major Phase 1 requirement was avoiding a system designed only for exactly two phones.

The system therefore uses a central capacity configuration.

Example:

```python
MAX_CAMERAS = 3
```

The backend prevents additional cameras from connecting beyond this limit.

Conceptually:

```text
MAX_CAMERAS = 3

Phone A connects
        ↓
camera_1 assigned

Phone B connects
        ↓
camera_2 assigned

Phone C connects
        ↓
camera_3 assigned

Phone D attempts connection
        ↓
Rejected because capacity is full
```

This behavior was tested successfully.

---

# Automatic Camera ID Assignment

An important requirement was that two different phones must not both identify themselves as:

```text
camera_1
```

The camera identity is therefore assigned and managed by the server-side camera management system.

Example:

```text
First active phone
        ↓
camera_1

Second active phone
        ↓
camera_2

Third active phone
        ↓
camera_3
```

The ID remains stable during the active connection.

For example:

```text
Phone A connected
→ camera_1

Connection remains active
→ camera_1 remains camera_1
```

The identity should not change randomly during the same active session.

When the connection is terminated and the slot becomes available, camera slots can later be reused according to the server's assignment logic.

This is important because future phases will need stable associations between:

```text
Camera identity
Camera stream
Camera calibration
Camera position
Camera parameters
```

---

# MAX_CAMERAS Configuration

The maximum camera count is controlled centrally.

Example:

```python
MAX_CAMERAS = 3
```

The objective is:

```text
Change one configuration value
        ↓
System capacity updates
        ↓
Backend camera limit updates
        ↓
State capacity updates
        ↓
Monitor camera slots update
        ↓
Frontend logic supports the configured count
```

This design reduces future maintenance.

Instead of modifying many files whenever the project changes from:

```text
2 cameras
```

to:

```text
3 cameras
```

or:

```text
5 cameras
```

the project uses configuration-driven capacity wherever possible.

---

# WebRTC Video Streaming

WebRTC is responsible for the live multimedia/video communication.

The architecture is:

```text
Smartphone Camera
       │
       │ Browser captures video
       ▼
WebRTC Peer Connection
       │
       ▼
FastAPI / aiortc Server
       │
       ▼
Video Track
       │
       ▼
Frame Reception
```

The server receives the incoming media track and processes frames continuously.

WebRTC was selected because the project requires actual live multimedia communication rather than repeatedly uploading ordinary images through HTTP.

The server can then:

* Receive live video.
* Process frames.
* Track frame count.
* Estimate FPS.
* Keep the latest frame available.
* Support later computer vision processing.

---

# WebSocket Control Channel

WebRTC is used for the media stream.

A separate WebSocket connection is used for control and status communication.

Conceptually:

```text
                Smartphone
                /         \
               /           \
              ▼             ▼
         WebRTC          WebSocket
       Video Media      Control/Status
              \             /
               \           /
                ▼         ▼
                 FastAPI Server
```

The WebSocket channel supports communication such as:

* Connection confirmation.
* Heartbeats.
* Heartbeat acknowledgements.
* Status requests.
* Status responses.
* Control/error messages.

The WebSocket route follows a pattern similar to:

```text
/ws/camera/{camera_id}
```

This separation is useful because media transport and control/status communication have different responsibilities.

---

# HTTPS and Browser Camera Access

One of the major problems encountered during Phase 1 involved browser security.

The project server runs on a laptop.

The smartphone connects to the laptop using its local network IP address, for example:

```text
https://LAPTOP_IP:8000/camera
```

Initially, the server was being accessed using normal HTTP.

Conceptually:

```text
http://LAPTOP_IP:8000/camera
```

However, modern mobile browsers apply security restrictions to camera and multimedia APIs.

The smartphone browser did not allow the required camera/media functionality reliably when the application was served through ordinary HTTP from the laptop over the local network.

This was especially important because:

```text
localhost on the laptop
```

is not the same security context as:

```text
laptop IP opened from another device
```

The smartphone is a separate device accessing the server through the network.

Therefore, HTTPS was required for reliable secure-context browser access.

---

# SSL Certificates

To solve the browser HTTPS issue, SSL certificates were added to the project.

The project contains:

```text
certificates/
├── cert.pem
└── key.pem
```

Where:

```text
cert.pem
```

is the certificate file.

And:

```text
key.pem
```

is the private key file.

The server is started with these files:

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 \
  --ssl-keyfile certificates/key.pem \
  --ssl-certfile certificates/cert.pem
```

This allows the application to be accessed using HTTPS.

Conceptually:

```text
Before:

Phone Browser
      │
      ▼
http://Laptop-IP:8000
      │
      ✖ Camera/media restrictions


After:

Phone Browser
      │
      ▼
https://Laptop-IP:8000
      │
      ✔ Secure connection
      ✔ Browser camera access
      ✔ Multimedia/WebRTC infrastructure works
```

This solved the practical issue of accessing the smartphone camera from the browser while the server was hosted on the laptop.

Because the certificate is locally generated/self-signed, the browser may show a certificate/security warning during local development.

The certificate setup is intended for the local development environment and is not equivalent to deploying a publicly trusted production certificate.

---

# Why HTTP Did Not Work

The issue was not simply that the FastAPI server could not run on HTTP.

The issue was browser security policy.

Modern browsers restrict powerful APIs, including camera and media-related APIs, to secure contexts.

The development situation was:

```text
Laptop hosts server
        │
        │ Local Wi-Fi / network
        ▼
Smartphone opens server using laptop IP
```

Using:

```text
http://...
```

did not provide the required secure context for the phone browser in this setup.

Therefore, the solution was:

```text
HTTP
  ↓
HTTPS
```

using:

```text
cert.pem
key.pem
```

and starting Uvicorn with:

```bash
--ssl-keyfile certificates/key.pem
--ssl-certfile certificates/cert.pem
```

---

# Frame Handling

When the server receives frames from a camera stream, it processes them as runtime data.

For each received frame, the system can perform operations such as:

```text
Frame received
      │
      ├── Update latest_frame
      │
      ├── Increment frames_received
      │
      ├── Update last_frame_time
      │
      ├── Calculate/update estimated FPS
      │
      └── Update timing information
```

The important point is that the monitor needs access to the latest frame without requiring permanent storage of every frame.

---

# Is the Server Storing the Video?

No, receiving thousands of frames does not automatically mean that the laptop is storing thousands of image files or recording the complete video.

For example:

```text
frames_received = 3,772
```

means approximately:

> The server has received and processed 3,772 frames from that camera during the current session.

It does **not automatically mean**:

```text
3,772 image files are saved on disk
```

and does not automatically mean:

```text
A complete video recording is being stored
```

The system mainly maintains the latest frame in memory for monitoring.

Conceptually:

```text
Frame 1 received
→ latest_frame = Frame 1

Frame 2 received
→ latest_frame = Frame 2
→ Frame 1 replaced

Frame 3 received
→ latest_frame = Frame 3
→ Frame 2 replaced
```

Therefore:

```text
RAM:
Mostly stores the latest frame and runtime state.

Disk:
Does not automatically receive every frame unless explicit saving/recording
logic is added.
```

The frame counter is simply a counter.

Example:

```text
frames_received += 1
```

It tracks how many frames have passed through the system.

---

# Monitor Dashboard

The monitor dashboard is available at:

```text
/monitor
```

The monitor provides a real-time view of the multi-camera system.

It displays information such as:

* Connected camera count.
* Maximum camera capacity.
* Total frames received.
* Individual camera cards.
* Camera availability.
* Camera connection state.
* WebRTC state.
* FPS.
* Frame count.
* Latest frame.
* Latency where available.

Example conceptual layout:

```text
┌─────────────────────────────────────────────────────┐
│                 MultiCam-3D Monitor                │
├─────────────────────────────────────────────────────┤
│ Connected Cameras: 2 / 3                           │
│ Total Frames: 5,923                                │
│ Maximum Cameras: 3                                 │
├───────────────────────┬─────────────────────────────┤
│ Camera 1              │ Camera 2                    │
│ ONLINE                │ ONLINE                      │
│                       │                             │
│ [ Latest Frame ]      │ [ Latest Frame ]            │
│                       │                             │
│ FPS: 29.8             │ FPS: 30.1                   │
│ Frames: 3772          │ Frames: 2151                │
│ Latency: 12.5 ms      │ Latency: ...                │
├───────────────────────┴─────────────────────────────┤
│ Camera 3                                          │
│ AVAILABLE                                         │
│ No live frame                                     │
└───────────────────────────────────────────────────┘
```

The monitor was changed to light mode.

Dark-mode styling is no longer used for the current interfaces.

---

# Dynamic Monitor Design

The monitor should not be permanently hardcoded only for:

```text
Camera 1
Camera 2
Camera 3
```

The intended behavior is driven by the configured maximum capacity.

For example:

```python
MAX_CAMERAS = 3
```

The monitor can show three slots.

Later:

```python
MAX_CAMERAS = 5
```

The monitor logic should support five camera slots without manually creating separate code paths for every camera.

This is important for future scalability.

---

# Home Page and Navigation

A home interface was added to make project navigation easier.

The root route:

```text
/
```

serves the home page.

The project also uses a shared horizontal navigation component.

The navigation includes the main application pages:

```text
Home
Camera
Monitor
```

The navigation is:

* Horizontal.
* Non-sticky.
* Shared across relevant frontend pages.
* Reusable instead of manually duplicating navigation markup everywhere.

The project uses a single reusable navbar HTML component that can be loaded into relevant pages through frontend JavaScript.

The design goal is:

```text
One navbar source
       ↓
Reuse on multiple pages
       ↓
Less duplication
       ↓
Easier future changes
```

Health and API status information are intended as system/API information rather than primary navigation destinations.

---

# Important API Status Information

The server exposes status information similar to:

```json
{
  "status": "healthy",
  "max_cameras": 3,
  "cameras": {
    "camera_1": {
      "available": false,
      "connected": true,
      "connection_state": "connected",
      "websocket_connected": true,
      "frames_received": 439,
      "estimated_fps": 30.06,
      "latency_ms": 12.5,
      "last_latency_time": 1788693899.01,
      "last_frame_time": 1788693899.36,
      "last_heartbeat": 1788693899.01
    },
    "camera_2": {
      "available": true,
      "connected": false
    },
    "camera_3": {
      "available": true,
      "connected": false
    }
  }
}
```

This status data is useful because it exposes the internal runtime state of each camera in a structured form.

The frontend monitor can consume this data dynamically.

---

# Latency Measurement

Latency tracking was added near the end of Phase 1.

The camera state includes:

```text
latency_ms
last_latency_time
```

The backend status endpoint exposes latency information.

For example:

```json
"latency_ms": 12.5
```

The monitor was updated so that each camera can display:

```text
Latency: 12.5 ms
```

If latency is unavailable:

```text
Latency: —
```

The UI logic should dynamically read:

```js
camera.latency_ms
```

rather than implementing latency only for one specific camera.

---

# Browser-Specific Latency Observation

During testing:

```text
Chrome on phone
→ Latency value visible.
```

But:

```text
Brave on phone
→ Latency was not consistently visible/available.
```

The core streaming system was still functioning.

This suggests that the latency measurement or timing behavior can differ depending on browser implementation or browser-specific handling.

For Phase 1, this was accepted because:

* WebRTC streaming works.
* Frame reception works.
* Camera monitoring works.
* The latency field exists in the system.
* The monitor supports displaying latency when it is available.

More rigorous synchronization and standardized latency measurement can be investigated during later phases, especially because multi-camera synchronization will become much more important for 3D reconstruction.

---

# Server Shutdown Detection

A significant bug was discovered during testing.

Initial behavior:

```text
Server running
        │
        ▼
Phone connected
        │
        ▼
Streaming works
        │
        ▼
Server suddenly stopped
        │
        ▼
Phone continued behaving as if it was still streaming
```

This was undesirable.

The phone should not continue its active streaming workflow indefinitely when the destination server is no longer available.

The connection/control logic was improved so that the client can detect server failure/disconnection and stop its streaming process.

Final behavior:

```text
Server running
        │
        ▼
Phone connected
        │
        ▼
Streaming works
        │
        ▼
Server shuts down
        │
        ▼
Phone detects loss of server connection
        │
        ▼
WebRTC/control connection closes
        │
        ▼
Phone stops active streaming
```

This behavior was tested successfully.

---

# Continuous Request Bug and Its Resolution

An earlier version of the monitor repeatedly requested camera frames.

The server terminal showed requests such as:

```text
GET /api/cameras/status HTTP/1.1 200 OK
GET /api/cameras/camera_1/frame?... HTTP/1.1 404 Not Found
GET /api/cameras/camera_2/frame?... HTTP/1.1 404 Not Found
```

These requests continued repeatedly, approximately according to the monitor refresh interval.

The problem was:

```text
Monitor
    │
    ├── Requests status
    │
    ├── Requests Camera 1 frame
    │
    └── Requests Camera 2 frame
```

even when:

```text
Camera 1 was disconnected
Camera 2 was disconnected
```

This created unnecessary network requests and repeated `404 Not Found` responses.

The monitor logic was redesigned so that frame requests are made only when a camera is actually in an appropriate connected/streaming state.

Conceptually:

```text
Get camera status
        │
        ▼
Is camera connected?
        │
   ┌────┴────┐
   │         │
  Yes        No
   │         │
   ▼         ▼
Request     Do not request
latest      frame
frame
```

This eliminated unnecessary continuous `404` requests for inactive cameras.

---

# Monitor Stale Frame Bug

Another issue appeared when the server stopped.

The phone correctly detected the shutdown and stopped streaming.

However, the monitor page remained visible in the browser and could continue displaying its last successful frame.

This made the interface appear visually "stuck" on an old frame.

The monitor behavior was improved so that when the camera/server connection is no longer active, stale frame data is cleared rather than being presented as if it were still live.

Final expected behavior:

```text
Camera connected
        │
        ▼
Live frame displayed
        │
        ▼
Connection/server disappears
        │
        ▼
Camera state becomes unavailable/disconnected
        │
        ▼
Old frame is cleared
        │
        ▼
"No live frame" / appropriate unavailable state displayed
```

This was tested successfully.

---

# Backend Refactoring

As Phase 1 progressed, `main.py` became too large.

It contained:

* Server setup.
* Application configuration.
* API routes.
* WebRTC signaling logic.
* WebSocket logic.
* Monitor logic.
* Frame endpoint logic.
* Other business logic.

This made the file harder to maintain.

The backend was therefore refactored.

The design principle used was:

```text
main.py
    ↓
Keep application startup and route registration clean

Routes
    ↓
Handle HTTP/WebSocket endpoint definitions

Services / Controllers / Logic
    ↓
Handle actual application behavior

State
    ↓
Manage runtime camera data

WebRTC module
    ↓
Manage peer connections and media handling
```

The goal was not necessarily to force every function into a separate file, but to prevent `main.py` from becoming the location for all application logic.

After refactoring, the backend structure is cleaner and better prepared for future phases.

---

# Role of `main.py`

The intended responsibility of `main.py` is primarily:

* Create the FastAPI application.
* Configure application metadata.
* Configure lifespan/startup/shutdown behavior.
* Register routers/routes.
* Start and expose the application object.

For example:

```text
main.py
    │
    ├── FastAPI app
    ├── lifespan
    └── route/router registration
```

Instead of:

```text
main.py
    ├── FastAPI app
    ├── WebRTC implementation
    ├── Frame processing
    ├── Camera assignment
    ├── Monitoring logic
    ├── WebSocket protocol logic
    └── Every other business function
```

The second approach would become increasingly difficult to maintain as the project grows.

---

# Why `asyncio` Is Used

The project uses asynchronous programming because it handles multiple I/O-bound activities concurrently.

For example, the server may need to simultaneously:

* Wait for WebSocket messages.
* Receive video frames.
* Handle multiple cameras.
* Respond to API requests.
* Send heartbeat messages.
* Handle timeouts.
* Close peer connections.

`asyncio` provides the asynchronous event-loop infrastructure used by Python's `async` and `await` programming model.

For example:

```python
import asyncio
```

allows the application to use functionality such as:

```python
await asyncio.wait_for(...)
```

In the WebSocket logic, this can be used to wait for an incoming message with a timeout.

Conceptually:

```text
Wait for message
        │
        ├── Message arrives
        │       ↓
        │   Process message
        │
        └── Timeout occurs
                ↓
            Send ping/check
```

Example concept:

```python
message = await asyncio.wait_for(
    websocket.receive_text(),
    timeout=15,
)
```

This means:

> Wait asynchronously for a WebSocket message, but do not wait forever.

If the timeout occurs, the program can perform another action.

This is useful for heartbeat and connection monitoring.

---

# Why Asynchronous Programming Matters Here

Without asynchronous handling, one long-running operation could unnecessarily block others.

For example:

```text
Camera 1 frame handling
        │
        ├── If blocking
        │
        ▼
Other operations may have to wait
```

With asynchronous I/O:

```text
Event Loop
    │
    ├── Camera 1 communication
    ├── Camera 2 communication
    ├── Camera 3 communication
    ├── WebSocket messages
    ├── API requests
    └── Connection events
```

The system can efficiently switch between operations when they are waiting for I/O.

This is particularly appropriate for a server handling multiple network-connected cameras.

---

# Application Lifespan

The FastAPI application uses a lifespan mechanism for startup and shutdown handling.

Conceptually:

```text
Server starts
      │
      ▼
Run startup logic
      │
      ▼
Application operates
      │
      ▼
Shutdown requested
      │
      ▼
Run cleanup logic
      │
      ▼
Close WebRTC peer connections
      │
      ▼
Server exits
```

The shutdown cleanup is important because active WebRTC peer connections should not simply be abandoned when the server exits.

The system performs peer connection cleanup through functionality such as:

```text
close_all_peer_connections()
```

This provides a cleaner shutdown lifecycle.

---

# Important API Routes

## Root

```text
GET /
```

Serves the main project home interface.

The home page provides an entry point to the system.

---

## Health

```text
GET /health
```

Returns basic server health information.

Example concept:

```json
{
  "status": "healthy",
  "time": 1234567890
}
```

This route is useful for basic health checking.

---

## System Status

```text
GET /api/status
```

Returns overall system and camera state.

It can include:

* Overall health.
* Maximum camera capacity.
* Camera information.

---

## Camera Client

```text
GET /camera
```

Serves the smartphone camera client interface.

This page is opened from a phone browser.

---

## WebRTC Offer

```text
POST /api/webrtc/offer
```

Handles WebRTC signaling.

The server:

* Receives the client's offer.
* Validates the request.
* Checks capacity.
* Creates/manages a peer connection.
* Returns the WebRTC answer.

---

## Disconnect Camera

```text
POST /api/cameras/{camera_id}/disconnect
```

Closes the relevant peer connection.

---

## WebSocket Camera Channel

```text
WS /ws/camera/{camera_id}
```

Provides the control/status communication channel.

It handles:

* Connection.
* Heartbeats.
* Status requests.
* Error messages.
* Disconnect handling.
* Cleanup.

---

## Monitor

```text
GET /monitor
```

Serves the monitor dashboard.

---

## Camera Status

```text
GET /api/cameras/status
```

Returns detailed camera status used by the monitor.

---

## Latest Camera Frame

```text
GET /api/cameras/{camera_id}/frame
```

Returns the latest available frame for a connected camera.

The frame is JPEG-encoded for browser display.

If the camera does not exist:

```text
404 Camera not found
```

If no frame is available:

```text
404 No frame available yet
```

The monitor logic was updated to avoid repeatedly requesting this endpoint for disconnected cameras.

---

# Frame Endpoint Behavior

The latest-frame endpoint accesses the current camera state.

Conceptually:

```text
Find camera
      │
      ├── Not found
      │       ↓
      │     404
      │
      ▼
Lock frame access
      │
      ├── No frame available
      │       ↓
      │     404
      │
      ▼
Encode latest frame as JPEG
      │
      ▼
Return image/jpeg
```

A frame lock is used when accessing the shared latest-frame data to avoid unsafe concurrent access while frames are being updated.

---

# Camera Runtime State

A camera can maintain state conceptually similar to:

```text
camera_id

available
connected
connection_state

websocket_connected

frames_received
estimated_fps

latest_frame

latency_ms
last_latency_time

last_frame_time
last_heartbeat
```

This state provides the foundation for:

```text
Monitoring
Connection management
Performance measurement
Future synchronization
Future camera metadata
```

---

# Camera Connection States

The system distinguishes between states such as:

```text
available
connected
closed/disconnected
```

Example:

```text
Camera 1
Status: ONLINE

Camera 2
Status: AVAILABLE

Camera 3
Status: AVAILABLE
```

This allows the monitor to distinguish between:

```text
Camera capacity exists
```

and:

```text
A real phone is actively connected
```

---

# Server Startup

The server is started using:

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 \
  --ssl-keyfile certificates/key.pem \
  --ssl-certfile certificates/cert.pem
```

Explanation:

```text
uvicorn
```

The ASGI server used to run the FastAPI application.

```text
backend.app.main:app
```

Means:

```text
backend/
    app/
        main.py
```

and the FastAPI application object:

```python
app
```

is loaded.

```text
--host 0.0.0.0
```

Makes the server listen on available network interfaces so other devices on the network, such as smartphones, can access it.

```text
--port 8000
```

Runs the application on port `8000`.

```text
--ssl-keyfile certificates/key.pem
```

Provides the SSL private key.

```text
--ssl-certfile certificates/cert.pem
```

Provides the SSL certificate.

Together, these enable HTTPS.

---

# How to Run the Project

## 1. Open the Project Directory

```bash
cd ~/Desktop/Study\ Materials/Sem-Project
```

Adjust the path if the project is stored elsewhere.

---

## 2. Activate the Virtual Environment

Example:

```bash
source .venv/bin/activate
```

The terminal should show the active environment, for example:

```text
(.venv)
```

---

## 3. Start the Server

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 \
  --ssl-keyfile certificates/key.pem \
  --ssl-certfile certificates/cert.pem
```

---

## 4. Open the Server From the Laptop

The main application can be opened through:

```text
https://localhost:8000/
```

depending on the local certificate/browser configuration.

---

## 5. Find the Laptop's Local IP Address

The smartphone needs to access the laptop over the local network.

For example:

```text
https://10.x.x.x:8000/
```

The actual IP address depends on the network.

The phone and laptop should be able to communicate over the relevant network.

---

## 6. Open the Camera Client on the Phone

Open:

```text
https://LAPTOP_IP:8000/camera
```

Then:

```text
Allow browser camera permission
        ↓
Connect
        ↓
Camera receives an assigned slot/identity
        ↓
WebRTC stream begins
```

---

## 7. Open the Monitor

On the laptop:

```text
https://LAPTOP_IP:8000/monitor
```

or use the appropriate local address.

The monitor should show:

* Camera availability.
* Connected camera count.
* Frames received.
* FPS.
* Latest frame.
* WebRTC state.
* Latency when available.

---

# Phase 1 Testing

The following behaviors were tested during development.

## Test 1: Server Startup

Expected:

```text
FastAPI starts successfully.
```

Result:

```text
PASS
```

---

## Test 2: HTTPS Access

Expected:

```text
Phone can access the laptop-hosted application through HTTPS.
```

Result:

```text
PASS
```

---

## Test 3: Smartphone Camera Access

Expected:

```text
Phone browser can access the camera after HTTPS setup.
```

Result:

```text
PASS
```

---

## Test 4: First Camera Connection

Expected:

```text
First phone receives first available camera slot.
```

Example:

```text
camera_1
```

Result:

```text
PASS
```

---

## Test 5: Second Camera Connection

Expected:

```text
Second phone receives a different camera identity.
```

Example:

```text
camera_2
```

Result:

```text
PASS
```

---

## Test 6: Maximum Camera Limit

Example configuration:

```python
MAX_CAMERAS = 3
```

Expected:

```text
Only 3 cameras can actively connect.
```

Additional connection:

```text
Rejected.
```

Result:

```text
PASS
```

---

## Test 7: Live Frame Reception

Expected:

```text
Server receives frames from connected phones.
```

Result:

```text
PASS
```

---

## Test 8: Frame Counter

Expected:

```text
frames_received increases while streaming.
```

Result:

```text
PASS
```

Example observed values included thousands of received frames from active camera streams.

This confirmed continuous server-side frame reception.

---

## Test 9: FPS Tracking

Expected:

```text
Estimated FPS updates while frames are received.
```

Result:

```text
PASS
```

---

## Test 10: Monitor Display

Expected:

```text
Monitor displays connected cameras and latest frames.
```

Result:

```text
PASS
```

---

## Test 11: Inactive Camera Handling

Expected:

```text
Disconnected cameras do not continuously cause frame requests.
```

Result:

```text
PASS after monitor logic improvement
```

---

## Test 12: Server Shutdown

Expected:

```text
Phone detects server shutdown and stops active streaming.
```

Result:

```text
PASS
```

---

## Test 13: Stale Monitor Frame

Expected:

```text
Monitor does not permanently display an old frame as live after
the connection/server disappears.
```

Result:

```text
PASS after monitor cleanup improvement
```

---

## Test 14: Latency Data

Expected:

```text
Latency can be tracked and displayed when available.
```

Result:

```text
PASS
```

With browser-specific differences observed during testing.

---

# Problems Encountered and Solutions

## Problem 1: Browser Camera/Media Access Over HTTP

### Situation

The laptop hosted the application and the phone accessed it through the laptop's network IP.

Normal HTTP was not sufficient for the required browser camera/media environment.

### Solution

Added SSL certificates:

```text
certificates/cert.pem
certificates/key.pem
```

Started Uvicorn with:

```bash
--ssl-keyfile certificates/key.pem
--ssl-certfile certificates/cert.pem
```

### Result

HTTPS enabled and the smartphone browser could use the required camera/media functionality.

---

## Problem 2: Camera Names Could Conflict

### Situation

If every phone used the same manually defined identity such as:

```text
camera_1
```

multiple phones could incorrectly identify themselves as the same camera.

### Solution

Implemented server-side camera slot/identity management.

### Result

Different active phones receive different camera IDs.

---

## Problem 3: Supporting Only a Fixed Number of Cameras

### Situation

Hardcoding only two or three cameras would require repeated code changes later.

### Solution

Used:

```python
MAX_CAMERAS = X
```

as the central configuration concept.

### Result

The architecture is prepared for capacity changes.

---

## Problem 4: Monitor Continuously Requested Frames for Disconnected Cameras

### Situation

The monitor requested frame endpoints repeatedly even when cameras were unavailable.

This produced repeated:

```text
404 Not Found
```

responses.

### Solution

Changed frontend monitor logic so frame requests depend on actual camera connection state.

### Result

Unnecessary disconnected-camera frame polling was removed.

---

## Problem 5: Phone Continued Streaming After Server Shutdown

### Situation

The server stopped, but the phone initially continued behaving as if streaming was still active.

### Solution

Improved connection state handling and server-loss detection.

### Result

The phone detects server unavailability and stops the streaming workflow.

---

## Problem 6: Monitor Showed Stale Last Frame

### Situation

After the server stopped, the monitor could visually retain the last displayed frame.

### Solution

Added state handling to clear stale frames when the relevant connection was no longer active.

### Result

The monitor now transitions to an appropriate unavailable/no-live-frame state.

---

## Problem 7: `main.py` Became Too Large

### Situation

Too much route logic and business logic accumulated in the main application file.

### Solution

Refactored backend responsibilities into separate modules/routes/logic where appropriate.

### Result

Cleaner backend organization and better maintainability.

---

## Problem 8: Browser-Specific Latency Differences

### Situation

Latency was visible during Chrome testing but not consistently visible during Brave testing.

### Solution

The current Phase 1 system exposes and displays latency when available.

Browser-specific timing/measurement behavior was accepted for now.

### Future Work

Latency and synchronization measurement can be standardized during later multi-camera synchronization work.

---

# What Was Intentionally Not Built Yet

Phase 1 is an infrastructure phase.

The following major capabilities are outside the completed Phase 1 scope:

* Full multi-camera calibration.
* Intrinsic camera calibration.
* Extrinsic camera calibration.
* Camera pose estimation.
* Hardware-level synchronization.
* Precise frame synchronization.
* Global timestamp alignment.
* Stereo matching.
* Feature matching across cameras.
* Depth estimation.
* Point cloud generation.
* Mesh generation.
* Structure from Motion.
* Neural 3D reconstruction.
* NeRF-style reconstruction.
* Persistent video recording.
* Full frame dataset storage pipeline.
* Large-scale distributed camera deployment.

These belong to later development stages.

---

# Current Limitations

## Local Development Certificates

The project currently uses locally generated/self-signed certificates.

A browser warning may occur.

For production deployment, a properly trusted certificate setup would be required.

---

## Local Network Dependency

Current testing is based on the laptop and phones being able to communicate over a network.

Network behavior can vary depending on:

* Wi-Fi restrictions.
* Firewall rules.
* Router configuration.
* Network isolation.
* Institution/college network restrictions.

During development, network connectivity issues were also encountered while performing Git operations, where one network did not allow the required GitHub SSH connection but mobile data worked.

---

## Browser Differences

Not every browser behaves identically with media APIs, WebRTC, timing, or latency-related measurements.

Chrome and Brave testing showed differences in latency availability.

The core camera streaming functionality remained operational.

---

## Latest Frame Monitoring

The monitor primarily displays the latest received frame.

It is not a complete persistent video recording system.

This is intentional for Phase 1.

---

## No Full Synchronization Guarantee Yet

Multiple cameras can stream simultaneously, but Phase 1 does not yet guarantee that:

```text
Frame from Camera 1 at time T
```

is perfectly synchronized with:

```text
Frame from Camera 2 at exactly time T
```

This will become a major topic for later multi-camera 3D processing.

---

# Phase 1 Deliverables

By the end of Phase 1, the project has delivered:

```text
✓ FastAPI backend

✓ HTTPS server setup

✓ SSL certificate configuration

✓ Smartphone browser camera client

✓ WebRTC signaling

✓ WebRTC media streaming

✓ Multiple simultaneous camera support

✓ Configurable MAX_CAMERAS

✓ Automatic camera identity assignment

✓ Stable camera identity during active connection

✓ Camera capacity enforcement

✓ WebSocket control channel

✓ Heartbeat/status communication

✓ Runtime camera state management

✓ Latest-frame storage in memory

✓ Frame count tracking

✓ FPS estimation

✓ Latency state/data

✓ Camera status API

✓ Latest frame API

✓ Live monitor dashboard

✓ Dynamic camera capacity-oriented monitor design

✓ Connected/available camera states

✓ Removal of unnecessary disconnected-camera frame requests

✓ Server shutdown detection on the phone

✓ Automatic streaming stop after server loss

✓ Stale monitor frame handling

✓ Light-mode frontend interfaces

✓ Shared reusable navigation

✓ Backend refactoring

✓ Git repository initialization and project push
```

---

# Phase 1 Final Architecture

```text
                         MULTICAM-3D
                              │
                              ▼
                 ┌────────────────────────┐
                 │      FastAPI Server    │
                 │                        │
                 │       HTTPS + SSL      │
                 └────────────┬───────────┘
                              │
              ┌───────────────┼────────────────┐
              │               │                │
              ▼               ▼                ▼
        Smartphone 1    Smartphone 2    Smartphone N
              │               │                │
              ├───────────────┼────────────────┤
              │        Browser Camera          │
              │               │                │
              ▼               ▼                ▼
          WebRTC Media    WebRTC Media    WebRTC Media
              │               │                │
              └───────────────┼────────────────┘
                              ▼
                     WebRTC Management
                              │
                              ▼
                       Frame Reception
                              │
                    ┌─────────┼──────────┐
                    │         │          │
                    ▼         ▼          ▼
                 Latest     Frame       FPS /
                 Frame      Count      Timing
                    │                    │
                    └─────────┬──────────┘
                              ▼
                        Camera State
                              │
              ┌───────────────┼────────────────┐
              │               │                │
              ▼               ▼                ▼
          Status API       Frame API       WebSocket
              │               │             Control
              └───────────────┼────────────────┘
                              ▼
                       Monitor Dashboard
```

---

# Phase 2 Direction

Phase 1 provides the communication and streaming infrastructure.

The next stage should build on this foundation rather than replacing it.

Likely next concerns include:

```text
Multi-camera geometry
        ↓
Camera calibration
        ↓
Intrinsic parameters
        ↓
Extrinsic parameters
        ↓
Camera relationships
        ↓
Frame/timestamp synchronization
        ↓
Cross-camera feature matching
        ↓
3D reconstruction pipeline
```

Before attempting advanced 3D reconstruction, the system must be able to answer questions such as:

* What are the intrinsic parameters of each camera?
* Where is each camera positioned relative to the others?
* How are the camera coordinate systems related?
* Which frames correspond to approximately the same moment?
* How should data from different cameras be matched?
* How should the multi-camera data be prepared for reconstruction?

These are the logical next layers after the Phase 1 infrastructure.

---

# Conclusion

Phase 1 of MultiCam-3D successfully established the core multi-smartphone streaming infrastructure required for the larger project.

The completed system can:

```text
Multiple Smartphones
        ↓
Secure HTTPS Access
        ↓
Browser Camera Capture
        ↓
Automatic Camera Assignment
        ↓
WebRTC Streaming
        ↓
FastAPI Server
        ↓
Frame Reception
        ↓
State / FPS / Frame Count / Latency
        ↓
WebSocket Control
        ↓
Live Monitor
```

The most important Phase 1 achievement is not simply displaying video from phones.

The project now has a structured, configurable, multi-camera communication foundation with:

* Configurable capacity.
* Dynamic camera management.
* Live WebRTC streaming.
* Server-side frame reception.
* Connection monitoring.
* Failure detection.
* Runtime performance information.
* A reusable monitoring interface.
* A cleaner backend architecture.

This provides a practical base for the next stages involving synchronization, calibration, multi-view geometry, and eventually 3D reconstruction.

---

## Phase 1 Final Status

```text
MULTI-CAMERA CONNECTION       ✓ COMPLETE
WEBRTC STREAMING              ✓ COMPLETE
WEBSOCKET CONTROL             ✓ COMPLETE
HTTPS / SSL                   ✓ COMPLETE
CAMERA ID MANAGEMENT          ✓ COMPLETE
MAX_CAMERAS CONFIGURATION     ✓ COMPLETE
FRAME RECEPTION               ✓ COMPLETE
FPS TRACKING                  ✓ COMPLETE
LATENCY SUPPORT               ✓ COMPLETE
LIVE MONITOR                  ✓ COMPLETE
SERVER FAILURE DETECTION      ✓ COMPLETE
STALE FRAME HANDLING          ✓ COMPLETE
BACKEND REFACTORING           ✓ COMPLETE
PHASE 1                       ✓ COMPLETE
```

---

**Project:** MultiCam-3D
**Repository:** `multicam-3d`
**Current Milestone:** Phase 1 Complete
**Next Major Direction:** Multi-Camera Calibration, Synchronization, and 3D Processing

```
```
