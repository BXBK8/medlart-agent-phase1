from medlart_agent_phase1.models import Base, Contact


def test_models_exist():
    assert "contacts" in Base.metadata.tables
    assert "conversations" in Base.metadata.tables
    assert "messages" in Base.metadata.tables
    assert "consent_records" in Base.metadata.tables


def test_contact_creation():
    # channel_account_id is required, using 1 for unit test
    contact = Contact(channel_account_id=1, channel_id="test_123")
    assert contact.channel_account_id == 1
    assert contact.channel_id == "test_123"
