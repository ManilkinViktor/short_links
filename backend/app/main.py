import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

from app.api.redirect import router as redirect_router
from app.api.v1 import router as v1_router
from app.core.config import settings
from app.core.logging import setup_logging, shutdown_logging

setup_logging(debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@retry(
    stop=stop_after_attempt(20),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
async def _ping_db(engine) -> None:
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))


@retry(
    stop=stop_after_attempt(20),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
async def _ping_redis(redis) -> None:
    await redis.ping()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    from app.core.deps import engine, redis_client

    logger.info("Starting up %s", settings.APP_NAME)

    await _ping_db(engine)
    logger.info("Database connected: %s", settings.DATABASE_URL.split("@")[-1])

    await _ping_redis(redis_client)
    logger.info("Redis connected: %s", settings.REDIS_URL)

    yield

    logger.info("Shutting down %s", settings.APP_NAME)
    await engine.dispose()
    logger.info("Database disconnected")
    await redis_client.aclose()
    logger.info("Redis disconnected")
    shutdown_logging()


app = FastAPI(
    title=settings.APP_NAME,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next) -> Response:
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "frame-ancestors 'none'"
    )
    return response


app.include_router(v1_router, prefix="/api/v1")
app.include_router(redirect_router)

if __name__ == '__main__':
    uvicorn.run(
        app,
        host='0.0.0.0',
        port=8000,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
