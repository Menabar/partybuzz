import asyncio
import importlib
import tv_state
from connection_manager import manager
from routers.websocket import set_active_session
from session_lease import acquire_lease, release_lease, start_heartbeat, stop_heartbeat, set_lease_lost_callback
from game_downloader import fetch_game, cleanup_session_files
from audio_server import fetch_audio, cleanup_audio
from .screens import register_screens, unregister_screens

_sessions = {}  # game_code -> GameSession
_session_game_types = {}  # game_code -> game_type
_player_tokens = {}  # game_code -> {device_token: player_id}
_player_stash = {}  # game_code -> {device_token: Player object (disconnected)}

DEFAULT_NAMES = ["Adam", "Beth", "Charlie", "Dean", "Eve", "Frank", "Grace", "Hank"]


async def get_or_create_session(game_code, game_type):
    """Get an existing session or create one for the given game type.

    Always downloads game fresh from Remote-Server (no local cache).
    Requires valid DRM lease.
    """
    if game_code in _sessions:
        return _sessions[game_code]

    # 1. Acquire session lease from Remote-Server (DRM check)
    try:
        await acquire_lease(game_type)
    except Exception as e:
        print(f"[session_registry] Failed to acquire session lease: {e}")
        return None

    # Start heartbeat to keep lease alive
    try:
        loop = asyncio.get_event_loop()
        loop.create_task(start_heartbeat())
    except RuntimeError:
        print("[session_registry] Could not start heartbeat (no event loop)")

    # 2. Download game fresh from Remote-Server
    try:
        screens = await fetch_game(game_type)
        register_screens(game_type, screens)
    except Exception as e:
        print(f"[session_registry] Failed to download game '{game_type}': {e}")
        _sessions.pop(game_code, None)
        _session_game_types.pop(game_code, None)
        stop_heartbeat()
        await release_lease()
        return None

    # 3. Download audio (non-fatal if unavailable)
    try:
        await fetch_audio(game_type, "games")
    except Exception as e:
        print(f"[session_registry] Audio fetch failed (non-fatal): {e}")

    # 4. Import and create session
    try:
        mod = importlib.import_module(f"games.{game_type}.session")
        GameSession = mod.GameSession
    except (ModuleNotFoundError, AttributeError, ImportError) as e:
        print(f"[session_registry] Could not load session for '{game_type}': {e}")
        _sessions.pop(game_code, None)
        _session_game_types.pop(game_code, None)
        unregister_screens(game_type)
        cleanup_session_files(game_type)
        stop_heartbeat()
        await release_lease()
        return None

    session = GameSession(manager, [])
    _sessions[game_code] = session
    _session_game_types[game_code] = game_type
    set_active_session(session)

    # Register DRM lease-lost handler so expiry triggers cleanup instead of silent continuation.
    _gc = game_code
    def _on_lease_lost():
        print(f"[session_registry] DRM lease expired for {_gc}")
        try:
            loop = asyncio.get_event_loop()
            loop.create_task(_lease_expired_cleanup(_gc))
        except Exception as e:
            print(f"[session_registry] Could not schedule lease expiry cleanup: {e}")
    set_lease_lost_callback(_on_lease_lost)

    return session


async def _lease_expired_cleanup(game_code):
    """Called (as an asyncio task) when the DRM heartbeat receives a 410."""
    print(f"[session_registry] Running lease expiry cleanup for {game_code}")
    await manager.send("tv", {"type": "error", "message": "Session expired. Please restart the game."})
    await manager.send_to_players({"type": "error", "message": "Session expired."})
    await clear_session(game_code)


def get_session(game_code):
    return _sessions.get(game_code)


# --- Player device-token mapping (reconnect support) ---

def register_player_token(game_code, token, player_id):
    """Remember which device token owns which player slot in a session."""
    if token:
        _player_tokens.setdefault(game_code, {})[token] = player_id


def get_player_id_for_token(game_code, token):
    return _player_tokens.get(game_code, {}).get(token)


def stash_player(game_code, token, player):
    """Keep a disconnected player's object so a rejoin can restore their state."""
    if token:
        _player_stash.setdefault(game_code, {})[token] = player


def pop_stashed_player(game_code, token):
    return _player_stash.get(game_code, {}).pop(token, None)


async def clear_session(game_code):
    """End a session and clean up all associated resources."""
    _sessions.pop(game_code, None)
    _player_tokens.pop(game_code, None)
    _player_stash.pop(game_code, None)
    tv_state.reset()
    game_type = _session_game_types.pop(game_code, None)
    if game_type:
        unregister_screens(game_type)
        cleanup_session_files(game_type)
        cleanup_audio()
        stop_heartbeat()
        await release_lease()
        print(f"[session_registry] Cleared session for {game_code} ({game_type})")
