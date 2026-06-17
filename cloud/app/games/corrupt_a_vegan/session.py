import asyncio
import json
from .game import CorruptAVeganGame
from .models import Player, Phase
from phone_ui.screens import send_screen


class GameSession:
    def __init__(self, manager, players):
        self.manager = manager
        self.game = CorruptAVeganGame(players)
        self.started = False

    # --- Audio helpers ---

    async def play_narrator(self, filename, voice_pack="default"):
        await self.manager.send("tv", {
            "type": "audio", "action": "play_narrator",
            "voice_pack": voice_pack, "file": filename,
        })

    async def play_music(self, filename, category="music", fade=2.0):
        await self.manager.send("tv", {
            "type": "audio", "action": "play_music",
            "category": category, "file": filename, "fade": fade,
        })

    async def stop_music(self, fade=1.0):
        await self.manager.send("tv", {
            "type": "audio", "action": "stop_music", "fade": fade,
        })

    async def play_sfx(self, filename, category="sfx"):
        await self.manager.send("tv", {
            "type": "audio", "action": "play_sfx",
            "category": category, "file": filename,
        })

    async def preload_audio(self, files):
        await self.manager.send("tv", {
            "type": "audio", "action": "preload", "files": files,
        })

    async def stop_all_audio(self):
        await self.manager.send("tv", {
            "type": "audio", "action": "stop_all",
        })

    async def start(self):
        """Start the game loop."""
        if self.started:
            print("[session] start() called but already started, ignoring")
            return
        self.started = True
        print(f"[session] Game starting with {len(self.game.players)} players")
        self.game.phase = Phase.ROLE_REVEAL
        await self.run_loop()

    async def run_loop(self):
        print("[session] Entering game loop")
        while not self.game.game_over:
            print(f"[session] Phase: {self.game.phase.name}")
            if self.game.phase == Phase.ROLE_REVEAL:
                await self.role_reveal_phase()
            elif self.game.phase == Phase.VOTING:
                await self.voting_phase()
            elif self.game.phase == Phase.RESULTS:
                await self.results_phase()
            elif self.game.phase == Phase.END:
                await self.end_phase()
            else:
                print(f"[session] Unknown phase {self.game.phase}, breaking")
                break
        print("[session] Game loop ended")

    async def role_reveal_phase(self):
        print("[session] === ROLE REVEAL ===")
        self.game.assign_roles()

        # Send each player their role screen
        for player in self.game.players:
            print(f"[session]   {player.name} -> {player.role_data['name']} ({player.role_key})")
            await send_screen(self.manager, player.id, "corrupt_a_vegan/role", {
                "title": player.role_data["title"],
                "name": player.role_data["name"],
                "description": player.role_data["description"],
                "private_action": player.role_data["private_action"],
            })

        # Tell TV roles have been assigned
        print("[session] Sending ROLE_REVEAL phase to TV")
        await self.manager.send("tv", {
            "type": "phase",
            "phase": "ROLE_REVEAL",
            "players": [p.to_dict() for p in self.game.players],
        })

        print("[session] Waiting 8s for players to read roles...")
        await asyncio.sleep(8)

        self.game.phase = Phase.VOTING
        print("[session] Role reveal complete, moving to VOTING")

    async def voting_phase(self):
        print(f"[session] === VOTING (Round {self.game.round}) ===")
        self.game.phase = Phase.VOTING
        living = self.game.living_players()
        print(f"[session] Living players: {[p.name for p in living]}")

        # Tell TV we're voting
        await self.manager.send("tv", {
            "type": "phase",
            "phase": "VOTING",
            "round": self.game.round,
            "players": [p.to_dict() for p in self.game.players],
        })

        # Send each living player the voting screen
        for player in living:
            targets = [
                {"id": t.id, "name": t.name}
                for t in living if t.id != player.id
            ]
            print(f"[session]   Sending {len(targets)} targets to {player.name}")
            await send_screen(self.manager, player.id, "corrupt_a_vegan/voting", {
                "round": str(self.game.round),
                "targets_json": json.dumps(targets),
                "role_title": player.role_data["title"],
                "role_name": player.role_data["name"],
            })

        # Wait for all votes
        print(f"[session] Waiting for {len(living)} votes...")
        while not self.game.all_votes_in():
            await asyncio.sleep(0.1)

        print(f"[session] All votes in: {self.game.votes}")
        victim = self.game.resolve_votes()
        self.game.phase = Phase.RESULTS

        self._last_victim = victim
        if victim:
            print(f"[session] Vote resolved: {victim.name} eliminated")

    async def results_phase(self):
        victim = self._last_victim
        print(f"[session] === RESULTS ===")

        if victim:
            print(f"[session] Eliminated: {victim.name} (was {victim.role_data['name']})")
            # Send result to TV
            await self.manager.send("tv", {
                "type": "vote_result",
                "eliminated": victim.name,
                "eliminated_id": victim.id,
                "role": victim.role_data["name"],
                "role_key": victim.role_key,
                "avatar": victim.avatar,
                "players": [p.to_dict() for p in self.game.players],
            })

            # Send result screen to all players
            for player in self.game.players:
                await send_screen(self.manager, player.id, "corrupt_a_vegan/result", {
                    "eliminated": victim.name,
                    "role": victim.role_data["name"],
                    "role_title": player.role_data["title"] if player.role_data else "",
                })
        else:
            print("[session] No victim (tie or no votes)")

        # Check win conditions
        self.game.check_end_conditions()
        living = self.game.living_players()
        omni = sum(1 for p in living if p.role_key == "OMNIVORE")
        town = len(living) - omni
        print(f"[session] Alive: {omni} omnivore(s), {town} townspeople")

        if self.game.game_over:
            print(f"[session] GAME OVER — winner: {self.game.winner}")
        else:
            print(f"[session] Game continues")

        print("[session] Waiting 5s for results display...")
        await asyncio.sleep(5)

        if self.game.game_over:
            self.game.phase = Phase.END
        else:
            self.game.round += 1
            self.game.phase = Phase.VOTING
            print(f"[session] Moving to round {self.game.round}")

    async def end_phase(self):
        print(f"[session] === GAME END ===")
        print(f"[session] Winner: {self.game.winner}")

        all_players = []
        for p in self.game.players:
            status = "alive" if p.alive else "dead"
            print(f"[session]   {p.name}: {p.role_data['name']} ({p.role_key}) - {status}")
            all_players.append({
                **p.to_dict(),
                "role_key": p.role_key,
                "role_name": p.role_data["name"],
            })

        # Send game end to TV
        await self.manager.send("tv", {
            "type": "game_end",
            "winner": self.game.winner,
            "players": all_players,
        })

        # Send end screen to all phones
        players_json = json.dumps(all_players)
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": self.game.winner,
                "players_json": players_json,
            })

        self.game.game_over = True
        print("[session] Game complete")

    async def handle_player_message(self, player_id, msg):
        """Handle game-specific messages from phone clients."""
        if msg.get("type") == "vote":
            voter = next((p for p in self.game.players if p.id == player_id), None)
            target = next(
                (p for p in self.game.players if p.id == msg.get("target_id")),
                None,
            )
            if not voter or not target:
                print(f"[session] Vote error: unknown player")
                return
            try:
                self.game.register_vote(voter, target)
                votes_in = len(self.game.votes)
                votes_needed = len(self.game.living_players())
                print(f"[session] Vote: {voter.name} -> {target.name} ({votes_in}/{votes_needed})")

                # Send voted screen
                await send_screen(self.manager, player_id, "corrupt_a_vegan/voted", {
                    "role_title": voter.role_data["title"] if voter.role_data else "",
                })
            except ValueError as e:
                print(f"[session] Invalid vote from {voter.name}: {e}")
