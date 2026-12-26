import hashlib
import hmac
import json

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.business.control import get_runtime_mode, is_processing_allowed
from medlart_agent_phase1.config import Settings, get_settings
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.media import sanitize_webhook_payload
from medlart_agent_phase1.models import (
    BusinessAccount,
    ChannelAccount,
    ChannelType,
    Contact,
    Conversation,
    InboundEvent,
    Job,
)

router = APIRouter()


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str | None = None,
    hub_challenge: str | None = None,
    hub_verify_token: str | None = None,
    settings: Settings = Depends(get_settings),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.webhook_verify_token:
        return int(hub_challenge) if hub_challenge else ""
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@router.post("/webhook")
async def handle_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    # M2: Signature Verification
    signature = request.headers.get("X-Hub-Signature-256", "")
    raw_body = await request.body()

    if settings.meta_app_secret:
        expected_signature = (
            "sha256="
            + hmac.new(
                settings.meta_app_secret.encode("utf-8"),
                raw_body,
                hashlib.sha256,
            ).hexdigest()
        )
        if not hmac.compare_digest(signature, expected_signature):
            raise HTTPException(status_code=403, detail="Invalid signature")

    payload = json.loads(raw_body)

    # M1: Identify Channel Account
    object_type = payload.get("object")
    if object_type == "whatsapp_business_account":
        channel_type = ChannelType.WHATSAPP
        entry = payload.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        platform_account_id = value.get("metadata", {}).get("phone_number_id", "default_waba")
        messages = value.get("messages", [])
        channel_id = messages[0].get("from") if messages else None
    elif object_type == "instagram":
        channel_type = ChannelType.INSTAGRAM
        entry = payload.get("entry", [{}])[0]
        platform_account_id = entry.get("id", "default_ig_page")
        messaging = entry.get("messaging", [])
        channel_id = messaging[0].get("sender", {}).get("id") if messaging else None
    else:
        raise HTTPException(status_code=400, detail="Unknown object type")

    if not channel_id:
        raise HTTPException(status_code=400, detail="Missing sender identifier")

    # Find or create BusinessAccount
    result = await db.execute(select(BusinessAccount).limit(1))
    business_account = result.scalar_one_or_none()
    if not business_account:
        business_account = BusinessAccount(name="MedlArt Default")
        db.add(business_account)
        await db.flush()

    # Find or create ChannelAccount
    result = await db.execute(
        select(ChannelAccount).where(
            ChannelAccount.channel_type == channel_type,
            ChannelAccount.platform_account_id == platform_account_id,
        )
    )
    channel_account = result.scalar_one_or_none()
    if not channel_account:
        channel_account = ChannelAccount(
            business_account_id=business_account.id,
            channel_type=channel_type,
            platform_account_id=platform_account_id,
        )
        db.add(channel_account)
        await db.flush()

    # Find or create Contact
    result = await db.execute(
        select(Contact).where(
            Contact.channel_account_id == channel_account.id,
            Contact.channel_id == channel_id,
        )
    )
    contact = result.scalar_one_or_none()
    if not contact:
        contact = Contact(channel_account_id=channel_account.id, channel_id=channel_id)
        db.add(contact)
        await db.flush()

    # Find or create active Conversation
    result = await db.execute(
        select(Conversation).where(
            Conversation.contact_id == contact.id,
            Conversation.status == "active",
        )
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        conversation = Conversation(contact_id=contact.id, channel_account_id=channel_account.id)
        db.add(conversation)
        await db.flush()

    # Extract meta_message_id for deduplication
    meta_message_id = None
    if object_type == "instagram":
        messaging = payload.get("entry", [{}])[0].get("messaging", [])
        if messaging:
            meta_message_id = messaging[0].get("message", {}).get("mid")
    elif object_type == "whatsapp_business_account":
        changes = payload.get("entry", [{}])[0].get("changes", [{}])[0]
        messages = changes.get("value", {}).get("messages", [])
        if messages:
            meta_message_id = messages[0].get("id")

    if not meta_message_id:
        meta_message_id = f"fallback_{hash(json.dumps(payload))}"

    # Check for duplicate event
    result = await db.execute(select(InboundEvent).where(InboundEvent.meta_message_id == meta_message_id))
    existing_event = result.scalar_one_or_none()
    if existing_event:
        return Response(status_code=200)

    # M4: Mode gating - check if processing is allowed
    mode = await get_runtime_mode(db)
    conv_status = str(conversation.status) if conversation.status else "active"
    if not await is_processing_allowed(db, mode, conv_status):
        return Response(status_code=200)

    # Persist Event and Job
    sanitized_payload = sanitize_webhook_payload(payload)
    sanitized_json = json.dumps(sanitized_payload)

    new_event = InboundEvent(
        channel_account_id=channel_account.id,
        meta_message_id=meta_message_id,
        payload=sanitized_json,
        status="received",
    )
    db.add(new_event)
    await db.flush()

    new_job = Job(
        conversation_id=conversation.id,
        channel_account_id=channel_account.id,
        event_id=new_event.id,
        job_type="process_inbound_message",
        status="pending",
        payload=sanitized_json,
    )
    db.add(new_job)
    await db.commit()

    return Response(status_code=200)
