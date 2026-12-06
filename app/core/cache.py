"""Optional Redis cache for LLM replies.

The same provider + model + messages + settings returns the cached reply instead
of paying for another API call. If REDIS_URL is unset or Redis is down, the cache
is skipped and calls go straight to the provider.
"""
import hashlib
import json
from typing import Any, Optional

from redis import asyncio as aioredis
from redis.exceptions import RedisError

from app.core.config import settings
from app.utils.logger import logger


class LLMCache:
    def __init__(self) -> None:
        self._client: Optional[aioredis.Redis] = None

    async def connect(self, url: Optional[str] = None) -> None:
        url = url or settings.REDIS_URL
        if not url:
            logger.info("REDIS_URL not set: LLM cache disabled")
            return
        try:
            client = aioredis.from_url(url, decode_responses=True)
            await client.ping()
            self._client = client
            logger.info("LLM cache connected to Redis")
        except (RedisError, OSError) as exc:
            logger.warning(f"Redis unavailable, LLM cache disabled: {exc}")

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    @staticmethod
    def make_key(payload: dict) -> str:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        return "llm:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def get(self, key: str) -> Optional[Any]:
        if not self._client:
            return None
        try:
            value = await self._client.get(key)
            return json.loads(value) if value else None
        except RedisError:
            return None

    async def set(self, key: str, value: Any) -> None:
        if not self._client:
            return
        try:
            await self._client.set(key, json.dumps(value), ex=settings.LLM_CACHE_TTL_SECONDS)
        except RedisError:
            pass


llm_cache = LLMCache()
