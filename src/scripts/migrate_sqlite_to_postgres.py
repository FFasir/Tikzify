"""SQLite -> PostgreSQL 数据迁移脚本（一次性拷贝）。

本项目当前没有 Alembic 迁移文件；应用启动时会自动 create_all。
当你需要把旧的 SQLite 开发库数据迁移到 PostgreSQL 时，使用本脚本。

用法示例（在 src 目录执行）：

1) 仅建表（目标库为空时应用启动也会建表）
   python scripts/init_database.py

2) 迁移 SQLite -> Postgres（覆盖目标库现有数据）
   python scripts/migrate_sqlite_to_postgres.py \
     --sqlite-url "sqlite:///./dev.db" \
     --postgres-url "postgresql+psycopg2://tikzgen:tikzgen_password@localhost:5432/tikzgen" \
     --mode replace

注意：
- 如果你在 docker-compose 中跑 Postgres，host 通常是 localhost（宿主机运行脚本）
  或 postgres（在同一 docker network 的容器内运行脚本）。
- 若你提供的是 async URL（sqlite+aiosqlite / postgresql+asyncpg），脚本会自动转为 sync URL。
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path
from typing import Iterable

from sqlalchemy import MetaData, Table, create_engine, text, select
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import create_async_engine


def _normalize_to_sync_url(url: str) -> str:
    if not url:
        return url
    u = url.strip()

    # Convert async drivers to sync drivers for this script.
    if u.startswith("sqlite+aiosqlite://"):
        return "sqlite://" + u[len("sqlite+aiosqlite://"):]
    if u.startswith("postgresql+asyncpg://"):
        return "postgresql+psycopg2://" + u[len("postgresql+asyncpg://"):]

    # Allow shorthand postgres:// (psycopg2 accepts postgresql://)
    if u.startswith("postgres://"):
        return "postgresql://" + u[len("postgres://"):]

    return u


def _normalize_to_async_url(url: str) -> str:
    if not url:
        return url
    u = url.strip()

    # SQLite: prefer aiosqlite
    if u.startswith("sqlite://") and not u.startswith("sqlite+aiosqlite://"):
        return "sqlite+aiosqlite://" + u[len("sqlite://"):]
    if u.startswith("sqlite+aiosqlite://"):
        return u

    # Postgres: prefer asyncpg
    if u.startswith("postgresql+psycopg2://"):
        return "postgresql+asyncpg://" + u[len("postgresql+psycopg2://"):]
    if u.startswith("postgresql://"):
        return "postgresql+asyncpg://" + u[len("postgresql://"):]
    if u.startswith("postgres://"):
        return "postgresql+asyncpg://" + u[len("postgres://"):]
    if u.startswith("postgresql+asyncpg://"):
        return u

    return u


def _iter_batches(result, batch_size: int) -> Iterable[list[dict]]:
    while True:
        rows = result.fetchmany(batch_size)
        if not rows:
            break
        yield [dict(r._mapping) for r in rows]


def _truncate_all(conn, table_names: list[str]) -> None:
    # Use CASCADE to handle FK dependencies.
    for name in table_names:
        conn.execute(text(f'TRUNCATE TABLE "{name}" CASCADE'))


def _reset_sequences(conn, table_names: list[str]) -> None:
    # Best-effort reset for typical "id" serial columns.
    # Safe to ignore failures for tables without sequences.
    for name in table_names:
        try:
            # pg_get_serial_sequence expects a regclass-like table identifier.
            # We use the bare table name (public schema) which matches this project's defaults.
            conn.execute(
                text(
                    "SELECT setval("
                    "  pg_get_serial_sequence(:tname, 'id'),"
                    f"  COALESCE((SELECT MAX(id) FROM \"{name}\"), 1),"
                    "  true"
                    ")"
                ),
                {"tname": name},
            )
        except Exception:
            continue


async def _reset_sequences_async(conn, table_names: list[str]) -> None:
    for name in table_names:
        try:
            await conn.execute(
                text(
                    "SELECT setval("
                    "  pg_get_serial_sequence(:tname, 'id'),"
                    f"  COALESCE((SELECT MAX(id) FROM \"{name}\"), 1),"
                    "  true"
                    ")"
                ),
                {"tname": name},
            )
        except Exception:
            continue


async def _truncate_all_async(conn, table_names: list[str]) -> None:
    for name in table_names:
        await conn.execute(text(f'TRUNCATE TABLE "{name}" CASCADE'))


async def _async_migrate(sqlite_url: str, postgres_url: str, mode: str, batch_size: int) -> int:
    # Ensure app imports work when run from repo root or src/.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

    # Import all models so Base.metadata is populated.
    from app.models.base import Base  # noqa: WPS433
    import app.models  # noqa: F401,WPS433

    src_async_url = _normalize_to_async_url(sqlite_url)
    dst_async_url = _normalize_to_async_url(postgres_url)

    src_engine = create_async_engine(src_async_url, future=True)
    dst_engine = create_async_engine(dst_async_url, future=True)

    print("=" * 80)
    print("SQLite -> PostgreSQL 数据迁移（asyncpg）")
    print("=" * 80)
    print(f"源: {src_async_url}")
    print(f"目标: {dst_async_url}")
    print(f"模式: {mode}")

    # Create schema on target using authoritative ORM metadata.
    async with dst_engine.begin() as dst_conn:
        await dst_conn.run_sync(Base.metadata.create_all)
        # Best-effort: widen tikz_version for existing target schemas.
        try:
            await dst_conn.execute(
                text(
                    "ALTER TABLE generation_results "
                    "ALTER COLUMN tikz_version TYPE VARCHAR(100)"
                )
            )
        except Exception:
            pass

    sqlite_meta = MetaData()

    async with src_engine.begin() as src_conn:
        await src_conn.run_sync(sqlite_meta.reflect)

    dst_table_names = [t.name for t in Base.metadata.sorted_tables]

    if mode == "replace":
        async with dst_engine.begin() as dst_conn:
            print("\n➡️  清空目标库表（TRUNCATE ... CASCADE）")
            await _truncate_all_async(dst_conn, list(reversed(dst_table_names)))

    migrated = 0
    skipped = 0

    async with src_engine.connect() as src_conn, dst_engine.begin() as dst_conn:
        for dst_table in Base.metadata.sorted_tables:
            name = dst_table.name
            if name not in sqlite_meta.tables:
                skipped += 1
                continue

            src_table: Table = sqlite_meta.tables[name]
            dst_cols = {c.name for c in dst_table.columns}
            src_cols = [c.name for c in src_table.columns if c.name in dst_cols]
            if not src_cols:
                skipped += 1
                continue

            print(f"\n➡️  迁移表: {name} (columns={len(src_cols)})")

            sel = select(*[src_table.c[c] for c in src_cols])
            result = await src_conn.execute(sel)
            total_for_table = 0

            while True:
                # SQLAlchemy AsyncResult fetch methods are synchronous and return lists.
                rows = result.fetchmany(batch_size)
                if not rows:
                    break
                payload = [dict(r._mapping) for r in rows]
                await dst_conn.execute(dst_table.insert(), payload)
                total_for_table += len(payload)

            print(f"   ✅ {name}: {total_for_table} rows")
            migrated += 1

        print("\n➡️  重置序列（best-effort）")
        await _reset_sequences_async(dst_conn, dst_table_names)

    await src_engine.dispose()
    await dst_engine.dispose()

    print("\n=" * 80)
    print(f"✅ 完成：迁移表 {migrated} 个，跳过 {skipped} 个")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate data from SQLite to PostgreSQL")
    parser.add_argument(
        "--sqlite-url",
        default=os.getenv("SQLITE_URL") or os.getenv("DATABASE_URL") or "sqlite:///./dev.db",
        help="Source SQLite URL (default: env DATABASE_URL or sqlite:///./dev.db)",
    )
    parser.add_argument(
        "--postgres-url",
        default=os.getenv("POSTGRES_URL") or "",
        help="Target PostgreSQL URL (e.g. postgresql+psycopg2://user:pass@host:5432/db)",
    )
    parser.add_argument(
        "--mode",
        choices=["append", "replace"],
        default="append",
        help="append keeps existing rows; replace truncates target tables first",
    )
    parser.add_argument("--batch-size", type=int, default=2000, help="Insert batch size")

    args = parser.parse_args()

    sqlite_url = _normalize_to_sync_url(args.sqlite_url)
    postgres_url = _normalize_to_sync_url(args.postgres_url)

    if not postgres_url:
        print("❌ 缺少 --postgres-url（或环境变量 POSTGRES_URL）")
        return 2

    # If psycopg2 isn't available, fallback to asyncpg-based migration.
    use_async = False
    if args.postgres_url.strip().startswith("postgresql+asyncpg://"):
        use_async = True
    else:
        try:
            import psycopg2  # noqa: F401
        except Exception:
            use_async = True

    if use_async:
        try:
            return asyncio.run(_async_migrate(args.sqlite_url, args.postgres_url, args.mode, args.batch_size))
        except Exception as e:
            print(f"❌ 迁移失败（asyncpg）: {e}")
            raise

    # Ensure app imports work when run from repo root or src/.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

    # Import all models so Base.metadata is populated.
    from app.models.base import Base  # noqa: WPS433
    import app.models  # noqa: F401,WPS433

    src_engine: Engine = create_engine(sqlite_url, future=True)
    dst_engine: Engine = create_engine(postgres_url, future=True)

    print("=" * 80)
    print("SQLite -> PostgreSQL 数据迁移")
    print("=" * 80)
    print(f"源: {sqlite_url}")
    print(f"目标: {postgres_url}")
    print(f"模式: {args.mode}")

    # Create schema on target using authoritative ORM metadata.
    Base.metadata.create_all(bind=dst_engine)

    sqlite_meta = MetaData()
    sqlite_meta.reflect(bind=src_engine)

    dst_table_names = [t.name for t in Base.metadata.sorted_tables]

    with dst_engine.begin() as dst_conn:
        if args.mode == "replace":
            print("\n➡️  清空目标库表（TRUNCATE ... CASCADE）")
            _truncate_all(dst_conn, list(reversed(dst_table_names)))

    migrated = 0
    skipped = 0

    with src_engine.connect() as src_conn, dst_engine.begin() as dst_conn:
        for dst_table in Base.metadata.sorted_tables:
            name = dst_table.name
            if name not in sqlite_meta.tables:
                skipped += 1
                continue

            src_table: Table = sqlite_meta.tables[name]

            # Column intersection by name (handles drift / nullable new columns).
            dst_cols = {c.name for c in dst_table.columns}
            src_cols = [c.name for c in src_table.columns if c.name in dst_cols]

            if not src_cols:
                skipped += 1
                continue

            print(f"\n➡️  迁移表: {name} (columns={len(src_cols)})")

            result = src_conn.execute(select(*[src_table.c[c] for c in src_cols]))
            total_for_table = 0

            for batch in _iter_batches(result, args.batch_size):
                # Only keep intersecting columns.
                payload = [{k: row.get(k) for k in src_cols} for row in batch]
                if not payload:
                    continue
                dst_conn.execute(dst_table.insert(), payload)
                total_for_table += len(payload)

            print(f"   ✅ {name}: {total_for_table} rows")
            migrated += 1

        print("\n➡️  重置序列（best-effort）")
        _reset_sequences(dst_conn, dst_table_names)

    print("\n=" * 80)
    print(f"✅ 完成：迁移表 {migrated} 个，跳过 {skipped} 个")
    print("提示：若你是从 SQLite 迁移到 docker Postgres，请确认应用 DATABASE_URL 指向 Postgres。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
