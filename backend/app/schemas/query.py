from pydantic import BaseModel


class QueryRequest(BaseModel):
    book_id: str
    up_to_chapter: int
    question: str


class QueryResponse(BaseModel):
    """Used only for non-streaming responses and error cases."""
    answer: str
    book_id: str
    chapter_number: int
    question: str
    chunks_used: int        # tracks how many Qdrant chunks were used as context