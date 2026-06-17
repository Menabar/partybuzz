"""
Bidding War — Integration Test

Tests game logic and session loop across 2 layers:
  Layer 1: Game logic (no network) — auction + battle
  Layer 2: GameSession with mock manager (async)

Output is written to test/bidding_war_output.md
"""

import sys
import os
import time
import asyncio
import traceback
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

# ── Path setup ──────────────────────────────────────────────────────────────
GAMES_DIR = os.path.join(os.path.dirname(__file__), "..", "cloud", "app", "games")
CLIENT_DIR = os.path.join(os.path.dirname(__file__), "..", "client", "server")
sys.path.insert(0, os.path.abspath(GAMES_DIR))
sys.path.insert(0, os.path.abspath(CLIENT_DIR))

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "bidding_war_output.md")


# ── Report writer ───────────────────────────────────────────────────────────
class ReportWriter:
    def __init__(self):
        self.results = []
        self.start_time = time.time()

    def log(self, layer, test_name, status, notes="", debug=""):
        self.results.append((layer, test_name, status, notes, debug))
        icon = {"PASS": "\u2705", "FAIL": "\u274c"}.get(status, "\u2753")
        print(f"  {icon} [{status}] {test_name}: {notes}")

    def write(self, path):
        lines = []
        lines.append("# Bidding War \u2014 Integration Test Report\n")
        lines.append(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Game:** bidding_war  |  **Players:** 4")
        lines.append(f"**Elapsed:** {time.time() - self.start_time:.2f}s\n")
        lines.append("---\n")

        current_layer = None
        for layer, test_name, status, notes, debug in self.results:
            if layer != current_layer:
                current_layer = layer
                lines.append(f"## {layer}\n")
            icon = {"PASS": "PASS", "FAIL": "FAIL"}.get(status, "???")
            lines.append(f"### {test_name} [{icon}]\n")
            if notes:
                lines.append(f"{notes}\n")
            if debug:
                lines.append("```")
                lines.append(debug)
                lines.append("```\n")

        lines.append("---\n")
        lines.append("## Summary\n")
        lines.append("| Layer | Test | Status | Notes |")
        lines.append("|-------|------|--------|-------|")
        for layer, test_name, status, notes, _ in self.results:
            lines.append(f"| {layer} | {test_name} | {status} | {notes} |")

        counts = {"PASS": 0, "FAIL": 0}
        for _, _, status, _, _ in self.results:
            counts[status] = counts.get(status, 0) + 1
        lines.append(f"\n**Totals:** {counts['PASS']} passed, {counts['FAIL']} failed")

        Path(path).write_text("\n".join(lines))
        print(f"\nReport written to {path}")


report = ReportWriter()


# ── Layer 1: Game Logic (no network) ───────────────────────────────────────
def run_layer1():
    print("\n=== Layer 1: Game Logic (direct, no network) ===\n")
    LAYER = "Layer 1: Game Logic"

    try:
        from bidding_war.models import Player, Phase
        from bidding_war.game import BiddingWarGame, WEAPONS, VEHICLES, PEA_SHOOTER, DUD_MAP
        report.log(LAYER, "Import game modules", "PASS", "Player, Phase, BiddingWarGame, WEAPONS, VEHICLES imported")
    except Exception as e:
        report.log(LAYER, "Import game modules", "FAIL", str(e), traceback.format_exc())
        return

    # -- Test: Init state --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob"), Player("p3", "Charlie"), Player("p4", "Diana")]
        game = BiddingWarGame(players)

        assert game.phase == Phase.LOBBY
        assert len(game.players) == 4
        assert game.round == 0
        assert len(game.rounds) == 6
        assert game.game_over is False
        assert game.auction_complete is False

        dud_count = sum(1 for r in game.rounds if not r["is_real"])
        assert dud_count == 1

        for r in game.rounds:
            assert "name" in r
            assert "face_value" in r
            assert "weapon_key" in r

        for p in players:
            assert p.coins == 100
            assert p.inventory == []

        report.log(LAYER, "Game init state", "PASS", "4 players, 6 rounds, 1 dud, valid weapon cards")
    except Exception as e:
        report.log(LAYER, "Game init state", "FAIL", str(e), traceback.format_exc())
        return

    # -- Test: Start round --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob"), Player("p3", "Charlie"), Player("p4", "Diana")]
        game = BiddingWarGame(players)
        game.start_round()

        assert game.round == 1
        assert game.current_card is not None
        assert game.current_card == game.rounds[0]
        assert game.insider_claim is None
        for p in players:
            assert p.current_bid is None
            assert p.is_insider is False

        report.log(LAYER, "Start round", "PASS", "Round incremented, card set, players reset")
    except Exception as e:
        report.log(LAYER, "Start round", "FAIL", str(e), traceback.format_exc())

    # -- Test: Insider selection --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob"), Player("p3", "Charlie"), Player("p4", "Diana")]
        game = BiddingWarGame(players)
        game.start_round()
        insider = game.select_insider()

        assert insider.is_insider is True
        assert insider in players
        assert sum(1 for p in players if p.is_insider) == 1
        assert game.get_insider() == insider

        report.log(LAYER, "Insider selection", "PASS", f"Selected {insider.name} as Insider")
    except Exception as e:
        report.log(LAYER, "Insider selection", "FAIL", str(e), traceback.format_exc())

    # -- Test: Place bid + resolve gives weapon --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob"), Player("p3", "Charlie"), Player("p4", "Diana")]
        game = BiddingWarGame(players, num_duds=0)
        game.start_round()
        game.select_insider()

        game.place_bid("p1", 40)
        game.place_bid("p2", 60)
        game.place_bid("p3", 20)
        game.place_bid("p4", 10)
        result = game.resolve_bids()

        assert result["winner_name"] == "Bob"
        assert result["bid"] == 60
        assert result["is_real"] is True
        assert players[1].coins == 40
        assert len(players[1].inventory) == 1
        assert len(players[0].inventory) == 0

        report.log(LAYER, "Resolve bids: winner gets weapon", "PASS", "Bob wins, weapon in inventory")
    except Exception as e:
        report.log(LAYER, "Resolve bids: winner gets weapon", "FAIL", str(e), traceback.format_exc())

    # -- Test: Dud goes to inventory --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=1)
        game.start_round()
        game.select_insider()
        game.place_bid("p1", 30)
        game.place_bid("p2", 10)
        result = game.resolve_bids()

        assert result["is_real"] is False
        assert len(players[0].inventory) == 1
        assert players[0].inventory[0]["is_real"] is False

        report.log(LAYER, "Dud weapon goes to inventory", "PASS", "Dud in inventory, is_real=False")
    except Exception as e:
        report.log(LAYER, "Dud weapon goes to inventory", "FAIL", str(e), traceback.format_exc())

    # -- Test: Auction complete --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=2, num_duds=0)

        for _ in range(2):
            game.start_round()
            game.select_insider()
            game.place_bid("p1", 10)
            game.place_bid("p2", 5)
            game.resolve_bids()
            game.check_auction_over()

        assert game.auction_complete is True
        assert game.game_over is False

        report.log(LAYER, "Auction complete (not game over)", "PASS", "auction_complete=True, game_over=False")
    except Exception as e:
        report.log(LAYER, "Auction complete (not game over)", "FAIL", str(e), traceback.format_exc())

    # -- Test: Vehicle selection --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)

        game.set_vehicle("p1", "buggy")
        game.set_vehicle("p2", "fortress")
        assert players[0].vehicle == "buggy"
        assert players[1].vehicle == "fortress"
        assert game.all_vehicles_in()

        try:
            game.set_vehicle("p1", "helicopter")
            assert False
        except ValueError:
            pass

        report.log(LAYER, "Vehicle selection", "PASS", "Vehicles set, invalid rejected")
    except Exception as e:
        report.log(LAYER, "Vehicle selection", "FAIL", str(e), traceback.format_exc())

    # -- Test: Battle init --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob"), Player("p3", "Charlie")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "buggy")
        game.set_vehicle("p3", "mech")
        game.init_battle()

        assert game.phase == Phase.BATTLE
        assert game.arena is not None
        assert len(game.arena) == 15
        assert players[0].hp == 120
        assert players[1].hp == 80
        assert players[2].hp == 100

        positions = set()
        for p in players:
            pos = (p.x, p.y)
            assert pos not in positions
            positions.add(pos)

        report.log(LAYER, "Battle init", "PASS", "Arena, vehicles, spawns correct")
    except Exception as e:
        report.log(LAYER, "Battle init", "FAIL", str(e), traceback.format_exc())

    # -- Test: Movement --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()
        players[0].x, players[0].y = 2, 1
        players[1].x, players[1].y = 10, 13

        game.set_direction(players[0], "right")
        game.tick()
        assert players[0].x == 3
        assert players[0].facing == "right"

        report.log(LAYER, "Movement + tick", "PASS", "Player moves right")
    except Exception as e:
        report.log(LAYER, "Movement + tick", "FAIL", str(e), traceback.format_exc())

    # -- Test: Projectile hit --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()

        players[0].inventory = [WEAPONS["rocket"].copy()]
        players[0].inventory[0]["is_real"] = True
        players[0].x, players[0].y = 2, 7
        players[0].facing = "right"
        players[1].x, players[1].y = 5, 7

        result = game.fire_weapon("p1", 0)
        assert result["event"] == "projectile_fired"
        assert players[0].inventory[0].get("used") is True

        for _ in range(10):
            game.tick()
            if not game.projectiles:
                break

        expected_damage = int(30 * 0.8)
        assert players[1].hp == 120 - expected_damage

        report.log(LAYER, "Projectile hit", "PASS", f"Rocket hits, armor reduces to {expected_damage} dmg")
    except Exception as e:
        report.log(LAYER, "Projectile hit", "FAIL", str(e), traceback.format_exc())

    # -- Test: Dud backfire --
    try:
        players = [Player("p1", "Alice")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.init_battle()

        players[0].inventory = [DUD_MAP["rocket"].copy()]
        players[0].inventory[0]["is_real"] = False
        hp_before = players[0].hp

        result = game.fire_weapon("p1", 0)
        assert result["event"] == "dud_fired"
        assert result["damage"] == 20
        assert players[0].hp == hp_before - 20
        assert len(game.explosions) > 0
        assert game.explosions[0]["type"] == "dud"

        report.log(LAYER, "Dud weapon backfire", "PASS", "20 self-damage, DUD! explosion")
    except Exception as e:
        report.log(LAYER, "Dud weapon backfire", "FAIL", str(e), traceback.format_exc())

    # -- Test: Shield --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()

        players[1].inventory = [WEAPONS["shield"].copy()]
        players[1].inventory[0]["is_real"] = True
        players[0].inventory = [WEAPONS["rocket"].copy()]
        players[0].inventory[0]["is_real"] = True

        game.fire_weapon("p2", 0)
        assert players[1].shield_active is True

        players[0].x, players[0].y = 2, 7
        players[0].facing = "right"
        players[1].x, players[1].y = 5, 7
        game.fire_weapon("p1", 0)

        for _ in range(10):
            game.tick()
            if not game.projectiles:
                break

        assert players[1].hp == 120
        assert players[1].shield_active is False

        report.log(LAYER, "Shield blocks damage", "PASS", "Shield absorbs hit, hp unchanged")
    except Exception as e:
        report.log(LAYER, "Shield blocks damage", "FAIL", str(e), traceback.format_exc())

    # -- Test: Mine --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()

        players[0].inventory = [WEAPONS["mine"].copy()]
        players[0].inventory[0]["is_real"] = True
        players[0].x, players[0].y = 5, 5
        game.fire_weapon("p1", 0)
        assert len(game.mines) == 1

        players[1].x, players[1].y = 5, 6
        game.set_direction(players[1], "up")
        players[0].x, players[0].y = 1, 1
        players[0].direction = None

        events = game.tick()
        assert any(e.get("event") == "mine_triggered" for e in events)
        assert len(game.mines) == 0

        report.log(LAYER, "Mine trigger", "PASS", "Mine placed, triggered on step")
    except Exception as e:
        report.log(LAYER, "Mine trigger", "FAIL", str(e), traceback.format_exc())

    # -- Test: EMP --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()

        players[0].inventory = [WEAPONS["emp"].copy()]
        players[0].inventory[0]["is_real"] = True
        players[0].x, players[0].y = 5, 5
        players[1].x, players[1].y = 7, 5

        result = game.fire_weapon("p1", 0)
        assert result["event"] == "emp_fired"
        assert "Bob" in result["stunned"]

        report.log(LAYER, "EMP stun", "PASS", "EMP stuns nearby Bob")
    except Exception as e:
        report.log(LAYER, "EMP stun", "FAIL", str(e), traceback.format_exc())

    # -- Test: Battle end last standing --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()
        players[1].hp = 0
        players[1].alive = False
        game.check_battle_over()

        assert game.game_over is True
        assert game.winner == "Alice"

        report.log(LAYER, "Battle end: last standing", "PASS", "Alice wins")
    except Exception as e:
        report.log(LAYER, "Battle end: last standing", "FAIL", str(e), traceback.format_exc())

    # -- Test: Battle end timer --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "tank")
        game.init_battle()
        players[0].hp = 80
        players[1].hp = 50
        game.battle_start_time = time.time() - 61
        game.check_battle_over()

        assert game.game_over is True
        assert game.winner == "Alice"

        report.log(LAYER, "Battle end: timer", "PASS", "Alice wins with 80hp vs 50hp")
    except Exception as e:
        report.log(LAYER, "Battle end: timer", "FAIL", str(e), traceback.format_exc())

    # -- Test: Pea shooter unlimited --
    try:
        players = [Player("p1", "Alice")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.init_battle()
        players[0].x, players[0].y = 3, 3
        players[0].facing = "right"

        for _ in range(5):
            result = game.fire_weapon("p1", -1)
            assert result["event"] == "projectile_fired"
            game.projectiles.clear()

        assert players[0].weapons_used == 0

        report.log(LAYER, "Pea shooter unlimited", "PASS", "Fires 5x, no limit")
    except Exception as e:
        report.log(LAYER, "Pea shooter unlimited", "FAIL", str(e), traceback.format_exc())

    # -- Test: get_battle_state --
    try:
        players = [Player("p1", "Alice"), Player("p2", "Bob")]
        game = BiddingWarGame(players, num_rounds=1, num_duds=0)
        game.set_vehicle("p1", "tank")
        game.set_vehicle("p2", "buggy")
        game.init_battle()

        state = game.get_battle_state()
        assert "arena" in state
        assert "players" in state
        assert "projectiles" in state
        assert "time_left" in state
        assert len(state["players"]) == 2

        report.log(LAYER, "get_battle_state", "PASS", "State has arena, players, projectiles, time_left")
    except Exception as e:
        report.log(LAYER, "get_battle_state", "FAIL", str(e), traceback.format_exc())


# ── Layer 2: GameSession with Mock Manager ──────────────────────────────────
def run_layer2():
    print("\n=== Layer 2: GameSession with Mock Manager (async) ===\n")
    LAYER = "Layer 2: Session Loop"

    try:
        from bidding_war.models import Player, Phase
        from bidding_war.session import GameSession
        report.log(LAYER, "Import session modules", "PASS", "GameSession imported")
    except Exception as e:
        report.log(LAYER, "Import session modules", "FAIL", str(e), traceback.format_exc())
        return

    def make_players():
        return [
            Player("p1", "Alice"),
            Player("p2", "Bob"),
            Player("p3", "Charlie"),
            Player("p4", "Diana"),
        ]

    # -- Test: card_reveal sends screens --
    async def test_card_reveal():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.start_round()

        original_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()
        try:
            await session.card_reveal_phase()
        finally:
            asyncio.sleep = original_sleep

        assert mock_mgr.send.call_count >= 5
        tv_calls = [c for c in mock_mgr.send.call_args_list if c[0][0] == "tv"]
        assert len(tv_calls) >= 1
        tv_msg = tv_calls[0][0][1]
        assert tv_msg["type"] == "phase"
        assert tv_msg["phase"] == "CARD_REVEAL"
        assert "weapon_name" in tv_msg

    try:
        asyncio.run(test_card_reveal())
        report.log(LAYER, "card_reveal_phase: sends screens", "PASS",
                   "TV gets CARD_REVEAL with weapon_name")
    except Exception as e:
        report.log(LAYER, "card_reveal_phase: sends screens", "FAIL", str(e), traceback.format_exc())

    # -- Test: handle_player_message all types --
    async def test_handle_messages():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.start_round()
        insider = session.game.select_insider()

        await session.handle_player_message(insider.id, {"type": "claim", "claim": "BOMB"})
        assert session.game.insider_claim == "BOMB"

        await session.handle_player_message("p1", {"type": "bid", "amount": 25})
        assert next(p for p in players if p.id == "p1").current_bid == 25

        await session.handle_player_message("p2", {"type": "select_vehicle", "vehicle": "buggy"})
        assert next(p for p in players if p.id == "p2").vehicle == "buggy"

    try:
        asyncio.run(test_handle_messages())
        report.log(LAYER, "handle_player_message: all types", "PASS",
                   "claim, bid, vehicle all routed correctly")
    except Exception as e:
        report.log(LAYER, "handle_player_message: all types", "FAIL", str(e), traceback.format_exc())

    # -- Test: full game loop --
    async def test_full_loop():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        from bidding_war.game import BiddingWarGame
        session.game = BiddingWarGame(players, num_rounds=2, num_duds=0)

        real_sleep = asyncio.sleep

        async def fast_sleep(duration):
            await real_sleep(0.005)

        asyncio.sleep = fast_sleep

        async def inject_inputs():
            await real_sleep(0.1)

            for round_num in range(1, 3):
                for _ in range(300):
                    if session.game.phase == Phase.INSIDER_CLAIM:
                        break
                    await real_sleep(0.01)

                insider = session.game.get_insider()
                if insider and session.game.insider_claim is None:
                    session.game.set_claim(insider.id, "REAL")

                for _ in range(300):
                    if session.game.phase == Phase.BIDDING:
                        break
                    await real_sleep(0.01)

                for p in session.game.players:
                    if p.current_bid is None:
                        session.game.place_bid(p.id, 10 if p.id == "p1" else 5)

            # Vehicle select
            for _ in range(300):
                if session.game.phase == Phase.VEHICLE_SELECT:
                    break
                await real_sleep(0.01)

            for p in session.game.players:
                session.game.set_vehicle(p.id, "tank")

            # Battle: end quickly
            for _ in range(300):
                if session.game.phase == Phase.BATTLE:
                    break
                await real_sleep(0.01)

            await real_sleep(0.2)

            for p in session.game.players[1:]:
                p.hp = 0
                p.alive = False

        try:
            inject_task = asyncio.create_task(inject_inputs())
            session_task = asyncio.create_task(session.start())
            await asyncio.wait_for(asyncio.gather(inject_task, session_task), timeout=20.0)
        finally:
            asyncio.sleep = real_sleep

        assert session.game.game_over is True
        assert session.game.winner is not None
        assert session.game.round == 2
        return session.game.winner

    try:
        winner = asyncio.run(test_full_loop())
        report.log(LAYER, "Full game loop: auction \u2192 vehicle \u2192 battle", "PASS",
                   f"Game completed, winner: {winner}")
    except asyncio.TimeoutError:
        report.log(LAYER, "Full game loop: auction \u2192 vehicle \u2192 battle", "FAIL", "Timed out (20s)")
    except Exception as e:
        report.log(LAYER, "Full game loop: auction \u2192 vehicle \u2192 battle", "FAIL", str(e), traceback.format_exc())


# ── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Bidding War \u2014 Integration Test")
    print("=" * 60)

    run_layer1()
    run_layer2()

    report.write(OUTPUT_PATH)
    print(f"\nDone. See {OUTPUT_PATH} for full report.")
