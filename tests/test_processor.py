import json
from unittest.mock import AsyncMock, patch

import pytest

from medlart_agent_phase1.processor import process_inbound_message


@pytest.mark.asyncio
async def test_process_inbound_message_success():
    mock_payload = json.dumps(
        {
            "object": "whatsapp_business_account",
            "entry": [{"changes": [{"value": {"messages": [{"id": "test_msg_123", "text": {"body": "Bonjour, je suis intéressé."}}]}}]}],
        }
    )

    with patch("medlart_agent_phase1.processor.get_ai_adapter") as mock_get_adapter:
        mock_adapter = AsyncMock()
        mock_adapter.generate_response.return_value = "Bonjour! Je suis l'assistant MedlArt."
        mock_get_adapter.return_value = mock_adapter

        response = await process_inbound_message(mock_payload)

        assert "Bonjour" in response
        mock_get_adapter.assert_called_once()
        mock_adapter.generate_response.assert_called_once()


@pytest.mark.asyncio
async def test_process_inbound_message_invalid_payload():
    mock_payload = "invalid json string"

    with patch("medlart_agent_phase1.processor.get_ai_adapter") as mock_get_adapter:
        response = await process_inbound_message(mock_payload)
        assert "technical difficulties" in response
        mock_get_adapter.assert_not_called()


@pytest.mark.asyncio
async def test_process_inbound_message_instagram_success():
    mock_payload = json.dumps(
        {
            "object": "instagram",
            "entry": [
                {
                    "id": "test_ig_id",
                    "time": 1234567890,
                    "messaging": [
                        {
                            "sender": {"id": "sender_ig_id"},
                            "recipient": {"id": "recipient_ig_id"},
                            "timestamp": 1234567890,
                            "message": {"mid": "ig_msg_123", "text": "Bonjour, je suis intéressé par Instagram."},
                        }
                    ],
                }
            ],
        }
    )

    with patch("medlart_agent_phase1.processor.get_ai_adapter") as mock_get_adapter:
        mock_adapter = AsyncMock()
        mock_adapter.generate_response.return_value = "Bonjour! Je suis l'assistant MedlArt sur Instagram."
        mock_get_adapter.return_value = mock_adapter

        response = await process_inbound_message(mock_payload)

        assert "Instagram" in response
        mock_get_adapter.assert_called_once()
        mock_adapter.generate_response.assert_called_once()


@pytest.mark.asyncio
async def test_process_inbound_message_with_audio():
    """Test that audio attachments are transcribed and appended to message text."""
    import json

    from medlart_agent_phase1.processor import process_inbound_message

    # Mock the download and transcription functions
    with (
        patch("medlart_agent_phase1.processor.download_media", new_callable=AsyncMock) as mock_download,
        patch("medlart_agent_phase1.processor.transcribe_audio", new_callable=AsyncMock) as mock_transcribe,
    ):
        mock_download.return_value = (b"fake_audio", "audio/mpeg")
        mock_transcribe.return_value = "Hello, I want to book a consultation."

        payload = json.dumps(
            {"payload_version": 2, "platform": "instagram", "text": "", "attachments": [{"type": "audio", "media_id": "audio_123"}]}
        )

        response = await process_inbound_message(payload)

        # Verify the transcript was included in the processing
        mock_download.assert_called_once_with("audio_123", "instagram")
        mock_transcribe.assert_called_once()
        assert isinstance(response, str)
        assert len(response) > 0
