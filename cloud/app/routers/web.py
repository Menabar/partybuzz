from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.users import User
from app.models.purchases import Purchase
from app.game_registry import get_games_list, get_game_info, get_screensavers_list, get_screensaver_info
from app.auth import (
    hash_password, verify_password, create_token,
    get_current_user_from_cookie, COOKIE_NAME,
)

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def home(request: Request, user=Depends(get_current_user_from_cookie)):
    featured = [g for g in get_games_list() if g["playable"]][:4]
    scenes = get_screensavers_list()
    return templates.TemplateResponse("home.html", {"request": request, "user": user, "featured": featured, "scenes": scenes})


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request, user=Depends(get_current_user_from_cookie)):
    if user:
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse("register.html", {"request": request, "user": None, "error": None})


@router.post("/register", response_class=HTMLResponse)
async def register_submit(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == email).first():
        return templates.TemplateResponse("register.html", {
            "request": request, "user": None, "error": "Email already registered.",
        })

    user = User(email=email, name=name, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(user.id)
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie(COOKIE_NAME, token, httponly=True, max_age=30 * 86400, samesite="lax")
    return response


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, user=Depends(get_current_user_from_cookie)):
    if user:
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request, "user": None, "error": None})


@router.post("/login", response_class=HTMLResponse)
async def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse("login.html", {
            "request": request, "user": None, "error": "Invalid email or password.",
        })

    token = create_token(user.id)
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie(COOKIE_NAME, token, httponly=True, max_age=30 * 86400, samesite="lax")
    return response


@router.get("/logout")
async def logout():
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(COOKIE_NAME)
    return response


@router.get("/catalog", response_class=HTMLResponse)
async def catalog(request: Request, user=Depends(get_current_user_from_cookie), db: Session = Depends(get_db)):
    games = get_games_list()
    owned_ids = set()
    if user:
        purchases = db.query(Purchase.game_id).filter(Purchase.user_id == user.id).all()
        owned_ids = {p.game_id for p in purchases}

    scenes = get_screensavers_list()
    return templates.TemplateResponse("catalog.html", {
        "request": request, "user": user, "games": games, "owned_ids": owned_ids, "scenes": scenes,
    })


@router.get("/catalog/{game_id}", response_class=HTMLResponse)
async def game_detail(
    request: Request,
    game_id: str,
    user=Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    # Check games first, then screensavers
    game = get_game_info(game_id)
    is_scene = False
    if not game:
        game = get_screensaver_info(game_id)
        is_scene = True
    if not game:
        return RedirectResponse("/catalog", status_code=303)

    is_free = game.get("free", False)
    owned = is_free  # Free items are always "owned"
    if not is_free and user:
        owned = db.query(Purchase).filter(
            Purchase.user_id == user.id, Purchase.game_id == game_id
        ).first() is not None

    return templates.TemplateResponse("game_detail.html", {
        "request": request, "user": user, "game": game,
        "owned": owned, "is_free": is_free, "is_scene": is_scene,
        "message": None, "error": None,
    })


@router.post("/catalog/{game_id}/purchase", response_class=HTMLResponse)
async def purchase_game(
    request: Request,
    game_id: str,
    user=Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    if not user:
        return RedirectResponse("/login", status_code=303)

    game = get_game_info(game_id)
    if not game:
        return RedirectResponse("/catalog", status_code=303)

    existing = db.query(Purchase).filter(
        Purchase.user_id == user.id, Purchase.game_id == game_id
    ).first()
    if existing:
        return templates.TemplateResponse("game_detail.html", {
            "request": request, "user": user, "game": game,
            "owned": True, "message": None, "error": "You already own this game.",
        })

    purchase = Purchase(user_id=user.id, game_id=game_id)
    db.add(purchase)
    db.commit()

    return templates.TemplateResponse("game_detail.html", {
        "request": request, "user": user, "game": game,
        "owned": True, "message": "Game purchased!", "error": None,
    })


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    user=Depends(get_current_user_from_cookie),
    db: Session = Depends(get_db),
):
    if not user:
        return RedirectResponse("/login", status_code=303)

    purchase_rows = db.query(Purchase).filter(Purchase.user_id == user.id).all()
    purchases = []
    for p in purchase_rows:
        info = get_game_info(p.game_id)
        if info:
            purchases.append(info)

    return templates.TemplateResponse("dashboard.html", {
        "request": request, "user": user, "purchases": purchases,
    })
