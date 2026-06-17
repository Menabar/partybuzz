import json
from pathlib import Path

GAMES_DIR = Path(__file__).parent / "games"
SCREENSAVERS_DIR = Path(__file__).parent / "screensavers"

_cache = None
_screensaver_cache = None


def _load_manifests():
    global _cache
    if _cache is not None:
        return _cache

    _cache = {}
    for manifest_path in GAMES_DIR.glob("*/manifest.json"):
        with open(manifest_path) as f:
            manifest = json.load(f)
        game_id = manifest["id"]
        _cache[game_id] = manifest

    return _cache


def get_games_list():
    manifests = _load_manifests()
    return list(manifests.values())


def get_game_info(game_id):
    if not game_id or not all(c.isalnum() or c == '_' for c in game_id):
        return None
    manifests = _load_manifests()
    return manifests.get(game_id)


def _load_screensaver_manifests():
    global _screensaver_cache
    if _screensaver_cache is not None:
        return _screensaver_cache

    _screensaver_cache = {}
    if SCREENSAVERS_DIR.is_dir():
        for manifest_path in SCREENSAVERS_DIR.glob("*/manifest.json"):
            with open(manifest_path) as f:
                manifest = json.load(f)
            sid = manifest["id"]
            _screensaver_cache[sid] = manifest

    return _screensaver_cache


def get_screensavers_list():
    manifests = _load_screensaver_manifests()
    return list(manifests.values())


def get_screensaver_info(screensaver_id):
    if not screensaver_id or not all(c.isalnum() or c == '_' for c in screensaver_id):
        return None
    manifests = _load_screensaver_manifests()
    return manifests.get(screensaver_id)
