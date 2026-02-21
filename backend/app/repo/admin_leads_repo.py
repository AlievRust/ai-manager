from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from sqlalchemy import and_, or_, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Lead


class AdminLeadsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(
        self,
        *,
        query: Optional[str] = None,
        lead_type: Optional[str] = None,
        source: Optional[str] = None,
        telegram_sent: Optional[bool] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Lead], int]:
        filters = []

        if lead_type:
            filters.append(Lead.lead_type == lead_type)
        if source:
            filters.append(Lead.source == source)
        if telegram_sent is not None:
            filters.append(Lead.telegram_sent == telegram_sent)
        if date_from:
            filters.append(Lead.created_at >= date_from)
        if date_to:
            filters.append(Lead.created_at <= date_to)

        if query:
            q = f"%{query.strip()}%"
            # phone_norm — быстрый поиск по телефону; плюс по JSON data.name
            filters.append(
                or_(
                    Lead.phone_norm.ilike(q),
                    func.coalesce(Lead.data["phone"].astext, "").ilike(q),
                    func.coalesce(Lead.data["name"].astext, "").ilike(q),
                )
            )

        where_clause = and_(*filters) if filters else None

        # total count
        count_stmt = select(func.count()).select_from(Lead)
        if where_clause is not None:
            count_stmt = count_stmt.where(where_clause)
        total = (await self.db.execute(count_stmt)).scalar_one()

        # list rows
        stmt = select(Lead).order_by(Lead.created_at.desc()).limit(limit).offset(offset)
        if where_clause is not None:
            stmt = stmt.where(where_clause)

        res = await self.db.execute(stmt)
        items = list(res.scalars().all())
        return items, int(total)

    async def get(self, lead_id) -> Optional[Lead]:
        res = await self.db.execute(select(Lead).where(Lead.id == lead_id))
        return res.scalar_one_or_none()
    
    async def delete(self, lead_id: str) -> bool:
        item = await self.get(lead_id)
        if not item:
            return False
        await self.db.delete(item)
        await self.db.flush()
        return True
