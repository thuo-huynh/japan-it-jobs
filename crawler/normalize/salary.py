"""Turn free-text salary into an annual yen range."""

from __future__ import annotations

import re

_NUM = r"(\d+(?:[.,]\d+)*)"
# ¥9M, 9M, ¥9.5 million, 9,000,000, 600万
_AMOUNT = re.compile(
    rf"[¥￥]?\s*{_NUM}\s*(m\b|million|mn\b|k\b|万円?|,000,000)?",
    re.IGNORECASE,
)
_MONTHLY = re.compile(r"(/\s*month|per\s+month|monthly|月給|月収)", re.IGNORECASE)
_HOURLY = re.compile(r"(/\s*h(ou)?r|per\s+hour|hourly|時給)", re.IGNORECASE)
_HAS_YEN_HINT = re.compile(r"[¥￥]|yen|jpy|万|million|\d\s*m\b", re.IGNORECASE)


def _to_yen(number: str, unit: str | None) -> float | None:
    try:
        value = float(number.replace(",", ""))
    except ValueError:
        return None
    unit = (unit or "").lower()
    if unit in ("m", "million", "mn") or unit == ",000,000":
        return value * 1_000_000
    if unit == "k":
        return value * 1_000
    if unit.startswith("万"):
        return value * 10_000
    return value


def parse_salary(text: str | None) -> tuple[int | None, int | None]:
    """Return (min, max) yen per year, or (None, None) when not disclosed.

    >>> parse_salary("¥9M ~ ¥13M")
    (9000000, 13000000)
    """
    if not text or not _HAS_YEN_HINT.search(text):
        return None, None
    if _HOURLY.search(text):
        return None, None  # hourly pay is not comparable; treat as undisclosed

    values: list[float] = []
    for m in _AMOUNT.finditer(text):
        number, unit = m.group(1), m.group(2)
        if not unit and "," not in number and len(number) < 4:
            # A bare small number such as "9" inside "¥9M ~ 13M" handled by unit;
            # without a unit it is likely noise (years of experience, etc.).
            continue
        value = _to_yen(number, unit)
        if value:
            values.append(value)
        if len(values) == 2:
            break

    # "¥9 - 13M": the first number borrows the unit of the second.
    if len(values) == 1:
        shorthand = re.search(rf"[¥￥]?\s*{_NUM}\s*[-~〜–to]+\s*[¥￥]?\s*{_NUM}\s*(m\b|million|万)", text, re.I)
        if shorthand:
            unit = shorthand.group(3)
            values = [v for v in (_to_yen(shorthand.group(1), unit), _to_yen(shorthand.group(2), unit)) if v]

    if not values:
        return None, None

    if _MONTHLY.search(text):
        values = [v * 12 for v in values]

    lo, hi = min(values), max(values)
    # Sanity bounds: below ¥1M or above ¥100M a year means we parsed noise.
    if lo < 1_000_000 or hi > 100_000_000:
        return None, None
    return int(round(lo)), int(round(hi))
