"""Pure-ish stage functions for the fridge-to-recipe pipeline.

Each stage is a function that takes the previous stage's output and
produces the next one. Stages are idempotent: re-running with the same
input produces the same files, overwriting any previous output.
"""

import time
from pathlib import Path

from google import genai
from google.genai import types

from models import Ingredient, Recipe
from tools import search_web

# Model constants. Change once, apply everywhere.
UNDERSTAND_MODEL = "gemini-flash-latest"
REASON_MODEL = "gemini-pro-latest"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"
TTS_MODEL = "gemini-2.5-flash-preview-tts"
VIDEO_MODEL = "veo-3.0-generate-001"

DEFAULT_VOICE = "Kore"


# --------- stage 1: image -> ingredients ---------


def identify_ingredients(image_path: Path, client: genai.Client) -> list[Ingredient]:
    """Identify food ingredients visible in a fridge photo."""
    image_bytes = image_path.read_bytes()
    mime = "image/jpeg" if image_path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"

    response = client.models.generate_content(
        model=UNDERSTAND_MODEL,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime),
            (
                "List every food ingredient you can identify in this fridge photo. "
                "Return each as a name and a confidence score between 0 and 1. "
                "Skip condiments and drinks unless clearly central. Skip packaging."
            ),
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=list[Ingredient],
        ),
    )
    return response.parsed or []


# --------- stage 2: ingredients -> recipe candidates ---------


def propose_recipes(
    ingredients: list[Ingredient], client: genai.Client
) -> list[Recipe]:
    """Propose three realistic recipes that use the identified ingredients."""
    names = [ing.name for ing in ingredients if ing.confidence > 0.3]
    prompt = (
        "You are a home cook. Given these ingredients, propose exactly three "
        "realistic recipes a confident beginner could make tonight. Favour "
        "dishes that use several of the ingredients. Keep `steps` null for now; "
        "a later stage will fill it in.\n\n"
        f"Ingredients: {', '.join(names) or 'anything reasonable'}"
    )
    response = client.models.generate_content(
        model=REASON_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=list[Recipe],
        ),
    )
    return response.parsed or []


# --------- stage 3: enrich a recipe with web search ---------


def enrich_recipe(recipe: Recipe, client: genai.Client) -> Recipe:
    """Fill in cooking steps for a recipe using a web search tool.

    Falls back to model knowledge if the search fails or returns nothing.
    """
    system = (
        "You are a kitchen research assistant. Given a recipe name, search "
        "the web for a trusted recipe, read one promising result, and "
        "return a clean list of 5-10 cooking steps. If the search returns "
        "nothing useful, produce plausible steps from your own knowledge. "
        "Return JSON matching the Recipe schema."
    )
    prompt = (
        f"Recipe: {recipe.name}\n"
        f"Cuisine: {recipe.cuisine}\n"
        f"Summary: {recipe.summary}\n"
        f"Ingredients: {', '.join(recipe.ingredients_used)}\n\n"
        "Search for cooking steps for this recipe and return an enriched Recipe."
    )

    try:
        response = client.models.generate_content(
            model=REASON_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                tools=[search_web],
                response_mime_type="application/json",
                response_schema=Recipe,
            ),
        )
        enriched = response.parsed
        if enriched and enriched.steps:
            return enriched
    except Exception as exc:
        print(f"  (enrichment failed, falling back: {exc})")

    # Fallback: a plain structured call with no tools.
    fallback = client.models.generate_content(
        model=REASON_MODEL,
        contents=(
            f"Write 5-10 cooking steps for: {recipe.name}. {recipe.summary}. "
            f"Uses: {', '.join(recipe.ingredients_used)}."
        ),
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=Recipe,
        ),
    )
    return fallback.parsed or recipe


# --------- stage 4: recipe -> plated image ---------


def generate_plated_image(
    recipe: Recipe, client: genai.Client, out_path: Path
) -> Path:
    """Generate a plated image of the finished dish and save it to out_path."""
    prompt = (
        f"An overhead photo of a plated {recipe.name}, {recipe.cuisine} style, "
        "served on a rustic ceramic plate on a wooden table. "
        "Soft natural window light, shallow depth of field, editorial food photography."
    )
    response = client.models.generate_content(
        model=IMAGE_MODEL,
        contents=prompt,
    )
    for part in response.candidates[0].content.parts:
        if part.inline_data is not None:
            out_path.write_bytes(part.inline_data.data)
            return out_path
    raise RuntimeError("Image model returned no image part")


# --------- stage 5: recipe -> narration wav ---------


def _wrap_pcm_as_wav(pcm: bytes, sample_rate: int = 24000) -> bytes:
    """Wrap raw PCM from Gemini TTS as a standard WAV file."""
    import io, wave
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


def narrate_recipe(
    recipe: Recipe, client: genai.Client, out_path: Path
) -> Path:
    """Generate a spoken narration of the recipe as a WAV file."""
    steps = recipe.steps or []
    script = (
        f"{recipe.name}. {recipe.summary}\n\n"
        "Here is how to make it.\n\n"
        + "\n".join(f"Step {i}. {step}" for i, step in enumerate(steps, 1))
    )
    response = client.models.generate_content(
        model=TTS_MODEL,
        contents=script,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=DEFAULT_VOICE,
                    ),
                ),
            ),
        ),
    )
    for part in response.candidates[0].content.parts:
        inline = getattr(part, "inline_data", None)
        if inline and inline.data:
            mime = (inline.mime_type or "").lower()
            data = inline.data
            if "wav" not in mime and data[:4] != b"RIFF":
                data = _wrap_pcm_as_wav(data)
            out_path.write_bytes(data)
            return out_path
    raise RuntimeError("TTS model returned no audio part")


# --------- stage 6: recipe + plated image -> cooking video ---------


def generate_cooking_video(
    recipe: Recipe,
    plated_image_path: Path,
    client: genai.Client,
    out_path: Path,
) -> Path | None:
    """Generate a short cooking clip. Returns None on failure."""
    prompt = (
        f"A short, appetising cooking video of {recipe.name}. "
        "Steam rises from the dish, the camera slowly pans around it. "
        "Warm kitchen lighting, cinematic, 5 seconds."
    )
    try:
        operation = client.models.generate_videos(
            model=VIDEO_MODEL,
            prompt=prompt,
            image=types.Image.from_file(str(plated_image_path)),
        )
        while not operation.done:
            time.sleep(5)
            operation = client.operations.get(operation)
        video = operation.response.generated_videos[0]
        client.files.download(file=video.video)
        video.video.save(str(out_path))
        return out_path
    except Exception as exc:
        print(f"  (video generation failed: {exc})")
        return None
