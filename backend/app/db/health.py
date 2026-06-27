"""Database connectivity check."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def check_db_connection(db: AsyncSession) -> str:
    """Return 'connected' if DB responds, otherwise 'disconnected'."""
    try:
        await db.execute(text("SELECT 1"))
        return "connected"
    except Exception:
        return "disconnected"
