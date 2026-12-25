import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.models import OutboundMessage, Conversation, Contact
from medlart_agent_phase1.outbound.protocol import MessageProvider, OutboundStatus

logger = logging.getLogger(__name__)


class OutboundService:
    def __init__(self, db: AsyncSession, provider: MessageProvider):
        self.db = db
        self.provider = provider

    async def dispatch(self, message_id: int) -> bool:
        # Fetch message, conversation, and contact in a single query
        result = await self.db.execute(
            select(OutboundMessage, Conversation, Contact)
            .join(Conversation, OutboundMessage.conversation_id == Conversation.id)
            .join(Contact, Conversation.contact_id == Contact.id)
            .where(OutboundMessage.id == message_id)
        )
        row = result.first()

        if not row:
            logger.warning(f"OutboundMessage {message_id} or related entities not found")
            return False

        msg, conv, contact = row

        if msg.status not in (OutboundStatus.QUEUED.value, OutboundStatus.FAILED.value):
            logger.info(f"Message {message_id} is not in a dispatchable state: {msg.status}")
            return False

        # Atomic transition to SENDING
        msg.status = OutboundStatus.SENDING.value
        await self.db.commit()

        try:
            response = await self.provider.send_message(
                channel_type=conv.channel_account.channel_type.value,
                channel_id=contact.channel_id,
                content=msg.content,
                idempotency_key=msg.idempotency_key,
            )

            if response.get("is_simulated"):
                msg.status = OutboundStatus.SIMULATED.value
            elif response["status"] == OutboundStatus.PROVIDER_ACCEPTED:
                msg.status = OutboundStatus.PROVIDER_ACCEPTED.value
            else:
                msg.status = OutboundStatus.FAILED.value

            await self.db.commit()
            return True

        except Exception as e:
            logger.error(f"Failed to dispatch message {message_id}: {e}")
            msg.status = OutboundStatus.FAILED.value
            await self.db.commit()
            return False
