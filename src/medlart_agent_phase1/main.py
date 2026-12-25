"""FastAPI application for MedlArt AI Sales Agent."""

import os

from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.business.control import get_runtime_mode, set_runtime_mode
from medlart_agent_phase1.config import get_settings
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.models import Conversation, Handoff
from medlart_agent_phase1.webhook import router as webhook_router

settings = get_settings()

app = FastAPI(title=settings.app_name, description="Phase 1: WhatsApp Foundation for MedlArt AI Sales Agent", version="0.1.0")

app.include_router(webhook_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "mode": settings.runtime_mode}


def _get_admin_token() -> str:
    return os.environ.get("ADMIN_TOKEN", "") or settings.admin_token


def verify_admin_token(x_admin_token: str | None) -> None:
    expected = _get_admin_token()
    if not expected:
        raise HTTPException(status_code=500, detail="Admin token not configured")
    if not x_admin_token or x_admin_token != expected:
        raise HTTPException(status_code=403, detail="Invalid admin token")


@app.post("/admin/mode")
async def admin_set_mode(mode: str, db: AsyncSession = Depends(get_db), x_admin_token: str | None = Header(None)):
    verify_admin_token(x_admin_token)
    new_mode = await set_runtime_mode(db, mode)
    await db.commit()
    return {"mode": new_mode}


@app.get("/admin/mode")
async def admin_get_mode(db: AsyncSession = Depends(get_db), x_admin_token: str | None = Header(None)):
    verify_admin_token(x_admin_token)
    mode = await get_runtime_mode(db)
    return {"mode": mode}


@app.post("/admin/conversations/{conversation_id}/pause")
async def admin_pause_conversation(conversation_id: int, db: AsyncSession = Depends(get_db), x_admin_token: str | None = Header(None)):
    verify_admin_token(x_admin_token)
    from sqlalchemy import update

    await db.execute(update(Conversation).where(Conversation.id == conversation_id).values(status="paused"))
    await db.commit()
    return {"conversation_id": conversation_id, "status": "paused"}


@app.post("/admin/conversations/{conversation_id}/resume")
async def admin_resume_conversation(conversation_id: int, db: AsyncSession = Depends(get_db), x_admin_token: str | None = Header(None)):
    verify_admin_token(x_admin_token)
    from sqlalchemy import update

    await db.execute(update(Conversation).where(Conversation.id == conversation_id).values(status="active"))
    await db.commit()
    return {"conversation_id": conversation_id, "status": "active"}


@app.post("/admin/kill-switch")
async def admin_kill_switch(db: AsyncSession = Depends(get_db), x_admin_token: str | None = Header(None)):
    verify_admin_token(x_admin_token)
    await set_runtime_mode(db, "OFF")
    await db.commit()
    return {"mode": "OFF"}


@app.get("/admin/handoffs/{handoff_id}")
async def admin_get_handoff(handoff_id: int, db: AsyncSession = Depends(get_db), x_admin_token: str | None = Header(None)):
    verify_admin_token(x_admin_token)
    from sqlalchemy import select

    result = await db.execute(select(Handoff).where(Handoff.id == handoff_id))
    handoff = result.scalar_one_or_none()
    if not handoff:
        raise HTTPException(status_code=404, detail="Handoff not found")
    return {
        "id": handoff.id,
        "conversation_id": handoff.conversation_id,
        "reason": handoff.reason,
        "triggered_at": handoff.triggered_at,
        "resolved_at": handoff.resolved_at,
    }
