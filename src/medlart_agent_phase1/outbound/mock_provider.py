import uuid
from medlart_agent_phase1.outbound.protocol import MessageProvider, OutboundStatus


class MockProvider(MessageProvider):
    """Simulated provider for testing and staging.
    NEVER use in production. Explicitly flags is_simulated=True.
    """

    async def send_message(
        self,
        channel_type: str,
        channel_id: str,
        content: str,
        idempotency_key: str,
    ) -> dict:
        return {
            "status": OutboundStatus.SIMULATED,
            "provider_message_id": f"mock_{uuid.uuid4().hex}",
            "error_code": None,
            "is_simulated": True,
        }
