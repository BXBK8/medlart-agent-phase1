from unittest.mock import AsyncMock, patch

import pytest

from medlart_agent_phase1.transcription import transcribe_audio


@pytest.mark.asyncio
async def test_transcribe_audio_success():
    mock_transcript = "Bonjour, je voudrais des informations sur la rhinoplastie."
    with patch("medlart_agent_phase1.transcription.AsyncOpenAI") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.audio.transcriptions.create = AsyncMock(return_value=mock_transcript)

        result = await transcribe_audio(b"fake_audio_bytes", language="fr")
        assert result == mock_transcript
        mock_instance.audio.transcriptions.create.assert_called_once()


@pytest.mark.asyncio
async def test_transcribe_audio_failure():
    with patch("medlart_agent_phase1.transcription.AsyncOpenAI") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.audio.transcriptions.create = AsyncMock(side_effect=Exception("API Error"))

        with pytest.raises(Exception, match="API Error"):
            await transcribe_audio(b"fake_audio_bytes")
