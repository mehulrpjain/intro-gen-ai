"""Video companion CLI: generate short clips and analyze existing video.

Two subcommands:

    generate  Text prompt (optionally + image) -> short .mp4 clip.
    analyze   Existing video file -> grounded text answer.

Examples:
    python videocli.py generate "A slow 5-second handheld shot of steam" --out coffee.mp4
    python videocli.py generate "Animate this scene" --from product.png --out demo.mp4
    python videocli.py analyze --in coffee.mp4
    python videocli.py analyze --in talk.mp4 --question "Summarize in three bullets."
"""

from __future__ import annotations

import argparse
import os
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

GEN_MODEL = "veo-3.0-generate-001"
UNDERSTAND_MODEL = "gemini-pro-latest"

# Polling cadence and a hard cap so a stuck job does not hang forever.
POLL_SECONDS = 5
MAX_WAIT_SECONDS = 300  # five minutes

# File-processing cadence for the understanding upload step.
FILE_POLL_SECONDS = 2
MAX_FILE_WAIT_SECONDS = 120


def _wait_for_operation(client: genai.Client, operation):
    """Poll the long-running operation until done, with a progress indicator."""
    deadline = time.time() + MAX_WAIT_SECONDS
    while not operation.done:
        if time.time() > deadline:
            sys.exit(
                "Video generation timed out. Try a simpler prompt or a shorter clip."
            )
        sys.stderr.write(".")
        sys.stderr.flush()
        time.sleep(POLL_SECONDS)
        operation = client.operations.get(operation)
    sys.stderr.write("\n")
    return operation


def _wait_for_upload(client: genai.Client, uploaded):
    """Wait for an uploaded video file to finish server-side processing."""
    deadline = time.time() + MAX_FILE_WAIT_SECONDS
    while getattr(uploaded.state, "name", "READY") == "PROCESSING":
        if time.time() > deadline:
            sys.exit("Upload processing timed out. Try a shorter clip.")
        time.sleep(FILE_POLL_SECONDS)
        uploaded = client.files.get(name=uploaded.name)
    if getattr(uploaded.state, "name", "READY") == "FAILED":
        sys.exit("Server-side processing failed for the uploaded file.")
    return uploaded


def _check_generation_response(operation) -> None:
    response = getattr(operation, "response", None)
    if response is None:
        sys.exit("Operation finished without a response. The prompt may have been refused.")
    videos = getattr(response, "generated_videos", None) or []
    if not videos:
        sys.exit(
            "No video was returned. The prompt may have been refused by the safety "
            "filter. Try rewording, and avoid named real people."
        )


def cmd_generate(args: argparse.Namespace, client: genai.Client) -> None:
    if args.from_image and not os.path.exists(args.from_image):
        sys.exit(f"Input image not found: {args.from_image}")

    kwargs = {"model": GEN_MODEL, "prompt": args.prompt}
    if args.from_image:
        kwargs["image"] = types.Image.from_file(args.from_image)

    # Duration is a hint; Veo respects it within its supported range.
    if args.duration:
        kwargs["config"] = types.GenerateVideosConfig(duration_seconds=args.duration)

    print(f"Submitting generation job on {GEN_MODEL} ...", file=sys.stderr)
    operation = client.models.generate_videos(**kwargs)

    print("Waiting for the clip (30s to a couple of minutes) ", file=sys.stderr, end="")
    operation = _wait_for_operation(client, operation)

    _check_generation_response(operation)
    video = operation.response.generated_videos[0]
    client.files.download(file=video.video)
    video.video.save(args.out)
    print(f"Wrote {args.out}")


def cmd_analyze(args: argparse.Namespace, client: genai.Client) -> None:
    if not os.path.exists(args.in_path):
        sys.exit(f"Video file not found: {args.in_path}")

    print(f"Uploading {args.in_path} ...", file=sys.stderr)
    uploaded = client.files.upload(path=args.in_path)
    uploaded = _wait_for_upload(client, uploaded)

    question = (
        args.question
        or "Describe what happens in this video in two sentences."
    )

    response = client.models.generate_content(
        model=UNDERSTAND_MODEL,
        contents=[uploaded, question],
    )

    text = (getattr(response, "text", "") or "").strip()
    if not text:
        sys.exit("Model returned no text. The clip may have been blocked.")
    print(text)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Generate and analyze short videos with Gemini/Veo.")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="Generate a short video clip from a prompt.")
    g.add_argument("prompt", help="Text prompt describing the clip.")
    g.add_argument(
        "--from",
        dest="from_image",
        help="Optional still image to animate as the first frame.",
    )
    g.add_argument("--out", default="clip.mp4", help="Output .mp4 path (default: clip.mp4).")
    g.add_argument(
        "--duration",
        type=int,
        help="Clip duration hint in seconds (model-dependent range).",
    )

    a = sub.add_parser("analyze", help="Ask a question about an existing video.")
    a.add_argument("--in", dest="in_path", required=True, help="Path to the video file.")
    a.add_argument(
        "--question",
        help="Question to ask about the video. Defaults to a two-sentence description.",
    )

    return p


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        sys.exit("GEMINI_API_KEY is not set. Add it to your environment or a .env file.")

    client = genai.Client(api_key=api_key)

    if args.cmd == "generate":
        cmd_generate(args, client)
    elif args.cmd == "analyze":
        cmd_analyze(args, client)


if __name__ == "__main__":
    main()
