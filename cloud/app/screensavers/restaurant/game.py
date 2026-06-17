import random
from .models import Phase


class RestaurantScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {
            "seed": self.seed,
            "table_count": 6,
            "candle_flicker": True,
            "ambient_people": 12,
        }
