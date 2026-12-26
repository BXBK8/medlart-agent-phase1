import hashlib
import hmac
import json

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.config import Settings, get_settings
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.config import get_settings, Settings
from medlart_agent_phase1.main import app
from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.config import get_settings, Settings
from medlart_agent_phase1.models import Base, BusinessAccount, ChannelAccount, ChannelType, InboundEvent, Job, SystemState

TEST_DATABASE_URL = "sqlite+aiosqlite://"
from sqlalchemy.pool import StaticPool

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

TEST_SECRET = "test_secret_key"


def override_get_settings():
    return Settings(meta_app_secret=TEST_SECRET)


app.dependency_overrides[get_settings] = override_get_settings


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
        state = SystemState(id=1, runtime_mode="LIVE")
        session.add(state)
        session.commit()


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    from medlart_agent_phase1.main import app
    def override_get_db():
        return TestSessionLocal()
        app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: Settings(meta_app_secret="test_secret_key")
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
    app.dependency_overrides[get_settings] = lambda: Settings(meta_app_secret="test_secret_key")


def sign_payload(payload_dict: dict, secret: str) -> tuple[bytes, str]:
    """Serialize payload to JSON bytes and compute HMAC-SHA256 signature."""
    raw_body = json.dumps(payload_dict).encode("utf-8")
    signature = "sha256=" + hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return raw_body, signature


@pytest.mark.asyncio
async def test_webhook_valid_signature():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "metadata": {"phone_number_id": "mock_phone_id"},
                            "messages": [{"id": "test_msg_valid", "from": "1234567890", "text": {"body": "Bonjour"}}],
                        }
                    }
                ]
            }
        ],
    }
    raw_body, signature = sign_payload(payload, TEST_SECRET)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/webhook",
            content=raw_body,
            headers={"X-Hub-Signature-256": signature, "Content-Type": "application/json"},
        )
        assert response.status_code == 200

        async with TestSessionLocal() as db:
            event = (await db.execute(select(InboundEvent).where(InboundEvent.meta_message_id == "test_msg_valid"))).scalar_one_or_none()
            assert event is not None


@pytest.mark.asyncio
async def test_webhook_invalid_signature():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "metadata": {"phone_number_id": "mock_phone_id"},
                            "messages": [{"id": "test_msg_invalid", "from": "1234567890", "text": {"body": "Bonjour"}}],
                        }
                    }
                ]
            }
        ],
    }
    raw_body, _ = sign_payload(payload, TEST_SECRET)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/webhook",
            content=raw_body,
            headers={"X-Hub-Signature-256": "sha256=invalid_signature", "Content-Type": "application/json"},
        )
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_webhook_persistence_and_deduplication():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "metadata": {"phone_number_id": "mock_phone_id"},
                            "messages": [{"id": "test_msg_123", "from": "1234567890", "text": {"body": "Bonjour"}}],
                        }
                    }
                ]
            }
        ],
    }
    raw_body, signature = sign_payload(payload, TEST_SECRET)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response1 = await client.post(
            "/api/v1/webhook",
            content=raw_body,
            headers={"X-Hub-Signature-256": signature, "Content-Type": "application/json"},
        )
        assert response1.status_code == 200

        async with TestSessionLocal() as db:
            event = (await db.execute(select(InboundEvent).where(InboundEvent.meta_message_id == "test_msg_123"))).scalar_one_or_none()
            assert event is not None
            assert event.status == "received"

            job = (await db.execute(select(Job).where(Job.event_id == event.id))).scalar_one_or_none()
            assert job is not None
            assert job.status == "pending"

            jobs = (await db.execute(select(Job))).scalars().all()
            assert len(jobs) == 1

        response2 = await client.post(
            "/api/v1/webhook",
            content=raw_body,
            headers={"X-Hub-Signature-256": signature, "Content-Type": "application/json"},
        )
        assert response2.status_code == 200

        async with TestSessionLocal() as db:
            jobs_after = (await db.execute(select(Job))).scalars().all()
            assert len(jobs_after) == 1
