import asyncio
import json
from .game import HotPotatoGame
from .models import Phase
from phone_ui.screens import send_screen, send_data


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = HotPotatoGame(players)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True
        print(f"[hot_potato] Game starting with {len(self.game.players)} players")
        self.game.arrange_circle()
        self.game.phase = Phase.READY
        await self.run_loop()

    async def run_loop(self):
        while not self.game.game_over:
            if self.game.phase == Phase.READY:
                await self.ready_phase()
            elif self.game.phase == Phase.PLAYING:
                await self.playing_phase()
            elif self.game.phase == Phase.ROUND_END:
                await self.round_end_phase()
            elif self.game.phase == Phase.END:
                await self.end_phase()
            else:
                break
        print("[hot_potato] Game loop ended")

    def _neighbor_names(self, player):
        """Build {direction: neighbor_name} dict for a player."""
        neighbors = {}
        for d in self.game.directions:
            n = self.game.get_neighbor(player, d)
            neighbors[d] = n.name if n else "?"
        return neighbors

    async def ready_phase(self):
        print(f"[hot_potato] === READY (Round {self.game.round + 1}) ===")
        self.game.start_round()

        circle = self.game.players_by_position()
        living = self.game.living_players()

        # Send each player their neighbors for all directions
        for player in living:
            neighbors = self._neighbor_names(player)
            await send_screen(self.manager, player.id, "hot_potato/ready", {
                "round": str(self.game.round),
                "neighbors_json": json.dumps(neighbors),
                "directions_json": json.dumps(self.game.directions),
                "has_bomb": "true" if player.holding_bomb else "false",
            })

        # Notify TV
        await self.manager.send("tv", {
            "type": "phase",
            "phase": "READY",
            "round": self.game.round,
            "players": [p.to_dict() for p in circle],
            "bomb_holder_id": self.game.bomb_holder_id,
        })

        print(f"[hot_potato] Bomb starts with {next(p.name for p in self.game.players if p.holding_bomb)}")
        await asyncio.sleep(5)
        self.game.phase = Phase.PLAYING

    async def playing_phase(self):
        print(f"[hot_potato] === PLAYING (Round {self.game.round}) ===")

        # Send playing screen once
        living = self.game.living_players()
        for player in living:
            neighbors = self._neighbor_names(player)
            await send_screen(self.manager, player.id, "hot_potato/playing", {
                "neighbors_json": json.dumps(neighbors),
                "directions_json": json.dumps(self.game.directions),
            })

        # Tick loop
        while self.game.phase == Phase.PLAYING:
            events = self.game.tick()

            # Broadcast state to TV
            await self.manager.send("tv", {
                "type": "game_state",
                **self.game.get_state(),
            })

            # Update each phone
            for player in self.game.players:
                await send_data(self.manager, player.id, {
                    "holding_bomb": player.holding_bomb,
                    "time_left": round(self.game.time_left(), 1),
                    "alive": player.alive,
                    "score": player.score,
                })

            await asyncio.sleep(0.1)

    async def round_end_phase(self):
        victim = self.game.last_eliminated
        print(f"[hot_potato] === ROUND END ===")

        if victim:
            print(f"[hot_potato] Eliminated: {victim.name}")
            await self.manager.send("tv", {
                "type": "vote_result",
                "eliminated": victim.name,
                "eliminated_id": victim.id,
                "avatar": victim.avatar,
                "players": [p.to_dict() for p in self.game.players_by_position()],
            })

            for player in self.game.players:
                await send_screen(self.manager, player.id, "hot_potato/ready", {
                    "round": str(self.game.round),
                    "neighbors_json": json.dumps({}),
                    "directions_json": json.dumps(self.game.directions),
                    "has_bomb": "false",
                    "eliminated_name": victim.name,
                })

        self.game.check_end_conditions()
        living = self.game.living_players()
        print(f"[hot_potato] {len(living)} players remaining")

        await asyncio.sleep(4)

        if self.game.game_over:
            self.game.phase = Phase.END
        else:
            self.game.phase = Phase.READY

    async def end_phase(self):
        print(f"[hot_potato] === GAME END ===")
        print(f"[hot_potato] Winner: {self.game.winner}")

        all_players = []
        for p in sorted(self.game.players, key=lambda p: p.score, reverse=True):
            all_players.append({
                **p.to_dict(),
                "rank": "Winner" if p.name == self.game.winner else "Eliminated",
            })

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
        if msg.get("type") == "shake":
            player = next((p for p in self.game.players if p.id == player_id), None)
            if not player or not player.alive:
                return
            direction = msg.get("dir", "")
            success, event = self.game.attempt_pass(player, direction)
            if success and event:
                print(f"[hot_potato] Bomb: {event['from_name']} -> {event['to_name']} ({direction})")
