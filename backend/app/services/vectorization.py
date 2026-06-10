import asyncio
import uuid
from typing import List, Tuple

from qdrant_client.models import PointStruct

from app.services.llm import get_chapter_count, get_chapter_rewording
from app.services.embeddings import embed_texts
from app.services.chunking import chunk_text
from app.db.qdrant import upsert as upsert_into_qdrant


async def run_vectorization_pipeline(book_id: str, book_title: str, author_name: str) -> int:
    """
    Runs the full vectorization pipeline for a given book.
    :param book_id: ID of the book
    :param book_title: Title of the book
    :param author_name: Author of the book
    :return: chapter_count
    """

    # get chapter count
    print(f"[{book_title}] - Fetching chapter count...")
    chapter_count = await get_chapter_count(book_title, author_name)
    print(f"[{book_title}] - Chapter count: {chapter_count}")

    # get chapter rewordings in parallel, capped at 10 concurrent requests to avoid rate limiting
    print(f"[{book_title}] - Fetching chapter rewordings in parallel...")
    semaphore = asyncio.Semaphore(10)

    async def get_rewording_with_semaphore(chapter_num: int) -> str:
        async with semaphore:
            return await get_chapter_rewording(book_title, author_name, chapter_num)

    rewording_tasks = [
        get_rewording_with_semaphore(chapter_num)
        for chapter_num in range(1, chapter_count + 1)
    ]
    reworded_chapters = await asyncio.gather(*rewording_tasks)
    print(f"[{book_title}] - All chapter rewordings fetched.")

    # chunk all chapter rewordings. This will build a flat list of (chapter_number, chunk_index, chunk_text) tuples
    print(f"[{book_title}] - Chunking all chapter rewordings...")
    all_chunks: List[Tuple[int, int, str]] = []
    for chapter_num, reworded_chapter in enumerate(reworded_chapters, start=1):
        chunks = chunk_text(reworded_chapter)
        for chunk_index, chunk in enumerate(chunks):
            all_chunks.append((chapter_num, chunk_index, chunk))

    print(f"[{book_title}] - Total chunks to embed: {len(all_chunks)}.")

    # embed all chunks
    print(f"[{book_title}] - Generating embeddings...")
    texts = [chunk for _, _, chunk in all_chunks]
    vectors = await embed_texts(texts)
    print(f"[{book_title}] - Embeddings generated.")

    # upsert into Qdrant
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vector,
            payload={
                "book_id": book_id,
                "book_title": book_title,
                "chapter_number": chapter_num,
                "chunk_index": chunk_index,
                "text": chunked_text,
            }
        )
        for (chapter_num, chunk_index, chunked_text), vector in zip(all_chunks, vectors)
    ]
    await upsert_into_qdrant(points)
    print(f"[{book_title}] - {len(points)} points upserted into Qdrant.")

    return chapter_count
