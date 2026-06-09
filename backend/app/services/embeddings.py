from typing import List
from openai import AsyncOpenAI

from app.config import settings


MODEL = "text-embedding-3-small"
BATCH_SIZE = 100


async def embed_texts(texts: List[str]) -> List[List[float]]:
    """
    Embed a list of texts into vectors. This function batches requests to avoid hitting API rate limits.
    :param texts: List of texts to get embeddings for
    :return: List of vector embeddings for each text
    """
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    all_embeddings = []

    for i in range(0, len(texts), BATCH_SIZE):
        current_batch = texts[i: i + BATCH_SIZE]
        response = await client.embeddings.create(
            model=MODEL,
            input=current_batch
        )
        vectors = [item.embedding for item in response.data]
        all_embeddings.extend(vectors)

    return all_embeddings
