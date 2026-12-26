import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.models import ChannelAccount, Contact, Conversation, OutboundMessage
from medlart_agent_phase1.outbound.protocol import MessageProvider, OutboundStatus, ProviderError

logger = logging.getLogger(__name__)


class OutboundService:
    def __init__(self, db: AsyncSession, provider: MessageProvider):
        self.db = db
        self.provider = provider

    async def dispatch(self, message_id: int) -> bool:
        # Eagerly join all required tables to prevent async lazy-loading (MissingGreenlet) errors
        result = await self.db.execute(
            select(OutboundMessage, Conversation, Contact, ChannelAccount)
            .join(Conversation, OutboundMessage.conversation_id == Conversation.id)
            .join(Contact, Conversation.contact_id == Contact.id)
            .join(ChannelAccount, OutboundMessage.channel_account_id == ChannelAccount.id)
            .where(OutboundMessage.id == message_id)
        )
        row = result.first()

        if not row:
            logger.warning(f"OutboundMessage {message_id} or related entities not found")
            return False

        msg, _conv, contact, channel_account = row

        current_status = str(msg.status) if msg.status else OutboundStatus.QUEUED.value
        if current_status not in (OutboundStatus.QUEUED.value, OutboundStatus.FAILED.value):
            logger.info(f"Message {message_id} is not in a dispatchable state: {current_status}")
            return False

        # Idempotency guard: check if a message with this key was already successfully sent
        idempotency_check: Any = await self.db.execute(
            select(OutboundMessage.id).where(
                OutboundMessage.idempotency_key == msg.idempotency_key,
                OutboundMessage.status.in_(
                    [
                        OutboundStatus.PROVIDER_ACCEPTED.value,
                        OutboundStatus.DELIVERED.value,
                        OutboundStatus.SIMULATED.value,
                    ]
                ),
            )
        )
        if idempotency_check.scalar_one_or_none():
            logger.info(f"Message {message_id} already sent (idempotency key: {msg.idempotency_key})")
            msg.status = OutboundStatus.PROVIDER_ACCEPTED.value  # type: ignore[assignment]
            await self.db.commit()
            return True

        msg.status = OutboundStatus.SENDING.value  # type: ignore[assignment]
        await self.db.commit()

        try:
            response = await self.provider.send_message(
                channel_type=str(channel_account.channel_type.value),
                channel_id=str(contact.channel_id),
                content=str(msg.content),
                idempotency_key=str(msg.idempotency_key),
            )

            if response.get("is_simulated"):
                msg.status = OutboundStatus.SIMULATED.value  # type: ignore[assignment]
            elif response.get("status") == OutboundStatus.PROVIDER_ACCEPTED:
                msg.status = OutboundStatus.PROVIDER_ACCEPTED.value  # type: ignore[assignment]
            else:
                msg.status = OutboundStatus.FAILED.value  # type: ignore[assignment]

            await self.db.commit()
            return True

        except ProviderError as e:
            logger.error(f"Provider error for message {message_id}: {e} (retryable: {e.is_retryable})")
            if e.is_retryable:
                msg.status = OutboundStatus.QUEUED.value  # type: ignore[assignment]
            else:
                msg.status = OutboundStatus.FAILED.value  # type: ignore[assignment]
            await self.db.commit()
            return False
        except Exception as e:
            logger.error(f"Unexpected error dispatching message {message_id}: {e}")
            msg.status = OutboundStatus.FAILED.value  # type: ignore[assignment]
            await self.db.commit()
            return False
