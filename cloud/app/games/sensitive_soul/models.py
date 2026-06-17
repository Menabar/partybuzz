from enum import Enum, auto

DEFAULT_EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"]
DEFAULT_COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"]

# Tile types
TILE_EMPTY = 0
TILE_WALL = 1
TILE_HAZARD = 2
TILE_FINISH = 3


class Role(Enum):
    PUSH_LEFT = "push_left"
    PUSH_RIGHT = "push_right"
    BRAKE = "brake"
    DASH = "dash"
    SHIELD = "shield"


ROLE_LABELS = {
    Role.PUSH_LEFT: "Push Left",
    Role.PUSH_RIGHT: "Push Right",
    Role.BRAKE: "Brake",
    Role.DASH: "Dash",
    Role.SHIELD: "Shield",
}


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": DEFAULT_EMOJIS[0], "color": DEFAULT_COLORS[0]}
        self.alive = True
        self.role = None  # Role enum value, set in roles mode

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "avatar": self.avatar,
            "alive": self.alive,
            "role": self.role.value if self.role else None,
        }


class Phase(Enum):
    LOBBY = auto()
    READY = auto()
    PLAYING = auto()
    END = auto()


class Ghost:
    def __init__(self, x, y, max_hp=10):
        self.x = float(x)      # Floating-point for smooth wobble
        self.y = int(y)         # Integer row in the course
        self.hp = max_hp
        self.max_hp = max_hp

    def to_dict(self):
        return {
            "x": round(self.x, 2),
            "y": self.y,
            "hp": self.hp,
            "max_hp": self.max_hp,
        }
