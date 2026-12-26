import json
import logging

from medlart_agent_phase1.ai_adapter import get_ai_adapter
from medlart_agent_phase1.config import get_settings
from medlart_agent_phase1.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)


async def process_inbound_message(payload_str: str) -> str:
    try:
        payload = json.loads(payload_str)

        message_text = ""
        attachments = []
        platform = None

        # Detect payload version
        if isinstance(payload, dict) and payload.get("payload_version") == 2:
            # New sanitized format
            message_text = payload.get("text", "")
            attachments = payload.get("attachments", [])
            platform = payload.get("platform")
            logger.info(f"Processing v2 payload: platform={platform}, attachments={len(attachments)}")
        else:
            # Old raw webhook format (backward compatibility)
            try:
                object_type = payload.get("object")
                platform = "instagram" if object_type == "instagram" else "whatsapp" if object_type == "whatsapp_business_account" else None
                entry = payload.get("entry", [{}])[0]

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
                logger.warning(f"Could not extract message text from raw payload: {e}")
                message_text = "Hello"

        if not message_text and not attachments:
            return "Thank you for contacting MedlArt. How can we assist you today?"

        settings = get_settings()
        adapter = get_ai_adapter(
            provider=settings.ai_provider,
            openai_key=settings.openai_api_key,
            openai_model=settings.openai_model,
            anthropic_key=settings.anthropic_api_key,
            anthropic_model=settings.anthropic_model,
        )

        # Build user message content
        user_content = message_text
        if attachments:
            # Phase 2/3: Add attachment descriptions here
            attachment_summary = f"[Received {len(attachments)} attachment(s): {', '.join(a['type'] for a in attachments)}]"
            user_content = f"{message_text} {attachment_summary}".strip() if message_text else attachment_summary

        ai_messages = [{"role": "user", "content": user_content}]
        response_text = await adapter.generate_response(messages=ai_messages, system_prompt=SYSTEM_PROMPT)
        return response_text

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON payload: {e}")
        return "We apologize, but we are currently experiencing technical difficulties. A human coordinator will contact you shortly."
    except Exception as e:
        logger.error(f"Error processing inbound message: {e}")
        return "We apologize, but we are currently experiencing technical difficulties. A human coordinator will contact you shortly."
