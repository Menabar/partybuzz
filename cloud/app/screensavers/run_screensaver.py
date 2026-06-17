"""Run a screensaver scene in the browser for preview/development.

Usage:
    python run_screensaver.py --scene fireplace
    python run_screensaver.py --scene fun_facts --port 9001
"""

import argparse
import asyncio
import importlib
import json
import os
import sys
import webbrowser

import uvicorn
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse

# --- Path setup ---
SCREENSAVERS_DIR = os.path.dirname(os.path.abspath(__file__))
CLOUD_APP_DIR = os.path.dirname(SCREENSAVERS_DIR)
PROJECT_ROOT = os.path.dirname(os.path.dirname(CLOUD_APP_DIR))
SCENES_JS_PATH = os.path.join(PROJECT_ROOT, "client", "tv", "src", "scenes.js")

sys.path.insert(0, CLOUD_APP_DIR)

# --- Parse args ---
parser = argparse.ArgumentParser(description="Preview a screensaver scene in the browser")
parser.add_argument("--scene", required=True, help="Screensaver ID (e.g. fireplace, fun_facts)")
parser.add_argument("--port", type=int, default=9000, help="Server port (default: 9000)")
args = parser.parse_args()

# --- Load scene ---
try:
    game_mod = importlib.import_module(f"screensavers.{args.scene}.game")
except ModuleNotFoundError:
    print(f"Unknown scene: {args.scene}")
    sys.exit(1)

SceneClass = None
for name in dir(game_mod):
    obj = getattr(game_mod, name)
    if isinstance(obj, type) and name.endswith("Scene"):
        SceneClass = obj
        break

if not SceneClass:
    print(f"No *Scene class found in screensavers.{args.scene}.game")
    sys.exit(1)

scene = SceneClass([])
config = scene.get_config()
config2 = scene.get_config()
dynamic = config != config2

if dynamic:
    update_interval = config.get("display_seconds", 5) + config.get("gap_seconds", 0)
    # Reset to first config for initial render
    scene = SceneClass([])
    config = scene.get_config()

print(f"Scene: {args.scene}")
print(f"Config: {json.dumps(config, indent=2)}")
print(f"Dynamic: {dynamic}" + (f" (updates every {update_interval}s)" if dynamic else ""))

# --- Read scenes.js loader + scene renderer ---
with open(SCENES_JS_PATH) as f:
    scenes_js = f.read()

renderer_path = os.path.join(SCREENSAVERS_DIR, args.scene, "renderer.js")
if not os.path.exists(renderer_path):
    print(f"Renderer not found: {renderer_path}")
    sys.exit(1)
with open(renderer_path) as f:
    renderer_js = f.read()

# --- Build HTML ---
html = f"""<!DOCTYPE html>
<html>
<head><title>{args.scene}</title></head>
<body style="margin:0;background:#000;overflow:hidden;">
<script>{scenes_js}</script>
<script>{renderer_js}</script>
<script>
window.sceneRenderer.start({json.dumps(args.scene)}, {json.dumps(config)});
{'''
const ws = new WebSocket(`ws://${location.host}/ws`);
ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.type === "scene_state") {
        window.sceneRenderer.start(msg.scene_id, msg.config);
    }
};
''' if dynamic else ''}
</script>
</body>
</html>"""

# --- Server ---
app = FastAPI()


@app.get("/", response_class=HTMLResponse)
async def index():
    return html


@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await asyncio.sleep(update_interval if dynamic else 3600)
            if dynamic:
                await websocket.send_json({
                    "type": "scene_state",
                    "scene_id": args.scene,
                    "config": scene.get_config(),
                })
    except Exception:
        pass


if __name__ == "__main__":
    webbrowser.open(f"http://localhost:{args.port}")
    uvicorn.run(app, host="0.0.0.0", port=args.port, log_level="warning")
