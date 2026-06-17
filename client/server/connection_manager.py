# server/connection_manager.py
from fastapi import WebSocket
from typing import Dict

import tv_state

class ConnectionManager:
    def __init__(self):
        # key: client_id (player_id or "tv"), value: WebSocket
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, client_id: str, websocket: WebSocket):
        self.active_connections[client_id] = websocket
        print(f"[manager] Connected: {client_id} (total: {len(self.active_connections)})")

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]
            print(f"[manager] Disconnected: {client_id} (total: {len(self.active_connections)})")

    async def send(self, client_id: str, message: dict) -> bool:
        # Record TV-bound messages (even while disconnected) so the display
        # state can be replayed when the TV reconnects.
        if client_id == "tv":
            tv_state.record(message)
        websocket = self.active_connections.get(client_id)
        if not websocket:
            print(f"[manager] WARNING: send to {client_id} failed — not connected")
            return False
        try:
            await websocket.send_json(message)
            return True
        except Exception as e:
            print(f"[manager] send to {client_id} failed: {e}")
            self.disconnect(client_id)
            return False

    async def broadcast(self, message: dict):
        dead = []
        for cid, websocket in list(self.active_connections.items()):
            try:
                await websocket.send_json(message)
            except Exception as e:
                print(f"[manager] broadcast to {cid} failed: {e}")
                dead.append(cid)
        for cid in dead:
            self.disconnect(cid)

    async def send_to_players(self, message: dict):
        """Broadcast to all connections except the TV."""
        player_ids = [cid for cid in self.active_connections if cid != "tv"]
        dead = []
        for client_id in player_ids:
            websocket = self.active_connections.get(client_id)
            if websocket:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    print(f"[manager] send_to_players to {client_id} failed: {e}")
                    dead.append(client_id)
        for cid in dead:
            self.disconnect(cid)

# Create a global instance for the server to use
manager = ConnectionManager()
