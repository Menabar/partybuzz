from typing import Dict

class GameSocket:
    def __init__(self, manager):
        self.manager = manager

    async def send_label(self):
        await self.manager.broadcast({
            "type": "action",
            "inputs": "label"
        })

    async def send_draw(self):
        await self.manager.broadcast({
            "type": "action",
            "inputs": "draw"
        })

    async def send_vote(self, player):
        await self.manager.broadcast({
            "type": "action",
            "inputs": "vote",
            "plaer": player.id
        })