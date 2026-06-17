import asyncio
import json
import tv_state
from fastapi import APIRouter, WebSocket
from connection_manager import manager
from game_utils import get_game_code, generate_game_code, get_active_game_type, set_active_game_type
from game_registry import get_game_info, refresh_registry

router = APIRouter()

# Reference to the active game session (set by the game router)
_active_session = None

def set_active_session(session):
    global _active_session
    _active_session = session
    print(f"[tv-ws] Active session set (players: {len(session.game.players) if session else 0})")

def get_active_session():
    return _active_session

@router.websocket("/partybuzz/ws/tv")
async def tv_ws(websocket: WebSocket):
    print("[tv-ws] TV connecting...")
    await websocket.accept()
    await manager.connect("tv", websocket)
    print("[tv-ws] TV WebSocket accepted and registered")

    # Send the current game code when TV connects
    if get_game_code() is None:
        generate_game_code()

    code = get_game_code()
    print(f"[tv-ws] Game code: {code}")
    await websocket.send_json({"type": "game_code", "code": code})
    print("[tv-ws] Game code sent to TV, waiting for messages...")

    # Resync after a TV reconnect: restore the active session reference
    # (cleared by the disconnect finally block) and replay display state.
    from phone_ui.session_registry import get_session
    existing = get_session(code)
    if existing and get_active_session() is None:
        set_active_session(existing)
    replay = tv_state.replay_messages()
    if replay:
        print(f"[tv-ws] Replaying {len(replay)} state message(s) to TV")
        for m in replay:
            await websocket.send_json(m)

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                print(f"[tv-ws] Invalid JSON from TV: {raw[:100]}")
                continue

            print(f"[tv-ws] TV sent: {msg}")

            if msg.get("type") == "select_game":
                game_id = msg.get("game_id")
                info = await get_game_info(game_id)
                if not info:
                    refresh_registry()  # registry may be stale — retry once
                    info = await get_game_info(game_id)
                if not info:
                    print(f"[tv-ws] Unknown game: {game_id}")
                    await websocket.send_json({"type": "error", "message": f"Unknown game: {game_id}"})
                else:
                    set_active_game_type(game_id)
                    print(f"[tv-ws] Game selected: {info['title']} (playable={info['playable']})")
                    # Send via manager so tv_state records it for reconnect replay
                    await manager.send("tv", {
                        "type": "game_selected",
                        "game_id": game_id,
                        "title": info["title"],
                        "playable": info["playable"],
                    })

            elif msg.get("type") == "start_game":
                game_type = get_active_game_type()
                game_info = await get_game_info(game_type) if game_type else None
                if game_info and not game_info.get("playable"):
                    print(f"[tv-ws] Game '{game_type}' is not yet playable")
                    await websocket.send_json({"type": "error", "message": f"{game_info['title']} is coming soon!"})
                    continue

                session = get_active_session()
                if session and not session.started:
                    min_players = getattr(session.game, 'MIN_PLAYERS', 1)
                    if len(session.game.players) < min_players:
                        await websocket.send_json({"type": "error",
                            "message": f"Need at least {min_players} players to start."})
                        continue

                    print(f"[tv-ws] Starting game with {len(session.game.players)} players")
                    gc = get_game_code()

                    async def _run_session(s=session, code=gc):
                        try:
                            await s.start()
                        finally:
                            from phone_ui.session_registry import clear_session
                            await clear_session(code)
                            set_active_session(None)

                    asyncio.create_task(_run_session())
                elif session and session.started:
                    print("[tv-ws] Game already started")
                else:
                    print("[tv-ws] No session exists — no players have joined yet")
                    await websocket.send_json({"type": "error", "message": "No players have joined yet."})
    except Exception as e:
        print(f"[tv-ws] TV WebSocket disconnected: {e}")
    finally:
        manager.disconnect("tv")
        set_active_session(None)
        print("[tv-ws] TV connection cleaned up")
