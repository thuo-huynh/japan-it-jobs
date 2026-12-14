"""Canonical tech names and the aliases that map to them."""

from __future__ import annotations

import re

# canonical name -> regex alternatives (matched case-insensitively on word boundaries)
TECH: dict[str, list[str]] = {
    "TypeScript": [r"typescript", r"\bts\b"],
    "JavaScript": [r"javascript", r"\bjs\b"],
    "React": [r"react(\.js|js)?(?!\s*native)"],
    "React Native": [r"react\s*native"],
    "Vue": [r"vue(\.js|js)?"],
    "Angular": [r"angular"],
    "Next.js": [r"next\.?js"],
    "Node.js": [r"node(\.js|js)?"],
    "Go": [r"golang", r"\bgo\b(?=\s*(lang|engineer|developer|/|,|\)|$))"],
    "Python": [r"python"],
    "Django": [r"django"],
    "FastAPI": [r"fastapi"],
    "Ruby": [r"ruby"],
    "Rails": [r"rails"],
    "Java": [r"\bjava\b(?!script)"],
    "Kotlin": [r"kotlin"],
    "Scala": [r"scala\b"],
    "Swift": [r"swift\b"],
    "Flutter": [r"flutter"],
    "Android": [r"android"],
    "iOS": [r"\bios\b"],
    "PHP": [r"\bphp\b"],
    "Laravel": [r"laravel"],
    "C#": [r"c#", r"\.net\b"],
    "C++": [r"c\+\+"],
    "Rust": [r"\brust\b"],
    "Elixir": [r"elixir"],
    "AWS": [r"\baws\b", r"amazon web services"],
    "GCP": [r"\bgcp\b", r"google cloud"],
    "Azure": [r"\bazure\b"],
    "Kubernetes": [r"kubernetes", r"\bk8s\b", r"\beks\b", r"\bgke\b"],
    "Docker": [r"docker"],
    "Terraform": [r"terraform"],
    "PostgreSQL": [r"postgres(ql)?"],
    "MySQL": [r"mysql"],
    "BigQuery": [r"bigquery"],
    "Spark": [r"\bspark\b"],
    "PyTorch": [r"pytorch"],
    "TensorFlow": [r"tensorflow"],
    "LLM": [r"\bllms?\b", r"generative ai", r"genai"],
    "GraphQL": [r"graphql"],
    "Unity": [r"\bunity\b"],
}

_COMPILED = {name: re.compile("|".join(alts), re.I) for name, alts in TECH.items()}


def extract_tech(tags: list[str], title: str, text: str = "", limit: int = 8) -> list[str]:
    """Tags and title first (most reliable), then the description fills the rest."""
    found: list[str] = []
    for chunk in [" , ".join(tags), title, text]:
        if not chunk:
            continue
        for name, pattern in _COMPILED.items():
            if name not in found and pattern.search(chunk):
                found.append(name)
        if len(found) >= limit:
            break
    return found[:limit]
