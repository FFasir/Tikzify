"""检查用户表中登录相关字段（不输出敏感信息）。

- 打印每个用户的 id/username/email/role
- 打印 password_hash 的长度与前缀（用于判断哈希算法是否兼容）

用法（PowerShell）：
    $env:DATABASE_URL="postgresql+asyncpg://tikzgen:tikzgen_password@localhost:5432/tikzgen"; python src/scripts/inspect_users_auth.py
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.user import User


def _hash_prefix(hashed: str | None, n: int = 12) -> str:
    if not hashed:
        return "(empty)"
    return repr(hashed[:n])


async def main() -> None:
    async with AsyncSessionLocal() as session:
        res = await session.execute(select(User).order_by(User.id))
        users = res.scalars().all()

    print(f"Total users: {len(users)}")
    for u in users:
        h = u.password_hash
        print(
            f"id={u.id}, username={u.username}, email={u.email}, role={u.role}, "
            f"password_hash_len={len(h or '')}, password_hash_prefix={_hash_prefix(h)}"
        )


if __name__ == "__main__":
    asyncio.run(main())
