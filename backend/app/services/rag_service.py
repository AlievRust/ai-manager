"""RAG (Retrieval-Augmented Generation) service"""
import re
import logging
import time
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy import text, select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, bindparam
from pgvector.sqlalchemy import Vector

from app.models_rag import RAGDocument, RAGChunk
from app.llm.embeddings import get_embeddings_client
#from app.schemas import ChatResponse, MessageItem, UIElement

from app.rag.constants import EMBEDDING_DIM

logger = logging.getLogger(__name__)


class RAGService:
    """Service for managing documents and retrieval"""
    
    def __init__(
        self,
        db: AsyncSession,
        api_key: str = None,
        folder_id: str = None,
        model_uri: str = None
    ):
        self.db = db
        self.embeddings_client = get_embeddings_client(api_key, folder_id, model_uri)
    
    async def create_document(
        self,
        title: str,
        content: str,
        description: str = None,
        enabled: bool = True,
        chunk_size: int = 500,
        chunk_overlap: int = 50
    ) -> tuple[RAGDocument, int]:
        """
        Create a new document with chunks and embeddings
        
        Args:
            title: Document title
            content: Full text content
            description: Optional description
            enabled: Whether document is active
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
            
        Returns:
            Created RAGDocument
        """
        # Create document
        doc = RAGDocument(
            title=title,
            content=content,
            description=description,
            enabled=enabled
        )
        self.db.add(doc)
        await self.db.flush()
        
        # Split content into chunks
        chunks = self._split_text(content, chunk_size, chunk_overlap)
        
        # Create embeddings for all chunks
        logger.info(f"Creating {len(chunks)} embeddings for document {doc.id}")
        embeddings = await self.embeddings_client.embed_texts(chunks)
        if len(embeddings) != len(chunks):
            raise RuntimeError(
                f"Embeddings count mismatch: got {len(embeddings)} for {len(chunks)} chunks"
            )
        
        # Save chunks with embeddings
        for idx, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
            chunk = RAGChunk(
                document_id=doc.id,
                chunk_index=idx,
                chunk_text=chunk_text,
                embedding=embedding
            )
            self.db.add(chunk)
        
        await self.db.commit()
        logger.info(f"Document {doc.id} created with {len(chunks)} chunks")
        return doc, len(chunks)
    
    def _split_text(self, text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to split
            chunk_size: Approximate chunk size in characters
            chunk_overlap: Overlap between chunks
            
        Returns:
            List of text chunks
        """
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at word boundary
            if end < len(text):
                # Find last space before chunk_size
                last_space = text.rfind(' ', start, end)
                if last_space > start:
                    end = last_space + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start with overlap
            start = end - chunk_overlap
            if start < 0:
                start = 0
        
        return chunks
    
    async def delete_document(self, document_id: UUID) -> bool:
        """
        Delete a document and all its chunks
        
        Args:
            document_id: Document UUID
            
        Returns:
            True if deleted
        """
        doc = await self.db.get(RAGDocument, document_id)
        if not doc:
            return False
        
        await self.db.delete(doc)
        await self.db.commit()
        logger.info(f"Document {document_id} deleted")
        return True
    
    async def toggle_document(self, document_id: UUID, enabled: bool) -> Optional[RAGDocument]:
        """
        Toggle document enabled status
        
        Args:
            document_id: Document UUID
            enabled: New enabled status
            
        Returns:
            Updated document or None
        """
        doc = await self.db.get(RAGDocument, document_id)
        if not doc:
            return None
        
        doc.enabled = enabled
        await self.db.commit()
        logger.info(f"Document {document_id} enabled={enabled}")
        return doc
    
    async def list_documents(
        self,
        enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[RAGDocument]:
        """
        List documents
        
        Args:
            enabled: Filter by enabled status
            limit: Max results
            offset: Pagination offset
            
        Returns:
            List of documents
        """
        query = select(RAGDocument)
        
        if enabled is not None:
            query = query.where(RAGDocument.enabled == enabled)
        
        query = query.order_by(RAGDocument.created_at.desc())
        query = query.limit(limit).offset(offset)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_document(self, document_id: UUID) -> Optional[RAGDocument]:
        """
        Get a document with chunks
        
        Args:
            document_id: Document UUID
            
        Returns:
            Document with chunks
        """
        query = select(RAGDocument).options(selectinload(RAGDocument.chunks))
        query = query.where(RAGDocument.id == document_id)
        
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def search(
        self,
        query: str,
        limit: int = 5,
        min_similarity: float = 0.0,
        enabled_only: bool = True,
    ):
        t0 = time.perf_counter()
        t_emb0 = time.perf_counter()
        # 1) эмбеддим запрос
        query_embedding = await self.embeddings_client.embed_text(query)
        if not query_embedding:
            return []
        
        t_emb_ms = (time.perf_counter() - t_emb0) * 1000.0
        if not query_embedding:
            logger.info("RAG search: empty query embedding (skip)")
            return []

        # 2) биндим вектор как параметр (важно!)
        qvec = bindparam("qvec", value=query_embedding, type_=Vector(EMBEDDING_DIM))

        # 3) cosine_distance в pgvector = 1 - cosine_similarity
        distance_expr = RAGChunk.embedding.cosine_distance(qvec)
        similarity_expr = (1.0 - distance_expr).label("similarity")

        stmt = (
            select(
                RAGChunk.id.label("chunk_id"),
                RAGChunk.chunk_text.label("chunk_text"),
                RAGChunk.chunk_index.label("chunk_index"),
                RAGDocument.id.label("document_id"),
                RAGDocument.title.label("document_title"),
                similarity_expr,
            )
            .join(RAGDocument, RAGChunk.document_id == RAGDocument.id)
        )

        if enabled_only:
            stmt = stmt.where(RAGDocument.enabled.is_(True))

        # min_similarity -> distance <= 1 - min_similarity
        if min_similarity and min_similarity > 0:
            stmt = stmt.where(distance_expr <= (1.0 - float(min_similarity)))

        stmt = stmt.order_by(distance_expr.asc()).limit(int(limit))

        t_db0 = time.perf_counter()

        rows = (await self.db.execute(stmt)).mappings().all()
        
        t_db_ms = (time.perf_counter() - t_db0) * 1000.0
        t_total_ms = (time.perf_counter() - t0) * 1000.0

        results = [dict(r) for r in rows]

        # logging RAG-search results
        n = len(results)
        if n == 0:
            logger.info(
                "RAG search: 0 results | min_similarity=%.3f | limit=%d | emb=%.1fms | db=%.1fms | total=%.1fms",
                float(min_similarity or 0.0),
                int(limit),
                t_emb_ms,
                t_db_ms,
                t_total_ms,
            )
        else:
            # similarity обычно в поле "similarity"
            top_sim = results[0].get("similarity")
            top_doc = results[0].get("document_id")
            logger.info(
                "RAG search: %d results | top_similarity=%s | top_document_id=%s | min_similarity=%.3f | limit=%d | emb=%.1fms | db=%.1fms | total=%.1fms",
                n,
                f"{float(top_sim):.3f}" if isinstance(top_sim, (int, float)) else str(top_sim),
                str(top_doc) if top_doc else "n/a",
                float(min_similarity or 0.0),
                int(limit),
                t_emb_ms,
                t_db_ms,
                t_total_ms,
            )
        
        return results
        
    async def build_context(
        self,
        results: List[Dict[str, Any]],
        max_chars: int = 2000
        ) -> str:
        """
        Build context string from already computed search results.
        """
        if not results:
            return ""
        context_parts = []
        total_chars = 0

        for i, result in enumerate(results, 1):
            source = f"Документ: {result.get('document_title')}"
            chunk = result.get("chunk_text") or ""

            part = f"[Источник {i} - {source}]\n{chunk}\n"

            if total_chars + len(part) > max_chars:
                remaining = max_chars - total_chars
                if remaining > 50:
                    context_parts.append(part[:remaining] + "...")
                break

            context_parts.append(part)
            total_chars += len(part)

        return "\n".join(context_parts)


# Factory function
def get_rag_service(
    db: AsyncSession,
    api_key: str = None,
    folder_id: str = None,
    model_uri: str = None
) -> RAGService:
    """Factory to get RAGService instance"""
    return RAGService(db, api_key, folder_id, model_uri)