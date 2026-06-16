from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import find_dotenv, dotenv_values


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=find_dotenv('.env.example', usecwd=False, raise_error_if_not_found=True),
        extra="ignore"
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

settings = Settings()
