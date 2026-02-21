from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Settings
from typing import Any, Optional
import json

from app.services.content_settings import DEFAULT_CONTENT

class SettingsRepository:
    """Repository for managing application settings in database"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get(self, key: str) -> Optional[Any]:
        """Get setting value by key"""
        result = await self.session.execute(
            select(Settings).where(Settings.key == key)
        )
        setting = result.scalar_one_or_none()
        return setting.value if setting else None
    
    async def set(self, key: str, value: Any) -> Settings:
        """Set or update setting value"""
        result = await self.session.execute(
            select(Settings).where(Settings.key == key)
        )
        setting = result.scalar_one_or_none()
        
        if setting:
            setting.value = value
        else:
            setting = Settings(key=key, value=value)
            self.session.add(setting)
        
        await self.session.flush()
        return setting
    
    async def get_all(self) -> dict:
        """Get all settings as dictionary"""
        result = await self.session.execute(select(Settings))
        settings = result.scalars().all()
        return {s.key: s.value for s in settings}
    
    async def ensure_defaults(self) -> None:
        """Ensure default settings exist"""
        defaults = self._get_defaults()
        
        for key, value in defaults.items():
            existing = await self.get(key)
            if existing is None:
                await self.set(key, value)
    
    def _get_defaults(self) -> dict:
        """Get default application settings"""
        return {
            "app": {
                "system_prompt": (
                    "Вы профессиональный консультант компании ББК Инвест. "
                    "Отвечайте вежливо и по делу. Отвечайте строго в рамках базы знаний компании. Никогда не здоровайся первым"
                    "Если ответа нет в базе знаний — вежливо сообщите об этом. Не здоровайся первым."
                ),
                "disclaimer_text": (
                    "Добро пожаловать в ББК Инвест. "
                    "Прежде чем мы начнем, ознакомьтесь с важной информацией."
                ),
                "consent_pd_url": "https://example.com/consent/pd",
                "consent_liability_url": "https://example.com/consent/liability",
                "llm": {"model": "yandexgpt", "temperature": 0.2},
                "dialogue_memory": {
                    "enabled": True,
                    "max_turns": 12,          # сколько последних реплик хранить/передавать
                    "max_chars": 4000,        # общий лимит по символам истории
                    "store_debug": False      # если нужно отладочно хранить extra (не включать в прод)
                },                
                "telegram_enabled": True,
            },

            # Минимальная защита от мусора/взлома. Значения будем настраивать через админку.
            "security": {
                "max_message_len": 200,
                "blocked_patterns": [
                    r"<\s*script",
                    r"\b(drop|truncate|alter)\s+table\b",
                    r"\bunion\s+select\b",
                    r"\{\{|\}\}|\$\{|`",
                ],
                "reply_too_long": "Сообщение слишком длинное. Пожалуйста, сократите до {max_len} символов.",
                "reply_blocked": "Не удалось обработать сообщение. Пожалуйста, переформулируйте без спецсимволов.",
            },

            # База знаний (MVP): FAQ по сценариям. Позже можно заменить на RAG/pgvector.
            "kb": {
                "loan_phys": [
                    {
                        "q": "Какие займы доступны физическим лицам?",
                        "keywords": ["займ", "физ", "под залог", "недвиж", "авто"],
                        "a": (
                            "Для физических лиц доступны займы под залог автомобиля или недвижимости. "
                            "Чтобы сориентировать по условиям, уточню сумму, цель и тип обеспечения."
                        ),
                    }
                ],
                "loan_business": [
                    {
                        "q": "Какие займы доступны бизнесу?",
                        "keywords": ["бизнес", "ип", "ооо", "заем", "обеспечение"],
                        "a": (
                            "Для бизнеса доступны займы под обеспечение: недвижимость, оборудование/транспорт, "
                            "а также права ИС (патенты, товарные знаки). "
                            "Чтобы подобрать условия, уточню сумму, цель и обеспечение."
                        ),
                    }
                ],
                "invest": [
                    {
                        "q": "Как работает инвестирование?",
                        "keywords": ["инвест", "доход", "срок", "горизонт"],
                        "a": (
                            "Инвестиционные предложения подбираются под сумму и горизонт. "
                            "Напишите сумму и на сколько месяцев планируете — сориентирую по вариантам и помогу оформить заявку."
                        ),
                    }
                ],
            },
            "content": DEFAULT_CONTENT,
        }