# Connection Layer — Known Issues & Error Reference

## How to Use This File

When you encounter an error in the connection layer (WebSocket drops, session failures, cloud HTTP errors), look up the symptom in the index below. Each entry has a root cause and status.

**If the error is not listed here:** find the root cause, then add a new entry before closing the issue. This keeps the reference useful over time.

**Scope:** TV ↔ client server ↔ phone WebSocket, plus the cloud HTTP calls (game registry, game download, DRM leasing). Does not cover game logic bugs.

---

## Architecture Quick Reference

```
Phone (browser)  ──ws──►  Client Server (FastAPI :8001)  ◄──ws──  TV (Electron)
                                    │
                              HTTP (auth, game downloads, DRM leases)
                                    │
                            Cloud Server (FastAPI)
```

| Layer | Key Files |
|-------|-----------|
| TV WebSocket | `client/tv/src/websocket.js`, `client/server/routers/websocket.py` |
| Phone WebSocket | `client/server/phone_ui/router.py`, `client/server/phone_ui/shell.html` |
| Connection tracking | `client/server/connection_manager.py` |
| Session lifecycle | `client/server/phone_ui/session_registry.py` |
| DRM leasing | `client/server/session_lease.py` |
| Game download | `client/server/game_downloader.py` |
| Game registry | `client/server/game_registry.py` |
| Auth / credentials | `client/server/credentials.py` |

---

## Issue Index

| ID | Layer | Symptom | Status |
|----|-------|---------|--------|
| F1 | Phone WS | Phone gets error screen when session can't be created, no crash | ✅ Fixed |
| F2 | Server | Broadcast stops mid-loop if one player's socket is dead | ✅ Fixed |
| F3 | TV WS | Stale `_active_session` reference after TV reconnects | ✅ Fixed |
| F4 | Phone WS | Disconnected player stays in `session.game.players` | ✅ Fixed |
| F6 | Session | Stale `_sessions` entry after setup failure | ✅ Fixed |
| F7 | Server | `send()` exception propagates and crashes the calling coroutine | ✅ Fixed |
| F8 | TV Client | Server error messages silently ignored by TV | ✅ Fixed |
| F9 | HTTP | Cloud HTTP calls block event loop indefinitely with no timeout | ✅ Fixed |
| F10 | TV Client | TV shows no indication of lost server connection | ✅ Fixed |
| F11 | Phone WS | TV not notified when a phone player disconnects | ✅ Fixed |
| F14 | Phone WS | Unlimited players accepted — game logic assumes bounded count | ✅ Fixed |
| NF1 | Phone WS | Screen loading crashes if `waiting.html` is missing from disk | ✅ Fixed |
| NF2 | Phone WS | Generic exception path didn't notify TV of player disconnect | ✅ Fixed |
| NF3 | Startup | Electron launch failure silently ignored — server starts without TV | ✅ Fixed |
| NF4 | DRM | DRM lease expiry callback never registered — game continues on expired lease | ✅ Fixed |
| NF5 | Phone WS | `ws.send()` TOCTOU race could throw unhandled error in phone browser | ✅ Fixed |
| NF6 | TV WS | `start_game` with no players/session sends no error — TV host has no feedback | ✅ Fixed |
| NF7 | Session | `session.start()` task completes with no cleanup — lease/files leak, replay blocked | ✅ Fixed |
| NF8 | TV Client | `sendMessage()` TOCTOU race — `ws.send()` can throw unhandled error in Electron | ✅ Fixed |
| NF9 | Phone WS | Initial join-screen send is outside try block — unhandled exception on instant disconnect | ✅ Fixed |
| NF10 | HTTP | `credentials.py login()` has no timeout — hangs indefinitely if cloud is unreachable | ✅ Fixed |
| NF11 | HTTP | Audio never downloads — `EPHEMERAL_GAMES_ROOT` imported by value, stale `None` forever | ✅ Fixed |
| NF12 | Phone WS | `player_id` collision — `len()`-based ids reused after a player leaves | ✅ Fixed |
| L1 | Phone WS | No player identity persistence — reconnect lost role/name/state | ✅ Fixed |
| L2 | TV Client | TV game state not resynced after TV WebSocket reconnects | ✅ Fixed |
| L3 | HTTP | Auth tokens never refreshed — expired token causes cascading 401s | ✅ Fixed |
| L4 | HTTP | httpx calls were synchronous — blocked asyncio event loop thread | ✅ Fixed |
| L5 | TV Client | `sendMessage()` silently dropped messages during WS reconnect window | ✅ Fixed |
| L6 | TV Client | 100ms screen-load race could silently skip lobby/role-reveal render | ✅ Fixed |
| L7 | Session | No `MIN_PLAYERS` enforcement — TV could start a 0- or 1-player game | ✅ Fixed |

