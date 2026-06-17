from typing import Dict

class GameSocket:
    def __init__(self, manager):
        self.manager = manager

    async def send_role(self, player):
        await self.manager.send(player.id, {
            "type": "role",
            **player.role_data
        })

    async def broadcast(self, message):
        await self.manager.broadcast(message)
