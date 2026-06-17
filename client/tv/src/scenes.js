// Scene loader — dispatches to per-screensaver renderer.js files
// Each renderer lives at cloud/app/screensavers/{id}/renderer.js

let _sceneCanvas = null;
let _sceneAnimId = null;

function _initCanvas() {
    _stopScene();
    const main = document.getElementById("mainContent");
    if (main) main.innerHTML = "";

    _sceneCanvas = document.createElement("canvas");
    _sceneCanvas.width = 1920;
    _sceneCanvas.height = 1080;
    _sceneCanvas.style.cssText = "position:fixed;top:0;left:0;width:100vw;height:100vh;background:#000;";
    document.body.appendChild(_sceneCanvas);
    return _sceneCanvas.getContext("2d");
}

function _stopScene() {
    if (_sceneAnimId) {
        cancelAnimationFrame(_sceneAnimId);
        _sceneAnimId = null;
    }
    if (_sceneCanvas) {
        _sceneCanvas.remove();
        _sceneCanvas = null;
    }
}

// --- RENDERER REGISTRY ---
const SCENE_RENDERERS = {};

window._registerScene = function(id, fn) {
    SCENE_RENDERERS[id] = fn;
};

function _loadRenderer(sceneId, callback) {
    if (SCENE_RENDERERS[sceneId]) {
        callback();
        return;
    }
    window.electronAPI.readSceneRenderer(sceneId, (err, code) => {
        if (err) {
            console.log(`[scenes] Failed to load renderer: ${sceneId}`, err);
            return;
        }
        const script = document.createElement("script");
        script.textContent = code;
        document.head.appendChild(script);
        callback();
    });
}

// --- DISPATCHER ---
window.sceneRenderer = {
    start(sceneId, config) {
        // fun_facts can receive updates without restarting
        if (sceneId === "fun_facts" && _sceneAnimId && window._funFactsUpdate) {
            window._funFactsUpdate(config);
            return;
        }

        _loadRenderer(sceneId, () => {
            const renderer = SCENE_RENDERERS[sceneId];
            if (!renderer) {
                console.log(`[scenes] Unknown scene: ${sceneId}`);
                return;
            }
            console.log(`[scenes] Starting scene: ${sceneId}`);
            const ctx = _initCanvas();
            renderer(ctx, config);
        });
    },

    stop() {
        _stopScene();
    },
};
