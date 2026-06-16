import secrets
import string
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.link import Link
from app.schemas.link import LinkCreate

_ALPHABET = string.ascii_letters + string.digits


class LinkService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, data: LinkCreate) -> Link:
        short_code = await self._unique_code()
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.ANON_LINK_TTL_DAYS)
        link = Link(short_code=short_code, original_url=data.url, expires_at=expires_at)
        self.db.add(link)
        await self.db.commit()
        await self.db.refresh(link)
        return link

    async def get_by_code(self, short_code: str) -> Link | None:
        result = await self.db.execute(
            select(Link).where(Link.short_code == short_code, Link.is_active.is_(True))
        )
        return result.scalar_one_or_none()

    async def _unique_code(self) -> str:
        length = settings.SHORT_CODE_LENGTH
        for _ in range(10):
            code = "".join(secrets.choice(_ALPHABET) for _ in range(length))
            exists = await self.db.execute(select(Link.id).where(Link.short_code == code))
            if exists.scalar_one_or_none() is None:
                return code
        raise RuntimeError("Failed to generate unique short code after 10 attempts")
