import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis

from src.core.uow import UnitOfWork
from src.models.link import LinkClick

logger = logging.getLogger(__name__)

_CACHE_PREFIX = "redirect:"
_CACHE_TTL = 3600


class RedirectService:
    def __init__(self, uow: UnitOfWork, redis: Redis) -> None:
        self.uow = uow
        self._redis = redis

    async def resolve(self, short_code: str, ip: str, user_agent: str | None) -> str | None:
        cache_key = f"{_CACHE_PREFIX}{short_code}"

        # Fast path: return URL from cache, still record click via DB
        try:
            raw = await self._redis.get(cache_key)
            if raw:
                data = json.loads(raw)
                await self._record_click(data["id"], ip, user_agent)
                return data["url"]
        except Exception:
            pass  # fall through to DB on any cache error

        # Slow path: DB lookup
        link = await self.uow.links.get_by_code(short_code)
        if link is None:
            return None
        if link.expires_at and link.expires_at < datetime.now(timezone.utc):
            return None

        # Populate cache with TTL matched to link expiry
        try:
            if link.expires_at:
                remaining = int((link.expires_at - datetime.now(timezone.utc)).total_seconds())
                ttl = max(1, min(remaining, _CACHE_TTL))
            else:
                ttl = _CACHE_TTL
            payload = json.dumps({"url": link.original_url, "id": str(link.id)})
            await self._redis.setex(cache_key, ttl, payload)
        except Exception:
            pass  # caching failure must never break a redirect

        await self._record_click(str(link.id), ip, user_agent)
        return link.original_url

    async def _record_click(self, link_id_str: str, ip: str, user_agent: str | None) -> None:
        try:
            click = LinkClick(
                link_id=uuid.UUID(link_id_str),
                ip_hash=hashlib.sha256(ip.encode()).hexdigest(),
                user_agent=user_agent,
            )
            self.uow.clicks.add(click)
            self.uow.record(f"link.click link_id={link_id_str[:8]}… ip_hash={click.ip_hash[:8]}…")
            await self.uow.commit()
        except Exception:
            logger.exception("Failed to record click for link_id=%s", link_id_str)
            await self.uow.rollback()
