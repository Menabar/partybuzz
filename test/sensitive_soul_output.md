# Sensitive Soul — Integration Test Report

**Date:** 2026-03-08 22:35:33
**Game:** sensitive_soul
**Elapsed:** 0.09s

---

## Layer 1: Game Logic

### Import modules [PASS]

All modules imported successfully

### load_level: classic [PASS]

Loaded classic: 76 rows

```
id=classic
name=Classic Course
width=11
grid rows=76
```

### load_level: unknown ID raises error [PASS]

FileNotFoundError raised for nonexistent level

### list_levels: returns all presets [PASS]

Found 4 levels: ['branches', 'classic', 'easy', 'gauntlet']

```
Available levels: ['branches', 'classic', 'easy', 'gauntlet']
```

### parse_level: gauntlet with physics overrides [PASS]

Physics overrides applied, defaults preserved

```
width=11
grid height=50
ghost_max_hp=8
scroll_interval=4
```

### parse_level: rejects invalid grid [PASS]

ValueError raised for mismatched row width

```
Error: Level must have a 'width' >= 3
```

### generate_level: easy [PASS]

Generated 40x11 course

```
difficulty=easy
grid=40 rows x 11 cols
id=generated_easy_42
physics hp=15, scroll=8
```

### generate_level: medium [PASS]

Generated 40x11 course

```
difficulty=medium
grid=40 rows x 11 cols
id=generated_medium_42
physics hp=10, scroll=6
```

### generate_level: hard [PASS]

Generated 40x11 course

```
difficulty=hard
grid=40 rows x 11 cols
id=generated_hard_42
physics hp=8, scroll=4
```

### generate_level: extreme [PASS]

Generated 40x11 course

```
difficulty=extreme
grid=40 rows x 11 cols
id=generated_extreme_42
physics hp=6, scroll=3
```

### generate_level: seed reproducibility [PASS]

Same seed = same grid, different seed = different grid

### Game init: default level (classic) [PASS]

Classic level loaded with default physics

```
level_id=classic
grid size=76x11
ghost pos=(5.5, 71)
ghost hp=10/10
```

### Game init: gauntlet with physics overrides [PASS]

Gauntlet physics applied correctly

```
level_id=gauntlet
ghost hp=8/8 (expect 8)
scroll_interval=4 (expect 4)
wall_damage=2 (expect 2)
```

### Ghost start position: varies with grid height [PASS]

Ghost at y=20 for 25-row grid

```
Grid height=25, ghost.y=20, expected=20
```

### get_tile: correct tile lookups [PASS]

Finish, wall, and OOB tiles all correct

### tick: collision with custom level grid [PASS]

Ticked 10 times, ghost at y=1, hp=4

```
Ghost start: (2.5, 6)
HP: 5
scroll_interval: 2
Event: {'event': 'scrolled', 'y': 5}
Event: {'event': 'wall_hit', 'hp': 4}
Event: {'event': 'scrolled', 'y': 4}
Event: {'event': 'scrolled', 'y': 3}
Event: {'event': 'scrolled', 'y': 2}
Event: {'event': 'scrolled', 'y': 1}
After 10 ticks: ghost.y=1, hp=4
```

### get_state: includes level info [PASS]

State includes level_id and level_name

```
level_id=classic, level_name=Classic Course
```

### generate_level: center column navigable [PASS]

Center column is clear in generated level

```
Center column blocked tiles: 0/51
```

## Layer 1b: Roles

### Role enum: all 5 values [PASS]

PUSH_LEFT, PUSH_RIGHT, BRAKE, DASH, SHIELD

```
Roles: ['push_left', 'push_right', 'brake', 'dash', 'shield']
```

### assign_roles: distributes to all players [PASS]

All 4 players got roles, includes left + right

```
Alice: dash
Bob: push_left
Charlie: brake
Diana: push_right
```

### assign_roles: 2 players get left + right [PASS]

2 players → push_left + push_right

```
Roles: ['push_left', 'push_right']
```

### Classic mode: any player, any direction [PASS]

All nudges accepted in classic mode

```
All nudges accepted: True, True, True
```

### Roles mode: enforces role-based nudge [PASS]

Wrong-role nudges rejected, correct ones accepted

```
Pending nudges: 2 (expect 2)
```

### activate_brake: pauses auto-scroll [PASS]

Ghost didn't scroll while brake was active

```
Ghost y before=71, after=71, brake_active was set
```

### activate_brake: respects cooldown [PASS]

Second brake rejected during active/cooldown

```
Cooldown remaining: 44
```

### activate_dash: moves ghost forward 3 rows [PASS]

Ghost jumped 3 rows, charge consumed

```
Ghost moved from y=71 to y=68, charges=2
```

### activate_dash: limited charges [PASS]

Dash rejected when no charges remain

```
1 charge used, second dash rejected
```

### activate_shield: absorbs next hit [PASS]

Shield absorbed wall hit, HP unchanged

```
HP before=10, after=10
```

### activate_shield: limited charges [PASS]

