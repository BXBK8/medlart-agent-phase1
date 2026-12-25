from fastapi import APIRouter, Request, Response, HTTPException, Depends
import hmac
import hashlib
from medlart_agent_phase1.config import get_settings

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
async def handle_webhook(request: Request):
    # TODO: Add X-Hub-Signature-256 verification here before processing
    payload = await request.json()
    # TODO: Persist event, deduplicate, and enqueue for processing
    return Response(status_code=200)
