from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

Role = Literal["user", "assistant", "system"]


def append_history(
    session_meta: Dict[str, Any],
    role: Role,
    text: str,
    *,
    max_turns: int = 12,
    max_chars: int = 4000,
) -> None:
    """Append message to session meta history with trimming."""
    if session_meta is None:
        return

    history: List[Dict[str, str]] = session_meta.get("history") or []
    history.append({"role": role, "text": (text or "").strip()})

    # trim by turns
    if max_turns and len(history) > max_turns:
        history = history[-max_turns:]

    # trim by chars (from the beginning)
    if max_chars:
        total = sum(len(x.get("text", "")) for x in history)
        while history and total > max_chars:
            removed = history.pop(0)
            total -= len(removed.get("text", ""))

    session_meta["history"] = history


def get_history(session_meta: Dict[str, Any]) -> List[Dict[str, str]]:
    if not session_meta:
        return []
    history = session_meta.get("history") or []
    # sanitize
    out = []
    for x in history:
        role = x.get("role")
        text = (x.get("text") or "").strip()
        if role in ("user", "assistant", "system") and text:
            out.append({"role": role, "text": text})
    return out
