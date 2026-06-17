import asyncio
import json
from .game import SensitiveSoulGame
from .level_loader import load_level
from .models import Phase, Role, ROLE_LABELS
from phone_ui.screens import send_screen, send_data


class GameSession:
    def __init__(self, manager, players, level_id=None, mode="classic"):
        self.manager = manager
        level = load_level(level_id) if level_id else None
        self.game = SensitiveSoulGame(players, level=level, mode=mode)
        self.started = False

    async def start(self):
        if self.started:
            return
        self.started = True
        print(f"[sensitive_soul] Game starting with {len(self.game.players)} players, mode={self.game.mode}")

        # Assign roles if in roles mode
        if self.game.mode == "roles":
            self.game.assign_roles()
            for p in self.game.players:
                print(f"[sensitive_soul] {p.name} → {p.role.value if p.role else 'none'}")

        self.game.phase = Phase.READY
        await self.run_loop()

    async def run_loop(self):
        while not self.game.game_over:
            if self.game.phase == Phase.READY:
                await self.ready_phase()
            elif self.game.phase == Phase.PLAYING:
                await self.playing_phase()
            elif self.game.phase == Phase.END:
                await self.end_phase()
            else:
                break
        print("[sensitive_soul] Game loop ended")

    async def ready_phase(self):
        print("[sensitive_soul] === READY ===")

        # Send playing screen with role info
        for player in self.game.players:
            screen_vars = {
                "mode": self.game.mode,
                "role": player.role.value if player.role else "",
                "role_label": ROLE_LABELS.get(player.role, "") if player.role else "",
                "can_left": "true" if (self.game.mode == "classic" or player.role == Role.PUSH_LEFT) else "false",
                "can_right": "true" if (self.game.mode == "classic" or player.role == Role.PUSH_RIGHT) else "false",
                "has_brake": "true" if player.role == Role.BRAKE else "false",
                "has_dash": "true" if player.role == Role.DASH else "false",
                "has_shield": "true" if player.role == Role.SHIELD else "false",
            }
            await send_screen(self.manager, player.id, "sensitive_soul/playing", screen_vars)

        # Countdown on TV
        for i in range(3, 0, -1):
            await self.manager.send("tv", {
                "type": "phase",
                "phase": "READY",
                "countdown": i,
                "players": [p.to_dict() for p in self.game.players],
                **self.game.get_state(),
            })
            await asyncio.sleep(1)

        self.game.phase = Phase.PLAYING

    async def playing_phase(self):
        print("[sensitive_soul] === PLAYING ===")
        print(f"[sensitive_soul] Ghost at ({self.game.ghost.x:.1f}, {self.game.ghost.y}), HP={self.game.ghost.hp}")

        while not self.game.game_over:
            events = self.game.tick()
            self.game.check_end_conditions()

            # Log events
            for e in events:
                if e["event"] in ("wall_hit", "hazard_hit"):
                    print(f"[sensitive_soul] {e['event']}! HP={e['hp']}")
                elif e["event"] == "finished":
                    print("[sensitive_soul] Reached the finish line!")
                elif e["event"] == "shield_absorbed":
                    print("[sensitive_soul] Shield absorbed a hit!")

            # Broadcast state to TV
            await self.manager.send("tv", {
                "type": "game_state",
                **self.game.get_state(),
            })

            # Update all phones
            last_event = events[-1]["event"] if events else None
            for player in self.game.players:
                phone_data = {
                    "hp": self.game.ghost.hp,
                    "max_hp": self.game.ghost.max_hp,
                    "progress": self.game.get_state()["progress"],
                    "alive": self.game.ghost.hp > 0,
                    "last_event": last_event,
                    "damage_cooldown": self.game.damage_cooldown > 0,
                }
                # Add role-specific data
                if self.game.mode == "roles" and player.role:
                    phone_data["brake_active"] = self.game.brake_active > 0
                    phone_data["brake_cooldown"] = self.game.brake_cooldown_remaining > 0
                    phone_data["shield_active"] = self.game.shield_active > 0
                    phone_data["dash_charges"] = self.game.dash_charges.get(player.id, 0)
                    phone_data["shield_charges"] = self.game.shield_charges.get(player.id, 0)

                await send_data(self.manager, player.id, phone_data)

            await asyncio.sleep(0.1)

        self.game.phase = Phase.END

    async def end_phase(self):
        won = self.game.winner == "players"
        print(f"[sensitive_soul] === GAME END === {'WIN' if won else 'LOSE'}")
        print(f"[sensitive_soul] Progress: {self.game.get_state()['progress']}%")

        result = {
            "type": "game_end",
            "winner": self.game.winner,
            "won": won,
            "progress": self.game.get_state()["progress"],
            "players": [p.to_dict() for p in self.game.players],
            "ghost": self.game.ghost.to_dict(),
        }

        await self.manager.send("tv", result)

        players_json = json.dumps([p.to_dict() for p in self.game.players])
        for player in self.game.players:
            await send_screen(self.manager, player.id, "end", {
                "winner": "Everyone" if won else "The Course",
                "players_json": players_json,
            })

        self.game.game_over = True

    async def handle_player_message(self, player_id, msg):
        msg_type = msg.get("type", "")

        if msg_type == "nudge":
            direction = msg.get("dir", "")
            self.game.add_nudge(direction, player_id=player_id)

        elif msg_type == "brake":
            if self.game.activate_brake(player_id):
                print(f"[sensitive_soul] Brake activated by {player_id}")

        elif msg_type == "dash":
            if self.game.activate_dash(player_id):
                print(f"[sensitive_soul] Dash activated by {player_id}")

        elif msg_type == "shield":
            if self.game.activate_shield(player_id):
                print(f"[sensitive_soul] Shield activated by {player_id}")
