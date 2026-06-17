from enum import Enum, auto

DEFAULT_EMOJIS = ["🍽️"]
DEFAULT_COLORS = ["#e6a817"]


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": DEFAULT_EMOJIS[0], "color": DEFAULT_COLORS[0]}
        self.alive = True

    def to_dict(self):
        return {"id": self.id, "name": self.name, "avatar": self.avatar, "alive": self.alive}


class Phase(Enum):
    RUNNING = auto()
