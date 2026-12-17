# 09 — Windows Desktop Build and Distribution

## 1. Packaging Architecture

- **Electron Main Process (`electron/main.js`):**
  - Resolves free local port (`8765`–`8774`) via `net.createServer()`.
  - Spawns `resources/backend-bin/studio-backend.exe` (or `python -m uvicorn` in dev) with `DB_PATH=%APPDATA%\studio-al-shayeb\data\studio_alshayeb.db`.
  - Polls `http://127.0.0.1:<port>/health` (up to 35 × 350ms). On success, loads `resources/frontend-out/index.html?apiPort=<port>`; on failure, renders an Arabic diagnostic error page with log tail and retry button.
  - Saves window bounds & port to `%APPDATA%\studio-al-shayeb\studio-config.json`.
  - On `window-all-closed` / `will-quit`, terminates only its own backend PID via `taskkill /PID <pid> /T /F`.
- **Preload (`electron/preload.js`):** Exposes `window.studioElectron` (`getDiagnostics`, `relaunchBackend`) with `contextIsolation: true`, `nodeIntegration: false`.
- **PyInstaller Backend (`backend/run_server.py`):** Built as `--onedir` (`backend/dist/studio-backend/studio-backend.exe`, `14,002,385` bytes) bundling `overlays/` and excluding heavy unused libraries (`torch`, `pandas`, `playwright`, etc.).
- **NSIS Installer (`electron/package.json`):** `electron-builder --win nsis` (`perMachine: false`, `oneClick: false`, `shortcutName: "ستديو الشايب"`, `icon: "assets/icon.ico"`).

## 2. Verified Paths

- **Installer Output:** `dist-win/STUDIO AL-SHAYEB Setup 1.0.0.exe` (`113,830,250` bytes)
- **Installed App Directory:** `%LOCALAPPDATA%\Programs\STUDIO AL-SHAYEB\STUDIO AL-SHAYEB.exe`
- **Desktop & Start Menu Shortcuts:** `ستديو الشايب.lnk`
- **User Data & Database:** `%APPDATA%\studio-al-shayeb\data\studio_alshayeb.db`

## 3. Verified Build Commands (Windows PowerShell)

```powershell
# 1. Build Frontend Static Export
cd frontend; npm install; npm run build; cd ..

# 2. Bundle Standalone Backend (PyInstaller)
cd backend; python -m PyInstaller --noconfirm --onedir --console --name studio-backend --add-data "overlays;overlays" --exclude-module torch --exclude-module pandas --exclude-module numpy --exclude-module matplotlib --exclude-module playwright --exclude-module selenium --exclude-module cv2 --exclude-module whisper --exclude-module numba --exclude-module llvmlite --exclude-module sympy --exclude-module PIL --exclude-module sqlalchemy --exclude-module scipy --hidden-import uvicorn.logging --hidden-import uvicorn.loops.auto --hidden-import uvicorn.protocols.http.auto --hidden-import uvicorn.protocols.websockets.auto --hidden-import uvicorn.lifespan.on run_server.py; cd ..

# 3. Build Windows NSIS Installer
$env:CSC_IDENTITY_AUTO_DISCOVERY = "false"
cd electron; npm install; npm run dist:win; cd ..
```
