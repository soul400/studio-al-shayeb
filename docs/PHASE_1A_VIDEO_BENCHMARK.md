# PHASE_1A_VIDEO_BENCHMARK.md — STUDIO AL-SHAYEB (ستديو الشايب)

**Benchmark Timestamp:** 2026-12-08T11:08:55Z (14:08 AST)  
**Test Script:** `phase_1a_spike/benchmark_4stream_nvenc.py` (temporary, synthetic `ffmpeg testsrc2`)  
**Policy:** Zero unauthorized TikTok LIVE streams used.

---

## 1. What Was Tested vs. What Is Blocked

| Test Item | Status | Result / Evidence |
| :--- | :--- | :--- |
| **4-Stream Hardware Composite & 1080p30 NVENC Encode** | **PASSED (Synthetic)** | `ffmpeg` composited 4× `1280×720@30fps` streams into a 2×2 `1920×1080@30fps` `h264_nvenc` (`p4`) output at **173 fps (`5.72x` realtime)**, `returncode=0`. |
| **OBS Studio Installation & Plugins** | **VERIFIED** | OBS `32.2.2` installed with `obs-websocket.dll`, `obs-browser.dll`, `obs-browser-page.exe`, and `obs-virtualcam-module64.dll`. |
| **4 Simultaneous Authorized TikTok LIVE Feeds** | **BLOCKED / NOT VERIFIED** | No 4 authorized TikTok LIVE URLs/accounts were provided; live CEF/browser decode, CAPTCHA behavior, and network jitter could not be tested. |
| **OBS Scene Switching & "Shutdown When Not Visible"** | **NOT VERIFIED LIVE** | OBS `obs-websocket` server is currently disabled (`server_enabled: false`) and OBS was not launched with live streams. |

---

## 2. Measured Hardware Utilization (Synthetic 4-Stream Load)

| Metric | Baseline (Pre-Test) | During 4-Stream NVENC Burst | Headroom / Risk |
| :--- | :--- | :--- | :--- |
| **GPU Utilization (`RTX 3050 Laptop`)** | `22%` | `51%` | Healthy NVENC headroom for 1080p30. |
| **VRAM Used / Total** | `614 MiB / 4096 MiB` | `607 MiB / 4096 MiB` | `~3.4 GB` free; sufficient for 1080p30, monitor closely with 4× CEF textures. |
| **CPU Load (`i7-13620H`)** | `45%` | `23%` (sample) | Low CPU impact when NVENC handles encoding. |
| **System RAM Used / Total** | **`14.28 GB / 15.71 GB`** | **`14.30 GB / 15.71 GB`** | **CRITICAL:** Only `~1.4 GB` free RAM at baseline. 4× Chromium Browser Sources + OBS + TikTok LIVE Studio will exceed `16 GB` physical RAM unless background apps are closed. |

---

## 3. Acceptance Criteria Verdict (Workstream B)

- **Can the hardware encode a 4-feed 1080p30 composite?** **YES (Synthetic NVENC verified at `5.72x` realtime).**
- **Can 4 authorized TikTok LIVE feeds run reliably on this PC?** **NOT VERIFIED / BLOCKED** — requires 4 authorized live creator feeds and closing background memory consumers (or upgrading RAM to 32 GB) to test real-world CEF/network stability.
