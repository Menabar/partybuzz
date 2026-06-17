# Party Game Platform

Multiplayer party game system: a TV shows the game on a big screen, players use their phones as controllers, and a local server connects everything over WebSocket on your LAN. Games are downloaded from a cloud storefront per session.

```
Phone (browser)  ──ws──►  Client Server (:8001)  ◄──ws──  TV (Electron)
                                  │
                            HTTP/REST
                                  │
                          Cloud Server (:8000)
```

## Prerequisites

- Python 3.10+
- Node.js >= 22
- npm

## Cheat Sheet

Just want to see the UIs? Copy-paste these (each in a separate terminal):

```bash
# Terminal 1 — Cloud server (storefront UI at http://localhost:8000)
./deploy.sh

# Terminal 2 — Client server + TV (phone UI at http://localhost:8001)
cd client/server && REMOTE_SERVER_URL=http://localhost:8000 python main.py

# Terminal 3 — Phone dev server (optional, nicer phone UI at http://localhost:3000)
cd client/phone && npm run dev
```

First time only — install deps and log in:
```bash
cd client/tv && npm install                                                 # TV deps
cd client/phone && npm install                                              # Phone deps
cd client/server && REMOTE_SERVER_URL=http://localhost:8000 python main.py --login  # Create account
```

| URL | What you see |
|-----|-------------|
| http://localhost:8000 | Cloud storefront (register, browse games, purchase) |
| http://localhost:8001 | Phone controller UI (enter game code, join, play) |
| http://localhost:3000 | SolidJS phone app (same thing, nicer UI) |
| Electron window | TV display (game code, lobby, game screen) |

## Full Setup (Local Dev)

You need three things running: the cloud server, the client server (with TV), and optionally the phone client dev server. Open three terminal tabs.

### 1. Cloud Server

The cloud server handles user accounts, the game catalog, purchases, and DRM. Start it first.

```bash
# Option A: deploy script (creates venv automatically)
./deploy.sh

# Option B: manual
cd cloud
python3 -m venv venv
venv/bin/pip install -r requirements.txt
SECRET_KEY=dev-secret-key venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The storefront web UI is at http://localhost:8000. You can register an account, browse the catalog, and purchase games there.

### 2. Client Server + TV

The client server runs the game sessions and serves the phone UI. It also launches the Electron TV app as a subprocess.

```bash
# First time: register and log in to the cloud server
cd client/server
REMOTE_SERVER_URL=http://localhost:8000 python main.py --login

# Start the client server (launches TV automatically)
cd client/server
REMOTE_SERVER_URL=http://localhost:8000 python main.py
```

This starts:
- Client server on **:8001** (WebSocket game server + phone UI)
- Electron TV app (fullscreen 1920x1080 display)

The TV needs to be installed first:
```bash
cd client/tv
npm install
```

### 3. Phone Client (Optional)

Players can connect by opening `http://<your-local-ip>:8001` on their phone browser — the client server serves a built-in phone UI.

For the SolidJS phone app with a nicer UI:
```bash
cd client/phone
npm install
npm run dev
```

This starts the phone dev server on **:3000**.

### Playing a Game

1. The TV shows a 4-character game code (e.g. `AB3D`)
2. Players open the phone URL and enter the code to join
3. Players set their name and avatar
4. The TV host selects a game and starts it
5. Game-specific screens appear on each player's phone

## Testing

```bash
# Client server integration tests (Corrupt A Vegan simulation)
python3 test/run_simulation.py

# Cloud server API & DRM tests
SECRET_KEY=test python3 test/run_remote_server.py

# Visual test (launches all services + 4 browser tabs)
python3 test/run_visual.py

# Project status dashboard (runs tests + shows game status in browser)
python3 get_status.py
```

## Project Structure

```
cloud/                  Cloud server (FastAPI, SQLite)
  app/
    main.py             App setup, mounts routers
    auth.py             JWT + bcrypt auth
    game_registry.py    Auto-discovers games from manifest.json
    game_packager.py    Creates game + audio ZIPs for download
    routers/            API + web page routes
    models/             SQLAlchemy models
    templates/          Jinja2 web storefront pages
    games/              Game packages (see below)
    audio/              Shared audio library (narrators/, music/, sfx/)

client/
  server/               Client server (FastAPI :8001)
    main.py             Entry point, launches TV subprocess
    phone_ui/           Phone UI screens + WebSocket handler
    credentials.py      Saved cloud server login
    game_downloader.py  Downloads game ZIPs per session
    audio_server.py     Downloads audio ZIPs, serves via HTTP
    session_lease.py    DRM lease management
  tv/                   Electron TV app
    src/
      audio.js          Audio manager (narrator, music, sfx channels)
      websocket.js      WebSocket message dispatch
      game/game.js      Game display rendering
  phone/                SolidJS phone app (optional)

test/                   Integration tests
```

## Games

| Game | Status | Description |
|------|--------|-------------|
| Corrupt A Vegan | Complete | Mafia-style role & voting elimination |
| Hungry McGobbleface | Complete (no TV) | Multiplayer Pacman |
| Hot Potato | Skeleton | Shake to pass the bomb before it explodes |
| On The Spectrum | Skeleton | Wavelength-inspired spectrum guessing |
| Sensitive Soul | Skeleton | Co-op wobbly ghost obstacle course |
| Close Enough | Skeleton | Drawing & labeling guessing |
| Penne For Your Thoughts | Skeleton | Pasta-themed social deduction |

Run `python3 get_status.py` to see the full status dashboard with TODO lists and test results.

To add a new game, see [cloud/app/games/CLAUDE.md](cloud/app/games/CLAUDE.md).

