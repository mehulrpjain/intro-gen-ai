"""Orchestrator for the fridge-to-recipe pipeline.

Walks stages 1-6 in order, prints friendly progress, and returns a
FinalRecipe with paths to every generated asset.

CLI:
    python pipeline.py --photo <path> [--with-video] [--out-dir ./out]
"""

import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from models import FinalRecipe
from stages import (
    enrich_recipe,
    generate_cooking_video,
    generate_plated_image,
    identify_ingredients,
    narrate_recipe,
    propose_recipes,
)

load_dotenv()


def run(
    fridge_photo: Path,
    out_dir: Path,
    with_video: bool = False,
    pick_fn=None,
) -> FinalRecipe:
    """Run the full pipeline for a fridge photo.

    pick_fn is a callable taking the candidate list and returning a chosen index.
    Defaults to an interactive prompt for CLI use.
    """
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    out_dir.mkdir(parents=True, exist_ok=True)

    print("Stage 1: identifying ingredients...")
    ingredients = identify_ingredients(fridge_photo, client)
    print(f"  found {len(ingredients)}: {', '.join(i.name for i in ingredients)}")

    print("Stage 2: generating recipe candidates...")
    candidates = propose_recipes(ingredients, client)
    for i, recipe in enumerate(candidates, 1):
        print(f"  {i}. {recipe.name} ({recipe.cuisine}, {recipe.minutes} min)")

    if pick_fn is None:
        pick_fn = _interactive_pick
    choice = pick_fn(candidates)
    picked = candidates[choice]

    print(f"Stage 3: enriching '{picked.name}' with web search...")
    enriched = enrich_recipe(picked, client)
    print(f"  got {len(enriched.steps or [])} cooking steps")

    print("Stage 4: generating plated image...")
    image_path = generate_plated_image(enriched, client, out_dir / "plated.png")

    print("Stage 5: narrating recipe...")
    audio_path = narrate_recipe(enriched, client, out_dir / "narration.wav")

    video_path = None
    if with_video:
        print("Stage 6: generating cooking video (this takes a minute)...")
        video_path = generate_cooking_video(
            enriched, image_path, client, out_dir / "cooking.mp4"
        )

    final = FinalRecipe(
        recipe=enriched,
        plated_image_path=str(image_path),
        narration_audio_path=str(audio_path),
        cooking_video_path=str(video_path) if video_path else None,
    )
    (out_dir / "recipe.json").write_text(json.dumps(final.model_dump(), indent=2))
    print(f"Done. Output in {out_dir}")
    return final


def _interactive_pick(candidates) -> int:
    raw = input(f"Pick a recipe [1-{len(candidates)}]: ").strip()
    return max(0, min(len(candidates) - 1, int(raw) - 1))


def main():
    parser = argparse.ArgumentParser(description="Fridge-to-recipe pipeline")
    parser.add_argument("--photo", required=True, type=Path, help="Path to fridge photo")
    parser.add_argument("--out-dir", type=Path, default=Path("./out"))
    parser.add_argument("--with-video", action="store_true")
    args = parser.parse_args()
    run(args.photo, args.out_dir, with_video=args.with_video)


if __name__ == "__main__":
    main()
