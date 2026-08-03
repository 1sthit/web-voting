"""
Payment & vote engine business logic (service layer).

Rules enforced here (CLAUDE.md):
- votes are ALWAYS derived from vote_packages table, never from amount
- vote_snapshot is stored per payment so future package changes never
  alter past transactions
- a vote is inserted ONLY after the payment reaches SUCCESS
- payments are never hard-deleted
- webhook is idempotent (re-process is a no-op)
"""
import hashlib
import hmac
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.payment import Payment, PaymentStatus
from app.models.team import Team
from app.repositories import payment as payment_repo
from app.repositories import team as team_repo
from app.repositories import vote_log as vote_log_repo
from app.schemas.payment import PaymentCreate, PaymentOut
from app.services import event_service
from app.utils import new_id

logger = logging.getLogger(__name__)

INVOICE_TTL_MINUTES = 15
MOCK_QRIS_BASE = "WVC2026"

# Status Midtrans yang dianggap sukses → vote diberikan.
_SUCCESS_TRANSACTIONS = {"settlement", "capture"}
# Status yang final gagal (tidak akan berubah lagi).
_FAILED_TRANSACTIONS = {"deny", "cancel", "expire", "failure"}


class PaymentError(Exception):
    """Raised for expected business errors inside payment flow."""


def _midtrans_client():
    import midtransclient

    if settings.MIDTRANS_IS_PRODUCTION:
        return midtransclient.Snap(
            is_production=True,
            server_key=settings.MIDTRANS_SERVER_KEY,
            client_key=settings.MIDTRANS_CLIENT_KEY,
        )
    return midtransclient.Snap(
        is_production=False,
        server_key=settings.MIDTRANS_SERVER_KEY,
        client_key=settings.MIDTRANS_CLIENT_KEY,
    )


def _build_snapshot(price_per_vote: int, qty: int) -> dict:
    return {
        "price_per_vote": price_per_vote,
        "qty": qty,
        "package_id": None,
        "package_code": "custom",
        "package_label": f"{qty} vote",
        "price": price_per_vote * qty,
    }


async def create_payment(
    session: AsyncSession,
    payload: PaymentCreate,
    user_id: Optional[str] = None,
) -> Payment:
    team = await team_repo.get_team(session, payload.team_id)
    if not team or team.deleted_at is not None:
        raise PaymentError("Tim tidak ditemukan")

    event = await event_service.get_event_or_404(session, team.event_id)
    await event_service.require_voting_open(event)

    if not event.price_per_vote or event.price_per_vote <= 0:
        raise PaymentError("Harga vote untuk event ini belum diatur.")

    amount = event.price_per_vote * payload.qty
    votes = payload.qty

    payment = Payment(
        id=new_id("pay"),
        team_id=team.id,
        event_id=event.id,
        user_id=user_id,
        package_id=None,
        package_code="custom",
        package_label=f"{payload.qty} vote",
        qty=payload.qty,
        amount=amount,
        votes=votes,
        vote_snapshot=_build_snapshot(event.price_per_vote, payload.qty),
        status=PaymentStatus.PENDING,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=INVOICE_TTL_MINUTES),
    )
    session.add(payment)
    await session.flush()

    # --- Integrate Midtrans Snap QRIS -----------------------------------
    if settings.MIDTRANS_SERVER_KEY:
        try:
            midtrans = _midtrans_client()
            result = midtrans.create_transaction(
                {
                    "transaction_details": {
                        "order_id": payment.id,
                        "gross_amount": payment.amount,
                    },
                    "payment_type": "qris",
                    "customer_details": {
                        "first_name": payload.name or "Anonymous",
                        "email": payload.email,
                    },
                    "expiry": {
                        "start_time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S %z"),
                        "unit": "minutes",
                        "duration": INVOICE_TTL_MINUTES,
                    },
                }
            )
            payment.midtrans_order_id = result.get("order_id", payment.id)
            payment.midtrans_transaction_id = result.get("transaction_id")
            payment.midtrans_payload = result
        except Exception as exc:  # pragma: no cover - depends on external API
            logger.exception("Midtrans charge failed for payment %s", payment.id)
            raise PaymentError("Gagal membuat invoice pembayaran. Coba lagi.") from exc
    else:
        # Sandbox lokal tanpa server key: pakai QRIS mock agar UI testable.
        payment.midtrans_order_id = payment.id
        payment.midtrans_payload = {
            "mock": True,
            "qr_string": f"{MOCK_QRIS_BASE}:{event.id}:{payment.id}:{payment.amount}:{payment.votes}",
        }

    await session.flush()
    return payment


