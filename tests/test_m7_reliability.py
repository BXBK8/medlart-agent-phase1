import json
from datetime import datetime

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from medlart_agent_phase1.models import (
    Base,
    BusinessAccount,
    ChannelAccount,
    ChannelType,
    ConsentStatus,
    Contact,
    Conversation,
    Job,
    SystemState,
)

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
from sqlalchemy.pool import StaticPool

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, connect_args={"check_same_thread": False}, poolclass=StaticPool)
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
        conv = Conversation(contact_id=contact.id, channel_account_id=channel.id, consent_status=ConsentStatus.GRANTED)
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
async def test_job_exponential_backoff_and_dead_letter():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conv = result.scalar_one()

        # Create a job that will fail
        job = Job(
            conversation_id=conv.id,
            channel_account_id=conv.channel_account_id,
            job_type="process_inbound_message",
            status="pending",
            payload=json.dumps(
                {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {"messages": [{"text": {"body": "test"}}]}}]}]}
            ),
            retry_count=0,
        )
        db.add(job)
        await db.commit()
        job_id = job.id

    # Simulate worker failure by raising an exception in process_job
    # We'll do this by directly manipulating the job status to mimic the worker's exception handler

    # Simulate 3 failures
    for i in range(3):
        async with TestSessionLocal() as db:
            result = await db.execute(select(Job).where(Job.id == job_id))
            j = result.scalar_one()

            # Mimic worker exception handler logic
            import random
            from datetime import UTC, timedelta

            delay_seconds = (2**j.retry_count) + random.uniform(0, 1)
            next_retry = datetime.now(UTC) + timedelta(seconds=delay_seconds)

            if j.retry_count >= 3:
                j.status = "dead_letter"
            else:
                j.status = "pending"
                j.retry_count += 1
                j.next_retry_at = next_retry
            await db.commit()

    # Verify it is now dead_letter
    async with TestSessionLocal() as db:
        result = await db.execute(select(Job).where(Job.id == job_id))
        j = result.scalar_one()
        assert j.status == "dead_letter"
        assert j.retry_count == 3
