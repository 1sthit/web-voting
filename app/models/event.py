"""
Event model — one row per competition/event.
Status lifecycle: Draft → Published → Voting Open → Voting Closed → Finished → Archived.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.enums.event_status import EventStatus
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin
from app.utils import new_id


class Event(TimestampMixin, SoftDeleteMixin, UUIDMixin, Base):
    __tablename__ = "events"

    id: Mapped[str] = mapped_column(
        String(40), primary_key=True, default=lambda: new_id("evt")
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    slug: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True, index=True)
    banner_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="IDR", nullable=False)
    price_per_vote: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    max_vote_per_transaction: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[EventStatus] = mapped_column(
        Enum(EventStatus, name="event_status"),
        default=EventStatus.DRAFT,
        nullable=False,
        index=True,
    )
    opens_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closes_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    teams: Mapped[list["Team"]] = relationship(  # noqa: F821
        back_populates="event", cascade="all, delete-orphan"
    )
    vote_packages: Mapped[list["VotePackage"]] = relationship(  # noqa: F821
        back_populates="event", cascade="all, delete-orphan"
    )

    @property
    def is_voting_open(self) -> bool:
        return self.status == EventStatus.VOTING_OPEN
