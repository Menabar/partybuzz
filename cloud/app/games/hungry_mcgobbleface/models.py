from enum import Enum, auto

TILE_EMPTY = 0
TILE_WALL = 1
TILE_DOT = 2
TILE_POWER = 3

DEFAULT_EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"]
DEFAULT_COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"]


class Phase(Enum):
    LOBBY = auto()
    ROLE_REVEAL = auto()
    PLAYING = auto()
    ROUND_END = auto()
    END = auto()


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": "🐱", "color": "#ffcc00"}
        self.role = None  # "pacman" or "ghost"
        self.x = 0
        self.y = 0
        self.direction = None  # "up", "down", "left", "right"
        self.alive = True
        self.score = 0
        self.powered = False
        self.powered_until = 0  # timestamp when power expires

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "avatar": self.avatar,
            "role": self.role,
            "x": self.x,
            "y": self.y,
            "alive": self.alive,
            "score": self.score,
            "powered": self.powered,
        }