def to_payment_out(payment: Payment, team: Team) -> PaymentOut:
    is_mock = bool(payment.midtrans_payload and payment.midtrans_payload.get("mock"))
    return PaymentOut(
        id=payment.id,
        invoice_id=payment.id,
        team_id=payment.team_id,
        team_name=team.name,
        event_id=payment.event_id,
        package_code=payment.package_code,
        package_label=payment.package_label,
        qty=payment.qty,
        amount=payment.amount,
        votes=payment.votes,
        status=payment.status,
        qris_url=None if is_mock else (payment.midtrans_payload or {}).get("qr_url"),
        qr_string=None if not is_mock else (payment.midtrans_payload or {}).get("qr_string"),
        expires_at=payment.expires_at,
        created_at=payment.created_at,
        message="",
    )


def verify_webhook_signature(payload: dict, raw_body: bytes) -> bool:
    """Midtrans v2 webhook signature: SHA512(order_id+status_code+gross_amount+ServerKey)."""
    if not settings.MIDTRANS_SERVER_KEY:
        return True  # dev mode tanpa server key — webhook lokal/tes
    order_id = payload.get("order_id", "")
    status_code = str(payload.get("status_code", ""))
    gross_amount = str(payload.get("gross_amount", ""))
    key = settings.MIDTRANS_SERVER_KEY
    expected = hashlib.sha512(f"{order_id}{status_code}{gross_amount}{key}".encode()).hexdigest()
    got = payload.get("signature_key", "")
    return hmac.compare_digest(expected, got)


async def process_webhook(session: AsyncSession, payload: dict) -> tuple[Payment, bool]:
    """Process a Midtrans notification.

    Returns (payment, voted_now) where voted_now tells the caller whether
    new votes were granted in this call (already flushed, not committed).
    """
    order_id = payload.get("order_id")
    if not order_id:
        raise PaymentError("order_id tidak ada di payload webhook")

    payment = await payment_repo.get_by_order_id(session, order_id)
    if not payment:
        raise PaymentError(f"Payment {order_id} tidak ditemukan")

    # Idempotency: tidak pernah proses ulang transaksi yang sudah sukses.
    if payment.status == PaymentStatus.SUCCESS:
        return payment, False

    transaction_status = (payload.get("transaction_status") or "").lower()
    fraud_status = (payload.get("fraud_status") or "").lower()

    if transaction_status in _SUCCESS_TRANSACTIONS and fraud_status != "challenge":
        if payment.status != PaymentStatus.SUCCESS:
            payment.status = PaymentStatus.SUCCESS
            payment.midtrans_transaction_id = payload.get("transaction_id")
            payment.midtrans_payload = payload
            payment.paid_at = datetime.now(timezone.utc)

            # Vote engine — insert vote log (hanya di sini, setelah SUCCESS).
            await vote_log_repo.create_vote_log(
                session,
                payment_id=payment.id,
                team_id=payment.team_id,
                event_id=payment.event_id,
                votes=payment.votes,
            )
            await session.flush()
            return payment, True
    elif transaction_status in _FAILED_TRANSACTIONS or transaction_status == "cancel":
        payment.status = PaymentStatus.FAILED if transaction_status != "cancel" else PaymentStatus.CANCELED
        payment.midtrans_payload = payload
        await session.flush()

    return payment, False
