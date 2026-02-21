from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Optional
import asyncio
import os


from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Body, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db import get_db, async_session_maker, engine
from app.models import Base
from app.repo.lead_repo import LeadRepository
from app.repo.session_repo import SessionRepository
from app.repo.settings_repo import SettingsRepository
from app.schemas import (
    ChatStartRequest,
    ChatConsentRequest,
    ChatMessageRequest,
    ChatRestartRequest,
    ChatResponse,
    HealthResponse,
    MessageItem,
    UIElement,
    QuickReply,
    ConsentUI,
    ConsentItem,
)
from app.services.rag_service import get_rag_service
from app.services.dialogue import DialogueService
from app.services.telegram import get_telegram_service
from app.llm.client import get_llm_client_from_settings#,get_llm_client
from app.llm.prompts import get_prompt_builder
from app.utils.tracking import extract_tracking, normalize_phone
from app.utils.memory import append_history
from app.repo.kb_repo import KBRepository
from app.services.content_settings import with_defaults
from app.services.email_sender import send_lead_email
from app.repo.chat_message_repo import ChatMessageRepository
from app.services.retention import retention_loop

from app.admin.router import router as admin_router
from app.widget.router import router as widget_router
from app.admin.rag_router import router as rag_router
from app.admin.logs_router import router as admin_logs_router


# Configure logging (stdout + rotating file)

class TZFormatter(logging.Formatter):
    def __init__(self, fmt: str, tz: str):
        super().__init__(fmt)
        self.tz = ZoneInfo(tz)

    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, tz=self.tz)
        if datefmt:
            return dt.strftime(datefmt)
        #return dt.isoformat(sep=" ", timespec="seconds")
        return dt.strftime("%Y-%m-%d %H:%M:%S MSK")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FILE = os.getenv("APP_LOG_FILE", "/var/log/bbkinvest/app.log")

log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
formatter = TZFormatter(log_format, tz="Europe/Moscow")

# 1) stdout
logging.basicConfig(level=LOG_LEVEL, format=log_format)

# 2) file handler
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=5 * 1024 * 1024,  # 5MB
    backupCount=5,
    encoding="utf-8",
)
file_handler.setLevel(LOG_LEVEL)
#file_handler.setFormatter(logging.Formatter(log_format))
file_handler.setFormatter(formatter)
for h in logging.getLogger().handlers:
    h.setFormatter(formatter)

root_logger = logging.getLogger()
# не дублировать handler при перезагрузках uvicorn
if not any(isinstance(h, RotatingFileHandler) for h in root_logger.handlers):
    root_logger.addHandler(file_handler)

logger = logging.getLogger(__name__)
logger.info("Logging configured: level=%s, file=%s", LOG_LEVEL, LOG_FILE)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting BBK Invest backend...")

    # 1) Ensure tables exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialized (tables ensured)")

    # 2) Ensure default settings exist
    async with async_session_maker() as db:
        settings_repo = SettingsRepository(db)
        await settings_repo.ensure_defaults()
    logger.info("Default settings ensured")
    
    # 3) Start retention background loop (daily cleanup of chat_messages)
    app.state.retention_task = asyncio.create_task(retention_loop())
    logger.info("Retention loop started (chat_messages daily cleanup)")
    
    yield

    # Stop retention task
    task = getattr(app.state, "retention_task", None)
    if task:
        task.cancel()
        try:
            await task
        except Exception:
            pass

    logger.info("Shutting down BBK Invest backend...")


