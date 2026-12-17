# 00 — Master Project Reference: STUDIO AL-SHAYEB (ستديو الشايب)

**Release Version:** `1.0.0` (Windows Desktop Release)  
**Primary Language:** Arabic (`dir="rtl"`)  
**Target Platform:** Local Windows 10/11 (64-bit)  
**Architecture:** Local-first Electron + Next.js (Static Export) + Python/FastAPI + SQLite (WAL) + OBS WebSocket v5

---

## 1. Executive Summary

**STUDIO AL-SHAYEB (ستديو الشايب)** is a local-first Windows desktop broadcast control room and competition analysis studio built for **TikTok LIVE** broadcasts in the Arabic/MENA market. It combines Master Control Room (MCR) production workflows, multi-source monitoring, manual-first ranking intelligence (`MENA_HOURLY` and `A1_LEAGUE`), match analysis, deterministic Arabic AI commentary, and 1920×1080 television-grade broadcast overlays.

## 2. Original Vision, Purpose & Target Users

- **Product Purpose:** Replace generic SaaS dashboards and fragmented spreadsheets with a unified, sports-television/Esports-inspired live production surface.
- **Target Users:** Live broadcast producers, TikTok LIVE tournament commentators, and competition analysts operating in Arabic RTL.
- **Core Problems Solved:**
  - Centralized Preview/Program scene switching and Emergency Slate cut for OBS Studio.
  - Structured, auditable manual ranking management (`MENA_HOURLY` and `A1_LEAGUE`) without paid leaderboard API dependencies.
  - Real-time 1920×1080 Arabic RTL broadcast graphics pushed directly to OBS Browser Sources.
  - Resource-conscious 4-slot arena management tailored to 16 GB RAM / 4 GB VRAM Windows laptops.

## 3. System Boundaries & Current Operational Status

| Area | Current Status |
| :--- | :--- |
| **Core Local Application (6 Modules + SQLite WAL + 9 Overlays)** | **Implemented & Verified Locally** |
| **Windows Desktop Installer (`dist-win/STUDIO AL-SHAYEB Setup 1.0.0.exe`)** | **Built & Verified Installed** |
| **OBS Studio WebSocket v5 (`obs_client.py`)** | **Implemented — Awaiting Live OBS Test** (`server_enabled: false` on dev host) |
| **OBS → TikTok LIVE Studio Audio Routing** | **Blocked** (VB-Audio Virtual Cable not installed; requires interactive login) |
| **EulerStream Community / TikTools Sandbox** | **Adapters Implemented — Unverified Live** (no API keys or authorized stream supplied) |
| **4 Simultaneous Real TikTok LIVE Streams** | **Architecture Implemented — Unverified Live** |

## 4. High-Level Architecture & Stack

- **Desktop Shell:** Electron `33.2.0` (`electron/main.js`, `electron/preload.js`) managing backend process lifecycle, port resolution (`8765`–`8774`), `%APPDATA%\studio-al-shayeb\` persistence, and clean `taskkill` shutdown.
- **Frontend UI:** Next.js `15.1.0` + React `19.0.0` + TypeScript (`output: 'export'` static bundle in `frontend/out/`).
- **Backend Engine:** Python `3.11.0` + FastAPI `0.136.1` + Uvicorn `0.46.0` (packaged via PyInstaller `6.14.1` into `studio-backend.exe`), SQLite in WAL mode, and `websockets 15.0.1`.
- **Broadcast Overlays:** 9 standalone 1920×1080 HTML/CSS/JS pages in `backend/overlays/` updated over `/ws/overlays`.

## 5. Glossary

- **STUDIO AL-SHAYEB (ستديو الشايب):** Official project name.
- **MCR (Master Control Room):** Fixed `100vh` live broadcast control interface.
- **MENA_HOURLY:** Arabic/MENA regional hourly creator ranking board (manually managed).
- **A1_LEAGUE:** Elite A1 competitive tier ranking board (manually managed).
- **Studio Mode:** OBS preview-before-program workflow (`PREVIEW` green tally vs. `PROGRAM` red tally).
- **Emergency Slate:** Immediate `PROGRAM` cut to fallback scene + global mute of all 4 arena inputs.

## 6. Documentation Map

- [README.md](README.md) — Documentation navigation hub
- [01_PRODUCT_VISION_AND_REQUIREMENTS.md](01_PRODUCT_VISION_AND_REQUIREMENTS.md)
- [02_SYSTEM_ARCHITECTURE.md](02_SYSTEM_ARCHITECTURE.md)
- [03_TECHNOLOGY_STACK.md](03_TECHNOLOGY_STACK.md)
- [04_BACKEND_ENGINEERING.md](04_BACKEND_ENGINEERING.md)
- [05_DATABASE_AND_DATA_MODEL.md](05_DATABASE_AND_DATA_MODEL.md)
- [06_FRONTEND_AND_UI.md](06_FRONTEND_AND_UI.md)
- [07_PRODUCT_MODULES.md](07_PRODUCT_MODULES.md)
- [08_EXTERNAL_INTEGRATIONS.md](08_EXTERNAL_INTEGRATIONS.md)
- [09_WINDOWS_DESKTOP_DISTRIBUTION.md](09_WINDOWS_DESKTOP_DISTRIBUTION.md)
- [10_CONFIGURATION_REFERENCE.md](10_CONFIGURATION_REFERENCE.md)
- [11_TESTING_AND_VERIFICATION.md](11_TESTING_AND_VERIFICATION.md)
- [12_PERFORMANCE_SECURITY_AND_RELIABILITY.md](12_PERFORMANCE_SECURITY_AND_RELIABILITY.md)
- [13_DEVELOPER_ONBOARDING.md](13_DEVELOPER_ONBOARDING.md)
- [14_CURRENT_STATUS_AND_ROADMAP.md](14_CURRENT_STATUS_AND_ROADMAP.md)
- [DOCUMENTATION_AUDIT_REPORT.md](DOCUMENTATION_AUDIT_REPORT.md)
