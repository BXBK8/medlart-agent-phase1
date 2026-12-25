import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.database import get_db
from medlart_agent_phase1.main import app
from medlart_agent_phase1.models import Base, BusinessAccount, ChannelAccount, ChannelType, InboundEvent, Job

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

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response1 = await client.post("/api/v1/webhook", json=payload)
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

        response2 = await client.post("/api/v1/webhook", json=payload)
        assert response2.status_code == 200

        async with TestSessionLocal() as db:
            jobs_after = (await db.execute(select(Job))).scalars().all()
            assert len(jobs_after) == 1
