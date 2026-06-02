from fastapi import APIRouter

from app.db.postgres import check_postgres
from app.db.redis import check_redis
from app.db.qdrant import check_qdrant

router = APIRouter()


@router.get("/health")
async def health():
    postgres_ok = await check_postgres()
    redis_ok = await check_redis()
    qdrant_ok = await check_qdrant()

    all_ok = all([postgres_ok, redis_ok, qdrant_ok])

    return {
        "status": "ok" if all_ok else "degraded",
        "services": {
            "postgres": "ok" if postgres_ok else "error",
            "redis": "ok" if redis_ok else "error",
            "qdrant": "ok" if qdrant_ok else "error"
        }
    }