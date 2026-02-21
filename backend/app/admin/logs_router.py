from __future__ import annotations

import os
import re
from collections import deque
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from app.admin.auth import require_admin

router = APIRouter(prefix="/admin/logs", tags=["admin-logs"])

# --- Masking ---
# Оставляем первые N символов, остальное скрываем
KEEP = int(os.getenv("LOG_MASK_KEEP", "6"))

def _mask_value(v: str, keep: int = KEEP) -> str:
    if not v:
        return v
    v = v.strip()
    if len(v) <= keep:
        return v[0:1] + "***"
    return v[:keep] + "***"

# 1) Telegram bot token in URL: /bot<token>/sendMessage
#    token формат часто: 123456:ABC...
_re_tg_bot = re.compile(r"(https?://api\.telegram\.org/bot)([^/\s]+)", re.IGNORECASE)

# 2) Authorization header-like: "Authorization: Api-Key XXX" / "Bearer XXX"
_re_auth = re.compile(r"(?i)(Authorization:\s*)(Api-Key|Bearer)\s+([A-Za-z0-9\.\-_:=]+)")

# 3) Generic keys in text: apiKey=..., token=..., secret=..., password=...
_re_kv = re.compile(r"(?i)\b(api[_-]?key|token|secret|password)\b(\s*[:=]\s*)([^\s,;]+)")

def mask_secrets(line: str) -> str:
    # Telegram token in URL
    line = _re_tg_bot.sub(lambda m: m.group(1) + _mask_value(m.group(2)), line)

    # Authorization header
    line = _re_auth.sub(lambda m: m.group(1) + m.group(2) + " " + _mask_value(m.group(3)), line)

    # key=value patterns
    line = _re_kv.sub(lambda m: m.group(1) + m.group(2) + _mask_value(m.group(3)), line)

    return line


def tail_file(path: str, lines: int) -> list[str]:
    dq: deque[str] = deque(maxlen=lines)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for ln in f:
            dq.append(ln.rstrip("\n"))
    return list(dq)


@router.get("", dependencies=[Depends(require_admin)], response_class=PlainTextResponse)
def get_logs(
    lines: int = Query(200, ge=10, le=2000),
    q: Optional[str] = Query(None, description="Substring filter (case-insensitive)"),
):
    """
    Returns last N lines from app log file (sanitized).
    """
    log_file = os.getenv("APP_LOG_FILE", "/var/log/bbkinvest/app.log")
    if not os.path.exists(log_file):
        return PlainTextResponse(f"Log file not found: {log_file}\n", status_code=404)

    raw = tail_file(log_file, lines=lines)

    if q:
        q_low = q.lower()
        raw = [ln for ln in raw if q_low in ln.lower()]

    safe = [mask_secrets(ln) for ln in raw]
    return "\n".join(safe) + "\n"
