import json
import os
import random
from collections import Counter
from .models import Phase

ROLES_JSON = os.path.join(os.path.dirname(__file__), "roles", "roles.json")


def load_roles():
    with open(ROLES_JSON, "r") as f:
        return json.load(f)


class CorruptAVeganGame:
    MIN_PLAYERS = 3  # 1 omnivore + 2 townspeople minimum for the win conditions
    def __init__(self, players, num_omnivores=1):
        self.players = players
        self.num_omnivores = num_omnivores
        self.votes = {}
        self.phase = Phase.LOBBY
        self.round = 1
        self.game_over = False
        self.winner = None

    def assign_roles(self):
        all_roles = load_roles()

        # Always assign exactly num_omnivores OMNIVORE roles
        omnivore_data = all_roles.pop("OMNIVORE")
        non_omnivore_keys = list(all_roles.keys())
        random.shuffle(non_omnivore_keys)

        # Pick which players are omnivores
        indices = list(range(len(self.players)))
        random.shuffle(indices)
        omnivore_indices = set(indices[: self.num_omnivores])

        role_idx = 0
        for i, player in enumerate(self.players):
            if i in omnivore_indices:
                player.role_key = "OMNIVORE"
                player.role_data = omnivore_data
            else:
                key = non_omnivore_keys[role_idx % len(non_omnivore_keys)]
                player.role_key = key
                player.role_data = all_roles[key]
                role_idx += 1

    def living_players(self):
        return [p for p in self.players if p.alive]

    def can_vote(self, voter, target):
        return (
            self.phase == Phase.VOTING
            and voter.alive
            and target.alive
            and voter.id != target.id
        )

    def register_vote(self, voter, target):
        if not self.can_vote(voter, target):
            raise ValueError("Invalid vote")
        self.votes[voter.id] = target.id

    def all_votes_in(self):
        return len(self.votes) == len(self.living_players())

    def resolve_votes(self):
        counts = Counter(self.votes.values())
        if not counts:
            return None

        victim_id, _ = counts.most_common(1)[0]
        victim = next(p for p in self.players if p.id == victim_id)
        victim.alive = False

        self.votes.clear()
        return victim

    def check_end_conditions(self):
        living = self.living_players()
        omnivores_alive = sum(1 for p in living if p.role_key == "OMNIVORE")
        townspeople_alive = len(living) - omnivores_alive

        if omnivores_alive == 0:
            self.game_over = True
            self.winner = "townspeople"
        elif omnivores_alive >= townspeople_alive:
            self.game_over = True
            self.winner = "omnivores"
