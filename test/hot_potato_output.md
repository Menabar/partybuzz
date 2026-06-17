# Hot Potato — Integration Test Report

**Date:** 2026-03-08 18:22:49
**Game:** hot_potato  |  **Players:** 4
**Elapsed:** 0.73s

---

## Layer 1: Game Logic

### Import game modules [PASS]

Player, Phase, HotPotatoGame imported

### Game init state [PASS]

4 players, phase=LOBBY, default 2 directions, close_gap mode

```
phase=LOBBY (expect LOBBY)
players=4 (expect 4)
round=0 (expect 0)
game_over=False (expect False)
bomb_holder_id=None (expect None)
directions=['left', 'right'] (expect ['left', 'right'])
```

### arrange_circle: unique positions [PASS]

All 4 players got unique positions 0-3

```
Positions: [2, 0, 1, 3]
```

### assign_neighbors: all players get neighbors [PASS]

Each player has a neighbor per direction, no self-neighbors

```
Alice left: Charlie
Alice right: Bob
Bob left: Alice
Bob right: Charlie
Charlie left: Diana
Charlie right: Diana
Diana left: Bob
Diana right: Alice
```

### assign_neighbors: 4 directions [PASS]

All 4 directions assigned for all players

```
Alice: left=Bob, right=Diana, forward=Diana, back=Diana
Bob: left=Charlie, right=Charlie, forward=Charlie, back=Alice
Charlie: left=Diana, right=Alice, forward=Alice, back=Bob
Diana: left=Alice, right=Bob, forward=Bob, back=Charlie
```

### assign_neighbors: skips dead players [PASS]

Dead player excluded from all neighbor assignments

```
Killed: Bob
Alice left: Diana
Alice right: Charlie
Charlie left: Alice
Charlie right: Diana
Diana left: Charlie
Diana right: Alice
```

### start_round: bomb holder + neighbors + timer [PASS]

Round 1 started, Alice has bomb, neighbors assigned

```
round=1 (expect 1)
bomb_holder_id=p1
Bomb holder: Alice
Neighbor map size: 4
round_end_time set: True
```

### attempt_pass: transfers bomb [PASS]

Bomb passed from Alice to Diana (right)

```
Bomb starts with: Alice
Right neighbor: Diana
Pass right: success=True
Bomb now with: Diana
```

### attempt_pass: respects cooldown [PASS]

Pass rejected during cooldown

```
Pass during cooldown: success=False (expect False)
```

### attempt_pass: rejects non-holder [PASS]

Non-bomb-holder cannot pass

```
Non-holder pass: success=False (expect False)
```

### attempt_pass: rejects unconfigured direction [PASS]

'forward' rejected when only left/right configured

```
Pass 'forward' with only left/right configured: success=False (expect False)
```

### attempt_pass: works for all 4 directions [PASS]

left, right, forward, back all work

```
Pass left -> Charlie: success=True
Pass right -> Diana: success=True
Pass forward -> Diana: success=True
Pass back -> Diana: success=True
```

### close_gap: rewires neighbors on elimination [PASS]

Eliminated player removed, neighbors rewired

```
Before: left: ...Diana -> Bob -> Alice
Before: right: ...Diana -> Bob -> Charlie
--- After eliminating Bob ---
After: Alice left: Charlie
After: Alice right: Diana
After: Charlie left: Diana
After: Charlie right: Alice
After: Diana left: Alice
After: Diana right: Charlie
```

### tick: eliminates holder + close_gap [PASS]

Bob eliminated, neighbors rewired, surviving players get 1 point

```
Events: [{'event': 'bomb_exploded', 'victim_id': 'p2', 'victim_name': 'Bob'}]
Bob alive: False (expect False)
Phase: ROUND_END (expect ROUND_END)
Bob in neighbor_map: False (expect False)
Living scores: [('Alice', 1), ('Charlie', 1), ('Diana', 1)]
```

### regenerate mode: reassigns neighbors each round [PASS]

Round 2 regenerated neighbors without dead player

```
Round 2 neighbor_map size: 3 (expect 3)
Alice left: Diana
Alice right: Diana
Charlie left: Alice
Charlie right: Alice
Diana left: Charlie
Diana right: Charlie
```

### check_end_conditions: last player wins [PASS]

Diana is last alive → winner

```
game_over=True, winner=Diana (expect Diana)
```

### check_end_conditions: game continues [PASS]

3 players alive → game not over

```
game_over=False (expect False), 3 alive
```

### Configurable round_duration + pass_cooldown [PASS]

Custom duration=5.0 and cooldown=0.1 applied

```
round_end_time ~= now+5: diff=0.00s
```

