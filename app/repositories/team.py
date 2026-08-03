"""
Team repository — all DB queries for teams live here.
Vote counts are aggregated from vote_logs (never derived from amount).
"""
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.team import Team
from app.models.vote_log import VoteLog


async def get_team(session: AsyncSession, team_id: str) -> Optional[Team]:
    return await session.get(Team, team_id)


async def list_teams(session: AsyncSession, event_id: str) -> Sequence[Team]:
    stmt = (
        select(Team)
        .where(Team.event_id == event_id, Team.deleted_at.is_(None))
        .order_by(Team.sort_order.asc(), Team.name.asc())
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_team_votes(session: AsyncSession, team_id: str) -> int:
    stmt = select(func.coalesce(func.sum(VoteLog.votes), 0)).where(VoteLog.team_id == team_id)
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def get_teams_with_votes(
    session: AsyncSession, event_id: str
) -> Sequence[tuple[Team, int]]:
    """Return (team, vote_count) pairs ordered by votes DESC, then name."""
    subq = (
        select(VoteLog.team_id, func.coalesce(func.sum(VoteLog.votes), 0).label("total_votes"))
        .group_by(VoteLog.team_id)
        .subquery()
    )
    stmt = (
        select(Team, func.coalesce(subq.c.total_votes, 0))
        .outerjoin(subq, subq.c.team_id == Team.id)
        .where(Team.event_id == event_id, Team.deleted_at.is_(None))
        .order_by(func.coalesce(subq.c.total_votes, 0).desc(), Team.name.asc())
    )
    result = await session.execute(stmt)
    return result.all()
