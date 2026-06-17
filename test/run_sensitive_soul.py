"""
Sensitive Soul — Integration Test

Tests level loading, procedural generation, game logic, and session flow:
  Layer 1: Level loader + game logic (no network)
  Layer 2: GameSession with mock manager (async)

Output is written to test/sensitive_soul_output.md
"""

import sys
import os
import time
import asyncio
import traceback
from unittest.mock import AsyncMock
from pathlib import Path

# ── Path setup ──────────────────────────────────────────────────────────────
CLOUD_DIR = os.path.join(os.path.dirname(__file__), "..", "cloud")
APP_DIR = os.path.join(os.path.dirname(__file__), "..", "client", "server")
sys.path.insert(0, os.path.abspath(CLOUD_DIR))
sys.path.insert(0, os.path.abspath(APP_DIR))

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "sensitive_soul_output.md")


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
        lines.append("# Sensitive Soul — Integration Test Report\n")
        lines.append(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Game:** sensitive_soul")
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


# ── Layer 1: Level Loader + Game Logic ─────────────────────────────────────
def run_layer1():
    print("\n=== Layer 1: Level Loader + Game Logic ===\n")
    LAYER = "Layer 1: Game Logic"

    try:
        from app.games.sensitive_soul.models import Player, Phase, TILE_EMPTY, TILE_WALL, TILE_HAZARD, TILE_FINISH
        from app.games.sensitive_soul.level_loader import load_level, list_levels, generate_level, parse_level
        from app.games.sensitive_soul.game import SensitiveSoulGame
        report.log(LAYER, "Import modules", "PASS", "All modules imported successfully")
    except Exception as e:
        report.log(LAYER, "Import modules", "FAIL", str(e), traceback.format_exc())
        return

    def make_players():
        return [Player("p1", "Alice"), Player("p2", "Bob")]

    # -- Test: load preset level by ID --
    try:
        level = load_level("classic")
        debug_lines = [
            f"id={level['id']}",
            f"name={level['name']}",
            f"width={level['width']}",
            f"grid rows={len(level['grid'])}",
        ]
        assert level["id"] == "classic"
        assert level["width"] == 11
        assert len(level["grid"]) > 50

        report.log(LAYER, "load_level: classic", "PASS",
                   f"Loaded classic: {len(level['grid'])} rows",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "load_level: classic", "FAIL", str(e), traceback.format_exc())

    # -- Test: load_level raises on unknown ID --
    try:
        try:
            load_level("nonexistent_level_xyz")
            assert False, "Should have raised FileNotFoundError"
        except FileNotFoundError:
            pass
        report.log(LAYER, "load_level: unknown ID raises error", "PASS",
                   "FileNotFoundError raised for nonexistent level")
    except Exception as e:
        report.log(LAYER, "load_level: unknown ID raises error", "FAIL", str(e), traceback.format_exc())

    # -- Test: list_levels returns all presets --
    try:
        levels = list_levels()
        ids = [l["id"] for l in levels]
        debug = f"Available levels: {ids}"
        assert "classic" in ids
        assert "easy" in ids
        assert "gauntlet" in ids
        assert len(levels) >= 3
        for l in levels:
            assert "name" in l
            assert "difficulty" in l

        report.log(LAYER, "list_levels: returns all presets", "PASS",
                   f"Found {len(levels)} levels: {ids}", debug)
    except Exception as e:
        report.log(LAYER, "list_levels: returns all presets", "FAIL", str(e), traceback.format_exc())

    # -- Test: parse_level validates and returns physics --
    try:
        level = load_level("gauntlet")
        grid, width, physics = parse_level(level)
        debug_lines = [
            f"width={width}",
            f"grid height={len(grid)}",
            f"ghost_max_hp={physics['ghost_max_hp']}",
            f"scroll_interval={physics['scroll_interval']}",
        ]
        assert width == 11
        assert len(grid) > 20
        assert physics["ghost_max_hp"] == 8  # Gauntlet override
        assert physics["scroll_interval"] == 4  # Gauntlet override
        assert physics["nudge_strength"] == 0.35  # Default (not overridden)

        report.log(LAYER, "parse_level: gauntlet with physics overrides", "PASS",
                   "Physics overrides applied, defaults preserved",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "parse_level: gauntlet with physics overrides", "FAIL", str(e), traceback.format_exc())

    # -- Test: parse_level rejects invalid grid --
    try:
        try:
            parse_level({"grid": [[0, 0], [0]], "width": 2})
            assert False, "Should have raised ValueError"
        except ValueError as e:
            debug = f"Error: {e}"
        report.log(LAYER, "parse_level: rejects invalid grid", "PASS",
                   "ValueError raised for mismatched row width", debug)
    except Exception as e:
        report.log(LAYER, "parse_level: rejects invalid grid", "FAIL", str(e), traceback.format_exc())

    # -- Test: generate_level at each difficulty --
    for diff in ["easy", "medium", "hard", "extreme"]:
        try:
            level = generate_level(diff, width=11, length=40, seed=42)
            grid, width, physics = parse_level(level)
            debug_lines = [
                f"difficulty={diff}",
                f"grid={len(grid)} rows x {width} cols",
                f"id={level['id']}",
                f"physics hp={physics['ghost_max_hp']}, scroll={physics['scroll_interval']}",
            ]

            # Validate structure
            assert width == 11
            assert len(grid) == 40
            # First row should be finish
            assert all(t == TILE_FINISH for t in grid[0]), f"First row not all finish: {grid[0]}"
            # Last row should be all walls (floor)
            assert all(t == TILE_WALL for t in grid[-1]), f"Last row not all walls: {grid[-1]}"
            # Side walls
            for row in grid[1:-1]:
                assert row[0] == TILE_WALL, f"Missing left wall"
                assert row[-1] == TILE_WALL, f"Missing right wall"

            report.log(LAYER, f"generate_level: {diff}", "PASS",
                       f"Generated {len(grid)}x{width} course",
                       "\n".join(debug_lines))
        except Exception as e:
            report.log(LAYER, f"generate_level: {diff}", "FAIL", str(e), traceback.format_exc())

    # -- Test: procedural level with seed is reproducible --
    try:
        l1 = generate_level("medium", seed=123)
        l2 = generate_level("medium", seed=123)
        assert l1["grid"] == l2["grid"]
        l3 = generate_level("medium", seed=456)
        assert l1["grid"] != l3["grid"]

        report.log(LAYER, "generate_level: seed reproducibility", "PASS",
                   "Same seed = same grid, different seed = different grid")
    except Exception as e:
        report.log(LAYER, "generate_level: seed reproducibility", "FAIL", str(e), traceback.format_exc())

    # -- Test: game init with default level (classic) --
    try:
        players = make_players()
        game = SensitiveSoulGame(players)
        debug_lines = [
            f"level_id={game.level_id}",
            f"grid size={game.height}x{game.width}",
            f"ghost pos=({game.ghost.x:.1f}, {game.ghost.y})",
            f"ghost hp={game.ghost.hp}/{game.ghost.max_hp}",
        ]
        assert game.level_id == "classic"
        assert game.width == 11
        assert game.height > 50
        assert game.ghost.hp == 10  # Classic default

        report.log(LAYER, "Game init: default level (classic)", "PASS",
                   "Classic level loaded with default physics",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "Game init: default level (classic)", "FAIL", str(e), traceback.format_exc())

    # -- Test: game init with custom level + physics overrides --
    try:
        players = make_players()
        level = load_level("gauntlet")
        game = SensitiveSoulGame(players, level=level)
        debug_lines = [
            f"level_id={game.level_id}",
            f"ghost hp={game.ghost.hp}/{game.ghost.max_hp} (expect 8)",
            f"scroll_interval={game.scroll_interval} (expect 4)",
            f"wall_damage={game.wall_damage} (expect 2)",
        ]
        assert game.level_id == "gauntlet"
        assert game.ghost_max_hp == 8
        assert game.ghost.hp == 8
        assert game.scroll_interval == 4
        assert game.wall_damage == 2

        report.log(LAYER, "Game init: gauntlet with physics overrides", "PASS",
                   "Gauntlet physics applied correctly",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "Game init: gauntlet with physics overrides", "FAIL", str(e), traceback.format_exc())

    # -- Test: ghost starts at correct position for different grid heights --
    try:
        players = make_players()
        short_level = generate_level("easy", length=25, seed=99)
        game = SensitiveSoulGame(players, level=short_level)
        expected_y = len(short_level["grid"]) - 1 - 4  # GHOST_START_OFFSET = 4
        debug = f"Grid height={game.height}, ghost.y={game.ghost.y}, expected={expected_y}"
        assert game.ghost.y == expected_y

        report.log(LAYER, "Ghost start position: varies with grid height", "PASS",
                   f"Ghost at y={game.ghost.y} for {game.height}-row grid", debug)
    except Exception as e:
        report.log(LAYER, "Ghost start position: varies with grid height", "FAIL", str(e), traceback.format_exc())

    # -- Test: get_tile returns correct tiles --
    try:
        players = make_players()
        game = SensitiveSoulGame(players)
        # First row of classic is all finish tiles
        tile = game.get_tile(5, 0)
        assert tile == TILE_FINISH, f"Row 0, col 5 should be FINISH, got {tile}"
        # Last row is all walls
        tile = game.get_tile(5, game.height - 1)
        assert tile == TILE_WALL, f"Last row, col 5 should be WALL, got {tile}"
        # Out of bounds = wall
        tile = game.get_tile(-1, 0)
        assert tile == TILE_WALL
        tile = game.get_tile(5, -1)
        assert tile == TILE_WALL

        report.log(LAYER, "get_tile: correct tile lookups", "PASS",
                   "Finish, wall, and OOB tiles all correct")
    except Exception as e:
        report.log(LAYER, "get_tile: correct tile lookups", "FAIL", str(e), traceback.format_exc())

    # -- Test: tick + collision with loaded grid --
    try:
        players = make_players()
        # Use a tiny custom level with a wall right next to start
        tiny_level = {
            "id": "test_tiny",
            "name": "Test Tiny",
            "width": 5,
            "grid": [
                [3, 3, 3, 3, 3],  # 0: finish
                [0, 0, 0, 0, 0],  # 1
                [0, 0, 0, 0, 0],  # 2
                [1, 0, 0, 0, 1],  # 3
                [1, 0, 0, 0, 1],  # 4
                [1, 1, 0, 1, 1],  # 5: walls on sides + center gap
                [1, 0, 0, 0, 1],  # 6
                [1, 0, 0, 0, 1],  # 7
                [1, 0, 0, 0, 1],  # 8
                [1, 0, 0, 0, 1],  # 9
                [1, 1, 1, 1, 1],  # 10: floor
            ],
            "physics": {"ghost_max_hp": 5, "scroll_interval": 2},
        }
        game = SensitiveSoulGame(players, level=tiny_level)
        debug_lines = [
            f"Ghost start: ({game.ghost.x:.1f}, {game.ghost.y})",
            f"HP: {game.ghost.hp}",
            f"scroll_interval: {game.scroll_interval}",
        ]
        assert game.ghost.hp == 5
        assert game.scroll_interval == 2

        # Tick several times to trigger auto-scroll
        for _ in range(10):
            events = game.tick()
            for e in events:
                debug_lines.append(f"Event: {e}")

        debug_lines.append(f"After 10 ticks: ghost.y={game.ghost.y}, hp={game.ghost.hp}")

        report.log(LAYER, "tick: collision with custom level grid", "PASS",
                   f"Ticked 10 times, ghost at y={game.ghost.y}, hp={game.ghost.hp}",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "tick: collision with custom level grid", "FAIL", str(e), traceback.format_exc())

    # -- Test: get_state includes level info --
    try:
        players = make_players()
        game = SensitiveSoulGame(players)
        state = game.get_state()
        debug = f"level_id={state.get('level_id')}, level_name={state.get('level_name')}"
        assert state["level_id"] == "classic"
        assert state["level_name"] == "Classic Course"
        assert "ghost" in state
        assert "viewport" in state
        assert "progress" in state

        report.log(LAYER, "get_state: includes level info", "PASS",
                   "State includes level_id and level_name", debug)
    except Exception as e:
        report.log(LAYER, "get_state: includes level info", "FAIL", str(e), traceback.format_exc())

    # -- Test: procedural level has navigable center --
    try:
        level = generate_level("extreme", width=11, length=60, seed=777)
        grid = level["grid"]
        center = 11 // 2
        blocked = 0
        for row_idx in range(3, len(grid) - 6):
            if grid[row_idx][center] != TILE_EMPTY:
                blocked += 1
        debug = f"Center column blocked tiles: {blocked}/{len(grid) - 9}"
        assert blocked == 0, f"Center column has {blocked} blocked tiles"

        report.log(LAYER, "generate_level: center column navigable", "PASS",
                   "Center column is clear in generated level", debug)
    except Exception as e:
        report.log(LAYER, "generate_level: center column navigable", "FAIL", str(e), traceback.format_exc())


# ── Layer 1b: Roles + Abilities ─────────────────────────────────────────────
def run_layer1b():
    print("\n=== Layer 1b: Roles + Abilities ===\n")
    LAYER = "Layer 1b: Roles"

    from app.games.sensitive_soul.models import Player, Phase, Role, ROLE_LABELS
    from app.games.sensitive_soul.game import SensitiveSoulGame
    from app.games.sensitive_soul.level_loader import load_level

    def make_players(n=4):
        names = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank"]
        return [Player(f"p{i+1}", names[i]) for i in range(n)]

    # -- Test: Role enum has all 5 values --
    try:
        roles = [Role.PUSH_LEFT, Role.PUSH_RIGHT, Role.BRAKE, Role.DASH, Role.SHIELD]
        debug = f"Roles: {[r.value for r in roles]}"
        assert len(roles) == 5
        for r in roles:
            assert r.value in ("push_left", "push_right", "brake", "dash", "shield")
            assert r in ROLE_LABELS

        report.log(LAYER, "Role enum: all 5 values", "PASS",
                   "PUSH_LEFT, PUSH_RIGHT, BRAKE, DASH, SHIELD", debug)
    except Exception as e:
        report.log(LAYER, "Role enum: all 5 values", "FAIL", str(e), traceback.format_exc())

    # -- Test: assign_roles distributes roles to all players --
    try:
        players = make_players(4)
        game = SensitiveSoulGame(players, mode="roles")
        game.assign_roles()

        debug_lines = []
        for p in players:
            assert p.role is not None, f"{p.name} has no role"
            debug_lines.append(f"{p.name}: {p.role.value}")

        # Should have at least push_left and push_right
        role_values = [p.role for p in players]
        assert Role.PUSH_LEFT in role_values
        assert Role.PUSH_RIGHT in role_values

        report.log(LAYER, "assign_roles: distributes to all players", "PASS",
                   "All 4 players got roles, includes left + right",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "assign_roles: distributes to all players", "FAIL", str(e), traceback.format_exc())

    # -- Test: assign_roles with 2 players --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        game.assign_roles()

        roles = {p.role for p in players}
        debug = f"Roles: {[p.role.value for p in players]}"
        assert Role.PUSH_LEFT in roles
        assert Role.PUSH_RIGHT in roles

        report.log(LAYER, "assign_roles: 2 players get left + right", "PASS",
                   "2 players → push_left + push_right", debug)
    except Exception as e:
        report.log(LAYER, "assign_roles: 2 players get left + right", "FAIL", str(e), traceback.format_exc())

    # -- Test: classic mode: any player can nudge any direction --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="classic")

        result1 = game.add_nudge("left", player_id="p1")
        result2 = game.add_nudge("right", player_id="p1")
        result3 = game.add_nudge("left", player_id="p2")

        debug = f"All nudges accepted: {result1}, {result2}, {result3}"
        assert result1 is True
        assert result2 is True
        assert result3 is True
        assert len(game.pending_nudges) == 3

        report.log(LAYER, "Classic mode: any player, any direction", "PASS",
                   "All nudges accepted in classic mode", debug)
    except Exception as e:
        report.log(LAYER, "Classic mode: any player, any direction", "FAIL", str(e), traceback.format_exc())

    # -- Test: roles mode: nudge rejected if wrong role --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.PUSH_LEFT
        players[1].role = Role.PUSH_RIGHT

        # p1 (PUSH_LEFT) tries right → rejected
        result = game.add_nudge("right", player_id="p1")
        assert result is False, "PUSH_LEFT should not nudge right"

        # p1 (PUSH_LEFT) tries left → accepted
        result = game.add_nudge("left", player_id="p1")
        assert result is True, "PUSH_LEFT should nudge left"

        # p2 (PUSH_RIGHT) tries left → rejected
        result = game.add_nudge("left", player_id="p2")
        assert result is False, "PUSH_RIGHT should not nudge left"

        # p2 (PUSH_RIGHT) tries right → accepted
        result = game.add_nudge("right", player_id="p2")
        assert result is True, "PUSH_RIGHT should nudge right"

        debug = f"Pending nudges: {len(game.pending_nudges)} (expect 2)"
        assert len(game.pending_nudges) == 2

        report.log(LAYER, "Roles mode: enforces role-based nudge", "PASS",
                   "Wrong-role nudges rejected, correct ones accepted", debug)
    except Exception as e:
        report.log(LAYER, "Roles mode: enforces role-based nudge", "FAIL", str(e), traceback.format_exc())

    # -- Test: activate_brake pauses auto-scroll --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.BRAKE
        players[1].role = Role.PUSH_LEFT

        result = game.activate_brake("p1")
        assert result is True
        assert game.brake_active > 0

        # Tick should NOT auto-scroll while braking
        start_y = game.ghost.y
        for _ in range(game.scroll_interval + 5):
            game.tick()

        debug = f"Ghost y before={start_y}, after={game.ghost.y}, brake_active was set"
        assert game.ghost.y == start_y, "Ghost should not scroll during brake"

        report.log(LAYER, "activate_brake: pauses auto-scroll", "PASS",
                   "Ghost didn't scroll while brake was active", debug)
    except Exception as e:
        report.log(LAYER, "activate_brake: pauses auto-scroll", "FAIL", str(e), traceback.format_exc())

    # -- Test: activate_brake respects cooldown --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.BRAKE

        # First brake succeeds
        assert game.activate_brake("p1") is True

        # Second brake fails (already active)
        assert game.activate_brake("p1") is False

        # Run through brake duration
        for _ in range(25):
            game.tick()

        # Should be on cooldown now
        assert game.brake_cooldown_remaining > 0
        assert game.activate_brake("p1") is False

        debug = f"Cooldown remaining: {game.brake_cooldown_remaining}"
        report.log(LAYER, "activate_brake: respects cooldown", "PASS",
                   "Second brake rejected during active/cooldown", debug)
    except Exception as e:
        report.log(LAYER, "activate_brake: respects cooldown", "FAIL", str(e), traceback.format_exc())

    # -- Test: activate_dash moves ghost forward --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.DASH
        game.dash_charges["p1"] = 3

        start_y = game.ghost.y
        result = game.activate_dash("p1")
        assert result is True
        assert game.ghost.y == start_y - 3
        assert game.dash_charges["p1"] == 2

        debug = f"Ghost moved from y={start_y} to y={game.ghost.y}, charges=2"
        report.log(LAYER, "activate_dash: moves ghost forward 3 rows", "PASS",
                   "Ghost jumped 3 rows, charge consumed", debug)
    except Exception as e:
        report.log(LAYER, "activate_dash: moves ghost forward 3 rows", "FAIL", str(e), traceback.format_exc())

    # -- Test: activate_dash limited charges --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.DASH
        game.dash_charges["p1"] = 1

        assert game.activate_dash("p1") is True
        assert game.dash_charges["p1"] == 0
        assert game.activate_dash("p1") is False  # No charges left

        debug = "1 charge used, second dash rejected"
        report.log(LAYER, "activate_dash: limited charges", "PASS",
                   "Dash rejected when no charges remain", debug)
    except Exception as e:
        report.log(LAYER, "activate_dash: limited charges", "FAIL", str(e), traceback.format_exc())

    # -- Test: activate_shield absorbs next hit --
    try:
        players = make_players(2)
        tiny_level = {
            "id": "test_shield",
            "name": "Test Shield",
            "width": 5,
            "grid": [
                [3, 3, 3, 3, 3],
                [0, 0, 0, 0, 0],
                [1, 1, 1, 1, 1],  # Wall row — ghost will hit this
                [1, 0, 0, 0, 1],
                [1, 0, 0, 0, 1],
                [1, 0, 0, 0, 1],
                [1, 0, 0, 0, 1],
                [1, 1, 1, 1, 1],
            ],
            "physics": {"ghost_max_hp": 10, "scroll_interval": 1},
        }
        game = SensitiveSoulGame(players, level=tiny_level, mode="roles")
        players[0].role = Role.SHIELD
        game.shield_charges["p1"] = 2

        result = game.activate_shield("p1")
        assert result is True
        assert game.shield_active > 0
        assert game.shield_charges["p1"] == 1

        # Tick until ghost hits the wall row
        hp_before = game.ghost.hp
        for _ in range(20):
            events = game.tick()
            for e in events:
                if e["event"] == "shield_absorbed":
                    break

        debug = f"HP before={hp_before}, after={game.ghost.hp}"
        # Shield should have absorbed the hit — HP unchanged
        assert game.ghost.hp == hp_before, f"HP should be unchanged, got {game.ghost.hp}"

        report.log(LAYER, "activate_shield: absorbs next hit", "PASS",
                   "Shield absorbed wall hit, HP unchanged", debug)
    except Exception as e:
        report.log(LAYER, "activate_shield: absorbs next hit", "FAIL", str(e), traceback.format_exc())

    # -- Test: activate_shield limited charges --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.SHIELD
        game.shield_charges["p1"] = 1

        assert game.activate_shield("p1") is True
        assert game.shield_charges["p1"] == 0
        # Expire the shield
        game.shield_active = 0
        assert game.activate_shield("p1") is False  # No charges

        debug = "1 charge used, second shield rejected"
        report.log(LAYER, "activate_shield: limited charges", "PASS",
                   "Shield rejected when no charges remain", debug)
    except Exception as e:
        report.log(LAYER, "activate_shield: limited charges", "FAIL", str(e), traceback.format_exc())

    # -- Test: wrong role can't use abilities --
    try:
        players = make_players(2)
        game = SensitiveSoulGame(players, mode="roles")
        players[0].role = Role.PUSH_LEFT
        players[1].role = Role.PUSH_RIGHT

        assert game.activate_brake("p1") is False
        assert game.activate_dash("p1") is False
        assert game.activate_shield("p1") is False

        report.log(LAYER, "Wrong role: abilities rejected", "PASS",
                   "PUSH_LEFT player can't use brake/dash/shield")
    except Exception as e:
        report.log(LAYER, "Wrong role: abilities rejected", "FAIL", str(e), traceback.format_exc())

    # -- Test: Player.to_dict includes role --
    try:
        p = Player("p1", "Alice")
        assert p.to_dict()["role"] is None

        p.role = Role.BRAKE
        assert p.to_dict()["role"] == "brake"

        report.log(LAYER, "Player.to_dict: includes role", "PASS",
                   "None when unset, value string when set")
    except Exception as e:
        report.log(LAYER, "Player.to_dict: includes role", "FAIL", str(e), traceback.format_exc())

    # -- Test: get_state includes mode + ability info in roles mode --
    try:
        players = make_players(4)
        game = SensitiveSoulGame(players, mode="roles")
        game.assign_roles()
        state = game.get_state()

        assert state["mode"] == "roles"
        assert "brake_active" in state
        assert "shield_active" in state
        assert "dash_charges" in state

        debug = f"mode={state['mode']}, has ability keys"
        report.log(LAYER, "get_state: includes mode + abilities", "PASS",
                   "State includes mode and ability status", debug)
    except Exception as e:
        report.log(LAYER, "get_state: includes mode + abilities", "FAIL", str(e), traceback.format_exc())


# ── Layer 2: GameSession with Mock Manager ──────────────────────────────────
def run_layer2():
    print("\n=== Layer 2: GameSession with Mock Manager (async) ===\n")
    LAYER = "Layer 2: Session Loop"

    try:
        from app.games.sensitive_soul.models import Player, Phase
        from app.games.sensitive_soul.session import GameSession
        from app.games.sensitive_soul.level_loader import generate_level
        report.log(LAYER, "Import session modules", "PASS", "GameSession imported")
    except Exception as e:
        report.log(LAYER, "Import session modules", "FAIL", str(e), traceback.format_exc())
        return

    def make_players():
        return [Player("p1", "Alice"), Player("p2", "Bob")]

    # -- Test: session creates game with specified level --
    async def test_session_level():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players, level_id="gauntlet")
        debug = f"level_id={session.game.level_id}, hp={session.game.ghost.hp}"
        assert session.game.level_id == "gauntlet"
        assert session.game.ghost_max_hp == 8
        return debug

    try:
        debug = asyncio.run(test_session_level())
        report.log(LAYER, "Session: creates game with specified level", "PASS",
                   "Gauntlet level loaded via session constructor", debug)
    except Exception as e:
        report.log(LAYER, "Session: creates game with specified level", "FAIL", str(e), traceback.format_exc())

    # -- Test: session defaults to classic --
    async def test_session_default():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        debug = f"level_id={session.game.level_id}"
        assert session.game.level_id == "classic"
        return debug

    try:
        debug = asyncio.run(test_session_default())
        report.log(LAYER, "Session: defaults to classic level", "PASS",
                   "No level_id → classic loaded", debug)
    except Exception as e:
        report.log(LAYER, "Session: defaults to classic level", "FAIL", str(e), traceback.format_exc())

    # -- Test: full game loop with short procedural level --
    async def test_full_loop():
        mock_mgr = AsyncMock()
        players = make_players()

        # Create a very short level that the ghost will quickly reach the end of
        tiny_level = {
            "id": "test_short",
            "name": "Test Short",
            "width": 5,
            "grid": [
                [3, 3, 3, 3, 3],  # 0: finish
                [0, 0, 0, 0, 0],  # 1
                [0, 0, 0, 0, 0],  # 2
                [1, 0, 0, 0, 1],  # 3
                [1, 0, 0, 0, 1],  # 4
                [1, 0, 0, 0, 1],  # 5
                [1, 0, 0, 0, 1],  # 6
                [1, 0, 0, 0, 1],  # 7
                [1, 0, 0, 0, 1],  # 8
                [1, 0, 0, 0, 1],  # 9
                [1, 1, 1, 1, 1],  # 10: floor
            ],
            "physics": {"scroll_interval": 1, "ghost_max_hp": 50},
        }

        from app.games.sensitive_soul.game import SensitiveSoulGame
        session = GameSession(mock_mgr, players)
        session.game = SensitiveSoulGame(players, level=tiny_level)

        debug_lines = []
        real_sleep = asyncio.sleep

        async def fast_sleep(duration):
            await real_sleep(0.001)

        asyncio.sleep = fast_sleep

        try:
            await asyncio.wait_for(session.start(), timeout=10.0)
        finally:
            asyncio.sleep = real_sleep

        debug_lines.append(f"Game over: {session.game.game_over}")
        debug_lines.append(f"Winner: {session.game.winner}")
        debug_lines.append(f"Progress: {session.game.get_state()['progress']}%")
        debug_lines.append(f"Ghost pos: ({session.game.ghost.x:.1f}, {session.game.ghost.y})")

        assert session.game.game_over is True
        assert session.game.winner == "players"

        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_full_loop())
        report.log(LAYER, "Full game loop: short level → win", "PASS",
                   "Game completed with win on short level", debug)
    except asyncio.TimeoutError:
        report.log(LAYER, "Full game loop: short level → win", "FAIL",
                   "Timed out (10s) — game loop never completed")
    except Exception as e:
        report.log(LAYER, "Full game loop: short level → win", "FAIL", str(e), traceback.format_exc())


# ── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Sensitive Soul — Integration Test")
    print("=" * 60)

    run_layer1()
    run_layer1b()
    run_layer2()

    report.write(OUTPUT_PATH)
    print(f"\nDone. See {OUTPUT_PATH} for full report.")
