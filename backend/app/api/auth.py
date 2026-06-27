"""Authentication endpoints: login, logout, me, user management."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    create_access_token,
    get_admin_user,
    get_current_user,
    get_optional_user,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    UserListItem,
    UserListResponse,
    UserProfile,
    UserRoleUpdate,
)

logger = logging.getLogger("api")
router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)) -> LoginResponse:
    """Authenticate user and return JWT token."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token, expires_in = create_access_token(str(user.id), user.email, user.role)

    logger.info(
        "user.login",
        extra={"event": "user.login", "user_id": str(user.id), "email": user.email},
    )

    return LoginResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserProfile(id=user.id, email=user.email, role=user.role, created_at=user.created_at),
    )


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)) -> dict:
    """Logout — client should discard the token."""
    return {"message": "Logged out"}


@router.get("/me")
async def me(current_user: User = Depends(get_current_user)) -> UserProfile:
    """Return the current authenticated user's profile."""
    return UserProfile(id=current_user.id, email=current_user.email, role=current_user.role, created_at=current_user.created_at)


@router.get("/users", response_model=UserListResponse)
async def list_users(
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    """List all users (admin only)."""
    result = await db.execute(select(User).order_by(User.created_at))
    users = result.scalars().all()
    return UserListResponse(
        items=[
            UserListItem(id=u.id, email=u.email, role=u.role, created_at=u.created_at)
            for u in users
        ]
    )


@router.patch("/users/{user_id}")
async def update_user_role(
    user_id: str,
    body: UserRoleUpdate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfile:
    """Update a user's role (admin only)."""
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if body.role not in ("admin", "analyst", "viewer"):
        raise HTTPException(status_code=400, detail="Invalid role. Must be: admin, analyst, viewer")

    user.role = body.role
    await db.flush()

    return UserProfile(id=user.id, email=user.email, role=user.role, created_at=user.created_at)
