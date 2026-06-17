# Teleporter

## Concept
A sci-fi teleporter room with two side-by-side grey capsules. Pixel art characters appear inside the capsules simultaneously, idle briefly, then phase out in a scan-line dissolve effect. The scene cycles through a roster of 12 distinct character designs including special characters like Santa, a robot, an astronaut, and a wizard.

## Visual Elements

### Blender (Pre-rendered Assets)
- None — fully pixel art / sprite-based, no 3D models required

### Godot / Runtime (Procedural)
- Two metallic capsules with rounded corners, transparent front panels, and status lights
- 12 distinct pixel art character sprites (8 regular + 4 special with accessories)
- Materialize/dematerialize scan-line reveal and dissolve animations
- Glowing base rings under each capsule that pulse with phase intensity
- Sparkle particles at the scan-line edge during materialize/dematerialize
- Background room elements (walls, panels, console LEDs with glow) in pixel art style
- Ambient dust motes and subtle CRT scanline overlay

## Character Roster

| # | Character | Distinguishing Features |
|---|-----------|------------------------|
| 1 | Office Worker | White shirt, tie |
| 2 | Construction Worker | Yellow shirt, hard hat |
| 3 | Doctor | White coat, stethoscope |
| 4 | Athlete | Red tank top, headband |
| 5 | Chef | White top, tall chef hat |
| 6 | Punk Rocker | Magenta mohawk, black leather |
| 7 | Business Suit | Dark blue suit |
| 8 | Tourist | Green Hawaiian shirt, camera |
| 9 | Santa | Red suit, white beard, Santa hat |
| 10 | Robot | Grey body, antenna, green LED eyes |
| 11 | Astronaut | White suit, round helmet |
| 12 | Wizard | Purple robe, pointed hat, staff with star |

## Behavior & Variation
Two characters appear simultaneously in the capsules via a scan-line materialize effect (revealing from bottom to top). Capsule status lights change color with each phase — blue during materialize, green during idle, red during dematerialize. Characters idle with a subtle breathing bob for a few seconds, then dissolve from top to bottom as the dematerialize phase plays. After a short wait with empty capsules, two new characters are selected (never repeating the same pair) and the cycle begins again. The seed controls character selection order.

## Key Parameters

| Parameter | Description |
|-----------|-------------|
| `seed` | RNG seed for character order and timing variation |
| `character_pool_size` | Number of unique character sprite designs available (default 12) |
| `teleport_interval` | Time in seconds between teleport events |

## TODO

- [x] Cloud server skeleton (manifest, models, session, game, router)
- [x] Phone waiting screen
- [x] Procedural canvas renderer
- [x] ~~Blender pre-rendered assets~~ (not needed — fully pixel art / sprite-based, no 3D models)
- [ ] Audio (ambient sound, effects)

## Status
Complete (visual). Fully procedural canvas renderer — no external assets needed. Audio TBD.
