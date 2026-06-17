from enum import Enum, auto

DEFAULT_EMOJIS = ["🐱", "🐶", "🦊", "🐸", "🐵", "🐼", "🦁", "🐮", "🐷", "🐔", "🐙", "🦄"]
DEFAULT_COLORS = ["#ff6b6b", "#ffcc00", "#4cff4c", "#4cabff", "#cc66ff", "#ff9f43", "#00d2d3", "#ff6bcb"]


class Player:
    def __init__(self, player_id, name, avatar=None):
        self.id = player_id
        self.name = name
        self.avatar = avatar or {"emoji": DEFAULT_EMOJIS[0], "color": DEFAULT_COLORS[0]}
        self.score = 0
        self.answer = None

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "avatar": self.avatar,
            "score": self.score,
        }


class Phase(Enum):
    LOBBY = auto()
    PICK_QUESTIONER = auto()
    QUESTION_CRAFTING = auto()
    ANSWERING = auto()
    RESULTS = auto()
    END = auto()


class RoundType(Enum):
    GIVEN_QUESTION = "given_question"
    GIVEN_ANSWERS = "given_answers"
    FREE_FORM = "free_form"
