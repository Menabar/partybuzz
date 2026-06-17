const { contextBridge } = require('electron');
const fs = require('fs');
const path = require('path');

const SRC_DIR = path.join(__dirname, 'src');

contextBridge.exposeInMainWorld('electronAPI', {
    readScreenFile(screenName, callback) {
        // Validate screenName is safe (alphanumeric only, no path traversal)
        if (!/^[a-z_]+$/.test(screenName)) {
            callback(new Error('Invalid screen name'), null);
            return;
        }
        const htmlPath = path.join(SRC_DIR, screenName, `${screenName}.html`);
        fs.readFile(htmlPath, 'utf8', callback);
    },

    readSceneRenderer(sceneId, callback) {
        if (!/^[a-z_]+$/.test(sceneId)) {
            callback(new Error('Invalid scene ID'), null);
            return;
        }
        const SCENES_DIR = path.join(__dirname, '..', '..', 'cloud', 'app', 'screensavers');
        const jsPath = path.join(SCENES_DIR, sceneId, 'renderer.js');
        fs.readFile(jsPath, 'utf8', callback);
    },
});
