"""Hello, Gemini. The smallest possible first call.

Run with:
    pip install -r requirements.txt
    export GEMINI_API_KEY="your-key"    # or put it in a local .env file
    python hello_gemini.py
"""

import os

from dotenv import load_dotenv
from google import genai


def main() -> None:
    # Pull GEMINI_API_KEY out of a local .env file if one exists.
    # If you exported the variable in your shell, load_dotenv is a no-op.
    load_dotenv()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit(
            "GEMINI_API_KEY is not set. Export it in your shell "
            "or put it in a .env file next to this script."
        )

    # The client holds the API key and the HTTP plumbing. Reuse one per program.
    client = genai.Client(api_key=api_key)

    # One request. One response.
    response = client.models.generate_content(
        model="gemini-flash-latest",
        contents="Explain what a Python virtual environment is in one paragraph.",
    )

    # response.text is the easy accessor. response.candidates, response.usage_metadata,
    # and response.prompt_feedback give you more detail when you need it.
    print(response.text)


if __name__ == "__main__":
    main()
