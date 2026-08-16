"""
gemini_helper.py
Thin wrapper around Google's Gen AI SDK (`google-genai`) used by the
Streamlit app. Keeping this separate makes it easy to swap models or
add retry/error handling in one place.
"""

from google import genai
from google.genai import types

STUDY_SYSTEM_PROMPT = (
    "You are an AI Study Assistant for students. Explain concepts clearly "
    "and simply, break down complex ideas into steps, use examples and "
    "analogies where useful, and keep a friendly, encouraging tone. When "
    "asked to summarize material, produce well-organized study notes with "
    "headings and bullet points rather than dense paragraphs."
)


def get_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


def ask_gemini(api_key: str, model: str, history: list[dict], user_message: str) -> str:
    """
    Send a chat turn to Gemini, including prior conversation history so the
    model has context. `history` is a list of {"role": "user"/"assistant",
    "content": str} dicts pulled straight from the SQLite store.
    """
    client = get_client(api_key)

    contents = []
    for turn in history:
        role = "user" if turn["role"] == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part(text=turn["content"])])
        )
    contents.append(types.Content(role="user", parts=[types.Part(text=user_message)]))

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=STUDY_SYSTEM_PROMPT,
            temperature=0.7,
        ),
    )
    return response.text


def summarize_text(api_key: str, model: str, text: str, mode: str = "summary") -> str:
    """
    Summarize (or generate study notes / a quiz from) extracted PDF text.
    `mode` controls the style of output.
    """
    client = get_client(api_key)

    instructions = {
        "summary": (
            "Summarize the following study material into a clear, well "
            "organized summary with headings and bullet points. Keep it "
            "concise but don't drop important details or definitions."
        ),
        "notes": (
            "Turn the following study material into structured revision "
            "notes: headings, sub-bullets, key terms in bold, and a short "
            "'key takeaways' section at the end."
        ),
        "quiz": (
            "Create a short 5-question quiz (mix of multiple choice and "
            "short answer) based on the following study material, with an "
            "answer key at the end."
        ),
    }
    instruction = instructions.get(mode, instructions["summary"])

    # Gemini handles long context well, but keep a generous safety cap so we
    # don't blow past typical free-tier token limits on huge PDFs.
    max_chars = 120_000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[...content truncated for length...]"

    prompt = f"{instruction}\n\n---\n\n{text}"

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=STUDY_SYSTEM_PROMPT,
            temperature=0.4,
        ),
    )
    return response.text
