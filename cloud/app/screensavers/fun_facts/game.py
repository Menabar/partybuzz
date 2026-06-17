import random
from .models import Phase

FACTS = [
    "Honey never spoils. Archaeologists have found 3,000-year-old honey in Egyptian tombs that was still edible.",
    "Octopuses have three hearts and blue blood.",
    "A group of flamingos is called a 'flamboyance.'",
    "Bananas are berries, but strawberries aren't.",
    "The shortest war in history lasted 38 minutes — between Britain and Zanzibar in 1896.",
    "A day on Venus is longer than a year on Venus.",
    "Wombat poop is cube-shaped.",
    "The inventor of the Pringles can is buried in one.",
    "Scotland's national animal is the unicorn.",
    "There are more possible iterations of a game of chess than atoms in the observable universe.",
    "Cleopatra lived closer in time to the Moon landing than to the construction of the Great Pyramid.",
    "An average cloud weighs about 1.1 million pounds.",
    "The heart of a blue whale is so big that a small child could swim through its arteries.",
    "Cows have best friends and get stressed when separated.",
    "The total weight of ants on Earth roughly equals the total weight of humans.",
    "You can hear a blue whale's heartbeat from over 2 miles away.",
    "Hot water freezes faster than cold water. Nobody knows exactly why.",
    "A jiffy is an actual unit of time — 1/100th of a second.",
    "There are more trees on Earth than stars in the Milky Way.",
    "Sharks are older than trees.",
]


class FunFactsScene:
    def __init__(self, players):
        self.players = players
        self.phase = Phase.RUNNING
        self.game_over = False
        self.winner = None
        self.seed = random.randint(0, 999999)
        self._shuffled_facts = list(FACTS)
        random.shuffle(self._shuffled_facts)
        self._fact_index = 0

    def next_fact(self):
        fact = self._shuffled_facts[self._fact_index]
        self._fact_index = (self._fact_index + 1) % len(self._shuffled_facts)
        if self._fact_index == 0:
            random.shuffle(self._shuffled_facts)
        return fact

    def get_config(self):
        return {
            "seed": self.seed,
            "fact": self.next_fact(),
            "display_seconds": 8,
            "gap_seconds": 3,
        }
