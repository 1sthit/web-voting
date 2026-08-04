"""
Event repository — all DB queries for events live here (no business logic).
"""
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.enums.event_status import EventStatus


async def get_event(session: AsyncSession, event_id: str) -> Optional[Event]:
    return await session.get(Event, event_id)


async def get_by_slug(session: AsyncSession, slug: str) -> Optional[Event]:
    stmt = select(Event).where(Event.slug == slug, Event.deleted_at.is_(None))
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_active_event(session: AsyncSession) -> Optional[Event]:
    """Most recently created event with voting_open status."""
    stmt = (
        select(Event)
        .where(Event.status == EventStatus.VOTING_OPEN, Event.deleted_at.is_(None))
        .order_by(Event.created_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_events(
    session: AsyncSession, status: Optional[EventStatus] = None, limit: int = 100
) -> Sequence[Event]:
    stmt = select(Event).where(Event.deleted_at.is_(None)).order_by(Event.created_at.desc())
    if status is not None:
        stmt = stmt.where(Event.status == status)
    stmt = stmt.limit(limit)
    result = await session.execute(stmt)
    return result.scalars().all()
