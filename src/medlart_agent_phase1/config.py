from functools import lru_cache

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "MedlArt AI Sales Agent"
    environment: str = "development"
    webhook_verify_token: str = "placeholder_verify_token"
    whatsapp_verify_token: str = "placeholder_whatsapp_token"
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/medlart"
    runtime_mode: str = "OFF"
    meta_app_secret: str = ""
    admin_token: str = "default_admin_token"
    internal_api_key: str = "default_internal_key"
    internal_api_key: str = ""

    # AI Provider Configuration
    ai_provider: str = "openai"  # "openai" or "anthropic"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-20241022"


@lru_cache
def get_settings() -> Settings:
    return Settings()