### get_state: includes directions [PASS]

State includes configured directions list

```
directions in state: ['left', 'right', 'forward', 'back']
```

### Custom direction names [PASS]

Custom names work, unconfigured rejected

```
Alice north: Diana
Alice south: Charlie
Alice east: Charlie
Bob north: Alice
Bob south: Diana
Bob east: Diana
Charlie north: Bob
Charlie south: Bob
Charlie east: Bob
Diana north: Charlie
Diana south: Alice
Diana east: Alice
Pass 'north': success
Pass 'west' (unconfigured): rejected
```

## Layer 2: Session Loop

### Import session modules [PASS]

GameSession imported

### ready_phase: sends screens + TV [PASS]

Ready screen sent to players, READY phase to TV

```
manager.send call count: 5
TV phase: READY (expect READY)
Phase after: PLAYING (expect PLAYING)
```

### handle_player_message: shake passes bomb [PASS]

Shake message correctly passes bomb to neighbor

```
Bomb with: Alice, right neighbor: Bob
Bomb now with: p2
```

### handle_player_message: rejects non-holder [PASS]

Non-holder shake ignored, bomb unchanged

```
Bomb still with: p1 (expect p1)
```

### Full game loop: start → end [PASS]

Game completed in 3 rounds, winner: Bob

```
Game over: True
Winner: Bob
Rounds played: 3
  Alice: dead, score=1
  Bob: alive, score=3
  Charlie: dead, score=0
  Diana: dead, score=2
```

---

## Summary

| Layer | Test | Status | Notes |
|-------|------|--------|-------|
| Layer 1: Game Logic | Import game modules | PASS | Player, Phase, HotPotatoGame imported |
| Layer 1: Game Logic | Game init state | PASS | 4 players, phase=LOBBY, default 2 directions, close_gap mode |
| Layer 1: Game Logic | arrange_circle: unique positions | PASS | All 4 players got unique positions 0-3 |
| Layer 1: Game Logic | assign_neighbors: all players get neighbors | PASS | Each player has a neighbor per direction, no self-neighbors |
| Layer 1: Game Logic | assign_neighbors: 4 directions | PASS | All 4 directions assigned for all players |
| Layer 1: Game Logic | assign_neighbors: skips dead players | PASS | Dead player excluded from all neighbor assignments |
| Layer 1: Game Logic | start_round: bomb holder + neighbors + timer | PASS | Round 1 started, Alice has bomb, neighbors assigned |
| Layer 1: Game Logic | attempt_pass: transfers bomb | PASS | Bomb passed from Alice to Diana (right) |
| Layer 1: Game Logic | attempt_pass: respects cooldown | PASS | Pass rejected during cooldown |
| Layer 1: Game Logic | attempt_pass: rejects non-holder | PASS | Non-bomb-holder cannot pass |
| Layer 1: Game Logic | attempt_pass: rejects unconfigured direction | PASS | 'forward' rejected when only left/right configured |
| Layer 1: Game Logic | attempt_pass: works for all 4 directions | PASS | left, right, forward, back all work |
| Layer 1: Game Logic | close_gap: rewires neighbors on elimination | PASS | Eliminated player removed, neighbors rewired |
| Layer 1: Game Logic | tick: eliminates holder + close_gap | PASS | Bob eliminated, neighbors rewired, surviving players get 1 point |
| Layer 1: Game Logic | regenerate mode: reassigns neighbors each round | PASS | Round 2 regenerated neighbors without dead player |
| Layer 1: Game Logic | check_end_conditions: last player wins | PASS | Diana is last alive → winner |
| Layer 1: Game Logic | check_end_conditions: game continues | PASS | 3 players alive → game not over |
| Layer 1: Game Logic | Configurable round_duration + pass_cooldown | PASS | Custom duration=5.0 and cooldown=0.1 applied |
| Layer 1: Game Logic | get_state: includes directions | PASS | State includes configured directions list |
| Layer 1: Game Logic | Custom direction names | PASS | Custom names work, unconfigured rejected |
| Layer 2: Session Loop | Import session modules | PASS | GameSession imported |
| Layer 2: Session Loop | ready_phase: sends screens + TV | PASS | Ready screen sent to players, READY phase to TV |
| Layer 2: Session Loop | handle_player_message: shake passes bomb | PASS | Shake message correctly passes bomb to neighbor |
| Layer 2: Session Loop | handle_player_message: rejects non-holder | PASS | Non-holder shake ignored, bomb unchanged |
| Layer 2: Session Loop | Full game loop: start → end | PASS | Game completed in 3 rounds, winner: Bob |

**Totals:** 25 passed, 0 failed