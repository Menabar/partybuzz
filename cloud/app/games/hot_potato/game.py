import random
import time
from .models import Phase


DEFAULT_ROUND_DURATION = 15.0   # Seconds per round
DEFAULT_PASS_COOLDOWN = 0.3     # Minimum seconds between passes (prevents spam)
DEFAULT_DIRECTIONS = ["left", "right"]


class HotPotatoGame:
    MIN_PLAYERS = 2
    def __init__(self, players, round_duration=DEFAULT_ROUND_DURATION,
                 pass_cooldown=DEFAULT_PASS_COOLDOWN,
                 directions=None, on_elimination="close_gap"):
        self.players = players
        self.round_duration = round_duration
        self.pass_cooldown = pass_cooldown
        self.directions = directions or list(DEFAULT_DIRECTIONS)
        self.on_elimination = on_elimination  # "close_gap" or "regenerate"
        self.phase = Phase.LOBBY
        self.game_over = False
        self.winner = None
        self.round = 0
        self.bomb_holder_id = None
        self.round_end_time = 0         # Timestamp when bomb explodes
        self.last_pass_time = 0         # Cooldown tracking
        self.last_eliminated = None     # Set after each round for display
        # neighbor_map: {player_id: {direction: player}}
        self.neighbor_map = {}

    def arrange_circle(self):
        """Shuffle players into a random circle order (for TV display)."""
        order = list(range(len(self.players)))
        random.shuffle(order)
        for i, pos in enumerate(order):
            self.players[i].position = pos

    def players_by_position(self):
        """Return players sorted by circle position."""
        return sorted(self.players, key=lambda p: p.position)

    def living_players(self):
        return [p for p in self.players if p.alive]

    def assign_neighbors(self):
        """Randomly assign neighbors for each direction independently.

        For each direction, shuffle living players into a ring and assign
        the next player as that direction's neighbor. Each direction gets
        its own independent random ring.
        """
        living = self.living_players()
        if len(living) <= 1:
            self.neighbor_map = {p.id: {d: None for d in self.directions} for p in living}
            return

        # Init neighbor map for all living players
        self.neighbor_map = {p.id: {} for p in living}

        for direction in self.directions:
            # Shuffle into a random ring for this direction
            ring = list(living)
            random.shuffle(ring)
            for i, player in enumerate(ring):
                neighbor = ring[(i + 1) % len(ring)]
                self.neighbor_map[player.id][direction] = neighbor

    def close_gap(self, eliminated_player):
        """Rewire neighbors when a player is eliminated.

        For each direction, find who pointed to the eliminated player
        and rewire them to point to where the eliminated player pointed.
        """
        elim_id = eliminated_player.id
        if elim_id not in self.neighbor_map:
            return

        for direction in self.directions:
            # Find who had the eliminated player as their neighbor in this direction
            target = self.neighbor_map[elim_id].get(direction)
            for pid, neighbors in self.neighbor_map.items():
                if pid == elim_id:
                    continue
                if neighbors.get(direction) and neighbors[direction].id == elim_id:
                    # Rewire: this player now points to where eliminated pointed
                    neighbors[direction] = target

        # Remove eliminated player from the map
        del self.neighbor_map[elim_id]

    def start_round(self):
        """Start a new round: pick a random bomb holder, reset timer."""
        self.round += 1
        living = self.living_players()

        # Clear previous bomb state
        for p in self.players:
            p.holding_bomb = False

        # Assign neighbors on first round, or always if regenerate mode
        if self.round == 1 or self.on_elimination == "regenerate":
            self.assign_neighbors()

        holder = random.choice(living)
        holder.holding_bomb = True
        self.bomb_holder_id = holder.id
        self.round_end_time = time.time() + self.round_duration
        self.last_pass_time = 0
        self.last_eliminated = None

    def get_neighbor(self, player, direction):
        """Look up the neighbor for a player in a given direction."""
        player_neighbors = self.neighbor_map.get(player.id)
        if not player_neighbors:
            return None
        return player_neighbors.get(direction)

    def attempt_pass(self, player, direction):
        """Try to pass the bomb. Returns (success, event_dict_or_None)."""
        if not player.holding_bomb:
            return False, None

        if direction not in self.directions:
            return False, None

        now = time.time()
        if now - self.last_pass_time < self.pass_cooldown:
            return False, None

        neighbor = self.get_neighbor(player, direction)
        if neighbor is None:
            return False, None

        # Transfer bomb
        player.holding_bomb = False
        neighbor.holding_bomb = True
        self.bomb_holder_id = neighbor.id
        self.last_pass_time = now

        return True, {
            "event": "bomb_passed",
            "from_id": player.id,
            "from_name": player.name,
            "to_id": neighbor.id,
            "to_name": neighbor.name,
            "direction": direction,
        }

    def tick(self):
        """Advance game state by one tick. Returns list of events."""
        events = []
        now = time.time()

        if now >= self.round_end_time:
            # Bomb explodes — eliminate the holder
            holder = next((p for p in self.players if p.id == self.bomb_holder_id), None)
            if holder and holder.alive:
                holder.alive = False
                holder.holding_bomb = False
                self.last_eliminated = holder

                # Handle elimination topology
                if self.on_elimination == "close_gap":
                    self.close_gap(holder)

                # Award survival points to living players
                for p in self.living_players():
                    p.score += 1

                events.append({
                    "event": "bomb_exploded",
                    "victim_id": holder.id,
                    "victim_name": holder.name,
                })

            self.phase = Phase.ROUND_END

        return events

    def check_end_conditions(self):
        """Check if the game is over (1 or fewer players alive)."""
        living = self.living_players()
        if len(living) <= 1:
            self.game_over = True
            self.winner = living[0].name if living else None

    def time_left(self):
        """Seconds remaining in the current round."""
        return max(0, self.round_end_time - time.time())

    def get_state(self):
        """Full game state for TV broadcast."""
        circle = self.players_by_position()
        return {
            "round": self.round,
            "time_left": round(self.time_left(), 1),
            "bomb_holder_id": self.bomb_holder_id,
            "directions": self.directions,
            "players": [p.to_dict() for p in circle],
        }