---

## Issue Details

### F1 — Phone error screen on session creation failure
**Symptom:** Phone gets a confusing error like "Unknown game type" when the real cause is a lease or download failure.
**Root cause:** `get_or_create_session()` returns `None` on any setup failure. The error message was generic.
**Files:** `client/server/phone_ui/router.py:66-69`
**Fix:** Error message updated to "Could not start session. Please try again." Flow already had `continue` to prevent fall-through.
**Status:** ✅ Fixed

---

### F2 — Broadcast loop stops on first failed send
**Symptom:** During a phase update, some players receive the message and others don't. The players who miss it may be stuck on a stale screen.
**Root cause:** `broadcast()` and `send_to_players()` in `ConnectionManager` iterated connections with no per-send `try/except`. The first `send_json()` that raised (e.g., on a dead socket) terminated the entire loop.
**Files:** `client/server/connection_manager.py:26-36`
**Fix:** Each send is now wrapped in `try/except`. Failed connections are collected and disconnected after the loop completes. Safe to iterate to completion.
**Status:** ✅ Fixed

---

### F3 — Stale `_active_session` after TV disconnect
**Symptom:** TV reconnects and `start_game` references a session from a previous connection. Players from old session may get double-counted or double-messaged.
**Root cause:** `websocket.py` `finally` block only called `manager.disconnect("tv")`. The module-level `_active_session` was never cleared.
**Files:** `client/server/routers/websocket.py:85-87`
**Fix:** `set_active_session(None)` added to the `finally` block.
**Status:** ✅ Fixed

---

### F4 — Disconnected player stays in session player list
**Symptom:** Player closes their phone browser. TV still shows them in the lobby. If they rejoin, they appear twice.
**Root cause:** `phone_ws` disconnect handler called `manager.disconnect(player_id)` but never removed the `Player` object from `session.game.players`.
**Files:** `client/server/phone_ui/router.py:134-141`
**Fix:** Disconnect handler now filters the player out of `session.game.players` and sends a `player_left` message to the TV.
**Status:** ✅ Fixed

---

### F6 — Stale `_sessions` entry after setup failure
**Symptom:** After a game download or import fails, a second join attempt with the same code may fail in unexpected ways.
**Root cause:** `_sessions` could retain a stale entry if a prior session creation failed after partial setup. (In the current flow, the session is stored only after all setup succeeds — this fix is defensive for future code changes.)
**Files:** `client/server/phone_ui/session_registry.py:40-65`
**Fix:** Added `_sessions.pop(game_code, None)` and `_session_game_types.pop(game_code, None)` to both the download failure and import failure cleanup paths.
**Status:** ✅ Fixed

---

### F7 — `send()` exception propagates to caller
**Symptom:** Phone handler crashes mid-message when it tries to notify a TV that has already disconnected. Exception propagates up from `manager.send("tv", ...)`.
**Root cause:** `ConnectionManager.send()` called `websocket.send_json()` with no try/except. If the socket was already closed, the exception propagated to whoever awaited `send()`.
**Files:** `client/server/connection_manager.py:19-24`
**Fix:** `send()` now wraps `send_json()` in `try/except`, logs the failure, disconnects the dead client, and returns `False`. Callers can check the bool but don't need to catch exceptions.
**Status:** ✅ Fixed

