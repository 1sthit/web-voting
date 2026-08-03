"""
Vote log repository — immutable vote records. Queries only; no updates/deletes.
"""
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.vote_log import VoteLog


async def create_vote_log(
    session: AsyncSession,
    *,
    payment_id: str,
    team_id: str,
    event_id: str,
    votes: int,
) -> VoteLog:
    log = VoteLog(payment_id=payment_id, team_id=team_id, event_id=event_id, votes=votes)
    session.add(log)
    await session.flush()
    return log


async def get_total_votes(session: AsyncSession, event_id: Optional[str] = None) -> int:
    stmt = select(func.coalesce(func.sum(VoteLog.votes), 0))
    if event_id:
        stmt = stmt.where(VoteLog.event_id == event_id)
    result = await session.execute(stmt)
    return int(result.scalar_one())
