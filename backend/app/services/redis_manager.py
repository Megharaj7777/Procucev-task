import os
import json
import logging
from typing import Optional, Any
import asyncio

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

class RedisManager:
    def __init__(self, url: str = REDIS_URL):
        self.url = url
        self.client = None
        self.is_connected = False
        # In-memory fallback if Redis is not running
        self._memory_cache = {}
        self._memory_queues = {}

    async def connect(self):
        try:
            import redis.asyncio as aioredis
            self.client = aioredis.from_url(
                self.url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2
            )
            # Test ping
            await self.client.ping()
            self.is_connected = True
            logger.info("Connected to Redis successfully.")
        except Exception as e:
            logger.warning(f"Redis not reachable at {self.url} ({e}). Falling back to In-Memory Cache & Queue.")
            self.is_connected = False
            self.client = None

    async def close(self):
        if self.client and self.is_connected:
            await self.client.close()

    # --- Caching API ---

    async def get_cache(self, key: str) -> Optional[Any]:
        if self.is_connected and self.client:
            try:
                val = await self.client.get(key)
                return json.loads(val) if val else None
            except Exception as e:
                logger.error(f"Redis get error: {e}")
        return self._memory_cache.get(key)

    async def set_cache(self, key: str, value: Any, ttl: int = 60):
        val_str = json.dumps(value)
        if self.is_connected and self.client:
            try:
                await self.client.set(key, val_str, ex=ttl)
                return
            except Exception as e:
                logger.error(f"Redis set error: {e}")
        self._memory_cache[key] = value

    async def delete_cache(self, key: str):
        if self.is_connected and self.client:
            try:
                await self.client.delete(key)
            except Exception as e:
                logger.error(f"Redis delete error: {e}")
        self._memory_cache.pop(key, None)

    async def invalidate_pattern(self, pattern: str):
        if self.is_connected and self.client:
            try:
                keys = await self.client.keys(pattern)
                if keys:
                    await self.client.delete(*keys)
            except Exception as e:
                logger.error(f"Redis invalidate pattern error: {e}")
        # Clear in-memory keys matching prefix
        prefix = pattern.replace("*", "")
        to_del = [k for k in self._memory_cache.keys() if k.startswith(prefix)]
        for k in to_del:
            self._memory_cache.pop(k, None)

    # --- Event & Job Queue API ---

    async def enqueue_job(self, queue_name: str, job_data: dict):
        payload = json.dumps(job_data)
        if self.is_connected and self.client:
            try:
                await self.client.rpush(queue_name, payload)
                return
            except Exception as e:
                logger.error(f"Redis enqueue error: {e}")
        
        if queue_name not in self._memory_queues:
            self._memory_queues[queue_name] = []
        self._memory_queues[queue_name].append(job_data)

    async def dequeue_job(self, queue_name: str, timeout: int = 1) -> Optional[dict]:
        if self.is_connected and self.client:
            try:
                res = await self.client.blpop(queue_name, timeout=timeout)
                if res:
                    _, data = res
                    return json.loads(data)
                return None
            except Exception as e:
                logger.error(f"Redis dequeue error: {e}")

        q = self._memory_queues.get(queue_name, [])
        if q:
            return q.pop(0)
        return None

# Singleton instance
redis_manager = RedisManager()
