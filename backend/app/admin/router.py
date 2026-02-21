from __future__ import annotations

from typing import Any, Dict
from fastapi import APIRouter, Depends, Body, Query, HTTPException
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from datetime import datetime
from copy import deepcopy

from app.admin.auth import require_admin
from app.db import get_db
from app.repo.settings_repo import SettingsRepository
from app.services.content_settings import with_defaults, deep_merge
from app.repo.kb_repo import KBRepository
from app.repo.admin_leads_repo import AdminLeadsRepository
from app.repo.admin_sessions_repo import AdminSessionsRepository
from app.repo.chat_message_repo import ChatMessageRepository
from app.utils.redact import redact_text

from app.admin.templates.texts import TEXTS_HTML
from app.admin.templates.faq import FAQ_HTML
from app.admin.templates.leads import LEADS_HTML
from app.admin.templates.service import SERVICE_HTML
from app.admin.templates.sessions import SESSIONS_HTML
from app.admin.templates.widget import WIDGET_HTML
from app.admin.templates.rag import RAG_HTML

router = APIRouter(prefix="/admin", tags=["admin"])


def _validate_content(payload: Dict[str, Any]) -> None:
    # минимальные проверки, чтобы не сломать UI/чат
    disc = payload.get("disclaimer", {})
    if not isinstance(disc, dict):
        raise ValueError("disclaimer must be an object")

    consent = disc.get("consent", {})
    if consent and not isinstance(consent, dict):
        raise ValueError("disclaimer.consent must be an object")

    items = consent.get("items", [])
    if items and not isinstance(items, list):
        raise ValueError("disclaimer.consent.items must be an array")

    # проверим что есть pd и liability
    ids = {i.get("id") for i in items if isinstance(i, dict)}
    if items and not {"pd", "liability"}.issubset(ids):
        raise ValueError("consent.items must contain ids: pd and liability")

    # questions structure
    questions = payload.get("questions", {})
    if questions and not isinstance(questions, dict):
        raise ValueError("questions must be an object")


def _admin_layout(title: str, active: str, body_html: str) -> str:
    def nav_link(path: str, name: str, key: str) -> str:
        cls = "nav-active" if key == active else "nav"
        return f'<a class="{cls}" href="{path}">{name}</a>'

    return f"""
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{title}</title>
  <style>
    body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;}}
    .top{{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}}
    .brand{{font-weight:800;font-size:18px}}
    .nav, .nav-active{{display:inline-block;padding:8px 12px;border-radius:10px;border:1px solid #ddd;text-decoration:none;color:#111}}
    .nav-active{{border-color:#111;background:#111;color:#fff}}
    .card{{border:1px solid #ddd;border-radius:12px;padding:16px;margin:12px 0;}}
    label{{display:block;font-weight:600;margin:10px 0 6px}}
    input[type="text"], textarea, select{{width:100%;box-sizing:border-box;border:1px solid #ccc;border-radius:10px;padding:10px;font-size:14px}}
    textarea{{min-height:80px;resize:vertical}}
    .muted{{color:#666;font-size:13px}}
    .row{{display:flex;gap:16px;flex-wrap:wrap}}
    .btn{{display:inline-block;border:1px solid #111;border-radius:10px;padding:10px 14px;background:#111;color:#fff;cursor:pointer}}
    .btn2{{border:1px solid #111;border-radius:10px;padding:8px 10px;background:#fff;color:#111;cursor:pointer}}
    .btnDanger{{border:1px solid #b00020;color:#b00020;background:#fff}}
    .ok{{color:#0a7a2f}}
    .err{{color:#b00020;white-space:pre-wrap}}
    hr{{border:none;border-top:1px solid #eee;margin:16px 0}}
    .grid2{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
    @media (max-width:900px){{ .grid2{{grid-template-columns:1fr}} }}
    .tiny{{font-size:12px;color:#888}}
    .pill{{display:inline-block;border:1px solid #ddd;border-radius:999px;padding:2px 10px;font-size:12px;color:#666}}
    .faq-item{{border:1px solid #eee;border-radius:12px;padding:12px;margin:10px 0}}
    .faq-actions{{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}}
  </style>
</head>
<body>
  <div class="top">
    <div class="brand">BBK Invest — Admin</div>
    <div class="row" style="gap:8px">
      {nav_link("/admin/ui", "Главная", "home")}
      {nav_link("/admin/ui/service", "Служебные", "service")}
      {nav_link("/admin/ui/texts", "Тексты", "texts")}
      {nav_link("/admin/ui/faq", "FAQ", "faq")}
      {nav_link("/admin/ui/rag", "RAG (База знаний)", "rag")}
      {nav_link("/admin/ui/leads", "Заявки", "leads")}
      {nav_link("/admin/ui/sessions", "Диалоги", "sessions")}
      {nav_link("/admin/ui/widget", "Тест виджета", "widget")}
    </div>
  </div>

  {body_html}

</body>
</html>
"""

