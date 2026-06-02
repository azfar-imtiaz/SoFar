from redis.asyncio import Redis, ConnectionPool

from app.config import settings


pool = ConnectionPool.from_url(
    settings.redis_url,
    max_connections=20,
    decode_responses=True
)


def get_redis() -> Redis:
    return Redis(connection_pool=pool)


async def check_redis() -> bool:
    try:
        client = get_redis()
        await client.ping()
        return True
    except Exception:
        return False