import enum
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class ChannelType(enum.Enum):
    WHATSAPP = "whatsapp"
    INSTAGRAM = "instagram"


class ConsentStatus(enum.Enum):
    PENDING = "pending"
    GRANTED = "granted"
    DENIED = "denied"
    WITHDRAWN = "withdrawn"


class BusinessAccount(Base):
    __tablename__ = "business_accounts"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    channel_accounts = relationship("ChannelAccount", back_populates="business_account")


class ChannelAccount(Base):
    __tablename__ = "channel_accounts"
    id = Column(Integer, primary_key=True, index=True)
    business_account_id = Column(Integer, ForeignKey("business_accounts.id"), nullable=False)
    channel_type = Column(Enum(ChannelType), nullable=False)
    platform_account_id = Column(String(255), unique=True, nullable=False, index=True)
    phone_number = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    business_account = relationship("BusinessAccount", back_populates="channel_accounts")
    contacts = relationship("Contact", back_populates="channel_account")
    conversations = relationship("Conversation", back_populates="channel_account")
    inbound_events = relationship("InboundEvent", back_populates="channel_account")
    jobs = relationship("Job", back_populates="channel_account")
    outbound_messages = relationship("OutboundMessage", back_populates="channel_account")


class Contact(Base):
    __tablename__ = "contacts"
    id = Column(Integer, primary_key=True, index=True)
    channel_account_id = Column(Integer, ForeignKey("channel_accounts.id"), nullable=False, index=True)
    channel_id = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    channel_account = relationship("ChannelAccount", back_populates="contacts")
    conversations = relationship("Conversation", back_populates="contact")

    __table_args__ = (
        UniqueConstraint("channel_account_id", "channel_id", name="uq_contact_channel_account"),
        {"sqlite_autoincrement": True},
    )


class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    contact_id = Column(Integer, ForeignKey("contacts.id"), nullable=False, index=True)
    channel_account_id = Column(Integer, ForeignKey("channel_accounts.id"), nullable=False, index=True)
    status = Column(String(50), default="active", index=True)
    consent_status = Column(Enum(ConsentStatus), default=ConsentStatus.PENDING)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    contact = relationship("Contact", back_populates="conversations")
    channel_account = relationship("ChannelAccount", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation")
    consent_records = relationship("ConsentRecord", back_populates="conversation")
    jobs = relationship("Job", back_populates="conversation")
    outbound_messages = relationship("OutboundMessage", back_populates="conversation")
    handoffs = relationship("Handoff", back_populates="conversation")
    takeover_events = relationship("TakeoverEvent", back_populates="conversation")


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    direction = Column(String(10), nullable=False)
    content = Column(Text, nullable=True)
    message_type = Column(String(50), default="text")
    meta_message_id = Column(String(255), unique=True, nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="messages")


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    action = Column(String(50), nullable=False)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="consent_records")


class OutboundMessage(Base):
    __tablename__ = "outbound_messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    channel_account_id = Column(Integer, ForeignKey("channel_accounts.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    message_type = Column(String(50), default="text")
    status = Column(String(50), default="queued")
    idempotency_key = Column(String(255), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="outbound_messages")
    channel_account = relationship("ChannelAccount", back_populates="outbound_messages")


class SystemState(Base):
    __tablename__ = "system_state"
    id = Column(Integer, primary_key=True)
    runtime_mode = Column(String(50), nullable=False, default="OFF")
    updated_at = Column(DateTime, default=datetime.utcnow)
    updated_by = Column(String(100), nullable=True)


class Handoff(Base):
    __tablename__ = "handoffs"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    reason = Column(String(100), nullable=False)
    triggered_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(String(100), nullable=True)
    conversation = relationship("Conversation", back_populates="handoffs")


class TakeoverEvent(Base):
    __tablename__ = "takeover_events"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    human_user_id = Column(String(100), nullable=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    source = Column(String(50), nullable=True)
    conversation = relationship("Conversation", back_populates="takeover_events")


class InboundEvent(Base):
    __tablename__ = "inbound_events"
    id = Column(Integer, primary_key=True, index=True)
    channel_account_id = Column(Integer, ForeignKey("channel_accounts.id"), nullable=False, index=True)
    meta_message_id = Column(String(255), unique=True, nullable=False, index=True)
    payload = Column(Text, nullable=False)
    status = Column(String(50), default="received")
    created_at = Column(DateTime, default=datetime.utcnow)
    channel_account = relationship("ChannelAccount", back_populates="inbound_events")


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    channel_account_id = Column(Integer, ForeignKey("channel_accounts.id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("inbound_events.id"), nullable=True)
    job_type = Column(String(50), nullable=False)
    status = Column(String(50), default="pending", index=True)
    payload = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    next_retry_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="jobs")
    channel_account = relationship("ChannelAccount", back_populates="jobs")
