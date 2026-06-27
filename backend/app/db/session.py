"""Database engine and session factory."""

from collections.abc import AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# ── Async (main app) ────────────────────────────────────────────

# Convert postgresql:// → postgresql+asyncpg:// for async driver
_async_url = settings.database_url.replace("postgresql://", "postgresql+asyncpg://")
engine = create_async_engine(_async_url, pool_size=5, max_overflow=5)

async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# ── Sync (background workers) ───────────────────────────────────

sync_engine = create_engine(settings.database_url, pool_size=2, max_overflow=2)
sync_session_factory = sessionmaker(sync_engine, class_=Session, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a database session."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
