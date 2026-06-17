"""
Screensaver Unit Tests

Tests every screensaver's server-side components:
  - Manifest validity
  - Game class instantiation and get_config()
  - Session class with mock manager
  - Phone waiting screen existence

Usage:
    cd cloud/app/screensavers
    python3 run_tests.py                  # test all
    python3 run_tests.py --scene fireplace  # test one
"""

import asyncio
import importlib
import json
import os
import sys
import time
from pathlib import Path
from types import ModuleType
from unittest.mock import AsyncMock

# --- Path setup ---
SCREENSAVERS_DIR = Path(__file__).parent.resolve()
CLOUD_APP_DIR = SCREENSAVERS_DIR.parent
sys.path.insert(0, str(CLOUD_APP_DIR))

# --- Mock phone_ui (lives on client server, not available here) ---
phone_ui = ModuleType("phone_ui")
phone_ui.screens = ModuleType("phone_ui.screens")
phone_ui.screens.send_screen = AsyncMock()
sys.modules["phone_ui"] = phone_ui
sys.modules["phone_ui.screens"] = phone_ui.screens

# --- Parse args ---
import argparse
parser = argparse.ArgumentParser(description="Test screensaver server-side components")
parser.add_argument("--scene", help="Test a single scene by ID (default: all)")
args = parser.parse_args()


# --- Report ---
class Report:
    def __init__(self):
        self.results = []  # (scene_id, test_name, status, notes)
        self.start_time = time.time()

    def log(self, scene_id, test_name, status, notes=""):
        self.results.append((scene_id, test_name, status, notes))
        icon = {"PASS": "\u2705", "FAIL": "\u274c", "SKIP": "\u23ed\ufe0f"}.get(status, "?")
        print(f"  {icon} {test_name}: {notes}" if notes else f"  {icon} {test_name}")

    def summary(self):
        elapsed = time.time() - self.start_time
        passed = sum(1 for _, _, s, _ in self.results if s == "PASS")
        failed = sum(1 for _, _, s, _ in self.results if s == "FAIL")
        skipped = sum(1 for _, _, s, _ in self.results if s == "SKIP")
        total = len(self.results)

        print(f"\n{'=' * 50}")
        print(f"  {passed} passed, {failed} failed, {skipped} skipped ({total} total) in {elapsed:.2f}s")
        print(f"{'=' * 50}")

        if failed:
            print("\nFailures:")
            for sid, name, status, notes in self.results:
                if status == "FAIL":
                    print(f"  [{sid}] {name}: {notes}")

        return failed == 0


report = Report()

REQUIRED_MANIFEST_FIELDS = {"id", "title", "description", "version", "playable", "free", "category"}


# --- Discover scenes ---
def discover_scenes():
    scenes = []
    for manifest_path in sorted(SCREENSAVERS_DIR.glob("*/manifest.json")):
        with open(manifest_path) as f:
            manifest = json.load(f)
        scenes.append(manifest["id"])
    return scenes


# --- Tests per scene ---
def test_manifest(scene_id):
    """Validate manifest.json has required fields and correct values."""
    manifest_path = SCREENSAVERS_DIR / scene_id / "manifest.json"

    if not manifest_path.exists():
        report.log(scene_id, "manifest.json exists", "FAIL", "File not found")
        return None

    with open(manifest_path) as f:
        manifest = json.load(f)

    # Required fields
    missing = REQUIRED_MANIFEST_FIELDS - set(manifest.keys())
    if missing:
        report.log(scene_id, "manifest required fields", "FAIL", f"Missing: {missing}")
        return manifest

    report.log(scene_id, "manifest required fields", "PASS")

    # ID matches directory name
    if manifest["id"] != scene_id:
        report.log(scene_id, "manifest id matches directory", "FAIL",
                   f"id={manifest['id']} but dir={scene_id}")
    else:
        report.log(scene_id, "manifest id matches directory", "PASS")

    # Category must be scene
    if manifest.get("category") != "scene":
        report.log(scene_id, "manifest category=scene", "FAIL", f"category={manifest.get('category')}")
    else:
        report.log(scene_id, "manifest category=scene", "PASS")

    return manifest


def test_game_class(scene_id):
    """Import game module, find *Scene class, test get_config()."""
    try:
        game_mod = importlib.import_module(f"screensavers.{scene_id}.game")
    except Exception as e:
        report.log(scene_id, "import game module", "FAIL", str(e))
        return None

    report.log(scene_id, "import game module", "PASS")

    # Find Scene class
    scene_cls = None
    for name in dir(game_mod):
        obj = getattr(game_mod, name)
        if isinstance(obj, type) and name.endswith("Scene"):
            scene_cls = obj
            break

    if not scene_cls:
        report.log(scene_id, "find *Scene class", "FAIL", "No class ending in 'Scene'")
        return None

    report.log(scene_id, "find *Scene class", "PASS", scene_cls.__name__)

    # Instantiate with empty players
    try:
        scene = scene_cls([])
    except Exception as e:
        report.log(scene_id, "instantiate with empty players", "FAIL", str(e))
        return None

    report.log(scene_id, "instantiate with empty players", "PASS")

    # Check expected attributes
    if not hasattr(scene, "game_over"):
        report.log(scene_id, "has game_over attribute", "FAIL")
    else:
        report.log(scene_id, "has game_over attribute", "PASS", f"game_over={scene.game_over}")

    # get_config returns a dict with seed
    try:
        config = scene.get_config()
    except Exception as e:
        report.log(scene_id, "get_config()", "FAIL", str(e))
        return None

    if not isinstance(config, dict):
        report.log(scene_id, "get_config() returns dict", "FAIL", f"Got {type(config).__name__}")
        return None

    if "seed" not in config:
        report.log(scene_id, "config contains seed", "FAIL", f"Keys: {list(config.keys())}")
    else:
        report.log(scene_id, "config contains seed", "PASS", f"config={json.dumps(config)}")

    return scene_cls


