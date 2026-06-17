# Bidding War — Integration Test Report

**Date:** 2026-06-10 17:43:54
**Game:** bidding_war  |  **Players:** 4
**Elapsed:** 0.44s

---

## Layer 1: Game Logic

### Import game modules [PASS]

Player, Phase, BiddingWarGame, WEAPONS, VEHICLES imported

### Game init state [PASS]

4 players, 6 rounds, 1 dud, valid weapon cards

### Start round [PASS]

Round incremented, card set, players reset

### Insider selection [PASS]

Selected Diana as Insider

### Resolve bids: winner gets weapon [PASS]

Bob wins, weapon in inventory

### Dud weapon goes to inventory [PASS]

Dud in inventory, is_real=False

### Auction complete (not game over) [PASS]

auction_complete=True, game_over=False

### Vehicle selection [PASS]

Vehicles set, invalid rejected

### Battle init [PASS]

Arena, vehicles, spawns correct

### Movement + tick [PASS]

Player moves right

### Projectile hit [PASS]

Rocket hits, armor reduces to 24 dmg

### Dud weapon backfire [PASS]

20 self-damage, DUD! explosion

### Shield blocks damage [PASS]

Shield absorbs hit, hp unchanged

### Mine trigger [PASS]

Mine placed, triggered on step

### EMP stun [PASS]

EMP stuns nearby Bob

### Battle end: last standing [PASS]

Alice wins

### Battle end: timer [PASS]

Alice wins with 80hp vs 50hp

### Pea shooter unlimited [PASS]

Fires 5x, no limit

### get_battle_state [PASS]

State has arena, players, projectiles, time_left

## Layer 2: Session Loop

### Import session modules [PASS]

GameSession imported

### card_reveal_phase: sends screens [PASS]

TV gets CARD_REVEAL with weapon_name

### handle_player_message: all types [PASS]

claim, bid, vehicle all routed correctly

### Full game loop: auction → vehicle → battle [PASS]

Game completed, winner: Alice

---

## Summary

| Layer | Test | Status | Notes |
|-------|------|--------|-------|
| Layer 1: Game Logic | Import game modules | PASS | Player, Phase, BiddingWarGame, WEAPONS, VEHICLES imported |
| Layer 1: Game Logic | Game init state | PASS | 4 players, 6 rounds, 1 dud, valid weapon cards |
| Layer 1: Game Logic | Start round | PASS | Round incremented, card set, players reset |
| Layer 1: Game Logic | Insider selection | PASS | Selected Diana as Insider |
| Layer 1: Game Logic | Resolve bids: winner gets weapon | PASS | Bob wins, weapon in inventory |
| Layer 1: Game Logic | Dud weapon goes to inventory | PASS | Dud in inventory, is_real=False |
| Layer 1: Game Logic | Auction complete (not game over) | PASS | auction_complete=True, game_over=False |
| Layer 1: Game Logic | Vehicle selection | PASS | Vehicles set, invalid rejected |
| Layer 1: Game Logic | Battle init | PASS | Arena, vehicles, spawns correct |
| Layer 1: Game Logic | Movement + tick | PASS | Player moves right |
| Layer 1: Game Logic | Projectile hit | PASS | Rocket hits, armor reduces to 24 dmg |
| Layer 1: Game Logic | Dud weapon backfire | PASS | 20 self-damage, DUD! explosion |
| Layer 1: Game Logic | Shield blocks damage | PASS | Shield absorbs hit, hp unchanged |
| Layer 1: Game Logic | Mine trigger | PASS | Mine placed, triggered on step |
| Layer 1: Game Logic | EMP stun | PASS | EMP stuns nearby Bob |
| Layer 1: Game Logic | Battle end: last standing | PASS | Alice wins |
| Layer 1: Game Logic | Battle end: timer | PASS | Alice wins with 80hp vs 50hp |
| Layer 1: Game Logic | Pea shooter unlimited | PASS | Fires 5x, no limit |
| Layer 1: Game Logic | get_battle_state | PASS | State has arena, players, projectiles, time_left |
| Layer 2: Session Loop | Import session modules | PASS | GameSession imported |
| Layer 2: Session Loop | card_reveal_phase: sends screens | PASS | TV gets CARD_REVEAL with weapon_name |
| Layer 2: Session Loop | handle_player_message: all types | PASS | claim, bid, vehicle all routed correctly |
| Layer 2: Session Loop | Full game loop: auction → vehicle → battle | PASS | Game completed, winner: Alice |

**Totals:** 23 passed, 0 failed