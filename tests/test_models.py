from medlart_agent_phase1.models import Base, Contact, Conversation, Message, ConsentRecord

def test_models_exist():
    assert "contacts" in Base.metadata.tables
    assert "conversations" in Base.metadata.tables
    assert "messages" in Base.metadata.tables
    assert "consent_records" in Base.metadata.tables

def test_contact_creation():
    contact = Contact(channel="whatsapp", channel_id="test_123")
    assert contact.channel == "whatsapp"
    assert contact.channel_id == "test_123"
