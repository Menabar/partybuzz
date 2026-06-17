import asyncio
from .game import RainforestScene
from .models import Phase
from phone_ui.screens import send_screen


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = RainforestScene(players)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True

        for player in self.game.players:
            await send_screen(self.manager, player.id, "rainforest/waiting", {})

        await self.manager.send("tv", {
            "type": "scene_state",
            "scene_id": "rainforest",
            "config": self.game.get_config(),
        })

        while not self.game.game_over:
            await asyncio.sleep(1)

    async def handle_player_message(self, player_id, msg):
        pass
