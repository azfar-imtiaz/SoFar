from typing import Optional
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from app.db.models import Book, VectorizationJob, VectorizationStatus


class BookRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, book_id: str) -> Optional[Book]:
        result = await self.session.execute(
            select(Book).where(Book.id == book_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, book_data: dict) -> Book:
        smt = (
            insert(Book)
            .values(**book_data)
            .on_conflict_do_update(
                index_elements=["id"],
                set_={
                    "title": book_data.get("title"),
                    "author": book_data.get("author"),
                    "cover_url": book_data.get("cover_url"),
                    "page_count": book_data.get("page_count"),
                    "published_date": book_data.get("published_date")
                }
            )
        )
        await self.session.execute(smt)
        await self.session.commit()
        return await self.get_by_id(book_data["id"])


class JobRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, job_id: str) -> Optional[VectorizationJob]:
        result = await self.session.execute(
            select(VectorizationJob).where(VectorizationJob.id == job_id)
        )
        return result.scalar_one_or_none()

    async def get_latest_for_book(self, book_id: str) -> Optional[VectorizationJob]:
        result = await self.session.execute(
            select(VectorizationJob)
            .where(VectorizationJob.id == book_id)
            .order_by(VectorizationJob.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create(self, book_id: str) -> VectorizationJob:
        job = VectorizationJob(book_id=book_id)
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)
        return job

    async def set_processing(self, job_id: str) -> None:
        job = await self.get_by_id(job_id)
        if job:
            job.status = VectorizationStatus.processing
            job.started_at = datetime.now(timezone.utc)
            await self.session.commit()

    async def set_complete(self, job_id: str, chapter_count: int) -> None:
        job = await self.get_by_id(job_id)
        if job:
            job.status = VectorizationStatus.complete
            job.chapter_count = chapter_count
            job.completed_at = datetime.now(timezone.utc)
            await self.session.commit()

    async def set_failed(self, job_id: str, error_message: str) -> None:
        job = await self.get_by_id(job_id)
        if job:
            job.status = VectorizationStatus.failed
            job.error_message = error_message
            job.completed_at = datetime.now(timezone.utc)
            await self.session.commit()
