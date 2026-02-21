from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime

from sqlalchemy import select, func, exists, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Session, Lead, ChatMessage


class AdminSessionsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list(
        self,
        *,
        only_without_lead: bool = True,
        state: Optional[str] = None,
        user_type: Optional[str] = None,
        client_type: Optional[str] = None,
        updated_from: Optional[datetime] = None,
        updated_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        lead_exists = exists(select(1).select_from(Lead).where(Lead.session_id == Session.id))

        filters = []
        if only_without_lead:
            filters.append(~lead_exists)
        if state:
            filters.append(Session.state == state)
        if user_type:
            filters.append(Session.user_type == user_type)
        if client_type:
            filters.append(Session.client_type == client_type)
        if updated_from:
            filters.append(Session.created_at >= updated_from)  # created_at есть; updated_at нет
        if updated_to:
            filters.append(Session.created_at <= updated_to)

        where_clause = and_(*filters) if filters else None

        # total
        count_stmt = select(func.count()).select_from(Session)
        if where_clause is not None:
            count_stmt = count_stmt.where(where_clause)
        total = (await self.db.execute(count_stmt)).scalar_one()

        # last message subquery
        last_text_sq = (
            select(ChatMessage.text)
            .where(ChatMessage.session_id == Session.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
            .scalar_subquery()
        )
        last_ts_sq = (
            select(ChatMessage.created_at)
            .where(ChatMessage.session_id == Session.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
            .scalar_subquery()
        )

        stmt = (
            select(
                Session.id,
                Session.state,
                Session.user_type,
                Session.client_type,
                Session.created_at,
                lead_exists.label("has_lead"),
                last_ts_sq.label("last_ts"),
                last_text_sq.label("last_text"),
            )
            .order_by(last_ts_sq.desc().nullslast(), Session.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        if where_clause is not None:
            stmt = stmt.where(where_clause)

        rows = (await self.db.execute(stmt)).all()

        out: List[Dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "id": r.id,
                    "state": r.state,
                    "user_type": r.user_type,
                    "client_type": r.client_type,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                    "has_lead": bool(r.has_lead),
                    "last_ts": r.last_ts.isoformat() if r.last_ts else None,
                    "last_text": r.last_text or "",
                }
            )
        return out, total

    async def get_session(self, session_id: str) -> Optional[Session]:
        stmt = select(Session).where(Session.id == session_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()
