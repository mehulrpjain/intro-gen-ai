"""FastAPI wrapper around the fridge-to-recipe pipeline.

Two shapes of endpoint:

Simple (one-shot):
    POST /recipes
        multipart: photo, with_video
        -> FinalRecipe JSON with URLs to generated assets.
    This path auto-picks the first candidate. Fine for demos.

Split (interactive):
    POST /ingredients  multipart: photo -> list of candidates and a session_id
    POST /generate     JSON: {session_id, recipe_index, with_video} -> FinalRecipe

Static:
    GET  /assets/{session_id}/{filename}  -> serve generated files.
"""

import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from google import genai

from models import CandidatesResponse, FinalRecipe, RecipeChoice
from pipeline import run as run_pipeline
from stages import (
    enrich_recipe,
    generate_cooking_video,
    generate_plated_image,
    identify_ingredients,
    narrate_recipe,
    propose_recipes,
)

load_dotenv()

app = FastAPI(title="Fridge-to-Recipe Assistant")
ASSETS = Path(os.getenv("ASSETS_DIR", "./assets"))
ASSETS.mkdir(parents=True, exist_ok=True)

# Simple in-memory store for split-flow sessions. A real deployment
# would back this with Redis or a database.
_SESSIONS: dict[str, dict] = {}


# --------- simple one-shot endpoint ---------


@app.post("/recipes")
async def recipes(
    photo: UploadFile = File(...),
    with_video: bool = Form(False),
) -> JSONResponse:
    session_id = uuid4().hex[:8]
    session_dir = ASSETS / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    photo_path = session_dir / "fridge.jpg"
    photo_path.write_bytes(await photo.read())

    final = run_pipeline(
        photo_path,
        session_dir,
        with_video=with_video,
        pick_fn=lambda candidates: 0,
    )
    return JSONResponse(_serialize(session_id, final))


# --------- split interactive endpoints ---------


@app.post("/ingredients", response_model=CandidatesResponse)
async def ingredients(photo: UploadFile = File(...)) -> CandidatesResponse:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    session_id = uuid4().hex[:8]
    session_dir = ASSETS / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    photo_path = session_dir / "fridge.jpg"
    photo_path.write_bytes(await photo.read())

    ings = identify_ingredients(photo_path, client)
    candidates = propose_recipes(ings, client)

    _SESSIONS[session_id] = {"candidates": candidates, "dir": session_dir}
    return CandidatesResponse(
        session_id=session_id, ingredients=ings, candidates=candidates
    )


@app.post("/generate")
def generate(choice: RecipeChoice) -> JSONResponse:
    session = _SESSIONS.get(choice.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="unknown session")

    candidates = session["candidates"]
    if not 0 <= choice.recipe_index < len(candidates):
        raise HTTPException(status_code=400, detail="recipe_index out of range")

    session_dir: Path = session["dir"]
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    picked = candidates[choice.recipe_index]

    enriched = enrich_recipe(picked, client)
    image_path = generate_plated_image(enriched, client, session_dir / "plated.png")
    audio_path = narrate_recipe(enriched, client, session_dir / "narration.wav")
    video_path = None
    if choice.with_video:
        video_path = generate_cooking_video(
            enriched, image_path, client, session_dir / "cooking.mp4"
        )

    final = FinalRecipe(
        recipe=enriched,
        plated_image_path=str(image_path),
        narration_audio_path=str(audio_path),
        cooking_video_path=str(video_path) if video_path else None,
    )
    return JSONResponse(_serialize(choice.session_id, final))


# --------- asset serving ---------


@app.get("/assets/{session_id}/{filename}")
def asset(session_id: str, filename: str):
    path = ASSETS / session_id / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="not found")
    return FileResponse(path)


# --------- helpers ---------


def _serialize(session_id: str, final: FinalRecipe) -> dict:
    base = f"/assets/{session_id}"
    return {
        "session_id": session_id,
        "recipe": final.recipe.model_dump(),
        "plated_image_url": f"{base}/plated.png",
        "narration_audio_url": f"{base}/narration.wav",
        "cooking_video_url": (
            f"{base}/cooking.mp4" if final.cooking_video_path else None
        ),
    }
