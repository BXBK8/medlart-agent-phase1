from fastapi import APIRouter, Request, Response, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json
from medlart_agent_phase1.config import get_settings
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.models import InboundEvent, Job

router = APIRouter()
settings = get_settings()

@router.get("/webhook")
async def verify_webhook(
    hub_mode: str | None = None,
    hub_challenge: str | None = None,
    hub_verify_token: str | None = None
):
    if hub_mode == "subscribe" and hub_verify_token == settings.webhook_verify_token:
        return int(hub_challenge) if hub_challenge else ""
    raise HTTPException(status_code=403, detail="Verification token mismatch")

@router.post("/webhook")
async def handle_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    # TODO: Add X-Hub-Signature-256 verification here before production
    payload = await request.json()
    
    # Extract meta_message_id for deduplication (simplified for simulator)
    meta_message_id = None
    try:
        entry = payload.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])
        if messages:
            meta_message_id = messages[0].get("id")
    except Exception:
        pass
        
    if not meta_message_id:
        meta_message_id = f"fallback_{hash(json.dumps(payload))}"

    # Check for deduplication
    result = await db.execute(
        select(InboundEvent).where(InboundEvent.meta_message_id == meta_message_id)
    )
    existing_event = result.scalar_one_or_none()

    if existing_event:
        # Already processed, return 200 OK to prevent Meta retries
        return Response(status_code=200)

    # Persist new event
    new_event = InboundEvent(
        meta_message_id=meta_message_id,
        payload=json.dumps(payload),
        status="received"
    )
    db.add(new_event)
    await db.commit()
    await db.refresh(new_event)

    # Enqueue job for processing (placeholder conversation_id for simulator)
    new_job = Job(
        conversation_id=1,
        event_id=new_event.id,
        job_type="process_inbound_message",
        status="pending",
        payload=json.dumps(payload)
    )
    db.add(new_job)
    await db.commit()

    return Response(status_code=200)
