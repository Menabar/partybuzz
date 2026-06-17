import asyncio
from .game import FunFactsScene
from .models import Phase
from phone_ui.screens import send_screen


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = FunFactsScene(players)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True

        for player in self.game.players:
            await send_screen(self.manager, player.id, "fun_facts/waiting", {})

        # Send initial scene state
        await self.manager.send("tv", {
            "type": "scene_state",
            "scene_id": "fun_facts",
            "config": self.game.get_config(),
        })

        # Periodically send new facts
        while not self.game.game_over:
            await asyncio.sleep(11)  # display_seconds + gap_seconds
            await self.manager.send("tv", {
                "type": "scene_state",
                "scene_id": "fun_facts",
                "config": self.game.get_config(),
            })

    async def handle_player_message(self, player_id, msg):
        pass
