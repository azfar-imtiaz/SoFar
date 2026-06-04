from enum import Enum
from pydantic import BaseModel


class VectorizationStatus(str, Enum):
    not_created = "not_created"
    pending = "pending"
    processing = "processing"
    complete = "complete"
    failed = "failed"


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