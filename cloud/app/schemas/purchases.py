from datetime import datetime
from pydantic import BaseModel


class PurchaseCreate(BaseModel):
    game_id: str


class PurchaseRead(BaseModel):
    id: int
    user_id: int
    game_id: str
    purchased_at: datetime

    class Config:
        from_attributes = True
