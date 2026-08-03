"""
Seeder — mengisi database awal (dev) jika kosong:
- 1 event Voting Open (Kompetisi Band Antar Sekolah 2026)
- 6 tim peserta
- 3 paket vote (Bronze/Silver/Gold)
- 1 admin user (admin@panitia.id / admin12345)

Data aktual dari seeder ini merupakan cerminan dummy data lama sehingga
tampilan website tetap sama. Production: matikan auto-seed atau ganti
nilai admin dengan env.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session
from app.models.event import Event, EventStatus
from app.models.team import Team
from app.models.user import User
from app.core.security import hash_password
from app.utils import new_id

logger = logging.getLogger(__name__)

DEMO_EVENT = {
    "name": "Kompetisi Band Antar Sekolah 2026",
    "description": (
        "Dukung band favoritmu dan bantu mereka naik ke puncak papan peringkat. "
        "Setiap suara berasal dari pembayaran yang terverifikasi — transparan dan bisa diaudit."
    ),
    "status": EventStatus.VOTING_OPEN,
    "closes_at": datetime(2026, 8, 20, 23, 59, tzinfo=timezone.utc),
    "price_per_vote": 10000,  # Harga per 1 vote
}

DEMO_TEAMS = [
    ("Nada Senja", "SMA 3 Yogyakarta"),
    ("Ambyar Orchestra", "SMA 1 Sleman"),
    ("Ritme Malam", "SMK 2 Bantul"),
    ("Suara Kota", "SMA 5 Yogyakarta"),
    ("Langit Senandung", "SMA 2 Bantul"),
    ("Dawai Muda", "SMK 1 Sleman"),
]

ADMIN_EMAIL = "admin@panitia.id"
ADMIN_PASSWORD = "admin12345"


async def _count(session: AsyncSession, model) -> int:
    result = await session.execute(select(func.count()).select_from(model))
    return int(result.scalar_one())


async def seed_if_empty() -> None:
    async with async_session() as session:
        if await _count(session, Event) > 0:
            return

        logger.info("Database kosong — mengisi data demo...")

        event_id = new_id("evt")
        event = Event(
            id=event_id,
            name=DEMO_EVENT["name"],
            description=DEMO_EVENT["description"],
            status=DEMO_EVENT["status"],
            closes_at=DEMO_EVENT["closes_at"],
            price_per_vote=DEMO_EVENT["price_per_vote"],
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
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
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                )
            )

        user = User(
            id=new_id("usr"),
            email=ADMIN_EMAIL,
            name="Panitia Admin",
            password_hash=hash_password(ADMIN_PASSWORD),
            is_admin=True,
            is_active=True,
        )
        session.add(user)

        await session.commit()
        logger.info("Seeder selesai: event=%s, tim=%d, admin=%s", event_id, len(DEMO_TEAMS), ADMIN_EMAIL)
