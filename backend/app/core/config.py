from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import find_dotenv


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=find_dotenv(usecwd=False, raise_error_if_not_found=True),
        extra="ignore",
    )

    APP_NAME: str = "ShortLinks"
    DEBUG: bool = False

    DATABASE_URL: str = ...
    REDIS_URL: str = ...

    ANON_LINKS_PER_HOUR: int = ...
    ANON_LINK_TTL_DAYS: int = ...
    SHORT_CODE_LENGTH: int = ...

    FRONTEND_URL: str = ...
    BASE_URL: str = ...

    # OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""

    # JWT
    JWT_SECRET: str = "changeme-use-a-strong-secret-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_TTL_MINUTES: int = 30
    REFRESH_TOKEN_TTL_DAYS: int = 30

    # URL safety
    BLOCKED_DOMAINS: str = ""  # comma-separated list

    @property
    def blocked_domains_set(self) -> frozenset[str]:
        return frozenset(d.strip() for d in self.BLOCKED_DOMAINS.split(",") if d.strip())


settings = Settings()
