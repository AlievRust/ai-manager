"""Repository for RAG documents"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models_rag import RAGDocument, RAGChunk


class RAGRepository:
    """Repository for RAG document operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_all(
        self,
        enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[RAGDocument]:
        """Get all documents with optional filters"""
        query = select(RAGDocument)
        
        if enabled is not None:
            query = query.where(RAGDocument.enabled == enabled)
        
        query = query.order_by(RAGDocument.created_at.desc())
        query = query.limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def get_by_id(self, document_id: UUID) -> Optional[RAGDocument]:
        """Get document by ID with chunks"""
        from sqlalchemy.orm import selectinload
        
        query = select(RAGDocument).options(selectinload(RAGDocument.chunks))
        query = query.where(RAGDocument.id == document_id)
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def get_stats(self) -> dict:
        """Get RAG statistics"""
        from sqlalchemy import func
        
        # Total documents
        docs_query = select(func.count(RAGDocument.id))
        docs_result = await self.db.execute(docs_query)
        total_docs = docs_result.scalar() or 0
        
        # Enabled documents
        enabled_query = select(func.count(RAGDocument.id)).where(RAGDocument.enabled == True)
        enabled_result = await self.db.execute(enabled_query)
        enabled_docs = enabled_result.scalar() or 0
        
        # Total chunks
        chunks_query = select(func.count(RAGChunk.id))
        chunks_result = await self.db.execute(chunks_query)
        total_chunks = chunks_result.scalar() or 0
        
        return {
            "total_documents": total_docs,
            "enabled_documents": enabled_docs,
            "total_chunks": total_chunks
        }