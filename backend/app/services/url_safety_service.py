import asyncio
import ipaddress
import logging
import socket
from urllib.parse import urlparse

from fastapi import HTTPException
from redis.asyncio import Redis

from app.core.config import settings

logger = logging.getLogger(__name__)


async def _resolve_ips(host: str) -> list[str]:
    loop = asyncio.get_event_loop()
    try:
        infos = await loop.run_in_executor(
            None,
            lambda: socket.getaddrinfo(host, None, socket.AF_UNSPEC, socket.SOCK_STREAM),
        )
        return [info[4][0] for info in infos]
    except socket.gaierror:
        return []


def _is_private_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
        return addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved
    except ValueError:
        return False


class UrlSafetyService:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def check(self, url: str) -> None:
        """Raises HTTP 422 if URL is on the blocklist or resolves to a private IP."""
        host = urlparse(url).hostname or ""

        if host in settings.blocked_domains_set:
            raise HTTPException(422, "URL is blocked")

        try:
            if await self._redis.exists(f"blocklist:{host}"):
                raise HTTPException(422, "URL is blocked")
        except HTTPException:
            raise
        except Exception:
            logger.warning("Redis unavailable, dynamic blocklist check skipped")

        ips = await _resolve_ips(host)
        if not ips:
            raise HTTPException(422, "URL host cannot be resolved")
        for ip in ips:
            if _is_private_ip(ip):
                raise HTTPException(422, "URL resolves to a private address (SSRF protection)")
