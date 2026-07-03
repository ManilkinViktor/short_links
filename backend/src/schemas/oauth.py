from pydantic import BaseModel, field_validator


class GoogleTokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int | None = None
    scope: str | None = None


class GoogleUserInfo(BaseModel):
    sub: str
    email: str
    name: str | None = None
    picture: str | None = None


class GitHubTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    scope: str | None = None


class GitHubUser(BaseModel):
    id: int
    login: str
    name: str | None = None
    email: str | None = None
    avatar_url: str | None = None


class GitHubEmail(BaseModel):
    email: str
    primary: bool
    verified: bool
    visibility: str | None = None
