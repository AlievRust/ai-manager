from __future__ import annotations

from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, update
from sqlalchemy import or_

from app.models import KBItem

class KBRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(
        self,
        *,
        query: Optional[str] = None,
        enabled: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[KBItem]:
        stmt = select(KBItem).order_by(KBItem.updated_at.desc())
        if enabled is not None:
            stmt = stmt.where(KBItem.enabled == enabled)
        if query:
            q = f"%{query.strip()}%"
            stmt = stmt.where(or_(KBItem.question.ilike(q), KBItem.answer.ilike(q)))
        stmt = stmt.limit(limit).offset(offset)
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get(self, item_id) -> Optional[KBItem]:
        res = await self.db.execute(select(KBItem).where(KBItem.id == item_id))
        return res.scalar_one_or_none()

    async def create(self, *, question: str, answer: str, enabled: bool = True) -> KBItem:
        item = KBItem(question=question.strip(), answer=answer.strip(), enabled=enabled)
        self.db.add(item)
        await self.db.flush()
        return item

    async def update(
        self,
        item_id,
        *,
        question: Optional[str] = None,
        answer: Optional[str] = None,
        enabled: Optional[bool] = None,
    ) -> Optional[KBItem]:
        item = await self.get(item_id)
        if not item:
            return None
        if question is not None:
            item.question = question.strip()
        if answer is not None:
            item.answer = answer.strip()
        if enabled is not None:
            item.enabled = enabled
        await self.db.flush()
        return item

    async def delete(self, item_id) -> bool:
        res = await self.db.execute(delete(KBItem).where(KBItem.id == item_id))
        return (res.rowcount or 0) > 0
