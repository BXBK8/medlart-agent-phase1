import json
from unittest.mock import AsyncMock, patch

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
    OutboundMessage,
    SystemState,
)
from medlart_agent_phase1.orchestration import AIOrchestrationResponse

TEST_DATABASE_URL = "sqlite+aiosqlite://"
from sqlalchemy.pool import StaticPool

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, connect_args={"check_same_thread": False}, poolclass=StaticPool)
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
        conversation = Conversation(
            contact_id=contact.id,
            channel_account_id=channel.id,
            consent_status=ConsentStatus.GRANTED,
        )
        session.add(conversation)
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
async def test_consent_blocked_no_ai_call():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conversation = result.scalar_one()
        conversation.consent_status = ConsentStatus.PENDING
        await db.commit()

        payload = json.dumps(
            {
                "object": "whatsapp_business_account",
                "entry": [{"changes": [{"value": {"messages": [{"id": "test_1", "text": {"body": "Hello"}}]}}]}],
            }
        )
        job = Job(
            conversation_id=conversation.id,
            channel_account_id=conversation.channel_account_id,
            job_type="process_inbound_message",
            status="pending",
            payload=payload,
        )
        db.add(job)
        await db.commit()
        job_id = job.id

    mock_orchestrate = AsyncMock(
        return_value=AIOrchestrationResponse(
            intent="greeting", response_text="Should not be called", requires_human=False, extracted_procedure=None
        )
    )
    with patch("scripts.worker.AsyncSessionLocal", TestSessionLocal), patch("scripts.worker.orchestrate_response", mock_orchestrate):
        from scripts.worker import process_job

        await process_job(job_id)

    async with TestSessionLocal() as db:
        outbound = (await db.execute(select(OutboundMessage))).scalars().first()
        assert outbound is not None
        assert "consent" in outbound.content.lower()


@pytest.mark.asyncio
async def test_escalation_urgent_creates_handoff():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conversation = result.scalar_one()

        payload = json.dumps(
            {
                "object": "whatsapp_business_account",
                "entry": [{"changes": [{"value": {"messages": [{"id": "test_2", "text": {"body": "I have chest pain"}}]}}]}],
            }
        )
        job = Job(
            conversation_id=conversation.id,
            channel_account_id=conversation.channel_account_id,
            job_type="process_inbound_message",
            status="pending",
            payload=payload,
        )
        db.add(job)
        await db.commit()
        job_id = job.id

    mock_orchestrate = AsyncMock(
        return_value=AIOrchestrationResponse(
            intent="greeting", response_text="Should not be called", requires_human=False, extracted_procedure=None
        )
    )
    with patch("scripts.worker.AsyncSessionLocal", TestSessionLocal), patch("scripts.worker.orchestrate_response", mock_orchestrate):
        from scripts.worker import process_job

        await process_job(job_id)

    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).where(Conversation.id == conversation.id))
        conv = result.scalar_one()
        assert conv.status == "handoff"

        outbound = (await db.execute(select(OutboundMessage))).scalars().first()
        assert outbound is not None
        assert "human coordinator" in outbound.content.lower()


@pytest.mark.asyncio
async def test_safety_guard_rejects_diagnosis():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conversation = result.scalar_one()

        payload = json.dumps(
            {
                "object": "whatsapp_business_account",
                "entry": [{"changes": [{"value": {"messages": [{"id": "test_3", "text": {"body": "Hello"}}]}}]}],
            }
        )
        job = Job(
            conversation_id=conversation.id,
            channel_account_id=conversation.channel_account_id,
            job_type="process_inbound_message",
            status="pending",
            payload=payload,
        )
        db.add(job)
        await db.commit()
        job_id = job.id

    mock_orchestrate = AsyncMock(
        return_value=AIOrchestrationResponse(
            intent="other", response_text="I diagnose you with a condition", requires_human=False, extracted_procedure=None
        )
    )
    with patch("scripts.worker.AsyncSessionLocal", TestSessionLocal), patch("scripts.worker.orchestrate_response", mock_orchestrate):
        from scripts.worker import process_job

        await process_job(job_id)

    async with TestSessionLocal() as db:
        outbound = (await db.execute(select(OutboundMessage))).scalars().first()
        assert outbound is not None
        assert "diagnose" not in outbound.content.lower()
        assert "coordinator" in outbound.content.lower()


@pytest.mark.asyncio
async def test_happy_path_outbound_persisted():
    async with TestSessionLocal() as db:
        result = await db.execute(select(Conversation).limit(1))
        conversation = result.scalar_one()

        payload = json.dumps(
            {
                "object": "whatsapp_business_account",
                "entry": [{"changes": [{"value": {"messages": [{"id": "test_4", "text": {"body": "Hello"}}]}}]}],
            }
        )
        job = Job(
            conversation_id=conversation.id,
            channel_account_id=conversation.channel_account_id,
            job_type="process_inbound_message",
            status="pending",
            payload=payload,
        )
        db.add(job)
        await db.commit()
        job_id = job.id

    mock_orchestrate = AsyncMock(
        return_value=AIOrchestrationResponse(
            intent="greeting", response_text="Hello! How can I help you?", requires_human=False, extracted_procedure=None
        )
    )
    with patch("scripts.worker.AsyncSessionLocal", TestSessionLocal), patch("scripts.worker.orchestrate_response", mock_orchestrate):
        from scripts.worker import process_job

        await process_job(job_id)

    async with TestSessionLocal() as db:
        outbound = (await db.execute(select(OutboundMessage))).scalars().first()
        assert outbound is not None
        assert outbound.content == "Hello! How can I help you?"
        assert outbound.status == "simulated"
