from pathlib import Path
from typing import TypeVar

import instructor
from openai import OpenAI
from pydantic import BaseModel

from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "agents" / "prompts"


def load_prompt(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt not found: {path}")
    return path.read_text(encoding="utf-8")


class LLMClient:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = OpenAI(api_key=settings.openai_api_key or "sk-placeholder")
        self._instructor = instructor.from_openai(self._client)

    def chat(
        self,
        system: str,
        user: str,
        model: str = "gpt-4o-mini",
        temperature: float = 0.3,
    ) -> str:
        response = self._client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
        )
        return response.choices[0].message.content or ""

    def structured(
        self,
        response_model: type[T],
        system: str,
        user: str,
        model: str = "gpt-4o",
        temperature: float = 0.2,
    ) -> T:
        return self._instructor.chat.completions.create(
            model=model,
            response_model=response_model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=temperature,
        )


_llm: LLMClient | None = None


def get_llm() -> LLMClient:
    global _llm
    if _llm is None:
        _llm = LLMClient()
    return _llm
