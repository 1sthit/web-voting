"""
CSRF protection + security headers middleware.

- Double-submit cookie CSRF untuk mutasi state (non-GET).
- Header keamanan dasar (X-Content-Type-Options, X-Frame-Options, dll).
- Endpoint webhook Midtrans dikecualikan dari CSRF (ditandatangani signature).
"""
import secrets

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

CSRF_COOKIE = "wvc_csrf"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
_CSRF_EXEMPT_PATHS = {"/api/v1/payments/webhook"}


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"

        # Pastikan cookie CSRF tersedia untuk semua halaman (fetch berikutnya).
        if CSRF_COOKIE not in request.cookies:
            response.set_cookie(
                CSRF_COOKIE,
                generate_csrf_token(),
                max_age=3600,
                httponly=False,
                samesite="lax",
                secure=request.url.scheme == "https",
            )
        return response


class CsrfMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        method = request.method.upper()
        if method in _SAFE_METHODS or request.url.path in _CSRF_EXEMPT_PATHS:
            return await call_next(request)
        if not request.url.path.startswith("/api/"):
            return await call_next(request)

        # Webhook diproteksi signature-nya sendiri (lihat payment router),
        # jadi tidak wajib header CSRF.
        token_cookie = request.cookies.get(CSRF_COOKIE)
        token_header = request.headers.get("X-CSRF-Token", "")
        if not token_cookie or not secrets.compare_digest(token_cookie, token_header):
            return JSONResponse(
                status_code=403,
                content={
                    "success": False,
                    "message": "CSRF token tidak valid",
                    "data": None,
                },
            )
        return await call_next(request)
