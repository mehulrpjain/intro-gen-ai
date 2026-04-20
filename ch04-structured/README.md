# Chapter 4 — Structured Output & Tool Use

Two small CLIs that show the patterns from Chapter 4.

- `extract.py` — pulls structured JSON out of unstructured text using
  Pydantic schemas as the contract.
- `ask.py` — answers questions by letting the model call Python
  functions (weather and time lookups).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY="your-key-here"
```

Or create a `.env` file with `GEMINI_API_KEY=your-key-here` in this
folder. Both scripts load it automatically.

## extract.py

Three schemas ship with this chapter: `contacts`, `events`, `invoice`.

```bash
# Pipe text in
cat samples/contacts.txt | python extract.py --schema contacts --pretty

# Or pass a file
python extract.py --schema invoice --file receipt.txt --pretty

# Events
echo "Team offsite on May 3, 10am at the Berlin office." \
  | python extract.py --schema events --pretty
```

The output is valid JSON that matches the schema in `schemas.py`. If
a field is not present in the text, it comes back as `null` rather than
invented.

## ask.py

```bash
python ask.py "What is the weather in Tokyo right now?"
python ask.py "What time is it in New York and London?"
python ask.py "Is it warmer in Sydney or Bengaluru?"
```

The known cities are Tokyo, New York, London, Bengaluru, and Sydney.
Known timezones are the same cities plus UTC. Ask about anywhere else
and the tool returns an error that the model will relay back to you.

## Files

- `extract.py` — the extractor CLI.
- `ask.py` — the tool-use CLI.
- `schemas.py` — Pydantic schemas for `Contact`, `Event`, `Invoice`.
- `tools.py` — `get_weather` and `get_time` Python functions.
- `samples/contacts.txt` — sample input for `extract --schema contacts`.
