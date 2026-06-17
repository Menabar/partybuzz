from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.users import User
from app.models.purchases import Purchase
from app.schemas.purchases import PurchaseCreate, PurchaseRead
from app.game_registry import get_game_info
from app.auth import get_current_user

router = APIRouter(prefix="/purchases", tags=["purchases"])


@router.post("/", response_model=PurchaseRead)
def purchase_game(body: PurchaseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Record a game purchase for the authenticated user."""
    # Verify game exists
    if not get_game_info(body.game_id):
        raise HTTPException(status_code=404, detail="Game not found")

    # Check not already owned
    existing = db.query(Purchase).filter(
        Purchase.user_id == user.id,
        Purchase.game_id == body.game_id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Game already purchased")

    purchase = Purchase(user_id=user.id, game_id=body.game_id)
    db.add(purchase)
    db.commit()
    db.refresh(purchase)
    return purchase
