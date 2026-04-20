# Chapter 3 — Text Generation

Code that goes with Chapter 3 of *Introduction to Gen AI for Curious Developers (2nd Edition)*.

This folder contains `writer`, a small CLI writing assistant with three subcommands: `summarize`, `translate`, and `rewrite`.

## Run

```bash
pip install -r requirements.txt
export GEMINI_API_KEY="your-key"
```

As an alternative to `export`, copy `.env.example` to `.env` if you keep one, and `python-dotenv` will pick it up.

## Examples

```bash
echo "The quick brown fox jumps over the lazy dog, then settles down for a nap under the old oak tree." | python writer.py summarize

cat README.md | python writer.py translate --to Spanish

echo "hey, thx for the update" | python writer.py rewrite --style formal
```

You can also feed a file in:

```bash
python writer.py summarize --file samples/article.txt
```

Add `--no-stream` to any command if you prefer the full response printed at once.

## Files

- `writer.py` — the CLI. Three subcommands, streaming by default.
- `system_instructions.py` — the system-instruction strings, one per subcommand.
- `samples/article.txt` — a short sample passage to try with `--file`.
- `requirements.txt` — `google-genai` plus `python-dotenv`.
