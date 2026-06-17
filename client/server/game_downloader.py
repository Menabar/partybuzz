import atexit
import io
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import httpx

from config import REMOTE_SERVER_URL
from credentials import get_token

EPHEMERAL_GAMES_ROOT = None


def _auth_headers():
    token = get_token()
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def init_ephemeral_root():
    """Create a temp directory for per-session game files.

    Adds it to sys.path so `import games.{game_type}.session` works.
    Also creates a screensavers package for screensaver sessions.
    Registers atexit cleanup to delete the directory on shutdown.
    """
    global EPHEMERAL_GAMES_ROOT
    EPHEMERAL_GAMES_ROOT = tempfile.mkdtemp(prefix="partybuzz_games_")
    games_pkg = Path(EPHEMERAL_GAMES_ROOT) / "games"
    games_pkg.mkdir()
    (games_pkg / "__init__.py").touch()
    screensavers_pkg = Path(EPHEMERAL_GAMES_ROOT) / "screensavers"
    screensavers_pkg.mkdir()
    (screensavers_pkg / "__init__.py").touch()
    sys.path.insert(0, EPHEMERAL_GAMES_ROOT)
    atexit.register(lambda: shutil.rmtree(EPHEMERAL_GAMES_ROOT, ignore_errors=True))
    print(f"[downloader] Ephemeral root: {EPHEMERAL_GAMES_ROOT}")


async def fetch_games_list():
    """Fetch the game registry from Remote-Server (public, no auth needed)."""
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{REMOTE_SERVER_URL}/games/")
    resp.raise_for_status()
    return resp.json()


async def fetch_game(game_id: str) -> dict[str, str]:
    """Download a game ZIP from Remote-Server and extract it for this session.

    Python/data files go to the ephemeral root: {EPHEMERAL_ROOT}/games/{game_id}/
    Screen HTML files are returned in-memory as a dict (not written to disk).

    Returns: {"role": "<html>...", "voting": "<html>...", ...}
    """
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{REMOTE_SERVER_URL}/games/{game_id}/download",
            headers=_auth_headers(),
        )
    resp.raise_for_status()

    games_dir = Path(EPHEMERAL_GAMES_ROOT) / "games"
    game_path = games_dir / game_id

    # Clear any stale files from a previous session of the same game
    if game_path.exists():
        shutil.rmtree(game_path)

    screens = {}

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue

            if info.filename.startswith("screens/"):
                # Read screen HTML into memory, keyed by filename without extension
                rel = info.filename[len("screens/"):]
                name = rel.rsplit(".", 1)[0]  # "role.html" -> "role"
                with zf.open(info) as src:
                    screens[name] = src.read().decode("utf-8")
            else:
                # Extract Python/data files to ephemeral games directory
                dest = games_dir / info.filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(dest, "wb") as dst:
                    dst.write(src.read())

    print(f"[downloader] Downloaded game for session: {game_id} ({len(screens)} screens)")
    return screens


def cleanup_session_files(game_type: str):
    """Delete temp game files and purge from sys.modules."""
    if not EPHEMERAL_GAMES_ROOT:
        return

    game_path = Path(EPHEMERAL_GAMES_ROOT) / "games" / game_type
    if game_path.exists():
        shutil.rmtree(game_path)

    _purge_game_modules(game_type)
    print(f"[downloader] Cleaned up session files: {game_type}")


async def fetch_screensavers_list():
    """Fetch the screensaver registry from Remote-Server (public, no auth needed)."""
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{REMOTE_SERVER_URL}/screensavers/")
    resp.raise_for_status()
    return resp.json()


async def fetch_screensaver(screensaver_id: str) -> dict[str, str]:
    """Download a screensaver ZIP from Remote-Server and extract it for this session.

    Same structure as fetch_game but uses the screensavers endpoint (no auth needed).
    """
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{REMOTE_SERVER_URL}/screensavers/{screensaver_id}/download")
    resp.raise_for_status()

    screensavers_dir = Path(EPHEMERAL_GAMES_ROOT) / "screensavers"
    screensaver_path = screensavers_dir / screensaver_id

    if screensaver_path.exists():
        shutil.rmtree(screensaver_path)

    screens = {}

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue

            if info.filename.startswith("screens/"):
                rel = info.filename[len("screens/"):]
                name = rel.rsplit(".", 1)[0]
                with zf.open(info) as src:
                    screens[name] = src.read().decode("utf-8")
            else:
                dest = screensavers_dir / info.filename
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(dest, "wb") as dst:
                    dst.write(src.read())

    print(f"[downloader] Downloaded screensaver for session: {screensaver_id} ({len(screens)} screens)")
    return screens


def cleanup_screensaver_files(screensaver_type: str):
    """Delete temp screensaver files and purge from sys.modules."""
    if not EPHEMERAL_GAMES_ROOT:
        return

    screensaver_path = Path(EPHEMERAL_GAMES_ROOT) / "screensavers" / screensaver_type
    if screensaver_path.exists():
        shutil.rmtree(screensaver_path)

    prefix = f"screensavers.{screensaver_type}"
    to_remove = [k for k in sys.modules if k == prefix or k.startswith(prefix + ".")]
    for k in to_remove:
        del sys.modules[k]
    if to_remove:
        print(f"[downloader] Purged {len(to_remove)} module(s) for '{screensaver_type}' from sys.modules")
    print(f"[downloader] Cleaned up screensaver session files: {screensaver_type}")


def _purge_game_modules(game_type: str):
    """Remove games.{game_type}.* from sys.modules so reimport works next session."""
    prefix = f"games.{game_type}"
    to_remove = [k for k in sys.modules if k == prefix or k.startswith(prefix + ".")]
    for k in to_remove:
        del sys.modules[k]
    if to_remove:
        print(f"[downloader] Purged {len(to_remove)} module(s) for '{game_type}' from sys.modules")
