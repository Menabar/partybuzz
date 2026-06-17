# Northern Lights

## Concept
Aurora borealis dancing across the arctic sky — a wide-angle view of shimmering light ribbons over a snow-covered landscape. The scene captures the ethereal, slowly shifting quality of a real aurora display, with layered color bands rippling across the star-filled sky.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural (mountains, snow ground, and stars all drawn with canvas primitives)

### Godot / Runtime (Procedural)
- Aurora ribbon mesh: a deformable strip/mesh with vertex shader animation driven by layered sine waves at multiple frequencies and amplitudes, creating fluid undulation
- Color shifting: smooth interpolation across the aurora surface between greens, purples, and blues, with the palette drifting over time
- Star twinkle: per-star brightness oscillation at randomized low frequencies
- Occasional meteor: a bright streak that arcs quickly across the sky and fades, spawning at random intervals

## Behavior & Variation
Aurora ribbons undulate continuously, driven by a sum of sine waves at different frequencies — creating the characteristic curtain-like ripple. The ribbons shift position slowly across the sky, sometimes splitting or merging. The color palette drifts over long periods, transitioning from dominant green to purple-blue and back. Individual stars twinkle at their own randomized rates, adding subtle life to the backdrop. At rare intervals, a shooting star streaks across the sky in a quick bright arc and fades. The overall effect is slow, hypnotic, and never exactly repeats due to the layered wave interactions.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for aurora wave phases, star placement, and meteor timing |
| `aurora_intensity` | float | Brightness and opacity of the aurora ribbons |
| `color_palette` | string | Starting color scheme for the aurora (e.g., "green_purple", "blue_teal") |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — mountains, snow, stars all procedural)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
