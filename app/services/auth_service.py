"""
Authentication business logic (service layer).
"""
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories import audit_log as audit_repo
from app.repositories import user as user_repo
from app.core.security import hash_password, verify_password
from app.schemas.auth import LoginRequest
from app.utils import new_id


from app.enums.user_role import UserRole

async def authenticate(session: AsyncSession, payload: LoginRequest) -> User:
    user = await user_repo.get_by_email(session, payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email atau kata sandi salah")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Akun dinonaktifkan")
    user.last_login_at = datetime.now(timezone.utc)
    await session.flush()
    return user


async def change_password(
    session: AsyncSession, user: User, current_password: str, new_password: str
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Kata sandi saat ini salah")
    user.password_hash = hash_password(new_password)
    await session.flush()


async def create_user(
    session: AsyncSession,
    *,
    email: str,
    name: str,
    password: str,
    role: UserRole = UserRole.ADMIN,
) -> User:
    existing = await user_repo.get_by_email(session, email)
    if existing:
        raise HTTPException(status_code=409, detail="Email sudah terdaftar")
    user = User(
        id=new_id("usr"),
        email=email.lower(),
        name=name,
        password_hash=hash_password(password),
        role=role,
    )
    session.add(user)
    await session.flush()
    await audit_repo.create_audit_log(session, action="user.create", entity_type="user", entity_id=user.id)
    return user
