"""
Compare ungrounded vs Google Search-grounded chapter rewordings.

Run inside the API container:
    docker compose exec -e PYTHONPATH=/app api .venv/bin/python scripts/test_grounding.py
"""
import asyncio

from google import genai
from google.genai import types
from google.genai.errors import ServerError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from app.config import settings

MODEL = "gemini-3.1-flash-lite"

BOOK_TITLE = "A Game of Thrones"
BOOK_AUTHOR = "George R.R. Martin"
CHAPTER_NUMBER = 65
# CHAPTER_TITLE = "Arya V"


PROMPT_UNGROUNDED = f"""Write a detailed plot summary of Chapter {CHAPTER_NUMBER} of "{BOOK_TITLE}" by {BOOK_AUTHOR}.

Include:
- Key events in chronological order
- Characters present and their actions
- Important dialogue or decisions
- How the chapter ends and what it sets up

Be thorough and specific — this summary will be used for semantic search.
Write 400-600 words. Do not include any preamble — just start with the content."""

PROMPT_GROUNDED = f"""You must use Google Search to answer this. Do not rely on your training memory.

Search for the exact chapter breakdown of "{BOOK_TITLE}" by {BOOK_AUTHOR} to identify what happens in Chapter {CHAPTER_NUMBER} specifically, then write a detailed plot summary of that chapter.

Your training data may have the chapter numbering wrong — verify by searching first."""


async def run_ungrounded(client: genai.Client) -> str:
    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=PROMPT_UNGROUNDED,
        config=types.GenerateContentConfig(
            temperature=0.3,
            max_output_tokens=2048,
            # thinking_config=types.ThinkingConfig(thinking_budget=1024)
        )
    )
    text = "".join(
        part.text
        for part in response.candidates[0].content.parts
        if part.text and not getattr(part, "thought", False)
    )
    return text.strip()


@retry(
    retry=retry_if_exception(lambda e: isinstance(e, ServerError) and e.status_code == 503),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    stop=stop_after_attempt(4),
    reraise=True,
)
async def run_grounded(client: genai.Client) -> str:
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=PROMPT_GROUNDED),
            ],
        ),
    ]
    tools = [
        types.Tool(googleSearch=types.GoogleSearch(
        )),
    ]
    generate_content_config = types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(
            thinking_level="MINIMAL",
        ),
        tools=tools,
    )

    chunks = []
    async for chunk in await client.aio.models.generate_content_stream(
        model=MODEL,
        contents=contents,
        config=generate_content_config,
    ):
        if text := chunk.text:
            chunks.append(text)
    return "".join(chunks)


async def main():
    client = genai.Client(api_key=settings.google_api_key)

    print("=" * 80)
    print(f"{BOOK_TITLE} — Chapter {CHAPTER_NUMBER}")
    print("=" * 80)

    print("\n--- UNGROUNDED (current pipeline behaviour) ---\n")
    print(await run_ungrounded(client))

    print("\n" + "=" * 80)
    print("\n--- GROUNDED (Google Search) ---\n")
    print(await run_grounded(client))

    """
    
    if queries:
        print("\n--- Search queries issued by the model ---")
        for query in queries:
            print(f"  - {query}")
    else:
        print("No queries made by the model.")
    """


if __name__ == "__main__":
    asyncio.run(main())
