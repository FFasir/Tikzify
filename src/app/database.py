from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, AsyncEngine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings


def _connect_args_for(url: str) -> dict:
    connect_args: dict = {}
    if str(url).startswith("sqlite"):
        # SQLite 需要设置 check_same_thread=False（异步模式下多数情况也可省略，保留兼容）
        connect_args = {"check_same_thread": False}
    return connect_args


def _make_engine(url: str) -> AsyncEngine:
    return create_async_engine(
        url,
        echo=settings.DEBUG,
        future=True,
        connect_args=_connect_args_for(url),
    )


# Default engine/session factory (may be swapped at startup if DB host is not resolvable).
engine: AsyncEngine = _make_engine(settings.DATABASE_URL)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def reconfigure_engine(database_url: str) -> None:
    """Swap global engine/sessionmaker (best-effort) for startup fallback."""
    global engine, AsyncSessionLocal
    engine = _make_engine(database_url)
    AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
