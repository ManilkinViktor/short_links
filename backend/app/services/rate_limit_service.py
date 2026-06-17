import hashlib
import logging

from redis.asyncio import Redis

from app.core.config import settings

logger = logging.getLogger(__name__)

_WINDOW_SECONDS = 3600


class RateLimitService:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    def _key(self, ip: str) -> str:
        ip_hash = hashlib.sha256(ip.encode()).hexdigest()[:16]
        return f"rate:anon:{ip_hash}"

    async def check_anon(self, ip: str) -> bool:
        try:
            key = self._key(ip)
            count = await self.redis.get(key)
            if count is None:
                await self.redis.setex(key, _WINDOW_SECONDS, 1)
                return True
            if int(count) >= settings.ANON_LINKS_PER_HOUR:
                return False
            await self.redis.incr(key)
            return True
        except Exception:
            logger.warning("Redis unavailable, rate limit skipped (fail-open)")
            return True

    async def get_ttl(self, ip: str) -> int:
        try:
            ttl = await self.redis.ttl(self._key(ip))
            return max(0, ttl)
        except Exception:
            return 0
