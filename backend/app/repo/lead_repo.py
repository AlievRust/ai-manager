from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from app.models import Lead
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
import uuid

class LeadRepository:
    """Repository for managing leads"""
    
    def __init__(self, session: AsyncSession, ttl_hours: int = 24):
        self.session = session
        self.ttl_hours = ttl_hours
    
    async def create(
                self,
                session_id: str,
                lead_type: str,
                data: dict,
                meta: dict | None = None,
                source: str | None = None,
                utm: dict | None = None,
                phone_norm: str | None = None,
            ):
        """Create a new lead"""
#        lead_id = str(uuid.uuid4())
        expires_at = datetime.now(timezone.utc) + timedelta(hours=self.ttl_hours)
        
        lead = Lead(
            id=str(uuid.uuid4()),
            session_id=session_id,
            lead_type=lead_type,
            data=data,
            meta=meta,
            source=source,
            utm=utm,
            phone_norm=phone_norm,
            expires_at=expires_at,
        )
        self.session.add(lead)
        await self.session.flush()
        return lead
    
    async def get(self, lead_id: str) -> Optional[Lead]:
        """Get lead by ID"""
        result = await self.session.execute(
            select(Lead).where(Lead.id == lead_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_session(self, session_id: str) -> List[Lead]:
        """Get all leads for a session"""
        result = await self.session.execute(
            select(Lead).where(Lead.session_id == session_id)
        )
        return result.scalars().all()
    
    async def mark_telegram_sent(self, lead_id: str, error: Optional[str] = None) -> Optional[Lead]:
        """Mark lead as sent to Telegram"""
        lead = await self.get(lead_id)
        if lead:
            if error is None:
                lead.telegram_sent = datetime.now(timezone.utc)
                lead.telegram_error = None
                lead.status = "telegram_sent"
            else:
                lead.telegram_error = error
                lead.status = "telegram_failed"
            await self.session.flush()
        return lead
    
    async def cleanup_expired(self) -> int:
        """Delete expired leads, returns count of deleted records"""
        result = await self.session.execute(
            delete(Lead).where(Lead.expires_at <= datetime.now(timezone.utc))
        )
        await self.session.flush()
        return result.rowcount
    
    async def find_recent_duplicate(self, phone_norm: str, lead_type: str, within_hours: int = 24):
        cutoff = datetime.now(timezone.utc) - timedelta(hours=within_hours)
        res = await self.session.execute(
            select(Lead)
            .where(Lead.phone_norm == phone_norm)
            .where(Lead.lead_type == lead_type)
            .where(Lead.created_at >= cutoff)
            .order_by(Lead.created_at.desc())
            .limit(1)
        )
        return res.scalar_one_or_none()

    