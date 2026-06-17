# Lava Lamp

## Concept
A lava lamp simulation with two viewing modes: a realistic lamp sitting on a surface, and a fullscreen abstract mode where the entire screen becomes the lava. Warm-colored metaball blobs rise, fall, split, and merge in hypnotic slow motion.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural (lamp housing drawn with trapezoid geometry)

### Godot / Runtime (Procedural)
- Metaball-style blob rendering (radial gradient glow + ellipse wobble + merge bridges between close blobs)
- Blob physics: buoyancy driven by heat value — rising when hot, sinking when cold
- Blob merging visual: neck/bridge ellipse drawn between blobs within proximity threshold, strength fades with distance
- Soft collision: blobs push apart when overlapping
- Warm color cycling across blobs (hue shifts slowly over minutes)
- Inner highlight on each blob for 3D depth
- Two render modes: lamp view (blobs inside drawn lamp housing with cap/base/glass) and fullscreen abstract (blobs fill entire screen)

## Behavior & Variation
Blobs spawn near the heat source at the lamp's base, rising as they warm. Near the top they cool and begin to sink. When two blobs come close enough they merge into a larger blob; large blobs randomly split into smaller ones. The color palette slowly cycles through warm tones over minutes. In fullscreen mode, the lamp housing is hidden and blobs move freely across the entire viewport. The seed controls initial blob placement and split timing.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for blob initial state and split timing |
| `mode` | string | Display mode: `lamp` (realistic lamp view) or `fullscreen` (abstract, screen-filling) |
| `blob_count` | int | Number of active blobs in the simulation |
| `color_palette` | string | Color palette identifier for the blob warm tones |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — lamp housing drawn procedurally)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
