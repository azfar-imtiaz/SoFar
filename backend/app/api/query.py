from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.postgres import get_session
from app.db.repositories import BookRepository, JobRepository
from app.db.models import VectorizationStatus
from app.schemas.query import QueryRequest
from app.services.rag import rag_stream


router = APIRouter(prefix="/api/v1", tags=["query"])


@router.post("/query")
async def query_chapter(
        request: QueryRequest,
        session: AsyncSession = Depends(get_session),
):
    async def stream():
        async for chunk in rag_stream(
            book_id=book_id,
            chapter_number_limit=request.up_to_chapter,
            question=request.question,
            book_title=book.title
        ):
            yield chunk

    book_repo = BookRepository(session)
    job_repo = JobRepository(session)

    book_id = request.book_id
    # confirm that the book exists
    book = await book_repo.get_by_id(book_id)
    if not book:
        book = await book_repo.get_by_volume_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # confirm that the book has been vectorized
    job = await job_repo.get_latest_for_book(book_id)
    if not job or job.status != VectorizationStatus.complete:
        raise HTTPException(
            status_code=400,
            detail="Vectorization job not initiated or completed for this book yet."
        )

    if not job.chapter_count:
        raise HTTPException(
            status_code=400,
            detail=f"This book '{book.title}' has no chapters - was the vectorization successful?"
        )

    if job.chapter_count and request.up_to_chapter > job.chapter_count:
        raise HTTPException(
            status_code=400,
            detail=f"Chapter {request.up_to_chapter} does not exist in {book.title}. This book has {job.chapter_count} chapters."
        )

    return StreamingResponse(
        stream(),
        media_type="text/plain"
    )

