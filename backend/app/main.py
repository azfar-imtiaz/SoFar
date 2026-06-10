from contextlib import asynccontextmanager

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import HTTPException, RequestValidationError

from app.config import settings
from app.middleware import RequestIDMiddleware
from app.exception_handlers import http_exception_handler, unhandled_exception_handler
from app.db.qdrant import ensure_collection
from app.api.health import router as health_router
from app.api.books import router as books_router
from app.api.vectorization import router as vectorization_router
from app.api.query import router as query_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    print(f"Starting SoFar RAG API [{settings.environment}]")
    app.state.arq_redis = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    await ensure_collection()
    yield
    # shutdown
    await app.state.arq_redis.aclose()
    print("Shutting down SoFar RAG API")


app = FastAPI(
    title="SoFar RAG API",
    version="0.1.0",
    lifespan=lifespan
)

# add middlewares
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# add exception handlers
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request, exc):
    return await http_exception_handler(request, exc)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return await http_exception_handler(request, HTTPException(status_code=422, detail=str(exc)))

@app.exception_handler(Exception)
async def custom_unhandled_exception_handler(request, exc):
    return await unhandled_exception_handler(request, exc)

app.include_router(health_router)
app.include_router(books_router)
app.include_router(vectorization_router)
app.include_router(query_router)
