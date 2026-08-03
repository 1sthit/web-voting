"""
Vote package repository — source of truth for price→vote conversion.
Only active packages for an event are ever returned to clients.
"""
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.vote_package import VotePackage


async def list_packages(session: AsyncSession, event_id: str, active_only: bool = True) -> Sequence[VotePackage]:
    stmt = (
        select(VotePackage)
        .where(VotePackage.event_id == event_id, VotePackage.deleted_at.is_(None))
        .order_by(VotePackage.price.asc())
    )
    if active_only:
        stmt = stmt.where(VotePackage.is_active.is_(True))
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_package(session: AsyncSession, event_id: str, code: str) -> Optional[VotePackage]:
    stmt = select(VotePackage).where(
        VotePackage.event_id == event_id,
        VotePackage.code == code,
        VotePackage.is_active.is_(True),
        VotePackage.deleted_at.is_(None),
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
