"""
Frontend page routes (SSR HTML via Jinja2).

Per CLAUDE.md rules: routers only receive requests and return responses.
Data sekarang berasal dari service + repository (database) — demo_data
tidak dipakai lagi.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.event import EventStatus
from app.repositories import event as event_repo
from app.repositories import team as team_repo
from app.repositories import vote_package as package_repo
from app.services import event_service

router = APIRouter()


def csrf_token_getter(request: Request) -> str:
    return request.cookies.get(settings.CSRF_COOKIE_NAME, "")


templates = Jinja2Templates(directory="app/templates", context_processors=[lambda request: {"csrf_token": lambda: csrf_token_getter(request)}])

_STATUS_LABELS = {
    EventStatus.DRAFT: "Draft",
    EventStatus.PUBLISHED: "Published",
    EventStatus.VOTING_OPEN: "Voting Open",
    EventStatus.VOTING_CLOSED: "Voting Closed",
    EventStatus.FINISHED: "Finished",
    EventStatus.ARCHIVED: "Archived",
}


async def _public_event(session: AsyncSession):
    """Featured event: voting_open yang terbaru, fallback ke event pertama."""
    event = await event_repo.get_active_event(session)
    if event:
        return event
    events = await event_repo.list_events(session, limit=1)
    return events[0] if events else None


def _event_dict(event) -> dict:
    return {
        "id": event.id,
        "name": event.name,
        "status": _STATUS_LABELS.get(event.status, event.status.value),
        "status_code": event.status.value,
        "description": event.description or "",
        "closes_at": event.closes_at.isoformat() if event.closes_at else None,
    }


def _team_dict(team, votes: int, rank: int) -> dict:
    return {
        "id": team.id,
        "rank": rank,
        "name": team.name,
        "school": team.school or "",
        "votes": votes,
        "trend": "same",
    }


def _package_dict(pkg) -> dict:
    return {
        "code": pkg.code,
        "label": pkg.label,
        "price": pkg.price,
        "votes": pkg.votes,
    }


@router.get("/")
async def landing(request: Request, session: AsyncSession = Depends(get_db)):
    event = await _public_event(session)
    leaderboard = []
    if event:
        leaderboard = (await event_service.build_leaderboard(session, event.id, limit=3))["entries"]
    return templates.TemplateResponse(
        request,
        "pages/landing.html",
        {
            "event": _event_dict(event) if event else None,
            "leaderboard": leaderboard,
        },
    )


@router.get("/events")
async def events_list(request: Request, session: AsyncSession = Depends(get_db)):
    event = await _public_event(session)
    teams = []
    if event:
        pairs = await team_repo.get_teams_with_votes(session, event.id)
        teams = [_team_dict(team, votes, rank) for rank, (team, votes) in enumerate(pairs, start=1)]
    return templates.TemplateResponse(
        request,
        "pages/events.html",
        {"event": _event_dict(event) if event else None, "teams": teams},
    )


@router.get("/events/{event_id}/vote/{team_id}")
async def vote_page(
    request: Request,
    event_id: str,
    team_id: str,
    session: AsyncSession = Depends(get_db),
):
    event = await event_repo.get_event(session, event_id)
    if not event or event.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Event tidak ditemukan")
    team = await team_repo.get_team(session, team_id)
    if not team or team.deleted_at is not None or team.event_id != event_id:
        raise HTTPException(status_code=404, detail="Tim tidak ditemukan")

    if event.status != EventStatus.VOTING_OPEN:
        return templates.TemplateResponse(
            request,
            "pages/voting_closed.html",
            {"event": _event_dict(event)},
            status_code=200,
        )

    rank_pairs = await team_repo.get_teams_with_votes(session, event_id)
    rank = next((i for i, (t, _) in enumerate(rank_pairs, start=1) if t.id == team_id), 1)

    return templates.TemplateResponse(
        request,
        "pages/vote.html",
        {
            "event": _event_dict(event),
            "team": _team_dict(team, 0, rank),
        },
    )


@router.get("/leaderboard")
async def leaderboard(request: Request, session: AsyncSession = Depends(get_db)):
    event = await _public_event(session)
    entries = []
    if event:
        entries = (await event_service.build_leaderboard(session, event.id))["entries"]
    return templates.TemplateResponse(
        request,
        "pages/leaderboard.html",
        {"event": _event_dict(event) if event else None, "leaderboard": entries},
    )


@router.get("/admin/login")
async def admin_login(request: Request, session: AsyncSession = Depends(get_db)):
    # Sudah login? langsung ke dashboard.
    from app.core.config import settings
    from app.core.security import read_session_token

    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if token and read_session_token(token):
        return RedirectResponse(url="/admin", status_code=303)
    return templates.TemplateResponse(request, "pages/admin_login.html", {})


@router.get("/admin")
async def admin_dashboard(request: Request, session: AsyncSession = Depends(get_db)):
    from app.core.config import settings
    from app.core.security import read_session_token
    from app.repositories import user as user_repo

    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    user_id = read_session_token(token) if token else None
    user = await user_repo.get_by_id(session, user_id) if user_id else None
    if not user or not user.is_admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    event = await _public_event(session)
    return templates.TemplateResponse(
        request,
        "pages/admin_dashboard.html",
        {
            "user": user,
            "event": _event_dict(event) if event else None,
            "event_id": event.id if event else None,
        },
    )
