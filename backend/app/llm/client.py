from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import httpx
import asyncio
import json
import logging
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class LLMClient(ABC):
    """Abstract interface for LLM clients"""
    
    @abstractmethod
    async def chat(self, 
                   messages: List[Dict[str, str]], 
                   system_prompt: str = "",
                   model: str = "yandexgpt",
                   temperature: float = 0.2) -> str:
        """Send chat request and return response text"""
        pass


class MockLLMClient(LLMClient):
    """Mock LLM client for testing/development - returns template responses"""
    
    def __init__(self):
        self.call_count = 0
    
    async def chat(self, 
                   messages: List[Dict[str, str]], 
                   system_prompt: str = "",
                   model: str = "yandexgpt",
                   temperature: float = 0.2) -> str:
        
        self.call_count += 1
        last_message = messages[-1]['content'] if messages else ""
        
        # Simple mock responses based on context
        responses = {
            "продукт": "Мы предлагаем следующие продукты: займы для физлиц под залог недвижимости, займы для бизнеса и инвестиционные программы под проценты.",
            "инвест": "Инвестиционные программы в ББК Инвест обеспечивают доходность от 15% до 25% годовых с гарантированным возвратом средств.",
            "займ": "Наши займы предоставляются под залог недвижимости с процентной ставкой от 18% годовых. Рассмотрение заявки занимает 1-2 дня.",
            "физлицо": "Для физических лиц мы предлагаем займы под залог недвижимости на сумму от 500 000 до 10 000 000 рублей.",
            "бизнес": "Для бизнеса доступны займы на развитие, пополнение оборотных средств и приобретение оборудования под залог недвижимости.",
            "default": "Спасибо за ваш вопрос. Я здесь, чтобы помочь вам подобрать оптимальное финансовое решение."
        }
        
        # Find matching keyword in last message
        last_lower = last_message.lower()
        for keyword, response in responses.items():
            if keyword in last_lower:
                return response
        
        return responses["default"]


class YandexGPTClient(LLMClient):
    """YandexGPT client implementation"""
    
    def __init__(self, api_key: str, folder_id: str, model_uri: str):
        self.api_key = api_key
        self.folder_id = folder_id
        self.model_uri = model_uri
        self.base_url = "https://llm.api.cloud.yandex.net/foundationModels/v1"
    
    async def chat(self, 
                   messages: List[Dict[str, str]], 
                   system_prompt: str = "",
                   model: str = "yandexgpt",
                   temperature: float = 0.2) -> str:
        
        # Prepare messages format for YandexGPT
        formatted_messages = []
        if system_prompt:
            formatted_messages.append({
                "role": "system",
                "text": system_prompt
            })
        
        for msg in messages:
            formatted_messages.append({
                "role": msg.get("role", "user"),
                "text": msg.get("content", "")
            })
        
        payload = {
            "modelUri": self.model_uri,
            "completionOptions": {
                "stream": False,
                "temperature": temperature,
                "maxTokens": 350
            },
            "messages": formatted_messages
        }
        
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/completion",
                    json=payload,
                    headers=headers
                )
                #response.raise_for_status()
                if response.status_code != 200:
                    logger.error(f"YandexGPT API error: {response.status_code} {response.text}")
                    return None  # или вернуть fallback_text
                result = response.json()
                
                # Extract text from response
                if "result" in result and "alternatives" in result["result"]:
                    return result["result"]["alternatives"][0]["message"]["text"]
                
                return "Извините, произошла ошибка при обработке запроса."
                
            except httpx.HTTPStatusError as e:
                logger.error(f"YandexGPT API HTTPStatusError: {e.response.status_code}")
                return None
            except Exception as e:
                logger.error(f"YandexGPT request error: {e}")
                return None


# старый вариант (использует реквизиты только из .env)
def get_llm_client() -> LLMClient:
    """Factory function to get appropriate LLM client"""
    settings = get_settings()
    
    # Use YandexGPT when API key is provided
    if settings.YANDEX_CLOUD_API_KEY and settings.YANDEX_CLOUD_FOLDER_ID:
        model_uri = settings.YANDEX_CLOUD_MODEL_URI
        
        if not model_uri:
            # Build model_uri from folder_id and default model
            default_model = getattr(settings, 'YANDEX_CLOUD_DEFAULT_MODEL', 'yandexgpt')
            model_uri = f"gpt://{settings.YANDEX_CLOUD_FOLDER_ID}/{default_model}"
        
        logger.info(f"Using YandexGPT client with model: {model_uri}")
        return YandexGPTClient(
            api_key=settings.YANDEX_CLOUD_API_KEY,
            folder_id=settings.YANDEX_CLOUD_FOLDER_ID,
            model_uri=model_uri
        )
    
    logger.warning("Using MockLLMClient - no Yandex Cloud API credentials provided")
    return MockLLMClient()

def get_llm_client_from_settings(settings_data: dict) -> LLMClient:
    svc = (settings_data or {}).get("service") or {}
    llm = svc.get("llm") or {}

    if not bool(llm.get("enabled", True)):
        logger.info("LLM disabled by service settings")
        return MockLLMClient()

    # provider guard (на будущее)
    provider = (llm.get("provider") or "yandex").lower()
    if provider not in ("yandex", "yandexgpt"):
        logger.info(f"LLM provider '{provider}' not supported, using MockLLMClient")
        return MockLLMClient()

    env = get_settings()

    # --- merge: DB overrides env, but env can fill gaps ---
    api_key = llm.get("yandex_api_key") or getattr(env, "YANDEX_CLOUD_API_KEY", None)
    folder_id = llm.get("yandex_folder_id") or getattr(env, "YANDEX_CLOUD_FOLDER_ID", None)

        # Prefer explicit uri; otherwise build from folder+model
    model_uri = llm.get("yandex_model_uri") or getattr(env, "YANDEX_CLOUD_MODEL_URI", None)
    model_name = llm.get("yandex_model") or llm.get("yandex_default_model") or getattr(env, "YANDEX_CLOUD_DEFAULT_MODEL", None)
    if (not model_uri) and folder_id and model_name:
        model_uri = f"gpt://{folder_id}/{model_name}"

    # If admin stored short model name like "yandexgpt-lite" -> expand to full gpt://
    if model_uri and isinstance(model_uri, str) and not model_uri.startswith("gpt://"):
        if folder_id:
            model_uri = f"gpt://{folder_id}/{model_uri}"
        # если folder_id нет — оставим как есть; ниже это приведёт к fallback/mask

    # If still no model_uri, build it from folder_id + default model
    if not model_uri and folder_id:
        default_model = (
            llm.get("yandex_default_model")
            or getattr(env, "YANDEX_CLOUD_DEFAULT_MODEL", None)
            or "yandexgpt"
        )
        model_uri = f"gpt://{folder_id}/{default_model}"

    # final decision
    if api_key and folder_id and model_uri:
        logger.info(f"Using YandexGPT client with model: {model_uri}")
        return YandexGPTClient(api_key=api_key, folder_id=folder_id, model_uri=model_uri)

    # If anything critical missing -> Mock (and log why, without secrets)
    logger.warning(
        "LLM settings incomplete (need api_key, folder_id, model_uri). "
        f"api_key={'yes' if bool(api_key) else 'no'}, "
        f"folder_id={'yes' if bool(folder_id) else 'no'}, "
        f"model_uri={'yes' if bool(model_uri) else 'no'} -> using MockLLMClient"
    )
    return MockLLMClient()