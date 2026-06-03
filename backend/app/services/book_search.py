import httpx
from typing import List, Dict, Optional

from app.config import settings
from app.schemas.books import BookResult


GOOGLE_BOOKS_URL = "https://www.googleapis.com/books/v1/volumes"


def _extract_isbn(industry_identifiers: List[Dict]) -> Optional[str]:
    """ISBN-13 is preferred over ISBN-10"""
    for id_type in ["ISBN-13", "ISBN-10"]:
        for item in industry_identifiers:
            if item.get("type") == id_type:
                return item.get("identifier")

    return None


def _parse_volume(volume: Dict) -> Optional[BookResult]:
    """
    Validate and parse a single Google Books volume into BookResult.
    Returns None if required field(s) are missing.
    """
    info = volume.get("volumeInfo", {})
    title = info.get("title")
    if not title:
        return None

    google_volume_id = volume.get("id", "")
    identifiers = info.get("industryIdentifiers", [])
    isbn = _extract_isbn(identifiers)

    book_id = isbn or google_volume_id

    authors = info.get("authors", [])
    image_links = info.get("imageLinks", {})

    # Google returns http thumbnail URLs — upgrade to https
    thumbnail = image_links.get("thumbnail", "")
    thumbnail = thumbnail.replace("http://", "https://")

    return BookResult(
        id=book_id,
        google_volume_id=google_volume_id,
        title=title,
        author=", ".join(authors) if authors else None,
        description=info.get("description"),
        thumbnail_url=thumbnail or None,
        published_date=info.get("publishedDate"),
        page_count=info.get("pageCount")
    )


async def search_google_books(query: str, max_results: int = 8) -> list[BookResult]:
    """Search Google Books using Google Books API and return parsed results"""
    params = {
        "q": query,
        "maxResults": max_results,
        "printType": "books",
        "fields": "items(id,volumeInfo(title,authors,description,imageLinks,industryIdentifiers,publishedDate,pageCount))",
    }

    if api_key := settings.google_books_api_key:
        params["key"] = api_key

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(GOOGLE_BOOKS_URL, params=params)
        response.raise_for_status()
        data = response.json()

    items = data.get("items", [])
    results = [_parse_volume(item) for item in items]
    return [r for r in results if r is not None]