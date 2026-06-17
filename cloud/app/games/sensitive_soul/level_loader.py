"""
Level loader for Sensitive Soul.

Supports loading preset JSON levels, listing available levels,
procedural generation, and validation.
"""

import json
import random
from pathlib import Path

from .models import TILE_EMPTY, TILE_WALL, TILE_HAZARD, TILE_FINISH

LEVELS_DIR = Path(__file__).parent / "levels"

# Default physics constants (used when level doesn't specify overrides)
DEFAULT_PHYSICS = {
    "ghost_max_hp": 10,
    "wobble_freq": 0.15,
    "wobble_amp": 0.25,
    "nudge_strength": 0.35,
    "scroll_interval": 6,
    "wall_damage": 1,
    "hazard_damage": 2,
}

# Difficulty presets for procedural generation
DIFFICULTY_PRESETS = {
    "easy": {
        "obstacle_density": 0.08,
        "hazard_ratio": 0.1,
        "narrow_chance": 0.0,
        "physics": {"ghost_max_hp": 15, "scroll_interval": 8, "wobble_amp": 0.15},
    },
    "medium": {
        "obstacle_density": 0.18,
        "hazard_ratio": 0.2,
        "narrow_chance": 0.1,
        "physics": {},
    },
    "hard": {
        "obstacle_density": 0.28,
        "hazard_ratio": 0.3,
        "narrow_chance": 0.2,
        "physics": {"ghost_max_hp": 8, "scroll_interval": 4, "wobble_amp": 0.3},
    },
    "extreme": {
        "obstacle_density": 0.38,
        "hazard_ratio": 0.4,
        "narrow_chance": 0.35,
        "physics": {"ghost_max_hp": 6, "scroll_interval": 3, "wobble_amp": 0.35, "hazard_damage": 3},
    },
}


def load_level(level_id):
    """Load a preset level by ID from the levels/ directory."""
    path = LEVELS_DIR / f"{level_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Level not found: {level_id}")
    with open(path) as f:
        return json.load(f)


def list_levels():
    """Return metadata for all available preset levels."""
    levels = []
    for path in sorted(LEVELS_DIR.glob("*.json")):
        with open(path) as f:
            data = json.load(f)
        levels.append({
            "id": data["id"],
            "name": data["name"],
            "difficulty": data.get("difficulty", "unknown"),
        })
    return levels


def parse_level(data):
    """Validate a level dict and return (grid, width, physics).

    Args:
        data: Level dict with 'grid', 'width', and optional 'physics'.

    Returns:
        (grid, width, physics_dict) where physics_dict has all keys
        filled in from defaults.

    Raises:
        ValueError: If the level data is invalid.
    """
    grid = data.get("grid")
    width = data.get("width")

    if not grid or not isinstance(grid, list):
        raise ValueError("Level must have a 'grid' (list of rows)")
    if not width or not isinstance(width, int) or width < 3:
        raise ValueError("Level must have a 'width' >= 3")

    # Validate grid dimensions and tile values
    valid_tiles = {TILE_EMPTY, TILE_WALL, TILE_HAZARD, TILE_FINISH}
    for i, row in enumerate(grid):
        if len(row) != width:
            raise ValueError(f"Row {i} has {len(row)} tiles, expected {width}")
        for tile in row:
            if tile not in valid_tiles:
                raise ValueError(f"Invalid tile {tile} at row {i}")

    # Build physics dict: defaults + overrides
    physics = dict(DEFAULT_PHYSICS)
    level_physics = data.get("physics", {})
    for key, value in level_physics.items():
        if key in physics:
            physics[key] = value

    return grid, width, physics


def generate_level(difficulty="medium", width=11, length=60, seed=None):
    """Procedurally generate a level dict.

    Args:
        difficulty: One of "easy", "medium", "hard", "extreme"
        width: Course width in tiles (minimum 5)
        length: Total course length in rows (minimum 20)
        seed: Optional random seed for reproducibility

    Returns:
        Level dict compatible with parse_level().
    """
    if difficulty not in DIFFICULTY_PRESETS:
        raise ValueError(f"Unknown difficulty: {difficulty}")
    if width < 5:
        raise ValueError("Width must be at least 5")
    if length < 20:
        raise ValueError("Length must be at least 20")

    preset = DIFFICULTY_PRESETS[difficulty]
    rng = random.Random(seed)

    E, W, H, F = TILE_EMPTY, TILE_WALL, TILE_HAZARD, TILE_FINISH
    inner_width = width - 2  # Excluding side walls

    grid = []

    # Row 0: finish line
    grid.append([F] * width)
    # Rows 1-2: empty buffer after finish (with side walls)
    grid.append([W] + [E] * inner_width + [W])
    grid.append([W] + [E] * inner_width + [W])

    # Generate obstacle rows (rows 3 to length-7)
    # Split into zones: easier at bottom (higher row index), harder at top
    obstacle_rows = length - 9  # Leave room for finish (3) + start zone (6)
    for row_idx in range(obstacle_rows):
        row = [W]  # Left wall

        # Progress through course: 0.0 (near finish/hard end) to 1.0 (near start/easy end)
        progress = row_idx / max(1, obstacle_rows - 1)
        # Difficulty ramps up as progress approaches 0 (near finish)
        local_density = preset["obstacle_density"] * (1.5 - progress * 0.5)

        # Occasional narrowing: add extra wall from sides
        narrow_left = rng.random() < preset["narrow_chance"] * (1 - progress)
        narrow_right = rng.random() < preset["narrow_chance"] * (1 - progress)

        for col in range(inner_width):
            if narrow_left and col == 0:
                row.append(W)
            elif narrow_right and col == inner_width - 1:
                row.append(W)
            elif rng.random() < local_density:
                # Place obstacle: hazard or wall
                if rng.random() < preset["hazard_ratio"]:
                    row.append(H)
                else:
                    row.append(W)
            else:
                row.append(E)

        row.append(W)  # Right wall
        grid.append(row)

    # Start zone: 6 empty rows at the bottom
    for _ in range(5):
        row = [W] + [E] * inner_width + [W]
        grid.append(row)

    # Bottom wall
    grid.append([W] * width)

    # Ensure there's always a navigable path through center
    # Simple guarantee: clear the center column in every obstacle row
    center = width // 2
    for row_idx in range(3, len(grid) - 6):
        if grid[row_idx][center] != F:
            grid[row_idx][center] = E

    return {
        "id": f"generated_{difficulty}_{seed or 'random'}",
        "name": f"Generated ({difficulty.title()})",
        "difficulty": difficulty,
        "width": width,
        "grid": grid,
        "physics": preset["physics"],
    }
