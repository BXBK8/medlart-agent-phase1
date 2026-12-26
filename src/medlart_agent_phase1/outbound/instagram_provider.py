import httpx

from medlart_agent_phase1.outbound.protocol import MessageProvider, ProviderError


class InstagramProvider(MessageProvider):
    def __init__(self, page_access_token: str):
        self.page_access_token = page_access_token
        self.base_url = "https://graph.facebook.com/v18.0"

    async def send_message(
        self,
        channel_type: str,
        channel_id: str,
        content: str,
        idempotency_key: str,
    ) -> dict:
        if not self.page_access_token:
            raise ProviderError("Missing page access token", is_retryable=False)

        url = f"{self.base_url}/{channel_id}/messages"
        headers = {
            "Authorization": f"Bearer {self.page_access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "instagram",
            "recipient": {"id": channel_id},
            "message": {"text": content},
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                return {
                    "status": "provider_accepted",
                    "provider_message_id": data.get("message_id"),
                    "is_simulated": False,
                }
        except httpx.HTTPStatusError as e:
            is_retryable = e.response.status_code in (429, 500, 502, 503, 504)
            raise ProviderError(f"HTTP {e.response.status_code}: {e.response.text}", is_retryable=is_retryable)
        except httpx.RequestError as e:
            raise ProviderError(f"Request failed: {e}", is_retryable=True)
