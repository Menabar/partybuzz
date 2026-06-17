from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from .session import GameSession
from .models import Player
from .websocket import manager  # your ConnectionManager instance

router = APIRouter()
sessions = {}  # game_id -> GameSession

@router.websocket("/close-enough/ws/{game_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, game_id: str, player_id: str):
    await manager.connect(player_id, websocket)

    # Create session if it doesn't exist
    if game_id not in sessions:
        sessions[game_id] = GameSession(manager, [])

    session = sessions[game_id]

    # Add player if first time
    if player_id not in [p.id for p in session.game.players]:
        session.game.players.append(Player(player_id, f"Player {player_id}"))

    try:
        while True:
            message = await websocket.receive_json()

            # Forward messages to the session/game
            if message["type"] == "vote":
                voter = next(p for p in session.game.players if p.id == player_id)
                target = next(p for p in session.game.players if p.id == message["target_id"])
                try:
                    session.game.register_vote(voter, target)
                except ValueError:
                    await manager.send(player_id, {
                        "type": "error",
                        "message": "Invalid vote"
                    })

            # Could handle other message types here

    except WebSocketDisconnect:
        manager.disconnect(player_id)
