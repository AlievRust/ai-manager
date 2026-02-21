"""RAG admin endpoints"""
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, Body, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from uuid import UUID

from app.admin.auth import require_admin
from app.db import get_db
from app.services.rag_service import get_rag_service
from app.repo.rag_repo import RAGRepository
from app.core.config import get_settings
from app.services.content_settings import with_defaults
from app.repo.settings_repo import SettingsRepository
from app.models_rag import RAGChunk


router = APIRouter(prefix="/admin/rag", tags=["admin-rag"])


@router.get("", dependencies=[Depends(require_admin)])
async def list_rag_documents(
    enabled: bool | None = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """List all RAG documents (chunk_count computed without lazy-loading)."""
    repo = RAGRepository(db)
    docs = await repo.get_all(enabled=enabled, limit=limit, offset=offset)

    doc_ids = [d.id for d in docs]
    counts_map: dict[str, int] = {}

    if doc_ids:
        rows = (
            await db.execute(
                select(RAGChunk.document_id, func.count(RAGChunk.id))
                .where(RAGChunk.document_id.in_(doc_ids))
                .group_by(RAGChunk.document_id)
            )
        ).all()

        # rows: [(UUID, count), ...]
        counts_map = {str(doc_id): int(cnt) for (doc_id, cnt) in rows}

    return [
        {
            "id": str(doc.id),
            "title": doc.title,
            "description": doc.description,
            "content": doc.content,
            "enabled": doc.enabled,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
            "chunk_count": counts_map.get(str(doc.id), 0),
        }
        for doc in docs
    ]


@router.get("/stats", dependencies=[Depends(require_admin)])
async def get_rag_stats(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Get RAG statistics"""
    repo = RAGRepository(db)
    return await repo.get_stats()


@router.post("", dependencies=[Depends(require_admin)])
async def create_rag_document(
    payload: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db)
):
    """Create new RAG document with embeddings"""
    title = (payload.get("title") or "").strip()
    content = (payload.get("content") or "").strip()
    description = (payload.get("description") or "").strip()
    enabled = bool(payload.get("enabled", True))
    chunk_size = int(payload.get("chunk_size", 500))
    chunk_overlap = int(payload.get("chunk_overlap", 50))
    
    if not title or not content:
        raise HTTPException(status_code=400, detail="title and content are required")
    
    # Get LLM credentials from service settings
    settings_repo = SettingsRepository(db)
    all_settings = await settings_repo.get_all()
    service = all_settings.get("service", {})
    llm = service.get("llm", {})
    
    api_key = llm.get("yandex_api_key")
    folder_id = llm.get("yandex_folder_id")
    
    if not api_key or not folder_id:
        raise HTTPException(
            status_code=400, 
            detail="Yandex Cloud API key and folder ID required for embeddings. Configure in /admin/ui/service"
        )
    
    # Create document with embeddings
    rag_service = get_rag_service(db, api_key=api_key, folder_id=folder_id)
    doc, chunk_count = await rag_service.create_document(
        title=title,
        content=content,
        description=description or None,
        enabled=enabled,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )
    
    return {
        "id": str(doc.id),
        "title": doc.title,
        "chunk_count": chunk_count
    }


@router.delete("/{document_id}", dependencies=[Depends(require_admin)])
async def delete_rag_document(
    document_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete RAG document and all chunks"""
    rag_service = get_rag_service(db)
    ok = await rag_service.delete_document(document_id)
    
    if not ok:
        raise HTTPException(status_code=404, detail="document not found")
    
    return {"ok": True}


@router.patch("/{document_id}/toggle", dependencies=[Depends(require_admin)])
async def toggle_rag_document(
    document_id: UUID,
    payload: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db)
):
    """Toggle document enabled status"""
    enabled = payload.get("enabled")
    if enabled is None:
        raise HTTPException(status_code=400, detail="enabled field required")
    
    rag_service = get_rag_service(db)
    doc = await rag_service.toggle_document(document_id, bool(enabled))
    
    if not doc:
        raise HTTPException(status_code=404, detail="document not found")
    
    return {"ok": True, "enabled": doc.enabled}


@router.get("/ui", response_class=dict, dependencies=[Depends(require_admin)])
async def admin_ui_rag() -> Dict[str, str]:
    """RAG admin page - will be merged into main admin UI"""
    return {"status": "rag_ui_available"}