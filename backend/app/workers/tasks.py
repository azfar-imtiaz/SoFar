import asyncio

from app.schemas.vectorization import VectorizationStatus
from app.db.postgres import AsyncSessionLocal
from app.db.redis import get_redis
from app.db.repositories import JobRepository
from app.services.vectorization import run_vectorization_pipeline


async def vectorize_book(ctx: dict, job_id: str, book_id: str, book_title: str, book_author: str):
    await _vectorize_book_async(job_id, book_id, book_title, book_author)


async def _update_job_status(
    job_id: str,
    book_id: str,
    status: str,
    chapter_count: int = None,
    error_message: str = None,
):
    async with AsyncSessionLocal() as session:
        job_repo = JobRepository(session)
        match VectorizationStatus(status):
            case VectorizationStatus.pending:
                pass
            case VectorizationStatus.processing:
                await job_repo.set_processing(job_id)
            case VectorizationStatus.complete:
                await job_repo.set_complete(job_id, chapter_count=chapter_count)
            case VectorizationStatus.failed:
                await job_repo.set_failed(job_id, error_message=error_message)

    redis = get_redis()
    await redis.delete(f"status:{book_id}")
    await redis.aclose()


async def _vectorize_book_async(job_id: str, book_id: str, book_title: str, book_author: str):
    try:
        await _update_job_status(job_id, book_id, "processing")

        chapter_count = await run_vectorization_pipeline(
            book_id=book_id,
            book_title=book_title,
            author_name=book_author
        )

        await _update_job_status(job_id, book_id, "complete", chapter_count=chapter_count)

    except Exception as e:
        await _update_job_status(job_id, book_id, "failed", error_message=str(e))
        raise
