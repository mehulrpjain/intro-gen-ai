"""Tools for the research agent.

Three Python functions the model can call:
- search(query): web search via DuckDuckGo's HTML endpoint
- fetch_url(url): grab the visible text of a page
- summarize(text, focus): compress long text with the model
"""

import os
import requests
from bs4 import BeautifulSoup
from google import genai

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (research-agent; +https://example.com)"
}

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def search(query: str) -> list[dict]:
    """Search the web for a query and return up to 5 results.

    Each result is a dict with keys: title, url, snippet.
    Uses DuckDuckGo's HTML endpoint, no API key required.
    """
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": query},
            headers=_HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        return [{"title": "search error", "url": "", "snippet": str(exc)}]

    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for item in soup.select("div.result")[:5]:
        title_el = item.select_one("a.result__a")
        snippet_el = item.select_one("a.result__snippet")
        if not title_el:
            continue
        results.append({
            "title": title_el.get_text(strip=True),
            "url": title_el.get("href", ""),
            "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
        })
    if not results:
        return [{"title": "no results", "url": "", "snippet": "Try a different query."}]
    return results


def fetch_url(url: str) -> str:
    """Fetch a URL and return the visible text, trimmed to ~4000 chars."""
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        return f"fetch error: {exc}"

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    return text[:4000]


def summarize(text: str, focus: str = "") -> str:
    """Summarize long text, optionally focused on a specific question."""
    if not text:
        return ""
    prompt = "Summarize the following text in 4-6 sentences."
    if focus:
        prompt += f" Focus on: {focus}"
    prompt += f"\n\nText:\n{text}"
    try:
        client = _get_client()
        resp = client.models.generate_content(
            model="gemini-flash-latest",
            contents=prompt,
        )
        return (resp.text or "").strip() or text[:500]
    except Exception:
        return text[:500]
