"""The research agent.

Two run modes in one file:
- run_auto: let the Gemini SDK drive the tool-use loop.
- run_manual: an explicit step-by-step loop with logging and a max-steps cap.
"""

import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import search, fetch_url, summarize

load_dotenv()

MODEL = "gemini-pro-latest"

SYSTEM = (
    "You are a careful research assistant. You have access to three tools: "
    "search(query), fetch_url(url), and summarize(text, focus). Use them to "
    "answer the user's question accurately. Prefer a search first, then fetch "
    "one or two promising URLs, then summarize if the page is long. Always "
    "cite the URLs you used at the end of your final answer under a 'Sources:' "
    "heading. Stop as soon as you have enough to answer."
)


def _client():
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


# --------- auto mode: SDK drives the loop ---------

def run_auto(question: str) -> str:
    """Let the SDK handle function dispatch automatically."""
    client = _client()
    response = client.models.generate_content(
        model=MODEL,
        contents=question,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            tools=[search, fetch_url, summarize],
        ),
    )
    return (response.text or "").strip()


# --------- manual mode: explicit step-by-step loop ---------

_DISPATCH = {
    "search": search,
    "fetch_url": fetch_url,
    "summarize": summarize,
}


def _call_tool(name: str, args: dict) -> str:
    """Dispatch a tool call safely. Errors are caught and returned as text."""
    fn = _DISPATCH.get(name)
    if not fn:
        return f"error: unknown tool {name}"
    try:
        result = fn(**args)
    except Exception as exc:
        return f"error calling {name}: {exc}"
    # Stringify lists/dicts so they fit into a function response cleanly.
    if isinstance(result, (list, dict)):
        return str(result)
    return result


def run_manual(question: str, max_steps: int = 6, max_seconds: int = 30) -> str:
    """Run the agent with an explicit loop, logging each tool call.

    Guardrails:
    - max_steps: hard cap on tool-use iterations.
    - max_seconds: wall-clock cap across the whole run.
    - per-tool errors caught by _call_tool and handed back to the model.
    """
    client = _client()
    chat = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            tools=[search, fetch_url, summarize],
        ),
    )

    deadline = time.time() + max_seconds
    response = chat.send_message(question)

    for step in range(1, max_steps + 1):
        if time.time() > deadline:
            return "(stopped: wall-clock limit hit)\n" + (response.text or "")

        calls = [
            part.function_call
            for part in response.candidates[0].content.parts
            if getattr(part, "function_call", None)
        ]
        if not calls:
            return (response.text or "").strip()

        tool_responses = []
        for call in calls:
            args = dict(call.args or {})
            print(f"[step {step}] {call.name}({args})")
            result = _call_tool(call.name, args)
            tool_responses.append(
                types.Part.from_function_response(
                    name=call.name, response={"result": result}
                )
            )

        response = chat.send_message(tool_responses)

    return (response.text or "").strip() + "\n(stopped: max_steps reached)"
