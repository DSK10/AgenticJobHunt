"""Remove LLM meta-commentary from resume markdown (not part of a real resume)."""

import re

# Section headings that are advice to the candidate, not resume content
_META_HEADING = re.compile(
    r"^#{1,3}\s+.*("
    r"additional\s+notes|"
    r"notes\s+for\s+future|"
    r"future\s+resume|"
    r"recommendations?\s+for\s+future|"
    r"suggestions?\s+for\s+future|"
    r"optional\s+improvements?|"
    r"improvements?\s+to\s+consider|"
    r"consider\s+adding"
    r").*\s*$",
    re.IGNORECASE | re.MULTILINE,
)

_CONSIDER_ADDING_BLOCK = re.compile(
    r"\n\s*Consider adding these details\b.*$",
    re.IGNORECASE | re.DOTALL,
)

_FENCE_WRAP = re.compile(r"^```(?:markdown|md)?\s*\n?|\n?```\s*$", re.IGNORECASE)


def sanitize_resume_markdown(text: str) -> str:
    if not text or not text.strip():
        return text

    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = _FENCE_WRAP.sub("", cleaned).strip()

    match = _META_HEADING.search(cleaned)
    if match:
        cleaned = cleaned[: match.start()].rstrip()

    cleaned = _CONSIDER_ADDING_BLOCK.sub("", cleaned).strip()
    return cleaned
