import asyncio
import smtplib
import ssl
from email.message import EmailMessage
from typing import Any, Dict, Optional


def _render_subject(tpl: str, lead_type: str) -> str:
    tpl = (tpl or "").strip() or "Новая заявка: {{type}}"
    return tpl.replace("{{type}}", lead_type)


def _format_lead_body(lead_type: str, lead_data: Dict[str, Any], meta: Optional[Dict[str, Any]] = None) -> str:
    meta = meta or {}
    lines = []
    lines.append(f"Тип заявки: {lead_type}")
    lines.append("")
    lines.append("Данные клиента:")
    for k, v in (lead_data or {}).items():
        if v in (None, "", [], {}):
            continue
        lines.append(f"- {k}: {v}")
    lines.append("")
    if meta:
        lines.append("Трекинг/мета:")
        for k, v in meta.items():
            if v in (None, "", [], {}):
                continue
            lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("— BBK Invest AI Consultant")
    return "\n".join(lines)


def _send_smtp(
    *,
    host: str,
    port: int,
    username: str,
    password: str,
    use_ssl: bool,
    use_starttls: bool,
    from_email: str,
    to_email: str,
    subject: str,
    body: str,
) -> None:
    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    if use_ssl:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(host=host, port=port, context=context, timeout=20) as s:
            if username:
                s.login(username, password)
            s.send_message(msg)
        return

    with smtplib.SMTP(host=host, port=port, timeout=20) as s:
        s.ehlo()
        if use_starttls:
            context = ssl.create_default_context()
            s.starttls(context=context)
            s.ehlo()
        if username:
            s.login(username, password)
        s.send_message(msg)


async def send_lead_email(
    *,
    email_cfg: Dict[str, Any],
    lead_type: str,
    lead_data: Dict[str, Any],
    meta: Optional[Dict[str, Any]] = None,
) -> None:
    """
    email_cfg example:
    {
      enabled: bool,
      host: str, port: int,
      username: str, password: str,
      use_ssl: bool, use_starttls: bool,
      from_email: str, to_email: str,
      subject_tpl: str
    }
    """
    if not email_cfg or not bool(email_cfg.get("enabled")):
        return

    host = (email_cfg.get("host") or "").strip()
    to_email = (email_cfg.get("to_email") or "").strip()
    from_email = (email_cfg.get("from_email") or "").strip()
    if not host or not to_email or not from_email:
        # silently skip (MVP): misconfigured
        return

    port = int(email_cfg.get("port") or 587)
    username = (email_cfg.get("username") or "").strip()
    password = (email_cfg.get("password") or "")
    use_ssl = bool(email_cfg.get("use_ssl"))
    use_starttls = bool(email_cfg.get("use_starttls", True))

    subject = _render_subject(email_cfg.get("subject_tpl") or "", lead_type)
    body = _format_lead_body(lead_type, lead_data, meta=meta)

    await asyncio.to_thread(
        _send_smtp,
        host=host,
        port=port,
        username=username,
        password=password,
        use_ssl=use_ssl,
        use_starttls=use_starttls,
        from_email=from_email,
        to_email=to_email,
        subject=subject,
        body=body,
    )
