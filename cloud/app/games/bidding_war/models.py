from enum import Enum, auto

DEFAULT_EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"]
DEFAULT_COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"]


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": DEFAULT_EMOJIS[0], "color": DEFAULT_COLORS[0]}
        self.alive = True
        # Auction phase
        self.coins = 100
        self.points = 0
        self.is_insider = False
        self.current_bid = None
        # Battle phase
        self.inventory = []
        self.vehicle = None
        self.hp = 100
        self.max_hp = 100
        self.x = 0
        self.y = 0
        self.facing = "right"
        self.direction = None
        self.speed_counter = 0
        self.shield_active = False
        self.stunned_until = 0
        self.weapons_used = 0

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "avatar": self.avatar,
            "alive": self.alive,
            "coins": self.coins,
            "points": self.points,
            "hp": self.hp,
            "max_hp": self.max_hp,
            "vehicle": self.vehicle,
            "inventory_size": len(self.inventory),
        }


class Phase(Enum):
    LOBBY = auto()
    CARD_REVEAL = auto()
    INSIDER_CLAIM = auto()
    BIDDING = auto()
    BID_REVEAL = auto()
    CARD_FLIP = auto()
    VEHICLE_SELECT = auto()
    BATTLE = auto()
    END = auto()
