from contextlib import asynccontextmanager

from fastapi import FastAPI

from medlart_agent_phase1.config import get_settings
from medlart_agent_phase1.config_data.business_config import ConfigManager
from medlart_agent_phase1.internal_api import router as internal_router
from medlart_agent_phase1.webhook import router as webhook_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Validate business configuration
    config_manager = ConfigManager()
    try:
        config_manager.load_from_file(settings.config_file_path)
    except Exception as e:
        raise RuntimeError(f"Failed to load or validate business configuration from {settings.config_file_path}: {e}")
    yield
    # Shutdown logic can be added here if needed


app = FastAPI(
    title=settings.app_name,
    description="MedlArt AI Sales Agent",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(webhook_router, prefix="/api/v1")
app.include_router(internal_router, prefix="/api/v1")
