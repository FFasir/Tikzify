from contextlib import asynccontextmanager
import socket
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from app.models.base import Base
from app.core.config import settings
from app.core.logger import get_logger
import app.database as database
from app.services.admin_seed import ensure_admin_user


logger = get_logger("lifespan")


def _is_dns_resolution_error(exc: Exception) -> bool:
    """Detect common Windows DNS failures (e.g. socket.gaierror errno 11001)."""
    if isinstance(exc, socket.gaierror):
        return True
    cause = getattr(exc, "__cause__", None)
    if isinstance(cause, socket.gaierror):
        return True
    # Sometimes wrapped into OSError
    if isinstance(exc, OSError) and getattr(exc, "errno", None) in (11001,):
        return True
    if isinstance(cause, OSError) and getattr(cause, "errno", None) in (11001,):
        return True
    return False


async def _ensure_model_config_columns(conn) -> None:
    """Best-effort online schema patching for model_configs.

    This project doesn't ship Alembic migrations in the workspace, but we
    still need to evolve the schema. We therefore add new nullable columns
    via ALTER TABLE when missing.
    """

    try:
        dialect = conn.dialect.name

        desired = {
            "provider": "VARCHAR(20) DEFAULT 'openai'",
            "display_name": "VARCHAR(100)",
            "description": "TEXT",
            "max_tokens": "INTEGER",
            "temperature": "REAL",
        }

        existing: set[str] = set()
        if dialect == "sqlite":
            res = await conn.execute(text("PRAGMA table_info(model_configs)"))
            # PRAGMA columns: cid, name, type, notnull, dflt_value, pk
            existing = {row[1] for row in res.fetchall()}
        else:
            # Works for PostgreSQL/MySQL variants
            res = await conn.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_name = 'model_configs'
                    """
                )
            )
            existing = {row[0] for row in res.fetchall()}

        for col, ddl in desired.items():
            if col in existing:
                continue
            try:
                await conn.execute(text(f"ALTER TABLE model_configs ADD COLUMN {col} {ddl}"))
            except SQLAlchemyError:
                # Ignore: either column exists (race) or DB doesn't support this DDL in current mode.
                pass
    except Exception:
        # Never block app startup due to best-effort schema patching.
        return


async def _ensure_generation_task_columns(conn) -> None:
    """Best-effort schema patching for generation_tasks.

    SQLite won't auto-add new columns on create_all once the table exists.
    We add missing nullable columns via ALTER TABLE to keep older dev DBs
    compatible.
    """

    try:
        dialect = conn.dialect.name

        # Only add columns that are safe to add (nullable or with defaults)
        desired = {
            # Track the admin-configured model row used for a run
            "model_config_id": "INTEGER",
            # Snapshot of effective parameters (JSON string)
            "parameters_json": "TEXT",
            "started_at": "DATETIME",
            "completed_at": "DATETIME",
            "failed_reason": "TEXT",
            "timeout": "INTEGER DEFAULT 300",
            "is_rework": "INTEGER DEFAULT 0",
            "rework_from_task_id": "INTEGER",
            "rework_reason_type": "VARCHAR(50)",
            "rework_reason_text": "TEXT",
            "allow_major_changes": "INTEGER DEFAULT 0",
            "rework_max_attempts": "INTEGER",
            "rework_attempt_index": "INTEGER",
        }

        existing: set[str] = set()
        if dialect == "sqlite":
            res = await conn.execute(text("PRAGMA table_info(generation_tasks)"))
            existing = {row[1] for row in res.fetchall()}
        else:
            res = await conn.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_name = 'generation_tasks'
                    """
                )
            )
            existing = {row[0] for row in res.fetchall()}

        for col, ddl in desired.items():
            if col in existing:
                continue
            try:
                await conn.execute(text(f"ALTER TABLE generation_tasks ADD COLUMN {col} {ddl}"))
            except SQLAlchemyError:
                pass
    except Exception:
        return


async def _ensure_generation_result_columns(conn) -> None:
    """Best-effort schema patching for generation_results.

    For PostgreSQL, older schemas may have tikz_version as VARCHAR(20) which is too small
    for real model ids (e.g. claude-opus-4-20250514). We widen it.
    """

    try:
        dialect = conn.dialect.name
        if dialect == "sqlite":
            return

        # Ensure tikz_version is wide enough.
        try:
            await conn.execute(
                text(
                    "ALTER TABLE generation_results "
                    "ALTER COLUMN tikz_version TYPE VARCHAR(100)"
                )
            )
        except SQLAlchemyError:
            # If already wide enough (or table doesn't exist yet), ignore.
            pass
    except Exception:
        return

@asynccontextmanager
async def lifespan(app):
    # 启动时自动建表（使用database.py中创建的engine）
    try:
        async with database.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await _ensure_model_config_columns(conn)
            await _ensure_generation_task_columns(conn)
            await _ensure_generation_result_columns(conn)

        if getattr(settings, "INIT_ADMIN_ENABLED", False):
            password = getattr(settings, "INIT_ADMIN_PASSWORD", None)
            if not password:
                logger.error("INIT_ADMIN_ENABLED is true but INIT_ADMIN_PASSWORD is not set; skipping admin seeding")
            else:
                try:
                    changed, action = await ensure_admin_user(
                        database.AsyncSessionLocal,
                        username=str(getattr(settings, "INIT_ADMIN_USERNAME", "admin")),
                        email=str(getattr(settings, "INIT_ADMIN_EMAIL", "admin@tikzify.com")),
                        password=str(password),
                    )
                    if changed:
                        logger.info("Admin seeding applied: %s", action)
                except Exception:
                    logger.exception("Admin seeding failed; startup continues")
    except Exception as e:
        # If DATABASE_URL points to a docker-only hostname (e.g. postgres) and we're running outside docker,
        # DNS resolution fails on Windows with socket.gaierror. Fall back to local SQLite to allow startup.
        if _is_dns_resolution_error(e):
            fallback_url = "sqlite+aiosqlite:///./tikzify.db"
            logger.error(
                "Database host cannot be resolved; falling back to SQLite for local dev. "
                f"DATABASE_URL={settings.DATABASE_URL} -> {fallback_url}"
            )
            try:
                database.reconfigure_engine(fallback_url)
                async with database.engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
                    await _ensure_model_config_columns(conn)
                    await _ensure_generation_task_columns(conn)
                    await _ensure_generation_result_columns(conn)

                if getattr(settings, "INIT_ADMIN_ENABLED", False):
                    password = getattr(settings, "INIT_ADMIN_PASSWORD", None)
                    if not password:
                        logger.error("INIT_ADMIN_ENABLED is true but INIT_ADMIN_PASSWORD is not set; skipping admin seeding")
                    else:
                        try:
                            changed, action = await ensure_admin_user(
                                database.AsyncSessionLocal,
                                username=str(getattr(settings, "INIT_ADMIN_USERNAME", "admin")),
                                email=str(getattr(settings, "INIT_ADMIN_EMAIL", "admin@tikzify.com")),
                                password=str(password),
                            )
                            if changed:
                                logger.info("Admin seeding applied (sqlite fallback): %s", action)
                        except Exception:
                            logger.exception("Admin seeding failed (sqlite fallback); startup continues")
            except Exception:
                logger.exception("SQLite fallback also failed; startup continues without DB init")
        else:
            # Never hard-crash app startup for schema/init; log and continue.
            logger.exception("DB init failed; startup continues without DB init")
    yield
    # 关闭时清理（可选）
    # engine的清理由database.py管理
