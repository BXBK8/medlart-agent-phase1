"""Conversation context retrieval for the MedlArt AI Sales Agent.

Provides a bounded recent-message window plus a compact, application-controlled
structured summary of the conversation state. Prevents arbitrary history dumping
and ensures strict contact isolation.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.models import Conversation, Message

MAX_RECENT_MESSAGES = 5


@dataclass
class ConversationContext:
    recent_messages: list[dict[str, str]]
    consent_status: str
    conversation_status: str


async def get_conversation_context(db: AsyncSession, conversation_id: int) -> ConversationContext:
    # Fetch conversation state
    conv_result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    conv = conv_result.scalar_one_or_none()

    consent_status = conv.consent_status.value if conv and conv.consent_status else "pending"
    conversation_status = conv.status if conv else "active"

    # Fetch bounded recent messages
    msg_result = await db.execute(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.desc()).limit(MAX_RECENT_MESSAGES)
    )
    messages = msg_result.scalars().all()

    recent_messages = []
    for msg in reversed(messages):
        if msg.content:
            role = "user" if msg.direction == "inbound" else "assistant"
            recent_messages.append({"role": role, "content": msg.content})

    return ConversationContext(
        recent_messages=recent_messages,
        consent_status=consent_status,
        conversation_status=conversation_status,
    )
