import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.users import User
from app.models.purchases import Purchase
from app.models.sessions import GameSession
from app.auth import get_current_user

router = APIRouter(prefix="/sessions", tags=["sessions"])

HEARTBEAT_TIMEOUT = timedelta(minutes=5)
SESSION_MAX_DURATION = timedelta(hours=8)


def _now():
    # Return naive UTC — SQLite strips timezone info, so we must stay
    # consistent to avoid naive vs aware comparison errors.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _cleanup_stale(db: Session, user_id: int):
    """Remove sessions that have expired or missed heartbeat."""
    now = _now()
    stale = db.query(GameSession).filter(
        GameSession.user_id == user_id,
    ).all()
    for s in stale:
        if s.expires_at < now or s.last_heartbeat < now - HEARTBEAT_TIMEOUT:
            db.delete(s)
    db.commit()


class StartRequest(BaseModel):
    game_id: str


class StartResponse(BaseModel):
    session_id: str
    expires_at: datetime


class HeartbeatRequest(BaseModel):
    session_id: str


@router.post("/start", response_model=StartResponse)
def start_session(
    body: StartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Acquire a session lease. Only 1 active session per user."""
    # Clean up any stale sessions first
    _cleanup_stale(db, user.id)

    # Check for existing active session
    active = db.query(GameSession).filter(GameSession.user_id == user.id).first()
    if active:
        raise HTTPException(
            status_code=409,
            detail=f"Active session already exists for game '{active.game_id}'. "
                   f"End it first or wait for it to expire.",
        )

    # Verify user owns the game
    owns = db.query(Purchase).filter(
        Purchase.user_id == user.id,
        Purchase.game_id == body.game_id,
    ).first()
    if not owns:
        raise HTTPException(status_code=403, detail="Game not purchased")

    now = _now()
    session = GameSession(
        id=str(uuid.uuid4()),
        user_id=user.id,
        game_id=body.game_id,
        started_at=now,
        last_heartbeat=now,
        expires_at=now + SESSION_MAX_DURATION,
    )
    try:
        db.add(session)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Active session already exists (concurrent request).",
        )

    return {"session_id": session.id, "expires_at": session.expires_at}


@router.post("/heartbeat")
def heartbeat(
    body: HeartbeatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Extend a session lease. Call every 60 seconds."""
    session = db.query(GameSession).filter(
        GameSession.id == body.session_id,
        GameSession.user_id == user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    now = _now()
    if session.expires_at < now:
        db.delete(session)
        db.commit()
        raise HTTPException(status_code=410, detail="Session expired")

    session.last_heartbeat = now
    db.commit()

    return {"status": "ok", "expires_at": session.expires_at}


@router.post("/end")
def end_session(
    body: HeartbeatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Release a session lease."""
    session = db.query(GameSession).filter(
        GameSession.id == body.session_id,
        GameSession.user_id == user.id,
    ).first()
    if session:
        db.delete(session)
        db.commit()

    return {"status": "ended"}
