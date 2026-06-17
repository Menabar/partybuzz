import random
from .models import Phase


class DVDBounceScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {"seed": self.seed, "start_x": random.randint(100, 1600), "start_y": random.randint(100, 800), "speed": 3, "logo_text": "PartyBuzz"}
