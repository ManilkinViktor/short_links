import uuid
from collections.abc import AsyncGenerator

import jwt
from fastapi import Cookie, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import settings
from src.core.security import decode_access_token
from src.core.uow import UnitOfWork
from src.models.user import User

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)


async def get_uow() -> AsyncGenerator[UnitOfWork, None]:
    async with AsyncSessionLocal() as session:
        yield UnitOfWork(session)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


def get_redis() -> Redis:
    return redis_client


async def get_current_user(
    access_token: str | None = Cookie(default=None),
    uow: UnitOfWork = Depends(get_uow),
) -> User:
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = decode_access_token(access_token)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = await uow.users.get_by_id(user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


async def get_optional_user(
    access_token: str | None = Cookie(default=None),
    uow: UnitOfWork = Depends(get_uow),
) -> User | None:
    if not access_token:
        return None
    try:
        payload = decode_access_token(access_token)
        user_id = uuid.UUID(payload["sub"])
        user = await uow.users.get_by_id(user_id)
        return user if user and user.is_active else None
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
