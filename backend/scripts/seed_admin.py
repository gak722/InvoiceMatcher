"""Seed script — create the initial admin user.

Usage:
    python scripts/seed_admin.py

Requires the database to be migrated and running.
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.auth import hash_password
from app.db.session import async_session_factory
from app.models.user import User


async def main():
    email = os.environ.get("SEED_ADMIN_EMAIL", "admin@example.com")
    password = os.environ.get("SEED_ADMIN_PASSWORD", "admin123")

    async with async_session_factory() as db:
        from sqlalchemy import select
        existing = await db.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none() is not None:
            print(f"Admin user '{email}' already exists. Skipping.")
            return

        user = User(
            email=email,
            password_hash=hash_password(password),
            role="admin",
        )
        db.add(user)
        await db.commit()
        print(f"Admin user created: {email} / {password}")
        print(f"  ID: {user.id}")
        print(f"  Role: {user.role}")


if __name__ == "__main__":
    asyncio.run(main())
