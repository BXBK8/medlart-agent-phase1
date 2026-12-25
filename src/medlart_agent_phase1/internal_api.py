import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.business.control import set_runtime_mode
from medlart_agent_phase1.config import Settings, get_settings
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.models import (
    Conversation,
    Handoff,
    Job,
    SystemState,
    TakeoverEvent,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal", tags=["internal"])


async def require_internal_auth(
    x_internal_api_key: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    if not x_internal_api_key or x_internal_api_key != settings.internal_api_key:
        raise HTTPException(status_code=403, detail="Invalid or missing internal API key")


@router.get("/health")
async def get_system_health(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_internal_auth),
):
    """Returns system mode, pending job count, and active handoff count."""
    mode_result = await db.execute(select(SystemState).where(SystemState.id == 1))
    state = mode_result.scalar_one_or_none()
    runtime_mode = state.runtime_mode if state else "UNKNOWN"

    pending_jobs = await db.execute(select(func.count(Job.id)).where(Job.status == "pending"))
    pending_count = pending_jobs.scalar() or 0

    active_handoffs = await db.execute(select(func.count(Conversation.id)).where(Conversation.status.in_(["handoff", "paused"])))
    handoff_count = active_handoffs.scalar() or 0

    return {
        "runtime_mode": runtime_mode,
        "pending_jobs": pending_count,
        "active_handoffs": handoff_count,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/handoffs")
async def get_handoff_queue(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_internal_auth),
):
    """Returns a sanitized list of conversations requiring human attention."""
    result = await db.execute(
        select(Conversation, Handoff)
        .outerjoin(Handoff, Conversation.id == Handoff.conversation_id)
        .where(Conversation.status.in_(["handoff", "paused"]))
        .order_by(Handoff.triggered_at.desc().nulls_last())
    )
    rows = result.all()

    queue = []
    for conv, handoff in rows:
        queue.append(
            {
                "conversation_id": conv.id,
                "channel": conv.channel_account.channel_type.value if conv.channel_account else "unknown",
                "status": conv.status,
                "handoff_reason": handoff.reason if handoff else "unknown",
                "triggered_at": handoff.triggered_at.isoformat() if handoff and handoff.triggered_at else None,
            }
        )
    return {"handoffs": queue, "count": len(queue)}


@router.post("/conversations/{conversation_id}/takeover")
async def initiate_human_takeover(
    conversation_id: int,
    human_user_id: str,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_internal_auth),
):
    """Atomically pauses a conversation and logs human takeover."""
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id).with_for_update())
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv.status = "paused"  # type: ignore[assignment]

    takeover = TakeoverEvent(
        conversation_id=conversation_id,
        human_user_id=human_user_id,
        started_at=datetime.now(UTC),
        source="internal_api",
    )
    db.add(takeover)
    await db.commit()

    logger.info(f"Human takeover initiated for conversation {conversation_id} by {human_user_id}")
    return {"status": "success", "message": f"Conversation {conversation_id} paused and assigned to {human_user_id}"}


@router.post("/conversations/{conversation_id}/release")
async def release_to_ai(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_internal_auth),
):
    """Releases a conversation back to AI processing."""
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id).with_for_update())
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conv.status = "active"  # type: ignore[assignment]
    await db.commit()

    logger.info(f"Conversation {conversation_id} released back to AI")
    return {"status": "success", "message": f"Conversation {conversation_id} released to AI"}


@router.post("/system/kill")
async def emergency_kill_switch(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(require_internal_auth),
):
    """Immediately sets runtime mode to OFF, halting all AI processing."""
    new_mode = await set_runtime_mode(db, "OFF", updated_by="internal_api_kill_switch")
    await db.commit()
    logger.critical("EMERGENCY KILL SWITCH ACTIVATED: Runtime mode set to OFF")
    return {"status": "success", "runtime_mode": new_mode}
