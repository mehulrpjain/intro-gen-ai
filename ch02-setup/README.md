# Chapter 2 — Setup

Code that goes with Chapter 2 of *Introduction to Gen AI for Curious Developers (2nd Edition)*.

## Run

```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"
python hello_gemini.py
```

As an alternative to `export`, copy `.env.example` to `.env`, paste your key in, and the scripts will pick it up through `python-dotenv`.

## Files

- `hello_gemini.py` — the minimum viable Gemini call.
- `list_models.py` — prints the model names available to your API key, useful when a model string in the book has aged out.
- `requirements.txt` — `google-genai` plus `python-dotenv`.
- `.env.example` — template for the local `.env` file. Do not commit your real key.
