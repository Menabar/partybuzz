# Fun Facts

## Concept
A funky animated background with fascinating facts that drift in and out, like a loading screen but more captivating. The focus is on smooth typography animation over a continuously shifting gradient, keeping idle viewers entertained with bite-sized knowledge.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully procedural

### Godot / Runtime (Procedural)
- Animated gradient background with continuous hue rotation
- Floating translucent circles drifting across the background at varying speeds and sizes
- Fact text rendered with fade in / hold / fade out cycle
- Soft drop shadow or glow on text for readability over shifting colors

## Behavior & Variation
The gradient background continuously shifts its hue, creating a slow-moving color wash. Translucent circles float gently across the scene as ambient decoration. Facts rotate approximately every 11 seconds — the server pushes new fact text to the client. Each fact fades in over 1 second, holds for about 8 seconds, then fades out over the remaining time before the next fact arrives. The seed influences initial gradient phase and circle positions.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for gradient phase and circle layout |
| `fact` | string | The current fact text to display |
| `display_seconds` | float | Total duration each fact is shown (including fade transitions) |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — fully procedural)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
