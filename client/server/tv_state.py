"""Last-known TV display state, replayed when the TV reconnects.

ConnectionManager.send() records every message addressed to "tv" here —
including messages sent while the TV is disconnected, which is exactly what
needs replaying. tv_ws() replays on connect; clear_session() resets.
"""

_selected = None  # last game_selected
_players = None   # last player_joined / player_left (lobby roster)
_latest = None    # last phase / vote_result / game_state / round_end / game_end
_scene = None     # last scene_state

_LATEST_TYPES = {"phase", "vote_result", "game_state", "round_end", "game_end"}


def record(msg):
    global _selected, _players, _latest, _scene
    msg_type = msg.get("type")
    if msg_type == "game_selected":
        _selected = msg
    elif msg_type in ("player_joined", "player_left"):
        _players = msg
    elif msg_type in _LATEST_TYPES:
        _latest = msg
    elif msg_type == "scene_state":
        _scene = msg


def replay_messages():
    """Messages to replay to a freshly connected TV, in display order."""
    return [m for m in (_selected, _players, _latest, _scene) if m is not None]


def reset():
    global _selected, _players, _latest, _scene
    _selected = None
    _players = None
    _latest = None
    _scene = None