def test_session(scene_id, scene_cls):
    """Test GameSession with a mock manager."""
    try:
        session_mod = importlib.import_module(f"screensavers.{scene_id}.session")
    except Exception as e:
        report.log(scene_id, "import session module", "FAIL", str(e))
        return

    report.log(scene_id, "import session module", "PASS")

    if not hasattr(session_mod, "GameSession"):
        report.log(scene_id, "session has GameSession class", "FAIL")
        return

    report.log(scene_id, "session has GameSession class", "PASS")

    # Create session with mock manager
    mock_mgr = AsyncMock()
    try:
        session = session_mod.GameSession(mock_mgr, [])
    except Exception as e:
        report.log(scene_id, "create GameSession", "FAIL", str(e))
        return

    report.log(scene_id, "create GameSession", "PASS")

    # Verify session has required attributes
    if not hasattr(session, "started"):
        report.log(scene_id, "session has started attr", "FAIL")
    else:
        report.log(scene_id, "session has started attr", "PASS", f"started={session.started}")

    if not hasattr(session, "game"):
        report.log(scene_id, "session has game attr", "FAIL")
        return

    report.log(scene_id, "session has game attr", "PASS")

    # Start session briefly — it should send scene_state to TV then enter its loop.
    # We end it by setting game_over=True after the first send.
    async def run_session():
        async def stop_after_send(*a, **kw):
            # After the TV scene_state is sent, stop the loop
            if a and a[0] == "tv":
                msg = a[1] if len(a) > 1 else {}
                if msg.get("type") == "scene_state":
                    session.game.game_over = True

        mock_mgr.send.side_effect = stop_after_send
        await asyncio.wait_for(session.start(), timeout=5.0)

    try:
        asyncio.run(run_session())
    except asyncio.TimeoutError:
        report.log(scene_id, "session.start() sends scene_state", "FAIL", "Timed out (5s)")
        return
    except Exception as e:
        report.log(scene_id, "session.start() sends scene_state", "FAIL", str(e))
        return

    # Check that send was called with scene_state
    tv_calls = [
        c for c in mock_mgr.send.call_args_list
        if c[0][0] == "tv" and c[0][1].get("type") == "scene_state"
    ]
    if not tv_calls:
        report.log(scene_id, "session.start() sends scene_state", "FAIL", "No scene_state sent to TV")
        return

    msg = tv_calls[0][0][1]
    if msg.get("scene_id") != scene_id:
        report.log(scene_id, "scene_state has correct scene_id", "FAIL",
                   f"Expected {scene_id}, got {msg.get('scene_id')}")
    else:
        report.log(scene_id, "session.start() sends scene_state", "PASS",
                   f"scene_id={msg['scene_id']}, config keys={list(msg.get('config', {}).keys())}")

    # Verify handle_player_message exists
    if not hasattr(session, "handle_player_message"):
        report.log(scene_id, "has handle_player_message", "FAIL")
    else:
        report.log(scene_id, "has handle_player_message", "PASS")


def test_waiting_screen(scene_id):
    """Check that screens/waiting.html exists and is non-empty."""
    screen_path = SCREENSAVERS_DIR / scene_id / "screens" / "waiting.html"

    if not screen_path.exists():
        report.log(scene_id, "screens/waiting.html exists", "FAIL", "File not found")
        return

    content = screen_path.read_text()
    if len(content.strip()) == 0:
        report.log(scene_id, "screens/waiting.html non-empty", "FAIL", "File is empty")
        return

    report.log(scene_id, "screens/waiting.html exists", "PASS", f"{len(content)} bytes")


def test_models(scene_id):
    """Check models.py has Phase enum with RUNNING."""
    try:
        models_mod = importlib.import_module(f"screensavers.{scene_id}.models")
    except Exception as e:
        report.log(scene_id, "import models module", "FAIL", str(e))
        return

    if not hasattr(models_mod, "Phase"):
        report.log(scene_id, "models has Phase enum", "FAIL")
        return

    if not hasattr(models_mod.Phase, "RUNNING"):
        report.log(scene_id, "Phase has RUNNING", "FAIL")
        return

    report.log(scene_id, "models Phase.RUNNING", "PASS")


# --- Main ---
def run_tests_for_scene(scene_id):
    print(f"\n--- {scene_id} ---")
    manifest = test_manifest(scene_id)
    test_models(scene_id)
    scene_cls = test_game_class(scene_id)
    test_waiting_screen(scene_id)
    if scene_cls:
        test_session(scene_id, scene_cls)


if __name__ == "__main__":
    if args.scene:
        scenes = [args.scene]
    else:
        scenes = discover_scenes()

    print(f"Testing {len(scenes)} screensaver(s)\n{'=' * 50}")

    for scene_id in scenes:
        run_tests_for_scene(scene_id)

    success = report.summary()
    sys.exit(0 if success else 1)
