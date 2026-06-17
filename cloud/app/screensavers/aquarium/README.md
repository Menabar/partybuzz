# Aquarium

## Concept
A living aquarium scene where fish and critters go about their business — swimming, schooling, and occasionally getting excited. The scene can also switch to a terrarium variant with a lounging cat. The goal is a calming, endlessly watchable living diorama.

## Visual Elements

### Blender (Pre-rendered Assets)
- Fish models (multiple species with distinct shapes and color patterns)
- Coral and rock decorations for the tank floor
- Tank frame / glass housing
- Optional terrarium variant: plant models, branch/log, cat model with idle and lounge poses

### Godot / Runtime (Procedural)
- Fish swimming AI (waypoint following with Perlin noise offsets for natural movement)
- Bubble particles rising from an aerator at the tank floor
- Seaweed sway animation (vertex shader driven by sine/noise)
- Light caustics projected on the sand floor (animated UV distortion)
- Fish avoidance behavior (simple separation steering)

## Behavior & Variation
Fish swim in natural-looking looping paths using noise-perturbed waypoints, gently avoiding each other with separation steering. Schools of the same species loosely cluster together. Occasionally a feeding frenzy triggers — all fish dart toward a random point with increased speed before calming down. Bubbles rise continuously from the aerator in small bursts. Seaweed sways gently driven by a vertex shader. Light caustics ripple across the sand floor, shifting slowly. The seed determines species selection, initial fish positions, and frenzy timing.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for fish paths, species selection, and event timing |
| `fish_count` | int | Total number of fish in the tank |
| `species_variety` | int | Number of distinct fish species to include |
| `bubble_rate` | float | Frequency of bubble emission from the aerator |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
