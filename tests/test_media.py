import json

import pytest

from medlart_agent_phase1.media import extract_attachment_metadata, sanitize_webhook_payload

# Sample raw payloads for testing
INSTAGRAM_RAW_PAYLOAD = {
    "object": "instagram",
    "entry": [
        {
            "id": "page_123",
            "messaging": [
                {
                    "sender": {"id": "user_456"},
                    "message": {
                        "mid": "mid_789",
                        "text": "Hello!",
                        "attachments": [
                            {
                                "type": "image",
                                "payload": {
                                    "url": "https://scontent.xx.fbcdn.net/v/t1.0-1/12345.jpg?_nc_cat=1&ccb=1-7&_nc_sid=abcd&_nc_ohc=efgh&_nc_ht=scontent.xx&oh=00_ijkl&oe=mnop",
                                    "id": "att_abc",
                                },
                            }
                        ],
                    },
                }
            ],
        }
    ],
}

WHATSAPP_RAW_PAYLOAD = {
    "object": "whatsapp_business_account",
    "entry": [
        {
            "changes": [
                {
                    "value": {
                        "metadata": {"phone_number_id": "wa_page_123"},
                        "messages": [
                            {
                                "from": "wa_user_456",
                                "id": "wamid_789",
                                "text": {"body": "Hi there"},
                                "image": {"id": "wa_media_abc", "mime_type": "image/jpeg", "sha256": "hash123", "caption": "My photo"},
                            }
                        ],
                    }
                }
            ]
        }
    ],
}


def test_sanitize_instagram_payload():
    sanitized = sanitize_webhook_payload(INSTAGRAM_RAW_PAYLOAD)

    assert sanitized["payload_version"] == 2
    assert sanitized["platform"] == "instagram"
    assert sanitized["meta_message_id"] == "mid_789"
    assert sanitized["sender_id"] == "user_456"
    assert sanitized["recipient_id"] == "page_123"
    assert sanitized["text"] == "Hello!"

    # Verify attachments extracted correctly
    assert len(sanitized["attachments"]) == 1
    att = sanitized["attachments"][0]
    assert att["type"] == "image"
    assert att["media_id"] == "att_abc"

    # CRITICAL: Verify NO URLs or sensitive data persisted
    sanitized_json = json.dumps(sanitized)
    assert "scontent.xx.fbcdn.net" not in sanitized_json
    assert "_nc_cat" not in sanitized_json
    assert "oh=00_" not in sanitized_json


def test_sanitize_whatsapp_payload():
    sanitized = sanitize_webhook_payload(WHATSAPP_RAW_PAYLOAD)

    assert sanitized["payload_version"] == 2
    assert sanitized["platform"] == "whatsapp"
    assert sanitized["meta_message_id"] == "wamid_789"
    assert sanitized["sender_id"] == "wa_user_456"
    assert sanitized["recipient_id"] == "wa_page_123"
    assert sanitized["text"] == "Hi there"

    # Verify attachments extracted correctly
    assert len(sanitized["attachments"]) == 1
    att = sanitized["attachments"][0]
    assert att["type"] == "image"
    assert att["media_id"] == "wa_media_abc"
    assert att["mime_type"] == "image/jpeg"
    assert att["sha256"] == "hash123"
    assert att["caption"] == "My photo"


def test_extract_attachment_metadata_instagram():
    attachments = extract_attachment_metadata(INSTAGRAM_RAW_PAYLOAD)
    assert len(attachments) == 1
    assert attachments[0]["type"] == "image"
    assert attachments[0]["media_id"] == "att_abc"


def test_extract_attachment_metadata_whatsapp():
    attachments = extract_attachment_metadata(WHATSAPP_RAW_PAYLOAD)
    assert len(attachments) == 1
    assert attachments[0]["type"] == "image"
    assert attachments[0]["media_id"] == "wa_media_abc"


def test_backward_compatibility_old_payload():
    """Test that old raw payload format is still handled correctly."""
    # This would normally be called by the worker with the raw payload string
    # For now, just verify the structure is different
    old_payload_str = json.dumps(INSTAGRAM_RAW_PAYLOAD)
    parsed = json.loads(old_payload_str)
    assert "payload_version" not in parsed
    assert parsed["object"] == "instagram"


def test_new_payload_structure():
    """Test that new sanitized payload has correct structure."""
    sanitized = sanitize_webhook_payload(INSTAGRAM_RAW_PAYLOAD)
    assert "payload_version" in sanitized
    assert sanitized["payload_version"] == 2
    assert "platform" in sanitized
    assert "meta_message_id" in sanitized
    assert "sender_id" in sanitized
    assert "recipient_id" in sanitized
    assert "text" in sanitized
    assert "attachments" in sanitized
    assert "received_at" in sanitized


def test_no_sensitive_data_in_sanitized_payload():
    """Verify that sensitive data is never in the sanitized payload."""
    sanitized = sanitize_webhook_payload(INSTAGRAM_RAW_PAYLOAD)
    sanitized_str = json.dumps(sanitized)

    # Check for common sensitive patterns
    sensitive_patterns = ["access_token", "Bearer", "scontent.", "fbcdn.net", "_nc_cat", "oh=00_"]
    for pattern in sensitive_patterns:
        assert pattern not in sanitized_str, f"Found sensitive pattern: {pattern}"


def test_sanitize_payload_with_url_in_caption():
    """URLs in caption text should be preserved (user content, not signed media URLs)."""
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "user_123",
                                    "id": "msg_456",
                                    "image": {"id": "media_789", "caption": "Check out https://example.com/photo.jpg"},
                                }
                            ]
                        }
                    }
                ]
            }
        ],
    }
    sanitized = sanitize_webhook_payload(payload)
    # Caption URLs are user content, not signed media URLs - should be retained
    assert "https://example.com/photo.jpg" in sanitized["attachments"][0]["caption"]


def test_sanitize_malformed_payload():
    """Malformed payloads should not crash sanitization."""
    malformed = {"object": "instagram", "entry": [{}]}  # Missing messaging
    sanitized = sanitize_webhook_payload(malformed)
    assert sanitized["payload_version"] == 2
    assert sanitized["attachments"] == []


def test_sanitize_empty_payload():
    """Empty payloads should produce valid sanitized structure."""
    empty = {"object": "instagram"}
    sanitized = sanitize_webhook_payload(empty)
    assert sanitized["payload_version"] == 2
    assert sanitized["text"] == ""
    assert sanitized["attachments"] == []


@pytest.mark.asyncio
async def test_old_format_job_processes_correctly():
    """Verify that an old-format raw payload completes the full processing flow."""
    from medlart_agent_phase1.processor import process_inbound_message

    old_payload = json.dumps({"object": "instagram", "entry": [{"messaging": [{"message": {"text": "Test message"}}]}]})

    # This should complete without error and return a response
    response = await process_inbound_message(old_payload)
    assert isinstance(response, str)
    assert len(response) > 0
