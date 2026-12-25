import asyncio
import json
import logging
import uuid

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from medlart_agent_phase1.business.consent import CONSENT_REQUEST_MESSAGE, health_processing_allowed
from medlart_agent_phase1.business.control import get_runtime_mode, is_processing_allowed
from medlart_agent_phase1.business.escalation import detect_escalation
from medlart_agent_phase1.business.output_guard import pricing_output_guard
from medlart_agent_phase1.business.safety import medical_safety_guard
from medlart_agent_phase1.database import AsyncSessionLocal
from medlart_agent_phase1.models import Conversation, Job, OutboundMessage
from medlart_agent_phase1.outbound import MockProvider, OutboundService, OutboundStatus
from medlart_agent_phase1.processor import process_inbound_message

logger = logging.getLogger(__name__)


async def process_job(job_id: int) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Job).where(Job.id == job_id).with_for_update())
        job = result.scalar_one_or_none()
        if not job:
            return

        await db.execute(update(Job).where(Job.id == job.id).values(status="processing"))
        await db.commit()

        result = await db.execute(
            select(Conversation).where(Conversation.id == job.conversation_id).with_for_update().options(selectinload(Conversation.contact))
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            logger.error(f"Conversation {job.conversation_id} not found for job {job.id}")
            await db.execute(update(Job).where(Job.id == job.id).values(status="failed"))
            await db.commit()
            return

        mode = await get_runtime_mode(db)
        if not await is_processing_allowed(db, mode, str(conversation.status or "active")):
            logger.info(f"Job {job.id}: processing not allowed (mode={mode}, status={conversation.status}), skipping")
            await db.execute(update(Job).where(Job.id == job.id).values(status="completed"))
            await db.commit()
            return

        if not health_processing_allowed(conversation.consent_status or "pending"):  # type: ignore[arg-type]
            logger.info(f"Job {job.id}: consent not granted, sending consent request")
            outbound = OutboundMessage(
                conversation_id=conversation.id,
                channel_account_id=job.channel_account_id,
                content=CONSENT_REQUEST_MESSAGE,
                message_type="text",
                status=OutboundStatus.QUEUED.value,
                idempotency_key=str(uuid.uuid4()),
            )
            db.add(outbound)
            await db.commit()
            await db.refresh(outbound)

            service = OutboundService(db=db, provider=MockProvider())
            await service.dispatch(int(outbound.id))

            await db.execute(update(Job).where(Job.id == job.id).values(status="completed"))
            await db.commit()
            return

        payload = str(job.payload or "")
        message_text = ""
        try:
            payload_dict = json.loads(payload)
            object_type = payload_dict.get("object")
            entry = payload_dict.get("entry", [{}])[0]
            if object_type == "instagram":
                messaging = entry.get("messaging", [])
                if messaging:
                    message_text = messaging[0].get("message", {}).get("text", "")
            elif object_type == "whatsapp_business_account":
                changes = entry.get("changes", [{}])[0]
                value = changes.get("value", {})
                messages = value.get("messages", [])
                if messages:
                    message_text = messages[0].get("text", {}).get("body", "")
        except Exception as e:
            logger.warning(f"Could not extract message text: {e}")

        escalation_reason = detect_escalation(message_text)
        if escalation_reason:
            logger.info(f"Job {job.id}: escalation detected ({escalation_reason}), creating handoff")
            conversation.status = "handoff"  # type: ignore[assignment]
            outbound = OutboundMessage(
                conversation_id=conversation.id,
                channel_account_id=job.channel_account_id,
                content="Thank you for your message. A human coordinator will contact you shortly.",
                message_type="text",
                status=OutboundStatus.QUEUED.value,
                idempotency_key=str(uuid.uuid4()),
            )
            db.add(outbound)
            await db.commit()
            await db.refresh(outbound)

            service = OutboundService(db=db, provider=MockProvider())
            await service.dispatch(int(outbound.id))

            await db.execute(update(Job).where(Job.id == job.id).values(status="completed"))
            await db.commit()
            return

        ai_draft = await process_inbound_message(str(payload))
        safe, reason = medical_safety_guard(ai_draft)
        if not safe:
            logger.warning(f"Job {job.id}: safety guard rejected draft ({reason}), using fallback")
            final_response = "For your safety and to provide accurate information, I recommend discussing this directly with one of our licensed medical coordinators. I can help you schedule a consultation."
        else:
            pricing_safe, pricing_reason = pricing_output_guard(ai_draft)
            if not pricing_safe:
                logger.warning(f"Job {job.id}: pricing output guard rejected draft ({pricing_reason}), using fallback")
                final_response = "For accurate and up-to-date pricing information, I recommend scheduling a consultation with one of our coordinators who can provide you with a personalized quote."
            else:
                final_response = ai_draft

        outbound = OutboundMessage(
            conversation_id=conversation.id,
            channel_account_id=job.channel_account_id,
            content=final_response,
            message_type="text",
            status=OutboundStatus.QUEUED.value,
            idempotency_key=str(uuid.uuid4()),
        )
        db.add(outbound)
        await db.commit()
        await db.refresh(outbound)

        service = OutboundService(db=db, provider=MockProvider())
        await service.dispatch(int(outbound.id))

        await db.execute(update(Job).where(Job.id == job.id).values(status="completed"))
        await db.commit()
        logger.info(f"Job {job.id} completed successfully.")


async def worker_loop() -> None:
    logger.info("Queue worker started. Polling for pending jobs...")
    while True:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Job).where(Job.status == "pending").order_by(Job.created_at.asc()).limit(1).with_for_update(skip_locked=True)
            )
            job = result.scalar_one_or_none()

            if job:
                logger.info(f"Found pending job {job.id}")
                try:
                    await process_job(job.id)
                except Exception as e:
                    logger.error(f"Error processing job {job.id}: {e}")
                    async with AsyncSessionLocal() as db2:
                        await db2.execute(update(Job).where(Job.id == job.id).values(status="failed", retry_count=Job.retry_count + 1))
                        await db2.commit()
            else:
                await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(worker_loop())
