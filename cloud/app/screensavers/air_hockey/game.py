import random
from .models import Phase


class AirHockeyScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)

    def get_config(self):
        return {"seed": self.seed, "table_width": 1600, "table_height": 900, "paddle_radius": 40, "puck_radius": 20, "puck_speed": 6, "ai_reaction_delay": 0.08}
