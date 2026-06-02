import httpx
from readability import Document


async def fetch_portfolio(url: str) -> dict[str, str]:
    """Fetch and extract readable text from a portfolio website."""
    url = url.strip()
    if not url:
        return {"url": "", "text": "", "title": ""}

    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            response = await client.get(
                url,
                headers={"User-Agent": "AgenticJobHunt/1.0 (profile-analyzer)"},
            )
            response.raise_for_status()
            doc = Document(response.text)
            title = doc.title() or ""
            text = doc.summary()
            # Strip HTML tags roughly for LLM consumption
            import re

            clean = re.sub(r"<[^>]+>", " ", text)
            clean = re.sub(r"\s+", " ", clean).strip()
            return {"url": url, "title": title, "text": clean[:8000]}
    except Exception as exc:
        return {"url": url, "title": "", "text": "", "error": str(exc)}
