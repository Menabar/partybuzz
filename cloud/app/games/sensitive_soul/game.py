import math
import random
from .models import Phase, Ghost, Role, TILE_WALL, TILE_HAZARD, TILE_FINISH
from .level_loader import load_level, parse_level

VIEWPORT_HEIGHT = 20        # Rows visible on TV
GHOST_START_OFFSET = 4      # Ghost starts this many rows above course bottom

# Ability tuning
BRAKE_DURATION = 20         # Ticks brake lasts
BRAKE_COOLDOWN = 50         # Ticks before brake can be used again
DASH_ROWS = 3               # Rows jumped per dash
DASH_CHARGES_MAX = 3        # Dashes per level
SHIELD_CHARGES_MAX = 2      # Shields per level
SHIELD_DURATION = 50        # Ticks shield lasts if not consumed

# Direction deltas for nudges
DIRECTION_DX = {
    "left": -1.0,
    "right": 1.0,
}

# Which role allows which nudge direction
ROLE_DIRECTION = {
    Role.PUSH_LEFT: "left",
    Role.PUSH_RIGHT: "right",
}


class SensitiveSoulGame:
    MIN_PLAYERS = 2
    def __init__(self, players, level=None, mode="classic"):
        self.players = players
        self.mode = mode  # "classic" or "roles"
        self.phase = Phase.LOBBY
        self.game_over = False
        self.winner = None      # "players" on win, None on lose

        # Load and parse level
        if level is None:
            level = load_level("classic")
        self.level_id = level.get("id", "unknown")
        self.level_name = level.get("name", "Unknown")

        self.grid, self.width, physics = parse_level(level)
        self.height = len(self.grid)

        # Apply physics from level (defaults filled in by parse_level)
        self.ghost_max_hp = physics["ghost_max_hp"]
        self.wobble_freq = physics["wobble_freq"]
        self.wobble_amp = physics["wobble_amp"]
        self.nudge_strength = physics["nudge_strength"]
        self.scroll_interval = physics["scroll_interval"]
        self.wall_damage = physics["wall_damage"]
        self.hazard_damage = physics["hazard_damage"]

        # Ghost starts near bottom of course, centered
        start_y = self.height - 1 - GHOST_START_OFFSET
        self.ghost = Ghost(x=self.width / 2.0, y=start_y, max_hp=self.ghost_max_hp)

        self.tick_count = 0
        self.scroll_ticker = 0
        self.pending_nudges = []    # List of dx floats, consumed each tick
        self.damage_cooldown = 0    # Ticks of invulnerability after taking damage

        # Ability state (roles mode)
        self.brake_active = 0       # Ticks remaining of active brake
        self.brake_cooldown_remaining = 0
        self.shield_active = 0      # Ticks remaining of active shield
        self.dash_charges = {}      # {player_id: charges_remaining}
        self.shield_charges = {}    # {player_id: charges_remaining}

    def assign_roles(self):
        """Assign roles to players for roles mode. Call before gameplay starts."""
        living = self.living_players()
        n = len(living)
        if n == 0:
            return

        # Build role list based on player count
        if n <= 2:
            roles = [Role.PUSH_LEFT, Role.PUSH_RIGHT]
        elif n == 3:
            roles = [Role.PUSH_LEFT, Role.PUSH_RIGHT, Role.BRAKE]
        elif n == 4:
            roles = [Role.PUSH_LEFT, Role.PUSH_RIGHT, Role.BRAKE, Role.DASH]
        else:
            # 5+: all unique roles, then fill with push left/right
            roles = [Role.PUSH_LEFT, Role.PUSH_RIGHT, Role.BRAKE, Role.DASH, Role.SHIELD]
            while len(roles) < n:
                # Alternate extra pushers
                roles.append(Role.PUSH_LEFT if len(roles) % 2 == 0 else Role.PUSH_RIGHT)

        random.shuffle(roles)
        for i, player in enumerate(living):
            player.role = roles[i % len(roles)]
            # Init charges for ability roles
            if player.role == Role.DASH:
                self.dash_charges[player.id] = DASH_CHARGES_MAX
            elif player.role == Role.SHIELD:
                self.shield_charges[player.id] = SHIELD_CHARGES_MAX

    def get_tile(self, x, y):
        """Return tile type at integer coordinates. Out-of-bounds = wall."""
        ix = int(round(x))
        if ix < 0 or ix >= self.width or y < 0 or y >= self.height:
            return TILE_WALL
        return self.grid[y][ix]

    def add_nudge(self, direction, player_id=None):
        """Queue a player's nudge. In roles mode, validates role permission."""
        dx = DIRECTION_DX.get(direction)
        if dx is None:
            return False

        if self.mode == "roles" and player_id is not None:
            player = next((p for p in self.players if p.id == player_id), None)
            if not player or not player.role:
                return False
            allowed_dir = ROLE_DIRECTION.get(player.role)
            if allowed_dir != direction:
                return False

        self.pending_nudges.append(dx)
        return True

    def activate_brake(self, player_id):
        """Activate brake ability. Returns True if successful."""
        player = next((p for p in self.players if p.id == player_id), None)
        if not player or player.role != Role.BRAKE:
            return False
        if self.brake_cooldown_remaining > 0:
            return False
        if self.brake_active > 0:
            return False

        self.brake_active = BRAKE_DURATION
        return True

    def activate_dash(self, player_id):
        """Activate dash ability. Returns True if successful."""
        player = next((p for p in self.players if p.id == player_id), None)
        if not player or player.role != Role.DASH:
            return False
        charges = self.dash_charges.get(player_id, 0)
        if charges <= 0:
            return False

        self.dash_charges[player_id] = charges - 1
        # Jump ghost forward (upward in grid = lower y)
        self.ghost.y = max(0, self.ghost.y - DASH_ROWS)
        return True

    def activate_shield(self, player_id):
        """Activate shield ability. Returns True if successful."""
        player = next((p for p in self.players if p.id == player_id), None)
        if not player or player.role != Role.SHIELD:
            return False
        charges = self.shield_charges.get(player_id, 0)
        if charges <= 0:
            return False
        if self.shield_active > 0:
            return False

        self.shield_charges[player_id] = charges - 1
        self.shield_active = SHIELD_DURATION
        return True

    def tick(self):
        """Advance one game tick. Returns list of event dicts."""
        events = []
        self.tick_count += 1

        if self.damage_cooldown > 0:
            self.damage_cooldown -= 1

        # Decrement ability timers
        if self.brake_active > 0:
            self.brake_active -= 1
            if self.brake_active == 0:
                self.brake_cooldown_remaining = BRAKE_COOLDOWN
                events.append({"event": "brake_ended"})

        if self.brake_cooldown_remaining > 0:
            self.brake_cooldown_remaining -= 1

        if self.shield_active > 0:
            self.shield_active -= 1
            if self.shield_active == 0:
                events.append({"event": "shield_expired"})

        # 1. Sum and consume nudges
        net_dx = sum(self.pending_nudges) * self.nudge_strength
        self.pending_nudges.clear()

        # 2. Apply wobble
        wobble = math.sin(self.tick_count * self.wobble_freq) * self.wobble_amp
        self.ghost.x += wobble

        # 3. Apply net nudge
        self.ghost.x += net_dx

        # 4. Clamp horizontal position
        self.ghost.x = max(0.5, min(self.width - 0.5, self.ghost.x))

        # 5. Auto-scroll: advance ghost upward periodically (unless braking)
        if self.brake_active == 0:
            self.scroll_ticker += 1
            if self.scroll_ticker >= self.scroll_interval:
                self.scroll_ticker = 0
                if self.ghost.y > 0:
                    self.ghost.y -= 1
                    events.append({"event": "scrolled", "y": self.ghost.y})

        # 6. Collision check
        tile = self.get_tile(self.ghost.x, self.ghost.y)

        if tile == TILE_WALL and self.damage_cooldown == 0:
            if self.shield_active > 0:
                # Shield absorbs the hit
                self.shield_active = 0
                self.damage_cooldown = 5
                events.append({"event": "shield_absorbed", "hp": self.ghost.hp})
            else:
                self.ghost.hp -= self.wall_damage
                self.damage_cooldown = 5
                center = self.width / 2.0
                if self.ghost.x < center:
                    self.ghost.x += 0.5
                else:
                    self.ghost.x -= 0.5
                events.append({"event": "wall_hit", "hp": self.ghost.hp})

        elif tile == TILE_HAZARD and self.damage_cooldown == 0:
            if self.shield_active > 0:
                self.shield_active = 0
                self.damage_cooldown = 5
                events.append({"event": "shield_absorbed", "hp": self.ghost.hp})
            else:
                self.ghost.hp -= self.hazard_damage
                self.damage_cooldown = 5
                events.append({"event": "hazard_hit", "hp": self.ghost.hp})

        elif tile == TILE_FINISH:
            events.append({"event": "finished"})

        return events

    def check_end_conditions(self):
        if self.ghost.hp <= 0:
            self.game_over = True
            self.winner = None  # Players lose
        elif self.get_tile(self.ghost.x, self.ghost.y) == TILE_FINISH:
            self.game_over = True
            self.winner = "players"

    def progress(self):
        """Return 0.0 to 1.0 progress through the course."""
        total = self.height - 1 - GHOST_START_OFFSET
        traveled = total - (self.ghost.y - GHOST_START_OFFSET)
        return max(0.0, min(1.0, traveled / total)) if total > 0 else 1.0

    def get_viewport(self):
        """Return the visible slice of the course (VIEWPORT_HEIGHT rows centered on ghost)."""
        half = VIEWPORT_HEIGHT // 2
        top = max(0, self.ghost.y - half)
        bottom = min(self.height, top + VIEWPORT_HEIGHT)
        if bottom - top < VIEWPORT_HEIGHT:
            top = max(0, bottom - VIEWPORT_HEIGHT)

        rows = []
        for y in range(top, bottom):
            rows.append(self.grid[y])
        return {
            "rows": rows,
            "top_y": top,
            "width": self.width,
            "height": len(rows),
        }

    def get_state(self):
        state = {
            "ghost": self.ghost.to_dict(),
            "viewport": self.get_viewport(),
            "progress": round(self.progress() * 100),
            "tick": self.tick_count,
            "damage_cooldown": self.damage_cooldown > 0,
            "level_id": self.level_id,
            "level_name": self.level_name,
            "mode": self.mode,
        }
        if self.mode == "roles":
            state["brake_active"] = self.brake_active > 0
            state["brake_cooldown"] = self.brake_cooldown_remaining > 0
            state["shield_active"] = self.shield_active > 0
            state["dash_charges"] = dict(self.dash_charges)
            state["shield_charges"] = dict(self.shield_charges)
        return state

    def living_players(self):
        return [p for p in self.players if p.alive]
