import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.link import LinkClickRepository, LinkRepository
from app.repositories.user import UserRepository

logger = logging.getLogger(__name__)


class UnitOfWork:
    """
    Aggregates repository access and deferred log events for a single transaction.
    Events are emitted only after a successful commit; rolled back on exception.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.links = LinkRepository(session)
        self.clicks = LinkClickRepository(session)
        self.users = UserRepository(session)
        self._events: list[tuple[int, str]] = []

    def record(self, message: str, level: int = logging.INFO) -> None:
        self._events.append((level, message))

    async def commit(self) -> None:
        await self._session.commit()
        for level, message in self._events:
            logger.log(level, message)
        self._events.clear()

    async def rollback(self) -> None:
        self._events.clear()
        await self._session.rollback()
