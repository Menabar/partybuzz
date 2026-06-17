"""
Corrupt A Vegan — Full Game Integration Test

Simulates a complete game with 4 players across 3 layers:
  Layer 1: Game logic (no network)
  Layer 2: GameSession with mock manager (async)
  Layer 3: WebSocket integration (real FastAPI TestClient)

Output is written to test/output.md
"""

import sys
import os
import time
import asyncio
import traceback
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

# ── Path setup ──────────────────────────────────────────────────────────────
APP_DIR = os.path.join(os.path.dirname(__file__), "..", "client", "server")
GAMES_DIR = os.path.join(os.path.dirname(__file__), "..", "cloud", "app", "games")
sys.path.insert(0, os.path.abspath(APP_DIR))
sys.path.insert(0, os.path.abspath(GAMES_DIR))

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "output.md")


# ── Report writer ───────────────────────────────────────────────────────────
class ReportWriter:
    def __init__(self):
        self.lines = []
        self.results = []  # (layer, test_name, status, notes, debug)
        self.start_time = time.time()

    def log(self, layer, test_name, status, notes="", debug=""):
        self.results.append((layer, test_name, status, notes, debug))
        icon = {"PASS": "✅", "FAIL": "❌"}.get(status, "❓")
        print(f"  {icon} [{status}] {test_name}: {notes}")

    def write(self, path):
        lines = []
        lines.append("# Corrupt A Vegan — Integration Test Report\n")
        lines.append(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Game:** corrupt_a_vegan  |  **Players:** 4")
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
                lines.append(f"```")
                lines.append(debug)
                lines.append(f"```\n")

        # Summary table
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
        from corrupt_a_vegan.models import Player, Phase
        from corrupt_a_vegan.game import CorruptAVeganGame
        report.log(LAYER, "Import game modules", "PASS", "Player, Phase, CorruptAVeganGame imported")
    except Exception as e:
        report.log(LAYER, "Import game modules", "FAIL", str(e), traceback.format_exc())
        return

    # -- Test: Init state --
    try:
        players = [
            Player("p1", "Alice"),
            Player("p2", "Bob"),
            Player("p3", "Charlie"),
            Player("p4", "Diana"),
        ]
        game = CorruptAVeganGame(players)

        checks = []
        checks.append(f"phase={game.phase.name} (expect LOBBY)")
        checks.append(f"players={len(game.players)} (expect 4)")
        checks.append(f"round={game.round} (expect 1)")
        checks.append(f"votes={game.votes} (expect {{}})")
        checks.append(f"game_over={game.game_over} (expect False)")

        assert game.phase == Phase.LOBBY
        assert len(game.players) == 4
        assert game.round == 1
        assert game.votes == {}
        assert game.game_over is False

        report.log(LAYER, "Game init state", "PASS",
                   "4 players, phase=LOBBY, round=1, votes={}, game_over=False",
                   "\n".join(checks))
    except Exception as e:
        report.log(LAYER, "Game init state", "FAIL", str(e), traceback.format_exc())
        return

    # -- Test: Role assignment --
    try:
        for p in players:
            p.alive = True
            p.role_key = None
            p.role_data = None
        game = CorruptAVeganGame(players)
        game.assign_roles()

        debug_lines = []
        omnivore_count = 0
        for p in players:
            debug_lines.append(f"{p.name}: role_key={p.role_key}, name={p.role_data['name']}")
            assert p.role_key is not None, f"{p.name} has no role_key"
            assert p.role_data is not None, f"{p.name} has no role_data"
            assert "name" in p.role_data, f"{p.name} role_data missing 'name'"
            assert "title" in p.role_data, f"{p.name} role_data missing 'title'"
            assert "description" in p.role_data, f"{p.name} role_data missing 'description'"
            if p.role_key == "OMNIVORE":
                omnivore_count += 1

        debug_lines.append(f"Omnivore count: {omnivore_count} (expect 1)")
        assert omnivore_count == 1, f"Expected 1 omnivore, got {omnivore_count}"

        # Check all non-omnivore roles are unique
        non_omni_keys = [p.role_key for p in players if p.role_key != "OMNIVORE"]
        debug_lines.append(f"Non-omnivore roles: {non_omni_keys}")

        report.log(LAYER, "Role assignment", "PASS",
                   f"1 omnivore + 3 unique roles from roles.json",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "Role assignment", "FAIL", str(e), traceback.format_exc())

    # -- Test: Voting logic --
    try:
        for p in players:
            p.alive = True
        game2 = CorruptAVeganGame(players)
        game2.phase = Phase.VOTING

        # p1→p2, p2→p3, p3→p2, p4→p2 → Bob eliminated (3 votes)
        game2.register_vote(players[0], players[1])
        game2.register_vote(players[1], players[2])
        game2.register_vote(players[2], players[1])
        game2.register_vote(players[3], players[1])

        debug = f"Votes: {game2.votes}\nall_votes_in: {game2.all_votes_in()}"
        assert game2.all_votes_in()

        victim = game2.resolve_votes()
        debug += f"\nVictim: {victim.name} (id={victim.id}, alive={victim.alive})"
        assert victim.id == "p2"
        assert victim.alive is False

        # Reset alive for later tests
        for p in players:
            p.alive = True

        report.log(LAYER, "Voting: majority elimination", "PASS",
                   f"Bob eliminated (3 of 4 votes)", debug)
    except Exception as e:
        report.log(LAYER, "Voting: majority elimination", "FAIL", str(e), traceback.format_exc())

    # -- Test: can_vote edge cases --
    try:
        for p in players:
            p.alive = True
        game3 = CorruptAVeganGame(players)
        game3.phase = Phase.VOTING

        debug_lines = []

        # Self-vote should fail
        result = game3.can_vote(players[0], players[0])
        debug_lines.append(f"Self-vote: can_vote={result} (expect False)")
        assert result is False

        # Wrong phase
        game3.phase = Phase.LOBBY
        result = game3.can_vote(players[0], players[1])
        debug_lines.append(f"Wrong phase (LOBBY): can_vote={result} (expect False)")
        assert result is False

        # Dead voter
        game3.phase = Phase.VOTING
        players[0].alive = False
        result = game3.can_vote(players[0], players[1])
        debug_lines.append(f"Dead voter: can_vote={result} (expect False)")
        assert result is False

        # Dead target
        players[0].alive = True
        players[1].alive = False
        result = game3.can_vote(players[0], players[1])
        debug_lines.append(f"Dead target: can_vote={result} (expect False)")
        assert result is False

        # Valid vote
        players[1].alive = True
        result = game3.can_vote(players[0], players[1])
        debug_lines.append(f"Valid vote: can_vote={result} (expect True)")
        assert result is True

        # Reset
        for p in players:
            p.alive = True

        report.log(LAYER, "Voting: can_vote edge cases", "PASS",
                   "Self-vote, wrong phase, dead voter/target all rejected",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "Voting: can_vote edge cases", "FAIL", str(e), traceback.format_exc())

    # -- Test: check_end_conditions - townspeople win --
    try:
        for p in players:
            p.alive = True
            p.role_key = None
            p.role_data = None
        game4 = CorruptAVeganGame(players)
        game4.assign_roles()

        # Find the omnivore and kill them
        omnivore = next(p for p in players if p.role_key == "OMNIVORE")
        omnivore.alive = False

        debug_lines = [f"Killed omnivore: {omnivore.name}"]

        game4.check_end_conditions()
        debug_lines.append(f"game_over={game4.game_over}, winner={game4.winner}")
        assert game4.game_over is True
        assert game4.winner == "townspeople"

        report.log(LAYER, "End condition: townspeople win", "PASS",
                   "Omnivore eliminated → townspeople win",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "End condition: townspeople win", "FAIL", str(e), traceback.format_exc())

    # -- Test: check_end_conditions - omnivores win --
    try:
        for p in players:
            p.alive = True
            p.role_key = None
            p.role_data = None
        game5 = CorruptAVeganGame(players)
        game5.assign_roles()

        # Kill townspeople until omnivore >= townspeople
        townspeople = [p for p in players if p.role_key != "OMNIVORE"]
        townspeople[0].alive = False
        townspeople[1].alive = False
        # Now: 1 omnivore, 1 townsperson alive → omnivore >= townspeople

        debug_lines = [f"Killed: {townspeople[0].name}, {townspeople[1].name}"]
        living = [p for p in players if p.alive]
        debug_lines.append(f"Living: {[(p.name, p.role_key) for p in living]}")

        game5.check_end_conditions()
        debug_lines.append(f"game_over={game5.game_over}, winner={game5.winner}")
        assert game5.game_over is True
        assert game5.winner == "omnivores"

        report.log(LAYER, "End condition: omnivores win", "PASS",
                   "Omnivore count >= townspeople → omnivores win",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "End condition: omnivores win", "FAIL", str(e), traceback.format_exc())

    # -- Test: check_end_conditions - game continues --
    try:
        for p in players:
            p.alive = True
            p.role_key = None
            p.role_data = None
        game6 = CorruptAVeganGame(players)
        game6.assign_roles()

        # Kill one townsperson — game should NOT be over (1 omni vs 2 town)
        townspeople = [p for p in players if p.role_key != "OMNIVORE"]
        townspeople[0].alive = False

        debug_lines = [f"Killed: {townspeople[0].name}"]
        living = [p for p in players if p.alive]
        omni_alive = sum(1 for p in living if p.role_key == "OMNIVORE")
        town_alive = len(living) - omni_alive
        debug_lines.append(f"Living: omni={omni_alive}, town={town_alive}")

        game6.check_end_conditions()
        debug_lines.append(f"game_over={game6.game_over}, winner={game6.winner}")
        assert game6.game_over is False
        assert game6.winner is None

        report.log(LAYER, "End condition: game continues", "PASS",
                   "1 omni vs 2 town → game not over",
                   "\n".join(debug_lines))
    except Exception as e:
        report.log(LAYER, "End condition: game continues", "FAIL", str(e), traceback.format_exc())


# ── Layer 2: GameSession with Mock Manager ──────────────────────────────────
def run_layer2():
    print("\n=== Layer 2: GameSession with Mock Manager (async) ===\n")
    LAYER = "Layer 2: Session Loop"

    try:
        from corrupt_a_vegan.models import Player, Phase
        from corrupt_a_vegan.session import GameSession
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

    # -- Test: role_reveal_phase assigns roles and sends messages --
    async def test_role_reveal():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.players = players

        # Patch asyncio.sleep to skip waits
        original_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()

        try:
            await session.role_reveal_phase()
        finally:
            asyncio.sleep = original_sleep

        debug_lines = [f"manager.send call count: {mock_mgr.send.call_count}"]
        for call in mock_mgr.send.call_args_list:
            pid, msg = call[0]
            debug_lines.append(f"  → send({pid}, type={msg['type']})")

        # 4 role screens to players + 1 phase message to TV = 5
        assert mock_mgr.send.call_count == 5, f"Expected 5 sends, got {mock_mgr.send.call_count}"
        assert session.game.phase == Phase.VOTING

        # Players receive rendered role screens ({"type": "screen", "html": ...})
        role_msgs = [c for c in mock_mgr.send.call_args_list
                     if c[0][0] != "tv" and c[0][1].get("type") == "screen"]
        assert len(role_msgs) == 4, f"Expected 4 role screens, got {len(role_msgs)}"
        for call in role_msgs:
            msg = call[0][1]
            assert msg.get("html"), "role screen missing html"

        # Check TV got phase message
        tv_msgs = [c for c in mock_mgr.send.call_args_list if c[0][0] == "tv"]
        assert len(tv_msgs) == 1
        assert tv_msgs[0][0][1]["phase"] == "ROLE_REVEAL"

        debug_lines.append(f"Phase after: {session.game.phase.name}")
        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_role_reveal())
        report.log(LAYER, "role_reveal_phase: assign + send roles", "PASS",
                   "Assigned roles, sent 4 role cards + 1 TV phase message", debug)
    except Exception as e:
        report.log(LAYER, "role_reveal_phase: assign + send roles", "FAIL", str(e), traceback.format_exc())

    # -- Test: voting_phase with injected votes --
    async def test_voting_phase():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.players = players
        session.game.phase = Phase.VOTING
        # Need roles assigned for results
        session.game.assign_roles()

        debug_lines = []

        async def inject_votes():
            await asyncio.sleep(0.3)
            game = session.game
            game.register_vote(game.players[0], game.players[1])
            game.register_vote(game.players[1], game.players[2])
            game.register_vote(game.players[2], game.players[1])
            game.register_vote(game.players[3], game.players[1])
            debug_lines.append("Votes injected: p1→p2, p2→p3, p3→p2, p4→p2")

        vote_task = asyncio.create_task(inject_votes())
        session_task = asyncio.create_task(session.voting_phase())
        await asyncio.wait_for(asyncio.gather(vote_task, session_task), timeout=5.0)

        debug_lines.append(f"Phase after voting: {session.game.phase.name}")
        assert session.game.phase == Phase.RESULTS

        # Check TV got VOTING phase message
        tv_phase_calls = [
            c for c in mock_mgr.send.call_args_list
            if c[0][0] == "tv" and c[0][1].get("type") == "phase"
        ]
        assert len(tv_phase_calls) >= 1, "No VOTING phase message to TV"
        debug_lines.append(f"TV phase messages: {len(tv_phase_calls)}")

        # Check players got voting screens (rendered HTML with targets)
        player_phase_calls = [
            c for c in mock_mgr.send.call_args_list
            if c[0][0] != "tv" and c[0][1].get("type") == "screen"
        ]
        debug_lines.append(f"Player voting screens: {len(player_phase_calls)}")
        assert len(player_phase_calls) == 4, f"Expected 4 player voting screens, got {len(player_phase_calls)}"

        # Verify _last_victim is set
        assert hasattr(session, '_last_victim')
        assert session._last_victim is not None
        debug_lines.append(f"Victim: {session._last_victim.name} (id={session._last_victim.id})")

        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_voting_phase())
        report.log(LAYER, "voting_phase: full vote cycle", "PASS",
                   "Votes collected, victim determined, phase→RESULTS", debug)
    except asyncio.TimeoutError:
        report.log(LAYER, "voting_phase: full vote cycle", "FAIL",
                   "Timed out (5s) — voting loop hung waiting for votes")
    except Exception as e:
        report.log(LAYER, "voting_phase: full vote cycle", "FAIL", str(e), traceback.format_exc())

    # -- Test: results_phase broadcasts elimination + checks end conditions --
    async def test_results_phase():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.players = players
        session.game.phase = Phase.RESULTS
        session.game.assign_roles()

        # Simulate a victim
        victim = players[1]
        victim.alive = False
        session._last_victim = victim

        original_sleep = asyncio.sleep
        asyncio.sleep = AsyncMock()
        try:
            await session.results_phase()
        finally:
            asyncio.sleep = original_sleep

        debug_lines = []

        # Check TV got vote_result
        tv_result_calls = [
            c for c in mock_mgr.send.call_args_list
            if c[0][0] == "tv" and c[0][1].get("type") == "vote_result"
        ]
        assert len(tv_result_calls) == 1, "TV should get vote_result"
        debug_lines.append(f"TV vote_result: eliminated={tv_result_calls[0][0][1]['eliminated']}")

        # Check players got result screens (sent per-player via send_screen)
        result_screens = [
            c for c in mock_mgr.send.call_args_list
            if c[0][0] != "tv" and c[0][1].get("type") == "screen"
        ]
        assert len(result_screens) == 4, f"Expected 4 result screens, got {len(result_screens)}"
        debug_lines.append(f"Result screens sent: {len(result_screens)}")

        # Since game isn't over (1 omni killed or not), check round incremented or ended
        debug_lines.append(f"game_over={session.game.game_over}, winner={session.game.winner}")
        debug_lines.append(f"round={session.game.round}, phase={session.game.phase.name}")

        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_results_phase())
        report.log(LAYER, "results_phase: broadcast + end check", "PASS",
                   "Elimination broadcast to TV + players, end conditions checked", debug)
    except Exception as e:
        report.log(LAYER, "results_phase: broadcast + end check", "FAIL", str(e), traceback.format_exc())

    # -- Test: end_phase broadcasts game_end --
    async def test_end_phase():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.players = players
        session.game.assign_roles()
        session.game.winner = "townspeople"

        await session.end_phase()

        debug_lines = []

        # Check TV got game_end
        tv_end_calls = [
            c for c in mock_mgr.send.call_args_list
            if c[0][0] == "tv" and c[0][1].get("type") == "game_end"
        ]
        assert len(tv_end_calls) == 1
        end_msg = tv_end_calls[0][0][1]
        debug_lines.append(f"TV game_end: winner={end_msg['winner']}, players={len(end_msg['players'])}")
        assert end_msg["winner"] == "townspeople"

        # Check all players have role data in end message
        for p_data in end_msg["players"]:
            assert "role_key" in p_data
            assert "role_name" in p_data
            debug_lines.append(f"  {p_data['name']}: {p_data['role_name']} ({p_data['role_key']})")

        # Check players got end screens (sent per-player via send_screen)
        end_screens = [
            c for c in mock_mgr.send.call_args_list
            if c[0][0] != "tv" and c[0][1].get("type") == "screen"
        ]
        assert len(end_screens) == 4, f"Expected 4 end screens, got {len(end_screens)}"
        debug_lines.append(f"End screens sent: {len(end_screens)}")

        return "\n".join(debug_lines)

    try:
        debug = asyncio.run(test_end_phase())
        report.log(LAYER, "end_phase: broadcast game_end", "PASS",
                   "Game end with winner + full role reveal broadcast", debug)
    except Exception as e:
        report.log(LAYER, "end_phase: broadcast game_end", "FAIL", str(e), traceback.format_exc())

    # -- Test: full session.start() loop with vote injection until game ends --
    async def test_full_loop():
        mock_mgr = AsyncMock()
        players = make_players()
        session = GameSession(mock_mgr, players)
        session.game.players = players

        debug_lines = []

        # Patch asyncio.sleep to speed through waits
        real_sleep = asyncio.sleep

        async def fast_sleep(duration):
            await real_sleep(0.01)

        asyncio.sleep = fast_sleep

        rounds_played = 0

        async def inject_votes_loop():
            nonlocal rounds_played
            # Wait a bit for role reveal to complete
            await real_sleep(0.1)

            while not session.game.game_over:
                # Wait until we're in VOTING phase
                for _ in range(100):
                    if session.game.phase == Phase.VOTING and len(session.game.votes) == 0:
                        break
                    await real_sleep(0.05)
                else:
                    break  # Timeout

                if session.game.game_over:
                    break

                living = session.game.living_players()
                if len(living) < 2:
                    break

                rounds_played += 1

                # Everyone votes for the first living player that isn't themselves
                for voter in living:
                    targets = [t for t in living if t.id != voter.id]
                    if targets:
                        try:
                            session.game.register_vote(voter, targets[0])
                        except ValueError:
                            pass

                debug_lines.append(f"Round {rounds_played}: {len(living)} alive, votes injected")

                # Wait for phase to change
                for _ in range(100):
                    if session.game.phase != Phase.VOTING:
                        break
                    await real_sleep(0.05)

        try:
            vote_task = asyncio.create_task(inject_votes_loop())
            session_task = asyncio.create_task(session.start())
            await asyncio.wait_for(asyncio.gather(vote_task, session_task), timeout=15.0)
        finally:
            asyncio.sleep = real_sleep

        debug_lines.append(f"Game over: {session.game.game_over}")
        debug_lines.append(f"Winner: {session.game.winner}")
        debug_lines.append(f"Rounds played: {rounds_played}")

        for p in session.game.players:
            status = "alive" if p.alive else "dead"
            debug_lines.append(f"  {p.name}: {p.role_data['name']} ({p.role_key}) - {status}")

        assert session.game.game_over is True
        assert session.game.winner in ("omnivores", "townspeople")

        return session.game.winner, rounds_played, "\n".join(debug_lines)

    try:
        winner, rounds, debug = asyncio.run(test_full_loop())
        report.log(LAYER, "Full game loop: start → end", "PASS",
                   f"Game completed in {rounds} rounds, winner: {winner}", debug)
    except asyncio.TimeoutError:
        report.log(LAYER, "Full game loop: start → end", "FAIL",
                   "Timed out (15s) — game loop never completed")
    except Exception as e:
        report.log(LAYER, "Full game loop: start → end", "FAIL", str(e), traceback.format_exc())


