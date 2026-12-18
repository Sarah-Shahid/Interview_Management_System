from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_PROJECT_ROOT / ".env"), extra="ignore")

    database_url: str
    jwt_secret: str
    cookie_secure: bool = False
    first_admin_name: str = ""
    first_admin_email: str = ""
    first_admin_password: str = ""
    llm_api_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    test_database_url: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
