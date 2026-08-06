"""
Admin API — dashboard stats, payments, audit logs, Excel export.
Semua endpoint admin butuh JWT authentication.

Legacy session-based auth is deprecated but still available at /api/v1/auth/*.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.enums.payment_status import PaymentStatus
from app.repositories import audit_log as audit_repo
from app.repositories import event as event_repo
from app.repositories import payment as payment_repo
from app.repositories import team as team_repo
from app.repositories import user as user_repo
from app.repositories import vote_log as vote_log_repo
from app.routers.deps import get_current_admin_jwt
from app.schemas.common import ok
from app.services import export_service

router = APIRouter(
    prefix="/api/v1/admin",
    tags=["admin"],
    dependencies=[Depends(get_current_admin_jwt)],
)


@router.get("/dashboard")
async def dashboard(
    event_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    events = await event_repo.list_events(session, limit=100)
    if not events:
        return ok({"events": 0, "teams": 0, "payments": 0, "votes": 0, "users": 0})

    target_id = event_id or (events[0].id if events else None)
    payments = await payment_repo.list_payments(session, event_id=target_id, limit=10000)
    success_count = sum(1 for p in payments if p.status == PaymentStatus.SUCCESS)
    total_amount = sum(p.amount for p in payments if p.status == PaymentStatus.SUCCESS)
    total_votes = await vote_log_repo.get_total_votes(session, event_id=target_id)
    users = await user_repo.list_users(session)

    return ok(
        {
            "events": len(events),
            "teams": len(await team_repo.list_teams(session, target_id)) if target_id else 0,
            "payments": len(payments),
            "successful_payments": success_count,
            "total_amount": total_amount,
            "votes": total_votes,
            "users": len(users),
            "current_event_id": target_id,
        }
    )


@router.get("/payments")
async def list_payments(
    event_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    status_enum = PaymentStatus(status) if status else None
    payments = await payment_repo.list_payments(session, event_id=event_id, status=status_enum, limit=500)
    result = []
    for payment in payments:
        team = await team_repo.get_team(session, payment.team_id)
        result.append(
            {
                "id": payment.id,
                "team_name": team.name if team else payment.team_id,
                "package": f"{payment.package_label} x{payment.qty}",
                "amount": payment.amount,
                "votes": payment.votes,
                "status": payment.status.value,
                "supporter_name": payment.supporter_name,
                "supporter_email": payment.supporter_email,
                "supporter_phone": payment.supporter_phone,
                "is_anonymous": payment.is_anonymous,
                "created_at": payment.created_at.isoformat(),
            }
        )
    return ok(result)


@router.get("/audit-logs")
async def list_audit_logs(
    action: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    logs = await audit_repo.list_audit_logs(session, limit=200, action=action)
    return ok(
        [
            {
                "id": log.id,
                "action": log.action,
                "actor_type": log.actor_type.value if log.actor_type else None,
                "actor_name": log.actor_name,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "detail": log.detail,
                "ip_address": log.ip_address,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
    )


@router.get("/settings")
async def get_settings(session: AsyncSession = Depends(get_db)):
    from app.repositories import system_settings as system_settings_repo
    settings = await system_settings_repo.get_bulk(session, [
        "maintenance_mode",
        "leaderboard_refresh",
        "queue_limit",
        "cloudflare_enabled",
        "site_name",
        "admin_email",
        "timezone",
        "currency",
    ])
    return ok(settings)


@router.put("/settings")
async def update_settings(request: Request, session: AsyncSession = Depends(get_db)):
    body = await request.json()
    from app.repositories import system_settings as system_settings_repo
    allowed_keys = ["site_name", "admin_email", "timezone", "currency"]
    for key in allowed_keys:
        if key in body:
            await system_settings_repo.set(session, key, str(body[key]))
    await session.commit()
    return ok(message="Settings updated")


@router.put("/settings/system")
async def update_system_settings(request: Request, session: AsyncSession = Depends(get_db)):
    body = await request.json()
    from app.repositories import system_settings as system_settings_repo
    allowed_keys = ["maintenance_mode", "cloudflare_enabled", "queue_limit", "leaderboard_refresh"]
    for key in allowed_keys:
        if key in body:
            await system_settings_repo.set(session, key, str(body[key]))
    await session.commit()
    return ok(message="System settings updated")


@router.get("/exports/results")
async def export_results(
    event_id: str = Query(...),
    session: AsyncSession = Depends(get_db),
):
    try:
        content = await export_service.export_vote_results(session, event_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    filename = f"hasil-voting-{event_id}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/exports/payments")
async def export_payments(
    event_id: str = Query(...),
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    content = await export_service.export_payment_report(session, event_id, status=status)
    filename = f"transaksi-{event_id}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
