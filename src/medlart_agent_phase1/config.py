from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    app_name: str = "MedlArt AI Sales Agent"
    environment: str = "development"
    webhook_verify_token: str = "placeholder_verify_token"
    whatsapp_verify_token: str = "placeholder_whatsapp_token"
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/medlart"
    runtime_mode: str = "OFF"  # OFF, SIMULATOR, ALLOWLIST, LIVE_SUPERVISED, LIVE

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
