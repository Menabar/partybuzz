from fastapi import FastAPI
from router import router as corrupt_router

app = FastAPI()
app.include_router(corrupt_router)
