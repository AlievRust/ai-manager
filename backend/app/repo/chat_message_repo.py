from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ChatMessage


class ChatMessageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add(
        self,
        *,
        id: str,
        session_id: str,
        role: str,
        text: str,
        state: Optional[str] = None,
        event_type: Optional[str] = None,
    ) -> None:
        msg = ChatMessage(
            id=id,
            session_id=session_id,
            role=role,
            text=(text or "").strip(),
            state=state,
            event_type=event_type,
        )
        self.db.add(msg)

    async def list_by_session(
        self,
        *,
        session_id: str,
        limit: int = 500,
        offset: int = 0,
        asc: bool = True,
    ) -> List[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc() if asc else ChatMessage.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list((await self.db.execute(stmt)).scalars().all())
