import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.context import MAX_RECENT_MESSAGES, get_conversation_context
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
async def test_get_conversation_context_limits_and_state():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conv = result.scalar_one()

        context = await get_conversation_context(db, conv.id)

        assert len(context.recent_messages) == MAX_RECENT_MESSAGES
        for item in context.recent_messages:
            assert "role" in item
            assert "content" in item
            assert item["role"] in ("user", "assistant")

        assert context.consent_status == "pending"
        assert context.conversation_status == "active"
