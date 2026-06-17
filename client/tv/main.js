import { app, BrowserWindow } from 'electron';
import path from 'path';
import { createQRCode } from './qr_code.js';

import { fileURLToPath } from 'url';
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);


function createWindow() {
    const win = new BrowserWindow({
        width: 1920,
        height: 1080,
        fullscreen: true,
        webPreferences: {
            nodeIntegration: false,
            contextIsolation: true,
            preload: path.join(__dirname, 'preload.js')
        }
    });

    win.loadFile(path.join(__dirname, 'src/index.html'));
    if (process.env.ELECTRON_DEV_TOOLS === '1') {
        win.webContents.openDevTools();
    }

    // Forward renderer console.log to stdout so it appears in terminal
    win.webContents.on('console-message', (event) => {
        process.stdout.write(`[tv] ${event.message}\n`);
    });
}

// app.whenReady().then(createWindow);
app.whenReady().then(() => {
    createQRCode();
    createWindow();
});

app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') app.quit();
});
