from typing import Any


def process_linkedin_input(
    linkedin_url: str | None = None,
    linkedin_paste: str | None = None,
) -> dict[str, Any]:
    """
    Process LinkedIn input. Full scraping is out of scope; we accept pasted profile text
    and store the URL for reference.
    """
    result: dict[str, Any] = {
        "url": (linkedin_url or "").strip(),
        "text": (linkedin_paste or "").strip(),
        "source": "paste" if linkedin_paste else "url_only",
    }
    if not result["text"] and result["url"]:
        result["note"] = (
            "LinkedIn profile URL saved. Paste your About + Experience sections for richer analysis."
        )
    return result
