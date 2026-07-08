"""列出数据库中的用户。

用法（在项目根目录运行亦可）：
    python src/scripts/list_users.py

注意：如果你在宿主机运行、但 DATABASE_URL 里 host 写的是 postgres（容器名），
请临时覆盖为 localhost，例如 PowerShell：
    $env:DATABASE_URL="postgresql+asyncpg://tikzgen:tikzgen_password@localhost:5432/tikzgen"; python src/scripts/list_users.py
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app.core.config import settings
from app.database import AsyncSessionLocal
from app.models.user import User


def _mask_db_url(url: str) -> str:
    if not url:
        return "(empty)"
    try:
        if "@" in url and ":" in url:
            head, _tail = url.split("@", 1)
            if ":" in head:
                user_part = head.split("//", 1)[-1]
                user = user_part.split(":", 1)[0]
                return url.replace(user_part, f"{user}:***")
    except Exception:
        pass
    return url


async def main() -> None:
    print("DATABASE_URL:", _mask_db_url(settings.DATABASE_URL))

    async with AsyncSessionLocal() as session:
        stmt = select(User).order_by(User.id)
        res = await session.execute(stmt)
        users = res.scalars().all()

    print(f"Total users: {len(users)}")
    for u in users:
        print(
            " - "
            f"id={u.id}, "
            f"username={u.username}, "
            f"email={u.email}, "
            f"role={u.role}"
        )


if __name__ == "__main__":
    asyncio.run(main())
