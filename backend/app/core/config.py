from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://bbkuser:bbkpass@db:5432/bbkinvest"

    
    # Telegram
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    
    # Yandex Cloud
    YANDEX_CLOUD_API_KEY: str = ""
    YANDEX_CLOUD_FOLDER_ID: str = ""
    YANDEX_CLOUD_MODEL_URI: str = ""  # Будет построен автоматически если пустой
    YANDEX_CLOUD_DEFAULT_MODEL: str = "yandexgpt-lite"  # Дефолтная модель
    
    # Application
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    
    # TTL for sessions and leads (in hours)
    SESSION_TTL_HOURS: int = 12
    LEAD_TTL_HOURS: int = 96

    # Admin tool
    ADMIN_API_KEY: str = "change-me-strong"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()

# Singleton settings object (used across the app)
settings = get_settings()