---

### F8 — TV silently ignores server error messages
**Symptom:** TV host clicks a game or presses Start. Nothing happens. No feedback. Server logged an error.
**Root cause:** Server sends `{"type": "error", "message": "..."}` on `select_game`/`start_game` failures. The TV `websocket.js` switch had no `case "error"` — it fell through to `default: console.log("Unknown message type")`.
**Files:** `client/tv/src/websocket.js`
**Fix:** Added `case "error"` that calls `showErrorBanner(data.message)`. Banner appears for 5 seconds over whatever screen is active.
**Status:** ✅ Fixed

---

### F9 — Cloud HTTP calls have no timeout
**Symptom:** Joining the game freezes indefinitely. Server appears unresponsive. Phone stuck at "Connecting..." or waiting screen never resolves.
**Root cause:** All `httpx.get()` and `httpx.post()` calls to the cloud server had no `timeout=` parameter. The default httpx behavior has no read timeout. Because these are synchronous calls on the asyncio thread, a slow cloud server blocks ALL WebSocket handling until the HTTP request completes or fails.
**Files:** `client/server/game_downloader.py`, `client/server/session_lease.py`
**Fix:** Added `timeout=15` to every httpx call. A slow cloud server now fails after 15 seconds with a `TimeoutException` that propagates as a normal error.
**Note:** The underlying issue is that synchronous httpx blocks the asyncio event loop (L4). The timeout limits blast radius but doesn't eliminate the problem. See L4.
**Status:** ✅ Fixed

---

### F10 — TV shows no indication of lost server connection
**Symptom:** Client server crashes or restarts. TV shows a frozen game/menu screen with no indication anything is wrong. Game code may blank.
**Root cause:** TV `websocket.js` `onclose` handler only logged to console and started the reconnect timer.
**Files:** `client/tv/src/websocket.js`
**Fix:** `onclose` now calls `showErrorBanner("Connection lost — reconnecting...")`. The banner auto-dismisses when the connection is re-established (`onopen` calls `clearErrorBanner()`).
**Status:** ✅ Fixed

---

### F11 — TV not told when a player disconnects
**Symptom:** Player closes their phone browser mid-lobby. TV lobby still shows them. Player count is wrong.
**Root cause:** `phone_ws` disconnect handler only removed the player from `connection_manager` but never informed the TV.
**Files:** `client/server/phone_ui/router.py:134-141`
**Fix:** Disconnect handler now sends `{"type": "player_left", "player_id": ..., "players": [...]}` to the TV. TV `websocket.js` handles this with `case "player_left"` → calls `showLobby()` with the updated player list.
**Status:** ✅ Fixed

---

### F14 — No player count limit enforced
**Symptom:** More players join than a game supports (e.g., 12 players in an 8-player game). Game logic breaks silently — roles don't distribute evenly, voting counts are wrong, etc.
**Root cause:** `phone_ws` had no check on `len(session.game.players)` before appending a new player.
**Files:** `client/server/phone_ui/router.py:72-81`
**Fix:** Before creating a player, the handler now checks `len(session.game.players) >= getattr(session.game, 'MAX_PLAYERS', 10)`. If full, sends "This game is full." error screen and continues.
**Note:** Games must define `MAX_PLAYERS` on their `Game` class to override the default of 10. Check each game's `models.py` / `game.py`.
**Status:** ✅ Fixed

---

---

