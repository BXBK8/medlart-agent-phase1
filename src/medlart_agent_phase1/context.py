"""Conversation context retrieval for the MedlArt AI Sales Agent.

Ensures minimal, relevant, and chronologically correct context is provided
to the AI model, preventing arbitrary history dumping and cross-patient leakage.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from medlart_agent_phase1.models import Message

MAX_CONTEXT_MESSAGES = 10


async def get_conversation_history(db: AsyncSession, conversation_id: int) -> list[dict[str, str]]:
    result = await db.execute(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.desc()).limit(MAX_CONTEXT_MESSAGES)
    )
    messages = result.scalars().all()

    history = []
    for msg in reversed(messages):
        if msg.content:
            role = "user" if msg.direction == "inbound" else "assistant"
            history.append({"role": role, "content": msg.content})

    return history
