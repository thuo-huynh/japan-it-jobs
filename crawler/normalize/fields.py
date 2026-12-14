"""Smaller normalisers: role category, remote policy, city, slugs, titles."""

from __future__ import annotations

import re
import unicodedata

from crawler.models import Category, Remote

_CATEGORY_RULES: list[tuple[Category, str]] = [
    ("em", r"engineering manager|\bem\b|head of engineering|\bvpo?e\b|\bcto\b|tech(nical)? lead manager"),
    ("security", r"security|secops|penetration"),
    ("ml", r"machine learning|\bml\b|\bai\b|deep learning|computer vision|\bnlp\b|\bllm"),
    ("data", r"data (engineer|scientist|analyst|platform)|analytics engineer|\bbi\b"),
    ("devops", r"\bsre\b|site reliability|devops|infrastructure|platform engineer|cloud engineer"),
    ("qa", r"\bqa\b|quality assurance|\bsdet\b|test automation|tester"),
    ("mobile", r"\bios\b|android|mobile|flutter|react native"),
    ("fullstack", r"full[\s-]?stack"),
    ("frontend", r"front[\s-]?end|\bui engineer|web engineer"),
    ("backend", r"back[\s-]?end|server[\s-]?side|\bapi\b|golang|ruby|rails|java\b|python engineer|go engineer"),
]


def classify(title: str, tags: list[str]) -> Category:
    """Title wins over tags: a 'Backend' tag on an EM job is still an EM job."""
    for text in (title, " ".join(tags)):
        for category, pattern in _CATEGORY_RULES:
            if re.search(pattern, text, re.I):
                return category
    return "other"


def parse_remote(text: str | None) -> Remote:
    if not text:
        return "unknown"
    t = text.lower()
    if re.search(r"fully remote|full remote|100% remote|remote ok|completely remote|フルリモート", t):
        return "full"
    if re.search(r"partial(ly)? remote|hybrid|remote \d|days? (a|per) week|一部リモート", t):
        return "partial"
    if re.search(r"no remote|on-?site only|onsite|出社", t):
        return "none"
    if "remote" in t:
        return "partial"
    return "unknown"


CITIES = ["Tokyo", "Osaka", "Kyoto", "Fukuoka", "Nagoya", "Yokohama", "Sapporo", "Sendai", "Kobe", "Okinawa"]


def find_city(*texts: str | None) -> str | None:
    for text in texts:
        if not text:
            continue
        for city in CITIES:
            if re.search(rf"\b{city}\b", text, re.I):
                return city
    return None


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "unknown"


def titleize_slug(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-") if part)


_SENIORITY = r"\b(senior|sr\.?|junior|jr\.?|lead|principal|staff|mid(-level)?|entry(-level)?|new grad|intern(ship)?)\b"


def normalize_title(title: str) -> str:
    """Key used to spot the same posting on two sites. Seniority is kept on purpose:
    'Senior X' and 'X' at one company are usually two different openings."""
    t = title.lower()
    t = re.sub(r"\(.*?\)|\[.*?\]|【.*?】", " ", t)
    t = re.sub(r"[^a-z0-9+#]+", " ", t)
    t = re.sub(r"\b(sr)\b", "senior", t)
    t = re.sub(r"\b(jr)\b", "junior", t)
    return re.sub(r"\s+", " ", t).strip()


def clean_company(name: str) -> str:
    name = re.sub(r"\b(inc|co|ltd|llc|k\.?k)\b\.?|株式会社|,", " ", name, flags=re.I)
    return re.sub(r"\s+", " ", name).strip(" .")
