"""
Vote package model — the single source of truth for price → vote conversion.
Business rule: votes are NEVER derived from payment amount directly; they
always come from this table. vote_snapshot is stored on each payment so
future package changes never alter past transactions.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin
from app.utils import new_id


class VotePackage(TimestampMixin, SoftDeleteMixin, UUIDMixin, Base):
    __tablename__ = "vote_packages"

    id: Mapped[str] = mapped_column(
        String(40), primary_key=True, default=lambda: new_id("vp")
    )
    event_id: Mapped[str] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    votes: Mapped[int] = mapped_column(Integer, nullable=False)
    bonus_votes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit_price: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    event: Mapped["Event"] = relationship(back_populates="vote_packages")  # noqa: F821

    __table_args__ = (
        UniqueConstraint("event_id", "code", name="uq_vote_package_event_code"),
    )
