import json
from typing import Dict, List

from redis.asyncio import Redis


async def get_cached(redis: Redis, key: str) -> Dict | List | None:
    value = await redis.get(key)
    if value:
        return json.loads(value)
    return None


async def set_cached(redis: Redis, key: str, value: Dict | List, ttl_seconds: int) -> None:
    await redis.setex(key, ttl_seconds, json.dumps(value))