### NF1 — Screen loading crashes if `waiting.html` is missing
**Symptom:** Any screen load for an unrecognised name (e.g., a game screen before the ZIP is registered) crashes the phone WebSocket handler with `FileNotFoundError`. Phone disconnects silently and sees "Connecting..." indefinitely.
**Root cause:** `screens.py` `load_screen()` falls back to `waiting.html` on disk. If that file is also missing (deleted, corrupted deploy), `open()` raises and propagates out of the WebSocket handler.
**Files:** `client/server/phone_ui/screens.py`
**Fix:** Added `_FALLBACK_WAITING_HTML` constant (inline HTML). Wrapped the `open()` call in `try/except FileNotFoundError` — returns the inline fallback instead of crashing.
**Status:** ✅ Fixed

---

### NF2 — Generic `except Exception` path didn't notify TV of player disconnect
**Symptom:** If a player's connection throws a non-disconnect exception (malformed message, internal error), the TV lobby still shows the player after they leave. Player count is wrong at game start.
**Root cause:** The `except WebSocketDisconnect` handler called `_cleanup_player()` which removes the player from `session.game.players` and notifies the TV. The `except Exception` path did the removal but skipped the TV notification.
**Files:** `client/server/phone_ui/router.py`
**Fix:** Extracted disconnect logic into `_cleanup_player(player_id, session)` helper. Both exception paths now call it, ensuring consistent TV notification in all disconnect scenarios.
**Status:** ✅ Fixed

---

### NF3 — Electron launch failure silently ignored
**Symptom:** Server starts successfully but no TV window appears. No error is printed. The operator doesn't know the TV client failed to launch (npm not in PATH, missing `tv/` directory, etc.).
**Root cause:** `start_electron_tv()` call in `main.py` had no try/except. Any `subprocess.Popen` failure propagated as an unformatted traceback or silently continued.
**Files:** `client/server/main.py`
**Fix:** Wrapped the call in `try/except Exception`. On failure, prints a clear `[startup] WARNING: Failed to launch TV client: <reason>` and sets `electron_proc = None`. Server continues running so it can be tested without Electron.
**Status:** ✅ Fixed

---

### NF4 — DRM lease expiry callback never registered
**Symptom:** On long games (exceeding the DRM lease TTL), the heartbeat gets a 410 response, stops, and logs a message — but the game session continues running with no valid lease. Resources aren't cleaned up. The next `acquire_lease()` call may fail if the server enforces per-account session limits.
**Root cause:** `session_lease.py` supports a `set_lease_lost_callback()` hook but `session_registry.py` never called it. `_on_lease_lost` was always `None`.
**Files:** `client/server/phone_ui/session_registry.py`, `client/server/session_lease.py`
**Fix:** After session creation, `session_registry.py` now registers a closure that schedules `_lease_expired_cleanup(game_code)` as an asyncio task. That task sends an error message to the TV and all phones, then calls `clear_session()`.
**Status:** ✅ Fixed

---

### NF5 — `ws.send()` TOCTOU race in phone shell
**Symptom:** Player submits a vote or action at the exact moment their network drops. The `readyState` check passes, but `ws.send()` throws `InvalidStateError` before the message goes out. On some mobile browsers this silently crashes the JS context, leaving the UI unresponsive.
**Root cause:** `window.send()` in `shell.html` checked `readyState === OPEN` then called `ws.send()` without a try/catch. Between the check and the call, the connection can close.
**Files:** `client/server/phone_ui/shell.html`
**Fix:** Wrapped `ws.send()` in `try/catch`. On failure, logs `[phone] send failed: <reason> <msg.type>` and continues.
**Status:** ✅ Fixed

---

---

### NF6 — `start_game` with no session sends no error to TV
**Symptom:** TV host presses "Start Game" before any player has joined (or with no game selected). Nothing happens on screen. No error banner, no message. Host doesn't know whether the button registered.
**Root cause:** In `tv_ws()`, the `else:` branch of the `start_game` handler only logged `"No session exists"` to the server console. No `{"type": "error", ...}` was sent back to the TV.
**Files:** `client/server/routers/websocket.py`
**Fix:** Added `await websocket.send_json({"type": "error", "message": "No players have joined yet."})` in the `else:` branch. The existing `case "error"` handler on the TV displays the message as a banner.
**Status:** ✅ Fixed

