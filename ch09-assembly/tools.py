"""A single search_web tool for stage 3 of the pipeline.

Reuses the pattern from Chapter 8: a plain Python function with type hints
and a docstring, which the Gemini SDK turns into a callable tool.
"""

import requests
from bs4 import BeautifulSoup

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (fridge-to-recipe; +https://example.com)",
}


def search_web(query: str) -> list[dict]:
    """Search the web for a recipe query and return the top result's page text.

    Each entry has: title, url, snippet, text (first ~4000 chars of the page).
    Uses DuckDuckGo's HTML endpoint for search and fetches the first real result.
    No API key required.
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
        return [{"title": "search error", "url": "", "snippet": str(exc), "text": ""}]

    soup = BeautifulSoup(resp.text, "html.parser")
    results: list[dict] = []
    for item in soup.select("div.result")[:3]:
        title_el = item.select_one("a.result__a")
        snippet_el = item.select_one("a.result__snippet")
        if not title_el:
            continue
        url = title_el.get("href", "")
        results.append(
            {
                "title": title_el.get_text(strip=True),
                "url": url,
                "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                "text": "",
            }
        )

    if not results:
        return [{"title": "no results", "url": "", "snippet": "", "text": ""}]

    # Fetch the first result's page text so the agent can pull cooking steps.
    first = results[0]
    try:
        page = requests.get(first["url"], headers=_HEADERS, timeout=10)
        page.raise_for_status()
        page_soup = BeautifulSoup(page.text, "html.parser")
        for tag in page_soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        first["text"] = page_soup.get_text(separator=" ", strip=True)[:4000]
    except requests.RequestException as exc:
        first["text"] = f"fetch error: {exc}"

    return results
