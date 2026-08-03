"""
Auth API — login/logout, session cookie, current user, password change.
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_session_token, read_session_token
from app.models.user import User
from app.repositories import user as user_repo
from app.schemas.auth import LoginRequest, PasswordChangeRequest, UserOut
from app.schemas.common import ok
from app.services import auth_service

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


async def get_current_user(
    request: Request, session: AsyncSession = Depends(get_db)
) -> User:
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Sesi berakhir, silakan login kembali")
    user_id = read_session_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Sesi berakhir, silakan login kembali")
    user = await user_repo.get_by_id(session, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Sesi berakhir, silakan login kembali")
    return user


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
):
    user = await auth_service.authenticate(session, payload)
    token = create_session_token(user.id)
    response.set_cookie(
        settings.SESSION_COOKIE_NAME,
        token,
        max_age=settings.SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        path="/",
    )
    await session.commit()
    return ok(UserOut.model_validate(user).model_dump(), "Login berhasil")


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(settings.SESSION_COOKIE_NAME, path="/")
    return ok(message="Logout berhasil")


@router.get("/me")
async def me(user: User = Depends(get_current_user)):
    return ok(UserOut.model_validate(user).model_dump())


@router.post("/change-password")
async def change_password(
    payload: PasswordChangeRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    await auth_service.change_password(session, user, payload.current_password, payload.new_password)
    await session.commit()
    return ok(message="Kata sandi berhasil diubah")
