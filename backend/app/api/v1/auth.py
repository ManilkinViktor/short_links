import logging

from fastapi import APIRouter, Cookie, Depends, Response, status
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.core.deps import get_current_user, get_redis, get_uow
from app.core.uow import UnitOfWork
from app.models.user import User
from app.schemas.user import UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

_COOKIE_OPTS = dict(httponly=True, samesite="lax", secure=False)
_ACCESS_MAX_AGE = settings.ACCESS_TOKEN_TTL_MINUTES * 60
_REFRESH_MAX_AGE = settings.REFRESH_TOKEN_TTL_DAYS * 86400

_LOGIN_URL = f"{settings.FRONTEND_URL}/login"


def _set_auth_cookies(response: Response, access: str, refresh: str) -> None:
    response.set_cookie("access_token", access, max_age=_ACCESS_MAX_AGE, **_COOKIE_OPTS)
    response.set_cookie("refresh_token", refresh, max_age=_REFRESH_MAX_AGE, **_COOKIE_OPTS)


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")


def _auth_service(uow=Depends(get_uow), redis=Depends(get_redis)) -> AuthService:
    return AuthService(uow, redis)


# ── Providers ──────────────────────────────────────────────────────────────

@router.get("/providers")
async def providers() -> dict:
    return {
        "google": bool(settings.GOOGLE_CLIENT_ID),
        "github": bool(settings.GITHUB_CLIENT_ID),
    }


# ── Google ─────────────────────────────────────────────────────────────────

@router.get("/google")
async def google_login(svc: AuthService = Depends(_auth_service)):
    if not settings.GOOGLE_CLIENT_ID:
        return RedirectResponse(f"{_LOGIN_URL}?error=google_not_configured")
    state = await svc.create_state()
    return RedirectResponse(svc.google_auth_url(state))


@router.get("/google/callback")
async def google_callback(
    code: str,
    state: str,
    svc: AuthService = Depends(_auth_service),
):
    if not await svc.verify_state(state):
        return RedirectResponse(f"{_LOGIN_URL}?error=invalid_state")
    try:
        user = await svc.handle_google_callback(code)
    except Exception:
        logger.exception("Google OAuth callback failed")
        return RedirectResponse(f"{_LOGIN_URL}?error=oauth_failed")

    access, refresh = await svc.issue_tokens(user)
    response = RedirectResponse(f"{settings.FRONTEND_URL}/")
    _set_auth_cookies(response, access, refresh)
    return response


# ── GitHub ─────────────────────────────────────────────────────────────────

@router.get("/github")
async def github_login(svc: AuthService = Depends(_auth_service)):
    if not settings.GITHUB_CLIENT_ID:
        return RedirectResponse(f"{_LOGIN_URL}?error=github_not_configured")
    state = await svc.create_state()
    return RedirectResponse(svc.github_auth_url(state))


@router.get("/github/callback")
async def github_callback(
    code: str,
    state: str,
    svc: AuthService = Depends(_auth_service),
):
    if not await svc.verify_state(state):
        return RedirectResponse(f"{_LOGIN_URL}?error=invalid_state")
    try:
        user = await svc.handle_github_callback(code)
    except Exception:
        logger.exception("GitHub OAuth callback failed")
        return RedirectResponse(f"{_LOGIN_URL}?error=oauth_failed")

    access, refresh = await svc.issue_tokens(user)
    response = RedirectResponse(f"{settings.FRONTEND_URL}/")
    _set_auth_cookies(response, access, refresh)
    return response


# ── Token management ────────────────────────────────────────────────────────

@router.post("/refresh")
async def refresh_token(
    refresh_token: str | None = Cookie(default=None),
    svc: AuthService = Depends(_auth_service),
):
    if not refresh_token:
        return Response(status_code=status.HTTP_401_UNAUTHORIZED)
    result = await svc.rotate_refresh_token(refresh_token)
    if result is None:
        return Response(status_code=status.HTTP_401_UNAUTHORIZED)
    access, new_refresh = result
    response = Response()
    _set_auth_cookies(response, access, new_refresh)
    return response


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    svc: AuthService = Depends(_auth_service),
):
    if refresh_token:
        await svc.revoke_refresh_token(refresh_token)
    _clear_auth_cookies(response)


# ── Current user ────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserRead)
async def me(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(user)
