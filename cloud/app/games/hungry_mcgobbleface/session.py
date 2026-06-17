import asyncio
import json
from .game import HungryGame
from .models import Phase
from phone_ui.screens import send_screen, send_data


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = HungryGame(players)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True
        self.game.phase = Phase.ROLE_REVEAL
        await self.run_loop()

    async def run_loop(self):
        while not self.game.game_over:
            if self.game.phase == Phase.ROLE_REVEAL:
                await self.role_reveal_phase()
            elif self.game.phase == Phase.PLAYING:
                await self.playing_phase()
            elif self.game.phase == Phase.ROUND_END:
                await self.round_end_phase()
            elif self.game.phase == Phase.END:
                await self.end_phase()
            else:
                break

    async def role_reveal_phase(self):
        self.game.assign_roles()
        self.game.spawn_players()

        # Send role screen to each phone
        for player in self.game.players:
            await send_screen(self.manager, player.id, "hungry_mcgobbleface/role", {
                "role": player.role,
            })

        # Notify TV
        await self.manager.send("tv", {
            "type": "phase",
            "phase": "ROLE_REVEAL",
            "players": [p.to_dict() for p in self.game.players],
        })

        await asyncio.sleep(3)
        self.game.phase = Phase.PLAYING

    async def playing_phase(self):
        # Notify TV
        await self.manager.send("tv", {
            "type": "phase",
            "phase": "PLAYING",
            "players": [p.to_dict() for p in self.game.players],
        })

        # Send playing screen to each phone (once)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "hungry_mcgobbleface/playing", {
                "role": player.role,
            })

        # Game tick loop
        while not self.game.game_over:
            events = self.game.tick()
            self.game.check_end_conditions()

            # Broadcast game state to TV
            state = self.game.get_state()
            await self.manager.send("tv", {
                "type": "game_state",
                **state,
            })

            # Send score updates to phones via data messages
            for player in self.game.players:
                await send_data(self.manager, player.id, {
                    "score": player.score,
                    "powered": player.powered,
                    "time_left": round(self.game.time_left(), 1),
                    "alive": player.alive,
                })

            await asyncio.sleep(0.2)

        self.game.phase = Phase.ROUND_END

    async def round_end_phase(self):
        # Send to TV
        await self.manager.send("tv", {
            "type": "round_end",
            "winner": self.game.winner,
            "players": [p.to_dict() for p in self.game.players],
            "dots_remaining": self.game.dots_remaining,
            "total_dots": self.game.total_dots,
        })

        # Send end screen to all phones
        all_players = [{**p.to_dict(), "role": p.role} for p in self.game.players]
        players_json = json.dumps(all_players)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": self.game.winner,
                "players_json": players_json,
            })

        await asyncio.sleep(5)
        self.game.phase = Phase.END

    async def end_phase(self):
        all_players = [{**p.to_dict(), "role": p.role} for p in self.game.players]

        await self.manager.send("tv", {
            "type": "game_end",
            "winner": self.game.winner,
            "players": all_players,
        })

        players_json = json.dumps(all_players)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": self.game.winner,
                "players_json": players_json,
            })

        self.game.game_over = True

    async def handle_player_message(self, player_id, msg):
        """Handle game-specific messages from phone clients."""
        if msg.get("type") == "direction":
            player = next((p for p in self.game.players if p.id == player_id), None)
            if player:
                self.game.set_direction(player, msg.get("dir", ""))
