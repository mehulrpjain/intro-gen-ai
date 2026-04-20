"""CLI entry point for the research agent.

Usage:
  python cli.py "your question" [--mode auto|manual] [--max-steps 6]
"""

import argparse
import sys

from agent import run_auto, run_manual


def main():
    parser = argparse.ArgumentParser(description="Beginner research agent.")
    parser.add_argument("question", help="The question you want the agent to research.")
    parser.add_argument(
        "--mode",
        choices=["auto", "manual"],
        default="auto",
        help="auto: SDK drives the tool loop. manual: explicit loop with logging.",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=6,
        help="Maximum tool-use iterations (manual mode only).",
    )
    args = parser.parse_args()

    if args.mode == "auto":
        answer = run_auto(args.question)
    else:
        answer = run_manual(args.question, max_steps=args.max_steps)

    print("\n" + answer)


if __name__ == "__main__":
    sys.exit(main())
