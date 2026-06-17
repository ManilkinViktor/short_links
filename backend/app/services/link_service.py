import logging
import secrets
import string
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from redis.asyncio import Redis

from app.core.config import settings
from app.core.uow import UnitOfWork
from app.models.link import Link
from app.schemas.link import LinkCreate, LinkStats

logger = logging.getLogger(__name__)

_ALPHABET = string.ascii_letters + string.digits
_REDIRECT_CACHE_PREFIX = "redirect:"  # must match redirect_service._CACHE_PREFIX


class LinkService:
    def __init__(self, uow: UnitOfWork, redis: Redis | None = None) -> None:
        self.uow = uow
        self._redis = redis

    async def create(self, data: LinkCreate, owner_id: uuid.UUID | None = None) -> Link:
        short_code = await self._unique_code()
        expires_at = (
            None
            if owner_id
            else datetime.now(timezone.utc) + timedelta(days=settings.ANON_LINK_TTL_DAYS)
        )
        link = Link(short_code=short_code, original_url=data.url, expires_at=expires_at, owner_id=owner_id)
        self.uow.links.add(link)
        self.uow.record(f"link.created short_code={short_code} url={data.url}")
        await self.uow.commit()
        return link

    async def get_by_code(self, short_code: str) -> Link | None:
        return await self.uow.links.get_by_code(short_code)

    async def get_user_links(self, owner_id: uuid.UUID) -> list[Link]:
        return await self.uow.links.get_by_owner(owner_id)

    async def deactivate(self, link_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        link = await self.uow.links.get_by_id(link_id)
        if link is None or link.owner_id != owner_id:
            raise HTTPException(status_code=404, detail="Link not found")
        link.is_active = False
        self.uow.record(f"link.deactivated link_id={link_id}")
        await self.uow.commit()
        if self._redis:
            try:
                await self._redis.delete(f"{_REDIRECT_CACHE_PREFIX}{link.short_code}")
            except Exception:
                logger.warning("Redis unavailable, redirect cache not invalidated for %s", link.short_code)

    async def get_stats(self, link_id: uuid.UUID, owner_id: uuid.UUID) -> LinkStats:
        link = await self.uow.links.get_by_id(link_id)
        if link is None or link.owner_id != owner_id:
            raise HTTPException(status_code=404, detail="Link not found")
        raw = await self.uow.links.get_click_stats(link_id)
        return LinkStats(**raw)

    async def _unique_code(self) -> str:
        length = settings.SHORT_CODE_LENGTH
        for _ in range(10):
            code = "".join(secrets.choice(_ALPHABET) for _ in range(length))
            if not await self.uow.links.exists_code(code):
                return code
        raise RuntimeError("Failed to generate unique short code after 10 attempts")
