# Train Window

## Concept
The view out a train window as countryside terrain rolls by — a moving landscape scene that shifts through time of day and weather. The scene captures the hypnotic quality of watching the world pass from a passenger seat, with layered depth creating a convincing sense of speed and distance.

## Visual Elements

### Blender (Pre-rendered Assets)
- Window frame model: interior train wall with window cutout, slight reflection on glass
- Distant terrain layers: mountain range silhouette, rolling hills, patchwork fields, fence line / telegraph poles (near layer)

### Godot / Runtime (Procedural)
- Parallax scrolling: multiple depth layers moving at different speeds (near = fast, far = slow) to create depth illusion
- Day/night cycle: sky color gradient shift, sun/moon position, ambient light intensity changes
- Weather changes: clear sky, rain streaks on window (reuse rain shader), fog (reduced far-layer visibility)
- Occasional landmarks: bridge structure passing overhead (brief shadow), tunnel flash (screen goes dark for 2-3 seconds), station platform (slowing scroll speed momentarily)

## Behavior & Variation
The landscape scrolls continuously from right to left with parallax depth — near objects (poles, fences) zip past quickly while distant mountains barely move. Time of day shifts slowly over the course of minutes, cycling through golden hour, dusk, night (with lit windows in distant buildings), dawn, and bright day. Weather transitions occur every few minutes, blending between clear, rainy, and foggy states. Rarely, a tunnel blackout occurs — the screen goes dark for a few seconds before the landscape reappears. Landmark events (bridges, stations) are spaced out and randomized by seed.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for terrain generation, landmark placement, and weather sequence |
| `scroll_speed` | float | Base horizontal scroll speed for the nearest terrain layer |
| `time_of_day` | float | Starting time of day (0.0-1.0 mapping to midnight-midnight cycle) |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
