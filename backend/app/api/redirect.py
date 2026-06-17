from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from redis.asyncio import Redis

from app.core.deps import get_redis, get_uow
from app.core.utils import client_ip
from app.core.uow import UnitOfWork
from app.services.redirect_service import RedirectService

router = APIRouter(tags=["redirect"])

_NOT_FOUND_HTML = """<!doctype html>
<html lang="ru"><head><meta charset="UTF-8"><title>Ссылка не найдена</title>
<style>body{font-family:sans-serif;text-align:center;padding:80px;color:#333}
h1{font-size:2rem}p{color:#666}a{color:#2563eb}</style></head>
<body><h1>404</h1><p>Ссылка не найдена или истёк срок действия.</p>
<a href="/">← На главную</a></body></html>"""


@router.get("/r/{short_code}", response_model=None)
async def redirect(
    short_code: str,
    request: Request,
    uow: UnitOfWork = Depends(get_uow),
    redis: Redis = Depends(get_redis),
) -> RedirectResponse | HTMLResponse:
    ip = client_ip(request)
    user_agent = request.headers.get("User-Agent")

    target = await RedirectService(uow, redis).resolve(short_code, ip, user_agent)
    if target is None:
        return HTMLResponse(content=_NOT_FOUND_HTML, status_code=404)

    response = RedirectResponse(url=target, status_code=301)
    response.headers["Cache-Control"] = "no-store"
    return response
