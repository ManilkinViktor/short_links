from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_db, get_redis
from app.schemas.link import LinkCreate, LinkRead
from app.services.link_service import LinkService
from app.services.rate_limit_service import RateLimitService

router = APIRouter(prefix="/links", tags=["links"])


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("", response_model=LinkRead, status_code=status.HTTP_201_CREATED)
async def create_link(
    data: LinkCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> LinkRead:
    ip = _client_ip(request)
    limiter = RateLimitService(redis)

    if not await limiter.check_anon(ip):
        ttl = await limiter.get_ttl(ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Лимит исчерпан: максимум {settings.ANON_LINKS_PER_HOUR} ссылок в час.",
            headers={"Retry-After": str(ttl)},
        )

    link = await LinkService(db).create(data)
    return LinkRead(
        id=link.id,
        short_code=link.short_code,
        original_url=link.original_url,
        expires_at=link.expires_at,
        created_at=link.created_at,
        short_url=f"{settings.BASE_URL}/r/{link.short_code}",
    )
