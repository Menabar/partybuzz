import random
from .models import Phase


class FireplaceScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {"seed": self.seed, "flame_count": 60, "ember_count": 25, "log_count": 3}
