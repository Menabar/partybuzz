"""Audio file management — downloads audio ZIP from cloud, extracts to disk, serves via HTTP."""

import io
import shutil
import zipfile
from pathlib import Path

import httpx

from config import REMOTE_SERVER_URL
from credentials import get_token
# Import the module (not the name) — EPHEMERAL_GAMES_ROOT is set after import
# by init_ephemeral_root(), so a from-import would bind a stale None.
import game_downloader

_audio_dir = None  # Path to extracted audio files


def _auth_headers():
    token = get_token()
    return {"Authorization": f"Bearer {token}"} if token else {}


async def fetch_audio(content_id: str, content_type: str = "games"):
    """Download and extract audio ZIP for a game or screensaver session.

    content_type: "games" or "screensavers"
    """
    global _audio_dir
    if not game_downloader.EPHEMERAL_GAMES_ROOT:
        print("[audio] No ephemeral root, skipping audio fetch")
        return

    endpoint = f"/{content_type}/{content_id}/audio"
    headers = _auth_headers() if content_type == "games" else {}

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{REMOTE_SERVER_URL}{endpoint}", headers=headers)
        if resp.status_code == 404:
            print(f"[audio] No audio available for {content_id}")
            return
        resp.raise_for_status()
    except Exception as e:
        print(f"[audio] Failed to fetch audio for {content_id}: {e}")
        return

    _audio_dir = Path(game_downloader.EPHEMERAL_GAMES_ROOT) / "audio"
    if _audio_dir.exists():
        shutil.rmtree(_audio_dir)
    _audio_dir.mkdir(parents=True)

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        zf.extractall(_audio_dir)

    print(f"[audio] Extracted audio to {_audio_dir}")


def get_audio_path(category: str, filename: str):
    """Resolve an audio file path. Checks game-specific first, then shared.

    category: e.g. "narrators/default", "music", "sfx"
    filename: e.g. "voting_starts.mp3"

    Returns Path or None.
    """
    if not _audio_dir:
        return None

    # Game-specific first
    game_path = _audio_dir / "game" / category / filename
    if game_path.is_file():
        return game_path

    # Shared fallback
    shared_path = _audio_dir / "shared" / category / filename
    if shared_path.is_file():
        return shared_path

    return None


def cleanup_audio():
    """Delete extracted audio files."""
    global _audio_dir
    if _audio_dir and _audio_dir.exists():
        shutil.rmtree(_audio_dir)
        print("[audio] Cleaned up audio files")
    _audio_dir = None
