from enum import Enum, auto

DEFAULT_EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"]
DEFAULT_COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"]


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": DEFAULT_EMOJIS[0], "color": DEFAULT_COLORS[0]}
        self.alive = True
        self.position = 0           # Index in the circle (set by arrange_circle)
        self.holding_bomb = False
        self.score = 0              # Rounds survived

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "avatar": self.avatar,
            "alive": self.alive,
            "position": self.position,
            "holding_bomb": self.holding_bomb,
            "score": self.score,
        }


class Phase(Enum):
    LOBBY = auto()
    READY = auto()
    PLAYING = auto()
    ROUND_END = auto()
    END = auto()
