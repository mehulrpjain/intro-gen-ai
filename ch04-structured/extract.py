"""Information extractor CLI.

Reads unstructured text from stdin or a file and asks Gemini to return
structured JSON matching one of three Pydantic schemas: contacts,
events, or invoice.

Examples:
    cat samples/contacts.txt | python extract.py --schema contacts --pretty
    python extract.py --schema invoice --file receipt.txt
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from schemas import SCHEMAS

MODEL = "gemini-flash-latest"

INSTRUCTIONS = {
    "contacts": (
        "Extract every contact mentioned in the text. Return a JSON "
        "array. Leave fields null when they are not present. Do not "
        "invent values."
    ),
    "events": (
        "Extract every event mentioned in the text. Return a JSON "
        "array. Use ISO 8601 for any dates or times. Leave fields "
        "null when they are not present."
    ),
    "invoice": (
        "Extract the invoice details from the text. Return a single "
        "JSON object. Leave fields null when they are not present. "
        "Do not invent totals."
    ),
}


def read_input(path: str | None) -> str:
    if path:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    if sys.stdin.isatty():
        sys.exit("No input on stdin. Pipe text in or pass --file.")
    return sys.stdin.read()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Extract structured data from text.")
    p.add_argument(
        "--schema",
        choices=sorted(SCHEMAS.keys()),
        required=True,
        help="Which schema to extract into.",
    )
    p.add_argument("--file", help="Read input from this file instead of stdin.")
    p.add_argument("--pretty", action="store_true", help="Pretty-print the JSON.")
    return p


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()
    text = read_input(args.file)

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = (
        f"{INSTRUCTIONS[args.schema]}\n"
        f"<<<TEXT>>>\n{text}\n<<<END>>>"
    )

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SCHEMAS[args.schema],
            temperature=0.1,
        ),
    )

    # response.text is always a JSON string when a schema was set.
    # response.parsed is a Pydantic instance (or list of them).
    if args.pretty:
        parsed = json.loads(response.text)
        print(json.dumps(parsed, indent=2, ensure_ascii=False))
    else:
        print(response.text)


if __name__ == "__main__":
    main()
