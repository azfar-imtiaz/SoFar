from typing import List

from pydantic import BaseModel

class BookResult(BaseModel):
    """A single Book result from Google Books search."""
    id: str                     # ISBN-13 preferred, falls back to Google volume ID
    google_volume_id: str
    title: str
    author: str | None = None
    description: str | None = None
    thumbnail_url: str | None = None
    published_date: str | None = None
    page_count: int | None = None


class BookSearchResponse(BaseModel):
    results: List[BookResult]
    total: int
    query: str