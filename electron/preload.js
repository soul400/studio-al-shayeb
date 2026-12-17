const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('studioElectron', {
  getDiagnostics: () => ipcRenderer.invoke('studio:diagnostics'),
  relaunchBackend: () => ipcRenderer.invoke('studio:relaunch-backend'),
});