def _mask_secret(value: str | None) -> str | None:
    if not value:
        return None
    return "********"  # фиксированная маска, не по длине

def _sanitize_service_for_response(service: dict) -> dict:
    """Возвращаем сервисные настройки, но секреты маскируем."""
    s = deepcopy(service or {})
    tg = s.get("telegram") or {}
    llm = s.get("llm") or {}
    email = s.get("email") or {}


    if "bot_token" in tg:
        tg["bot_token"] = _mask_secret(tg.get("bot_token"))
    if "yandex_api_key" in llm:
        llm["yandex_api_key"] = _mask_secret(llm.get("yandex_api_key"))
    if "password" in email:
        email["password"] = _mask_secret(email.get("password"))        

    s["telegram"] = tg
    s["llm"] = llm
    s["email"] = email
    return s

def _merge_service_update(old: dict, new: dict) -> dict:
    """
    Серверная логика:
    - если секретное поле пришло пустым/None/"********" => НЕ меняем
    - иначе обновляем
    """
    old = deepcopy(old or {})
    new = deepcopy(new or {})

    old.setdefault("telegram", {})
    old.setdefault("llm", {})
    old.setdefault("email", {})
    old.setdefault("chat_logs", {})

    new_chat_logs = new.get("chat_logs") or {}
    for k in ("enabled", "retention_days", "run_hour_utc"):
        if k in new_chat_logs and new_chat_logs[k] is not None:
            old["chat_logs"][k] = new_chat_logs[k]
    new_tg = new.get("telegram") or {}
    new_llm = new.get("llm") or {}
    new_email = new.get("email") or {}


    # обычные поля
    for k in ("enabled", "chat_id"):
        if k in new_tg:
            old["telegram"][k] = new_tg[k]
    for k in ("enabled", "provider", "yandex_folder_id", "yandex_model"):
        if k in new_llm:
            old["llm"][k] = new_llm[k]
    
    # auto-build model_uri from folder + model
    folder_id = old["llm"].get("yandex_folder_id")
    model_name = old["llm"].get("yandex_model") or "yandexgpt"
    if folder_id and model_name:
        old["llm"]["yandex_model_uri"] = f"gpt://{folder_id}/{model_name}"

    # email обычные поля
    for k in (
        "enabled",
        "host",
        "port",
        "username",
        "use_ssl",
        "use_starttls",
        "from_email",
        "to_email",
        "subject_tpl",
    ):
        if k in new_email:
            old["email"][k] = new_email[k]           

    # секреты: bot_token, yandex_api_key
    bt = new_tg.get("bot_token")
    if bt and bt != "********":
        old["telegram"]["bot_token"] = bt  # обновили
    # иначе оставили старое

    ak = new_llm.get("yandex_api_key")
    if ak and ak != "********":
        old["llm"]["yandex_api_key"] = ak

    # email secret: password
    pw = new_email.get("password")
    if pw and pw != "********":
        old["email"]["password"] = pw        

    return old

