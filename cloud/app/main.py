from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.db.session import engine
from app.db.base import Base
from app.models.users import User
from app.models.purchases import Purchase
from app.models.sessions import GameSession
from app.routers.users import router as users_router
from app.routers.purchases import router as purchases_router
from app.routers.games import router as games_router, screensaver_router
from app.routers.sessions import router as sessions_router
from app.routers.web import router as web_router

app = FastAPI()

app.mount("/static", StaticFiles(directory="app/static"), name="static")

Base.metadata.create_all(bind=engine)

# API routers
app.include_router(users_router)
app.include_router(purchases_router)
app.include_router(games_router)
app.include_router(screensaver_router)
app.include_router(sessions_router)

# Web pages (must be last — has catch-all-ish routes like /)
app.include_router(web_router)
