# Parkour

## Concept
An endless runner in the spirit of the Chrome dinosaur game and Subway Surfers — a pixel art character sprints across rooftops, leaping over gaps and obstacles. The AI plays itself, timing jumps automatically with slight imperfection so it occasionally stumbles, recovers, and keeps going. The distance score ticks up in the corner, resetting on a fall.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural pixel art style

### Godot / Runtime (Procedural)
- Side-scrolling cityscape with procedurally generated buildings at varying heights
- Pixel art runner with run cycle and jump/fall/roll animations
- Rooftop obstacles: vents, pipes, satellite dishes, crates (simple geometric shapes)
- Parallax background layers: distant skyline silhouette, mid-ground buildings, foreground rooftops
- Particle dust kicks on landing and when passing obstacles
- Distance counter in top-right corner, retro pixel font

## Behavior & Variation
Buildings scroll continuously from right to left, each with a randomly determined height and width. The runner stays at a fixed X position while the world scrolls past. Gaps between buildings and rooftop obstacles appear at semi-random intervals controlled by the seed. The AI runner jumps automatically — it reads upcoming obstacles and gaps with a slight reaction delay and occasional misjudgment, making it look human. On a missed jump the runner tumbles off-screen, the score resets, and after a brief pause a new runner starts from the left edge. Obstacle variety increases subtly as the distance score climbs. The sky gradually shifts through a day/night cycle in the background. Occasionally a flock of birds crosses the distant skyline.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for building layout, obstacle placement, and AI timing |
| `scroll_speed` | float | Base horizontal scroll speed |
| `obstacle_interval` | float | Average seconds between obstacles |
| `building_min_h` | int | Minimum building height in pixels |
| `building_max_h` | int | Maximum building height in pixels |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
