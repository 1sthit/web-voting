"""Payment schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.enums.payment_channel import PaymentChannel
from app.enums.payment_gateway import PaymentGateway
from app.enums.payment_status import PaymentStatus


class PaymentCreate(BaseModel):
    event_id: str = Field(min_length=1, max_length=40)
    team_id: str = Field(min_length=1, max_length=40)
    package_id: Optional[str] = Field(default=None, min_length=1, max_length=40)
    qty: int = Field(ge=1)
    voter_name: Optional[str] = Field(default=None, max_length=100)
    voter_email: Optional[str] = Field(default=None, max_length=255)
    voter_phone: str = Field(min_length=1, max_length=20)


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
    payment_gateway: PaymentGateway
    payment_channel: Optional[PaymentChannel] = None
    currency: str
    signature_key: Optional[str] = None
    qris_url: Optional[str] = None
    qr_string: Optional[str] = None
    expires_at: Optional[datetime] = None
    webhook_received_at: Optional[datetime] = None
    settled_at: Optional[datetime] = None
    created_at: datetime
    message: str = ""
