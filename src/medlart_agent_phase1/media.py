import logging
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)


def extract_attachment_metadata(raw_payload: dict) -> list[dict[str, Any]]:
    """Extract attachment metadata from raw webhook payload without persisting URLs."""
    attachments = []
    object_type = raw_payload.get("object")

    try:
        if object_type == "instagram":
            entry = raw_payload.get("entry", [{}])[0]
            messaging = entry.get("messaging", [])
            if messaging:
                message = messaging[0].get("message", {})
                for att in message.get("attachments", []):
                    att_type = att.get("type", "unknown")
                    payload_data = att.get("payload", {})
                    # Extract media_id if available, never store URL
                    media_id = payload_data.get("id") or payload_data.get("url", "").split("/")[-1].split("?")[0]
                    if media_id and media_id != 'payload_data.get("url", "")':
                        attachments.append(
                            {
                                "type": att_type,
                                "media_id": media_id,
                                "mime_type": None,  # Instagram doesn't always provide this
                            }
                        )

        elif object_type == "whatsapp_business_account":
            entry = raw_payload.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            messages = value.get("messages", [])
            if messages:
                msg = messages[0]
                # WhatsApp puts media type as a key in the message object
                for media_type in ["image", "audio", "video", "document", "sticker"]:
                    if media_type in msg:
                        media_data = msg[media_type]
                        attachments.append(
                            {
                                "type": media_type,
                                "media_id": media_data.get("id"),
                                "mime_type": media_data.get("mime_type"),
                                "sha256": media_data.get("sha256"),
                                "caption": media_data.get("caption"),
                            }
                        )
    except Exception as e:
        logger.warning(f"Failed to extract attachment metadata: {e}")

    return attachments


def sanitize_webhook_payload(raw_payload: dict) -> dict[str, Any]:
    """Create a minimal, versioned payload structure without sensitive data."""
    object_type = raw_payload.get("object")
    platform = "instagram" if object_type == "instagram" else "whatsapp" if object_type == "whatsapp_business_account" else "unknown"

    # Extract minimal routing info
    sender_id = None
    recipient_id = None
    text = ""
    meta_message_id = None

    try:
        if object_type == "instagram":
            entry = raw_payload.get("entry", [{}])[0]
            recipient_id = entry.get("id")
            messaging = entry.get("messaging", [])
            if messaging:
                sender_id = messaging[0].get("sender", {}).get("id")
                message = messaging[0].get("message", {})
                text = message.get("text", "")
                meta_message_id = message.get("mid")

        elif object_type == "whatsapp_business_account":
            entry = raw_payload.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            recipient_id = value.get("metadata", {}).get("phone_number_id")
            messages = value.get("messages", [])
            if messages:
                msg = messages[0]
                sender_id = msg.get("from")
                text = msg.get("text", {}).get("body", "")
                meta_message_id = msg.get("id")
    except Exception as e:
        logger.warning(f"Failed to extract minimal payload info: {e}")

    # Build sanitized structure
    sanitized = {
        "payload_version": 2,
        "platform": platform,
        "meta_message_id": meta_message_id,
        "sender_id": sender_id,
        "recipient_id": recipient_id,
        "text": text,
        "attachments": extract_attachment_metadata(raw_payload),
        "received_at": datetime.now(UTC).isoformat(),
    }

    return sanitized
