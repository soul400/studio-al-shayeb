# PHASE_1A_HARDWARE_PROFILE.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Inspection Timestamp:** 2026-12-08T11:07:13Z (14:07 AST)  
**Scope:** Read-only hardware, OS, runtime, and installed broadcast software audit.

---

## 1. Host System Specifications (Measured)

| Component | Measured Value | Notes / Broadcast Impact |
| :--- | :--- | :--- |
| **OS** | Microsoft Windows 11 Home Single Language (Build `26300`, 64-bit) | Supports OBS 32.x, Application Audio Capture (WASAPI), and TikTok LIVE Studio. |
| **CPU** | 13th Gen Intel Core i7-13620H (10 Cores / 16 Logical Processors) | Strong single/multi-thread performance for orchestration and compositing. |
| **System RAM** | **15.71 GB** (`14.28 GB` used at idle inspection; `~1.43 GB` free) | **CRITICAL BOTTLENECK:** 16 GB total with ~91% baseline usage leaves minimal headroom for OBS + 4 Chromium sources + TikTok LIVE Studio + Electron. |
| **Discrete GPU** | NVIDIA GeForce RTX 3050 Laptop GPU (`4096 MiB` VRAM, Driver `32.0.16.1078` / `610.78`) | Supports `h264_nvenc` hardware encoding. `614–658 MiB` VRAM used at baseline (`~3.3–3.4 GB` free). |
| **Integrated GPU** | Intel(R) UHD Graphics (Driver `32.0.101.6078`, `2 GB` shared) | Hybrid Optimus laptop architecture; OBS must be pinned to High-Performance NVIDIA GPU. |

---

## 2. Installed Broadcast Software & Runtimes

| Software / Tool | Status | Version / Path | Notes |
| :--- | :--- | :--- | :--- |
| **OBS Studio** | **INSTALLED** | `32.2.2` (`C:\Program Files\obs-studio\bin\64bit\obs64.exe`) | Includes `obs-websocket.dll`, `obs-browser.dll`, `win-dshow.dll`, `obs-virtualcam-module64.dll`. |
| **OBS WebSocket Config** | **PRESENT (DISABLED)** | `%APPDATA%\obs-studio\plugin_config\obs-websocket\config.json` | `server_enabled: false`, `server_port: 4455`, `auth_required: true` (password redacted). |
| **TikTok LIVE Studio** | **INSTALLED** | `1.41.2` (`C:\Program Files\TikTok LIVE Studio\TikTok LIVE Studio Launcher.exe`) | Present locally; interactive login required for broadcast testing. |
| **VB-Audio Virtual Cable / VoiceMeeter** | **NOT INSTALLED** | — | No free virtual audio cable driver detected in `Win32_SoundDevice`. |
| **Audio Drivers Present** | **INSTALLED** | Intel Smart Sound, Realtek HD Audio, NVIDIA Virtual Audio `4.65.0.12` | None provide a dedicated OBS-to-TikTok-LIVE-Studio monitoring loopback bridge. |
| **Python** | **INSTALLED** | `3.11.0` | Ready for FastAPI / orchestration backend. |
| **Node.js / npm** | **INSTALLED** | `v26.13.0` | Ready for Next.js / Electron frontend. |
| **FFmpeg** | **INSTALLED** | `8.1.1-full_build` (with `h264_nvenc`) | Verified working for local hardware encoding tests. |

---

## 3. Hardware Readiness Assessment

- **Compute & NVENC:** CPU (`i7-13620H`) and GPU (`RTX 3050 Laptop 4GB`) easily handle 1080p30 NVENC encoding (`5.72x` realtime in synthetic test).
- **Primary Hardware Risk:** **16 GB RAM** (with `14.28 GB` already consumed by existing desktop processes during inspection). Production operation will require closing heavy background apps, avoiding 4× heavy Chromium instances where possible, or upgrading to **32 GB RAM**.
