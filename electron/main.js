const { app, BrowserWindow, ipcMain } = require('electron');
const { spawn, execSync } = require('child_process');
const fs = require('fs');
const http = require('http');
const net = require('net');
const path = require('path');

let backendProc = null;
let frontendServer = null;
let frontendPort = null;
let mainWindow = null;
let activePort = 8765;
let backendLogs = [];

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.txt': 'text/plain; charset=utf-8',
};

function startFrontendServer(rootDir) {
  if (frontendServer && frontendPort) {
    return Promise.resolve(frontendPort);
  }
  const resolvedRoot = path.resolve(rootDir);
  return new Promise((resolve, reject) => {
    const srv = http.createServer((req, res) => {
      try {
        const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
        let relPath = urlPath === '/' ? 'index.html' : urlPath.replace(/^\/+/, '');
        let filePath = path.resolve(resolvedRoot, relPath);
        if (!filePath.startsWith(resolvedRoot)) {
          res.writeHead(403);
          res.end('Forbidden');
          return;
        }
        if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
          filePath = path.join(filePath, 'index.html');
        }
        if (!fs.existsSync(filePath)) {
          if (!relPath.startsWith('_next/')) {
            filePath = path.join(resolvedRoot, 'index.html');
          } else {
            res.writeHead(404);
            res.end('Not found');
            return;
          }
        }
        const ext = path.extname(filePath).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] || 'application/octet-stream' });
        fs.createReadStream(filePath).pipe(res);
      } catch {
        res.writeHead(500);
        res.end('Internal server error');
      }
    });
    srv.once('error', reject);
    srv.listen(0, '127.0.0.1', () => {
      const addr = srv.address();
      frontendServer = srv;
      frontendPort = typeof addr === 'object' && addr ? addr.port : null;
      resolve(frontendPort);
    });
  });
}

function stopFrontendServer() {
  if (!frontendServer) return;
  try {
    frontendServer.close();
  } catch {}
  frontendServer = null;
  frontendPort = null;
}

function getUserConfigPath() {
  return path.join(app.getPath('userData'), 'studio-config.json');
}

function loadConfig() {
  try {
    return JSON.parse(fs.readFileSync(getUserConfigPath(), 'utf-8'));
  } catch {
    return { width: 1600, height: 920, backendPort: 8765 };
  }
}

function saveConfig(patch) {
  const current = loadConfig();
  const next = { ...current, ...patch };
  try {
    fs.mkdirSync(app.getPath('userData'), { recursive: true });
    fs.writeFileSync(getUserConfigPath(), JSON.stringify(next, null, 2), 'utf-8');
  } catch {}
}

function isPortFree(port) {
  return new Promise((resolve) => {
    const srv = net.createServer();
    srv.once('error', () => resolve(false));
    srv.once('listening', () => srv.close(() => resolve(true)));
    srv.listen(port, '127.0.0.1');
  });
}

async function resolvePort(preferred) {
  for (let p = preferred; p < preferred + 10; p++) {
    if (await isPortFree(p)) return p;
  }
  return preferred;
}

function resolvePaths() {
  if (app.isPackaged) {
    return {
      backendExe: path.join(process.resourcesPath, 'backend-bin', 'studio-backend.exe'),
      backendDir: path.join(process.resourcesPath, 'backend-bin'),
      frontendIndex: path.join(process.resourcesPath, 'frontend-out', 'index.html'),
    };
  }
  const root = path.resolve(__dirname, '..');
  return {
    backendExe: path.join(root, 'backend', 'dist', 'studio-backend.exe'),
    backendDir: path.join(root, 'backend'),
    frontendIndex: path.join(root, 'frontend', 'out', 'index.html'),
  };
}

