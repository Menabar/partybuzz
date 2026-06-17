# Rainy Porch

## Concept
The view from a covered porch on a rainy evening — watching rain fall beyond the overhang into the yard. The scene captures the meditative quality of sitting sheltered while a storm plays out in front of you, complete with distant lightning and the quiet rhythm of water hitting ground.

## Visual Elements

### Blender (Pre-rendered Assets)
- Porch structure: roof overhang with exposed rafters, wooden columns, horizontal railing
- Distant treeline silhouette against the sky
- Ground plane extending from porch edge outward (dirt/grass with slight slope for drainage)

### Godot / Runtime (Procedural)
- Rain particle system: angled fall (slight wind), splashes on contact with ground and railing surfaces
- Puddle ripple circles: expanding concentric rings at randomized impact points on the ground
- Distant lightning flash: brief white/blue screen flash with illuminated cloud silhouette, followed by delayed rumble (audio event)
- Ambient mist: slow-drifting fog layer near ground level, semi-transparent, noise-driven density

## Behavior & Variation
Rain falls at a slight angle continuously, with individual droplets spawning splash particles on contact with the ground and railing. Puddle ripples spawn at impact points and expand outward before fading. Lightning flashes occur at random intervals (every 8-20 seconds), producing a brief bright white flash that illuminates the treeline and clouds, followed by a thunder audio cue after a realistic delay. Mist drifts slowly across the ground plane, thickening and thinning with noise. Rain angle and intensity stay mostly constant but can shift subtly over time.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for rain pattern, lightning timing, and puddle placement |
| `rain_density` | float | Number of rain particles active at once |
| `puddle_count` | int | Number of puddle ripple zones on the ground |
| `lightning_interval_min` | float | Minimum seconds between lightning flashes |
| `lightning_interval_max` | float | Maximum seconds between lightning flashes |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
