"""Tool-use CLI.

Answers questions that may require calling one of two tools:
    - get_weather(city)
    - get_time(timezone_name)

Gemini's SDK supports automatic function calling when you pass Python
callables in `tools=[...]`. The model picks a tool, the SDK runs it,
feeds the result back, and the model writes its final answer.

Examples:
    python ask.py "What is the weather in Tokyo right now?"
    python ask.py "What time is it in New York and London?"
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import get_weather, get_time

MODEL = "gemini-flash-latest"

SYSTEM_INSTRUCTION = (
    "You are a helpful assistant. When a question needs real-time or "
    "location-specific information, call one of the available tools. "
    "If a tool returns an error, say so plainly rather than guessing."
)


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Ask a question with tools.")
    parser.add_argument("question", nargs="+", help="The question to ask.")
    args = parser.parse_args()
    question = " ".join(args.question)

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    response = client.models.generate_content(
        model=MODEL,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[get_weather, get_time],
            temperature=0.2,
        ),
    )

    # With automatic function calling, response.text is the final answer
    # after any tool calls have been run.
    text = response.text or ""
    if not text.strip():
        sys.exit("The model returned no text. Try rephrasing the question.")
    print(text)


if __name__ == "__main__":
    main()
