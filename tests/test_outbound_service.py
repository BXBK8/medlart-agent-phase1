import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.models import (
    Base,
    BusinessAccount,
    ChannelAccount,
    ChannelType,
    Contact,
    Conversation,
    OutboundMessage,
    SystemState,
)
from medlart_agent_phase1.outbound import MockProvider, OutboundService, OutboundStatus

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
        state = SystemState(id=1, runtime_mode="LIVE")
        session.add(state)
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
async def test_outbound_service_mock_provider_sets_simulated_status():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conv = result.scalar_one()

        msg = OutboundMessage(
            conversation_id=conv.id,
            channel_account_id=conv.channel_account_id,
            content="Hello, this is a test.",
            idempotency_key="test_idem_123",
            status=OutboundStatus.QUEUED.value,
        )
        db.add(msg)
        await db.commit()
        await db.refresh(msg)

        service = OutboundService(db=db, provider=MockProvider())
        result_dispatch = await service.dispatch(msg.id)

        assert result_dispatch is True
        await db.refresh(msg)
        assert msg.status == OutboundStatus.SIMULATED.value
        assert msg.status != OutboundStatus.PROVIDER_ACCEPTED.value
