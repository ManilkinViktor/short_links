import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis.asyncio import Redis

from app.core.deps import get_optional_user, get_redis, get_uow
from app.core.utils import client_ip
from app.core.uow import UnitOfWork
from app.models.link import Link
from app.models.user import User
from app.schemas.link import LinkCreate, LinkRead, LinkStats
from app.services.link_service import LinkService
from app.services.rate_limit_service import RateLimitService
from app.services.url_safety_service import UrlSafetyService
from app.core.config import settings

router = APIRouter(prefix="/links", tags=["links"])


def _link_read(link: Link) -> LinkRead:
    return LinkRead(
        id=link.id,
        short_code=link.short_code,
        original_url=link.original_url,
        expires_at=link.expires_at,
        created_at=link.created_at,
        is_active=link.is_active,
        short_url=f"{settings.BASE_URL}/r/{link.short_code}",
    )


@router.post("", response_model=LinkRead, status_code=status.HTTP_201_CREATED)
async def create_link(
    data: LinkCreate,
    request: Request,
    uow: UnitOfWork = Depends(get_uow),
    redis: Redis = Depends(get_redis),
    user: User | None = Depends(get_optional_user),
) -> LinkRead:
    ip = client_ip(request)

    if user is None:
        rate_svc = RateLimitService(redis)
        if not await rate_svc.check_anon(ip):
            ttl = await rate_svc.get_ttl(ip)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Лимит исчерпан: максимум {settings.ANON_LINKS_PER_HOUR} ссылок в час.",
                headers={"Retry-After": str(ttl)},
            )

    await UrlSafetyService(redis).check(data.url)

    link = await LinkService(uow, redis).create(data, owner_id=user.id if user else None)
    return _link_read(link)


@router.get("", response_model=list[LinkRead])
async def list_links(
    uow: UnitOfWork = Depends(get_uow),
    user: User = Depends(get_optional_user),
) -> list[LinkRead]:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    links = await LinkService(uow).get_user_links(user.id)
    return [_link_read(link) for link in links]


@router.get("/{link_id}/stats", response_model=LinkStats)
async def link_stats(
    link_id: uuid.UUID,
    uow: UnitOfWork = Depends(get_uow),
    user: User = Depends(get_optional_user),
) -> LinkStats:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return await LinkService(uow).get_stats(link_id, user.id)


@router.delete("/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(
    link_id: uuid.UUID,
    uow: UnitOfWork = Depends(get_uow),
    redis: Redis = Depends(get_redis),
    user: User = Depends(get_optional_user),
) -> None:
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    await LinkService(uow, redis).deactivate(link_id, user.id)
