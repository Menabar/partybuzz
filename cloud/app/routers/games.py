from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.game_registry import get_games_list, get_game_info, get_screensavers_list, get_screensaver_info
from app.game_packager import create_game_zip, create_screensaver_zip, create_game_audio_zip, create_screensaver_audio_zip
from app.models.users import User
from app.models.purchases import Purchase
from app.db.session import get_db
from app.auth import get_current_user

router = APIRouter(prefix="/games", tags=["games"])
screensaver_router = APIRouter(prefix="/screensavers", tags=["screensavers"])


@router.get("/")
async def list_games():
    """Public — list all available games with metadata."""
    return get_games_list()


@router.get("/{game_id}")
async def game_info(game_id: str):
    """Public — get metadata for a single game."""
    info = get_game_info(game_id)
    if not info:
        raise HTTPException(status_code=404, detail="Game not found")
    return info


@router.get("/{game_id}/download")
async def download_game(
    game_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Authenticated — download game package. Requires ownership."""
    info = get_game_info(game_id)
    if not info:
        raise HTTPException(status_code=404, detail="Game not found")

    # Check the user owns this game
    owns = db.query(Purchase).filter(
        Purchase.user_id == user.id,
        Purchase.game_id == game_id,
    ).first()
    if not owns:
        raise HTTPException(status_code=403, detail="Game not purchased")

    zip_bytes = create_game_zip(game_id)
    if zip_bytes is None:
        raise HTTPException(status_code=404, detail="Game files not found")

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{game_id}-{info["version"]}.zip"'},
    )


@router.get("/{game_id}/audio")
async def download_game_audio(
    game_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Authenticated — download audio package for a game. Same auth as game download."""
    info = get_game_info(game_id)
    if not info:
        raise HTTPException(status_code=404, detail="Game not found")

    owns = db.query(Purchase).filter(
        Purchase.user_id == user.id,
        Purchase.game_id == game_id,
    ).first()
    if not owns:
        raise HTTPException(status_code=403, detail="Game not purchased")

    zip_bytes = create_game_audio_zip(game_id)
    if zip_bytes is None:
        raise HTTPException(status_code=404, detail="No audio available")

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{game_id}-audio.zip"'},
    )


# --- Screensaver endpoints ---

@screensaver_router.get("/")
async def list_screensavers():
    """Public — list all available screensavers."""
    return get_screensavers_list()


@screensaver_router.get("/{screensaver_id}")
async def screensaver_info(screensaver_id: str):
    """Public — get metadata for a single screensaver."""
    info = get_screensaver_info(screensaver_id)
    if not info:
        raise HTTPException(status_code=404, detail="Screensaver not found")
    return info


@screensaver_router.get("/{screensaver_id}/download")
async def download_screensaver(screensaver_id: str):
    """Public — download screensaver package. Free, no auth required."""
    info = get_screensaver_info(screensaver_id)
    if not info:
        raise HTTPException(status_code=404, detail="Screensaver not found")

    zip_bytes = create_screensaver_zip(screensaver_id)
    if zip_bytes is None:
        raise HTTPException(status_code=404, detail="Screensaver files not found")

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{screensaver_id}-{info["version"]}.zip"'},
    )


@screensaver_router.get("/{screensaver_id}/audio")
async def download_screensaver_audio(screensaver_id: str):
    """Public — download audio package for a screensaver."""
    info = get_screensaver_info(screensaver_id)
    if not info:
        raise HTTPException(status_code=404, detail="Screensaver not found")

    zip_bytes = create_screensaver_audio_zip(screensaver_id)
    if zip_bytes is None:
        raise HTTPException(status_code=404, detail="No audio available")

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{screensaver_id}-audio.zip"'},
    )
