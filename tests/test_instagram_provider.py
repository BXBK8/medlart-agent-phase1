from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from medlart_agent_phase1.outbound.instagram_provider import InstagramProvider
from medlart_agent_phase1.outbound.protocol import ProviderError


@pytest.mark.asyncio
async def test_instagram_provider_success():
    provider = InstagramProvider(page_access_token="test_token")

    mock_response = MagicMock()
    mock_response.json.return_value = {"message_id": "mid_123"}
    mock_response.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response
    mock_client.__aenter__.return_value = mock_client

    with patch("httpx.AsyncClient", return_value=mock_client):
        result = await provider.send_message("instagram", "user_123", "Hello", "key_123")

    assert result["status"] == "provider_accepted"
    assert result["provider_message_id"] == "mid_123"
    assert result["is_simulated"] is False


@pytest.mark.asyncio
async def test_instagram_provider_retryable_error():
    provider = InstagramProvider(page_access_token="test_token")

    mock_response = MagicMock()
    mock_response.status_code = 429
    mock_response.text = "Rate limit"
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError("Rate limit", request=MagicMock(), response=mock_response)

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response
    mock_client.__aenter__.return_value = mock_client

    with patch("httpx.AsyncClient", return_value=mock_client), pytest.raises(ProviderError) as exc_info:
        await provider.send_message("instagram", "user_123", "Hello", "key_123")

    assert exc_info.value.is_retryable is True


@pytest.mark.asyncio
async def test_instagram_provider_non_retryable_error():
    provider = InstagramProvider(page_access_token="test_token")

    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.text = "Bad Request"
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError("Bad Request", request=MagicMock(), response=mock_response)

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response
    mock_client.__aenter__.return_value = mock_client

    with patch("httpx.AsyncClient", return_value=mock_client), pytest.raises(ProviderError) as exc_info:
        await provider.send_message("instagram", "user_123", "Hello", "key_123")

    assert exc_info.value.is_retryable is False


@pytest.mark.asyncio
async def test_instagram_provider_missing_token():
    provider = InstagramProvider(page_access_token="")
    with pytest.raises(ProviderError) as exc_info:
        await provider.send_message("instagram", "user_123", "Hello", "key_123")
    assert exc_info.value.is_retryable is False
