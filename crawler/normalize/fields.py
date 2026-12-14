"""Smaller normalisers: role category, remote policy, city, slugs, titles."""

from __future__ import annotations

import re
import unicodedata

from crawler.models import Category, Remote

_CATEGORY_RULES: list[tuple[Category, str]] = [
    ("em", r"engineering manager|\bem\b|head of engineering|\bvpo?e\b|\bcto\b|tech(nical)? lead manager|management track|engineering team lead"),
    ("product", r"product (manager|designer|owner)|\bui/?ux\b|designer|program manager|\bcpo\b"),
    ("security", r"security|secops|penetration"),
    ("ml", r"machine learning|\bml\b|mlops|\bai\b|deep learning|computer vision|\bnlp\b|\bllm|research scientist|data scientist"),
    ("embedded", r"robotics?|embedded|firmware|electrical|hardware|\bfpga\b|automotive|control engineer"),
    ("data", r"data (engineer|scientist|analyst|platform)|analytics engineer|\bbi\b"),
    ("devops", r"\bsre\b|site reliability|devops|infrastructure|platform engineer|cloud engineer"),
    ("qa", r"\bqa\b|quality assurance|\bsdet\b|test automation|tester"),
    ("mobile", r"\bios\b|android|mobile|flutter|react native"),
    ("fullstack", r"full[\s-]?stack"),
    ("frontend", r"front[\s-]?end|\bui engineer|web engineer"),
    ("backend", r"back[\s-]?end|server[\s-]?side|\bapi\b|golang|ruby|rails|java\b|python engineer|go engineer"),
]


_FRONTEND_TECH = {"React", "Vue", "Angular", "Next.js"}
_MOBILE_TECH = {"iOS", "Android", "Swift", "Flutter", "React Native"}
_BACKEND_TECH = {"Go", "Ruby", "Rails", "Java", "Kotlin", "Scala", "PHP", "Laravel", "C#", "Rust", "Elixir", "Django", "FastAPI", "Node.js", "Python"}


def classify(title: str, tags: list[str], tech: list[str] | None = None) -> Category:
    """Title wins over tags: a 'Backend' tag on an EM job is still an EM job.
    A generic 'Software Engineer' falls back to the tech it lists."""
    for text in (title, " ".join(tags)):
        for category, pattern in _CATEGORY_RULES:
            if re.search(pattern, text, re.I):
                return category
    tech_set = set(tech or [])
    if re.search(r"engineer|developer|programmer", title, re.I) and tech_set:
        front, mobile, back = tech_set & _FRONTEND_TECH, tech_set & _MOBILE_TECH, tech_set & _BACKEND_TECH
        if mobile and not back:
            return "mobile"
        if front and back:
            return "fullstack"
        if front:
            return "frontend"
        if back:
            return "backend"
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


TOKYO_WARDS = [
    "Adachi", "Arakawa", "Bunkyo", "Chiyoda", "Chuo", "Edogawa", "Itabashi", "Katsushika", "Kita",
    "Koto", "Meguro", "Minato", "Nakano", "Nerima", "Ota", "Setagaya", "Shibuya", "Shinagawa",
    "Shinjuku", "Suginami", "Sumida", "Taito", "Toshima",
]
_WARD = re.compile(rf"^({'|'.join(TOKYO_WARDS)})(-?ku| city| ward)?$", re.I)
_TOKYO_CITIES = re.compile(r"^(musashino|mitaka|chofu|tachikawa|hachioji|machida|fuchu)(-?shi| city)?$", re.I)


def normalize_city(city: str | None) -> str | None:
    """'Minato-ku', 'Minatoku', 'Chiyoda City' -> 'Tokyo'. Unknown values pass through."""
    if not city:
        return None
    c = city.strip().split(",")[0].strip()
    if c.lower() in ("remote", "other", "anywhere", "japan", ""):
        return None
    if _WARD.match(c) or _TOKYO_CITIES.match(c) or "tokyo" in city.lower():
        return "Tokyo"
    for known in CITIES:
        if known.lower() in city.lower():
            return known
    return c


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
    """'AI Robot Association (AIRoA)' and 'Sakura Pay Inc.' -> bare names, so the
    same company on two boards gets one slug."""
    name = re.sub(r"\s*[(（].*?[)）]", " ", name)
    name = re.sub(r"\b(inc|co|ltd|llc|k\.?k)\b\.?|株式会社|,", " ", name, flags=re.I)
    return re.sub(r"\s+", " ", name).strip(" .")
