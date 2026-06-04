from pydantic import BaseModel

from app.db.models import VectorizationStatus


class VectorizeResponse(BaseModel):
    job_id: str
    book_id: str
    status: VectorizationStatus
    message: str


class StatusResponse(BaseModel):
    book_id: str
    status: VectorizationStatus
    job_id: str | None = None
    chapter_count: int | None = None
    error_message: str | None = None