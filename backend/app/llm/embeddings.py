"""YandexGPT Embeddings client for RAG"""
import asyncio
import random
import time
import httpx
import logging
from typing import List#, Optional
from app.core.config import get_settings
from app.rag.constants import EMBEDDING_DIM, EMBEDDINGS_CONCURRENCY


logger = logging.getLogger(__name__)


class YandexEmbeddingsClient:
    """Client for Yandex Cloud Text Embeddings API"""
    
    def __init__(self, api_key: str, folder_id: str, model_uri: str = None):
        self.api_key = api_key
        self.folder_id = folder_id
        self.model_uri = model_uri or f"emb://{folder_id}/text-search-doc/latest"
        self.base_url = "https://llm.api.cloud.yandex.net/foundationModels/v1"
    
    async def embed_texts(self, texts: List[str], model: str = None) -> List[List[float]]:
        """
        Get embeddings for a list of texts (safe mode: one request per text).
        We run requests concurrently with a semaphore to avoid rate limits.
        """
        if not texts:
            return []

        model_uri = model or self.model_uri

        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json",
        }

        sem = asyncio.Semaphore(EMBEDDINGS_CONCURRENCY)
        # ---- RPS throttle (важно!)
        # Yandex embeddings rate limit в логе: allowed 10 requests/sec
        # Semaphore НЕ ограничивает RPS, поэтому добавляем минимальный интервал между запросами.
        rate_lock = asyncio.Lock()
        last_request_ts = 0.0
        min_interval_sec = 0.12  # ~8.3 rps (безопасно ниже 10 rps)

        async def _embed_one(client: httpx.AsyncClient, t: str) -> List[float]:
            t = (t or "").strip()
            if not t:
                # Пустые тексты не эмбеддим — возвращаем “нулевой” результат
                return []

            payload = {
                "modelUri": model_uri,
                # Важно: у Yandex embeddings поле `text` — это СТРОКА
                "text": t,
            }

            max_retries = 6
            attempt = 0
            while True:
                attempt += 1

                # Ограничиваем параллелизм + RPS
                async with sem:
                    # RPS limiter: гарантируем min_interval между стартами запросов
                    async with rate_lock:
                        nonlocal last_request_ts
                        now = time.monotonic()
                        wait = (last_request_ts + min_interval_sec) - now
                        if wait > 0:
                            await asyncio.sleep(wait)
                        last_request_ts = time.monotonic()

                    response = await client.post(
                        f"{self.base_url}/textEmbedding",
                        json=payload,
                        headers=headers,
                    )
                if response.status_code == 200:
                    result = response.json()
                    embedding = result.get("embedding")
                    if not embedding:
                        raise Exception("Unexpected response format from embeddings API: no 'embedding'")
                    if len(embedding) != EMBEDDING_DIM:
                        raise ValueError(
                            f"Unexpected embedding dim={len(embedding)} (expected {EMBEDDING_DIM})"
                        )
                    return embedding

                # Retry on 429 / transient 5xx
                if response.status_code in (429, 500, 502, 503, 504) and attempt <= max_retries:
                    retry_after = response.headers.get("Retry-After")
                    if retry_after:
                        try:
                            delay = float(retry_after)
                        except ValueError:
                            delay = 0.8
                    else:
                        # exponential backoff with jitter
                        delay = min(8.0, 0.5 * (2 ** (attempt - 1)))
                        delay *= (0.7 + random.random() * 0.6)  # jitter 0.7..1.3

                    logger.warning(
                        "Embeddings API %s (attempt %s/%s). sleep %.2fs. body=%s",
                        response.status_code, attempt, max_retries, delay, response.text[:250],
                    )
                    await asyncio.sleep(delay)
                    continue

                logger.error(f"Yandex Embeddings API error: {response.status_code} {response.text}")
                raise Exception(f"Embeddings API returned {response.status_code}")

        async with httpx.AsyncClient(timeout=60.0) as client:
            # Параллелим запросы, но с ограничением sem
            embeddings = await asyncio.gather(*[_embed_one(client, t) for t in texts])

        return embeddings

    
    async def embed_text(self, text: str, model: str = None) -> List[float]:
        """
        Get embedding for a single text
        
        Args:
            text: Text string to embed
            model: Optional model override
            
        Returns:
            Embedding vector as list of floats
        """
        result = await self.embed_texts([text], model)
        return result[0] if result and result[0] else []


def get_embeddings_client(api_key: str = None, folder_id: str = None, model_uri: str = None):
    """
    Factory function to get embeddings client
    
    Args:
        api_key: Yandex Cloud API key (optional, uses env if not provided)
        folder_id: Yandex Cloud folder ID (optional, uses env if not provided)
        model_uri: Optional model URI override
        
    Returns:
        YandexEmbeddingsClient instance
    """
    settings = get_settings()
    
    api_key = api_key or getattr(settings, 'YANDEX_CLOUD_API_KEY', None)
    folder_id = folder_id or getattr(settings, 'YANDEX_CLOUD_FOLDER_ID', None)
    
    if not api_key or not folder_id:
        logger.warning("Missing Yandex Cloud credentials for embeddings")
        raise ValueError("YANDEX_CLOUD_API_KEY and YANDEX_CLOUD_FOLDER_ID are required for embeddings")
    
    return YandexEmbeddingsClient(api_key=api_key, folder_id=folder_id, model_uri=model_uri)