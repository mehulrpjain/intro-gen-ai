# Chapter 9 — Fridge-to-Recipe Assistant

The capstone app. One Python program that takes a photo of your fridge and
returns three recipe candidates, a plated image of the chosen dish, a spoken
narration, and optionally a short cooking video.

Every capability from Chapters 3-8 shows up in one pipeline:

| Stage | Capability | Chapter |
| --- | --- | --- |
| 1 | Image understanding (photo to ingredient list) | 5 |
| 2 | Structured output (recipe candidates) | 4 |
| 3 | Agent tool use (web-search enrichment) | 8 |
| 4 | Image generation (plated dish photo) | 5 |
| 5 | Text-to-speech (recipe narration) | 6 |
| 6 | Video generation (cooking clip, optional) | 7 |

## Setup

```bash
cd ch09-assembly
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Put your Gemini API key in a `.env` at the repo root:

```
GEMINI_API_KEY=your-key-here
```

Drop a photo of your fridge into `samples/`.

## Run the CLI

```bash
python pipeline.py --photo samples/fridge.jpg
```

Expected output:

```
Stage 1: identifying ingredients...
  found 8: eggs, milk, spinach, tomatoes, cheddar, butter, onions, bread
Stage 2: generating recipe candidates...
  1. Spinach and Cheddar Omelette (French, 15 min)
  2. Tomato and Onion Shakshuka (Middle Eastern, 30 min)
  3. Cheesy Spinach Strata (American, 45 min)
Pick a recipe [1-3]: 2
Stage 3: enriching 'Tomato and Onion Shakshuka' with web search...
  got 7 cooking steps
Stage 4: generating plated image...
Stage 5: narrating recipe...
Done. Output in ./out
```

Files land in `./out`: `plated.png`, `narration.wav`, `recipe.json`.

Add `--with-video` for a cooking clip (slow, ~1 minute):

```bash
python pipeline.py --photo samples/fridge.jpg --with-video
```

## Run the web service

```bash
uvicorn server:app --reload
```

Endpoints:

- `POST /recipes` — multipart form with `photo` and optional `with_video`.
  Auto-picks the first candidate. Returns the full `FinalRecipe` JSON with
  URLs to generated assets.
- `POST /ingredients` — multipart form with `photo`. Returns a `session_id`
  and the list of candidate recipes for interactive selection.
- `POST /generate` — JSON body `{session_id, recipe_index, with_video}`.
  Generates the assets for the chosen recipe and returns a `FinalRecipe`.
- `GET /assets/{session_id}/{filename}` — serves generated files.

Quick test with curl:

```bash
curl -F "photo=@samples/fridge.jpg" -F "with_video=false" \
     http://127.0.0.1:8000/recipes
```

## Deploy to Modal

```bash
pip install modal
modal token new
modal secret create gemini GEMINI_API_KEY=<your-key>
modal deploy modal_app.py
```

Modal prints a public URL. POST multipart forms to `/recipes` on it and you
have a hosted service.

## Deploy to Fly.io

If you prefer Docker + a VPS-style host, `fly launch` will build from a
three-line Dockerfile that installs Python and this repo's requirements.
Set `GEMINI_API_KEY` with `fly secrets set`.

## Notes

- The pipeline is stage-based. Each function in `stages.py` takes the prior
  stage's output and produces the next one. Re-run any stage in isolation
  from a REPL when debugging.
- `models.py` holds the three Pydantic shapes that carry data between stages:
  `Ingredient`, `Recipe`, `FinalRecipe`.
- Generated assets live on local disk under `./out` (CLI) or `./assets/{id}`
  (server). On a serverless host like Modal that resets between requests,
  move persistent assets to S3 or a blob store.
- Video stage catches failures and returns `None`, so a flaky Veo call never
  breaks the rest of the pipeline.
