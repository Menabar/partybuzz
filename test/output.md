# Corrupt A Vegan — Integration Test Report

**Date:** 2026-06-10 17:43:46
**Game:** corrupt_a_vegan  |  **Players:** 4
**Elapsed:** 6.26s

---

## Layer 1: Game Logic

### Import game modules [PASS]

Player, Phase, CorruptAVeganGame imported

### Game init state [PASS]

4 players, phase=LOBBY, round=1, votes={}, game_over=False

```
phase=LOBBY (expect LOBBY)
players=4 (expect 4)
round=1 (expect 1)
votes={} (expect {})
game_over=False (expect False)
```

### Role assignment [PASS]

1 omnivore + 3 unique roles from roles.json

```
Alice: role_key=LACTOSE_INTOLERANT, name=Lactose Intolerant
Bob: role_key=DETOX, name=Detox
Charlie: role_key=OMNIVORE, name=Omnivore
Diana: role_key=VEGAN, name=Vegan
Omnivore count: 1 (expect 1)
Non-omnivore roles: ['LACTOSE_INTOLERANT', 'DETOX', 'VEGAN']
```

### Voting: majority elimination [PASS]

Bob eliminated (3 of 4 votes)

```
Votes: {'p1': 'p2', 'p2': 'p3', 'p3': 'p2', 'p4': 'p2'}
all_votes_in: True
Victim: Bob (id=p2, alive=False)
```

### Voting: can_vote edge cases [PASS]

Self-vote, wrong phase, dead voter/target all rejected

```
Self-vote: can_vote=False (expect False)
Wrong phase (LOBBY): can_vote=False (expect False)
Dead voter: can_vote=False (expect False)
Dead target: can_vote=False (expect False)
Valid vote: can_vote=True (expect True)
```

### End condition: townspeople win [PASS]

Omnivore eliminated → townspeople win

```
Killed omnivore: Diana
game_over=True, winner=townspeople
```

### End condition: omnivores win [PASS]

Omnivore count >= townspeople → omnivores win

```
Killed: Alice, Bob
Living: [('Charlie', 'PESCATARIAN'), ('Diana', 'OMNIVORE')]
game_over=True, winner=omnivores
```

### End condition: game continues [PASS]

1 omni vs 2 town → game not over

```
Killed: Bob
Living: omni=1, town=2
game_over=False, winner=None
```

## Layer 2: Session Loop

### role_reveal_phase: assign + send roles [PASS]

Assigned roles, sent 4 role cards + 1 TV phase message

```
manager.send call count: 5
  → send(p1, type=screen)
  → send(p2, type=screen)
  → send(p3, type=screen)
  → send(p4, type=screen)
  → send(tv, type=phase)
Phase after: VOTING
```

### voting_phase: full vote cycle [PASS]

Votes collected, victim determined, phase→RESULTS

```
Votes injected: p1→p2, p2→p3, p3→p2, p4→p2
Phase after voting: RESULTS
TV phase messages: 1
Player voting screens: 4
Victim: Bob (id=p2)
```

### results_phase: broadcast + end check [PASS]

Elimination broadcast to TV + players, end conditions checked

```
TV vote_result: eliminated=Bob
Result screens sent: 4
game_over=False, winner=None
round=2, phase=VOTING
```

### end_phase: broadcast game_end [PASS]

Game end with winner + full role reveal broadcast

```
TV game_end: winner=townspeople, players=4
  Alice: Gluten Free (GLUTEN_FREE)
  Bob: Omnivore (OMNIVORE)
  Charlie: Clean Eater (CLEAN_EATER)
  Diana: Raw Vegan (RAW_VEGAN)
End screens sent: 4
```

### Full game loop: start → end [PASS]

Game completed in 2 rounds, winner: townspeople

```
Round 1: 4 alive, votes injected
Round 2: 3 alive, votes injected
Game over: True
Winner: townspeople
Rounds played: 2
  Alice: Nut Free (NUT_FREE) - dead
  Bob: Omnivore (OMNIVORE) - dead
  Charlie: Vegetarian (VEGETARIAN) - alive
  Diana: Paleo (PALEO) - alive
```

## Layer 3: WebSocket Integration

### Import server modules [PASS]

FastAPI, routers, phone_ui, connection_manager imported

### TV connect: receive game code [PASS]

Got code 'FR75' (4 chars)

```
Received: {'type': 'game_code', 'code': 'FR75'}
```

### start_game with no players: TV gets error [PASS]

TV received: No players have joined yet.

### Phone join + TV player_joined/player_left [PASS]

Player p1 joined, TV notified on join and disconnect

### Invalid code: error screen [PASS]

Phone with wrong code got error screen

### MIN_PLAYERS: start blocked with 1 player [PASS]

TV received: Need at least 3 players to start.

### Reconnect: same token restores id + name [PASS]

Player p1 ('Zed') restored after disconnect

### TV reconnect: lobby state replayed [PASS]

Reconnected TV received player roster without new joins

---

## Summary

| Layer | Test | Status | Notes |
|-------|------|--------|-------|
| Layer 1: Game Logic | Import game modules | PASS | Player, Phase, CorruptAVeganGame imported |
| Layer 1: Game Logic | Game init state | PASS | 4 players, phase=LOBBY, round=1, votes={}, game_over=False |
| Layer 1: Game Logic | Role assignment | PASS | 1 omnivore + 3 unique roles from roles.json |
| Layer 1: Game Logic | Voting: majority elimination | PASS | Bob eliminated (3 of 4 votes) |
| Layer 1: Game Logic | Voting: can_vote edge cases | PASS | Self-vote, wrong phase, dead voter/target all rejected |
| Layer 1: Game Logic | End condition: townspeople win | PASS | Omnivore eliminated → townspeople win |
| Layer 1: Game Logic | End condition: omnivores win | PASS | Omnivore count >= townspeople → omnivores win |
| Layer 1: Game Logic | End condition: game continues | PASS | 1 omni vs 2 town → game not over |
| Layer 2: Session Loop | role_reveal_phase: assign + send roles | PASS | Assigned roles, sent 4 role cards + 1 TV phase message |
| Layer 2: Session Loop | voting_phase: full vote cycle | PASS | Votes collected, victim determined, phase→RESULTS |
| Layer 2: Session Loop | results_phase: broadcast + end check | PASS | Elimination broadcast to TV + players, end conditions checked |
| Layer 2: Session Loop | end_phase: broadcast game_end | PASS | Game end with winner + full role reveal broadcast |
| Layer 2: Session Loop | Full game loop: start → end | PASS | Game completed in 2 rounds, winner: townspeople |
| Layer 3: WebSocket Integration | Import server modules | PASS | FastAPI, routers, phone_ui, connection_manager imported |
| Layer 3: WebSocket Integration | TV connect: receive game code | PASS | Got code 'FR75' (4 chars) |
| Layer 3: WebSocket Integration | start_game with no players: TV gets error | PASS | TV received: No players have joined yet. |
| Layer 3: WebSocket Integration | Phone join + TV player_joined/player_left | PASS | Player p1 joined, TV notified on join and disconnect |
| Layer 3: WebSocket Integration | Invalid code: error screen | PASS | Phone with wrong code got error screen |
| Layer 3: WebSocket Integration | MIN_PLAYERS: start blocked with 1 player | PASS | TV received: Need at least 3 players to start. |
| Layer 3: WebSocket Integration | Reconnect: same token restores id + name | PASS | Player p1 ('Zed') restored after disconnect |
| Layer 3: WebSocket Integration | TV reconnect: lobby state replayed | PASS | Reconnected TV received player roster without new joins |

**Totals:** 21 passed, 0 failed