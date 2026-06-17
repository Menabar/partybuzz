# Rainforest

## Concept
A dense, atmospheric view deep inside a jungle canopy with heavy tropical vibes. Layers of foliage create depth as mist drifts between the trees, birds and monkeys appear in silhouette, and light shafts pierce through gaps in the leaves. The scene evokes the humid stillness of a living rainforest.

## Visual Elements

### Blender (Pre-rendered Assets)
- Layered canopy geometry (foreground large leaves, mid-ground tree trunks and branches, distant jungle backdrop)
- Vine meshes hanging between trees and along trunks
- Detailed tree trunk bark and root structures
- Leaf clusters at varying depths for parallax layering

### Godot / Runtime (Procedural)
- Mist/fog particles drifting horizontally through canopy layers
- Rain drip particles falling from leaf tips
- Bird silhouettes flying across the background layer at varying speeds
- Monkey silhouette swing animation in the mid-ground (occasional)
- Insect particle dots floating in shafts of light
- Volumetric light shafts through canopy gaps, shifting position over time

## Behavior & Variation
Mist drifts continuously through the scene at a pace controlled by noise, creating a slow parallax effect between layers. Rain drips fall sporadically from the tips of foreground leaves — not constant rain, but the aftermath of a shower. Bird silhouettes cross the background at random intervals, sometimes solo, sometimes in small groups. Rarely, a monkey silhouette swings across a vine in the mid-ground. Light shafts shift gradually as if the sun is moving behind clouds, brightening and dimming different areas of the canopy. Insect particles are drawn to the light shafts and scatter when shafts fade.

## Key Parameters

| Parameter | Description |
|-----------|-------------|
| `seed` | RNG seed for wildlife timing and mist patterns |
| `mist_density` | Controls the number and opacity of mist/fog particles |
| `wildlife_frequency` | How often birds, monkeys, and insects appear |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [ ] Blender pre-rendered assets
- [ ] Audio (ambient sound, effects)
- [ ] Polish and tuning

## Status
Procedural canvas renderer implemented. Blender assets and audio TBD.
