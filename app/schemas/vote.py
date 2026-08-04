"""Vote package schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class VotePackageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_id: str
    code: str
    label: str
    price: int = Field(ge=0)
    votes: int = Field(ge=0)
    bonus_votes: int = 0
    unit_price: Optional[int] = None
    sort_order: int = 0
    is_active: bool = True
    created_at: datetime


class LeaderboardEntry(BaseModel):
    rank: int
    team_id: str
    name: str
    school: str | None = None
    votes: int
    trend: str = "same"


class LeaderboardOut(BaseModel):
    event_id: str
    event_name: str
    updated_at: datetime
    entries: list[LeaderboardEntry]
