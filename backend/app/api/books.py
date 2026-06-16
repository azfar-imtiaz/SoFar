from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.db.postgres import get_session
from app.db.redis import get_redis
from app.db.models import Book, VectorizationJob
from app.schemas.books import BookResult, BookSearchResponse
from app.schemas.vectorization import VectorizationStatus
from app.services.book_search import search_google_books, fetch_google_book_by_id
from app.services.cache import get_cached, set_cached
from app.db.repositories import BookRepository
from app.db.qdrant import delete_by_book_id


router = APIRouter(prefix="/api/v1/books", tags=["books"])
SEARCH_CACHE_TTL = 600      # 10 minutes


@router.get("/search", response_model=BookSearchResponse)
async def search_books(
        q: str = Query(..., min_length=2, description="Search query"),
        redis: Redis = Depends(get_redis)
):
    cache_key = f"search:{q.lower().strip()}"

    cached_result = await get_cached(redis, cache_key)
    if cached_result:
        return BookSearchResponse(
            results=[BookResult(**r) for r in cached_result],
            total=len(cached_result),
            query=q
        )

    # search Google Books API
    results = await search_google_books(q)

    if not results:
        return BookSearchResponse(
            results=[],
            total=0,
            query=q
        )

    await set_cached(redis, cache_key, [r.model_dump() for r in results], ttl_seconds=SEARCH_CACHE_TTL)
    return BookSearchResponse(results=results, total=len(results), query=q)


@router.get("/vectorized", response_model=list[BookResult])
async def list_vectorized_books(
        session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(Book)
        .join(VectorizationJob, VectorizationJob.book_id == Book.id)
        .where(VectorizationJob.status == VectorizationStatus.complete)
        .distinct()
    )
    books = result.scalars().all()
    return [
        BookResult(
            id=b.id,
            google_volume_id=b.google_volume_id,
            title=b.title,
            author=b.author,
            thumbnail_url=b.cover_url,
            published_date=b.published_date,
            page_count=b.page_count,
        )
        for b in books
    ]


@router.get("/{book_id}", response_model=BookResult)
async def get_book(
        book_id: str,
        session: AsyncSession = Depends(get_session)
):
    book_repo = BookRepository(session)
    book = await book_repo.get_by_id(book_id)

    if not book:
        book = await book_repo.get_by_volume_id(book_id)
        if book:
            print("Book found by volume ID!")
    else:
        print("Book found by book ID!")

    if book:
        return BookResult(
            id=book.id,
            google_volume_id=book.google_volume_id,
            title=book.title,
            author=book.author,
            description=None,  # not stored in DB, only returned from search
            thumbnail_url=book.cover_url,
            published_date=book.published_date,
            page_count=book.page_count,
        )

    parsed = await fetch_google_book_by_id(book_id)
    if not parsed:
        raise HTTPException(status_code=404, detail="Book not found")

    return await book_repo.upsert(parsed)


@router.delete("/{book_id}", status_code=204)
async def delete_book(
        book_id: str,
        session: AsyncSession = Depends(get_session)
):
    book_repo = BookRepository(session)
    book = await book_repo.get_by_id(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    await delete_by_book_id(book_id)
    await book_repo.delete(book_id)
