# Starfield

## Concept
A warp drive simulation where stars fly toward the camera from a central vanishing point. The scene alternates between calm cruising and dramatic warp speed bursts, evoking the feeling of hurtling through deep space.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural

### Godot / Runtime (Procedural)
- Star particles spawning at screen center and flying outward toward edges with 3D perspective projection
- Speed oscillation system (smooth transitions between cruise and warp states on semi-random timer)
- Streak length tied to current speed (short dots at cruise, long trails at warp) drawn as lines from current to previous Z position
- Tunnel-vision vignette effect during warp bursts
- Nebula color wash (hue tint overlay) triggered during warp zones
- Motion-trail background fade (variable alpha clear for streak persistence)

## Behavior & Variation
Stars continuously spawn near the center and accelerate outward, disappearing past screen edges. The speed oscillates between a relaxed cruise and intense warp bursts on a semi-random timer. During warp, star streaks elongate dramatically and a slight tunnel-vision vignette appears. Occasional nebula zones tint the star field with color as if passing through interstellar gas clouds. The seed controls the random timing of warp bursts and nebula encounters.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for deterministic variation |
| `star_count` | int | Number of active star particles on screen |
| `warp_speed` | float | Maximum speed during warp bursts |
| `cruise_speed` | float | Baseline speed during calm cruising |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — fully procedural)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
