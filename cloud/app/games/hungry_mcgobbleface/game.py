import random
import time
from .models import Phase, TILE_EMPTY, TILE_WALL, TILE_DOT, TILE_POWER

# 21x21 grid: 1=wall, 2=dot, 3=power pellet, 0=empty
# Symmetric Pacman-style maze
GRID_TEMPLATE = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,3,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,3,1],
    [1,2,1,1,2,1,1,1,2,1,1,1,2,1,1,1,2,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,2,1,2,1,1,1,1,1,1,1,2,1,2,1,1,2,1],
    [1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1],
    [1,1,1,1,2,1,1,1,2,0,0,0,2,1,1,1,2,1,1,1,1],
    [0,0,0,1,2,1,0,0,0,0,0,0,0,0,0,1,2,1,0,0,0],
    [1,1,1,1,2,0,0,1,1,0,0,0,1,1,0,0,2,1,1,1,1],
    [0,0,0,0,2,0,0,1,0,0,0,0,0,1,0,0,2,0,0,0,0],
    [1,1,1,1,2,1,0,1,0,0,0,0,0,1,0,1,2,1,1,1,1],
    [0,0,0,0,2,0,0,1,0,0,0,0,0,1,0,0,2,0,0,0,0],
    [1,1,1,1,2,0,0,1,1,1,1,1,1,1,0,0,2,1,1,1,1],
    [0,0,0,1,2,1,0,0,0,0,0,0,0,0,0,1,2,1,0,0,0],
    [1,1,1,1,2,1,1,1,2,0,0,0,2,1,1,1,2,1,1,1,1],
    [1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1,2,2,2,2,1],
    [1,2,1,1,2,1,2,1,1,1,1,1,1,1,2,1,2,1,1,2,1],
    [1,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,2,1],
    [1,2,1,1,2,1,1,1,2,1,1,1,2,1,1,1,2,1,1,2,1],
    [1,3,2,2,2,2,2,2,2,2,1,2,2,2,2,2,2,2,2,3,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

GRID_WIDTH = 21
GRID_HEIGHT = 21

# Spawn positions
PACMAN_SPAWNS = [(1, 1), (19, 1), (1, 19), (19, 19)]
GHOST_SPAWNS = [(9, 9), (10, 9), (11, 9), (9, 11), (10, 11), (11, 11)]
GHOST_RESPAWN = (10, 10)

POWER_DURATION = 5.0  # seconds
ROUND_TIME = 60.0  # seconds

DIRECTION_DELTAS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}


class HungryGame:
    MIN_PLAYERS = 2  # 1 pacman + 1 ghost
    def __init__(self, players):
        self.players = players
        self.grid = [row[:] for row in GRID_TEMPLATE]  # deep copy
        self.phase = Phase.LOBBY
        self.game_over = False
        self.winner = None
        self.start_time = 0
        self.dots_remaining = sum(
            1 for row in self.grid for cell in row if cell == TILE_DOT
        )
        self.total_dots = self.dots_remaining

    def assign_roles(self):
        n = len(self.players)
        num_ghosts = max(1, n // 2)
        num_pacmen = n - num_ghosts

        indices = list(range(n))
        random.shuffle(indices)

        for i, idx in enumerate(indices):
            if i < num_pacmen:
                self.players[idx].role = "pacman"
            else:
                self.players[idx].role = "ghost"

    def spawn_players(self):
        pacmen = [p for p in self.players if p.role == "pacman"]
        ghosts = [p for p in self.players if p.role == "ghost"]

        for i, p in enumerate(pacmen):
            spawn = PACMAN_SPAWNS[i % len(PACMAN_SPAWNS)]
            p.x, p.y = spawn
            # Clear the spawn tile so player doesn't immediately eat a dot
            self.grid[p.y][p.x] = TILE_EMPTY

        for i, p in enumerate(ghosts):
            spawn = GHOST_SPAWNS[i % len(GHOST_SPAWNS)]
            p.x, p.y = spawn

        self.start_time = time.time()

    def set_direction(self, player, direction):
        if direction in DIRECTION_DELTAS:
            player.direction = direction

    def tick(self):
        now = time.time()
        events = []

        # Update power status
        for p in self.players:
            if p.powered and now >= p.powered_until:
                p.powered = False
                events.append({"event": "power_expired", "player_id": p.id})

        # Move players
        for p in self.players:
            if not p.alive or not p.direction:
                continue

            dx, dy = DIRECTION_DELTAS[p.direction]
            nx, ny = p.x + dx, p.y + dy

            # Wrap around (tunnel)
            nx = nx % GRID_WIDTH
            ny = ny % GRID_HEIGHT

            # Check wall collision
            if self.grid[ny][nx] == TILE_WALL:
                continue

            p.x, p.y = nx, ny

        # Check pacman tile pickups
        for p in self.players:
            if not p.alive or p.role != "pacman":
                continue

            tile = self.grid[p.y][p.x]
            if tile == TILE_DOT:
                self.grid[p.y][p.x] = TILE_EMPTY
                p.score += 10
                self.dots_remaining -= 1
                events.append({"event": "dot_eaten", "player_id": p.id})
            elif tile == TILE_POWER:
                self.grid[p.y][p.x] = TILE_EMPTY
                p.powered = True
                p.powered_until = now + POWER_DURATION
                p.score += 50
                events.append({"event": "power_activated", "player_id": p.id})

        # Check collisions between pacmen and ghosts
        for pacman in self.players:
            if not pacman.alive or pacman.role != "pacman":
                continue
            for ghost in self.players:
                if not ghost.alive or ghost.role != "ghost":
                    continue
                if pacman.x == ghost.x and pacman.y == ghost.y:
                    if pacman.powered:
                        # Pacman eats ghost
                        ghost.alive = False
                        pacman.score += 200
                        events.append({
                            "event": "ghost_eaten",
                            "pacman_id": pacman.id,
                            "ghost_id": ghost.id,
                        })
                        # Respawn ghost after short delay (handled in tick)
                        ghost.x, ghost.y = GHOST_RESPAWN
                        ghost.alive = True
                        ghost.direction = None
                    else:
                        # Ghost catches pacman
                        pacman.alive = False
                        events.append({
                            "event": "pacman_caught",
                            "pacman_id": pacman.id,
                            "ghost_id": ghost.id,
                        })

        return events

    def time_left(self):
        elapsed = time.time() - self.start_time
        return max(0, ROUND_TIME - elapsed)

    def check_end_conditions(self):
        # All dots eaten — pacmen win
        if self.dots_remaining <= 0:
            self.game_over = True
            self.winner = "pacmen"
            return

        # All pacmen dead — ghosts win
        living_pacmen = [p for p in self.players if p.role == "pacman" and p.alive]
        if not living_pacmen:
            self.game_over = True
            self.winner = "ghosts"
            return

        # Time's up — most dots eaten = pacmen win, else ghosts
        if self.time_left() <= 0:
            self.game_over = True
            eaten = self.total_dots - self.dots_remaining
            self.winner = "pacmen" if eaten > self.total_dots // 2 else "ghosts"

    def get_state(self):
        return {
            "grid": self.grid,
            "players": [p.to_dict() for p in self.players],
            "time_left": round(self.time_left(), 1),
            "dots_remaining": self.dots_remaining,
            "total_dots": self.total_dots,
        }
