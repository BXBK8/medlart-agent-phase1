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


class ProviderError(Exception):
    def __init__(self, message: str, is_retryable: bool = False):
        super().__init__(message)
        self.is_retryable = is_retryable


class MessageProvider(Protocol):
    async def send_message(
        self,
        channel_type: str,
        channel_id: str,
        content: str,
        idempotency_key: str,
    ) -> dict[str, Any]: ...