app = FastAPI(
    title="BBK Invest API",
    description="AI-consultant API-chat",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://bbkinvest.ru", "https://www.bbkinvest.ru"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# добавляем админку
app.include_router(admin_router)
# добавляем RAG-админку
app.include_router(rag_router)
# публичный виджет (iframe + loader.js)
app.include_router(widget_router)
# создаем логи для админки
app.include_router(admin_logs_router)

async def cleanup_expired_data():
    """Cleanup expired sessions and leads"""
    async with async_session_maker() as db:
        session_repo = SessionRepository(db, ttl_hours=settings.SESSION_TTL_HOURS)
        lead_repo = LeadRepository(db, ttl_hours=settings.LEAD_TTL_HOURS)

        sessions_deleted = await session_repo.cleanup_expired()
        leads_deleted = await lead_repo.cleanup_expired()

        if sessions_deleted > 0 or leads_deleted > 0:
            await db.commit()
            logger.info(f"Cleanup: {sessions_deleted} sessions, {leads_deleted} leads deleted")


async def send_lead_to_telegram(lead_id: str, lead_type: str, lead_data: dict):
    """Background task to send lead to Telegram (reads config from DB, no restart needed)."""
      
    try:
        async with async_session_maker() as db:
            settings_repo = SettingsRepository(db)
            settings_data = await settings_repo.get_all()
            svc = settings_data.get("service") or {}
            tg = svc.get("telegram") or {}

            telegram_enabled = bool(tg.get("enabled", True))
            bot_token = tg.get("bot_token") or settings.TELEGRAM_BOT_TOKEN
            chat_id = tg.get("chat_id") or settings.TELEGRAM_CHAT_ID

        if not telegram_enabled:
            logger.info("Telegram disabled by service settings, skipping lead send")
            return

        telegram_service = get_telegram_service(bot_token=bot_token, chat_id=chat_id)
        if not telegram_service:
            logger.warning("Telegram service not configured, skipping lead send")
            return

        logger.info(f"Telegram config (service): enabled={telegram_enabled} chat_id={chat_id} token_set={bool(bot_token)}")

        message = telegram_service.format_lead_message(lead_type, lead_data)
        success = await telegram_service.send_message(message)

        async with async_session_maker() as db:
            lead_repo = LeadRepository(db)
            if success:
                await lead_repo.mark_telegram_sent(lead_id)
            else:
                await lead_repo.mark_telegram_sent(lead_id, error="Failed to send message")
            await db.commit()

    except Exception as e:
        logger.error(f"Error sending lead {lead_id} to Telegram: {e}")
        async with async_session_maker() as db:
            lead_repo = LeadRepository(db)
            await lead_repo.mark_telegram_sent(lead_id, error=str(e))
            await db.commit()

@app.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Health check endpoint"""
    try:
        await db.execute(text("SELECT 1"))
        return HealthResponse(
            status="healthy",
            timestamp=datetime.now(timezone.utc),
            database="connected",
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")


def build_dialogue_service(settings_data: dict) -> DialogueService:
    """Единая сборка DialogueService — чтобы не плодить разные варианты."""
    llm_client = get_llm_client_from_settings(settings_data)
    prompt_builder = get_prompt_builder(settings_data)
    return DialogueService(llm_client, prompt_builder)


@app.post("/chat/start", response_model=ChatResponse)
async def chat_start(
    background_tasks: BackgroundTasks,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
    request: Optional[ChatStartRequest] = Body(default=None),
):
    """Start new chat session - show disclaimer and consent"""
    meta = getattr(request, "meta", None) if request else None

    background_tasks.add_task(cleanup_expired_data)

    session_repo = SessionRepository(db, ttl_hours=settings.SESSION_TTL_HOURS)
    session = await session_repo.create()

    # --- tracking: source/utm/referrer/ua/ip/landing_url ---
    tracking = extract_tracking(http_request)
    session.meta = tracking

    if meta:
        session.meta = session.meta or {}
        session.meta["custom_meta"] = meta

        current = session.collected_data or {}
        current["_meta"] = meta
        session.collected_data = current

    settings_repo = SettingsRepository(db)
    settings_data = await settings_repo.get_all()

    dialogue_service = build_dialogue_service(settings_data)
    response = await dialogue_service.handle_start(session, settings_data)

    # --- admin chat log: store assistant messages for start/consent/restart ---
    try:
        chat_repo = ChatMessageRepository(db)
        for m in (response.messages or []):
            if m.text:
                await chat_repo.add(
                    id=str(uuid.uuid4()),
                    session_id=session.id,
                    role="assistant",
                    text=m.text,
                    state=session.state,
                )
    except Exception:
        pass

    await db.commit()
    return response


@app.post("/chat/restart", response_model=ChatResponse)
async def chat_restart(
    request: ChatRestartRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Создаёт новую сессию "в один клик" для виджета.
    Возвращает новый session_id и сразу показывает disclaimer+consent.
    """
    background_tasks.add_task(cleanup_expired_data)

    session_repo = SessionRepository(db, ttl_hours=settings.SESSION_TTL_HOURS)
    settings_repo = SettingsRepository(db)
    settings_data = await settings_repo.get_all()

    tracking = extract_tracking(http_request)
    # если виджет прислал tracking явно — мерджим/переопределяем
    if request.tracking:
        tracking.update(request.tracking)

    # ВАЖНО: если create(meta=...) поддерживается — используем. Иначе: create() + session.meta = tracking.
    try:
        session = await session_repo.create(meta=tracking)
    except TypeError:
        session = await session_repo.create()
        session.meta = tracking

    dialogue_service = build_dialogue_service(settings_data)
    response = await dialogue_service.handle_start(session, settings_data)

    # --- admin chat log: store assistant messages for start/consent/restart ---
    try:
        chat_repo = ChatMessageRepository(db)
        for m in (response.messages or []):
            if m.text:
                await chat_repo.add(
                    id=str(uuid.uuid4()),
                    session_id=session.id,
                    role="assistant",
                    text=m.text,
                    state=session.state,
                )
    except Exception:
        pass

    await db.commit()
    return response


@app.post("/chat/consent", response_model=ChatResponse)
async def chat_consent(
    request: ChatConsentRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Process PD consent (only after user pressed 'leave_lead'). Always returns ChatResponse (no HTTP errors)."""
    background_tasks.add_task(cleanup_expired_data)

    session_repo = SessionRepository(db, ttl_hours=settings.SESSION_TTL_HOURS)
    session = await session_repo.get_valid(request.session_id)

    if not session:
        return ChatResponse(
            session_id=request.session_id,
            messages=[MessageItem(text="Сессия не найдена или истекла. Пожалуйста, начните диалог заново.")],
            ui=UIElement(quick_replies=[QuickReply(id="restart", title="Начать заново")]),
            debug=None,
        )

    settings_repo = SettingsRepository(db)
    settings_data = await settings_repo.get_all()

    # --- content (admin texts) ---
    raw_content = settings_data.get("content")
    content = with_defaults(raw_content if isinstance(raw_content, dict) else None)

    disc = content.get("disclaimer") or {}
    consent_cfg = disc.get("consent") or {}
    consent_items_cfg = consent_cfg.get("items") or []
    texts_cfg = content.get("texts") or {}

    def _cfg_item(item_id: str, default_label: str, default_url: str) -> tuple[str, str]:
        for it in consent_items_cfg:
            if isinstance(it, dict) and it.get("id") == item_id:
                label = (it.get("label") or default_label).strip()
                url = (it.get("url") or default_url).strip()
                return label, url
        return default_label, default_url

    pd_label, pd_url = _cfg_item(
        "pd",
        "Согласен на обработку персональных данных",
        "https://example.com/consent/pd",
    )

    button_text = (consent_cfg.get("button_text") or "Продолжить").strip()
    consent_required_text = (
        texts_cfg.get("consent_required")
        or "Чтобы продолжить, необходимо подтвердить согласие на обработку персональных данных."
    )
    # --- validate PD consent when session waits for it ---
    if session.state == "pd_consent":
        if not request.consent_items.get("pd"):
            return ChatResponse(
                session_id=session.id,
                messages=[MessageItem(text=consent_required_text)],
                ui=UIElement(
                    consent=ConsentUI(
                        required=True,
                        items=[ConsentItem(id="pd", label=pd_label, url=pd_url)],
                        button_text=button_text,
                    )
                ),
                debug=None,
            )

    # --- ok ---
    dialogue_service = build_dialogue_service(settings_data)
    response = await dialogue_service.handle_consent(session, request.consent_items, settings_data)

    # --- admin chat log: store assistant messages for start/consent/restart ---
    try:
        chat_repo = ChatMessageRepository(db)
        for m in (response.messages or []):
            if m.text:
                await chat_repo.add(
                    id=str(uuid.uuid4()),
                    session_id=session.id,
                    role="assistant",
                    text=m.text,
                    state=session.state,
                )
    except Exception:
        pass

    await db.commit()
    return response



@app.post("/chat/message", response_model=ChatResponse)
async def chat_message(
    request: ChatMessageRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Process user message in chat dialogue (widget-safe, no HTTP errors)."""
    background_tasks.add_task(cleanup_expired_data)

    # Get settings
    settings_repo = SettingsRepository(db)
    settings_data = await settings_repo.get_all()

    msg_text = (request.message or "").strip()
    msg_lower = msg_text.lower()

    # one-click restart (for widget UX) — работает даже если session_id битый/просроченный
    if msg_lower in ("restart", "начать заново", "start_over", "сначала", "заново"):
        session_repo = SessionRepository(db, ttl_hours=settings.SESSION_TTL_HOURS)
        tracking = extract_tracking(http_request)

        session = await session_repo.create()
        session.meta = tracking

        dialogue_service = build_dialogue_service(settings_data)
        response = await dialogue_service.handle_start(session, settings_data)

        await db.commit()
        return response

    # Validate session AFTER restart handling
    session_repo = SessionRepository(db, ttl_hours=settings.SESSION_TTL_HOURS)
    session = await session_repo.get_valid(request.session_id)

    if not session:
        return ChatResponse(
            session_id=request.session_id,
            messages=[MessageItem(text="Сессия не найдена или истекла. Нажмите «Начать заново».")],
            ui=UIElement(quick_replies=[QuickReply(id="restart", title="Начать заново")]),
            debug=None,
        )

    # Load KB only when it can affect LLM answers (product_info)
    #if session.state == "product_info":
    # Load KB when it can affect answers (product_info + questions during data_collection)
    if session.state in ("product_info", "data_collection"):
        kb_repo = KBRepository(db)
        kb_items = await kb_repo.list(enabled=True, limit=500, offset=0)

        kb_block = settings_data.get("kb") or {}
        kb_block["faq"] = [{"question": x.question, "answer": x.answer} for x in kb_items]
        settings_data["kb"] = kb_block

    # --- basic input validation (configurable via settings['security']) ---
    sec = settings_data.get("security") or {}
    max_len = int(sec.get("max_message_len") or 200)

    if len(msg_text) > max_len:
        tpl = sec.get("reply_too_long") or "Сообщение слишком длинное. Пожалуйста, сократите до {max_len} символов."
        response = ChatResponse(
            session_id=session.id,
            messages=[MessageItem(text=tpl.format(max_len=max_len))],
            ui=UIElement(),
            debug=None,
        )
        await db.commit()
        return response

    blocked_patterns = sec.get("blocked_patterns") or []
    for pat in blocked_patterns:
        try:
            import re

            if re.search(pat, msg_text, flags=re.IGNORECASE):
                reply = sec.get("reply_blocked") or (
                    "Не удалось обработать сообщение. Пожалуйста, переформулируйте без спецсимволов."
                )
                response = ChatResponse(
                    session_id=session.id,
                    messages=[MessageItem(text=reply)],
                    ui=UIElement(),
                    debug=None,
                )
                await db.commit()
                return response
        except Exception:
            # если админ ошибся в regex — не валим сервис
            continue

    # --- session-scoped memory: store user msg ---
    mem_cfg = (settings_data.get("app") or {}).get("dialogue_memory") or {}
    mem_enabled = bool(mem_cfg.get("enabled", True))
    mem_max_turns = int(mem_cfg.get("max_turns") or 12)
    mem_max_chars = int(mem_cfg.get("max_chars") or 4000)

    if mem_enabled:
        if session.meta is None:
            session.meta = {}
        append_history(session.meta, "user", msg_text, max_turns=mem_max_turns, max_chars=mem_max_chars)

    # --- RAG: search for relevant context ---
    rag_context = ""
    try:
        content = settings_data.get("content") or {}
        rag_settings = content.get("rag") or {}
        rag_enabled = rag_settings.get("enabled", False)
        
        if rag_enabled:
            # Get LLM credentials from service settings
            service = settings_data.get("service", {})
            llm_cfg = service.get("llm", {})
            api_key = llm_cfg.get("yandex_api_key")
            folder_id = llm_cfg.get("yandex_folder_id")
            
            if api_key and folder_id:
                rag_service = get_rag_service(db, api_key=api_key, folder_id=folder_id)
                top_k = int(rag_settings.get("top_k", 3))
                min_sim = float(rag_settings.get("min_similarity", 0.0))
                
                # Search for relevant chunks
                results = await rag_service.search(
                    query=msg_text,
                    enabled_only=True,
                    limit=top_k,
                    min_similarity=min_sim
                )
                
                if results:
                    # Build context from results
                    max_chars = int(rag_settings.get("max_context_chars", 2000))
                    rag_context = await rag_service.build_context(results, max_chars=max_chars)
                    if rag_context:
                        logger.info(f"RAG: found {len(results)} relevant chunks for query")
                        # Add RAG context to settings for prompt builder to use
                        settings_data["rag_context"] = rag_context
    except Exception as e:
        logger.warning(f"RAG search failed: {e}")
        # Continue without RAG context

    dialogue_service = build_dialogue_service(settings_data)

    # --- admin chat log: store user message (masked only on admin read) ---
    chat_repo = ChatMessageRepository(db)
    await chat_repo.add(
        id=str(uuid.uuid4()),
        session_id=session.id,
        role="user",
        text=msg_text,
        state=session.state,
    )

    # Handle message
    response, lead_info = await dialogue_service.handle_message(session, msg_text, settings_data)

    # --- session-scoped memory: store assistant msgs (what user actually sees) ---
    if mem_enabled:
        try:
            for m in (response.messages or []):
                if m.text:
                    append_history(session.meta, "assistant", m.text, max_turns=mem_max_turns, max_chars=mem_max_chars)
        except Exception:
            pass

    # --- admin chat log: store assistant messages ---
    try:
        chat_repo = ChatMessageRepository(db)
        for m in (response.messages or []):
            if m.text:
                await chat_repo.add(
                    id=str(uuid.uuid4()),
                    session_id=session.id,
                    role="assistant",
                    text=m.text,
                    state=session.state,
                )
    except Exception:
        pass

    # If lead is complete, create lead record and send to Telegram
    if lead_info:
        lead_repo = LeadRepository(db, ttl_hours=settings.LEAD_TTL_HOURS)

        lead_type = lead_info["type"]
        lead_data = lead_info["data"] or {}

        tracking = session.meta or {}
        phone_norm = normalize_phone(lead_data.get("phone"))

        # дедуп: phone_norm + lead_type за 24ч
        if phone_norm:
            dup = await lead_repo.find_recent_duplicate(phone_norm=phone_norm, lead_type=lead_type, within_hours=24)
            if dup:
                logger.info(
                    f"Duplicate lead detected: lead_type={lead_type} phone_norm={phone_norm} "
                    f"existing_lead_id={dup.id} session_id={session.id}"
                )
                response = ChatResponse(
                    session_id=session.id,
                    messages=[
                        MessageItem(
                            text=(with_defaults((settings_data.get("content") or {}) if isinstance(settings_data.get("content"), dict) else None)
                                .get("texts", {})
                                .get("duplicate_lead")
                                or "Заявка уже получена, менеджер с вами свяжется. Если хотите — уточните детали.")
                        )
                    ],
                    ui=response.ui,
                    debug=response.debug,
                )
                await db.commit()
                return response

        lead = await lead_repo.create(
            session_id=session.id,
            lead_type=lead_type,
            data=lead_data,
            meta=tracking,
            source=tracking.get("source"),
            utm=tracking.get("utm") or None,
            phone_norm=phone_norm,
        )

        app_settings = settings_data.get("app", {})
        if app_settings.get("telegram_enabled", True):
            background_tasks.add_task(send_lead_to_telegram, lead.id, lead_type, lead_data)

        logger.info(f"Lead created: {lead.id}, type: {lead_type}")
        await db.commit()

        # Optional: send lead to email (background)
        service_cfg = (settings_data or {}).get("service") or {}
        email_cfg = service_cfg.get("email") or {}
        if bool(email_cfg.get("enabled")):
            # meta: tracking is already copied into lead.meta in your pipeline
            background_tasks.add_task(
                send_lead_email,
                email_cfg=email_cfg,
                lead_type=lead_info.get("type") if isinstance(lead_info, dict) else "unknown",
                lead_data=lead_info.get("data") if isinstance(lead_info, dict) else {},
                meta=getattr(lead, "meta", None),
            )
        logger.info(f"Email sent: {lead.id}, type: {lead_type}")

    await db.commit()
    return response


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "BBK Invest API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "chat_start": "/chat/start",
            "chat_restart": "/chat/restart",
            "chat_consent": "/chat/consent",
            "chat_message": "/chat/message",
        },
    }
