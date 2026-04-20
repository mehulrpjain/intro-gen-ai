"""Image generator, editor, and describer CLI.

Three subcommands:

    generate  Text prompt -> image file.
    edit      Image + instruction -> new image file.
    describe  Image -> text description (or an answer to a question).

Examples:
    python imagegen.py generate "A minimalist desk, editorial line art" --out desk.png
    python imagegen.py edit --in desk.png --prompt "make the paper red" --out desk-red.png
    python imagegen.py describe --in desk.png
    python imagegen.py describe --in desk.png --question "How many objects are on the desk?"
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image

IMAGE_MODEL = "gemini-3.1-flash-image-preview"
UNDERSTAND_MODEL = "gemini-flash-latest"

VALID_ASPECTS = {"1:1", "3:4", "4:3", "4:5", "5:4", "5:8", "8:5", "9:16", "16:9"}


def _first_image_bytes(response) -> bytes | None:
    """Return the bytes of the first inline image part, or None."""
    for candidate in response.candidates or []:
        content = getattr(candidate, "content", None)
        if not content or not getattr(content, "parts", None):
            continue
        for part in content.parts:
            if getattr(part, "inline_data", None) and part.inline_data.data:
                return part.inline_data.data
    return None


def _check_safety(response) -> None:
    """Surface a clear error if the model refused or was blocked."""
    if not response.candidates:
        sys.exit("Model returned no candidates. The prompt may have been blocked.")
    finish = getattr(response.candidates[0], "finish_reason", None)
    if finish is None:
        return
    # Normalize "FinishReason.STOP" or "STOP" to "STOP".
    finish_name = str(finish).upper().rsplit(".", 1)[-1].replace("FINISH_REASON_", "")
    if finish_name not in {"STOP", "MAX_TOKENS"}:
        sys.exit(f"Model finished with reason: {finish}. Try a different prompt.")


def cmd_generate(args: argparse.Namespace, client: genai.Client) -> None:
    if args.aspect and args.aspect not in VALID_ASPECTS:
        sys.exit(f"Unsupported aspect ratio: {args.aspect}. Try one of {sorted(VALID_ASPECTS)}.")

    config = types.GenerateContentConfig(
        image_config=types.ImageConfig(aspect_ratio=args.aspect or "1:1"),
    )

    response = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=args.prompt,
        config=config,
    )
    _check_safety(response)

    data = _first_image_bytes(response)
    if data is None:
        sys.exit("No image was returned. Try rewording the prompt.")

    with open(args.out, "wb") as f:
        f.write(data)
    print(f"Wrote {args.out} ({len(data)} bytes)")


def cmd_edit(args: argparse.Namespace, client: genai.Client) -> None:
    if not os.path.exists(args.in_path):
        sys.exit(f"Input image not found: {args.in_path}")

    img = Image.open(args.in_path)
    response = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=[img, args.prompt],
    )
    _check_safety(response)

    data = _first_image_bytes(response)
    if data is None:
        sys.exit("No edited image was returned. Try a different instruction.")

    with open(args.out, "wb") as f:
        f.write(data)
    print(f"Wrote {args.out} ({len(data)} bytes)")


def cmd_describe(args: argparse.Namespace, client: genai.Client) -> None:
    if not os.path.exists(args.in_path):
        sys.exit(f"Input image not found: {args.in_path}")

    img = Image.open(args.in_path)
    question = args.question or "Describe what is in this image in one short paragraph."

    response = client.models.generate_content(
        model=UNDERSTAND_MODEL,
        contents=[img, question],
    )
    _check_safety(response)

    text = (response.text or "").strip()
    if not text:
        sys.exit("Model returned no text. Try a clearer question.")
    print(text)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Generate, edit, and describe images.")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="Generate an image from a text prompt.")
    g.add_argument("prompt", help="Text prompt describing the desired image.")
    g.add_argument("--out", required=True, help="Output PNG path.")
    g.add_argument("--aspect", help="Aspect ratio, e.g. 1:1, 16:9, 4:5. Default 1:1.")

    e = sub.add_parser("edit", help="Edit an existing image with an instruction.")
    e.add_argument("--in", dest="in_path", required=True, help="Input image path.")
    e.add_argument("--prompt", required=True, help="Edit instruction.")
    e.add_argument("--out", required=True, help="Output PNG path.")

    d = sub.add_parser("describe", help="Describe or ask about an image.")
    d.add_argument("--in", dest="in_path", required=True, help="Input image path.")
    d.add_argument("--question", help="Optional question to ask about the image.")

    return p


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    if args.cmd == "generate":
        cmd_generate(args, client)
    elif args.cmd == "edit":
        cmd_edit(args, client)
    elif args.cmd == "describe":
        cmd_describe(args, client)


if __name__ == "__main__":
    main()
