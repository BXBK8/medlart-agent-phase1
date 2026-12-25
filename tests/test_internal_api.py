import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.config import Settings
from medlart_agent_phase1.models import Base, BusinessAccount, ChannelAccount, ChannelType, Contact, Conversation, SystemState

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
from sqlalchemy.pool import StaticPool

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

VALID_INTERNAL_KEY = "super_secret_internal_key_123"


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
async def test_internal_health_endpoint():
    import httpx

    from medlart_agent_phase1.main import app

    # Override settings for test
    from medlart_agent_phase1.config import get_settings`n    app.dependency_overrides[get_settings] = lambda: Settings(internal_api_key=VALID_INTERNAL_KEY, admin_token="test_admin")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Test without key
        response = await client.get("/api/v1/internal/health")
        assert response.status_code == 403

        # Test with valid key
        response = await client.get("/api/v1/internal/health", headers={"X-Internal-Api-Key": VALID_INTERNAL_KEY})
        assert response.status_code == 200
        data = response.json()
        assert data["runtime_mode"] == "LIVE"
        assert data["pending_jobs"] == 0


@pytest.mark.asyncio
async def test_internal_takeover_and_release():
    import httpx

    from medlart_agent_phase1.database import get_db
    from medlart_agent_phase1.main import app

    app.dependency_overrides[get_db] = override_get_db
    from medlart_agent_phase1.config import get_settings`n    app.dependency_overrides[get_settings] = lambda: Settings(internal_api_key=VALID_INTERNAL_KEY, admin_token="test_admin")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"X-Internal-Api-Key": VALID_INTERNAL_KEY}

        # Takeover
        response = await client.post("/api/v1/internal/conversations/1/takeover?human_user_id=agent_smith", headers=headers)
        assert response.status_code == 200
        assert response.json()["status"] == "success"

        # Verify status changed
        async with TestSessionLocal() as db:
            result = await db.execute(select(Conversation).where(Conversation.id == 1))
            conv = result.scalar_one()
            assert conv.status == "paused"

        # Release
        response = await client.post("/api/v1/internal/conversations/1/release", headers=headers)
        assert response.status_code == 200

        # Verify status changed back
        async with TestSessionLocal() as db:
            result = await db.execute(select(Conversation).where(Conversation.id == 1))
            conv = result.scalar_one()
            assert conv.status == "active"


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session
