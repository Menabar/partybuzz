from enum import Enum, auto

class Player:
    def __init__(self, player_id, name):
        self.id = player_id
        self.name = name
        self.role_key = None
        self.role_data = None
        self.vote = None

class Drawings:
    def __init__(self):
        self.drawings = []

class Labels:
    def __init__(self):
        self.labels = []

class DrawingLabelSeries:
    def __init__(self):
        self.drawings = []
        self.labels = []
        self.labelsFirst = True
        self.seriesLength = 3

class Phase(Enum):
    START = auto()
    DRAW = auto()
    LABEL = auto()
    VOTING = auto()
    VOTING_RESULTS = auto()
    END = auto()