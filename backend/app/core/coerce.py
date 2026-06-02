"""Coerce LLM / API values to expected numeric types."""


def as_float(value, default: float = 0.0) -> float:
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().rstrip("+").replace(" years", "").replace(" yrs", "")
        try:
            return float(cleaned)
        except ValueError:
            return default
    return default


def as_int(value, default: int = 0) -> int:
    return int(as_float(value, float(default)))
