from typing import List
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

from app.config import settings


COLLECTION_NAME = "book_chapters"
VECTOR_SIZE = 1536


def get_qdrant_client() -> AsyncQdrantClient:
    return AsyncQdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key or None
    )


async def ensure_collection() -> None:
    client = get_qdrant_client()
    existing_collections = await client.get_collections()
    names = [c.name for c in existing_collections.collections]

    if COLLECTION_NAME not in names:
        await client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(
                size=VECTOR_SIZE,
                distance=Distance.COSINE
            )
        )
        print(f"Created Qdrant collection: {COLLECTION_NAME}")
    else:
        print(f"Qdrant collection already exists: {COLLECTION_NAME}")

    await client.close()


async def upsert(points: List[PointStruct]):
    client = get_qdrant_client()
    try:
        await client.upsert(
            collection_name=COLLECTION_NAME,
            points=points
        )
    finally:
        await client.close()


async def check_qdrant() -> bool:
    try:
        client = get_qdrant_client()
        await client.get_collections()
        await client.close()
        return True
    except Exception:
        return False