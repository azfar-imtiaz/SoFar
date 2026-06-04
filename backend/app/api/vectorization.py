import json
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.db.postgres import get_session
from app.db.redis import get_redis
from app.db.repositories import BookRepository, JobRepository
from app.db.models import VectorizationStatus
from app.schemas.vectorization import VectorizeResponse, StatusResponse

router = APIRouter(prefix="/api/v1/books", tags=["vectorization"])
STATUS_CACHE_TTL = 60   # 1 minute


@router.post("/{book_id}/vectorize", response_model=VectorizeResponse)
async def trigger_vectorization(
        book_id: str,
        request: Request,
        session: AsyncSession = Depends(get_session)
):
    book_repo = BookRepository(session)
    job_repo = JobRepository(session)

    # check that the book exists in Postgres first
    book = await book_repo.get_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # check for an existing job first
    existing_job = await job_repo.get_latest_for_book(book_id)
    if existing_job:
        job_status = existing_job.status
        if job_status == VectorizationStatus.complete:
            return VectorizeResponse(
                job_id=existing_job.id,
                book_id=book_id,
                status=VectorizationStatus.complete,
                message="Book already vectorized.",
            )
        if job_status == VectorizationStatus.processing or job_status == VectorizationStatus.pending:
            return VectorizeResponse(
                job_id=existing_job.id,
                book_id=book_id,
                status=job_status,
                message="Book vectorization in progress...",
            )

    # create a new job
    job = await job_repo.create(book_id=book_id)

    # enqueue ARQ task
    await request.app.state.arq_redis.enqueue_job(
        "vectorize_book",
        job_id=job.id,
        book_id=book_id,
        book_title=book.title,
        book_author=book.author,
    )

    return VectorizeResponse(
        job_id=job.id,
        book_id=book_id,
        status=VectorizationStatus.pending,
        message="Vectorization started."
    )


@router.get("/{book_id}/status", response_model=StatusResponse)
async def get_vectorization_status(
        book_id: str,
        session: AsyncSession = Depends(get_session),
        redis: Redis = Depends(get_redis)
):
    # check cache first
    cache_key = f"status:{book_id}"
    cached = await redis.get(cache_key)
    if cached:
        return StatusResponse(**json.loads(cached))

    job_repo = JobRepository(session)
    job = await job_repo.get_latest_for_book(book_id)

    if not job:
        response = VectorizeResponse(
            book_id=book_id,
            # TODO: This should be not_created or something instead
            status=VectorizationStatus.not_created,
        )
    else:
        response = VectorizeResponse(
            job_id=job.id,
            book_id=book_id,
            status=job.status,
            message=str(job.error_message)
        )

    # cache the result
    await redis.setex(cache_key, STATUS_CACHE_TTL, response.model_dump_json())
    return response