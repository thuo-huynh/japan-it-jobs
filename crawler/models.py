"""Data shapes shared by the crawler and written to data/*.json.

web/src/types.ts mirrors these models; keep the two in sync.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

SourceId = Literal["tokyodev", "japandev", "gaijinpot"]
Category = Literal[
    "backend", "frontend", "fullstack", "mobile", "ml", "data",
    "devops", "qa", "security", "em", "product", "embedded", "other",
]
JapaneseLevel = Literal["none", "basic", "N3", "N2", "N1", "unknown"]
Remote = Literal["full", "partial", "none", "unknown"]
Status = Literal["open", "closed"]


class RawJob(BaseModel):
    """What an adapter extracts from one posting, before normalisation."""

    source: SourceId
    url: str
    title: str
    company: str
    company_slug: str | None = None
    logo_url: str | None = None
    city: str | None = None
    salary_text: str | None = None
    japanese_text: str | None = None
    remote_text: str | None = None
    apply_from_abroad: bool | None = None
    visa_support: bool | None = None
    tags: list[str] = Field(default_factory=list)
    posted_at: date | None = None
    # Description text, used only to infer tech/level. Never written to disk.
    text: str = ""


class SourceLink(BaseModel):
    source: SourceId
    url: str


class Job(BaseModel):
    id: str
    title: str
    company: str
    companySlug: str
    category: Category
    tech: list[str]
    japanese: JapaneseLevel
    salaryMin: int | None
    salaryMax: int | None
    remote: Remote
    applyFromAbroad: bool | None
    # Employer sponsors the work visa (COE) / helps relocate to Japan.
    visaSupport: bool | None = None
    city: str | None
    country: Literal["JP", "VN"] = "JP"
    sources: list[SourceLink]
    postedAt: date | None
    firstSeen: date
    lastSeen: date
    status: Status = "open"
    closedAt: date | None = None


class Company(BaseModel):
    slug: str
    name: str
    logoUrl: str | None
    openJobs: int
    categories: list[Category]
    tech: list[str]
    cities: list[str]
    salaryMin: int | None
    salaryMax: int | None


class SourceStatus(BaseModel):
    id: SourceId
    ok: bool
    lastRun: date
    lastSuccess: date | None
    jobCount: int
    consecutiveFailures: int = 0
    error: str | None = None


class HistoryPoint(BaseModel):
    date: date
    open: int
    new: int
    closed: int


class Meta(BaseModel):
    updatedAt: str
    sources: list[SourceStatus]
    history: list[HistoryPoint]
