import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.link import Link, LinkClick


class LinkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_code(self, short_code: str) -> Link | None:
        result = await self._s.execute(
            select(Link).where(Link.short_code == short_code, Link.is_active.is_(True))
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, link_id: uuid.UUID) -> Link | None:
        return await self._s.get(Link, link_id)

    async def exists_code(self, short_code: str) -> bool:
        result = await self._s.execute(select(Link.id).where(Link.short_code == short_code))
        return result.scalar_one_or_none() is not None

    async def get_by_owner(self, owner_id: uuid.UUID) -> list[Link]:
        result = await self._s.execute(
            select(Link)
            .where(Link.owner_id == owner_id, Link.is_active.is_(True))
            .order_by(Link.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_click_stats(self, link_id: uuid.UUID) -> dict:
        agg = await self._s.execute(
            select(
                func.count().label("total"),
                func.count(func.distinct(LinkClick.ip_hash)).label("unique_ips"),
            ).where(LinkClick.link_id == link_id)
        )
        row = agg.one()

        since = datetime.now(timezone.utc) - timedelta(days=30)
        day_col = func.date_trunc("day", LinkClick.clicked_at).label("day")
        by_day = await self._s.execute(
            select(day_col, func.count().label("count"))
            .where(LinkClick.link_id == link_id, LinkClick.clicked_at >= since)
            .group_by(day_col)
            .order_by(day_col)
        )

        return {
            "total_clicks": row.total,
            "unique_ips": row.unique_ips,
            "clicks_by_day": [
                {"date": r.day.strftime("%Y-%m-%d"), "count": r.count}
                for r in by_day.all()
            ],
        }

    def add(self, link: Link) -> None:
        self._s.add(link)


class LinkClickRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    def add(self, click: LinkClick) -> None:
        self._s.add(click)
