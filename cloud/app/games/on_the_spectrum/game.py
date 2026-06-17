import random
from .models import Phase, Question, RoundResult

QUESTIONS_PER_PLAYER = 2


class OnTheSpectrumGame:
    MIN_PLAYERS = 2
    def __init__(self, players, questions_per_player=QUESTIONS_PER_PLAYER):
        self.players = players
        self.questions_per_player = questions_per_player
        self.phase = Phase.LOBBY
        self.game_over = False
        self.winner = None

        # Question writing
        self.questions = []                 # All submitted questions
        self.questions_submitted = {}       # player_id -> count submitted

        # Round management
        self.rounds = []                    # List of RoundResult (completed)
        self.round_index = 0               # Current round index
        self.total_rounds = 0
        self.round_questions = []           # Ordered questions for play

        # Current round state
        self.current_target = None          # Number picked (1-100)
        self.current_clue = None            # Clue text
        self.current_picker_id = None
        self.current_clue_giver_id = None
        self.current_guesses = {}           # player_id -> guess

    def players_by_id(self):
        return {p.id: p for p in self.players}

    def living_players(self):
        return [p for p in self.players if p.alive]

    # ── Question Writing ──

    def submit_question(self, player_id, text, low_label="1", high_label="100"):
        """Submit a question during the writing phase."""
        count = self.questions_submitted.get(player_id, 0)
        if count >= self.questions_per_player:
            return False
        self.questions.append(Question(player_id, text, low_label, high_label))
        self.questions_submitted[player_id] = count + 1
        return True

    def player_questions_remaining(self, player_id):
        return self.questions_per_player - self.questions_submitted.get(player_id, 0)

    def all_questions_submitted(self):
        return all(
            self.questions_submitted.get(p.id, 0) >= self.questions_per_player
            for p in self.players
        )

    # ── Round Setup ──

    def setup_rounds(self):
        """Shuffle questions and prepare round assignments."""
        self.round_questions = list(self.questions)
        random.shuffle(self.round_questions)
        self.total_rounds = len(self.round_questions)
        self.round_index = 0

    def get_round_roles(self, round_idx):
        """Return (picker, clue_giver) for a given round index."""
        n = len(self.players)
        picker = self.players[round_idx % n]
        clue_giver = self.players[(round_idx + 1) % n]
        return picker, clue_giver

    def start_round(self):
        """Initialize state for the current round."""
        question = self.round_questions[self.round_index]
        picker, clue_giver = self.get_round_roles(self.round_index)

        self.current_target = None
        self.current_clue = None
        self.current_picker_id = picker.id
        self.current_clue_giver_id = clue_giver.id
        self.current_guesses = {}

        return question, picker, clue_giver

    def current_question(self):
        if self.round_index < len(self.round_questions):
            return self.round_questions[self.round_index]
        return None

    # ── Picking ──

    def set_target(self, target):
        """Picker sets the target number (1-100)."""
        self.current_target = max(1, min(100, int(target)))

    def target_set(self):
        return self.current_target is not None

    # ── Clue Giving ──

    def set_clue(self, clue):
        """Clue giver submits their clue text."""
        self.current_clue = clue.strip()

    def clue_set(self):
        return self.current_clue is not None

    # ── Guessing ──

    def submit_guess(self, player_id, guess):
        """A guesser submits their guess (1-100)."""
        if player_id in (self.current_picker_id, self.current_clue_giver_id):
            return False
        self.current_guesses[player_id] = max(1, min(100, int(guess)))
        return True

    def guessers(self):
        """Return list of players who are guessers this round."""
        return [
            p for p in self.players
            if p.id not in (self.current_picker_id, self.current_clue_giver_id)
        ]

    def all_guesses_in(self):
        expected = {p.id for p in self.guessers()}
        return expected.issubset(set(self.current_guesses.keys()))

    # ── Scoring ──

    def score_round(self):
        """Score the current round and store the result. Returns RoundResult."""
        question = self.current_question()
        result = RoundResult(
            round_num=self.round_index + 1,
            question=question,
            picker_id=self.current_picker_id,
            clue_giver_id=self.current_clue_giver_id,
            target=self.current_target,
            clue=self.current_clue,
        )
        result.guesses = dict(self.current_guesses)

        # Score each guesser: 100 - distance
        guesser_scores = []
        for pid, guess in self.current_guesses.items():
            points = max(0, 100 - abs(self.current_target - guess))
            result.scores[pid] = points
            guesser_scores.append(points)

            # Add to player total
            player = next((p for p in self.players if p.id == pid), None)
            if player:
                player.score += points

        # Clue giver scores average of guesser scores
        if guesser_scores:
            clue_giver_points = round(sum(guesser_scores) / len(guesser_scores))
            result.scores[self.current_clue_giver_id] = clue_giver_points
            clue_giver = next(
                (p for p in self.players if p.id == self.current_clue_giver_id), None
            )
            if clue_giver:
                clue_giver.score += clue_giver_points

        self.rounds.append(result)
        return result

    def advance_round(self):
        """Move to the next round. Returns True if more rounds remain."""
        self.round_index += 1
        return self.round_index < self.total_rounds

    # ── End Game ──

    def check_end_conditions(self):
        if self.round_index >= self.total_rounds and len(self.rounds) == self.total_rounds:
            self.game_over = True
            best = max(self.players, key=lambda p: p.score)
            self.winner = best.name

    def get_presentation(self):
        """Return all round results for the slideshow."""
        pbi = self.players_by_id()
        return [r.to_dict(pbi) for r in self.rounds]

    def get_scoreboard(self):
        """Return players sorted by score descending."""
        return sorted(
            [p.to_dict() for p in self.players],
            key=lambda p: p["score"],
            reverse=True,
        )
