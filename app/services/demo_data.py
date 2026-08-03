"""
DEMO DATA ONLY.

This module exists so the frontend (Sprint 1) can be built and reviewed
before PostgreSQL/SQLAlchemy/Alembic land (Sprint 2) and before the real
services/repositories layers exist. Nothing here talks to a database.
Replace with app/repositories + app/services calls once those sprints
are implemented — do not build real business logic on top of this file.
"""

VOTE_PACKAGES = [
    {"code": "bronze", "label": "Bronze", "price": 5000, "votes": 5},
    {"code": "silver", "label": "Silver", "price": 10000, "votes": 12},
    {"code": "gold", "label": "Gold", "price": 25000, "votes": 32},
]

EVENT = {
    "id": "evt_001",
    "name": "Kompetisi Band Antar Sekolah 2026",
    "status": "Voting Open",
    "description": "Dukung band favoritmu dan bantu mereka naik ke puncak papan peringkat. Setiap suara berasal dari pembayaran yang terverifikasi — transparan dan bisa diaudit.",
    "closes_at": "2026-08-20T23:59:00+07:00",
}

TEAMS = [
    {"id": "t1", "rank": 1, "name": "Nada Senja", "school": "SMA 3 Yogyakarta", "votes": 18420, "trend": "up"},
    {"id": "t2", "rank": 2, "name": "Ambyar Orchestra", "school": "SMA 1 Sleman", "votes": 17650, "trend": "up"},
    {"id": "t3", "rank": 3, "name": "Ritme Malam", "school": "SMK 2 Bantul", "votes": 15980, "trend": "down"},
    {"id": "t4", "rank": 4, "name": "Suara Kota", "school": "SMA 5 Yogyakarta", "votes": 12340, "trend": "same"},
    {"id": "t5", "rank": 5, "name": "Langit Senandung", "school": "SMA 2 Bantul", "votes": 9870, "trend": "up"},
    {"id": "t6", "rank": 6, "name": "Dawai Muda", "school": "SMK 1 Sleman", "votes": 8110, "trend": "down"},
]


def get_leaderboard():
    return sorted(TEAMS, key=lambda t: t["votes"], reverse=True)


def get_event():
    return EVENT


def get_vote_packages():
    return VOTE_PACKAGES


def get_team(team_id: str):
    return next((t for t in TEAMS if t["id"] == team_id), None)
