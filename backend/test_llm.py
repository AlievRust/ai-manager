"""Тестовый скрипт для проверки YandexGPT интеграции"""
import asyncio
import sys
from app.llm.client import get_llm_client
from app.core.config import get_settings

async def test_llm():
    print("=== Тестирование YandexGPT интеграции ===\n")
    
    settings = get_settings()
    
    print(f"API Key: {'✓ Установлен' if settings.YANDEX_CLOUD_API_KEY else '✗ Не указан'}")
    print(f"Folder ID: {'✓ Установлен' if settings.YANDEX_CLOUD_FOLDER_ID else '✗ Не указан'}")
    print(f"Model URI: {settings.YANDEX_CLOUD_MODEL_URI or 'Автоматически'}")
    print(f"Default Model: {getattr(settings, 'YANDEX_CLOUD_DEFAULT_MODEL', 'yandexgpt-lite')}\n")
    
    # Get LLM client
    client = get_llm_client()
    client_type = client.__class__.__name__
    print(f"Используется клиент: {client_type}\n")
    
    # Test prompt
    test_message = "Расскажи кратко о займах для физических лиц"
    print(f"Тестовый запрос: '{test_message}'\n")
    
    response = await client.chat(
        messages=[{"role": "user", "content": test_message}],
        system_prompt="Вы профессиональный финансовый консультант компании ББК Инвест. Отвечайте кратко и по делу."
    )
    
    print(f"Ответ LLM:\n{response}")
    
    return response

if __name__ == "__main__":
    try:
        result = asyncio.run(test_llm())
        if result:
            print("\n✅ Тест успешно пройден!")
        else:
            print("\n❌ Ошибка: не получен ответ от LLM")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)