function checkHealth(port) {
  return new Promise((resolve) => {
    const req = http.get(`http://127.0.0.1:${port}/health`, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.setTimeout(1200, () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function waitForBackend(port, retries = 35) {
  for (let i = 0; i < retries; i++) {
    if (await checkHealth(port)) return true;
    await new Promise((r) => setTimeout(r, 350));
  }
  return false;
}

function stopBackend() {
  if (!backendProc) return;
  const pid = backendProc.pid;
  backendProc = null;
  try {
    if (process.platform === 'win32' && pid) {
      execSync(`taskkill /PID ${pid} /T /F`, { stdio: 'ignore' });
    } else {
      process.kill(pid);
    }
  } catch {}
}

async function startBackend(preferredPort) {
  stopBackend();
  backendLogs = [];
  activePort = await resolvePort(preferredPort);
  const { backendExe, backendDir } = resolvePaths();
  const dbPath = path.join(app.getPath('userData'), 'data', 'studio_alshayeb.db');
  fs.mkdirSync(path.dirname(dbPath), { recursive: true });

  const env = {
    ...process.env,
    PYTHONUNBUFFERED: '1',
    APP_HOST: '127.0.0.1',
    APP_PORT: String(activePort),
    DB_PATH: dbPath,
  };

  if (fs.existsSync(backendExe)) {
    backendProc = spawn(backendExe, [], { cwd: backendDir, env, windowsHide: true });
  } else {
    backendProc = spawn(
      'python',
      ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', String(activePort)],
      { cwd: backendDir, env, windowsHide: true }
    );
  }

  const pushLog = (chunk) => {
    const lines = chunk.toString('utf-8').split(/\r?\n/).filter(Boolean);
    backendLogs.push(...lines);
    if (backendLogs.length > 60) backendLogs = backendLogs.slice(-60);
  };
  backendProc.stdout?.on('data', pushLog);
  backendProc.stderr?.on('data', pushLog);

  return waitForBackend(activePort);
}

function renderErrorHtml(reason) {
  const escaped = String(reason || '').replace(/</g, '&lt;');
  const logs = backendLogs.slice(-12).join('\n').replace(/</g, '&lt;');
  return `data:text/html;charset=utf-8,${encodeURIComponent(`
    <!DOCTYPE html><html lang="ar" dir="rtl"><body style="background:#0B0D10;color:#F5F6F8;font-family:sans-serif;padding:40px;">
      <h2 style="color:#C9A24D;">تعذر تشغيل محرك ستديو الشايب المحلي</h2>
      <p>${escaped}</p>
      <pre style="background:#13161B;padding:14px;border:1px solid #262B35;direction:ltr;overflow:auto;">${logs}</pre>
      <button onclick="window.studioElectron?.relaunchBackend()" style="background:#C9A24D;color:#0B0D10;border:none;padding:10px 18px;font-weight:bold;cursor:pointer;">إعادة المحاولة</button>
    </body></html>
  `)}`;
}

async function createWindow() {
  const cfg = loadConfig();
  mainWindow = new BrowserWindow({
    width: cfg.width || 1600,
    height: cfg.height || 920,
    backgroundColor: '#0B0D10',
    title: 'ستديو الشايب — STUDIO AL-SHAYEB',
    webPreferences: {
      backgroundThrottling: false,
      contextIsolation: true,
      nodeIntegration: false,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  mainWindow.on('close', () => {
    if (mainWindow) {
      const b = mainWindow.getBounds();
      saveConfig({ width: b.width, height: b.height, backendPort: activePort });
    }
  });

  const ok = await startBackend(cfg.backendPort || 8765);
  const { frontendIndex } = resolvePaths();
  if (ok && fs.existsSync(frontendIndex)) {
    const port = await startFrontendServer(path.dirname(frontendIndex));
    mainWindow.loadURL(`http://127.0.0.1:${port}/?apiPort=${activePort}`);
  } else {
    mainWindow.loadURL(renderErrorHtml(ok ? `لم يتم العثور على الواجهة: ${frontendIndex}` : `انتهت مهلة تشغيل المحرك على المنفذ ${activePort}`));
  }
}

ipcMain.handle('studio:diagnostics', () => ({
  port: activePort,
  backendRunning: Boolean(backendProc),
  userData: app.getPath('userData'),
  logs: backendLogs.slice(-20),
}));

ipcMain.handle('studio:relaunch-backend', async () => {
  const ok = await startBackend(activePort);
  const { frontendIndex } = resolvePaths();
  if (ok && mainWindow && fs.existsSync(frontendIndex)) {
    const port = await startFrontendServer(path.dirname(frontendIndex));
    mainWindow.loadURL(`http://127.0.0.1:${port}/?apiPort=${activePort}`);
  }
  return { ok, port: activePort };
});

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  stopBackend();
  stopFrontendServer();
  if (process.platform !== 'darwin') app.quit();
});

app.on('will-quit', () => {
  stopBackend();
  stopFrontendServer();
});
