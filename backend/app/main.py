from contextlib import asynccontextmanager

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.qdrant import ensure_collection
from app.api.health import router as health_router
from app.api.books import router as books_router
from app.api.vectorization import router as vectorization_router
from app.api.query import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- startup ---
    print(f"Starting SoFar RAG API [{settings.environment}]")
    app.state.arq_redis = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    await ensure_collection()
    yield
    # --- shutdown ---
    await app.state.arq_redis.aclose()
    print("Shutting down SoFar RAG API")


app = FastAPI(
    title="SoFar RAG API",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(books_router)
app.include_router(vectorization_router)
app.include_router(query_router)
