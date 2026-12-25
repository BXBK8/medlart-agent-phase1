from fastapi import FastAPI

from medlart_agent_phase1.config import get_settings
from medlart_agent_phase1.internal_api import router as internal_router
from medlart_agent_phase1.webhook import router as webhook_router

settings = get_settings()

app = FastAPI(title=settings.app_name, description="MedlArt AI Sales Agent", version="0.1.0")

app.include_router(webhook_router, prefix="/api/v1")
app.include_router(internal_router, prefix="/api/v1")
