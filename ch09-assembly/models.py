"""Shared Pydantic models for the fridge-to-recipe pipeline.

Three models carry every piece of data that flows through the pipeline:
- Ingredient: one item identified in the fridge photo.
- Recipe: a candidate dish produced by stage 2 and enriched in stage 3.
- FinalRecipe: the full result returned by the orchestrator.
"""

from pydantic import BaseModel, Field


class Ingredient(BaseModel):
    """One ingredient identified in the fridge photo."""

    name: str
    confidence: float = Field(ge=0.0, le=1.0)


class Recipe(BaseModel):
    """One candidate recipe. Steps are null until stage 3 fills them in."""

    name: str
    cuisine: str
    minutes: int
    ingredients_used: list[str]
    summary: str
    steps: list[str] | None = None


class FinalRecipe(BaseModel):
    """The full pipeline output: a recipe plus paths to generated assets."""

    recipe: Recipe
    plated_image_path: str
    narration_audio_path: str
    cooking_video_path: str | None = None


# -------- API request/response shapes (used by server.py) --------


class RecipeChoice(BaseModel):
    """POST body for the /generate endpoint in the split server shape."""

    session_id: str
    recipe_index: int
    with_video: bool = False


class CandidatesResponse(BaseModel):
    """Response from the /ingredients endpoint."""

    session_id: str
    ingredients: list[Ingredient]
    candidates: list[Recipe]
