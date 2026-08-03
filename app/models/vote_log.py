"""
Vote log model — one row per granted vote batch, created only after a
payment reaches SUCCESS status. Immutable history; no hard delete.
"""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.utils import new_id


class VoteLog(Base):
    __tablename__ = "vote_logs"

    id: Mapped[str] = mapped_column(
        String(40), primary_key=True, default=lambda: new_id("vlog")
    )
    payment_id: Mapped[str] = mapped_column(
        ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    team_id: Mapped[str] = mapped_column(
        ForeignKey("teams.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    event_id: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    votes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )

    payment: Mapped["Payment"] = relationship(back_populates="vote_logs")  # noqa: F821
    team: Mapped["Team"] = relationship(back_populates="vote_logs")  # noqa: F821
