"""
Hot Potato — Integration Test

Tests game logic and session flow across 2 layers:
  Layer 1: Game logic (no network)
  Layer 2: GameSession with mock manager (async)

Output is written to test/hot_potato_output.md
"""

import sys
import os
import time
import asyncio
import traceback
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

# ── Path setup ──────────────────────────────────────────────────────────────
CLOUD_DIR = os.path.join(os.path.dirname(__file__), "..", "cloud")
APP_DIR = os.path.join(os.path.dirname(__file__), "..", "client", "server")
sys.path.insert(0, os.path.abspath(CLOUD_DIR))
sys.path.insert(0, os.path.abspath(APP_DIR))

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "hot_potato_output.md")


# ── Report writer ───────────────────────────────────────────────────────────
class ReportWriter:
    def __init__(self):
        self.results = []
        self.start_time = time.time()

    def log(self, layer, test_name, status, notes="", debug=""):
        self.results.append((layer, test_name, status, notes, debug))
        icon = {"PASS": "✅", "FAIL": "❌"}.get(status, "❓")
        print(f"  {icon} [{status}] {test_name}: {notes}")

    def write(self, path):
        lines = []
        lines.append("# Hot Potato — Integration Test Report\n")
        lines.append(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Game:** hot_potato  |  **Players:** 4")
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
        from app.games.hot_potato.models import Player, Phase
        from app.games.hot_potato.game import HotPotatoGame
        report.log(LAYER, "Import game modules", "PASS", "Player, Phase, HotPotatoGame imported")
    except Exception as e:
        report.log(LAYER, "Import game modules", "FAIL", str(e), traceback.format_exc())
        return

    def make_players():
        return [
            Player("p1", "Alice"),
            Player("p2", "Bob"),
            Player("p3", "Charlie"),
            Player("p4", "Diana"),
        ]

    # -- Test: Init state --
    try:
        players = make_players()
        game = HotPotatoGame(players)

        checks = []
        checks.append(f"phase={game.phase.name} (expect LOBBY)")
        checks.append(f"players={len(game.players)} (expect 4)")
        checks.append(f"round={game.round} (expect 0)")
        checks.append(f"game_over={game.game_over} (expect False)")
        checks.append(f"bomb_holder_id={game.bomb_holder_id} (expect None)")
        checks.append(f"directions={game.directions} (expect ['left', 'right'])")

        assert game.phase == Phase.LOBBY
        assert len(game.players) == 4
        assert game.round == 0
        assert game.game_over is False
        assert game.bomb_holder_id is None
        assert game.directions == ["left", "right"]
        assert game.on_elimination == "close_gap"
        assert game.neighbor_map == {}

        report.log(LAYER, "Game init state", "PASS",
                   "4 players, phase=LOBBY, default 2 directions, close_gap mode",
                   "\n".join(checks))
    except Exception as e:
        report.log(LAYER, "Game init state", "FAIL", str(e), traceback.format_exc())
        return

    # -- Test: arrange_circle assigns unique positions --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()

        positions = [p.position for p in players]
        debug = f"Positions: {positions}"
        assert len(set(positions)) == 4, f"Positions not unique: {positions}"
        assert set(positions) == {0, 1, 2, 3}, f"Expected positions 0-3, got {positions}"

        report.log(LAYER, "arrange_circle: unique positions", "PASS",
                   "All 4 players got unique positions 0-3", debug)
    except Exception as e:
        report.log(LAYER, "arrange_circle: unique positions", "FAIL", str(e), traceback.format_exc())

    # -- Test: assign_neighbors gives each player a neighbor per direction --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()
        game.assign_neighbors()

        debug_lines = []
        for p in players:
            for d in game.directions:
                n = game.get_neighbor(p, d)
                assert n is not None, f"{p.name} has no {d} neighbor"
                assert n.id != p.id, f"{p.name}'s {d} neighbor is themselves"
                debug_lines.append(f"{p.name} {d}: {n.name}")

        report.log(LAYER, "assign_neighbors: all players get neighbors", "PASS",
                   "Each player has a neighbor per direction, no self-neighbors",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "assign_neighbors: all players get neighbors", "FAIL", str(e), traceback.format_exc())

    # -- Test: assign_neighbors with 4 directions --
    try:
        players = make_players()
        game = HotPotatoGame(players, directions=["left", "right", "forward", "back"])
        game.arrange_circle()
        game.assign_neighbors()

        debug_lines = []
        for p in players:
            neighbors_str = []
            for d in game.directions:
                n = game.get_neighbor(p, d)
                assert n is not None, f"{p.name} has no {d} neighbor"
                assert n.id != p.id, f"{p.name}'s {d} neighbor is themselves"
                neighbors_str.append(f"{d}={n.name}")
            debug_lines.append(f"{p.name}: {', '.join(neighbors_str)}")

        assert len(game.directions) == 4
        report.log(LAYER, "assign_neighbors: 4 directions", "PASS",
                   "All 4 directions assigned for all players",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "assign_neighbors: 4 directions", "FAIL", str(e), traceback.format_exc())

    # -- Test: assign_neighbors skips dead players --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()

        # Kill p2
        players[1].alive = False
        game.assign_neighbors()

        debug_lines = [f"Killed: {players[1].name}"]
        living = game.living_players()
        for p in living:
            for d in game.directions:
                n = game.get_neighbor(p, d)
                assert n is not None, f"{p.name} has no {d} neighbor"
                assert n.id != "p2", f"{p.name}'s {d} neighbor is dead player Bob"
                debug_lines.append(f"{p.name} {d}: {n.name}")

        # Dead player should not be in neighbor map
        assert "p2" not in game.neighbor_map

        report.log(LAYER, "assign_neighbors: skips dead players", "PASS",
                   "Dead player excluded from all neighbor assignments",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "assign_neighbors: skips dead players", "FAIL", str(e), traceback.format_exc())

    # -- Test: start_round picks bomb holder, assigns neighbors, sets timer --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()
        game.start_round()

        debug_lines = []
        debug_lines.append(f"round={game.round} (expect 1)")
        debug_lines.append(f"bomb_holder_id={game.bomb_holder_id}")

        assert game.round == 1
        assert game.bomb_holder_id is not None
        assert len(game.neighbor_map) == 4  # All players have neighbors

        holder = next(p for p in players if p.id == game.bomb_holder_id)
        assert holder.holding_bomb is True
        non_holders = [p for p in players if p.id != game.bomb_holder_id]
        for p in non_holders:
            assert p.holding_bomb is False

        debug_lines.append(f"Bomb holder: {holder.name}")
        debug_lines.append(f"Neighbor map size: {len(game.neighbor_map)}")
        debug_lines.append(f"round_end_time set: {game.round_end_time > 0}")
        assert game.round_end_time > 0

        report.log(LAYER, "start_round: bomb holder + neighbors + timer", "PASS",
                   f"Round 1 started, {holder.name} has bomb, neighbors assigned",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "start_round: bomb holder + neighbors + timer", "FAIL", str(e), traceback.format_exc())

    # -- Test: attempt_pass transfers bomb --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()
        game.start_round()

        # Force bomb to p1
        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        game.bomb_holder_id = "p1"
        game.last_pass_time = 0  # Reset cooldown

        right_neighbor = game.get_neighbor(players[0], "right")
        debug_lines = [f"Bomb starts with: {players[0].name}", f"Right neighbor: {right_neighbor.name}"]

        success, event = game.attempt_pass(players[0], "right")
        debug_lines.append(f"Pass right: success={success}")
        assert success is True
        assert event is not None
        assert event["to_id"] == right_neighbor.id
        assert players[0].holding_bomb is False
        assert right_neighbor.holding_bomb is True
        assert game.bomb_holder_id == right_neighbor.id
        debug_lines.append(f"Bomb now with: {right_neighbor.name}")

        report.log(LAYER, "attempt_pass: transfers bomb", "PASS",
                   f"Bomb passed from Alice to {right_neighbor.name} (right)",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "attempt_pass: transfers bomb", "FAIL", str(e), traceback.format_exc())

    # -- Test: attempt_pass respects cooldown --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()
        game.start_round()

        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        game.bomb_holder_id = "p1"
        game.last_pass_time = time.time()  # Just passed

        success, event = game.attempt_pass(players[0], "right")
        debug = f"Pass during cooldown: success={success} (expect False)"
        assert success is False
        assert event is None

        report.log(LAYER, "attempt_pass: respects cooldown", "PASS",
                   "Pass rejected during cooldown", debug)
    except Exception as e:
        report.log(LAYER, "attempt_pass: respects cooldown", "FAIL", str(e), traceback.format_exc())

    # -- Test: attempt_pass rejects non-holder --
    try:
        players = make_players()
        game = HotPotatoGame(players)
        game.arrange_circle()
        game.start_round()

        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        game.bomb_holder_id = "p1"

        # p2 doesn't have the bomb
        success, event = game.attempt_pass(players[1], "right")
        debug = f"Non-holder pass: success={success} (expect False)"
        assert success is False

        report.log(LAYER, "attempt_pass: rejects non-holder", "PASS",
                   "Non-bomb-holder cannot pass", debug)
    except Exception as e:
        report.log(LAYER, "attempt_pass: rejects non-holder", "FAIL", str(e), traceback.format_exc())

    # -- Test: attempt_pass rejects unconfigured direction --
    try:
        players = make_players()
        game = HotPotatoGame(players)  # default: left, right
        game.arrange_circle()
        game.start_round()

        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        game.bomb_holder_id = "p1"
        game.last_pass_time = 0

        success, event = game.attempt_pass(players[0], "forward")
        debug = f"Pass 'forward' with only left/right configured: success={success} (expect False)"
        assert success is False
        assert event is None

        report.log(LAYER, "attempt_pass: rejects unconfigured direction", "PASS",
                   "'forward' rejected when only left/right configured", debug)
    except Exception as e:
        report.log(LAYER, "attempt_pass: rejects unconfigured direction", "FAIL", str(e), traceback.format_exc())

    # -- Test: attempt_pass works for all 4 configured directions --
    try:
        players = make_players()
        game = HotPotatoGame(players, directions=["left", "right", "forward", "back"])
        game.arrange_circle()
        game.start_round()

        debug_lines = []
        for d in game.directions:
            # Reset bomb to p1 each time
            for p in players:
                p.holding_bomb = False
            players[0].holding_bomb = True
            game.bomb_holder_id = "p1"
            game.last_pass_time = 0

            neighbor = game.get_neighbor(players[0], d)
            success, event = game.attempt_pass(players[0], d)
            debug_lines.append(f"Pass {d} -> {neighbor.name}: success={success}")
            assert success is True, f"Pass {d} failed"
            assert event["to_id"] == neighbor.id

        report.log(LAYER, "attempt_pass: works for all 4 directions", "PASS",
                   "left, right, forward, back all work",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "attempt_pass: works for all 4 directions", "FAIL", str(e), traceback.format_exc())

    # -- Test: close_gap rewires neighbors on elimination --
    try:
        players = make_players()
        game = HotPotatoGame(players, on_elimination="close_gap")
        game.arrange_circle()
        game.assign_neighbors()

        debug_lines = []

        # Record who points to p2 and who p2 points to, per direction
        for d in game.directions:
            p2_neighbor = game.get_neighbor(players[1], d)
            pointer_to_p2 = None
            for p in players:
                if p.id == "p2":
                    continue
                n = game.get_neighbor(p, d)
                if n and n.id == "p2":
                    pointer_to_p2 = p
                    break

            debug_lines.append(f"Before: {d}: ...{pointer_to_p2.name if pointer_to_p2 else '?'} -> Bob -> {p2_neighbor.name}")

        # Eliminate p2
        players[1].alive = False
        game.close_gap(players[1])

        debug_lines.append("--- After eliminating Bob ---")

        # Verify p2 is removed from neighbor map
        assert "p2" not in game.neighbor_map

        # Verify no living player points to p2
        for p in game.living_players():
            for d in game.directions:
                n = game.get_neighbor(p, d)
                assert n is None or n.id != "p2", f"{p.name}'s {d} neighbor is still dead Bob"
                if n:
                    debug_lines.append(f"After: {p.name} {d}: {n.name}")

        report.log(LAYER, "close_gap: rewires neighbors on elimination", "PASS",
                   "Eliminated player removed, neighbors rewired",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "close_gap: rewires neighbors on elimination", "FAIL", str(e), traceback.format_exc())

    # -- Test: tick eliminates holder and calls close_gap --
    try:
        players = make_players()
        game = HotPotatoGame(players, on_elimination="close_gap")
        game.arrange_circle()
        game.phase = Phase.PLAYING
        game.start_round()

        # Force bomb to p2 and expire the timer
        for p in players:
            p.holding_bomb = False
        players[1].holding_bomb = True
        game.bomb_holder_id = "p2"
        game.round_end_time = time.time() - 1  # Already expired

        events = game.tick()

        debug_lines = []
        debug_lines.append(f"Events: {events}")
        debug_lines.append(f"Bob alive: {players[1].alive} (expect False)")
        debug_lines.append(f"Phase: {game.phase.name} (expect ROUND_END)")
        debug_lines.append(f"Bob in neighbor_map: {'p2' in game.neighbor_map} (expect False)")

        assert len(events) == 1
        assert events[0]["event"] == "bomb_exploded"
        assert events[0]["victim_id"] == "p2"
        assert players[1].alive is False
        assert game.phase == Phase.ROUND_END
        assert game.last_eliminated == players[1]
        assert "p2" not in game.neighbor_map

        # Check survival points
        living_scores = [(p.name, p.score) for p in game.living_players()]
        debug_lines.append(f"Living scores: {living_scores}")
        for p in game.living_players():
            assert p.score == 1

        report.log(LAYER, "tick: eliminates holder + close_gap", "PASS",
                   "Bob eliminated, neighbors rewired, surviving players get 1 point",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "tick: eliminates holder + close_gap", "FAIL", str(e), traceback.format_exc())

    # -- Test: regenerate mode reassigns neighbors each round --
    try:
        players = make_players()
        game = HotPotatoGame(players, on_elimination="regenerate")
        game.arrange_circle()
        game.start_round()  # Round 1

        round1_map = {}
        for pid, neighbors in game.neighbor_map.items():
            round1_map[pid] = {d: n.id for d, n in neighbors.items()}

        # Eliminate p2 manually
        players[1].alive = False

        game.phase = Phase.READY
        game.start_round()  # Round 2 — should regenerate

        debug_lines = []
        debug_lines.append(f"Round 2 neighbor_map size: {len(game.neighbor_map)} (expect 3)")
        assert len(game.neighbor_map) == 3
        assert "p2" not in game.neighbor_map

        for p in game.living_players():
            for d in game.directions:
                n = game.get_neighbor(p, d)
                assert n is not None
                assert n.id != "p2"
                debug_lines.append(f"{p.name} {d}: {n.name}")

        report.log(LAYER, "regenerate mode: reassigns neighbors each round", "PASS",
                   "Round 2 regenerated neighbors without dead player",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "regenerate mode: reassigns neighbors each round", "FAIL", str(e), traceback.format_exc())

    # -- Test: check_end_conditions detects winner --
    try:
        players = make_players()
        game = HotPotatoGame(players)

        # Kill all but one
        players[0].alive = False
        players[1].alive = False
        players[2].alive = False

        game.check_end_conditions()

        debug = f"game_over={game.game_over}, winner={game.winner} (expect Diana)"
        assert game.game_over is True
        assert game.winner == "Diana"

        report.log(LAYER, "check_end_conditions: last player wins", "PASS",
                   "Diana is last alive → winner", debug)
    except Exception as e:
        report.log(LAYER, "check_end_conditions: last player wins", "FAIL", str(e), traceback.format_exc())

    # -- Test: check_end_conditions - game continues with 2+ alive --
    try:
        players = make_players()
        game = HotPotatoGame(players)

        players[0].alive = False  # Only 1 dead

        game.check_end_conditions()

        debug = f"game_over={game.game_over} (expect False), 3 alive"
        assert game.game_over is False
        assert game.winner is None

        report.log(LAYER, "check_end_conditions: game continues", "PASS",
                   "3 players alive → game not over", debug)
    except Exception as e:
        report.log(LAYER, "check_end_conditions: game continues", "FAIL", str(e), traceback.format_exc())

    # -- Test: configurable round duration --
    try:
        players = make_players()
        game = HotPotatoGame(players, round_duration=5.0, pass_cooldown=0.1)

        assert game.round_duration == 5.0
        assert game.pass_cooldown == 0.1

        game.arrange_circle()
        game.start_round()

        # Check timer uses custom duration
        expected_end = time.time() + 5.0
        debug = f"round_end_time ~= now+5: diff={abs(game.round_end_time - expected_end):.2f}s"
        assert abs(game.round_end_time - expected_end) < 0.5

        report.log(LAYER, "Configurable round_duration + pass_cooldown", "PASS",
                   "Custom duration=5.0 and cooldown=0.1 applied", debug)
    except Exception as e:
        report.log(LAYER, "Configurable round_duration + pass_cooldown", "FAIL", str(e), traceback.format_exc())

    # -- Test: get_state includes directions --
    try:
        players = make_players()
        game = HotPotatoGame(players, directions=["left", "right", "forward", "back"])
        game.arrange_circle()
        game.start_round()

        state = game.get_state()
        debug_lines = [f"directions in state: {state.get('directions')}"]
        assert state["directions"] == ["left", "right", "forward", "back"]
        assert "bomb_holder_id" in state
        assert "players" in state

        report.log(LAYER, "get_state: includes directions", "PASS",
                   "State includes configured directions list",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "get_state: includes directions", "FAIL", str(e), traceback.format_exc())

    # -- Test: custom direction names --
    try:
        players = make_players()
        game = HotPotatoGame(players, directions=["north", "south", "east"])
        game.arrange_circle()
        game.start_round()

        debug_lines = []
        for p in game.living_players():
            for d in game.directions:
                n = game.get_neighbor(p, d)
                assert n is not None
                debug_lines.append(f"{p.name} {d}: {n.name}")

        # Ensure only configured directions work
        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        game.bomb_holder_id = "p1"
        game.last_pass_time = 0

        success, _ = game.attempt_pass(players[0], "north")
        assert success is True
        debug_lines.append("Pass 'north': success")

        # Reset
        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        game.bomb_holder_id = "p1"
        game.last_pass_time = 0

        success, _ = game.attempt_pass(players[0], "west")
        assert success is False
        debug_lines.append("Pass 'west' (unconfigured): rejected")

        report.log(LAYER, "Custom direction names", "PASS",
                   "Custom names work, unconfigured rejected",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "Custom direction names", "FAIL", str(e), traceback.format_exc())


# ── Layer 2: GameSession with Mock Manager ──────────────────────────────────
def run_layer2():
    print("\n=== Layer 2: GameSession with Mock Manager (async) ===\n")
    LAYER = "Layer 2: Session Loop"

    try:
        from app.games.hot_potato.models import Player, Phase
        from app.games.hot_potato.session import GameSession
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

    # -- Test: ready_phase sends screens + TV message --
    async def test_ready_phase():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.arrange_circle()

        original_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()
        try:
            await session.ready_phase()
        finally:
            asyncio.sleep = original_sleep

        debug_lines = [f"manager.send call count: {mock_mgr.send.call_count}"]

        # Should send to each living player + TV
        tv_msgs = [c for c in mock_mgr.send.call_args_list if c[0][0] == "tv"]
        assert len(tv_msgs) >= 1, "No TV message sent"
        tv_phase = tv_msgs[0][0][1]
        debug_lines.append(f"TV phase: {tv_phase.get('phase')} (expect READY)")
        assert tv_phase["phase"] == "READY"
        assert tv_phase["round"] == session.game.round
        assert "bomb_holder_id" in tv_phase

        debug_lines.append(f"Phase after: {session.game.phase.name} (expect PLAYING)")
        assert session.game.phase == Phase.PLAYING

        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_ready_phase())
        report.log(LAYER, "ready_phase: sends screens + TV", "PASS",
                   "Ready screen sent to players, READY phase to TV", debug)
    except Exception as e:
        report.log(LAYER, "ready_phase: sends screens + TV", "FAIL", str(e), traceback.format_exc())

    # -- Test: handle_player_message processes shake --
    async def test_handle_shake():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.arrange_circle()
        session.game.start_round()

        # Force bomb to p1
        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        session.game.bomb_holder_id = "p1"
        session.game.last_pass_time = 0

        # Determine who's to the right of p1
        right_neighbor = session.game.get_neighbor(players[0], "right")

        debug_lines = [f"Bomb with: Alice, right neighbor: {right_neighbor.name}"]

        await session.handle_player_message("p1", {"type": "shake", "dir": "right"})

        debug_lines.append(f"Bomb now with: {session.game.bomb_holder_id}")
        assert session.game.bomb_holder_id == right_neighbor.id
        assert players[0].holding_bomb is False
        assert right_neighbor.holding_bomb is True

        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_handle_shake())
        report.log(LAYER, "handle_player_message: shake passes bomb", "PASS",
                   "Shake message correctly passes bomb to neighbor", debug)
    except Exception as e:
        report.log(LAYER, "handle_player_message: shake passes bomb", "FAIL", str(e), traceback.format_exc())

    # -- Test: handle_player_message rejects non-holder shake --
    async def test_handle_shake_non_holder():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.arrange_circle()
        session.game.start_round()

        # Force bomb to p1
        for p in players:
            p.holding_bomb = False
        players[0].holding_bomb = True
        session.game.bomb_holder_id = "p1"

        # p2 tries to shake (doesn't have bomb)
        await session.handle_player_message("p2", {"type": "shake", "dir": "right"})

        debug = f"Bomb still with: {session.game.bomb_holder_id} (expect p1)"
        assert session.game.bomb_holder_id == "p1"

        return debug

    try:
        debug = asyncio.run(test_handle_shake_non_holder())
        report.log(LAYER, "handle_player_message: rejects non-holder", "PASS",
                   "Non-holder shake ignored, bomb unchanged", debug)
    except Exception as e:
        report.log(LAYER, "handle_player_message: rejects non-holder", "FAIL", str(e), traceback.format_exc())

    # -- Test: full game loop with time manipulation --
    async def test_full_loop():
        mock_mgr = AsyncMock()
        players = make_players()
        # Use very short round for fast test
        session = GameSession(mock_mgr, players)
        session.game.round_duration = 0.2

        debug_lines = []
        real_sleep = asyncio.sleep

        async def fast_sleep(duration):
            await real_sleep(0.01)

        asyncio.sleep = fast_sleep

        try:
            await asyncio.wait_for(session.start(), timeout=10.0)
        finally:
            asyncio.sleep = real_sleep

        debug_lines.append(f"Game over: {session.game.game_over}")
        debug_lines.append(f"Winner: {session.game.winner}")
        debug_lines.append(f"Rounds played: {session.game.round}")

        for p in session.game.players:
            status = "alive" if p.alive else "dead"
            debug_lines.append(f"  {p.name}: {status}, score={p.score}")

        assert session.game.game_over is True
        assert session.game.winner is not None

        # Exactly 1 player should be alive
        living = [p for p in session.game.players if p.alive]
        assert len(living) == 1, f"Expected 1 alive, got {len(living)}"
        assert living[0].name == session.game.winner

        return session.game.winner, session.game.round, "\n".join(debug_lines)

    try:
        winner, rounds, debug = asyncio.run(test_full_loop())
        report.log(LAYER, "Full game loop: start → end", "PASS",
                   f"Game completed in {rounds} rounds, winner: {winner}", debug)
    except asyncio.TimeoutError:
        report.log(LAYER, "Full game loop: start → end", "FAIL",
                   "Timed out (10s) — game loop never completed")
    except Exception as e:
        report.log(LAYER, "Full game loop: start → end", "FAIL", str(e), traceback.format_exc())


# ── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Hot Potato — Integration Test")
    print("=" * 60)

    run_layer1()
    run_layer2()

    report.write(OUTPUT_PATH)
    print(f"\nDone. See {OUTPUT_PATH} for full report.")
