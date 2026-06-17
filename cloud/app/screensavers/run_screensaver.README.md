# run_screensaver.py

Preview any screensaver scene in the browser without starting the full stack.

## Usage

```bash
cd cloud/app/screensavers
python3 run_screensaver.py --scene fireplace
python3 run_screensaver.py --scene fun_facts --port 9001
```

Opens a browser to `http://localhost:9000` with the scene running on a full-viewport canvas. Ctrl+C to stop.

## Flags

| Flag | Required | Default | Description |
|------|----------|---------|-------------|
| `--scene` | Yes | — | Screensaver ID (e.g. `fireplace`, `fun_facts`, `dvd_bounce`) |
| `--port` | No | 9000 | Port for the local preview server |

## How it works

1. Imports the scene's game class from `screensavers/{id}/game.py` and calls `get_config()` to get the TV config
2. Reads `client/tv/src/scenes.js` (the same canvas renderers the Electron TV uses)
3. Serves a minimal HTML page that inlines scenes.js and auto-starts the renderer
4. For dynamic scenes (like fun_facts where config changes over time), a WebSocket pushes periodic updates at the scene's natural interval

## Dynamic scene detection

The script calls `get_config()` twice and compares the results. If they differ (e.g. fun_facts returns a new fact each call), the scene is flagged as dynamic and the browser receives periodic WebSocket updates. Static scenes (fireplace, dvd_bounce, etc.) receive only the initial config.

## Available scenes

`fireplace`, `rainy_porch`, `fun_facts`, `dvd_bounce`, `air_hockey`, `restaurant`, `aquarium`, `jellyfish`, `lava_lamp`, `starfield`, `train_window`, `coffee_shop`, `northern_lights`, `candle`, `rainforest`, `warehouse`, `teleporter`, `parkour`

---

# run_tests.py

Unit tests for every screensaver's server-side components. Auto-discovers all scenes in the directory.

## Usage

```bash
cd cloud/app/screensavers
python3 run_tests.py                    # test all screensavers
python3 run_tests.py --scene fireplace  # test one
```

## What it tests

Per screensaver (17 checks each):

| Test | What it verifies |
|------|-----------------|
| **Manifest** | `manifest.json` exists, has required fields (`id`, `title`, `description`, `version`, `playable`, `free`, `category`), `id` matches directory name, `category` is `"scene"` |
| **Models** | `models.py` imports, has `Phase` enum with `RUNNING` member |
| **Game class** | `game.py` imports, contains a `*Scene` class, instantiates with empty players, has `game_over` attribute, `get_config()` returns a dict containing `seed` |
| **Waiting screen** | `screens/waiting.html` exists and is non-empty |
| **Session** | `session.py` imports, has `GameSession` class, creates with mock manager, has `started` and `game` attrs, `start()` sends `scene_state` to TV with correct `scene_id`, has `handle_player_message` method |

## Adding a new screensaver

If all tests pass after adding your scene directory, the server-side skeleton is complete. The test runner auto-discovers scenes via `*/manifest.json` — no registration needed.
