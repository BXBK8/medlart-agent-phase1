from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "MedlArt AI Sales Agent"
    environment: str = "development"
    webhook_verify_token: str = "placeholder_verify_token"
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/medlart"
    meta_app_secret: str = ""
    meta_page_access_token: str = ""
    admin_token: str = "default_admin_token"
    internal_api_key: str = "default_internal_key"
    config_file_path: str = "src/medlart_agent_phase1/config_data/sample_config.json"

    # Media Processing Limits
    max_media_file_size: int = 20971520  # 20 MB
    max_voice_duration_seconds: int = 600  # 10 minutes
    supported_image_formats: list[str] = ["jpg", "jpeg", "png", "gif", "webp"]
    supported_audio_formats: list[str] = ["mp3", "mp4", "mpeg", "mpga", "m4a", "wav", "webm", "ogg", "flac"]

    # AI Provider Configuration
    ai_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-6.3-astra"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-sonnet-20241022"


def get_settings() -> Settings:
    return Settings()
