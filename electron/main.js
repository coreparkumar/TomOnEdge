const { app, BrowserWindow, shell } = require('electron');
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const path = require('path');
require('dotenv').config();

const BACKEND_URL = (process.env.BACKEND_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const STARTUP_TIMEOUT_MS = 15000;
const POLL_INTERVAL_MS = 300;

let mainWindow = null;
let spawnedBackend = null;

function isBackendUp(url) {
  return new Promise((resolve) => {
    const req = http.get(`${url}/api/health`, { timeout: 1000 }, (res) => {
      res.resume();
      resolve(res.statusCode >= 200 && res.statusCode < 500);
    });
    req.on('error', () => resolve(false));
    req.on('timeout', () => {
      req.destroy();
      resolve(false);
    });
  });
}

function resolveBackendDir() {
  const candidates = [];

  if (process.env.ORBIS_BACKEND_DIR) {
    candidates.push(process.env.ORBIS_BACKEND_DIR);
  }
  candidates.push(path.resolve(__dirname, '..'));
  candidates.push(process.cwd());

  // Packaged installer records the user's repo folder in resources/backend-path.txt (gitignored at build time).
  if (process.resourcesPath) {
    const pointerFile = path.join(process.resourcesPath, 'backend-path.txt');
    if (fs.existsSync(pointerFile)) {
      const savedDir = fs.readFileSync(pointerFile, 'utf-8').trim();
      if (savedDir) candidates.push(savedDir);
    }
    candidates.push(path.join(process.resourcesPath, 'backend'));
  }

  for (const dir of candidates) {
    const appPy = path.join(dir, 'app.py');
    const venvPy = path.join(dir, '.venv', 'Scripts', 'python.exe');
    if (fs.existsSync(appPy) && fs.existsSync(venvPy)) {
      return { dir, pythonExe: venvPy };
    }
    if (fs.existsSync(appPy)) {
      return { dir, pythonExe: 'python' };
    }
  }
  return null;
}

function startLocalBackend() {
  const found = resolveBackendDir();
  if (!found) return false;

  try {
    spawnedBackend = spawn(
      found.pythonExe,
      ['-m', 'uvicorn', 'app:app', '--host', '127.0.0.1', '--port', '8000'],
      {
        cwd: found.dir,
        stdio: 'ignore',
        windowsHide: true,
      }
    );
    spawnedBackend.on('error', () => {
      spawnedBackend = null;
    });
    return true;
  } catch {
    spawnedBackend = null;
    return false;
  }
}

async function waitForBackend(url, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (await isBackendUp(url)) return true;
    await new Promise((r) => setTimeout(r, POLL_INTERVAL_MS));
  }
  return false;
}

function stopSpawnedBackend() {
  if (!spawnedBackend) return;
  const pid = spawnedBackend.pid;
  spawnedBackend = null;
  if (!pid) return;
  if (process.platform === 'win32') {
    try {
      spawn('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true });
    } catch {
      // ignore shutdown error
    }
  } else {
    try {
      process.kill(pid, 'SIGTERM');
    } catch {
      // ignore shutdown error
    }
  }
}

function isAllowedExternalUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    return parsed.protocol === 'https:' || parsed.protocol === 'http:';
  } catch {
    return false;
  }
}

function isLocalUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    return (
      parsed.hostname === '127.0.0.1' ||
      parsed.hostname === 'localhost' ||
      parsed.hostname === '::1'
    );
  } catch {
    return false;
  }
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 820,
    title: 'Orbis-Edge Lite',
    icon: path.join(__dirname, '..', 'assets', 'icon.ico'),
    backgroundColor: '#090e1a',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      enableRemoteModule: false,
      sandbox: true,
    },
  });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (isLocalUrl(url) && url.startsWith(BACKEND_URL)) {
      return { action: 'allow' };
    }
    if (isAllowedExternalUrl(url)) {
      shell.openExternal(url);
    }
    return { action: 'deny' };
  });

  mainWindow.webContents.on('will-navigate', (event, url) => {
    const isLocalFile = url.startsWith('file://');
    if (!isLocalFile && !isLocalUrl(url)) {
      event.preventDefault();
      if (isAllowedExternalUrl(url)) {
        shell.openExternal(url);
      }
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  return mainWindow;
}

async function bootApp() {
  const win = createWindow();
  await win.loadFile(path.join(__dirname, '..', 'frontend', 'loading.html'));

  const alreadyUp = await isBackendUp(BACKEND_URL);
  if (!alreadyUp) {
    const started = startLocalBackend();
    if (started) {
      await waitForBackend(BACKEND_URL, STARTUP_TIMEOUT_MS);
    }
  }

  if (mainWindow && !mainWindow.isDestroyed()) {
    await mainWindow.loadFile(path.join(__dirname, '..', 'frontend', 'index.html'));
  }
}

app.whenReady().then(bootApp);

app.on('before-quit', stopSpawnedBackend);

app.on('window-all-closed', () => {
  stopSpawnedBackend();
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    bootApp();
  }
});
