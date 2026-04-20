# Chapter 8 — Research Agent

A beginner research agent that answers a question by searching the web,
fetching a page or two, summarizing long text, and returning an answer
with sources.

## Setup

```bash
cd books/intro-gen-ai-2e/code/ch08-agents
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY=your_key_here   # or put it in a .env file
```

## Run

```bash
# Let the SDK drive the tool-use loop (recommended starting point):
python cli.py "When did France last win the FIFA World Cup and who scored?"

# Explicit loop with per-step logging and a max-steps cap:
python cli.py "Who wrote The Pragmatic Programmer?" --mode manual --max-steps 6
```

## Worked examples

### 1. A factual history question

```bash
python cli.py "Which year did the James Webb Space Telescope launch and from where?"
```

Expected output is a short paragraph with the launch date and location,
followed by a `Sources:` block listing the URLs the agent fetched.

### 2. A recent event

```bash
python cli.py "What was the headline announcement at the latest Google I/O?" --mode manual
```

In `manual` mode you will see each tool call printed as the agent works.
Something like:

```
[step 1] search({'query': 'Google I/O 2025 keynote announcements'})
[step 2] fetch_url({'url': 'https://blog.google/...'})
[step 3] summarize({'text': '...', 'focus': 'headline announcements'})
```

then the final answer with sources.

## Files

- `tools.py` — three Python functions the model can call.
- `agent.py` — `run_auto` and `run_manual`.
- `cli.py` — argparse entry point.

## A note on DuckDuckGo

`search()` scrapes DuckDuckGo's HTML endpoint (`https://html.duckduckgo.com/html/`)
because it does not need an API key. The HTML layout changes occasionally,
and when it does the CSS selectors in `tools.py` may need a small tweak.
If `search` starts returning empty results, open the page in a browser and
check what class names the result links are using now.
