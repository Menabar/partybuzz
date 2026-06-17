# Jellyfish

## Concept
Inspired by popular YouTube screensavers — bioluminescent jellyfish drifting through the deep ocean. The scene evokes the quiet, alien beauty of deep-sea life, with soft glowing pulses illuminating the surrounding dark water.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural (jellyfish bells, tentacles, caustics all drawn with canvas primitives)

### Godot / Runtime (Procedural)
- Bell pulsing animation (contract/expand cycle driven by sine with easing)
- Drift movement using layered Perlin noise for natural, non-linear paths
- Bioluminescent glow pulses synced to bell contraction (emissive intensity ramp)
- Tentacle physics (simple verlet or spring chain trailing behind bell movement)
- Particle trail — tiny luminous specks shed from tentacle tips, fade over 2-3 seconds

## Behavior & Variation
Jellyfish drift slowly across the screen on noise-driven paths, each pulsing its bell at a slightly different interval and phase offset. Glow intensity peaks during each contraction. As a jellyfish exits one edge of the screen, a new one enters from another edge after a short delay, keeping the count roughly constant. Drift direction and speed vary per individual, creating a gentle, asynchronous shoal effect.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for deterministic layout and drift paths |
| `jellyfish_count` | int | Number of jellyfish visible on screen at once |
| `glow_intensity` | float | Base intensity of bioluminescent glow pulses |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — bells, tentacles, caustics all procedural)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