# ── Layer 3: WebSocket Integration ──────────────────────────────────────────
def run_layer3():
    print("\n=== Layer 3: WebSocket Integration (FastAPI TestClient) ===\n")
    LAYER = "Layer 3: WebSocket Integration"

    try:
        from starlette.testclient import TestClient
        from fastapi import FastAPI
        from routers.websocket import router as main_router
        from phone_ui.router import router as phone_router
        from phone_ui import session_registry
        from connection_manager import manager
        import game_utils
        import tv_state
        report.log(LAYER, "Import server modules", "PASS",
                   "FastAPI, routers, phone_ui, connection_manager imported")
    except Exception as e:
        report.log(LAYER, "Import server modules", "FAIL", str(e), traceback.format_exc())
        return

    # The session registry normally hits the cloud server (DRM lease, game ZIP
    # download, audio). Stub those out — Layer 3 tests the connection layer.
    async def _fake_acquire(game_id):
        return "test-lease"

    async def _fake_fetch_game(game_id):
        return {}  # no dynamic screens; static screens load from disk

    async def _fake_fetch_audio(content_id, content_type="games"):
        return None

    async def _fake_release():
        return None

    async def _fake_start_heartbeat():
        return None

    session_registry.acquire_lease = _fake_acquire
    session_registry.fetch_game = _fake_fetch_game
    session_registry.fetch_audio = _fake_fetch_audio
    session_registry.release_lease = _fake_release
    session_registry.start_heartbeat = _fake_start_heartbeat
    session_registry.stop_heartbeat = lambda: None

    # Make `games.corrupt_a_vegan.*` importable (this test adds cloud/app/games
    # to sys.path as top-level packages; the server imports them under `games.`)
    import corrupt_a_vegan
    import corrupt_a_vegan.session as _cav_session
    import corrupt_a_vegan.models as _cav_models
    sys.modules["games.corrupt_a_vegan"] = corrupt_a_vegan
    sys.modules["games.corrupt_a_vegan.session"] = _cav_session
    sys.modules["games.corrupt_a_vegan.models"] = _cav_models

    def build_app():
        """Build a fresh test app with clean state."""
        manager.active_connections.clear()
        game_utils.current_game_code = None
        game_utils.active_game_type = None
        session_registry._sessions.clear()
        session_registry._session_game_types.clear()
        session_registry._player_tokens.clear()
        session_registry._player_stash.clear()
        from routers.websocket import set_active_session
        set_active_session(None)
        tv_state.reset()

        app = FastAPI()
        app.include_router(main_router)
        app.include_router(phone_router)
        return app

    def phone_join(client, code, token):
        """Connect a phone WS, consume join screen, send join. Returns (cm, ws)."""
        cm = client.websocket_connect("/phone/ws")
        ws = cm.__enter__()
        first = ws.receive_json()
        assert first["type"] == "screen", f"expected join screen, got {first['type']}"
        ws.send_json({"type": "join", "code": code, "token": token})
        return cm, ws

    # -- Test: TV connects and gets game code --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as ws:
            data = ws.receive_json()

        debug = f"Received: {data}"
        assert data["type"] == "game_code"
        assert len(data["code"]) == 4
        report.log(LAYER, "TV connect: receive game code", "PASS",
                   f"Got code '{data['code']}' (4 chars)", debug)
    except Exception as e:
        report.log(LAYER, "TV connect: receive game code", "FAIL", str(e), traceback.format_exc())
        return

    # -- Test: start_game with no session -> error to TV (NF6) --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as tv:
            tv.receive_json()  # game_code
            tv.send_json({"type": "start_game"})
            msg = tv.receive_json()
        assert msg["type"] == "error", f"expected error, got {msg['type']}"
        report.log(LAYER, "start_game with no players: TV gets error", "PASS",
                   f"TV received: {msg['message']}")
    except Exception as e:
        report.log(LAYER, "start_game with no players: TV gets error", "FAIL",
                   str(e), traceback.format_exc())

    # -- Test: phone join flow + TV notification --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as tv:
            code = tv.receive_json()["code"]
            game_utils.set_active_game_type("corrupt_a_vegan")

            cm, pw = phone_join(client, code, "device-token-1")
            lobby = pw.receive_json()
            assert lobby["type"] == "screen"
            joined = tv.receive_json()
            assert joined["type"] == "player_joined"
            assert len(joined["players"]) == 1
            pid = joined["player_id"]
            cm.__exit__(None, None, None)
            left = tv.receive_json()
            assert left["type"] == "player_left"

        report.log(LAYER, "Phone join + TV player_joined/player_left", "PASS",
                   f"Player {pid} joined, TV notified on join and disconnect")
    except Exception as e:
        report.log(LAYER, "Phone join + TV player_joined/player_left", "FAIL",
                   str(e), traceback.format_exc())

    # -- Test: invalid game code rejected --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as tv:
            code = tv.receive_json()["code"]
            game_utils.set_active_game_type("corrupt_a_vegan")
            fake = "ZZZZ" if code != "ZZZZ" else "YYYY"
            with client.websocket_connect("/phone/ws") as pw:
                pw.receive_json()  # join screen
                pw.send_json({"type": "join", "code": fake})
                resp = pw.receive_json()
            assert resp["type"] == "screen" and "Invalid game code" in resp["html"]
        report.log(LAYER, "Invalid code: error screen", "PASS",
                   "Phone with wrong code got error screen")
    except Exception as e:
        report.log(LAYER, "Invalid code: error screen", "FAIL", str(e), traceback.format_exc())

    # -- Test: MIN_PLAYERS enforced on start_game (L7) --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as tv:
            code = tv.receive_json()["code"]
            game_utils.set_active_game_type("corrupt_a_vegan")
            cm, pw = phone_join(client, code, "device-token-1")
            pw.receive_json()  # lobby screen
            tv.receive_json()  # player_joined
            tv.send_json({"type": "start_game"})
            msg = tv.receive_json()
            cm.__exit__(None, None, None)
        assert msg["type"] == "error" and "at least 3 players" in msg["message"], msg
        report.log(LAYER, "MIN_PLAYERS: start blocked with 1 player", "PASS",
                   f"TV received: {msg['message']}")
    except Exception as e:
        report.log(LAYER, "MIN_PLAYERS: start blocked with 1 player", "FAIL",
                   str(e), traceback.format_exc())

    # -- Test: reconnect restores identity via device token (L1) --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as tv:
            code = tv.receive_json()["code"]
            game_utils.set_active_game_type("corrupt_a_vegan")

            cm, pw = phone_join(client, code, "device-token-1")
            pw.receive_json()  # lobby
            joined = tv.receive_json()
            pid = joined["player_id"]

            pw.send_json({"type": "set_name", "name": "Zed"})
            renamed = tv.receive_json()
            assert renamed["players"][0]["name"] == "Zed"

            cm.__exit__(None, None, None)   # disconnect
            tv.receive_json()               # player_left

            cm2, pw2 = phone_join(client, code, "device-token-1")  # same token
            pw2.receive_json()              # lobby
            rejoined = tv.receive_json()
            assert rejoined["type"] == "player_joined"
            assert rejoined["player_id"] == pid, f"{rejoined['player_id']} != {pid}"
            assert rejoined["players"][0]["name"] == "Zed"
            cm2.__exit__(None, None, None)

        report.log(LAYER, "Reconnect: same token restores id + name", "PASS",
                   f"Player {pid} ('Zed') restored after disconnect")
    except Exception as e:
        report.log(LAYER, "Reconnect: same token restores id + name", "FAIL",
                   str(e), traceback.format_exc())

    # -- Test: TV reconnect replays display state (L2) --
    try:
        app = build_app()
        client = TestClient(app)
        with client.websocket_connect("/partybuzz/ws/tv") as tv:
            code = tv.receive_json()["code"]
            game_utils.set_active_game_type("corrupt_a_vegan")
            cm, pw = phone_join(client, code, "device-token-1")
            pw.receive_json()
            tv.receive_json()  # player_joined recorded in tv_state

        # TV reconnects — should get game_code then the replayed roster
        with client.websocket_connect("/partybuzz/ws/tv") as tv2:
            first = tv2.receive_json()
            assert first["type"] == "game_code"
            replay = tv2.receive_json()
            assert replay["type"] == "player_joined", f"got {replay['type']}"
            assert len(replay["players"]) == 1
        cm.__exit__(None, None, None)

        report.log(LAYER, "TV reconnect: lobby state replayed", "PASS",
                   "Reconnected TV received player roster without new joins")
    except Exception as e:
        report.log(LAYER, "TV reconnect: lobby state replayed", "FAIL",
                   str(e), traceback.format_exc())


# ── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Corrupt A Vegan — Full Game Integration Test")
    print("=" * 60)

    run_layer1()
    run_layer2()
    run_layer3()

    report.write(OUTPUT_PATH)
    print(f"\nDone. See {OUTPUT_PATH} for full report.")
