from __future__ import annotations

import re


_RE_EMAIL = re.compile(r'([A-Za-z0-9._%+\-]{1,64})@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})')
_RE_PHONE = re.compile(r'(\+?\d[\d\s\-\(\)]{8,}\d)')  # грубо: "похоже на телефон"


def mask_email(s: str) -> str:
    def repl(m: re.Match) -> str:
        left = m.group(1)
        domain = m.group(2)
        if len(left) <= 2:
            masked = left[0] + "*"
        else:
            masked = left[0] + "*" * (len(left) - 2) + left[-1]
        return f"{masked}@{domain}"
    return _RE_EMAIL.sub(repl, s or "")


def mask_phone_like(s: str) -> str:
    def repl(m: re.Match) -> str:
        raw = re.sub(r"\D", "", m.group(1))
        if len(raw) < 10:
            return m.group(1)
        # показываем: +7***123-**-**
        tail = raw[-4:]
        return f"+***{tail[:2]}**{tail[2:]}"
    return _RE_PHONE.sub(repl, s or "")


def redact_text(s: str) -> str:
    s = s or ""
    s = mask_email(s)
    s = mask_phone_like(s)
    return s
