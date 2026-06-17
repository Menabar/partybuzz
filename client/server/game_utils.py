import random
import string

current_game_code = None
active_game_type = None


def get_game_code():
    return current_game_code


def generate_game_code(length=4):
    global current_game_code
    current_game_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
    return current_game_code


def get_active_game_type():
    return active_game_type


def set_active_game_type(game_type):
    global active_game_type
    active_game_type = game_type