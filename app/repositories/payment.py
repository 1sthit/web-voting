"""
Payment repository — all DB queries for payments live here.
Transaksi pembayaran tidak boleh di-hard delete (business rule).
"""
from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.enums.payment_status import PaymentStatus


async def get_payment(session: AsyncSession, payment_id: str) -> Optional[Payment]:
    return await session.get(Payment, payment_id)


async def get_by_midtrans_order_id(session: AsyncSession, order_id: str) -> Optional[Payment]:
    stmt = select(Payment).where(Payment.midtrans_order_id == order_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_by_order_id(session: AsyncSession, order_id: str) -> Optional[Payment]:
    stmt = select(Payment).where(Payment.midtrans_order_id == order_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_by_idempotency_key(session: AsyncSession, key: str) -> Optional[Payment]:
    stmt = select(Payment).where(Payment.idempotency_key == key)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_payments(
    session: AsyncSession,
    event_id: Optional[str] = None,
    status: Optional[PaymentStatus] = None,
    limit: int = 100,
) -> Sequence[Payment]:
    stmt = select(Payment).order_by(Payment.created_at.desc()).limit(limit)
    if event_id:
        stmt = stmt.where(Payment.event_id == event_id)
    if status:
        stmt = stmt.where(Payment.status == status)
    result = await session.execute(stmt)
    return result.scalars().all()


async def list_successful_payments(
    session: AsyncSession,
    event_id: Optional[str] = None,
    limit: int = 5000,
) -> Sequence[Payment]:
    stmt = (
        select(Payment)
        .where(Payment.status.in_([PaymentStatus.SUCCESS, PaymentStatus.SETTLED]))
        .order_by(Payment.created_at.desc())
        .limit(limit)
    )
    if event_id:
        stmt = stmt.where(Payment.event_id == event_id)
    result = await session.execute(stmt)
    return result.scalars().all()


async def list_by_status(
    session: AsyncSession, status: PaymentStatus, limit: int = 100
) -> Sequence[Payment]:
    stmt = (
        select(Payment)
        .where(Payment.status == status)
        .order_by(Payment.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def mark_status(session: AsyncSession, payment: Payment, status: PaymentStatus) -> None:
    payment.status = status
    if status == PaymentStatus.SUCCESS:
        payment.paid_at = datetime.utcnow()
    await session.flush()
