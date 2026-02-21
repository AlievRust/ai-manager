from typing import Any, Dict, Optional
from fastapi import Request
import re


def extract_tracking(request: Request) -> Dict[str, Any]:
    qp = request.query_params

    utm = {}
    for k in ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"):
        v = qp.get(k)
        if v:
            utm[k] = v

    source = qp.get("source") or utm.get("utm_source") or "direct"

    referrer = request.headers.get("referer") or ""
    user_agent = request.headers.get("user-agent") or ""

    xff = request.headers.get("x-forwarded-for")
    if xff:
        ip = xff.split(",")[0].strip()
    else:
        ip = request.client.host if request.client else ""

    return {
        "source": source,
        "utm": utm,
        "referrer": referrer,
        "user_agent": user_agent,
        "ip": ip,
        "landing_url": str(request.url),
    }


def normalize_phone(raw: str | None) -> Optional[str]:
    if not raw:
        return None

    digits = re.sub(r"\D", "", raw)

    if len(digits) == 10:
        digits = "7" + digits

    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]

    return digits if digits else None
