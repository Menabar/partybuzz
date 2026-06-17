# DVD Bounce

## Concept
A shape bounces around the screen against an interesting background, changing its appearance based on bounces and connected player count. Inspired by the classic DVD screensaver, but with dynamic visual feedback — color shifts on wall hits, confetti on rare corner hits, and player-driven property changes.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural

### Godot / Runtime (Procedural)
- Bounce physics (constant velocity, angle reflection off screen edges)
- Styled logo badge with gradient fill, glow, and rounded border
- Hue shift applied to logo on each wall bounce
- Animated gradient background with slowly shifting hue
- Floating translucent geometric shapes (triangles, diamonds, hexagons) drifting and rotating
- Confetti burst particle effect triggered on corner hits (rotating pieces with gravity)
- Corner hit counter display

## Behavior & Variation
The logo bounces continuously at a constant speed, reflecting off screen edges. Each wall bounce triggers a hue shift on the logo color. On the rare occasion the logo hits an exact corner, a confetti burst fires. When players connect or disconnect, the logo's speed and size adjust — more players may increase speed or change the logo variant. Movement is deterministic given start position and speed, but player-count events introduce variation.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `speed` | float | Movement speed of the bouncing shape |
| `logo_text` | string | Text or shape identifier displayed on the logo |
| `start_x` | float | Initial horizontal position |
| `start_y` | float | Initial vertical position |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — fully procedural)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
