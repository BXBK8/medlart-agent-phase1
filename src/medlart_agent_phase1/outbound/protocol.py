import enum
from typing import Any, Protocol


class OutboundStatus(enum.Enum):
    QUEUED = "queued"
    SENDING = "sending"
    PROVIDER_ACCEPTED = "provider_accepted"
    DELIVERED = "delivered"
    FAILED = "failed"
    UNKNOWN = "unknown"
    SIMULATED = "simulated"


class MessageProvider(Protocol):
    async def send_message(
        self,
        channel_type: str,
        channel_id: str,
        content: str,
        idempotency_key: str,
    ) -> dict[str, Any]: ...
