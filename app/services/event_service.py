"""
Event & team business logic (service layer) — public + admin CRUD.
Routers call these services; queries stay in repositories.
"""
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event, EventStatus
from app.models.team import Team
from app.repositories import event as event_repo
from app.repositories import team as team_repo
from app.repositories import vote_package as package_repo
from app.schemas.event import EventCreate, EventUpdate
from app.schemas.team import TeamCreate, TeamUpdate
from app.utils import new_id


async def get_active_event(session: AsyncSession) -> Event:
    event = await event_repo.get_active_event(session)
    if not event:
        raise HTTPException(status_code=404, detail="Belum ada event yang sedang berlangsung")
    return event


async def get_event_or_404(session: AsyncSession, event_id: str) -> Event:
    event = await event_repo.get_event(session, event_id)
    if not event or event.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan")
    return event


async def require_voting_open(event: Event) -> None:
    """Business rule: vote hanya bisa dibuat saat event berstatus Voting Open."""
    if not event.is_voting_open:
        raise HTTPException(status_code=400, detail="Voting untuk event ini sedang ditutup")


async def get_team_or_404(session: AsyncSession, team_id: str, event_id: Optional[str] = None) -> Team:
    team = await team_repo.get_team(session, team_id)
    if not team or team.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Tim tidak ditemukan")
    if event_id is not None and team.event_id != event_id:
        raise HTTPException(status_code=404, detail="Tim tidak ditemukan pada event ini")
    return team


async def build_leaderboard(session: AsyncSession, event_id: str, limit: Optional[int] = None) -> dict:
    """Return leaderboard payload ordered by votes desc, with ranking.
    Trend dihitung dari perubahan peringkat vs snapshot sebelumnya (v1: 'same')."""
    event = await get_event_or_404(session, event_id)
    pairs = await team_repo.get_teams_with_votes(session, event_id)
    entries = []
    for rank, (team, votes) in enumerate(pairs, start=1):
        if limit is not None and rank > limit:
            break
        entries.append(
            {
                "rank": rank,
                "team_id": team.id,
                "name": team.name,
                "school": team.school,
                "votes": votes,
                "trend": "same",
            }
        )
    return {"event_id": event.id, "event_name": event.name, "entries": entries}


# --- Admin: Event CRUD ------------------------------------------------------
async def create_event(session: AsyncSession, payload: EventCreate) -> Event:
    event = Event(
        id=new_id("evt"),
        name=payload.name,
        description=payload.description,
        status=payload.status,
        opens_at=payload.opens_at,
        closes_at=payload.closes_at,
    )
    session.add(event)
    await session.flush()
    return event


async def update_event(session: AsyncSession, event_id: str, payload: EventUpdate) -> Event:
    event = await get_event_or_404(session, event_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None or field in ("description", "opens_at", "closes_at"):
            setattr(event, field, value)
    await session.flush()
    return event


async def soft_delete_event(session: AsyncSession, event_id: str) -> None:
    event = await get_event_or_404(session, event_id)
    event.deleted_at = new_datetime()
    await session.flush()


def new_datetime():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc)


# --- Admin: Team CRUD -------------------------------------------------------
async def create_team(session: AsyncSession, payload: TeamCreate) -> Team:
    await get_event_or_404(session, payload.event_id)
    team = Team(
        id=new_id("tm"),
        event_id=payload.event_id,
        name=payload.name,
        school=payload.school,
        description=payload.description,
        logo_url=payload.logo_url,
        sort_order=payload.sort_order,
    )
    session.add(team)
    await session.flush()
    return team


async def update_team(session: AsyncSession, event_id: str, team_id: str, payload: TeamUpdate) -> Team:
    team = await get_team_or_404(session, team_id, event_id)
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if value is not None or field in ("school", "description", "logo_url"):
            setattr(team, field, value)
    await session.flush()
    return team


async def soft_delete_team(session: AsyncSession, event_id: str, team_id: str) -> None:
    team = await get_team_or_404(session, team_id, event_id)
    team.deleted_at = new_datetime()
    await session.flush()
