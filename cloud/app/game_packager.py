import io
import zipfile
from pathlib import Path

GAMES_DIR = Path(__file__).parent / "games"
SCREENSAVERS_DIR = Path(__file__).parent / "screensavers"
AUDIO_DIR = Path(__file__).parent / "audio"


def _valid_id(content_id: str) -> bool:
    """Validate content_id is safe (alphanumeric + underscore only)."""
    return bool(content_id) and all(c.isalnum() or c == '_' for c in content_id)


def _create_zip(content_id: str, base_dir: Path) -> bytes:
    """Create an in-memory ZIP of a content package (game or screensaver).

    Structure inside the ZIP:
      {content_id}/       — Python code + data files
      screens/            — Phone UI HTML templates (if any)

    Excludes __pycache__ and audio/ directories (audio is packaged separately).
    """
    if not _valid_id(content_id):
        return None
    content_path = base_dir / content_id
    if not content_path.is_dir():
        return None

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for file in content_path.rglob("*"):
            if file.is_file() and "__pycache__" not in file.parts and "audio" not in file.parts:
                rel = file.relative_to(content_path)
                if rel.parts[0] == "screens":
                    arcname = str(rel)
                else:
                    arcname = f"{content_id}/{rel}"
                zf.write(file, arcname)

    return buf.getvalue()


def _create_audio_zip(content_id: str, base_dir: Path) -> bytes:
    """Create an in-memory ZIP of audio assets for a content package.

    Structure inside the ZIP:
      shared/narrators/default/file.mp3   — from cloud/app/audio/
      shared/music/file.mp3
      shared/sfx/file.mp3
      game/narrators/default/file.mp3     — from {base_dir}/{content_id}/audio/
      game/music/file.mp3
      game/sfx/file.mp3

    Uses ZIP_STORED since MP3s don't compress further.
    """
    if not _valid_id(content_id):
        return None

    buf = io.BytesIO()
    has_files = False

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        # Shared audio library
        if AUDIO_DIR.is_dir():
            for file in AUDIO_DIR.rglob("*"):
                if file.is_file():
                    rel = file.relative_to(AUDIO_DIR)
                    zf.write(file, f"shared/{rel}")
                    has_files = True

        # Per-game/scene audio
        content_audio = base_dir / content_id / "audio"
        if content_audio.is_dir():
            for file in content_audio.rglob("*"):
                if file.is_file():
                    rel = file.relative_to(content_audio)
                    zf.write(file, f"game/{rel}")
                    has_files = True

    if not has_files:
        return None

    return buf.getvalue()


def create_game_zip(game_id: str) -> bytes:
    return _create_zip(game_id, GAMES_DIR)


def create_screensaver_zip(screensaver_id: str) -> bytes:
    return _create_zip(screensaver_id, SCREENSAVERS_DIR)


def create_game_audio_zip(game_id: str) -> bytes:
    return _create_audio_zip(game_id, GAMES_DIR)


def create_screensaver_audio_zip(screensaver_id: str) -> bytes:
    return _create_audio_zip(screensaver_id, SCREENSAVERS_DIR)