---

### NF7 — No session cleanup after game ends normally
**Symptom:** After a game finishes and `game_end` is sent, the DRM heartbeat keeps running (lease costs continue), extracted temp files remain on disk, and the completed session stays in `_sessions`. Pressing "Start Game" again logs "Game already started" with no way to replay without a full TV disconnect/reconnect.
**Root cause:** `asyncio.create_task(session.start())` fires the game coroutine and continues. When the coroutine finishes, nothing calls `clear_session()`. The session object is orphaned — started, game_over, but never cleaned up.
**Files:** `client/server/routers/websocket.py`
**Fix:** Wrapped the task in an `_run_session()` coroutine with a `try/finally` that calls `clear_session(game_code)` and `set_active_session(None)` after `session.start()` completes (or raises). After cleanup, new phone joins trigger a fresh session creation, enabling replay on the same game code without server restart.
**Status:** ✅ Fixed

---

### NF8 — TV `sendMessage()` TOCTOU race — unhandled `InvalidStateError`
**Symptom:** Rare. TV host clicks "Select Game" or "Start Game" at the exact moment the WebSocket drops. The `readyState === OPEN` check passes, but `ws.send()` throws `InvalidStateError` before the message goes out. In Electron's renderer process this logs an unhandled exception; the game action is silently lost.
**Root cause:** `sendMessage()` in `websocket.js` checked `readyState` but had no `try/catch` around `ws.send()`. Between the check and the send, the connection can close (same pattern as NF5 on the phone).
**Files:** `client/tv/src/websocket.js`
**Fix:** Wrapped `ws.send()` in `try/catch`. On failure, logs `[ws] send failed: <reason>` and returns.
**Status:** ✅ Fixed

---

### NF9 — Initial join-screen send is outside the try block
**Symptom:** A phone connects and immediately disconnects (network glitch, pre-flight timeout, keep-alive probe). The `await send_screen_ws(websocket, "join")` send raises. The exception is unhandled at the application level — it propagates out of the WebSocket handler entirely, producing an unformatted server-side traceback. No player cleanup is needed (no player was registered yet), but the error is noisy and unexpected.
**Root cause:** `send_screen_ws(websocket, "join")` was called before the `try:` block. The `except WebSocketDisconnect` and `except Exception` handlers below it couldn't catch exceptions raised during the initial send.
**Files:** `client/server/phone_ui/router.py`
**Fix:** Moved `send_screen_ws(websocket, "join")` to the top of the `try:` block. A disconnect during the join screen send is now caught by `except WebSocketDisconnect` (player_id is still None, so no cleanup is needed — correct behavior).
**Status:** ✅ Fixed

---

### NF10 — `credentials.py login()` has no HTTP timeout
**Symptom:** Running `python main.py --login` against an unreachable or slow cloud server blocks indefinitely. The terminal appears frozen with no feedback. The user must Ctrl+C to exit.
**Root cause:** The `httpx.post()` call in `credentials.py:login()` had no `timeout=` parameter. All other `httpx` calls in the codebase were given `timeout=15` as part of the F9 fix, but `login()` was missed because it is in a separate file and only used during the CLI flow.
**Files:** `client/server/credentials.py`
**Fix:** Added `timeout=15` to the `httpx.post()` call in `login()`. Consistent with all other HTTP calls in the codebase.
**Status:** ✅ Fixed

---

