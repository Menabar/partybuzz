# Air Hockey

## Concept
A top-down view of an air hockey table where two AI-controlled paddles rally a puck back and forth endlessly. The paddles track the puck with slight imperfection, creating natural-looking rallies with occasional goals. The scene is a casual, mesmerizing physics toy to watch.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural (top-down view, all elements are circles and rectangles)

### Godot / Runtime (Procedural)
- Puck physics simulation (velocity, wall bouncing with angle reflection, paddle collision with deflection angles)
- AI paddle movement (tracks puck position with configurable reaction delay and random offset for imperfection)
- Goal detection when puck enters goal slot, with goal glow effect
- Goal flash effect (brief screen flash on score)
- Puck speed capping after paddle hits to prevent runaway velocity
- Air-table surface dot grid pattern with sweeping light shimmer
- Puck motion trail (fading ghost positions)
- Paddle and puck drop shadows for raised 3D appearance
- Paddle grip rings (inner circle detail)
- Double-line raised rail border
- Color-coded score display and goal zone glow

## Behavior & Variation
Two AI paddles rally the puck continuously. Each paddle tracks the puck's position with a slight delay and a small random offset so they do not play perfectly — they sometimes miss, creating goals. The puck bounces off side rails at reflection angles and deflects off paddles based on hit position. Puck speed is capped after each paddle hit to keep rallies visible and readable. When a goal is scored, a brief flash effect plays and the score updates. The score resets every 10 goals to keep the display casual and prevent lopsided numbers. After a goal, the puck respawns at center with a new random direction.

## Key Parameters

| Parameter | Description |
|-----------|-------------|
| `seed` | RNG seed for AI imperfection and puck respawn angles |
| `table_width` | Width of the playing surface |
| `table_height` | Height of the playing surface |
| `paddle_radius` | Radius of each paddle striker |
| `puck_radius` | Radius of the puck |
| `puck_speed` | Base puck speed and speed cap after hits |
| `ai_reaction_delay` | Delay in seconds before paddles respond to puck movement |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — top-down view is all circles and rectangles)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
