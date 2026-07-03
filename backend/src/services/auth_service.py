import logging
import secrets
import uuid
from datetime import datetime, timezone
from urllib.parse import urlencode

import httpx
from pydantic import ValidationError
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.core.config import settings
from src.core.security import create_access_token, create_refresh_token
from src.core.uow import UnitOfWork
from src.models.user import User
from src.schemas.oauth import (
    GitHubEmail,
    GitHubTokenResponse,
    GitHubUser,
    GoogleTokenResponse,
    GoogleUserInfo,
)

logger = logging.getLogger(__name__)

_TIMEOUT = httpx.Timeout(10.0, connect=5.0)

_GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

_GITHUB_AUTH_URL = "https://github.com/login/oauth/authorize"
_GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
_GITHUB_USER_URL = "https://api.github.com/user"
_GITHUB_EMAILS_URL = "https://api.github.com/user/emails"

_REFRESH_TTL = settings.REFRESH_TOKEN_TTL_DAYS * 86400


def _require_json(resp: httpx.Response, context: str) -> dict:
    """Validate Content-Type is JSON, then parse and return the body."""
    ct = resp.headers.get("content-type", "")
    if "application/json" not in ct:
        raise ValueError(
            f"[{context}] unexpected Content-Type {ct!r}; "
            f"status={resp.status_code} body={resp.text[:200]!r}"
        )
    return resp.json()


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=4),
    retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
    reraise=True,
)
async def _http_get(client: httpx.AsyncClient, url: str, **kwargs) -> httpx.Response:
    return await client.get(url, timeout=_TIMEOUT, **kwargs)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=4),
    retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
    reraise=True,
)
async def _http_post(client: httpx.AsyncClient, url: str, **kwargs) -> httpx.Response:
    return await client.post(url, timeout=_TIMEOUT, **kwargs)


def _callback_url(provider: str) -> str:
    return f"{settings.FRONTEND_URL}/api/v1/auth/{provider}/callback"


class AuthService:
    def __init__(self, uow: UnitOfWork, redis) -> None:
        self.uow = uow
        self.redis = redis

    # ── OAuth state helpers ────────────────────────────────────────────────

    async def create_state(self) -> str:
        state = secrets.token_urlsafe(24)
        await self.redis.setex(f"oauth_state:{state}", 600, "1")
        return state

    async def verify_state(self, state: str) -> bool:
        key = f"oauth_state:{state}"
        exists = await self.redis.exists(key)
        if exists:
            await self.redis.delete(key)
        return bool(exists)

    # ── Token management ──────────────────────────────────────────────────

    async def issue_tokens(self, user: User) -> tuple[str, str]:
        access = create_access_token(user.id, user.email)
        refresh = create_refresh_token()
        await self.redis.setex(f"refresh:{refresh}", _REFRESH_TTL, str(user.id))
        return access, refresh

    async def rotate_refresh_token(self, old_token: str) -> tuple[str, str] | None:
        user_id_str = await self.redis.get(f"refresh:{old_token}")
        if not user_id_str:
            return None
        await self.redis.delete(f"refresh:{old_token}")
        user = await self.uow.users.get_by_id(uuid.UUID(user_id_str))
        if user is None or not user.is_active:
            return None
        return await self.issue_tokens(user)

    async def revoke_refresh_token(self, token: str) -> None:
        await self.redis.delete(f"refresh:{token}")

    # ── Google OAuth ──────────────────────────────────────────────────────

    def google_auth_url(self, state: str) -> str:
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": _callback_url("google"),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
        }
        return f"{_GOOGLE_AUTH_URL}?{urlencode(params)}"

    async def handle_google_callback(self, code: str) -> User:
        async with httpx.AsyncClient() as client:
            token_resp = await _http_post(
                client,
                _GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": _callback_url("google"),
                    "grant_type": "authorization_code",
                },
            )
            token_resp.raise_for_status()
            token_data = GoogleTokenResponse.model_validate(
                _require_json(token_resp, "Google token endpoint")
            )

            info_resp = await _http_get(
                client,
                _GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {token_data.access_token}"},
            )
            info_resp.raise_for_status()
            info = GoogleUserInfo.model_validate(
                _require_json(info_resp, "Google userinfo endpoint")
            )

        return await self._upsert_user(
            google_id=info.sub,
            email=info.email,
            name=info.name or info.email.split("@")[0],
            avatar_url=info.picture,
        )

    # ── GitHub OAuth ──────────────────────────────────────────────────────

    def github_auth_url(self, state: str) -> str:
        params = {
            "client_id": settings.GITHUB_CLIENT_ID,
            "redirect_uri": _callback_url("github"),
            "scope": "user:email",
            "state": state,
        }
        return f"{_GITHUB_AUTH_URL}?{urlencode(params)}"

    async def handle_github_callback(self, code: str) -> User:
        async with httpx.AsyncClient() as client:
            token_resp = await _http_post(
                client,
                _GITHUB_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "client_secret": settings.GITHUB_CLIENT_SECRET,
                    "redirect_uri": _callback_url("github"),
                },
                headers={"Accept": "application/json"},
            )
            token_resp.raise_for_status()
            token_data = GitHubTokenResponse.model_validate(
                _require_json(token_resp, "GitHub token endpoint")
            )

            user_resp = await _http_get(
                client,
                _GITHUB_USER_URL,
                headers={"Authorization": f"Bearer {token_data.access_token}"},
            )
            user_resp.raise_for_status()
            gh_user = GitHubUser.model_validate(
                _require_json(user_resp, "GitHub user endpoint")
            )

            email = gh_user.email
            if not email:
                emails_resp = await _http_get(
                    client,
                    _GITHUB_EMAILS_URL,
                    headers={"Authorization": f"Bearer {token_data.access_token}"},
                )
                emails_resp.raise_for_status()
                raw_emails = _require_json(emails_resp, "GitHub emails endpoint")
                emails = [GitHubEmail.model_validate(e) for e in raw_emails]
                primary = next(
                    (e for e in emails if e.primary and e.verified),
                    None,
                )
                email = primary.email if primary else f"gh_{gh_user.id}@noreply.github.com"

        return await self._upsert_user(
            github_id=str(gh_user.id),
            email=email,
            name=gh_user.name or gh_user.login or email.split("@")[0],
            avatar_url=gh_user.avatar_url,
        )

    # ── Internal ──────────────────────────────────────────────────────────

    async def _upsert_user(
        self,
        email: str,
        name: str,
        avatar_url: str | None,
        google_id: str | None = None,
        github_id: str | None = None,
    ) -> User:
        user = (
            await self.uow.users.get_by_google_id(google_id)
            if google_id
            else await self.uow.users.get_by_github_id(github_id)
        )
        if user is None:
            user = await self.uow.users.get_by_email(email)

        if user is None:
            user = User(
                email=email,
                name=name,
                avatar_url=avatar_url,
                google_id=google_id,
                github_id=github_id,
            )
            self.uow.users.add(user)
            self.uow.record(f"user.created email={email}")
        else:
            if google_id and not user.google_id:
                user.google_id = google_id
            if github_id and not user.github_id:
                user.github_id = github_id
            user.name = name
            user.avatar_url = avatar_url

        user.last_login_at = datetime.now(timezone.utc)
        await self.uow.commit()
        return user