### NF11 — Audio never downloaded: stale `EPHEMERAL_GAMES_ROOT` import
**Symptom:** Game audio (narrator, music, SFX) silently never plays. Server logs `[audio] No ephemeral root, skipping audio fetch` on every session even though the ephemeral root exists.
**Root cause:** `audio_server.py` used `from game_downloader import EPHEMERAL_GAMES_ROOT`, which binds the value (`None`) at import time. `init_ephemeral_root()` later reassigns the variable in `game_downloader`'s namespace only — `audio_server`'s copy stays `None` forever, so `fetch_audio()` always early-returns.
**Files:** `client/server/audio_server.py`
**Fix:** Import the module (`import game_downloader`) and read `game_downloader.EPHEMERAL_GAMES_ROOT` at call time.
**Status:** ✅ Fixed

---

### NF12 — `player_id` collision after a player leaves
**Symptom:** Player 1 of 3 leaves the lobby (or disconnects mid-game). A new player joins and gets the same `player_id` as an existing player — screens and votes route to the wrong phone.
**Root cause:** ids were assigned as `p{len(session.game.players) + 1}`. After any removal from the middle of the list, `len()` no longer reflects the highest id in use.
**Files:** `client/server/phone_ui/router.py`
**Fix:** ids now come from a monotonic per-session counter (`session._player_counter`), so they are never reused within a session — including against stashed (disconnected) players.
**Status:** ✅ Fixed

---

### L1 — Player identity now persists across reconnects (stash-and-restore)
**Symptom (before):** A phone disconnect destroyed the player — rejoin produced a fresh player with no role, name, or game state. Mid-game disconnects were permanently disruptive.
**Root cause:** The server had no stable client identity. `player_id` was connection-bound and the `Player` object was discarded on disconnect.
**Files:** `client/server/phone_ui/shell.html`, `client/server/phone_ui/router.py`, `client/server/phone_ui/session_registry.py`
**Fix:** The phone shell stores a device token in `localStorage` (`pb_device_token`) and attaches it to every `join` message. On disconnect, the removed `Player` object is stashed keyed by that token (`_player_stash` in `session_registry`). On rejoin with the same token, the object is re-inserted with all state intact (role, score, position — whatever the game put on it). Disconnect behavior is otherwise unchanged — the player is still removed from `session.game.players`, so vote-wait loops never hang on an absent player. Mid-game rejoiners get the `waiting` screen (the next phase broadcast pushes the correct game screen); sessions may optionally define `async handle_player_reconnect(player_id)` to restore the screen immediately.
**Notes:** One token = one player; a second tab with the same token steals the connection (the superseded handler skips cleanup via a websocket identity check). Private-browsing phones without `localStorage` simply don't get restore behavior.
**Status:** ✅ Fixed

---

### L2 — TV display state resynced on reconnect
**Symptom (before):** If the TV's WebSocket dropped and reconnected, it received a fresh `game_code` but nothing else — the screen stayed frozen at the last phase it saw.
**Root cause:** The server kept no snapshot of what the TV should be showing.
**Files:** `client/server/tv_state.py` (new), `client/server/connection_manager.py`, `client/server/routers/websocket.py`, `client/server/phone_ui/session_registry.py`
**Fix:** `ConnectionManager.send()` records every TV-bound message in `tv_state` (last `game_selected`, last lobby roster, last phase-type message, last `scene_state`) — including messages sent while the TV is disconnected. On TV connect, `tv_ws()` restores the `_active_session` reference (cleared by the F3 disconnect cleanup) and replays the recorded messages in display order. `clear_session()` resets the recorded state. `select_game` responses now go through `manager.send` so they are recorded.
**Notes:** A TV reconnecting *after* a game ended sees the menu, not the final scores — NF7's `clear_session` resets tv_state when the session ends.
**Status:** ✅ Fixed

---

