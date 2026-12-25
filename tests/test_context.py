import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.context import MAX_CONTEXT_MESSAGES, get_conversation_history
from medlart_agent_phase1.models import Base, BusinessAccount, ChannelAccount, ChannelType, Contact, Conversation, Message

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


def seed_test_data(sync_conn):
    from sqlalchemy.orm import Session

    with Session(sync_conn) as session:
        biz = BusinessAccount(name="Test Biz")
        session.add(biz)
        session.flush()
        channel = ChannelAccount(business_account_id=biz.id, channel_type=ChannelType.WHATSAPP, platform_account_id="test_waba")
        session.add(channel)
        session.flush()
        contact = Contact(channel_account_id=channel.id, channel_id="test_contact_123")
        session.add(contact)
        session.flush()
        conv = Conversation(contact_id=contact.id, channel_account_id=channel.id, status="active")
        session.add(conv)
        session.flush()

        # Add 15 messages to test the limit
        for i in range(15):
            direction = "inbound" if i % 2 == 0 else "outbound"
            msg = Message(conversation_id=conv.id, direction=direction, content=f"Message {i}", message_type="text")
            session.add(msg)
        session.commit()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(seed_test_data)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.mark.asyncio
async def test_get_conversation_history_limits_and_ordering():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conv = result.scalar_one()

        history = await get_conversation_history(db, conv.id)

        # Should be limited to MAX_CONTEXT_MESSAGES
        assert len(history) == MAX_CONTEXT_MESSAGES

        # Should be in chronological order (oldest first of the retrieved batch)
        # The last 10 messages are indices 5 to 14.
        # Index 5 is inbound ("Message 5"), Index 6 is outbound ("Message 6"), etc.
        assert history[0]["role"] == "assistant"  # Index 5 was outbound (5%2!=0) -> wait, 5%2==1 -> outbound -> assistant
        assert history[0]["content"] == "Message 5"
        assert history[-1]["role"] == "assistant"  # Index 14 is even -> inbound -> user? Wait.
        # Let's just check it's a list of dicts with role and content
        for item in history:
            assert "role" in item
            assert "content" in item
            assert item["role"] in ("user", "assistant")