## Audio

The audio framework provides three channels — **narrator** (voice lines), **music** (looping background tracks), and **sfx** (one-shot sound effects) — all playing on the TV via Web Audio API. The server controls playback by sending WebSocket messages.

### Audio File Locations

| Location | Purpose |
|----------|---------|
| `cloud/app/audio/narrators/{voice_pack}/` | Shared narrator lines per voice pack (e.g. `default/`, `dramatic/`) |
| `cloud/app/audio/music/` | Shared background music tracks |
| `cloud/app/audio/sfx/` | Shared sound effects |
| `cloud/app/games/{id}/audio/` | Game-specific audio (same subdirectory structure) |
| `cloud/app/screensavers/{id}/audio/` | Scene-specific audio |

All audio files should be MP3 format, lowercase snake_case names. Voice packs use identical filenames across packs so they're interchangeable.

### How It Works

1. When a session starts, the client server downloads an audio ZIP from the cloud (shared + game-specific audio) and extracts it to a temp directory
2. The TV fetches audio files via HTTP from the client server (`http://localhost:8001/audio/{category}/{filename}`)
3. Game sessions send `{"type": "audio", ...}` WebSocket messages to trigger playback on the TV
4. Game-specific audio takes priority over shared audio (same filename in `game/` overrides `shared/`)

### Using Audio in a Game Session

Add the audio helper methods to your `GameSession` class (see `corrupt_a_vegan/session.py` for reference):

```python
# Play a narrator line (stops any current narrator audio)
await self.play_narrator("voting_starts.mp3")
await self.play_narrator("voting_starts.mp3", voice_pack="dramatic")

# Background music (loops, crossfades between tracks)
await self.play_music("tension.mp3")
await self.play_music("victory.mp3", fade=3.0)  # 3s crossfade
await self.stop_music(fade=2.0)

# Sound effects (fire-and-forget, can overlap)
await self.play_sfx("buzzer.mp3")

# Preload during lobby for instant playback later
await self.preload_audio([
    {"category": "narrators/default", "filename": "role_reveal.mp3"},
    {"category": "music", "filename": "tension.mp3"},
    {"category": "sfx", "filename": "ding.mp3"},
])

# Stop everything on game end
await self.stop_all_audio()
```

### Audio Helper Methods

Copy these into any `GameSession` class:

```python
async def play_narrator(self, filename, voice_pack="default"):
    await self.manager.send("tv", {
        "type": "audio", "action": "play_narrator",
        "voice_pack": voice_pack, "file": filename,
    })

async def play_music(self, filename, category="music", fade=2.0):
    await self.manager.send("tv", {
        "type": "audio", "action": "play_music",
        "category": category, "file": filename, "fade": fade,
    })

async def stop_music(self, fade=1.0):
    await self.manager.send("tv", {
        "type": "audio", "action": "stop_music", "fade": fade,
    })

async def play_sfx(self, filename, category="sfx"):
    await self.manager.send("tv", {
        "type": "audio", "action": "play_sfx",
        "category": category, "file": filename,
    })

async def preload_audio(self, files):
    await self.manager.send("tv", {
        "type": "audio", "action": "preload", "files": files,
    })

async def stop_all_audio(self):
    await self.manager.send("tv", {
        "type": "audio", "action": "stop_all",
    })
```

### WebSocket Audio Messages

All audio messages use `{"type": "audio", "action": "..."}`:

| Action | Fields | Description |
|--------|--------|-------------|
| `play_narrator` | `voice_pack`, `file` | Play narrator line, stops current |
| `play_music` | `category`, `file`, `fade` | Loop music with crossfade |
| `stop_music` | `fade` | Fade out and stop music |
| `play_sfx` | `category`, `file` | One-shot sound effect |
| `preload` | `files` (list of `{category, filename}`) | Pre-fetch audio into cache |
| `stop_all` | — | Stop all audio, clear cache |
| `set_volume` | `channel`, `value` | Set volume (0.0–1.0) for `narrator`, `music`, `sfx`, or `master` |

### TV Audio Manager

The TV client exposes `window.audio` (defined in `client/tv/src/audio.js`) with the same methods. The WebSocket handler in `websocket.js` dispatches audio messages to this manager automatically.

### Adding Audio to a New Game

1. Place shared audio files in `cloud/app/audio/` (narrators, music, sfx subdirectories)
2. Place game-specific audio in `cloud/app/games/{id}/audio/` (same subdirectory structure)
3. Copy the audio helper methods into your `GameSession` class
4. Call `preload_audio()` during the lobby/start transition
5. Call `play_narrator()`, `play_music()`, `play_sfx()` at phase transitions
6. Call `stop_all_audio()` on game end

## Deployment

| Mode | Command | What it does |
|------|---------|-------------|
| Dev | `./deploy.sh` | Creates venv, installs deps, starts cloud server on :8000 |
| Prod | `./deploy.sh -prod` | rsync to VPS, sets up venv + systemd service |

Production requires a `.env` file (see `.env.example`) with `DEPLOY_HOST`, `DEPLOY_DIR`, and `SECRET_KEY`.

## Environment Variables

| Variable | Required | Default | Purpose |
|----------|----------|---------|---------|
| `SECRET_KEY` | Yes (cloud server) | `dev-secret-key` (via deploy.sh) | JWT signing key |
| `REMOTE_SERVER_URL` | Yes (client server) | — | Cloud server URL (e.g. `http://localhost:8000`) |
| `DEPLOY_HOST` | Prod only | — | SSH target for deployment |
| `DEPLOY_DIR` | Prod only | — | Remote directory for deployment |
