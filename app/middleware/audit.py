"""
Audit middleware — mencatat aksi sensitif (mutasi) secara append-only ke audit_logs.
Hanya mencatat request yang mengubah state (POST/PUT/PATCH/DELETE) di bawah /api/v1.
Menggunakan session DB sendiri agar tidak mengganggu transaksi request utama.
"""
import json

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.core.config import settings
from app.core.database import async_session
from app.repositories import audit_log as audit_repo
from app.enums.audit_actor import AuditActor

_SKIP_PATHS = ("/api/v1/payments/webhook",)  # webhook dicatat oleh handler khusus


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        method = request.method.upper()
        path = request.url.path

        if method not in ("POST", "PUT", "PATCH", "DELETE"):
            return response
        if not path.startswith("/api/v1/"):
            return response
        if path in _SKIP_PATHS:
            return response

        actor = None
        token = request.cookies.get(settings.SESSION_COOKIE_NAME)
        if token:
            from app.core.security import read_session_token

            actor = read_session_token(token)

        status = getattr(response, "status_code", 200)
        actor_type = AuditActor.ADMIN if actor else None
        try:
            async with async_session() as session:
                await audit_repo.create_audit_log(
                    session,
                    action=f"{method} {path}",
                    actor_type=actor_type,
                    actor_name=actor,
                    request_id=None,
                    entity_type=path.split("/")[2] if len(path.split("/")) > 3 else None,
                    detail={"status_code": status},
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent"),
                )
                await session.commit()
        except Exception:
            # Audit tidak boleh menggagalkan request utama.
            pass

        return response
