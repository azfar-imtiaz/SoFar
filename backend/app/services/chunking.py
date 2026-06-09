import tiktoken
from typing import List


CHUNK_SIZE = 500                # tokens per chunk
CHUNK_OVERLAP = 50              # number of overlapping tokens between consecutive chunks
ENCODING = "cl100k_base"        # this is the encoding used by text-embedding-3-small


def chunk_text(text: str) -> List[str]:
    """Split text into overlapping chunks. Returns a list of text chunks for the given text."""
    encoding = tiktoken.get_encoding(ENCODING)
    tokens = encoding.encode(text)

    chunks = []
    start = 0

    while start < len(tokens):
        end = min(start + CHUNK_SIZE, len(tokens))
        tokens_chunk = tokens[start: end]
        chunks.append(encoding.decode(tokens_chunk))
        if end == len(tokens):
            break
        start += CHUNK_SIZE - CHUNK_OVERLAP

    return chunks