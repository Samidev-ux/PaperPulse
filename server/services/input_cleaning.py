"""Small text rules shared by services."""


def unique_non_empty(values: list[str]) -> list[str]:
    """Strip values, drop blanks and case-insensitive duplicates, keep the original order."""
    seen: set[str] = set()
    result: list[str] = []
    for value in (item.strip() for item in values):
        if value and value.lower() not in seen:
            seen.add(value.lower())
            result.append(value)
    return result
