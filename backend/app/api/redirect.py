from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db
from app.services.redirect_service import RedirectService

router = APIRouter(tags=["redirect"])

_NOT_FOUND_HTML = """<!doctype html>
<html lang="ru"><head><meta charset="UTF-8"><title>Ссылка не найдена</title>
<style>body{font-family:sans-serif;text-align:center;padding:80px;color:#333}
h1{font-size:2rem}p{color:#666}a{color:#2563eb}</style></head>
<body><h1>404</h1><p>Ссылка не найдена или истёк срок действия.</p>
<a href="/">← На главную</a></body></html>"""


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.get("/r/{short_code}", response_model=None)
async def redirect(
    short_code: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse | HTMLResponse:
    ip = _client_ip(request)
    user_agent = request.headers.get("User-Agent")

    target = await RedirectService(db).resolve(short_code, ip, user_agent)
    if target is None:
        return HTMLResponse(content=_NOT_FOUND_HTML, status_code=404)

    return RedirectResponse(url=target, status_code=301)
