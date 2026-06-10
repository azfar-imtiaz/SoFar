from collections.abc import AsyncGenerator
from typing import List

from qdrant_client.models import Filter, FieldCondition, MatchValue

from app.db.qdrant import retrieve_relevant_chunks
from app.services.embeddings import embed_texts
from app.services.llm import stream_answer


TOP_K = 5


async def retrieve_chunks(book_id: str, chapter_number_limit: int, question: str) -> List[str]:
    """
    Embed the question and retrieve the top-K most relevant chunks from Qdrant, filtered to the specific book
    and chapter.
    """
    # embed question
    vectors = await embed_texts([question])
    question_vector = vectors[0]

    # search qdrant for relevant chunks
    results = await retrieve_relevant_chunks(book_id, chapter_number_limit, question_vector, top_k=TOP_K)

    return results


async def rag_stream(
        book_id: str,
        chapter_number_limit: int,
        question: str,
        book_title: str
) -> AsyncGenerator[str, None]:
    """Full RAG pipeline - yields text chunks as they arrive from Gemini API."""

    chunks = await retrieve_chunks(book_id, chapter_number_limit, question)

    if not chunks:
        yield f"No relevant content found for this question in {book_title}."
        return

    context = "\n\n---\n\n".join(chunks)

    async for text_chunk in stream_answer(
        book_title=book_title,
        chapter_number_limit=chapter_number_limit,
        context=context,
        question=question
    ):
        yield text_chunk