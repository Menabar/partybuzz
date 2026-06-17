import random
import time
import math
from .models import Phase

# --- Weapon Catalog ---

WEAPONS = {
    "rocket":      {"name": "Rocket",        "face_value": 25, "damage": 30, "range": 8,  "type": "projectile", "emoji": "🚀"},
    "homing":      {"name": "Homing Missile", "face_value": 35, "damage": 25, "range": 6,  "type": "homing",     "emoji": "🎯"},
    "shotgun":     {"name": "Shotgun Blast",  "face_value": 20, "damage": 15, "range": 3,  "type": "shotgun",    "emoji": "💥"},
    "mine":        {"name": "Land Mine",      "face_value": 30, "damage": 40, "range": 0,  "type": "mine",       "emoji": "💣"},
    "shield":      {"name": "Shield",         "face_value": 25, "damage": 0,  "range": 0,  "type": "shield",     "emoji": "🛡️"},
    "repair":      {"name": "Repair Kit",     "face_value": 15, "damage": 0,  "range": 0,  "type": "repair",     "emoji": "🔧", "heal": 40},
    "emp":         {"name": "EMP Pulse",      "face_value": 40, "damage": 0,  "range": 4,  "type": "emp",        "emoji": "⚡"},
    "mega_cannon": {"name": "Mega Cannon",    "face_value": 50, "damage": 60, "range": 15, "type": "projectile", "emoji": "☄️"},
}

DUD_MAP = {
    "rocket": {"name": "Rocket",  "face_value": 25, "type": "backfire", "self_damage": 20, "appears_as": "rocket", "emoji": "🚀"},
    "shield": {"name": "Shield",  "face_value": 25, "type": "backfire", "self_damage": 10, "appears_as": "shield", "emoji": "🛡️"},
}

PEA_SHOOTER = {"name": "Pea Shooter", "damage": 10, "range": 5, "type": "projectile", "unlimited": True, "emoji": "🔫"}

VEHICLES = {
    "tank":     {"hp": 120, "speed": "normal", "passive": "armor",  "damage_mult": 0.8,  "desc": "Takes 20% less damage"},
    "buggy":    {"hp": 80,  "speed": "fast",   "passive": "range",  "range_bonus": 2,    "desc": "Weapon range +2 tiles"},
    "mech":     {"hp": 100, "speed": "normal", "passive": "damage", "damage_bonus": 10,  "desc": "Weapons deal +10 damage"},
    "fortress": {"hp": 150, "speed": "slow",   "passive": "regen",  "regen_rate": 2,     "desc": "Auto-heals 2 HP/sec"},
}

VEHICLE_EMOJIS = {"tank": "🔰", "buggy": "🏎️", "mech": "🤖", "fortress": "🏰"}

# --- Arena ---

