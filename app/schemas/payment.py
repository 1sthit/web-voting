"""Payment schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.payment import PaymentStatus


class PaymentCreate(BaseModel):
    team_id: str = Field(min_length=1, max_length=40)
    package_code: str = Field(min_length=1, max_length=40)
    qty: int = Field(ge=1, le=100)
    user_email: Optional[str] = Field(default=None, max_length=255)


class PaymentOut(BaseModel):
    id: str
    invoice_id: str
    team_id: str
    team_name: str
    event_id: str
    package_code: str
    package_label: str
    qty: int
    amount: int
    votes: int
    status: PaymentStatus
    qris_url: Optional[str] = None
    qr_string: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    message: str = ""
