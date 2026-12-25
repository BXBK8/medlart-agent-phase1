import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from medlart_agent_phase1.models import BusinessAccount, ChannelAccount, ChannelType, Contact, Conversation, OutboundMessage
from medlart_agent_phase1.outbound import OutboundService, MockProvider, OutboundStatus


@pytest.mark.asyncio
async def test_outbound_service_mock_provider_sets_simulated_status(db: AsyncSession):
    # Setup minimal required entities
    biz = BusinessAccount(name="Test Biz")
    db.add(biz)
    await db.flush()

    channel = ChannelAccount(business_account_id=biz.id, channel_type=ChannelType.WHATSAPP, platform_account_id="test_waba")
    db.add(channel)
    await db.flush()

    contact = Contact(channel_account_id=channel.id, channel_id="test_contact_123")
    db.add(contact)
    await db.flush()

    conv = Conversation(contact_id=contact.id, channel_account_id=channel.id, status="active")
    db.add(conv)
    await db.flush()

    msg = OutboundMessage(
        conversation_id=conv.id,
        channel_account_id=channel.id,
        content="Hello, this is a test.",
        idempotency_key="test_idem_123",
        status=OutboundStatus.QUEUED.value,
    )
    db.add(msg)
    await db.commit()

    # Execute
    service = OutboundService(db=db, provider=MockProvider())
    result = await service.dispatch(msg.id)

    # Verify
    assert result is True
    await db.refresh(msg)
    assert msg.status == OutboundStatus.SIMULATED.value
    # CRITICAL ASSERTION: Ensure simulated is NEVER confused with provider accepted
    assert msg.status != OutboundStatus.PROVIDER_ACCEPTED.value
