# Warehouse

## Concept
A busy logistics warehouse with a conveyor belt running through the center, sorting boxes to different lanes while tiny worker sprites patrol the aisles and a forklift makes occasional passes. The scene captures the rhythmic, mechanical energy of a fulfillment center in constant motion.

## Visual Elements

### Blender (Pre-rendered Assets)
- Warehouse interior (high ceiling with exposed beams, tall shelving racks on both sides, support columns)
- Conveyor belt model with rollers and frame
- Box models in various sizes and colors (small/medium/large, cardboard brown/labeled/colored)
- Forklift model with pallet
- Overhead industrial light fixtures

### Godot / Runtime (Procedural)
- Conveyor belt scrolling animation (texture or roller rotation to show movement)
- Boxes spawning at belt start and riding along the belt path
- Sorting arm mechanism that pushes boxes to different lanes (left, right, or straight) based on box type
- Tiny worker sprites walking between aisles on patrol paths
- Forklift driving preset paths between shelving racks
- Overhead light fixtures with gentle sway casting moving shadows

## Behavior & Variation
Boxes spawn continuously at the start of the conveyor belt at a configurable rate, each randomly assigned a size and color from the available set. They ride the belt to a sorting junction where a mechanical arm pushes each box left, right, or straight based on its type — creating a satisfying sorting rhythm. Workers walk between shelving aisles on looping patrol paths, occasionally stopping briefly as if picking an item. A forklift makes periodic passes along a preset route between the racks, carrying a pallet. Overhead industrial lights sway gently, causing subtle shadow shifts on the warehouse floor. The belt speed and box spawn rate drive the overall energy of the scene.

## Key Parameters

| Parameter | Description |
|-----------|-------------|
| `seed` | RNG seed for box types, spawn timing, and worker path variation |
| `belt_speed` | Speed of the conveyor belt and box movement |
| `box_spawn_rate` | How frequently new boxes appear at the belt start |
| `worker_count` | Number of worker sprites patrolling the aisles |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
