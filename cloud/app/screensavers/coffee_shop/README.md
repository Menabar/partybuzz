# Coffee Shop

## Concept
A cozy rainy-day coffee shop interior designed to evoke warmth and ambiance. The viewer sits inside looking out through a rain-streaked window, surrounded by the soft glow of Edison bulbs and the gentle rise of steam from freshly poured cups.

## Visual Elements

### Blender (Pre-rendered Assets)
- Interior model: counter with espresso machine, small tables with chairs, wall shelving with jars and books
- Ceramic mugs and saucers placed on tables and counter
- Window frame (large, multi-pane) looking out to a blurred street scene
- Hanging Edison bulbs on exposed filament cords from ceiling

### Godot / Runtime (Procedural)
- Rain streaks on window glass (screen-space shader simulating water droplets rolling down with gravity, merging, and leaving trails)
- Steam particles rising from cup rims — wispy, slow, curling upward and fading
- Warm light flicker from Edison bulbs (noise-driven emissive variation per bulb)
- Ambient shadow movement — occasional dark silhouettes passing across the window exterior, simulating pedestrians outside

## Behavior & Variation
Rain continuously streams down the window surface with droplets of varying size and speed. Steam wisps rise from cups in short-lived bursts, curling slightly before dissipating. Edison bulbs flicker subtly and independently using low-frequency noise, casting gentle shifting shadows. At irregular intervals, a shadow silhouette drifts across the window exterior from one side to the other, suggesting life outside. The overall mood stays consistent — no dramatic changes, just quiet living detail.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for rain pattern and event timing |
| `rain_intensity` | float | Density and speed of rain streaks on the window |
| `steam_count` | int | Number of active steam-emitting cups in the scene |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