### L3 — Auth tokens now refresh automatically
**Symptom (before):** Tokens (30-day expiry) were never renewed. Long-running or rarely-restarted servers eventually got cascading non-descript 401s on every cloud call.
**Root cause:** No refresh endpoint existed on the cloud server and the client never renewed credentials.
**Files:** `cloud/app/routers/users.py`, `client/server/credentials.py`, `client/server/main.py`, `client/server/session_lease.py`
**Fix:** Cloud gained `POST /users/refresh` (Bearer auth, returns a fresh token). The client refreshes at startup (`asyncio.run`, before uvicorn) and then once every 24h via a FastAPI startup task — a server used at least once a month never expires. `acquire_lease()` now reports 401 as "Auth token invalid or expired — re-run `python main.py --login`" instead of a bare HTTP error.
**Notes:** A token that has already fully expired (>30 days offline) cannot refresh itself — `--login` is still required in that case.
**Status:** ✅ Fixed

---

### L4 — All cloud HTTP calls are now async
**Symptom (before):** Any HTTP call to the cloud (game download, lease, heartbeat, registry) blocked the entire asyncio event loop — phones stuck at "Connecting..." for up to 15s during downloads.
**Root cause:** Synchronous `httpx` calls were made directly from async handlers.
**Files:** `client/server/game_downloader.py`, `session_lease.py`, `audio_server.py`, `game_registry.py`, `credentials.py`, `phone_ui/session_registry.py`, `phone_ui/router.py`, `routers/websocket.py`, `main.py`
**Fix:** Every in-loop call converted to `httpx.AsyncClient` with `await` (still `timeout=15`). The cascade made `get_or_create_session`, `clear_session`, `get_games_list`, and `get_game_info` async. `login()` stays sync (CLI-only, runs before the loop starts). The `atexit` lease release uses a small sync fallback since `atexit` can't run coroutines.
**Status:** ✅ Fixed

---

### L5 — TV queues outbound messages during reconnect
**Symptom (before):** TV actions (select game, press Start) during the reconnect window were silently dropped — the operator had to redo them after reconnect.
**Root cause:** `sendMessage()` checked `readyState` and discarded the message when the socket was down.
**Files:** `client/tv/src/websocket.js`
**Fix:** Messages sent while the socket is down (or whose `ws.send` throws) go into an outbox (cap 20, oldest dropped) and flush in order on `onopen`. Safe server-side: `start_game` is idempotent (`session.started` guard) and `select_game` re-runs cleanly.
**Status:** ✅ Fixed

---

### L6 — Screen-load race eliminated (onload callbacks)
**Symptom (before):** `game_selected` and `phase: ROLE_REVEAL` scheduled their display call via `setTimeout(..., 100)` after injecting `game.js`. On slow hardware the script wasn't ready in 100ms, `window.gameScreen` was `undefined`, and the lobby/role screen silently never rendered.
**Root cause:** Fixed-delay timer instead of a load-completion signal.
**Files:** `client/tv/src/app.js`, `client/tv/src/websocket.js`
**Fix:** `loadScreen()` accepts an `onReady` callback wired to `script.onload`; `loadGameScreen(onReady)` keeps a callback queue so all calls made while `game.js` is loading fire once it has executed. Every game-screen-dependent handler (`game_selected`, all `phase` branches, `vote_result`, `game_state`, `round_end`, `game_end`) now goes through `loadGameScreen(cb)` — which also makes L2's replayed messages render correctly regardless of arrival timing.
**Status:** ✅ Fixed

---

### L7 — MIN_PLAYERS enforced at the connection layer
**Symptom (before):** The TV could start a game with 0 or 1 player; game logic then failed silently (roles not assignable, broken win conditions).
**Root cause:** F14 added a `MAX_PLAYERS` cap but there was no minimum.
**Files:** `cloud/app/games/*/game.py` (all 8 games), `client/server/routers/websocket.py`
**Fix:** Each game class declares `MIN_PLAYERS` (corrupt_a_vegan: 3; all others: 2). `tv_ws()` checks it before starting and sends `"Need at least N players to start."` to the TV error banner. Sessions without the attribute default to 1 (screensavers unaffected).
**Status:** ✅ Fixed

---

## Known Limitations

None open as of the L1–L7 fix round (2026-06-10). New entries go here when found.
