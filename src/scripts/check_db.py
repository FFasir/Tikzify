"""
轻量 DB 检查脚本

用法（在项目 src 目录下运行）:
    python scripts/check_db.py

此脚本会：
- 打印当前配置的 DATABASE_URL（部分隐藏）
- 尝试用项目的 AsyncSessionLocal 连接数据库
- 查询 `users` 表的一条记录以验证表是否存在且连接成功
"""
import asyncio
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.core.config import settings
from app.database import AsyncSessionLocal
from sqlalchemy import select
from app.models.user import User


def _mask_db_url(url: str) -> str:
    if not url:
        return "(empty)"
    # 尝试遮蔽密码部分
    try:
        if "@" in url and ":" in url:
            head, tail = url.split("@", 1)
            if ":" in head:
                user_part = head.split("//", 1)[-1]
                user = user_part.split(":", 1)[0]
                return url.replace(user_part, f"{user}:***")
    except Exception:
        pass
    return url


async def main():
    print("DATABASE_URL:", _mask_db_url(settings.DATABASE_URL))
    print("Testing async DB connection and selecting from users table...")
    try:
        async with AsyncSessionLocal() as session:
            stmt = select(User).limit(1)
            res = await session.execute(stmt)
            users = res.scalars().all()
            print(f"OK - queried users table, returned {len(users)} rows")
            for u in users:
                print(f" - user: id={u.id}, username={u.username}, email={u.email}")
    except Exception as e:
        print("ERROR - DB check failed:", repr(e))


if __name__ == "__main__":
    asyncio.run(main())
