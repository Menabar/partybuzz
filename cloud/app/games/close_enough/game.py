import json
import random
from collections import Counter
from models import DrawingLabelSeries
    
class CloseEnoughGame:
    MIN_PLAYERS = 2
    def __init__(self, players, num_rounds, start_labels):
        self.players = players
        self.num_rounds = num_rounds
        self.start_labels = start_labels
        self.game_over = False
        self.round = 1
        self.entries = []

    def start(self):
        self.round = 1

    def run_loop(self):
        pass