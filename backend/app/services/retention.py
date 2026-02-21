from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from app.db import async_session_maker
from app.repo.settings_repo import SettingsRepository

logger = logging.getLogger(__name__)

DEFAULT_RETENTION_DAYS = 90
DEFAULT_RUN_HOUR_UTC = 3  # каждый день в 17:00 UTC


async def cleanup_chat_messages_once(retention_days: int = DEFAULT_RETENTION_DAYS) -> int:
    """Удаляет chat_messages старше retention_days. Возвращает кол-во удалённых строк (если доступно)."""
    retention_days = max(1, int(retention_days))

    stmt = text(
        """
        DELETE FROM chat_messages
        WHERE created_at < (now() - (:days * interval '1 day'))
        """
    )

    async with async_session_maker() as db:
        res = await db.execute(stmt, {"days": int(retention_days)})
        await db.commit()
        try:
            return int(res.rowcount or 0)
        except Exception:
            return 0


async def retention_loop() -> None:
    """
    Раз в сутки чистит chat_messages.
    Берёт настройки из settings.key="service":
      service.chat_logs.enabled: bool (default True)
      service.chat_logs.retention_days: int (default 30)
      service.chat_logs.run_hour_utc: int 0..23 (default 3)
    """
    while True:
        enabled = True
        retention_days = DEFAULT_RETENTION_DAYS
        run_hour = DEFAULT_RUN_HOUR_UTC

        # 1) читаем настройки без рестартов
        try:
            async with async_session_maker() as db:
                repo = SettingsRepository(db)
                all_settings = await repo.get_all()
                svc = (all_settings.get("service") or {})
                chat_logs = (svc.get("chat_logs") or {})

                enabled = bool(chat_logs.get("enabled", True))
                retention_days = int(chat_logs.get("retention_days", DEFAULT_RETENTION_DAYS))
                run_hour = int(chat_logs.get("run_hour_utc", DEFAULT_RUN_HOUR_UTC))
                run_hour = max(0, min(23, run_hour))
        except Exception as e:
            logger.warning(f"Retention: failed to read settings, using defaults: {e}")

        # 2) ждём до следующего запуска (UTC)
        now = datetime.now(timezone.utc)

        next_run = now.replace(hour=run_hour, minute=0, second=0, microsecond=0)
        if next_run <= now:
            next_run = next_run + timedelta(days=1)

        await asyncio.sleep((next_run - now).total_seconds())

        # 3) выполняем очистку
        if not enabled:
            logger.info("Retention: chat_logs disabled, skipping cleanup")
            continue

        try:
            deleted = await cleanup_chat_messages_once(retention_days=retention_days)
            logger.info(f"Retention: chat_messages cleanup done, deleted={deleted}, days={retention_days}")
        except Exception as e:
            logger.error(f"Retention: cleanup failed: {e}")