ARENA_TEMPLATE = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,0,0,2,0,0,0,0,0,2,0,0,0,1],
    [1,0,0,1,1,0,0,0,0,0,1,1,0,0,1],
    [1,0,2,1,0,0,0,0,0,0,0,1,2,0,1],
    [1,0,0,0,0,0,2,0,2,0,0,0,0,0,1],
    [1,0,0,0,0,2,1,1,1,2,0,0,0,0,1],
    [1,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
    [1,0,0,0,0,2,1,1,1,2,0,0,0,0,1],
    [1,0,0,0,0,0,2,0,2,0,0,0,0,0,1],
    [1,0,2,1,0,0,0,0,0,0,0,1,2,0,1],
    [1,0,0,1,1,0,0,0,0,0,1,1,0,0,1],
    [1,0,0,0,2,0,0,0,0,0,2,0,0,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

TILE_EMPTY = 0
TILE_WALL = 1
TILE_CRATE = 2
CRATE_HP = 25

ARENA_WIDTH = 15
ARENA_HEIGHT = 15

SPAWN_POSITIONS = [(1, 1), (13, 1), (1, 13), (13, 13), (7, 1), (7, 13), (1, 7), (13, 7)]

DIRECTION_DELTAS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}

BATTLE_DURATION = 60.0
EMP_STUN_DURATION = 3.0


class BiddingWarGame:
    MIN_PLAYERS = 2
    def __init__(self, players, num_rounds=6, num_duds=1):
        self.players = players
        self.num_rounds = num_rounds
        self.phase = Phase.LOBBY
        self.round = 0
        self.game_over = False
        self.winner = None
        self.insider_claim = None
        self.current_card = None
        self.auction_complete = False

        # Generate weapon cards for auction
        available_keys = list(WEAPONS.keys())
        # Pick num_rounds weapons (may repeat if needed)
        if num_rounds <= len(available_keys):
            weapon_keys = random.sample(available_keys, num_rounds)
        else:
            weapon_keys = random.choices(available_keys, k=num_rounds)

        dud_indices = set(random.sample(range(num_rounds), min(num_duds, num_rounds)))
        self.rounds = []
        for i, key in enumerate(weapon_keys):
            if i in dud_indices:
                if key in DUD_MAP:
                    card = DUD_MAP[key].copy()
                else:
                    # Generic backfire for weapons without a specific dud
                    real = WEAPONS[key]
                    card = {
                        "name": real["name"],
                        "face_value": real["face_value"],
                        "type": "backfire",
                        "self_damage": 15,
                        "appears_as": key,
                        "emoji": real["emoji"],
                    }
                card["is_real"] = False
                card["weapon_key"] = key
            else:
                card = WEAPONS[key].copy()
                card["is_real"] = True
                card["weapon_key"] = key
            self.rounds.append(card)

        # Battle state
        self.arena = None
        self.crate_hp = {}
        self.projectiles = []
        self.mines = []
        self.explosions = []
        self.battle_start_time = 0

    # --- Auction Methods ---

    def start_round(self):
        self.round += 1
        self.current_card = self.rounds[self.round - 1]
        self.insider_claim = None
        for p in self.players:
            p.current_bid = None
            p.is_insider = False

    def select_insider(self):
        insider = random.choice(self.players)
        insider.is_insider = True
        return insider

    def get_insider(self):
        return next((p for p in self.players if p.is_insider), None)

    def set_claim(self, player_id, claim):
        insider = self.get_insider()
        if not insider or insider.id != player_id:
            raise ValueError("Only the Insider can make a claim")
        if claim not in ("REAL", "BOMB"):
            raise ValueError("Claim must be 'REAL' or 'BOMB'")
        self.insider_claim = claim

    def place_bid(self, player_id, amount):
        player = next((p for p in self.players if p.id == player_id), None)
        if not player:
            raise ValueError("Unknown player")
        amount = int(amount)
        if amount < 0 or amount > player.coins:
            raise ValueError(f"Bid must be between 0 and {player.coins}")
        player.current_bid = amount

    def all_bids_in(self):
        return all(p.current_bid is not None for p in self.players)

    def resolve_bids(self):
        for p in self.players:
            if p.current_bid is None:
                p.current_bid = 0

        max_bid = max(p.current_bid for p in self.players)
        card = self.current_card

        if max_bid == 0:
            winner = self.get_insider()
            bid_amount = 0
        else:
            top_bidders = [p for p in self.players if p.current_bid == max_bid]
            winner = random.choice(top_bidders)
            bid_amount = winner.current_bid
            winner.coins -= bid_amount

        # Winner collects weapon into inventory
        winner.inventory.append(card)

        return {
            "winner_id": winner.id,
            "winner_name": winner.name,
            "bid": bid_amount,
            "is_real": card["is_real"],
            "weapon_name": card["name"],
            "card_value": card["face_value"],
            "points_change": card["face_value"] if card["is_real"] else -25,
        }

    def check_auction_over(self):
        if self.round >= self.num_rounds:
            self.auction_complete = True

    def get_standings(self):
        return sorted(
            self.players,
            key=lambda p: (len(p.inventory), p.coins),
            reverse=True,
        )

    # --- Vehicle Select ---

    def set_vehicle(self, player_id, vehicle_key):
        if vehicle_key not in VEHICLES:
            raise ValueError(f"Unknown vehicle: {vehicle_key}")
        player = next((p for p in self.players if p.id == player_id), None)
        if not player:
            raise ValueError("Unknown player")
        player.vehicle = vehicle_key

    def all_vehicles_in(self):
        return all(p.vehicle is not None for p in self.players)

    # --- Battle ---

    def init_battle(self):
        self.phase = Phase.BATTLE

        # Deep copy arena
        self.arena = [row[:] for row in ARENA_TEMPLATE]

        # Track crate HP
        self.crate_hp = {}
        for y in range(ARENA_HEIGHT):
            for x in range(ARENA_WIDTH):
                if self.arena[y][x] == TILE_CRATE:
                    self.crate_hp[(x, y)] = CRATE_HP

        # Default vehicles for players who didn't choose
        for p in self.players:
            if p.vehicle is None:
                p.vehicle = "tank"

        # Apply vehicle stats
        for p in self.players:
            v = VEHICLES[p.vehicle]
            p.hp = v["hp"]
            p.max_hp = v["hp"]
            p.alive = True
            p.shield_active = False
            p.stunned_until = 0
            p.speed_counter = 0
            p.weapons_used = 0
            p.direction = None

        # Spawn players
        spawns = SPAWN_POSITIONS[:len(self.players)]
        random.shuffle(spawns)
        for i, p in enumerate(self.players):
            p.x, p.y = spawns[i]

        self.projectiles = []
        self.mines = []
        self.explosions = []
        self.battle_start_time = time.time()
        self.game_over = False

    def set_direction(self, player, direction):
        if direction in DIRECTION_DELTAS:
            player.direction = direction

    def fire_weapon(self, player_id, weapon_index):
        player = next((p for p in self.players if p.id == player_id), None)
        if not player or not player.alive:
            return None

        now = time.time()
        if now < player.stunned_until:
            return {"event": "stunned"}

        # weapon_index == -1 means pea shooter
        if weapon_index == -1:
            weapon = PEA_SHOOTER.copy()
            is_pea = True
        elif 0 <= weapon_index < len(player.inventory):
            weapon = player.inventory[weapon_index]
            if weapon.get("used"):
                return {"event": "already_used"}
            is_pea = False
        else:
            return None

        # Apply vehicle bonuses
        v = VEHICLES[player.vehicle]
        damage = weapon.get("damage", 0)
        wrange = weapon.get("range", 5)

        if v["passive"] == "damage":
            damage += v.get("damage_bonus", 0)
        if v["passive"] == "range":
            wrange += v.get("range_bonus", 0)

        wtype = weapon["type"]

        # Mark weapon as used (unless pea shooter)
        if not is_pea:
            weapon["used"] = True
            player.weapons_used += 1

        # Handle backfire (dud)
        if wtype == "backfire":
            self_damage = weapon.get("self_damage", 15)
            player.hp -= self_damage
            if player.hp <= 0:
                player.hp = 0
                player.alive = False
            self.explosions.append({
                "x": player.x, "y": player.y,
                "type": "dud", "player_name": player.name,
                "ttl": 8,
            })
            return {"event": "dud_fired", "player_id": player.id, "damage": self_damage}

        # Handle shield
        if wtype == "shield":
            player.shield_active = True
            return {"event": "shield_activated", "player_id": player.id}

        # Handle repair
        if wtype == "repair":
            heal = weapon.get("heal", 40)
            player.hp = min(player.hp + heal, player.max_hp)
            return {"event": "repaired", "player_id": player.id, "heal": heal}

        # Handle mine
        if wtype == "mine":
            # Place mine at player's position
            self.mines.append({
                "x": player.x, "y": player.y,
                "damage": damage,
                "owner_id": player.id,
            })
            return {"event": "mine_placed", "player_id": player.id}

        # Handle EMP
        if wtype == "emp":
            emp_range = wrange
            stun_until = now + EMP_STUN_DURATION
            stunned = []
            for other in self.players:
                if other.id == player.id or not other.alive:
                    continue
                dist = abs(other.x - player.x) + abs(other.y - player.y)
                if dist <= emp_range:
                    other.stunned_until = stun_until
                    stunned.append(other.name)
            self.explosions.append({
                "x": player.x, "y": player.y,
                "type": "emp", "radius": emp_range,
                "ttl": 6,
            })
            return {"event": "emp_fired", "player_id": player.id, "stunned": stunned}

        # Handle shotgun (immediate area damage)
        if wtype == "shotgun":
            hit_players = []
            srange = wrange
            dx, dy = DIRECTION_DELTAS.get(player.facing, (1, 0))
            for other in self.players:
                if other.id == player.id or not other.alive:
                    continue
                # Check if enemy is in the cone (within range and roughly in facing direction)
                ox, oy = other.x - player.x, other.y - player.y
                dist = abs(ox) + abs(oy)
                if dist > srange or dist == 0:
                    continue
                # Check if within 1 tile of the firing line
                if dx != 0:
                    if ox * dx > 0 and abs(oy) <= 1:
                        hit_players.append(other)
                elif dy != 0:
                    if oy * dy > 0 and abs(ox) <= 1:
                        hit_players.append(other)

            for other in hit_players:
                self._apply_damage(other, damage)

            self.explosions.append({
                "x": player.x + dx, "y": player.y + dy,
                "type": "shotgun",
                "ttl": 4,
            })
            return {"event": "shotgun_fired", "player_id": player.id, "hits": [p.name for p in hit_players]}

        # Handle projectile / homing
        if wtype in ("projectile", "homing"):
            dx, dy = DIRECTION_DELTAS.get(player.facing, (1, 0))
            proj = {
                "x": player.x + dx,
                "y": player.y + dy,
                "dx": dx,
                "dy": dy,
                "damage": damage,
                "range_left": wrange,
                "owner_id": player.id,
                "type": wtype,
                "emoji": weapon.get("emoji", "•"),
            }
            self.projectiles.append(proj)
            return {"event": "projectile_fired", "player_id": player.id}

        return None

    def _apply_damage(self, target, damage):
        if target.shield_active:
            target.shield_active = False
            return

        v = VEHICLES[target.vehicle]
        if v["passive"] == "armor":
            damage = int(damage * v.get("damage_mult", 1.0))

        target.hp -= damage
        if target.hp <= 0:
            target.hp = 0
            target.alive = False

    def tick(self):
        now = time.time()
        events = []

        # --- Move players ---
        for p in self.players:
            if not p.alive or not p.direction:
                continue
            if now < p.stunned_until:
                continue

            v = VEHICLES[p.vehicle]
            speed = v["speed"]

            # Speed gating
            if speed == "slow":
                p.speed_counter += 1
                if p.speed_counter % 2 != 0:
                    continue
            # "fast" and "normal" move every tick

            dx, dy = DIRECTION_DELTAS[p.direction]
            nx, ny = p.x + dx, p.y + dy
            p.facing = p.direction

            # Boundary check
            if nx < 0 or nx >= ARENA_WIDTH or ny < 0 or ny >= ARENA_HEIGHT:
                continue
            # Wall check
            if self.arena[ny][nx] == TILE_WALL:
                continue
            # Crate check
            if self.arena[ny][nx] == TILE_CRATE:
                continue

            # Player collision check
            occupied = any(
                other.alive and other.id != p.id and other.x == nx and other.y == ny
                for other in self.players
            )
            if occupied:
                continue

            p.x, p.y = nx, ny

            # Fast vehicles move again
            if speed == "fast":
                nx2, ny2 = p.x + dx, p.y + dy
                if (0 <= nx2 < ARENA_WIDTH and 0 <= ny2 < ARENA_HEIGHT
                        and self.arena[ny2][nx2] == TILE_EMPTY
                        and not any(o.alive and o.id != p.id and o.x == nx2 and o.y == ny2 for o in self.players)):
                    p.x, p.y = nx2, ny2

        # --- Check mines ---
        for mine in self.mines[:]:
            for p in self.players:
                if not p.alive:
                    continue
                if p.id == mine["owner_id"]:
                    continue
                if p.x == mine["x"] and p.y == mine["y"]:
                    self._apply_damage(p, mine["damage"])
                    self.explosions.append({
                        "x": mine["x"], "y": mine["y"],
                        "type": "mine_explosion",
                        "ttl": 6,
                    })
                    self.mines.remove(mine)
                    events.append({"event": "mine_triggered", "player_id": p.id})
                    break

        # --- Move projectiles ---
        for proj in self.projectiles[:]:
            # Homing: recalculate direction toward nearest enemy
            if proj["type"] == "homing":
                nearest = None
                nearest_dist = float("inf")
                for p in self.players:
                    if not p.alive or p.id == proj["owner_id"]:
                        continue
                    dist = abs(p.x - proj["x"]) + abs(p.y - proj["y"])
                    if dist < nearest_dist:
                        nearest_dist = dist
                        nearest = p
                if nearest:
                    dx = nearest.x - proj["x"]
                    dy = nearest.y - proj["y"]
                    # Move toward target (prefer axis with larger distance)
                    if abs(dx) >= abs(dy):
                        proj["dx"] = 1 if dx > 0 else -1
                        proj["dy"] = 0
                    else:
                        proj["dx"] = 0
                        proj["dy"] = 1 if dy > 0 else -1

            proj["x"] += proj["dx"]
            proj["y"] += proj["dy"]
            proj["range_left"] -= 1

            # Out of bounds or range
            if (proj["x"] < 0 or proj["x"] >= ARENA_WIDTH
                    or proj["y"] < 0 or proj["y"] >= ARENA_HEIGHT
                    or proj["range_left"] <= 0):
                self.projectiles.remove(proj)
                continue

            # Wall hit
            if self.arena[proj["y"]][proj["x"]] == TILE_WALL:
                self.projectiles.remove(proj)
                continue

            # Crate hit
            if self.arena[proj["y"]][proj["x"]] == TILE_CRATE:
                key = (proj["x"], proj["y"])
                if key in self.crate_hp:
                    self.crate_hp[key] -= proj["damage"]
                    if self.crate_hp[key] <= 0:
                        self.arena[proj["y"]][proj["x"]] = TILE_EMPTY
                        del self.crate_hp[key]
                        self.explosions.append({
                            "x": proj["x"], "y": proj["y"],
                            "type": "crate_destroyed",
                            "ttl": 4,
                        })
                self.projectiles.remove(proj)
                continue

            # Player hit
            for p in self.players:
                if not p.alive or p.id == proj["owner_id"]:
                    continue
                if p.x == proj["x"] and p.y == proj["y"]:
                    self._apply_damage(p, proj["damage"])
                    self.explosions.append({
                        "x": p.x, "y": p.y,
                        "type": "hit",
                        "ttl": 4,
                    })
                    if proj in self.projectiles:
                        self.projectiles.remove(proj)
                    events.append({"event": "player_hit", "target_id": p.id, "damage": proj["damage"]})
                    break

        # --- Fortress regen ---
        for p in self.players:
            if p.alive and p.vehicle == "fortress":
                regen = VEHICLES["fortress"]["regen_rate"]
                # regen_rate is per second, ticks are 150ms
                p.hp = min(p.hp + regen * 0.15, p.max_hp)

        # --- Decay explosions ---
        for exp in self.explosions[:]:
            exp["ttl"] -= 1
            if exp["ttl"] <= 0:
                self.explosions.remove(exp)

        return events

    def time_left(self):
        elapsed = time.time() - self.battle_start_time
        return max(0, BATTLE_DURATION - elapsed)

    def check_battle_over(self):
        alive_players = [p for p in self.players if p.alive]

        if len(alive_players) <= 1:
            self.game_over = True
            if alive_players:
                self.winner = alive_players[0].name
            else:
                self.winner = "Nobody"
            self.phase = Phase.END
            return

        if self.time_left() <= 0:
            self.game_over = True
            # Most HP wins, tiebreak by weapons used, then coins
            sorted_players = sorted(
                alive_players,
                key=lambda p: (p.hp, p.weapons_used, p.coins),
                reverse=True,
            )
            self.winner = sorted_players[0].name
            self.phase = Phase.END

    def get_battle_state(self):
        players_data = []
        for p in self.players:
            players_data.append({
                "id": p.id,
                "name": p.name,
                "avatar": p.avatar,
                "x": p.x,
                "y": p.y,
                "facing": p.facing,
                "hp": round(p.hp),
                "max_hp": p.max_hp,
                "alive": p.alive,
                "vehicle": p.vehicle,
                "shield": p.shield_active,
                "stunned": time.time() < p.stunned_until,
            })

        return {
            "arena": self.arena,
            "players": players_data,
            "projectiles": [
                {"x": pr["x"], "y": pr["y"], "emoji": pr.get("emoji", "•")}
                for pr in self.projectiles
            ],
            "mines_count": len(self.mines),
            "explosions": [
                {"x": e["x"], "y": e["y"], "type": e["type"],
                 "player_name": e.get("player_name", "")}
                for e in self.explosions
            ],
            "time_left": round(self.time_left(), 1),
        }
