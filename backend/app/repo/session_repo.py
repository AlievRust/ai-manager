from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models import Session
from datetime import datetime, timedelta,timezone
from typing import Optional, Dict, Any
import uuid

class SessionRepository:
    """Repository for managing user sessions"""
    
    def __init__(self, session: AsyncSession, ttl_hours: int = 24):
        self.session = session
        self.ttl_hours = ttl_hours
    
    async def create(self) -> Session:
        """Create a new session with TTL"""
        session_id = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(hours=self.ttl_hours)
        
        db_session = Session(
            id=session_id,
            state="start",
            expires_at=expires_at
        )
        self.session.add(db_session)
        await self.session.flush()
        return db_session
    
    async def get(self, session_id: str) -> Optional[Session]:
        """Get session by ID"""
        result = await self.session.execute(
            select(Session).where(Session.id == session_id)
        )
        return result.scalar_one_or_none()
    
    async def get_valid(self, session_id: str) -> Optional[Session]:
        """Get session only if it's not expired"""
        session_obj = await self.get(session_id)
        if not session_obj:
            return None
        
        now = datetime.now(timezone.utc)

        # expires_at из БД может прийти и naive в некоторых конфигурациях — подстрахуемся:
        expires_at = session_obj.expires_at
        if expires_at is not None and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at and expires_at > now:
            return session_obj

        return None
    
    async def update_state(self, session_id: str, state: str) -> Optional[Session]:
        """Update session state"""
        session_obj = await self.get_valid(session_id)
        if session_obj:
            session_obj.state = state
            await self.session.flush()
        return session_obj
    
    async def update_consent(self, session_id: str, consent: Dict[str, bool]) -> Optional[Session]:
        """Update session consent data"""
        session_obj = await self.get_valid(session_id)
        if session_obj:
            session_obj.consent_given = consent
            await self.session.flush()
        return session_obj
    
    async def set_user_type(self, session_id: str, user_type: str) -> Optional[Session]:
        """Set user type (loan/invest)"""
        session_obj = await self.get_valid(session_id)
        if session_obj:
            session_obj.user_type = user_type
            await self.session.flush()
        return session_obj
    
    async def set_client_type(self, session_id: str, client_type: str) -> Optional[Session]:
        """Set client type (phys/business)"""
        session_obj = await self.get_valid(session_id)
        if session_obj:
            session_obj.client_type = client_type
            await self.session.flush()
        return session_obj
    
    async def add_collected_data(self, session_id: str, data: Dict[str, Any]) -> Optional[Session]:
        """Add or update collected form data"""
        session_obj = await self.get_valid(session_id)
        if session_obj:
            if session_obj.collected_data is None:
                session_obj.collected_data = {}
            session_obj.collected_data.update(data)
            await self.session.flush()
        return session_obj
    
    async def cleanup_expired(self) -> int:
        """Delete expired sessions, returns count of deleted records"""
        result = await self.session.execute(
            delete(Session).where(Session.expires_at <= datetime.now(timezone.utc))
        )
        await self.session.flush()
        return result.rowcount