Shield rejected when no charges remain

```
1 charge used, second shield rejected
```

### Wrong role: abilities rejected [PASS]

PUSH_LEFT player can't use brake/dash/shield

### Player.to_dict: includes role [PASS]

None when unset, value string when set

### get_state: includes mode + abilities [PASS]

State includes mode and ability status

```
mode=roles, has ability keys
```

## Layer 2: Session Loop

### Import session modules [PASS]

GameSession imported

### Session: creates game with specified level [PASS]

Gauntlet level loaded via session constructor

```
level_id=gauntlet, hp=8
```

### Session: defaults to classic level [PASS]

No level_id → classic loaded

```
level_id=classic
```

### Full game loop: short level → win [PASS]

Game completed with win on short level

```
Game over: True
Winner: players
Progress: 100%
Ghost pos: (3.2, 0)
```

---

## Summary

| Layer | Test | Status | Notes |
|-------|------|--------|-------|
| Layer 1: Game Logic | Import modules | PASS | All modules imported successfully |
| Layer 1: Game Logic | load_level: classic | PASS | Loaded classic: 76 rows |
| Layer 1: Game Logic | load_level: unknown ID raises error | PASS | FileNotFoundError raised for nonexistent level |
| Layer 1: Game Logic | list_levels: returns all presets | PASS | Found 4 levels: ['branches', 'classic', 'easy', 'gauntlet'] |
| Layer 1: Game Logic | parse_level: gauntlet with physics overrides | PASS | Physics overrides applied, defaults preserved |
| Layer 1: Game Logic | parse_level: rejects invalid grid | PASS | ValueError raised for mismatched row width |
| Layer 1: Game Logic | generate_level: easy | PASS | Generated 40x11 course |
| Layer 1: Game Logic | generate_level: medium | PASS | Generated 40x11 course |
| Layer 1: Game Logic | generate_level: hard | PASS | Generated 40x11 course |
| Layer 1: Game Logic | generate_level: extreme | PASS | Generated 40x11 course |
| Layer 1: Game Logic | generate_level: seed reproducibility | PASS | Same seed = same grid, different seed = different grid |
| Layer 1: Game Logic | Game init: default level (classic) | PASS | Classic level loaded with default physics |
| Layer 1: Game Logic | Game init: gauntlet with physics overrides | PASS | Gauntlet physics applied correctly |
| Layer 1: Game Logic | Ghost start position: varies with grid height | PASS | Ghost at y=20 for 25-row grid |
| Layer 1: Game Logic | get_tile: correct tile lookups | PASS | Finish, wall, and OOB tiles all correct |
| Layer 1: Game Logic | tick: collision with custom level grid | PASS | Ticked 10 times, ghost at y=1, hp=4 |
| Layer 1: Game Logic | get_state: includes level info | PASS | State includes level_id and level_name |
| Layer 1: Game Logic | generate_level: center column navigable | PASS | Center column is clear in generated level |
| Layer 1b: Roles | Role enum: all 5 values | PASS | PUSH_LEFT, PUSH_RIGHT, BRAKE, DASH, SHIELD |
| Layer 1b: Roles | assign_roles: distributes to all players | PASS | All 4 players got roles, includes left + right |
| Layer 1b: Roles | assign_roles: 2 players get left + right | PASS | 2 players → push_left + push_right |
| Layer 1b: Roles | Classic mode: any player, any direction | PASS | All nudges accepted in classic mode |
| Layer 1b: Roles | Roles mode: enforces role-based nudge | PASS | Wrong-role nudges rejected, correct ones accepted |
| Layer 1b: Roles | activate_brake: pauses auto-scroll | PASS | Ghost didn't scroll while brake was active |
| Layer 1b: Roles | activate_brake: respects cooldown | PASS | Second brake rejected during active/cooldown |
| Layer 1b: Roles | activate_dash: moves ghost forward 3 rows | PASS | Ghost jumped 3 rows, charge consumed |
| Layer 1b: Roles | activate_dash: limited charges | PASS | Dash rejected when no charges remain |
| Layer 1b: Roles | activate_shield: absorbs next hit | PASS | Shield absorbed wall hit, HP unchanged |
| Layer 1b: Roles | activate_shield: limited charges | PASS | Shield rejected when no charges remain |
| Layer 1b: Roles | Wrong role: abilities rejected | PASS | PUSH_LEFT player can't use brake/dash/shield |
| Layer 1b: Roles | Player.to_dict: includes role | PASS | None when unset, value string when set |
| Layer 1b: Roles | get_state: includes mode + abilities | PASS | State includes mode and ability status |
| Layer 2: Session Loop | Import session modules | PASS | GameSession imported |
| Layer 2: Session Loop | Session: creates game with specified level | PASS | Gauntlet level loaded via session constructor |
| Layer 2: Session Loop | Session: defaults to classic level | PASS | No level_id → classic loaded |
| Layer 2: Session Loop | Full game loop: short level → win | PASS | Game completed with win on short level |

**Totals:** 36 passed, 0 failed