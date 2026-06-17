# Restaurant

## Concept
An elegant fine-dining restaurant interior with warm candlelight, a champagne bottle and glasses on a foreground table, and subtle activity throughout the room. The scene conveys upscale ambiance — soft light, quiet sophistication, and the gentle bustle of an evening service.

## Visual Elements

### Blender (Pre-rendered Assets)
- Restaurant interior (multiple tables with white tablecloths, upholstered chairs, bar area in background)
- Champagne bottle and crystal glasses on the foreground table
- Plate and cutlery place settings
- Chandelier hanging from ceiling with detailed fixture geometry

### Godot / Runtime (Procedural)
- Candle flame flicker effect on each table (animated light source with noise-driven intensity)
- Champagne bubble particles rising inside glasses
- Ambient light warmth variation (subtle color temperature shifts over time)
- Silhouette diners at background tables with subtle looping animations (lifting a glass, gesturing in conversation, leaning forward)
- Occasional waiter silhouette walking between tables carrying a tray
- Chandelier light with gentle sway casting shifting shadows

## Behavior & Variation
Candle flames flicker continuously on every table, driven by noise so each flame is independent. Champagne bubbles rise steadily in the glasses on the foreground table — small streams of tiny particles. Background diners animate subtly at staggered random intervals: one lifts a glass, another gestures mid-conversation, creating a sense of life without drawing focus. A waiter silhouette crosses the scene periodically, walking between tables on a path from one side to the other. The chandelier light sways very gently, causing soft shadow movement across the walls and ceiling. Ambient light warmth shifts slowly as if the evening deepens.

## Key Parameters

| Parameter | Description |
|-----------|-------------|
| `seed` | RNG seed for diner animation timing and waiter intervals |
| `table_count` | Number of visible tables in the scene |
| `candle_flicker` | Intensity and speed of candle flame animation |
| `ambient_people` | Number of background diner silhouettes with active animations |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
