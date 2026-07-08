from __future__ import annotations

from typing import Callable, Tuple

from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User


async def ensure_admin_user(
    session_factory: Callable[[], AsyncSession],
    *,
    username: str,
    email: str,
    password: str,
) -> Tuple[bool, str]:
    """Ensure there is at least one admin user.

    Behavior:
    - If a user exists with given username/email: promote to admin.
    - Else if any admin already exists: do nothing.
    - Else create a new admin user with given credentials.

    Returns: (changed, action)
      action in {'promoted', 'exists', 'admin_exists', 'created'}
    """

    async with session_factory() as session:
        stmt = select(User).where(or_(User.username == username, User.email == email)).limit(1)
        res = await session.execute(stmt)
        existing = res.scalars().first()

        if existing is not None:
            if existing.role != "admin":
                existing.role = "admin"
                await session.commit()
                return True, "promoted"
            return False, "exists"

        stmt = select(User.id).where(User.role == "admin").limit(1)
        res = await session.execute(stmt)
        if res.first() is not None:
            return False, "admin_exists"

        admin_user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )
        session.add(admin_user)
        await session.commit()
        return True, "created"
