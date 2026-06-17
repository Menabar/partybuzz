from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.users import User
from app.models.purchases import Purchase
from app.schemas.users import UserCreate, UserLogin, UserRead, Token
from app.schemas.purchases import PurchaseRead
from app.auth import hash_password, verify_password, create_token, get_current_user

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=Token)
def register(body: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=body.email,
        name=body.name,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {"access_token": create_token(user.id)}


@router.post("/login", response_model=Token)
def login(body: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {"access_token": create_token(user.id)}


@router.post("/refresh", response_model=Token)
def refresh_token(user: User = Depends(get_current_user)):
    """Exchange a valid token for a fresh one (resets the 30-day expiry)."""
    return {"access_token": create_token(user.id)}


@router.get("/me", response_model=UserRead)
def me(user: User = Depends(get_current_user)):
    return user


@router.get("/me/purchases", response_model=list[PurchaseRead])
def my_purchases(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Purchase).filter(Purchase.user_id == user.id).all()


@router.get("/me/games")
def my_games(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """List game IDs the user owns."""
    purchases = db.query(Purchase.game_id).filter(Purchase.user_id == user.id).all()
    return [p.game_id for p in purchases]
