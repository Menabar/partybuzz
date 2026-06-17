import json
import importlib
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from connection_manager import manager
from game_utils import get_game_code, get_active_game_type
from .screens import send_screen_ws, send_screen
from .session_registry import (
    get_or_create_session,
    register_player_token,
    get_player_id_for_token,
    stash_player,
    pop_stashed_player,
    DEFAULT_NAMES,
)

router = APIRouter()


async def _cleanup_player(player_id, session, websocket, game_code=None, device_token=None):
    """Remove player from session and notify TV. Called on any disconnect path.

    No-op if this connection was superseded by a reconnect — the manager then
    maps player_id to a newer websocket that must not be torn down.
    """
    if manager.active_connections.get(player_id) is not websocket:
        print(f"[phone-ws] Player {player_id} connection superseded, skipping cleanup")
        return
    manager.disconnect(player_id)
    if session:
        removed = next((p for p in session.game.players if p.id == player_id), None)
        session.game.players = [p for p in session.game.players if p.id != player_id]
        # Stash the player object so a rejoin with the same device token
        # restores their identity and game state (role, score, position...).
        if removed and game_code and device_token:
            stash_player(game_code, device_token, removed)
        if not getattr(session, 'started', False):
            await manager.send("tv", {
                "type": "player_left",
                "player_id": player_id,
                "players": [p.to_dict() for p in session.game.players],
            })


async def _notify_reconnect(session, player_id):
    """Give the game a chance to restore the player's screen (optional hook)."""
    hook = getattr(session, "handle_player_reconnect", None)
    if hook:
        try:
            await hook(player_id)
        except Exception as e:
            print(f"[phone-ws] handle_player_reconnect failed for {player_id}: {e}")


def _next_player_id(session):
    """Monotonic per-session counter — ids stay unique even after players
    leave (len()-based ids would collide with later joiners)."""
    num = getattr(session, '_player_counter', 0) + 1
    session._player_counter = num
    return f"p{num}"


def _create_player(game_type, player_id, idx):
    """Create a Player object for the given game type with default name/avatar."""
    try:
        mod = importlib.import_module(f"games.{game_type}.models")
        Player = mod.Player
        DEFAULT_EMOJIS = mod.DEFAULT_EMOJIS
        DEFAULT_COLORS = mod.DEFAULT_COLORS
    except (ModuleNotFoundError, AttributeError) as e:
        print(f"[phone-ws] Could not load models for '{game_type}': {e}")
        return None

    default_name = DEFAULT_NAMES[idx] if idx < len(DEFAULT_NAMES) else f"Player {idx + 1}"
    default_avatar = {
        "emoji": DEFAULT_EMOJIS[idx % len(DEFAULT_EMOJIS)],
        "color": DEFAULT_COLORS[idx % len(DEFAULT_COLORS)],
    }
    return Player(player_id, default_name, avatar=default_avatar)


