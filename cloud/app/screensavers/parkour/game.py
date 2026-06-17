import random
from .models import Phase


class ParkourScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {
            "seed": self.seed,
            "scroll_speed": 5,
            "obstacle_interval": 2.5,
            "building_min_h": 200,
            "building_max_h": 450,
        }
