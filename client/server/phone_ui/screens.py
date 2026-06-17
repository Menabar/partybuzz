import os

SCREENS_DIR = os.path.join(os.path.dirname(__file__), "screens")

# Last-resort fallback if waiting.html itself is missing from disk.
_FALLBACK_WAITING_HTML = '<div class="card" style="text-align:center;"><h2>Please wait...</h2></div>'

# In-memory cache for game-specific screens downloaded per session.
# Keys are "game_type/screen_name", e.g. "corrupt_a_vegan/role".
# Static screens (join, lobby, waiting, error, end, remotes/*) stay on disk.
_dynamic_screens = {}


def register_screens(game_type, screens):
    """Cache downloaded game screens in memory.

    screens: dict mapping screen name -> HTML string, e.g. {"role": "<html>..."}
    """
    for name, html in screens.items():
        _dynamic_screens[f"{game_type}/{name}"] = html


def unregister_screens(game_type):
    """Remove a game's screens from the in-memory cache."""
    keys = [k for k in _dynamic_screens if k.startswith(f"{game_type}/")]
    for k in keys:
        del _dynamic_screens[k]


def load_screen(screen_name):
    """Load a screen HTML fragment.

    Checks in-memory cache first (game-specific downloaded screens),
    then falls back to static screens on disk.
    Falls back to "waiting" if screen not found anywhere.

    screen_name examples: "join", "lobby", "corrupt_a_vegan/role"
    """
    if screen_name in _dynamic_screens:
        return _dynamic_screens[screen_name]

    path = os.path.join(SCREENS_DIR, f"{screen_name}.html")
    if not os.path.exists(path):
        path = os.path.join(SCREENS_DIR, "waiting.html")
    try:
        with open(path, "r") as f:
            return f.read()
    except FileNotFoundError:
        return _FALLBACK_WAITING_HTML


def render_screen(screen_name, template_vars=None):
    """Load screen and apply template variable substitution."""
    html = load_screen(screen_name)
    if template_vars:
        for key, value in template_vars.items():
            html = html.replace(f"{{{{{key}}}}}", str(value))
    return html


async def send_screen(manager, client_id, screen_name, template_vars=None):
    """Load a screen and send it to a client via ConnectionManager."""
    html = render_screen(screen_name, template_vars)
    await manager.send(client_id, {"type": "screen", "html": html})


async def send_screen_ws(websocket, screen_name, template_vars=None):
    """Load a screen and send directly to a WebSocket (pre-join, no player_id)."""
    html = render_screen(screen_name, template_vars)
    await websocket.send_json({"type": "screen", "html": html})


async def send_data(manager, client_id, data):
    """Send a data update to a client (screen JS handles via window.onGameData)."""
    await manager.send(client_id, {"type": "data", **data})
