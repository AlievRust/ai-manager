import httpx
import asyncio
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class TelegramService:
    """Service for sending messages to Telegram"""
    
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
    
    async def send_message(self, text: str, parse_mode: Optional[str] = None) -> bool:
        """Send message to Telegram with retries"""
        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram bot token or chat_id not configured")
            return False
        
        max_retries = 3
        timeout = httpx.Timeout(10.0)
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    payload = {
                        "chat_id": self.chat_id,
                        "text": text
                    }
                    
                    if parse_mode:
                        payload["parse_mode"] = parse_mode
                    
                    response = await client.post(
                        f"{self.base_url}/sendMessage",
                        json=payload
                    )
                    
                    response.raise_for_status()
                    logger.info(f"Telegram message sent successfully: {response.status_code}")
                    return True
                    
            except httpx.HTTPStatusError as e:
                logger.error(f"Telegram API error (attempt {attempt + 1}): {e.response.status_code}")
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)
                    
            except Exception as e:
                logger.error(f"Telegram request error (attempt {attempt + 1}): {e}")
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)
        
        return False
    
    def format_lead_message(self, lead_type: str, data: Dict[str, Any]) -> str:
        """Format lead data according to strict Telegram format specification"""
        
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        
        if lead_type == "loan_phys":
            return f"""Новая заявка:
Имя: {data.get('name', '')}
Тип: Заемщик (физлицо)
Залог: {data.get('collateral', '')}
Сумма: {data.get('amount', '')}
Цель займа: {data.get('purpose', '')}
Телефон: {data.get('phone', '')}

Отправлено: {timestamp}"""
        
        elif lead_type == "loan_business":
            return f"""Новая заявка:
Имя: {data.get('name', '')}
Тип: Заемщик (бизнес)
Сумма: {data.get('amount', '')}
Обеспечение: {data.get('collateral', '')}
Цель займа: {data.get('purpose', '')}
Телефон: {data.get('phone', '')}

Отправлено: {timestamp}"""
        
        elif lead_type == "invest":
            return f"""Новая заявка:
Имя: {data.get('name', '')}
Тип: Инвестор
Сумма для инвестирования: {data.get('amount', '')}
Горизонт инвестирования: {data.get('horizon', '')} мес.
Цель: {data.get('purpose', '')}
Телефон: {data.get('phone', '')}

Отправлено: {timestamp}"""
        
        else:
            # Fallback format
            return f"""Лид ({lead_type}):
Данные: {data}

Отправлено: {timestamp}"""


def get_telegram_service(bot_token: str, chat_id: str) -> Optional[TelegramService]:
    """Factory function to get Telegram service"""
    if bot_token and chat_id:
        return TelegramService(bot_token, chat_id)
    return None