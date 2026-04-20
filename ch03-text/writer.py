"""writer — a small CLI writing assistant built on Gemini.

Three subcommands:
  summarize                     three-sentence summary of stdin or --file
  translate --to <language>     translate stdin to the target language
  rewrite  --style <style>      rewrite stdin in the given style

Streams output by default. Pass --no-stream to buffer the full reply.
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types

from system_instructions import SUMMARIZE, TRANSLATE, REWRITE

MODEL = "gemini-flash-latest"


def read_input(path: str | None) -> str:
    """Read the text to work on. File if --file was given, else stdin."""
    if path:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    if sys.stdin.isatty():
        sys.stderr.write(
            "No input on stdin. Pipe text in or pass --file <path>.\n"
        )
        sys.exit(1)
    return sys.stdin.read()


def build_prompt(command: str, text: str, args: argparse.Namespace) -> str:
    """Wrap the user's text with a clear instruction for the model."""
    if command == "summarize":
        return (
            "Summarize the passage between the markers in three sentences.\n"
            f"<<<PASSAGE>>>\n{text}\n<<<END>>>"
        )
    if command == "translate":
        return (
            f"Translate the passage between the markers into {args.to}.\n"
            f"<<<PASSAGE>>>\n{text}\n<<<END>>>"
        )
    if command == "rewrite":
        return (
            f"Rewrite the passage between the markers in a {args.style} style.\n"
            f"<<<PASSAGE>>>\n{text}\n<<<END>>>"
        )
    raise ValueError(f"unknown command: {command}")


def system_for(command: str) -> str:
    return {
        "summarize": SUMMARIZE,
        "translate": TRANSLATE,
        "rewrite": REWRITE,
    }[command]


def run(args: argparse.Namespace) -> None:
    load_dotenv()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    text = read_input(getattr(args, "file", None))
    prompt = build_prompt(args.command, text, args)
    config = types.GenerateContentConfig(
        system_instruction=system_for(args.command),
        temperature=0.4,
        max_output_tokens=2048,
    )

    if args.no_stream:
        response = client.models.generate_content(
            model=MODEL, contents=prompt, config=config
        )
        print(response.text)
        return

    stream = client.models.generate_content_stream(
        model=MODEL, contents=prompt, config=config
    )
    for chunk in stream:
        if chunk.text:
            print(chunk.text, end="", flush=True)
    print()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="writer",
        description="A small CLI writing assistant powered by Gemini.",
    )
    parser.add_argument(
        "--no-stream",
        action="store_true",
        help="wait for the full response before printing",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sum = sub.add_parser("summarize", help="three-sentence summary")
    p_sum.add_argument("--file", help="read input from a file instead of stdin")

    p_tr = sub.add_parser("translate", help="translate into another language")
    p_tr.add_argument("--to", required=True, help="target language, e.g. Spanish")
    p_tr.add_argument("--file", help="read input from a file instead of stdin")

    p_rw = sub.add_parser("rewrite", help="rewrite in a given style")
    p_rw.add_argument(
        "--style",
        required=True,
        help="target style, e.g. casual, formal, technical",
    )
    p_rw.add_argument("--file", help="read input from a file instead of stdin")

    return parser


def main() -> None:
    args = build_parser().parse_args()
    run(args)


if __name__ == "__main__":
    main()
