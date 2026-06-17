from collections import Counter
from .models import Phase, RoundType


class PenneGame:
    MIN_PLAYERS = 2  # 1 questioner + 1 answerer
    def __init__(self, players):
        self.players = players
        self.phase = Phase.LOBBY
        self.round = 1
        self.total_rounds = 8
        self.game_over = False
        self.winner = None

        self.questioner_index = 0
        self.current_round_type = None
        self.target_split = None
        self.current_question = None
        self.current_answers = None
        self.answers = {}  # player_id -> choice index

    def get_questioner(self):
        return self.players[self.questioner_index % len(self.players)]

    def advance_questioner(self):
        self.questioner_index += 1

    def get_answerers(self):
        questioner = self.get_questioner()
        return [p for p in self.players if p.id != questioner.id]

    def set_question(self, question, answers):
        self.current_question = question
        self.current_answers = answers
        self.answers = {}

    def register_answer(self, player_id, choice):
        if player_id == self.get_questioner().id:
            raise ValueError("Questioner cannot answer")
        if choice < 0 or choice >= len(self.current_answers):
            raise ValueError("Invalid choice index")
        self.answers[player_id] = choice

    def all_answers_in(self):
        return len(self.answers) == len(self.get_answerers())

    def calculate_actual_split(self):
        num_answers = len(self.current_answers)
        counts = Counter(self.answers.values())
        total = len(self.answers) or 1
        return [round(counts.get(i, 0) / total * 100) for i in range(num_answers)]

    def calculate_score(self):
        actual = self.calculate_actual_split()
        target = self.target_split
        if len(actual) != len(target):
            return 0
        total_diff = sum(abs(a - t) for a, t in zip(actual, target))
        max_diff = 200
        score = max(0, round((1 - total_diff / max_diff) * 100))
        return score

    def check_end_conditions(self):
        if self.round >= self.total_rounds:
            self.game_over = True
            best = max(self.players, key=lambda p: p.score)
            self.winner = best.name
