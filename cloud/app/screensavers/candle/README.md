# Candle

## Concept
A tranquil arrangement of candles casting warm, flickering light across a surface. The scene prioritizes atmosphere and ambience — soft shadows, gentle flame movement, and the occasional wax drip create a meditative, cozy mood.

## Visual Elements

### Blender (Pre-rendered Assets)
- Candle models (wax body with varying heights, wick geometry)
- Table or surface model the candles rest on
- Optional room backdrop (dark walls, subtle texture)

### Godot / Runtime (Procedural)
- Flame particle effect per candle (flickering size, slight positional sway)
- Warm point light pool per candle with noise-driven intensity variation
- Wax drip particles that slide down the candle body
- Ambient glow / bloom post-processing for soft light halos

## Behavior & Variation
Each flame flickers continuously driven by layered noise functions, giving natural-looking movement without repetition. The warm light pool around each candle expands and contracts subtly in sync with the flame intensity. Occasionally, a wax drip forms near the top of a candle and slowly slides down the body before stopping. The number of candles and their arrangement are configurable. The seed controls noise offsets so each session produces a unique but deterministic flicker pattern.

## Key Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `seed` | int | Random seed for noise-driven flicker and drip timing |
| `candle_count` | int | Number of candles in the scene |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
