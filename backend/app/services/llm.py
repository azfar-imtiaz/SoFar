import re
import json
from google import genai
from google.genai import types
from collections.abc import AsyncGenerator

from app.config import settings


MODEL = "gemini-3.1-flash-lite"


async def get_chapter_count(title: str, author: str) -> int:
    """Query Gemini model to determine and return how many chapters a book has."""
    client = genai.Client(api_key=settings.google_api_key)

    prompt = f"""How many chapters does the book {title} by author {author} have?

Reply with ONLY a JSON object in this exact format, nothing else: {{"chapter_count": <number>}}

If the book does not have numbered chapters (e.g. it uses parts or sections), 
return the total number of major divisions instead.
"""
    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            max_output_tokens=128,
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        )
    )

    text = response.text.strip()

    # strip markdown fences if present
    text = re.sub(r"```(?:json)?|```", "", text).strip()

    try:
        data = json.loads(text)
        return int(data["chapter_count"])
    except (json.decoder.JSONDecodeError, KeyError, ValueError) as e:
        raise ValueError(f"Failed to get chapter counts in {title} by {author}: '{text}'") from e


async def get_chapter_rewording(title: str, author: str, chapter_number: int) -> str:
    """
    Query Gemini model for a detailed reworking of a single chapter.
    Returns a 400-600 word summary.
    :param title: Title of the book
    :param author: Author of the book
    :param chapter_number: Chapter number of the book to get reworking for
    :return: Reworded account of the chapter
    """
    # TODO: Modify this prompt to get more detailed summaries

    # TODO: Make this prompt more generic to cater to books that aren't stories. Or perhaps design separate prompts for
    #   genres like self-help books? Would require identifying the genre a given book belongs to. Perhaps Google Books
    #   API can help with that?
    client = genai.Client(api_key=settings.google_api_key)

    # NOTE: This is the old implementation that relies entirely on the parametric memory of the LLM and
    # therefore hallucinates
    """
    prompt = f'''Write a detailed plot summary of Chapter {chapter_number} in the book "{title}" by {author}.
    
Include the following:
- Key events in chronological order
- Characters present, and their actions
- Important dialogue or decisions
- How the chapter ends and what it sets up

Be thorough and specific - this summary will be used for semantic search.
Write 400-600 words. Do not include any preamble like "Chapter {chapter_number} Summary:" - just start with the content.
'''
    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.3,
            max_output_tokens=2048,
            thinking_config=types.ThinkingConfig(thinking_budget=1024)
        )
    )

    text = "".join(
        part.text
        for part in response.candidates[0].content.parts
        if part.text and not getattr(part, "thought", False)
    )
    if not text:
        raise ValueError(f"Empty response from Gemini for chapter {chapter_number} of '{title}'")
    return text.strip()
    """

    # NOTE: This is the revised implementation that uses grounding with Google Search
    prompt = f"""You must use Google Search to answer this. Do not rely on your training memory.

Search for the exact chapter breakdown of "{title}" by {author} to identify what happens in Chapter {chapter_number} specifically, then write a detailed plot summary of that chapter.

Include:
- Key events in chronological order
- Characters present and their actions
- Important dialogue or decisions
- How the chapter ends and what it sets up

Do not:
- Return the summary in markdown format

Be thorough and specific — this summary will be used for semantic search.
Write 400-600 words. Do not include any preamble — just start with the content.

Your training data may have the chapter numbering wrong — verify by searching first.
"""

    contents = [
        types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    ]
    tools = [
        types.Tool(googleSearch=types.GoogleSearch())
    ]
    generate_content_config = types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
        tools=tools
    )

    chunks = []
    async for chunk in await client.aio.models.generate_content_stream(
        model=MODEL,
        contents=contents,
        config=generate_content_config,
    ):
        if text := chunk.text:
            chunks.append(text)

    return "".join(chunks).strip()


async def stream_answer(
        book_title: str,
        chapter_number_limit: int,
        context: str,
        question: str
) -> AsyncGenerator[str, None]:
    """
    Stream an answer from Gemini API, based on retrieved chapter chunks against the given question.
    Yields text as it arrives.
    :param book_title: Title of the book
    :param chapter_number_limit: The chapter number up till which to look for relevant chunks for the question
    :param context: The relevant chunks selected against the given question
    :param question: The question asked by the user
    :return: Streamed answer
    """
    client = genai.Client(api_key=settings.google_api_key)

    prompt = f"""You're a friend who has read "{book_title}". The person you're chatting 
with has read up to and including Chapter {chapter_number_limit}.

The following are chapter summaries covering chapters 1 through {chapter_number_limit}:

{context}

---

 Based on what's covered in those chapters, answer this question like you're mid-conversation:
{question}

While responding, keep the following factors in mind:
- You don't want to give your friend any spoilers. Answer their question based on the chapter till which they have read
- If your friend asks about something that hasn't happened, or hasn't happened yet, state so plainly. Don't make things up
- Do not say anything like you have read up to this exact chapter in the book
- Do not ask your friend any question in your response
"""

    async for chunk in await client.aio.models.generate_content_stream(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.4,
            max_output_tokens=1024,
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        )
    ):
        if chunk.text:
            yield chunk.text