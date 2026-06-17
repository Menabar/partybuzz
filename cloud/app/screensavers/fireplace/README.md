# Fireplace

## Concept
A straightforward crackling fire in a hearth — the quintessential comfort screensaver. The focus is on convincing, mesmerizing flame behavior with warm light that spills into the surrounding room, creating a cozy ambient glow.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural (brick surround, mantle, logs all drawn with canvas primitives)

### Godot / Runtime (Procedural)
- Flame particle system: particles rising from log surfaces with turbulence noise, color gradient from orange (base) to yellow (mid) to white (tips)
- Ember particles: small bright orange specks drifting upward from the fire, fading and cooling to dark over 3-5 seconds
- Log glow: emissive pulsing on log surfaces where they contact flame, simulating hot coals
- Warm ambient light: point light with noise-driven intensity variation, casting flickering warm light on the mantle, brick, and nearby room surfaces

## Behavior & Variation
Flames rise continuously from the log pile, driven by turbulence noise for organic movement — no two frames look the same. Embers detach from the flame tops and float upward in gentle arcs before fading out. Logs glow with pulsing orange-red emissive patches along their surfaces, and occasionally shift or settle slightly (small position/rotation nudge with easing) to simulate structural collapse of the burning wood. The warm light pool flickers on the surrounding room geometry, creating dancing shadows on the walls and mantle. Overall intensity stays steady with subtle long-period variation.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for flame turbulence pattern and ember timing |
| `flame_count` | int | Number of active flame particles at any given moment |
| `ember_count` | int | Number of ember particles drifting upward simultaneously |
| `log_count` | int | Number of logs in the hearth arrangement |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — brick, mantle, logs all procedural)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
