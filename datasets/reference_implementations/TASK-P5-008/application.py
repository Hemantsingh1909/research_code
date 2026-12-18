def normalize_whitespace(text: str) -> str:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return " ".join(text.split())

def word_count(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return len(text.split())

def unique_terms(text: str) -> list[str]:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return sorted({term.lower() for term in text.split()})
