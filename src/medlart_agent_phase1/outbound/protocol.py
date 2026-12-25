import enum
from typing import Protocol, Any


class OutboundStatus(enum.Enum):
    """Strict state machine for outbound messages.

    CRITICAL: SIMULATED must NEVER be treated as PROVIDER_ACCEPTED or DELIVERED
    by any downstream business logic, logging, or analytics.
    """

    QUEUED = "queued"
    SENDING = "sending"
    PROVIDER_ACCEPTED = "provider_accepted"
    DELIVERED = "delivered"
    FAILED = "failed"
    UNKNOWN = "unknown"
    SIMULATED = "simulated"


class MessageProvider(Protocol):
    """Protocol for channel-specific message providers."""

    async def send_message(
        self,
        channel_type: str,
        channel_id: str,
        content: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """
        Send a message and return a dict with:
        - 'status': OutboundStatus
        - 'provider_message_id': str | None
        - 'error_code': str | None
        - 'is_simulated': bool
        """
        ...
