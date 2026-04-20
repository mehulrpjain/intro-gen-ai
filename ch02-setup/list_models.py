"""List the Gemini models available to your API key.

Handy when a model name from the book fails because Google has shipped
a newer generation. Copy one of the names printed here into the
`model=` argument of your scripts.
"""

import os

from dotenv import load_dotenv
from google import genai


def main() -> None:
    load_dotenv()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit(
            "GEMINI_API_KEY is not set. Export it in your shell "
            "or put it in a .env file next to this script."
        )

    client = genai.Client(api_key=api_key)

    for model in client.models.list():
        print(model.name)


if __name__ == "__main__":
    main()
