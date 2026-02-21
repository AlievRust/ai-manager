from sqlalchemy import Column, String, DateTime, JSON, Text, Index, Boolean, Integer, func
#from sqlalchemy.sql import func
from sqlalchemy.orm import declarative_base
from sqlalchemy.ext.mutable import MutableDict

from sqlalchemy.dialects.postgresql import UUID
import uuid


Base = declarative_base()


class Settings(Base):
    """Application settings stored in database"""
    __tablename__ = "settings"
    
    key = Column(String(100), primary_key=True, index=True)
    value = Column(JSON, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class Session(Base):
    """User session for chat dialogue"""
    __tablename__ = "sessions"

    meta = Column(MutableDict.as_mutable(JSON), nullable=True, default=dict)
    
    id = Column(String(100), primary_key=True, index=True)
    state = Column(String(50), nullable=False, default="start")
    user_type = Column(String(50), nullable=True)  # loan/invest
    client_type = Column(String(50), nullable=True)  # phys/business
    consent_given = Column(JSON, nullable=True)  # {"pd": true, "liability": true}
    collected_data = Column(MutableDict.as_mutable(JSON), nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    
    __table_args__ = (
        Index('ix_sessions_expires_at', 'expires_at'),
    )

class Lead(Base):
    """Collected lead information"""
    __tablename__ = "leads"
    
    id = Column(String(100), primary_key=True, index=True)
    session_id = Column(String(100), nullable=False)
    lead_type = Column(String(50), nullable=False)  # loan_phys, loan_business, invest
    data = Column(JSON, nullable=False)  # All collected fields
    status = Column(String(50), default="new")
    telegram_sent = Column(DateTime(timezone=True), nullable=True)
    telegram_error = Column(Text, nullable=True)
    email_sent = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)

    meta = Column(MutableDict.as_mutable(JSON), nullable=True, default=dict)
    source = Column(String(100), nullable=True)
    utm = Column(JSON, nullable=True)
    phone_norm = Column(String(20), nullable=True)
    
    __table_args__ = (
        Index('ix_leads_expires_at', 'expires_at'),
        Index('ix_leads_session_id', 'session_id'),
        Index('ix_leads_dedup', 'phone_norm', 'lead_type', 'created_at'),
    )
class KBItem(Base):
    __tablename__ = "kb_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

class ChatMessage(Base):
    """Chat log messages for admin analytics (drop-off, UX issues, etc.)"""
    __tablename__ = "chat_messages"

    id = Column(String(100), primary_key=True, index=True)
    session_id = Column(String(100), nullable=False, index=True)

    role = Column(String(20), nullable=False)  # user/assistant/system
    text = Column(Text, nullable=False)

    # optional diagnostics
    state = Column(String(50), nullable=True)
    event_type = Column(String(50), nullable=True)  # e.g. "state_change", "validation_error"

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("ix_chat_messages_session_id_created_at", "session_id", "created_at"),
    )
