import random
from .models import Phase


class TeleporterScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {
            "seed": self.seed,
            "character_pool_size": 12,
            "teleport_interval": 6,
        }
