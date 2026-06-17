import random
from .models import Phase


class RainyPorchScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {"seed": self.seed, "rain_density": 120, "puddle_count": 5, "lightning_interval_min": 15, "lightning_interval_max": 45}
