# Cache for remote registry
_remote_games = None


async def get_games_list():
    return await _get_remote_games()


async def get_game_info(game_id):
    for game in await _get_remote_games():
        if game["id"] == game_id:
            return {k: v for k, v in game.items() if k != "id"}
    return None


async def _get_remote_games():
    global _remote_games
    if _remote_games is not None:
        return _remote_games

    try:
        from game_downloader import fetch_games_list
        _remote_games = await fetch_games_list()
    except Exception as e:
        print(f"[registry] Failed to fetch remote games: {e}")
        return []  # Don't cache failure — allow retry on next access

    return _remote_games


def refresh_registry():
    """Force re-fetch from Remote-Server on next access."""
    global _remote_games
    _remote_games = None
