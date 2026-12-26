import os

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.business.control import get_runtime_mode, is_processing_allowed, set_runtime_mode
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.main import app
from medlart_agent_phase1.models import (
    Base,
    BusinessAccount,
    ChannelAccount,
    ChannelType,
    Contact,
    Conversation,
    SystemState,
)

ADMIN_TOKEN = "test_admin_token"
os.environ["ADMIN_TOKEN"] = ADMIN_TOKEN

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


def seed_test_data(sync_conn):
    from sqlalchemy.orm import Session

    with Session(sync_conn) as session:
        biz = BusinessAccount(name="Test MedlArt")
        session.add(biz)
        session.flush()
        channel = ChannelAccount(
            business_account_id=biz.id,
            channel_type=ChannelType.WHATSAPP,
            platform_account_id="mock_phone_id",
        )
        session.add(channel)
        session.flush()
        contact = Contact(channel_account_id=channel.id, channel_id="1234567890")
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


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.mark.asyncio
async def test_mode_get_set():
    async with TestSessionLocal() as db:
        mode = await get_runtime_mode(db)
        assert mode == "LIVE"
        new_mode = await set_runtime_mode(db, "OFF")
        assert new_mode == "OFF"
        await db.commit()


@pytest.mark.asyncio
async def test_is_processing_allowed_off_mode():
    async with TestSessionLocal() as db:
        assert await is_processing_allowed(db, "OFF", "active") is False


@pytest.mark.asyncio
async def test_is_processing_allowed_paused_conversation():
    async with TestSessionLocal() as db:
        assert await is_processing_allowed(db, "LIVE", "paused") is False
        assert await is_processing_allowed(db, "LIVE", "handoff") is False


@pytest.mark.asyncio
async def test_is_processing_allowed_live_active():
    async with TestSessionLocal() as db:
        assert await is_processing_allowed(db, "LIVE", "active") is True


@pytest.mark.asyncio
async def test_admin_invalid_token():
    import httpx

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/internal/health", headers={"X-Internal-Api-Key": "wrong_token"})
        assert response.status_code == 403
