import hashlib
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.link import LinkClick
from app.services.link_service import LinkService


class RedirectService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def resolve(self, short_code: str, ip: str, user_agent: str | None) -> str | None:
        link = await LinkService(self.db).get_by_code(short_code)
        if link is None:
            return None
        if link.expires_at and link.expires_at < datetime.now(timezone.utc):
            return None

        try:
            click = LinkClick(
                link_id=link.id,
                ip_hash=hashlib.sha256(ip.encode()).hexdigest(),
                user_agent=user_agent,
            )
            self.db.add(click)
            await self.db.commit()
        except Exception:
            await self.db.rollback()

        return link.original_url