@router.websocket("/phone/ws")
async def phone_ws(websocket: WebSocket):
    await websocket.accept()
    print("[phone-ws] New phone connection")

    player_id = None
    session = None
    game_code = None
    device_token = None

    try:
        # Send join screen (no player_id yet, send directly)
        await send_screen_ws(websocket, "join")

        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            msg_type = msg.get("type", "")

            if msg_type == "join":
                code = msg.get("code", "").strip().upper()
                expected = get_game_code()
                if code != expected:
                    print(f"[phone-ws] Invalid code: {code} (expected {expected})")
                    await send_screen_ws(websocket, "error", {"message": "Invalid game code. Try again."})
                    continue

                game_type = get_active_game_type()
                if not game_type:
                    await send_screen_ws(websocket, "waiting_game", {"code": code})
                    continue

                session = await get_or_create_session(code, game_type)
                if not session:
                    await send_screen_ws(websocket, "error", {"message": "Could not start session. Please try again."})
                    continue

                game_code = code
                token = msg.get("token")
                started = getattr(session, 'started', False)

                # Reconnect — token maps to a player still in the session
                # (zombie connection or second tab: adopt the identity).
                existing_pid = get_player_id_for_token(code, token) if token else None
                if existing_pid and any(p.id == existing_pid for p in session.game.players):
                    player_id = existing_pid
                    device_token = token
                    await manager.connect(player_id, websocket)
                    print(f"[phone-ws] Player {player_id} re-attached to game {game_code}")
                    if started:
                        await send_screen(manager, player_id, "waiting")
                        await _notify_reconnect(session, player_id)
                    else:
                        await send_screen(manager, player_id, "lobby")
                    continue

                # Reconnect — player disconnected earlier, restore stashed state
                stashed = pop_stashed_player(code, token) if token else None
                if stashed:
                    player_id = stashed.id
                    device_token = token
                    session.game.players.append(stashed)
                    register_player_token(code, token, player_id)
                    await manager.connect(player_id, websocket)
                    print(f"[phone-ws] Player {player_id} ({stashed.name}) rejoined game {game_code}")
                    if started:
                        # Next phase broadcast pushes the proper game screen;
                        # don't send player_joined to TV (showLobby would
                        # clobber the mid-game display).
                        await send_screen(manager, player_id, "waiting")
                        await _notify_reconnect(session, player_id)
                    else:
                        await send_screen(manager, player_id, "lobby")
                        await manager.send("tv", {
                            "type": "player_joined",
                            "player_id": player_id,
                            "player_name": stashed.name,
                            "players": [p.to_dict() for p in session.game.players],
                        })
                    continue

                # Fresh join
                idx = len(session.game.players)
                max_players = getattr(session.game, 'MAX_PLAYERS', 10)
                if idx >= max_players:
                    await send_screen_ws(websocket, "error", {"message": "This game is full."})
                    continue

                player_id = _next_player_id(session)

                player = _create_player(game_type, player_id, idx)
                if not player:
                    await send_screen_ws(websocket, "error", {"message": "Failed to create player."})
                    player_id = None
                    continue

                session.game.players.append(player)
                device_token = token
                register_player_token(code, token, player_id)

                # Register in connection manager (now has player_id)
                await manager.connect(player_id, websocket)
                print(f"[phone-ws] Player {player_id} joined game {game_code} (total: {len(session.game.players)})")

                # Send lobby screen
                await send_screen(manager, player_id, "lobby")

                # Notify TV
                await manager.send("tv", {
                    "type": "player_joined",
                    "player_id": player_id,
                    "player_name": player.name,
                    "players": [p.to_dict() for p in session.game.players],
                })

            elif msg_type == "set_name":
                if not player_id or not session:
                    continue
                player = next((p for p in session.game.players if p.id == player_id), None)
                if not player:
                    continue

                new_name = msg.get("name", "").strip()
                if new_name:
                    player.name = new_name
                avatar = msg.get("avatar")
                if avatar and isinstance(avatar, dict):
                    player.avatar = {
                        "emoji": avatar.get("emoji", player.avatar["emoji"]),
                        "color": avatar.get("color", player.avatar["color"]),
                    }
                print(f"[phone-ws] Player {player_id} updated: name='{player.name}'")

                # Notify TV
                await manager.send("tv", {
                    "type": "player_joined",
                    "player_id": player_id,
                    "player_name": player.name,
                    "players": [p.to_dict() for p in session.game.players],
                })

            elif msg_type == "request_screen":
                # Allow screens (like error) to request navigation
                screen = msg.get("screen", "join")
                await send_screen_ws(websocket, screen)

            else:
                # Delegate game-specific messages to session
                if player_id and session and hasattr(session, "handle_player_message"):
                    await session.handle_player_message(player_id, msg)

    except WebSocketDisconnect:
        if player_id:
            print(f"[phone-ws] Player {player_id} disconnected")
            await _cleanup_player(player_id, session, websocket, game_code, device_token)
    except Exception as e:
        print(f"[phone-ws] Error: {e}")
        if player_id:
            await _cleanup_player(player_id, session, websocket, game_code, device_token)