@router.get("/content", dependencies=[Depends(require_admin)])
async def get_content(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    repo = SettingsRepository(db)
    raw = await repo.get("content")
    return with_defaults(raw)

@router.put("/content", dependencies=[Depends(require_admin)])
async def put_content(
    payload: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    repo = SettingsRepository(db)
    try:
        _validate_content(payload)
    except ValueError as e:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail=str(e))

    await repo.set("content", payload)
    await db.commit()
    return with_defaults(payload)


@router.patch("/content", dependencies=[Depends(require_admin)])
async def patch_content(
    payload: Dict[str, Any] = Body(...),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    repo = SettingsRepository(db)
    current = await repo.get("content") or {}
    merged = deep_merge(current, payload)
    await repo.set("content", merged)
    await db.commit()
    return with_defaults(merged)

@router.get("/service", dependencies=[Depends(require_admin)])
async def admin_get_service(db: AsyncSession = Depends(get_db)):
    settings_repo = SettingsRepository(db)
    all_settings = await settings_repo.get_all()
    current = all_settings.get("service") or {}

    # если сервис пустой — вернём дефолтную структуру, чтобы UI заполнился
    if not current:
        current = {
            "telegram": {
                "enabled": True,
                "bot_token": None,
                "chat_id": None
            },
            "llm": {
                "enabled": True,
                "provider": "yandex",
                "yandex_api_key": None,
                "yandex_folder_id": None,
                "yandex_model_uri": None,
                "yandex_model": "yandexgpt", # NEW
                "yandex_model_uri": None, #храним но руками не вводит
            },
            "email": {
                "enabled": False,
                "host": "",
                "port": 587,
                "username": "",
                "password": "",
                "use_ssl": False,
                "use_starttls": True,
                "from_email": "",
                "to_email": "",
                "subject_tpl": "Новая заявка: {{type}}",
            },
            "chat_logs": {
                "enabled": True,
                "retention_days": 30,
                "run_hour_utc": 3
            },
        }

    return _sanitize_service_for_response(current)


@router.put("/service", dependencies=[Depends(require_admin)])
async def admin_put_service(
    payload: dict = Body(...),
    db: AsyncSession = Depends(get_db),
):
    settings_repo = SettingsRepository(db)
    all_settings = await settings_repo.get_all()
    current = all_settings.get("service") or {}

    merged = _merge_service_update(current, payload)

    # --- ВАЖНО ---
    # Здесь запись в settings по ключу "service".
    # В проекте уже есть рабочий /admin/content => значит где-то есть метод set/upsert.
    # Ниже — универсальный вариант: пробуем разные методы.
    if hasattr(settings_repo, "set"):
        await settings_repo.set("service", merged)
    elif hasattr(settings_repo, "upsert"):
        await settings_repo.upsert("service", merged)
    elif hasattr(settings_repo, "put"):
        await settings_repo.put("service", merged)
    else:
        # если вдруг нет — значит нужно допатчить SettingsRepository (см. блок 1.2 ниже)
        raise RuntimeError("SettingsRepository missing set/upsert method for saving")

    await db.commit()
    return _sanitize_service_for_response(merged)


@router.get("/kb", dependencies=[Depends(require_admin)])
async def list_kb(
    db: AsyncSession = Depends(get_db),
    query: str | None = Query(default=None),
    enabled: bool | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    try:
      repo = KBRepository(db)
      items = await repo.list(query=query, enabled=enabled, limit=limit, offset=offset)
      return {
          "items": [
              {
                  "id": str(x.id),
                  "question": x.question,
                  "answer": x.answer,
                  "enabled": x.enabled,
                  "updated_at": x.updated_at.isoformat() if x.updated_at else None,
              }
              for x in items
          ]
      }
    except Exception as e:
      raise HTTPException(status_code=500, detail=str(e))

@router.post("/kb", dependencies=[Depends(require_admin)])
async def create_kb(payload: Dict[str, Any], db: AsyncSession = Depends(get_db)):
    q = (payload.get("question") or "").strip()
    a = (payload.get("answer") or "").strip()
    enabled = bool(payload.get("enabled", True))
    if not q or not a:
        raise HTTPException(status_code=400, detail="question and answer are required")
    repo = KBRepository(db)
    item = await repo.create(question=q, answer=a, enabled=enabled)
    await db.commit()
    return {"id": str(item.id)}

@router.put("/kb/{item_id}", dependencies=[Depends(require_admin)])
async def update_kb(item_id: UUID, payload: Dict[str, Any], db: AsyncSession = Depends(get_db)):
    repo = KBRepository(db)
    item = await repo.update(
        item_id,
        question=payload.get("question"),
        answer=payload.get("answer"),
        enabled=payload.get("enabled"),
    )
    if not item:
        raise HTTPException(status_code=404, detail="not found")
    await db.commit()
    return {"ok": True}

@router.delete("/kb/{item_id}", dependencies=[Depends(require_admin)])
async def delete_kb(item_id: UUID, db: AsyncSession = Depends(get_db)):
    repo = KBRepository(db)
    ok = await repo.delete(item_id)
    if not ok:
        raise HTTPException(status_code=404, detail="not found")
    await db.commit()
    return {"ok": True}

@router.get("/ui", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_home() -> HTMLResponse:
    body = """
<div class="card">
  <h1>Админка</h1>
  <p class="muted">Выберите раздел сверху.</p>
  <ul>
    <li><b>Служебные</b> — настройка тг, токенов, LLM.</li>
    <li><b>Тексты</b> — дисклеймер, согласия, вопросы анкеты, системные сообщения.</li>
    <li><b>FAQ</b> — база вопросов-ответов для консультации (вся целиком попадает в запрос LLM).</li>
    <li><b>RAG (База знаний)</b> — база знаний для векторного поиска, подходит для объёмных документов и описаний.</li>
    <li><b>Заявки</b> — резерв под таблицу лидов/сессий.</li>
    <li><b>Диалоги</b> — логи всех диалогов.</li>
    <li><b>Тест виджета</b> — мини-стенд для проверки UX без внешнего сайта.</li>
  </ul>
</div>
"""
    return HTMLResponse(_admin_layout("BBK Admin — Главная", "home", body))

@router.get("/ui/texts", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_texts() -> HTMLResponse:
    html = TEXTS_HTML
    return HTMLResponse(_admin_layout("BBK Admin — Тексты", "texts", html))

@router.get("/ui/faq", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_faq() -> HTMLResponse:
    html = FAQ_HTML
    return HTMLResponse(_admin_layout("BBK Admin — FAQ", "faq", html))


@router.get("/ui/leads", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_leads() -> HTMLResponse:
    html = LEADS_HTML
    return HTMLResponse(_admin_layout("BBK Admin — Заявки", "leads", html))

@router.get("/ui/widget", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_widget() -> HTMLResponse:
    html = WIDGET_HTML
    return HTMLResponse(_admin_layout("BBK Admin — Тест виджета", "widget", html))

@router.get("/ui/rag", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_rag() -> HTMLResponse:
    html = RAG_HTML
    return HTMLResponse(_admin_layout("BBK Admin — RAG", "rag", html))

@router.get("/ui/sessions", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def ui_sessions() -> HTMLResponse:
    html = SESSIONS_HTML
    return HTMLResponse(_admin_layout("Диалоги", "sessions", html))



@router.get("/leads", dependencies=[Depends(require_admin)])
async def admin_list_leads(
    db: AsyncSession = Depends(get_db),
    query: str | None = Query(default=None),
    lead_type: str | None = Query(default=None),
    source: str | None = Query(default=None),
    telegram_sent: bool | None = Query(default=None),
    date_from: str | None = Query(default=None),  # ISO: 2026-02-01 or 2026-02-01T00:00:00
    date_to: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    def parse_dt(s: str | None) -> datetime | None:
        if not s:
            return None
        # поддержим "YYYY-MM-DD"
        if len(s) == 10:
            return datetime.fromisoformat(s + "T00:00:00")
        return datetime.fromisoformat(s)

    repo = AdminLeadsRepository(db)
    items, total = await repo.list(
        query=query,
        lead_type=lead_type,
        source=source,
        telegram_sent=telegram_sent,
        date_from=parse_dt(date_from),
        date_to=parse_dt(date_to),
        limit=limit,
        offset=offset,
    )

    def safe_json(x):
        # Lead.data/meta/utm — JSON, уже сериализуемые
        return x if x is not None else None

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "id": str(x.id),
                "created_at": x.created_at.isoformat() if x.created_at else None,
                "lead_type": x.lead_type,
                "phone": (x.data or {}).get("phone"),
                "phone_norm": x.phone_norm,
                "name": (x.data or {}).get("name"),
                "amount": (x.data or {}).get("amount"),
                "source": x.source,
                "utm": safe_json(x.utm),
                "telegram_sent": bool(x.telegram_sent),
                "telegram_error": x.telegram_error,
                "status": x.status,
            }
            for x in items
        ],
    }

@router.delete("/leads/{lead_id}", dependencies=[Depends(require_admin)])
async def admin_delete_lead(lead_id: str, db: AsyncSession = Depends(get_db)):
    repo = AdminLeadsRepository(db)
    ok = await repo.delete(lead_id)
    if not ok:
        raise HTTPException(status_code=404, detail="not found")
    await db.commit()
    return {"ok": True}

@router.get("/leads/{lead_id}", dependencies=[Depends(require_admin)])
async def admin_get_lead(lead_id: str, db: AsyncSession = Depends(get_db)):
    repo = AdminLeadsRepository(db)
    item = await repo.get(lead_id)
    if not item:
        raise HTTPException(status_code=404, detail="not found")

    return {
        "id": str(item.id),
        "session_id": str(item.session_id) if item.session_id else None,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "lead_type": item.lead_type,
        "data": item.data,
        "meta": item.meta,
        "source": item.source,
        "utm": item.utm,
        "phone_norm": item.phone_norm,
        "status": item.status,
        "telegram_sent": bool(item.telegram_sent),
        "telegram_error": item.telegram_error,
    }

@router.get("/ui/service", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def admin_ui_service() -> HTMLResponse:
    html = SERVICE_HTML
    return HTMLResponse(_admin_layout("BBK Admin — Служебные", "service", html))

@router.get("/ui/sessions/{session_id}", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
async def ui_session_detail(session_id: str) -> HTMLResponse:
    body = f"""
<div class="card">
  <div class="top">
    <div>
      <h1 style="margin:0">Диалог</h1>
      <div class="muted">{session_id}</div>
    </div>
    <div class="row">
      <a class="btn" href="/admin/ui/sessions">← Назад</a>
    </div>
  </div>

  <div id="meta" class="muted" style="margin:10px 0"></div>
  <div id="log" class="card" style="white-space:pre-wrap"></div>
</div>

<script>
function esc(s){{
  return (s||"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
}}
async function load(){{
  const r = await fetch("/admin/sessions/{session_id}", {{headers: {{"X-Admin":"1"}}}});
  const data = await r.json();

  const s = data.session || {{}};
  document.getElementById("meta").innerText =
    `state=${{s.state||""}}, user_type=${{s.user_type||""}}, client_type=${{s.client_type||""}}, created=${{(s.created_at||"").slice(0,19).replace("T"," ")}}`;

  const msgs = data.messages || [];
  let out = "";
  for(const m of msgs){{
    const ts = (m.created_at||"").slice(0,19).replace("T"," ");
    out += `[${{ts}}] ${{m.role}}${{m.state ? " ("+m.state+")" : ""}}: ${{m.text}}\\n\\n`;
  }}
  document.getElementById("log").innerHTML = esc(out);
}}
load();
</script>
"""
    return HTMLResponse(_admin_layout("Диалог", "sessions", body))

@router.get("/sessions", dependencies=[Depends(require_admin)])
async def list_sessions(
    only_without_lead: bool = Query(True),
    state: str | None = Query(None),
    user_type: str | None = Query(None),
    client_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    repo = AdminSessionsRepository(db)
    items, total = await repo.list(
        only_without_lead=only_without_lead,
        state=state,
        user_type=user_type,
        client_type=client_type,
        limit=limit,
        offset=offset,
    )

    # redact last_text for safety
    for it in items:
        it["last_text"] = redact_text(it.get("last_text") or "")

    return {"ok": True, "items": items, "total": total}

@router.get("/sessions/{session_id}", dependencies=[Depends(require_admin)])
async def get_session_detail(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    srepo = AdminSessionsRepository(db)
    session = await srepo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="session not found")

    mrepo = ChatMessageRepository(db)
    msgs = await mrepo.list_by_session(session_id=session_id, limit=800, offset=0, asc=True)

    return {
        "ok": True,
        "session": {
            "id": session.id,
            "state": session.state,
            "user_type": session.user_type,
            "client_type": session.client_type,
            "created_at": session.created_at.isoformat() if session.created_at else None,
        },
        "messages": [
            {
                "role": m.role,
                "text": redact_text(m.text),
                "state": m.state,
                "event_type": m.event_type,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in msgs
        ],
    }