# Chapter 5 — Images

A small CLI that generates, edits, and describes images with Gemini.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
```

Or create a `.env` file with `GEMINI_API_KEY=your-key-here` in this
folder. The script loads it automatically.

## Generate

```bash
python imagegen.py generate "A minimalist desk with a notebook and coffee, editorial line art" --out desk.png
python imagegen.py generate "A flat vector mountain logo, two colors, no text" --out logo.png --aspect 1:1
python imagegen.py generate "Cinematic photo of a rainy Tokyo alley at night" --out alley.png --aspect 16:9
```

## Edit

```bash
python imagegen.py edit --in desk.png --prompt "make the paper red" --out desk-red.png
python imagegen.py edit --in alley.png --prompt "add a neon ramen sign on the left" --out alley-ramen.png
```

## Describe

```bash
python imagegen.py describe --in desk.png
python imagegen.py describe --in desk.png --question "How many objects are on the desk?"
python imagegen.py describe --in receipt.jpg --question "What is the total amount?"
```

## Files

- `imagegen.py` — the CLI.
- `requirements.txt` — dependencies.
- `samples/book-desk-ref.txt` — a handful of prompt ideas to try.
