from enum import Enum, auto

DEFAULT_EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"]
DEFAULT_COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"]


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": DEFAULT_EMOJIS[0], "color": DEFAULT_COLORS[0]}
        self.alive = True
        self.score = 0

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "avatar": self.avatar,
            "alive": self.alive,
            "score": self.score,
        }


class Phase(Enum):
    LOBBY = auto()
    QUESTION_WRITING = auto()
    PICKING = auto()
    CLUE_GIVING = auto()
    GUESSING = auto()
    ROUND_RESULT = auto()
    PRESENTATION = auto()
    END = auto()


class Question:
    def __init__(self, author_id, text, low_label="1", high_label="100"):
        self.author_id = author_id
        self.text = text
        self.low_label = low_label
        self.high_label = high_label

    def to_dict(self):
        return {
            "author_id": self.author_id,
            "text": self.text,
            "low_label": self.low_label,
            "high_label": self.high_label,
        }


class RoundResult:
    def __init__(self, round_num, question, picker_id, clue_giver_id, target, clue):
        self.round_num = round_num
        self.question = question
        self.picker_id = picker_id
        self.clue_giver_id = clue_giver_id
        self.target = target
        self.clue = clue
        self.guesses = {}       # player_id -> guess_value
        self.scores = {}        # player_id -> points_earned

    def to_dict(self, players_by_id):
        guess_list = []
        for pid, guess in self.guesses.items():
            p = players_by_id.get(pid)
            guess_list.append({
                "player_id": pid,
                "player_name": p.name if p else "?",
                "guess": guess,
                "score": self.scores.get(pid, 0),
            })
        picker = players_by_id.get(self.picker_id)
        clue_giver = players_by_id.get(self.clue_giver_id)
        return {
            "round_num": self.round_num,
            "question": self.question.to_dict(),
            "picker_name": picker.name if picker else "?",
            "clue_giver_name": clue_giver.name if clue_giver else "?",
            "target": self.target,
            "clue": self.clue,
            "guesses": guess_list,
            "clue_giver_score": self.scores.get(self.clue_giver_id, 0),
        }
