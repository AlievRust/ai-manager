from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# Request schemas
class ChatStartRequest(BaseModel):
    # на будущее: можно передать utm, referrer, page_url, user_agent
    meta: Optional[Dict[str, Any]] = None

class ChatConsentRequest(BaseModel):
    session_id: str
    consent_items: Dict[str, bool]  # {"pd": true, "liability": true}

class ChatMessageRequest(BaseModel):
    session_id: str
    message: str

class ChatRestartRequest(BaseModel):
    session_id: Optional[str] = None
    # tracking можно передать заново (из виджета), чтобы новая сессия не потеряла utm
    tracking: Optional[Dict[str, Any]] = None

# Response schemas
class ConsentItem(BaseModel):
    id: str
    label: str
    url: str

class ConsentUI(BaseModel):
    required: bool
    items: List[ConsentItem]
    button_text: str

class QuickReply(BaseModel):
    id: str
    title: str

class UIElement(BaseModel):
    consent: Optional[ConsentUI] = None
    quick_replies: Optional[List[QuickReply]] = None
    # Управление полем ввода в виджете (совместимо назад: старые клиенты проигнорируют)
    input_enabled: Optional[bool] = None
    input_placeholder: Optional[str] = None

class MessageItem(BaseModel):
    type: str = "text"
    text: str

class DebugInfo(BaseModel):
    state: str
    collected_keys: List[str] = []

class ChatResponse(BaseModel):
    session_id: str
    messages: List[MessageItem]
    ui: UIElement
    debug: Optional[DebugInfo] = None

# Health check
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    database: str


# RAG (Retrieval-Augmented Generation) Schemas
class RAGDocumentCreate(BaseModel):
    title: str
    content: str
    description: Optional[str] = None
    enabled: bool = True
    chunk_size: int = 500
    chunk_overlap: int = 50


class RAGDocumentResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    enabled: bool
    created_at: datetime
    updated_at: datetime
    chunk_count: int = 0

    class Config:
        from_attributes = True


class RAGDocumentListResponse(BaseModel):
    documents: List[RAGDocumentResponse]
    total: int


class RAGChunkResponse(BaseModel):
    id: str
    document_id: str
    chunk_index: int
    content: str
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class RAGChunkListResponse(BaseModel):
    document_id: str
    chunks: List[RAGChunkResponse]
    total: int


class RAGIndexStatusResponse(BaseModel):
    total_documents: int
    indexed_documents: int
    processing_documents: int
    error_documents: int
    total_chunks: int


class RAGSearchResult(BaseModel):
    chunk_id: str
    document_id: str
    document_title: Optional[str]
    content: str
    similarity: float
    metadata: Optional[Dict[str, Any]] = None


class RAGSearchResponse(BaseModel):
    query: str
    results: List[RAGSearchResult]