"""
Seed: demo event, teams, vote packages, and system settings.
Intended for development / staging only.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session
from app.enums.event_status import EventStatus
from app.models.event import Event
from app.models.system_settings import SystemSettings
from app.models.team import Team
from app.models.vote_package import VotePackage
from app.utils import new_id

logger = logging.getLogger(__name__)

DEMO_EVENT = {
    "name": "Kompetisi Band Antar Sekolah 2026",
    "slug": "kompetisi-band-2026",
    "description": (
        "Dukung band favoritmu dan bantu mereka naik ke puncak papan peringkat. "
        "Setiap suara berasal dari pembayaran yang terverifikasi — transparan dan bisa diaudit."
    ),
    "status": EventStatus.VOTING_OPEN,
    "closes_at": datetime(2026, 8, 20, 23, 59, tzinfo=timezone.utc),
    "price_per_vote": 10000,
    "timezone": "Asia/Jakarta",
    "currency": "IDR",
}

DEMO_TEAMS = [
    ("Nada Senja", "SMA 3 Yogyakarta"),
    ("Ambyar Orchestra", "SMA 1 Sleman"),
    ("Ritme Malam", "SMK 2 Bantul"),
    ("Suara Kota", "SMA 5 Yogyakarta"),
    ("Langit Senandung", "SMA 2 Bantul"),
    ("Dawai Muda", "SMK 1 Sleman"),
]

DEMO_PACKAGES = [
    {"code": "bronze", "label": "Bronze", "price": 10000, "votes": 1, "bonus_votes": 0, "unit_price": 10000, "sort_order": 0},
    {"code": "silver", "label": "Silver", "price": 50000, "votes": 5, "bonus_votes": 0, "unit_price": 10000, "sort_order": 1},
    {"code": "gold", "label": "Gold", "price": 100000, "votes": 12, "bonus_votes": 2, "unit_price": 8333, "sort_order": 2},
]

SYSTEM_SETTINGS = [
    {"key": "maintenance_mode", "value": "false", "description": "Maintenance mode flag"},
    {"key": "leaderboard_refresh", "value": "10", "description": "Leaderboard refresh interval in seconds"},
    {"key": "queue_limit", "value": "500", "description": "Maximum queue size"},
    {"key": "cloudflare_enabled", "value": "false", "description": "Cloudflare protection enabled"},
]


async def seed_demo() -> None:
    async with async_session() as session:
        event_id = new_id("evt")
        event = Event(
            id=event_id,
            name=DEMO_EVENT["name"],
            slug=DEMO_EVENT["slug"],
            description=DEMO_EVENT["description"],
            status=DEMO_EVENT["status"],
            closes_at=DEMO_EVENT["closes_at"],
            price_per_vote=DEMO_EVENT["price_per_vote"],
            timezone=DEMO_EVENT["timezone"],
            currency=DEMO_EVENT["currency"],
        )
        session.add(event)

        for i, (name, school) in enumerate(DEMO_TEAMS):
            session.add(
                Team(
                    id=new_id("tm"),
                    event_id=event_id,
                    name=name,
                    school=school,
                    sort_order=i,
                )
            )

        for pkg in DEMO_PACKAGES:
            session.add(
                VotePackage(
                    id=new_id("vp"),
                    event_id=event_id,
                    code=pkg["code"],
                    label=pkg["label"],
                    price=pkg["price"],
                    votes=pkg["votes"],
                    bonus_votes=pkg["bonus_votes"],
                    unit_price=pkg["unit_price"],
                    sort_order=pkg["sort_order"],
                )
            )

        for setting in SYSTEM_SETTINGS:
            session.add(
                SystemSettings(
                    key=setting["key"],
                    value=setting["value"],
                    description=setting["description"],
                )
            )

        await session.commit()
        logger.info("Demo seed selesai: event=%s, tim=%d", event_id, len(DEMO_TEAMS))
