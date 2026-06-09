import re
import json
from google import genai
from google.genai import types

from app.config import settings


MODEL = "gemini-2.5-flash"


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

    prompt = f"""Write a detailed plot summary of Chapter {chapter_number} in the book "{title}" by {author}.
    
Include the following:
- Key events in chronological order
- Characters present, and their actions
- Important dialogue or decisions
- How the chapter ends and what it sets up

Be thorough and specific - this summary will be used for semantic search.
Write 400-600 words. Do not include any preamble like "Chapter {chapter_number} Summary:" - just start with the content.
"""
    response = await client.aio.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.3,
            max_output_tokens=2048,
            thinking_config=types.ThinkingConfig(thinking_budget=0)
        )
    )

    return response.text.strip()